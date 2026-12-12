"""Rebuild ttt_santa_oliva.vmf from the bundled metric surveys and traced features."""
import argparse
import json
import math
import random
from pathlib import Path

from shapely import constrained_delaunay_triangles, get_parts, make_valid
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree


ROOT = Path(__file__).parent
ORIGIN = 407745, 4600100, 120
UNITS = 100 / 2.54
NODRAW = "TOOLS/TOOLSNODRAW"
SKY = "TOOLS/TOOLSSKYBOX"
CLIP = "TOOLS/TOOLSPLAYERCLIP"
WORLD = -113, -120, 127, 120
SKY_CAMERA = 0, 0, 6500
SKY_SCALE = 24


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def local(xy):
    return xy[0] - ORIGIN[0], xy[1] - ORIGIN[1]


def material(name):
    return "santa_oliva/" + name


def xy_add(a, b, factor=1):
    return a[0] + factor * b[0], a[1] + factor * b[1]


def direction(a, b):
    length = math.dist(a, b)
    return (b[0] - a[0]) / length, (b[1] - a[1]) / length


def rectangle(a, b, width, extension=0):
    along = direction(a, b)
    normal = -along[1], along[0]
    aa, bb = xy_add(a, along, -extension), xy_add(b, along, extension)
    return [xy_add(aa, normal, width / 2), xy_add(bb, normal, width / 2),
            xy_add(bb, normal, -width / 2), xy_add(aa, normal, -width / 2)]


def coords(polygon):
    return list(orient(polygon).exterior.coords)[:-1]


def faces(geom):
    for polygon in get_parts(geom):
        if polygon.geom_type != "Polygon" or polygon.area < .006:
            continue
        if polygon.equals(polygon.convex_hull) and not polygon.interiors:
            yield coords(polygon)
        else:
            for triangle in get_parts(constrained_delaunay_triangles(polygon)):
                if triangle.area >= .006:
                    yield coords(triangle)


class Elevations:
    def __init__(self, path):
        data = load(path)
        self.x0, self.y0 = local((data["x0"], data["y0"]))
        self.step = data["step"]
        self.rows = data["rows"]
        self.width = len(self.rows[0])

    def __call__(self, p):
        x = min(self.width - 1, max(0, (p[0] - self.x0) / self.step))
        y = min(len(self.rows) - 1, max(0, (p[1] - self.y0) / self.step))
        i, j = min(int(x), self.width - 2), min(int(y), len(self.rows) - 2)
        u, v = x - i, y - j
        south, north = self.rows[j], self.rows[j + 1]
        low = south[i] * (1 - u) + south[i + 1] * u
        high = north[i] * (1 - u) + north[i + 1] * u
        return low * (1 - v) + high * v - ORIGIN[2]


class VMF:
    def __init__(self):
        self.next_id = 1
        self.world = []
        self.detail = []
        self.entities = []
        self.group = self.detail
        self.transform = lambda p: tuple(v * UNITS for v in p)

    def id(self):
        self.next_id += 1
        return self.next_id

    @staticmethod
    def vector(p):
        return " ".join(f"{n:.5f}" for n in p)

    def entity(self, classname, origin=None, **keys):
        data = dict(id=self.id(), classname=classname, **keys)
        if origin is not None:
            data["origin"] = self.vector(self.transform(origin))
        fields = "".join(f' "{key}" "{value}"\n' for key, value in data.items())
        self.entities.append("entity\n{\n" + fields + "}\n")

    def brush(self, ring, top, bottom, top_material, side_material=None, light=16):
        if len(ring) < 3:
            return
        loop = Polygon(ring).simplify(.014, preserve_topology=True)
        if loop.area < .002 or loop.length == 0:
            return
        # Reject nearly collinear rings that would round to an invalid Source face.
        if 2 * loop.area / loop.length * UNITS < .72:
            return
        ring = coords(loop)
        top = [(x, y, top((x, y)) if callable(top) else top) for x, y in ring]
        bottom = [(x, y, bottom((x, y)) if callable(bottom) else bottom) for x, y in ring]
        if min(a[2] - b[2] for a, b in zip(top, bottom)) < .025:
            return
        side_material = side_material or top_material
        uid = self.id()
        triples = [(0, a, b) for a in range(1, len(ring) - 1) for b in range(a + 1, len(ring))]
        _, j, k = max(triples, key=lambda a: Polygon([ring[i] for i in a]).area)
        sides = [
            ((top[0], top[k], top[j]), top_material, (1, 0, 0), (0, -1, 0)),
            ((bottom[0], bottom[j], bottom[k]), NODRAW if top_material != SKY else SKY,
             (1, 0, 0), (0, -1, 0)),
        ]
        if top_material == CLIP:
            sides[-1] = (sides[-1][0], CLIP, (1, 0, 0), (0, -1, 0))
        for i, a in enumerate(ring):
            n = (i + 1) % len(ring)
            along = direction(a, ring[n])
            sides.append(((top[i], top[n], bottom[n]), side_material, (*along, 0), (0, 0, -1)))
        output = [f'solid\n{{\n "id" "{uid}"\n']
        for plane, mat, u, v in sides:
            scale = {"masonry": .29, "grass_dry": .57, "hill": .72, "rock_hill": .85}
            axis_scale = scale.get(mat.rsplit("/", 1)[-1], .38)
            plane_text = " ".join(f"({self.vector(self.transform(p))})" for p in plane)
            output.append(
                f'side\n{{\n "id" "{self.id()}"\n "plane" "{plane_text}"\n'
                f' "material" "{mat}"\n "uaxis" "[{self.vector(u)} 0] {axis_scale}"\n'
                f' "vaxis" "[{self.vector(v)} 0] {axis_scale}"\n "rotation" "0"\n'
                f' "lightmapscale" "{light}"\n "smoothing_groups" "0"\n}}\n'
            )
        self.group.append("".join(output) + "}\n")

    def beam(self, a, b, width, low, high, mat, extension=0):
        if math.dist(a, b) > .035:
            self.brush(rectangle(a, b, width, extension), high, low, mat)

    def column(self, p, width, z0, z1, mat):
        x, y = p
        sq = box(x - width / 2, y - width / 2, x + width / 2, y + width / 2)
        self.brush(coords(sq), z1, z0, mat)

    def chamber(self, bounds, low, high):
        x0, y0, x1, y1 = bounds
        previous, self.group = self.group, self.world
        self.brush(coords(box(x0 - 1, y0 - 1, x1 + 1, y1 + 1)), low, low - 1, SKY)
        self.brush(coords(box(x0 - 1, y0 - 1, x1 + 1, y1 + 1)), high + 1, high, SKY)
        for wall in (box(x0 - 1, y0, x0, y1), box(x1, y0, x1 + 1, y1),
                     box(x0 - 1, y0 - 1, x1 + 1, y0), box(x0 - 1, y1, x1 + 1, y1 + 1)):
            self.brush(coords(wall), high, low, SKY)
        self.group = previous

    def write(self, path):
        detail_id = self.id()
        with path.open("w", encoding="ascii", newline="\n") as out:
            out.write('versioninfo { "editorversion" "400" "editorbuild" "0" "mapversion" "1" '
                      '"formatversion" "100" "prefab" "0" }\n'
                      'visgroups {}\nviewsettings { "bSnapToGrid" "1" "nGridSpacing" "16" }\n'
                      'world\n{\n "id" "1"\n "mapversion" "1"\n "classname" "worldspawn"\n'
                      ' "skyname" "sky_day02_01"\n "maxpropscreenwidth" "-1"\n')
            out.writelines(self.world)
            out.write(f'}}\nentity\n{{\n "id" "{detail_id}"\n "classname" "func_detail"\n')
            out.writelines(self.detail)
            out.write("}\n")
            out.writelines(self.entities)
            out.write('cameras { "activecamera" "-1" }\ncordons { "active" "0" }\n')


class Survey:
    def __init__(self, directory):
        self.directory = directory
        data = load(directory / "perimeter.geojson")["properties"]
        self.perimeter = Polygon([local(p) for p in data["epsg25831_ring"]])
        self.affine = load(directory / "screenshot-registration.json")["image_2"]["pixel_to_utm"]
        self.near = Elevations(directory / "terrain-icgc.json")
        self.far = Elevations(directory / "terrain-far.json")
        self.park = load(ROOT / "park-features.json")["features"]
        self.features = {
            entry["id"]: [self.pixel(p) for p in entry.get("points", [])] for entry in self.park
        }

    def pixel(self, p):
        return local([a * p[0] + b * p[1] + c for a, b, c in self.affine])

    def zone_list(self):
        zones = []
        metres_per_pixel = math.hypot(self.affine[0][0], self.affine[1][0])
        materials = {"court": "court", "grass": "grass", "gravel": "saulo",
                     "terrace": "terrace", "footpath": "walk"}
        priorities = {"court": 0, "footpath": 1, "terrace": 2, "grass": 3, "gravel": 4}
        for item in sorted(self.park, key=lambda p: priorities.get(p["kind"], 5)):
            if item["kind"] not in materials:
                continue
            if item["geometry"] == "circle":
                geom = Point(self.pixel(item["center"])).buffer(item["radius_px"] * metres_per_pixel, 10)
            else:
                geom = Polygon(self.features[item["id"]])
            zones.append((geom, materials[item["kind"]]))
        road_group = {}
        visible = box(*WORLD)
        for road in load(self.directory / "osm_features.json")["streets"]:
            line = LineString([local(p) for p in road["line"]]).simplify(.18)
            if not line.intersects(visible):
                continue
            tags = road["tags"]
            highway = tags.get("highway")
            paved = tags.get("surface") in ("paved", "paving_stones", "concrete", "asphalt")
            if highway in ("footway", "path", "steps", "track", "cycleway") and not paved:
                key, width = "saulo", 1.7
            elif highway in ("pedestrian", "living_street", "footway", "steps"):
                key, width = "terrace", 3.8 if highway != "footway" else 1.75
            else:
                key, width = "asphalt", 6.05 if highway == "residential" else 5.2
            road_group.setdefault(key, []).append(line.buffer(width / 2, 6, cap_style="flat"))
            if key == "asphalt" and line.distance(self.perimeter) < 14:
                road_group.setdefault("walk", []).append(line.buffer(width / 2 + 1.05, 6))
        priority = ["asphalt", "terrace", "walk", "saulo"]
        zones.extend((unary_union(road_group[k]).simplify(.22), k) for k in priority if k in road_group)
        return zones


def build_terrain(vmf, survey):
    zones = survey.zone_list()
    shapes = [shape for shape, _ in zones]
    spatial = STRtree(shapes)
    x0, y0, x1, y1 = WORLD
    height = survey.near
    # Keep shared tile edges continuous where the sampling interval changes.
    xs = [x0, -97, -81, -65, -49, -41, -33, -25, -17, -9, -1, 7, 15, 23, 31, 39,
          55, 71, 87, 103, 119, x1]
    ys = [y0, -104, -88, -72, -64, -56, -48, -40, -32, -24, -16, -8, 0, 8, 16, 24,
          32, 40, 48, 64, 80, 96, 112, y1]
    for y, yy in zip(ys, ys[1:]):
        for x, xx in zip(xs, xs[1:]):
            a, b, c, d = (x, y), (xx, y), (xx, yy), (x, yy)
            if (x + y) // 4 % 2:
                triangles = ((a, b, d), (b, c, d))
            else:
                triangles = ((a, b, c), (a, c, d))
            for triangle in triangles:
                a, b, c = triangle
                za, zb, zc = [height(p) for p in triangle]
                dx1, dy1, dx2, dy2 = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
                det = dx1 * dy2 - dx2 * dy1
                gx = ((zb - za) * dy2 - (zc - za) * dy1) / det
                gy = (dx1 * (zc - za) - dx2 * (zb - za)) / det

                def plane(p):
                    return za + gx * (p[0] - a[0]) + gy * (p[1] - a[1])

                remaining = Polygon(triangle)
                base = "grass_dry" if y > 45 or x < -55 else "saulo"
                candidates = sorted(spatial.query(remaining, predicate="intersects"))
                for index in candidates:
                    part = remaining.intersection(shapes[index])
                    for ring in faces(part):
                        vmf.brush(ring, plane, -16, material(zones[index][1]), NODRAW)
                    remaining = remaining.difference(part)
                    if remaining.is_empty:
                        break
                for ring in faces(remaining):
                    vmf.brush(ring, plane, -16, material(base), NODRAW)
    # A thin buried world brush under the entire local terrain is the fail-safe
    # for narrow pieces discarded by Source's brush tolerances.
    vmf.brush(coords(box(*WORLD)), -13, -17, NODRAW)


def wall(vmf, line, height, bottom, offset, width=.42):
    for a, b in zip(line, line[1:]):
        if math.dist(a, b) < .20:
            continue
        along = direction(a, b)
        top_a, top_b = height(a) + offset, height(b) + offset
        slope = (top_b - top_a) / math.dist(a, b)

        def top(p):
            return top_a + ((p[0] - a[0]) * along[0] + (p[1] - a[1]) * along[1]) * slope

        ring = rectangle(a, b, width, .03)
        vmf.brush(ring, top, min(top_a, top_b, bottom(a), bottom(b)) - .25, material("masonry"))
        vmf.brush(rectangle(a, b, width + .11, .04), lambda p: top(p) + .09, top, material("coping"))


def steps(vmf, lower, upper, width, z0, z1, count):
    vec = upper[0] - lower[0], upper[1] - lower[1]
    for i in range(count):
        a = xy_add(lower, vec, i / count)
        b = xy_add(lower, vec, (i + 1) / count)
        z = z0 + (z1 - z0) * (i + 1) / count
        vmf.beam(a, b, width, z0 - .30, z, material("coping"))
    along = direction(lower, upper)
    normal = -along[1], along[0]
    for sign in (-1, 1):
        a, b = [xy_add(p, normal, sign * width * .44) for p in (lower, upper)]
        for i in (0, 1, 2, 3):
            p = xy_add(a, (b[0] - a[0], b[1] - a[1]), i / 3)
            z = z0 + i / 3 * (z1 - z0)
            vmf.column(p, .075, z - .12, z + .93, material("metal"))

        def handrail(p):
            distance = (p[0] - a[0]) * along[0] + (p[1] - a[1]) * along[1]
            return z0 + .96 + distance * (z1 - z0) / math.dist(a, b)

        vmf.beam(a, b, .077, lambda p: handrail(p) - .055, handrail, material("metal"))


def park_structures(vmf, survey):
    height = survey.near
    f = survey.features
    wall(vmf, f["murete-valles"], height, height, .55)
    wall(vmf, f["murete-garraf"], height, height, .61)
    curve = f["muro-curvo-mirador"]
    wall(vmf, curve[:2], height, height, .65)
    wall(vmf, curve[4:], height, height, .65)
    for key, width, count in (("escalera-mirador", 1.95, 10), ("escalera-suroeste", 5.25, 5)):
        shape = f[key]
        if len(shape) == 4:
            a = tuple((x + y) / 2 for x, y in zip(shape[0], shape[1]))
            b = tuple((x + y) / 2 for x, y in zip(shape[2], shape[3]))
        else:
            a = tuple((x + y) / 2 for x, y in zip(shape[0], shape[-1]))
            b = tuple((x + y) / 2 for x, y in zip(shape[3], shape[4]))
        lower, upper = sorted((a, b), key=height)
        z0, z1 = height(lower), height(upper)
        steps(vmf, lower, upper, width, z0, max(z1 + .14, z0 + count * .12), count)
    a, b, c, d = f["pergola-parque"]
    deck = max(height(p) for p in (a, b, c, d))
    for left, right in ((a, d), (b, c)):
        vmf.beam(left, right, .16, deck + 2.55, deck + 2.74, material("metal"), .16)
        for t in (0, .5, 1):
            p = xy_add(left, (right[0] - left[0], right[1] - left[1]), t)
            vmf.column(p, .13, height(p) - .23, deck + 2.72, material("metal"))
    for index in range(33):
        t = index / 32
        left = xy_add(a, (d[0] - a[0], d[1] - a[1]), t)
        right = xy_add(b, (c[0] - b[0], c[1] - b[1]), t)
        vmf.beam(left, right, .15, deck + 2.74, deck + 2.85, material("wood"), .16)
    # Low, open half-ring of coping at the edge of the circular dance floor.
    center = survey.pixel((390, 450))
    for index in range(15):
        first, second = [math.radians(65 + i * 12) for i in (index, index + 1)]
        a, b = [xy_add(center, (math.cos(rad), math.sin(rad)), 5.28) for rad in (first, second)]
        z = max(height(a), height(b))
        vmf.beam(a, b, .36, min(height(a), height(b)) - .20, z + .14, material("coping"), .016)


def build_portal(vmf, survey):
    north = survey.pixel((565, 418))
    south = survey.pixel((570, 448))
    along = direction(south, north)
    right = along[1], -along[0]
    base = max(survey.near(north), survey.near(south))
    span = 3.22
    opening = 2.22
    left = xy_add(south, right, -span / 2)
    for side in (-1, 1):
        center = (span + opening) * .25 * side
        a, b = [xy_add(p, right, center) for p in (south, north)]
        vmf.beam(a, b, (span - opening) * .5, base - 1.25, base + 2.80, material("brick"))
    vmf.beam(south, north, span, base + 2.83, base + 5.23, material("plaster_light"))
    n_face = xy_add(north, along, .046)
    s_face = xy_add(south, along, -.046)
    for p, facade in ((n_face, "brick"), (s_face, "plaster_light")):
        vmf.beam(xy_add(p, right, -span / 2), xy_add(p, right, span / 2), .11,
                 base + 2.72, base + 5.26, material(facade))
        vmf.beam(xy_add(p, right, -opening / 2), xy_add(p, right, opening / 2), .16,
                 base + 2.60, base + 2.83, material("wood"))
    for i in range(9):
        p = xy_add(south, along, (.5 + i) * math.dist(south, north) / 9)
        vmf.beam(xy_add(p, right, -opening / 2), xy_add(p, right, opening / 2),
                 .14, base + 2.64, base + 2.90, material("wood"))
    for i in (-1, 1):
        ridge_a, ridge_b = xy_add(south, along, -.21), xy_add(north, along, .21)
        edge_a = xy_add(ridge_a, right, i * (span + .45) / 2)
        edge_b = xy_add(ridge_b, right, i * (span + .45) / 2)
        def roof(p):
            off = abs((p[0] - left[0]) * right[0] + (p[1] - left[1]) * right[1] - span / 2)
            return base + 5.99 - .34 * off
        vmf.brush([ridge_a, edge_a, edge_b, ridge_b], roof, base + 5.21, material("roof"))
    balcony = xy_add(s_face, along, -.47)
    vmf.beam(xy_add(balcony, right, -.86), xy_add(balcony, right, .86), .85,
             base + 3.06, base + 3.19, material("coping"))
    rail = xy_add(s_face, along, -.88)
    vmf.beam(xy_add(rail, right, -.86), xy_add(rail, right, .86), .08,
             base + 3.96, base + 4.03, material("metal"))
    for i in range(-5, 6):
        vmf.column(xy_add(rail, right, i * .17), .059, base + 3.18, base + 3.99, material("metal"))
    vmf.beam(xy_add(s_face, right, -.63), xy_add(s_face, right, .63), .15,
             base + 3.24, base + 4.83, material("glass"))
    for p in (north, south):
        q = xy_add(p, right, -.75 if p == north else .52)
        vmf.column(q, .12, base + 3.25, base + 4.86, material("wood"))
    # Voussoirs mark the blind relieving arch over the lintel.
    for i in range(11):
        offset0, offset1 = [(j / 11 - .5) * opening for j in (i, i + 1)]
        a, b = [xy_add(n_face, right, offset) for offset in (offset0, offset1)]
        z = base + 2.92 + .42 * (1 - ((offset0 + offset1) / opening) ** 2)
        vmf.beam(a, b, .16, z, z + .19, material("coping"))


def building_roof(vmf, poly, eave, tile, rise):
    outline = coords(poly.minimum_rotated_rectangle)
    edges = list(zip(outline, outline[1:] + outline[:1]))
    a, b = max(edges, key=lambda pair: math.dist(*pair))
    along = direction(a, b)
    n = -along[1], along[0]
    dots = lambda p: p[0] * n[0] + p[1] * n[1]
    bottom, top = sorted((min(map(dots, outline)), max(map(dots, outline))))
    if top - bottom < 1.7:
        return
    ridge = (top + bottom) / 2
    projection = lambda p: p[0] * along[0] + p[1] * along[1]
    low, high = min(map(projection, outline)) - 1, max(map(projection, outline)) + 1

    def xy(s, t):
        return (along[0] * s + n[0] * t, along[1] * s + n[1] * t)

    slope = min(.58, rise / (top - ridge))
    for start, end, side in ((bottom - 1, ridge, 1), (ridge, top + 1, -1)):
        mask = Polygon([xy(low, start), xy(high, start), xy(high, end), xy(low, end)])
        edge = bottom if side == 1 else top
        for ring in faces(poly.intersection(mask)):
            vmf.brush(ring, lambda p: eave + .12 + (dots(p) - edge) * side * slope,
                      eave - .06, tile, tile, 32)


def facade(vmf, poly, ground, levels, rv):
    p = coords(poly)
    for a, b in zip(p, p[1:] + p[:1]):
        length = math.dist(a, b)
        if length < 3.4:
            continue
        along = direction(a, b)
        normal = along[1], -along[0]
        mid = xy_add(a, along, length / 2)
        if not -72 < mid[0] < 43 or not -71 < mid[1] < 51:
            continue
        count = max(1, round(length / 2.65))
        for i in range(count):
            center = xy_add(a, along, length * (i + .5) / count)
            if not poly.buffer(.11).covers(Point(center)):
                continue
            outer = xy_add(center, normal, .035)
            for level in range(levels):
                door = i == 0 and level == 0
                z = ground + level * 2.75 + (.10 if door else 1.0)
                width, h = (.91, 2.12) if door else (.79, 1.16)
                left, right = [xy_add(outer, along, offset) for offset in (-width / 2, width / 2)]
                vmf.beam(left, right, .092, z - .065, z + h + .075, material("coping"))
                glazing = xy_add(outer, normal, .055)
                inner_a, inner_b = [xy_add(glazing, along, offset) for offset in (-width / 2 + .07, width / 2 - .07)]
                vmf.beam(inner_a, inner_b, .070, z, z + h,
                         material("wood" if door else ("shutter" if rv.random() < .24 else "glass")))
                if not door:
                    vmf.beam(left, right, .28, z - .092, z + .012, material("coping"), .052)
                    if level > 0 and length > 4.5 and rv.random() < .32:
                        terrace = xy_add(outer, normal, .26)
                        deck_l, deck_r = [xy_add(terrace, along, d) for d in (-.58, .58)]
                        vmf.beam(deck_l, deck_r, .56, z - .38, z - .29, material("coping"))
                        edge = xy_add(terrace, normal, .25)
                        rail_l, rail_r = [xy_add(edge, along, d) for d in (-.57, .57)]
                        vmf.beam(rail_l, rail_r, .058, z + .44, z + .49, material("metal"))
                        for k in range(-3, 4):
                            vmf.column(xy_add(edge, along, k * .18), .049, z - .30, z + .48, material("metal"))


def build_buildings(vmf, survey, portal_mask):
    data = load(survey.catastro)["buildings"]
    viewport = box(WORLD[0] + 4, WORLD[1] + 4, WORLD[2] - 4, WORLD[3] - 4)
    occupied = []
    palette = ["plaster_sand", "plaster_light", "plaster_rose", "plaster_ochre", "plaster_gray"]
    built = 0
    for building in data:
        poly = Polygon([local(p) for p in building["ring"]],
                       [[local(p) for p in ring] for ring in building.get("holes", [])])
        if not poly.is_valid:
            poly = make_valid(poly)
        if poly.area < 5 or not viewport.covers(poly):
            continue
        poly = poly.difference(portal_mask).simplify(.16, preserve_topology=True)
        rv = random.Random(building["id"])
        for footprint in get_parts(poly):
            if footprint.geom_type != "Polygon" or footprint.area < 4.5:
                continue
            center = footprint.representative_point()
            occupied.append(footprint)
            ground = survey.near(center.coords[0])
            # Sink foundations below the terrain mesh. A coarse terrain cell
            # can sit below the LiDAR samples around a footprint on a slope.
            bottom = min(-4, min(survey.near(p) for p in footprint.exterior.coords) - 2.8)
            levels = min(7, building["levels"])
            expected_eave = levels * 2.75 + .38
            p25, p50, p90 = [building.get(f"roof_{p}_m", 0) for p in ("p25", "p50", "p90")]
            good_lidar = building.get("roof_lidar_points", 0) >= 5 and p50 >= max(2, expected_eave * .48)
            eave = ground + (max(2.4, p25) if good_lidar else expected_eave)
            rise = min(3.1, max(.3, p90 - p25)) if good_lidar else 1.8
            plaster = material(rv.choice(palette))
            tile = material(rv.choice(("roof", "roof", "roof_aged")))
            for ring in faces(footprint):
                vmf.brush(ring, eave, bottom, tile, plaster, 32)
            if footprint.area >= 13 and rv.random() > .13:
                building_roof(vmf, footprint, eave, tile, rise)
            if survey.perimeter.distance(footprint) < 4.0 and footprint.area >= 18:
                levels_visible = min(levels, max(1, int((eave - ground + .59) / 2.75)))
                facade(vmf, footprint, ground, levels_visible, rv)
            built += 1
    return built, unary_union(occupied)


def build_props(vmf, survey, occupied):
    features = load(ROOT / "park-props.json")["features"]
    models = {
        "tree": ["santa_oliva/arbre_parc", "santa_oliva/arbre_parc_alt"],
        "bench": ["props_trainstation/benchoutdoor01a"],
        "lamp": ["props_c17/lamppost03a_off"],
    }
    rng = random.Random(1837)
    for item in features:
        kind = item.get("kind")
        if kind not in models or "center" not in item:
            continue
        p = survey.pixel(item["center"])
        if occupied.buffer(.6).contains(Point(p)):
            continue
        yaw = item.get("heading", rng.randrange(360))
        model = rng.choice(models[kind])
        if kind == "tree" and "portal" in item["id"]:
            model = "santa_oliva/olivera"
        vmf.entity("prop_static", (*p, survey.near(p) - .19),
                   model="models/" + model + ".mdl", angles=f"0 {yaw} 0",
                   solid="6" if kind != "tree" else "0", fademindist="-1", fademaxdist="0",
                   screenspacefade="0", disableshadows="0")
        if kind == "tree":
            # Only the trunk blocks players.
            vmf.column(p, .24, survey.near(p) - .35, survey.near(p) + 2.3, CLIP)


def build_skybox(vmf, survey):
    previous = vmf.transform
    vmf.transform = lambda p: tuple(c + v * UNITS / SKY_SCALE for c, v in zip(SKY_CAMERA, p))
    vmf.chamber((-7360, -7360, 7360, 7360), -92, 1250)
    vmf.entity("sky_camera", (0, 0, 0), scale=str(SKY_SCALE), fogenable="1",
               fogblend="1", fogstart="2300", fogend="11500", fogmaxdensity=".66",
               fogcolor="185 199 211", fogcolor2="164 187 207", fogdir="-1 1 0")
    z = survey.far

    def central_height(p):
        x, y = p
        edge = max(abs(x), abs(y))
        if edge >= 350:
            if abs(x) == 350:
                a, b = (x, -350), (x, 350)
                u = (y + 350) / 700
            else:
                a, b = (-350, y), (350, y)
                u = (x + 350) / 700
            return z(a) * (1 - u) + z(b) * u
        if edge <= 70:
            return min(-.75, survey.near(p) - .70)
        ratio = max(0, min(1, (edge - 120) / 200))
        return (survey.near(p) - .70) * (1 - ratio) + z(p) * ratio

    def tiles(x, y, xx, yy, elev, distant):
        q = [(x, y), (xx, y), (xx, yy), (x, yy)]
        for ids in ((0, 1, 2), (0, 2, 3)):
            ring = [q[i] for i in ids]
            a, b, c = ring
            za, zb, zc = [elev(p) for p in ring]
            dy1, dy2 = b[1] - a[1], c[1] - a[1]
            dx1, dx2 = b[0] - a[0], c[0] - a[0]
            det = dx1 * dy2 - dx2 * dy1
            gx = ((zb - za) * dy2 - (zc - za) * dy1) / det
            gy = (dx1 * (zc - za) - dx2 * (zb - za)) / det
            shade = "rock_hill" if distant and max(za, zb, zc) > 400 and math.hypot(gx, gy) > .24 else "hill"
            vmf.brush(ring, lambda p: za + gx * (p[0] - a[0]) + gy * (p[1] - a[1]),
                      -86, material(shade), NODRAW, 128)

    for y in range(-350, 350, 70):
        for x in range(-350, 350, 70):
            tiles(x, y, x + 70, y + 70, central_height, False)
    skyline = sorted((set(range(-7350, 7351, 1050)) | {-350, 350}) - {0})
    for y, yy in zip(skyline, skyline[1:]):
        for x, xx in zip(skyline, skyline[1:]):
            if x == -350 and y == -350:
                continue
            tiles(x, y, xx, yy, z, True)
    vmf.transform = previous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geo", type=Path, default=ROOT / "geodatos")
    parser.add_argument("--catastro", type=Path, help="extracto local de Catastro INSPIRE")
    parser.add_argument("--output", type=Path, default=ROOT / "ttt_santa_oliva.vmf")
    args = parser.parse_args()
    survey = Survey(args.geo)
    if args.catastro:
        survey.catastro = args.catastro
    else:
        survey.catastro = args.geo / "catastro_features.json"
    vmf = VMF()
    vmf.chamber(WORLD, -18, 70)
    build_terrain(vmf, survey)
    print(f"Terreno local: {len(vmf.detail)} brushes")
    for a, b in zip(survey.perimeter.exterior.coords, list(survey.perimeter.exterior.coords)[1:]):
        vmf.beam(a, b, .25, -13, 36, CLIP, .095)
    park_structures(vmf, survey)
    portal_mask = Polygon([survey.pixel(p) for p in [(553, 415), (580, 415), (581, 450), (553, 450)]])
    built, occupied = build_buildings(vmf, survey, portal_mask)
    print(f"Con parque y edificios: {len(vmf.detail)} brushes")
    build_portal(vmf, survey)
    build_props(vmf, survey, occupied)
    spawn = survey.pixel((369, 465))
    vmf.entity("info_player_start", (*spawn, survey.near(spawn) + .45), angles="0 35 0")
    vmf.entity("light_environment", (0, -6, 25), angles="0 130 0", pitch="-57",
               _light="255 239 217 400", _ambient="169 192 221 112",
               _lightHDR="255 239 217 345", _ambientHDR="169 192 221 104",
               SunSpreadAngle="6")
    vmf.entity("env_fog_controller", (0, -5, 25), fogcolor="176 189 200",
               fogcolor2="183 198 220", fogstart="4400", fogend="10000",
               fogmaxdensity=".33", fogenable="1", use_angles="0")
    build_skybox(vmf, survey)
    vmf.write(args.output)
    print(f"{args.output} | {built} partes catastrales | {len(vmf.detail)} brushes de detalle")


if __name__ == "__main__":
    main()
