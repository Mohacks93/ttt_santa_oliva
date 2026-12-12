"""Rebuild ttt_santa_oliva.vmf from the bundled metric surveys and traced features."""
import argparse
from bisect import bisect_right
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
# Shared sampled grid for the terrain and items resting against it.
TERRAIN_X = (-113, -97, -81, -65, -49, -41, -33, -25, -17, -9, -1, 7, 15, 23, 31, 39,
             55, 71, 87, 103, 119, 127)
TERRAIN_Y = (-120, -104, -88, -72, -64, -56, -48, -40, -32, -24, -16, -8, 0, 8, 16, 24,
             32, 40, 48, 64, 80, 96, 112, 120)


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


def terrain_triangles(x, y, xx, yy):
    a, b, c, d = (x, y), (xx, y), (xx, yy), (x, yy)
    if (x + y) // 4 % 2:
        return (a, b, d), (b, c, d)
    return (a, b, c), (a, c, d)


def terrain_plane(triangle, height):
    a, b, c = triangle
    za, zb, zc = [height(p) for p in triangle]
    dx1, dy1, dx2, dy2 = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
    det = dx1 * dy2 - dx2 * dy1
    gx = ((zb - za) * dy2 - (zc - za) * dy1) / det
    gy = (dx1 * (zc - za) - dx2 * (zb - za)) / det
    return lambda p: za + gx * (p[0] - a[0]) + gy * (p[1] - a[1])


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

    def brush(self, ring, top, bottom, top_material, side_material=None, light=16, underside=None):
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
            ((bottom[0], bottom[j], bottom[k]), underside or (NODRAW if top_material != SKY else SKY),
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
            scale = {"masonry": .29, "historic_brick": .37, "grass_dry": .57,
                     "hill": .72, "rock_hill": .85, "portal_pavers": .31}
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


def triangulate_region(border, holes, controls):
    """Constrained Delaunay surface with optional interior height samples."""
    levels = {p: z for ring in [border, *holes] for p, z in ring}
    area = Polygon([p for p, z in border], [[p for p, z in h] for h in holes])
    if not area.is_valid:
        raise ValueError(f"Invalid grade boundary {area}")
    cells = [tuple(coords(t)) for t in get_parts(constrained_delaunay_triangles(area))]
    for p, z in controls:
        if not area.contains(Point(p)) or area.boundary.distance(Point(p)) < .15:
            continue
        if min(math.dist(p, q) for q in levels) < .5:
            continue
        # Expand only through shared interior edges. Boundary segments remain fixed.
        cavity = {next(i for i, t in enumerate(cells) if Polygon(t).covers(Point(p)))}
        edges = {}
        def include(i):
            t = cells[i]
            for a, b in zip(t, t[1:] + t[:1]):
                if (b, a) in edges:
                    del edges[b, a]
                else:
                    edges[a, b] = True
        include(next(iter(cavity)))
        while True:
            for i, t in enumerate(cells):
                if i in cavity or not any((b, a) in edges for a, b in zip(t, t[1:] + t[:1])):
                    continue
                (x, y), (u, v), (r, s) = [(a - p[0], b - p[1]) for a, b in t]
                det = ((x*x + y*y) * (u*s - r*v) - (u*u + v*v) * (x*s - r*y)
                       + (r*r + s*s) * (x*v - u*y))
                if det > 1e-8:
                    include(i)
                    cavity.add(i)
                    break
            else:
                break
        cells = [t for i, t in enumerate(cells) if i not in cavity]
        cells.extend((a, b, p) for a, b in edges)
        levels[p] = z
    assert abs(sum(Polygon(t).area for t in cells) - area.area) < .00001
    for t in cells:
        yield Polygon(t), terrain_plane(t, levels.__getitem__)


class ParkSurface:
    """Independent grades joined at masonry faces, with no interpolation across drops."""
    bounds = (-49, -56, 31, 48)

    def __init__(self, survey):
        data = load(ROOT / "park-levels.json")
        self.profiles = {k: [(survey.pixel(r), *r[2:]) for r in rows]
                         for k, rows in data.items() if isinstance(rows, list) and isinstance(rows[0], list)}
        self.flights = data["flights"]
        def side(key, index=1):
            return [(row[0], row[index]) for row in self.profiles[key]]
        west, north, east = [side(k) for k in ("valles", "north", "terrace")]
        sw, lip, garraf = [side(k) for k in ("sw_return", "sw_edge", "garraf")]
        cheek, other = side("stair_west"), side("stair_east")
        planter = side("planter")
        inside = (west + north[1:] + east[1:2] + planter[1:] + east[7:] + cheek[1:]
                  + other[-2:] + garraf[1:] + sw[:0:-1])
        center = survey.pixel(survey.court["center"])
        radius = survey.court["radius_px"] * math.hypot(survey.affine[0][0], survey.affine[1][0])
        def circle(r, z):
            return [(xy_add(center, (math.cos(i*math.pi/12), math.sin(i*math.pi/12)), r), z)
                    for i in range(24)]
        inner, outer = circle(radius, 2.96), circle(radius + 1.15, 3.28)
        self.cells = list(triangulate_region(inside, [outer], side("park_points")))
        self.cells += list(triangulate_region(outer, [inner], []))
        self.cells.append((Polygon([p for p, z in inner]), lambda p: 2.96))
        # The northern planting strip runs between two diverging stone walls.
        bed = side("planter", 2) + [(p, z) for (p, _), (_, z) in
                                     zip(east[5:1:-1], side("planter", 2)[-2:0:-1])]
        self.cells += list(triangulate_region(bed, [], []))
        self.cells += list(triangulate_region(sw[3:] + lip[:2:-1], [], []))
        outline = (side("valles", 2) + side("north", 2)[1:] + side("terrace", 2)[1:]
                   + side("stair_east", 2) + side("garraf", 2)[1:] + side("sw_edge", 2)[-2::-1])
        x0, y0, x1, y1 = self.bounds
        xs = [x for x in TERRAIN_X if x0 <= x <= x1]
        ys = [y for y in TERRAIN_Y if y0 <= y <= y1]
        frame = ([(x, y0) for x in xs] + [(x1, y) for y in ys[1:]]
                 + [(x, y1) for x in xs[-2::-1]] + [(x0, y) for y in ys[-2:0:-1]])
        self.frame = frame
        outside = Polygon(frame, [[p for p, z in outline]])
        extra = side("paving_points")
        # Carry the surveyed grade across the carriageway, up to the hillside.
        road = survey.features["eje-valles"]
        for i in range(1, len(road)-1):
            p = road[i]
            dx, dy = direction(road[i-1], road[i+1])
            extra.append((xy_add(p, (-dy, dx), 4.35), survey.near(p)+.07))
        for x in xs[1:-1]:
            for y in ys[1:-1]:
                p = (x, y)
                if outside.contains(Point(p)) and outside.boundary.distance(Point(p)) > 2.3:
                    if min(math.dist(p, q) for q, z in extra) > 3.2:
                        extra.append((p, survey.near(p)))
        self.cells += list(triangulate_region([(p, survey.near(p)) for p in frame], [outline], extra))
        self.stairs = []
        for name, left, right in (("mirador", side("stair_west", 2)[::-1], other[3::-1]), ("suroeste", lip, sw)):
            z0, z1 = left[0][1], left[3][1]
            first, second = self.flights[name]
            rise = (z1 - z0) / (first + second)
            def cross(i, f):
                return [xy_add(e[i][0], (e[i+1][0][0] - e[i][0][0], e[i+1][0][1] - e[i][0][1]), f)
                        for e in (left, right)]
            for segment, count, offset in ((0, first, 0), (1, 1, first-1), (2, second, first)):
                # The last riser of each flight belongs to the landing.
                spans = max(1, count - 1)
                for i in range(spans):
                    a, b = cross(segment, i / spans)
                    d, c = cross(segment, (i + 1) / spans)
                    z = z0 + (offset + i + 1) * rise
                    self.stairs.append((Polygon([a, b, c, d]), lambda p, z=z: z))
        all_cells = self.cells + self.stairs
        self.tree = STRtree([g for g, plane in all_cells])
        self.planes = [plane for g, plane in all_cells]
        assert abs(sum(g.area for g, plane in all_cells) - box(*self.bounds).area) < 1e-5

    def sample(self, p):
        return max(self.planes[i](p) for i in self.tree.query(Point(p), predicate="intersects"))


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

        self.court = next(f for f in self.park if f["kind"] == "court")
        self.surface = ParkSurface(self)

    def pixel(self, p):
        return local([a * p[0] + b * p[1] + c for a, b, c in self.affine])

    def ground(self, p):
        if box(*self.surface.bounds).covers(Point(p)):
            return self.surface.sample(p)
        if hasattr(self, "outer_tree"):
            found = self.outer_tree.query(Point(p), predicate="intersects")
            if len(found):
                return self.outer_planes[found[0]](p)
        i = min(len(TERRAIN_X) - 2, bisect_right(TERRAIN_X, p[0]) - 1)
        j = min(len(TERRAIN_Y) - 2, bisect_right(TERRAIN_Y, p[1]) - 1)
        triangles = terrain_triangles(TERRAIN_X[i], TERRAIN_Y[j], TERRAIN_X[i + 1], TERRAIN_Y[j + 1])
        first, second = triangles
        triangle = first if Polygon(first).covers(Point(p)) else second
        return terrain_plane(triangle, self.near)(p)

    def zone_list(self):
        zones = []
        metres_per_pixel = math.hypot(self.affine[0][0], self.affine[1][0])
        materials = {"court": "court", "grass": "grass", "gravel": "saulo",
                     "terrace": "terrace", "footpath": "walk", "portal_paving": "portal_pavers",
                     "brick_paving": "walk_brick"}
        priorities = {"court": 0, "portal_paving": 0, "brick_paving": 0, "footpath": 1,
                      "terrace": 2, "grass": 3, "gravel": 4}
        for item in sorted(self.park, key=lambda p: priorities.get(p["kind"], 5)):
            if item["kind"] not in materials:
                continue
            if item["geometry"] == "circle":
                geom = Point(self.pixel(item["center"])).buffer(item["radius_px"] * metres_per_pixel, 6)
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
            if highway == "residential" and line.distance(Point(self.pixel((288, 478)))) < .6:
                line = LineString(self.features["eje-valles"])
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
    x0, y0, x1, y1 = survey.surface.bounds
    tiles = list(survey.surface.cells)
    # Connect a coarser outer ring to every surveyed vertex of the central frame.
    # Retain all playable faces, including the street edges.
    border = [(p, survey.near(p)) for p in survey.surface.frame]
    distant = [(x, y) for x in (-113, -89, -65, -41, -17, 7, 31, 55, 79, 103, 127)
               for y in range(-120, 121, 24) if not (x0 <= x <= x1 and y0 <= y <= y1)]
    outer = [(p, survey.near(p)) for p in coords(box(*WORLD))]
    for p in distant:
        if p not in [q for q, z in outer] and box(*WORLD).boundary.contains(Point(p)):
            outer.append((p, survey.near(p)))
    outer.sort(key=lambda pair: math.atan2(pair[0][1], pair[0][0]))
    controls = [(p, survey.near(p)) for p in distant if box(*WORLD).contains(Point(p))]
    for p in survey.surface.frame:
        x, y = p
        q = (x + 11*((x == x1)-(x == x0)), y + 11*((y == y1)-(y == y0)))
        if min(math.dist(q, a) for a, _ in controls) > 5:
            controls.append((q, survey.near(q)))
    outer_cells = list(triangulate_region(outer, [border], controls))
    survey.outer_tree = STRtree([g for g, _ in outer_cells])
    survey.outer_planes = [plane for _, plane in outer_cells]
    tiles.extend(outer_cells)
    for remaining, plane in tiles:
        x, y = remaining.centroid.coords[0]
        base = "grass_dry" if y > 45 or x < -55 else "saulo"
        if y > -13 and x < .88*y-26:
            base = "hill"
        candidates = sorted(spatial.query(remaining, predicate="intersects"))
        for index in candidates:
            part = remaining.intersection(shapes[index])
            if part.area < .012:
                continue
            if remaining.area - part.area < .012:
                part = remaining
            for ring in faces(part):
                vmf.brush(ring, plane, -16, material(zones[index][1]), NODRAW)
            remaining = remaining.difference(part)
            if remaining.is_empty:
                break
        for ring in faces(remaining):
            vmf.brush(ring, plane, -16, material(base), NODRAW)
    for polygon, plane in survey.surface.stairs:
        vmf.brush(coords(polygon), plane, -16, material("coping"), material("coping"))
    vmf.brush(coords(box(*WORLD)), -13, -17, NODRAW)


def profiled_wall(vmf, profile, width, rail=False):
    """Mitred sections share end faces and continuous coping elevations."""
    axes = [direction(a[0], b[0]) for a, b in zip(profile, profile[1:])]
    normals = []
    for u, v in zip([axes[0]] + axes, axes + [axes[-1]]):
        k = 1 + u[0]*v[0] + u[1]*v[1]
        normals.append((-(u[1]+v[1])/k, (u[0]+v[0])/k))
    for i, ((a, za, zb, ta), (b, zc, zd, tb)) in enumerate(zip(profile, profile[1:])):
        def section(w):
            return [xy_add(p, normals[j], sign*w/2) for p, j, sign in
                    ((a, i, 1), (a, i, -1), (b, i+1, -1), (b, i+1, 1))]
        def level(ring, low, high, mat):
            # Two planar triangles guarantee exact joints on a curved sloping wall.
            if abs(ta-tb) < .001:
                vmf.brush(ring, ta + high, ta + low, material(mat), underside=material(mat))
                return
            for idx in ((0, 1, 2), (0, 2, 3)):
                tri = [ring[j] for j in idx]
                line = terrain_plane(tri, dict(zip(ring, (ta, ta, tb, tb))).__getitem__)
                bottom = min(ta, tb)+low if mat == "masonry" else lambda p: line(p) + low
                vmf.brush(tri, lambda p: line(p)+high, bottom, material(mat), underside=material(mat))
        if rail:
            level(section(width), min(za,zb,zc,zd)-max(ta,tb)-.35, -.68, "masonry")
            level(section(width+.045), -.68, -.615, "coping")
            level(section(.09), -.075, 0, "metal")
            level(section(.055), -.40, -.35, "metal")
            n = math.ceil(math.dist(a, b)/1.32)
            for k in range(n+1):
                p = xy_add(a, axes[i], math.dist(a,b)*k/n)
                top = ta+(tb-ta)*k/n
                vmf.column(p, .074, top-.91, top, material("metal"))
        else:
            level(section(width), min(za, zb, zc, zd)-max(ta,tb)-.38, -.085, "masonry")
            level(section(width+.085), -.085, 0, "coping")


def steps(vmf, lower, upper, width, z0, z1, count, rail_sides=(-1, 1)):
    vec = upper[0] - lower[0], upper[1] - lower[1]
    for i in range(count):
        a = xy_add(lower, vec, i / count)
        b = xy_add(lower, vec, (i + 1) / count)
        z = z0 + (z1 - z0) * (i + 1) / count
        vmf.beam(a, b, width, z0 - .30, z, material("coping"))
    along = direction(lower, upper)
    normal = -along[1], along[0]
    for sign in rail_sides:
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
    height = survey.ground
    f = survey.features
    profiles = survey.surface.profiles
    for name in ("valles", "garraf", "sw_return", "planter", "stair_west", "stair_east"):
        profiled_wall(vmf, profiles[name], .39 if name in ("valles", "sw_return") else .43)
    profiled_wall(vmf, profiles["property_line"], .33)
    curve = profiles["terrace"]
    profiled_wall(vmf, curve[:8], .46)
    # Close the short north return where the upper walk meets the approach.
    profiled_wall(vmf, [(survey.pixel((571, 114)), 3.72, 3.72, 4.07), curve[0]], .40)
    profiled_wall(vmf, curve[7:], .46, rail=True)
    # Visible retaining face at the edge of the top landing towards Garraf.
    for a, b in zip(profiles["sw_edge"][3:], profiles["sw_edge"][4:]):
        vmf.beam(a[0], b[0], .16, min(a[2], b[2])-.27, min(a[1],b[1]), material("masonry"))


    a, b, c, d = f["pergola-parque"]
    deck = max(height(p) for p in (a, b, c, d))
    for left, right in ((a, d), (b, c)):
        vmf.beam(left, right, .16, deck + 2.55, deck + 2.74, material("metal"), .16)
        for t in (0, .5, 1):
            p = xy_add(left, (right[0] - left[0], right[1] - left[1]), t)
            vmf.column(p, .13, height(p) - .23, deck + 2.72, material("metal"))
    for index in range(49):
        t = index / 48
        left = xy_add(a, (d[0] - a[0], d[1] - a[1]), t)
        right = xy_add(b, (c[0] - b[0], c[1] - b[1]), t)
        vmf.beam(left, right, .15, deck + 2.74, deck + 2.85, material("wood"), .16)
    # Low, open half-ring of coping at the edge of the circular dance floor.
    center = survey.pixel(survey.court["center"])
    radius = survey.court["radius_px"] * math.hypot(survey.affine[0][0], survey.affine[1][0])
    for offset, z in ((.245, 3.12), (.735, 3.28)):
        for i in range(-4, 9):
            a, b = [xy_add(center, (math.cos(j*math.pi/12), math.sin(j*math.pi/12)), radius+offset)
                    for j in (i, i+1)]
            vmf.beam(a, b, .49, 2.71, z, material("coping"), .07)


def build_portal(vmf, survey):
    north = survey.pixel((565, 418))
    south = survey.pixel((570, 448))
    along = direction(south, north)
    right = along[1], -along[0]
    base = max(survey.near(north), survey.near(south))
    span = 4.12
    opening = 3.10
    n_face = xy_add(north, along, .057)
    s_face = xy_add(south, along, -.057)
    for lo, hi, outside in ((-span / 2, -opening / 2, "masonry"), (opening / 2, span / 2, "historic_brick")):
        center = (lo + hi) / 2
        a, b = [xy_add(p, right, center) for p in (south, north)]
        vmf.beam(a, b, hi - lo, base - 1.65, base + 2.80, material("plaster_sand"))
        for p in (s_face, n_face):
            pier = xy_add(p, right, center)
            vmf.beam(xy_add(pier, right, -(hi - lo) / 2), xy_add(pier, right, (hi - lo) / 2),
                     .23, base - 1.54, base + 2.80, material(outside))
            vmf.beam(xy_add(pier, right, -(hi - lo) / 2 - .025),
                     xy_add(pier, right, (hi - lo) / 2 + .025), .25,
                     base + 2.63, base + 2.82, material("coping"))
    vmf.brush(rectangle(south, north, span), base + 5.28, base + 2.82,
              material("plaster_light"), material("plaster_light"), underside=material("plaster_sand"))

    def face_stripe(p, x0, x1, z0, z1, width, mat):
        vmf.beam(xy_add(p, right, x0), xy_add(p, right, x1), width, base + z0, base + z1, material(mat))

    face_stripe(n_face, -span / 2, span / 2, 2.80, 5.31, .155, "historic_brick")
    for p in (n_face, s_face):
        face_stripe(p, -opening / 2 - .075, opening / 2 + .075, 2.61, 2.83, .20, "dark")
        for level, projection in ((5.14, .20), (5.24, .30)):
            face_stripe(p, -span / 2 - .04, span / 2 + .04, level, level + .075, projection, "historic_brick")
    for i in range(9):
        p = xy_add(south, along, (.5 + i) * math.dist(south, north) / 9)
        vmf.brush(rectangle(xy_add(p, right, -opening / 2), xy_add(p, right, opening / 2), .16),
                  base + 2.87, base + 2.64, material("dark"), underside=material("dark"))
    for i in (-1, 1):
        ridge_a, ridge_b = xy_add(south, along, -.21), xy_add(north, along, .21)
        edge_a = xy_add(ridge_a, right, i * (span + .45) / 2)
        edge_b = xy_add(ridge_b, right, i * (span + .45) / 2)
        def roof(p):
            off = abs((p[0] - south[0]) * right[0] + (p[1] - south[1]) * right[1])
            return base + 6.01 - .30 * off
        vmf.brush([ridge_a, edge_a, edge_b, ridge_b], roof, base + 5.25, material("roof_aged"),
                  underside=material("wood"))
    vmf.brush(rectangle(south, north, span + .19, .08), base + 5.34, base + 5.23,
              material("wood"), underside=material("wood"))

    # Projecting sill and dark frame of the south balcony.
    balcony = xy_add(s_face, along, -.37)
    face_stripe(balcony, -1.02, 1.02, 3.04, 3.18, .77, "coping")
    rail = xy_add(s_face, along, -.71)
    for level in (3.28, 4.07):
        face_stripe(rail, -.99, .99, level, level + .049, .052, "dark")
    for i in range(-6, 7):
        vmf.column(xy_add(rail, right, i * .16), .045, base + 3.16, base + 4.10, material("dark"))
    for hand in (-1, 1):
        a, b = [xy_add(p, right, hand * .98) for p in (rail, s_face)]
        vmf.beam(a, b, .050, base + 4.07, base + 4.12, material("dark"))
    face_stripe(s_face, -.81, .81, 3.19, 4.95, .18, "wood")
    front = xy_add(s_face, along, -.095)
    for x0, x1 in ((-.72, -.045), (.045, .72)):
        face_stripe(front, x0, x1, 3.30, 4.85, .048, "glass")
    for level in (3.89, 4.44):
        face_stripe(xy_add(front, along, -.023), -.73, .73, level, level + .044, .068, "wood")

    # A continuous segmented relieving arch over the rectangular north opening.
    for i in range(15):
        a, b = [xy_add(n_face, right, (j / 15 - .5) * opening) for j in (i, i + 1)]
        def arch_level(p):
            distance = (p[0] - n_face[0]) * right[0] + (p[1] - n_face[1]) * right[1]
            start = (a[0] - n_face[0]) * right[0] + (a[1] - n_face[1]) * right[1]
            end = start + math.dist(a, b)
            z0, z1 = [base + 2.88 + .39 * (1 - (2 * x / opening) ** 2) for x in (start, end)]
            return z0 + (z1 - z0) * (distance - start) / math.dist(a, b)

        vmf.brush(rectangle(a, b, .289), lambda p: arch_level(p) + .23, arch_level,
                  material("arch_brick"))

    # Narrow masonry stair against the adjoining house, leading to the
    # existing raised door. Keep its projection on the east jamb side.
    top = xy_add(xy_add(n_face, right, 2.14), along, .18)
    landing = xy_add(top, along, .72)
    mid_top = xy_add(landing, along, 1.42)
    mid_bottom = xy_add(mid_top, along, .37)
    foot = xy_add(mid_bottom, along, 1.64)
    foot_z = survey.ground(foot) - .11
    landing_z = base + 2.68
    mid_z = (foot_z + landing_z) / 2
    stair_width = .82
    steps(vmf, foot, mid_bottom, stair_width, foot_z, mid_z, 8, (-1,))
    steps(vmf, mid_top, landing, stair_width, mid_z, landing_z, 8, (-1,))
    vmf.beam(mid_top, landing, stair_width, foot_z - .34, mid_z - .22, material("plaster_sand"))
    vmf.beam(mid_top, mid_bottom, stair_width, foot_z - .34, mid_z, material("coping"))
    vmf.beam(top, landing, stair_width, foot_z - .34, landing_z, material("coping"))
    door_face = xy_add(n_face, along, .12)
    face_stripe(door_face, 1.77, 2.55, 2.68, 4.49, .24, "historic_brick")
    face_stripe(xy_add(door_face, along, .145), 1.84, 2.48, 2.73, 4.37, .095, "dark")
    face_stripe(door_face, 1.74, 2.57, 4.40, 4.51, .28, "coping")

    # The red heritage marker and the square bollard are both visible from Garraf.
    marker = xy_add(xy_add(s_face, along, -.30), right, -1.91)
    marker_z = survey.ground(marker)
    vmf.column(marker, .22, marker_z - .18, marker_z + 1.39, material("asphalt_red"))
    vmf.column(marker, .232, marker_z + 1.36, marker_z + 1.44, material("asphalt_red"))
    bollard = xy_add(xy_add(s_face, along, -.56), right, .46)
    bollard_z = survey.ground(bollard)
    vmf.column(bollard, .14, bollard_z - .16, bollard_z + .67, material("metal"))
    vmf.column(bollard, .158, bollard_z + .65, bollard_z + .72, material("coping"))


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
            distance_to_park = survey.perimeter.distance(footprint)
            plaster = material(rv.choice(palette))
            tile = material(rv.choice(("roof", "roof", "roof_aged")))
            pitched = footprint.area >= 13 and rv.random() > .13
            # Distant roofs keep their height and plan. Reserve the extra
            # ridge and slope planes for silhouettes around the playable park.
            if pitched and distance_to_park > 30:
                eave += rise * .57
                pitched = False
            for ring in faces(footprint):
                vmf.brush(ring, eave, bottom, tile, plaster, 32)
            if pitched:
                building_roof(vmf, footprint, eave, tile, rise)
            if distance_to_park < 4.0 and footprint.area >= 18:
                levels_visible = min(levels, max(1, int((eave - ground + .59) / 2.75)))
                facade(vmf, footprint, ground, levels_visible, rv)
            built += 1
    return built, unary_union(occupied)


def build_props(vmf, survey, occupied):
    features = load(ROOT / "park-props.json")["features"]
    models = {
        "tree": ["santa_oliva/arbre_parc", "santa_oliva/arbre_parc_alt"],
        "bench": ["santa_oliva/banc_llistons"],
        "lamp": ["santa_oliva/llum_difusor"],
        "swing": ["santa_oliva/gronxadors"],
    }
    rng = random.Random(1837)
    occupied_guard = occupied.buffer(.6)
    for item in features:
        kind = item.get("kind")
        if kind not in models or "center" not in item:
            continue
        p = survey.pixel(item["center"])
        if occupied_guard.contains(Point(p)):
            continue
        yaw = item.get("heading", rng.randrange(360))
        model = rng.choice(models[kind])
        if kind == "tree" and ("portal" in item["id"] or item["id"] == "arbol-porxo"):
            model = "santa_oliva/olivera"
        floor = survey.ground(p)
        add_prop(vmf, model, p, floor - .035, yaw)
        if kind in ("tree", "lamp"):
            width, height = (.24, 2.3) if kind == "tree" else (.096, 2.7)
            vmf.column(p, width, floor - .21, floor + height, CLIP)
        if kind == "bench":
            along = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
            a, b = [xy_add(p, along, distance) for distance in (-.87, .87)]
            vmf.beam(a, b, .34, floor - .16, floor + .47, CLIP)
    for key in ("vallado-juegos-norte", "vallado-juegos-sur"):
        build_fence(vmf, survey.features[key], survey)


def add_prop(vmf, model, p, z, yaw, pitch=0):
    vmf.entity("prop_static", (*p, z), model=f"models/{model}.mdl",
               angles=f"{pitch:.5f} {yaw:.5f} 0", solid="0", fademindist="-1",
               fademaxdist="0", screenspacefade="0", disableshadows="0")


def build_fence(vmf, points, survey):
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        d = direction(a, b)
        yaw = math.degrees(math.atan2(d[1], d[0]))
        i = 0.0
        while length - i >= .64:
            module = 2 if length - i >= 1.94 else 1
            end = min(i + module, length)
            left, right = xy_add(a, d, i), xy_add(a, d, end)
            p = xy_add(a, d, (i + end) / 2)
            dz = survey.ground(right) - survey.ground(left)
            pitch = -math.degrees(math.atan2(dz, math.dist(left, right)))
            add_prop(vmf, f"santa_oliva/tanca_{module}m", p, survey.ground(p) - .018, yaw, pitch)
            i = end
        # A continuous low collision strip follows the visible fence.
        z0, z1 = survey.ground(a), survey.ground(b)

        def slope(p):
            ratio = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / length
            return z0 + ratio * (z1 - z0)

        vmf.beam(a, b, .09, lambda p: slope(p) - .21, lambda p: slope(p) + .58, CLIP)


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

    for y in range(-350, 350, 100):
        for x in range(-350, 350, 100):
            tiles(x, y, x + 100, y + 100, central_height, False)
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
    vmf.entity("info_player_start", (*spawn, survey.ground(spawn) + .45), angles="0 35 0")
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
