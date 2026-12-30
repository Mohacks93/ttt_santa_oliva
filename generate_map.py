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
            # Hammer accepts convex brushes. Rejoin adjacent triangles on
            # the same plane, strictly preserving the outline and any holes.
            parts=list(get_parts(constrained_delaunay_triangles(polygon)))
            while parts:
                face=parts.pop()
                changed=True
                while changed:
                    changed=False
                    for i,adjacent in enumerate(parts):
                        if not face.touches(adjacent):
                            continue
                        merged=face.union(adjacent)
                        if (merged.geom_type=="Polygon" and not merged.interiors
                                and merged.equals(merged.convex_hull)):
                            face=merged.convex_hull
                            parts.pop(i)
                            changed=True
                            break
                if face.area>=.006:
                    yield coords(face)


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

    def entity(self, classname, origin=None, *, on_spawn=(), **keys):
        data = dict(id=self.id(), classname=classname, **keys)
        if origin is not None:
            data["origin"] = self.vector(self.transform(origin))
        fields = "".join(f' "{key}" "{value}"\n' for key, value in data.items())
        if on_spawn:
            fields += "connections\n{\n"
            for target, action, value in on_spawn:
                fields += f' "OnMapSpawn" "{target},{action},{value},0,-1"\n'
            fields += "}\n"
        self.entities.append("entity\n{\n" + fields + "}\n")

    def brush(self, ring, top, bottom, top_material, side_material=None, light=16, underside=None):
        if len(ring) < 3:
            return
        loop = Polygon(ring).simplify(.001 if bottom == -16 else .014, preserve_topology=True)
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
            finish = side_material(a,ring[n]) if callable(side_material) else side_material
            sides.append(((top[i], top[n], bottom[n]), finish, (*along, 0), (0, 0, -1)))
        output = [f'solid\n{{\n "id" "{uid}"\n']
        for plane, mat, u, v in sides:
            scale = {"asfalt_garraf": .101, "panot": .069, "panot_sud": .1,
                     "vorada": .124, "vorada_plana": .124, "formigo": .147,
                     "pas_roig": .108, "llamborda_nord": .115, "ratlla": .156, "carril": .156, "franja": .125, "llamborda": .125, "vorera": .1275, "masonry": .041, "historic_brick": .37, "grass_dry": .107,
                     "grass": .052,"prat_jocs": .052,"saulo": .055,"asphalt": .136,"court": .128,
                     "terrace": .089,"walk": .066,"vial": .134,"coping": .071,
                     "hill": .72, "rock_hill": .85, "portal_pavers": .31, "maons": .08875,
                     "paredat": .09175, "espiga": .188, "llambordi": .376}
            axis_scale = scale.get(mat.rsplit("/", 1)[-1], .38)
            if mat.startswith(material("trepig_")) or mat == material("escocell"):
                axis_scale = .104  # match a 1024-pixel tile with grass at 2048 x .052
            if mat in (material("franja"),material("llamborda"),material("vorera")) and u==(1,0,0):
                # Lay pavers parallel to the street, including the continuous pale strips.
                u,v = (.932,-.362,0),(-.362,-.932,0)
            if mat in (material("panot"),material("panot_sud"),material("vorada")) and u==(1,0,0):
                u,v = (.873,.48775,0),(.48775,-.873,0)
            if mat == material("llosa"):
                # Orient transverse joints to the two alignments of the diagonal paths.
                u = (.956,-.293,0) if plane[0][1] < -4 else (.762,-.648,0)
                if plane[0][1] < -28:  # Path behind the trees on Carrer del Garraf.
                    u = (.858,.514,0)
                v = (u[1],-u[0],0)
                axis_scale = .069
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
            self.brush(rectangle(a, b, width, extension), high, low, mat, underside=mat)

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
        ramp = side("ramp")
        # The lower approach and the upper landing are shared edges, open at both ends.
        first = 2
        landing = first + len(ramp)
        inside = (west + north[1:] + east[1:first+1] + ramp + east[landing+1:] + cheek[1:]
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
        # Match both sides of each transverse section to the same level.
        # The separating wall ends before the landing rather than crossing it.
        edge = side("ramp", 2)
        for i in range(len(ramp)-1):
            section = edge[i:i+2] + east[first+i:first+i+2][::-1]
            self.cells += list(triangulate_region(section, [], []))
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
        # The player can now cross the full red strip and the asphalt to
        # either side. Keep the initial survey for ground and building LOD.
        north = data["north_player_clip"]["extension"]
        self.player_boundary = self.perimeter.union(Polygon([self.pixel(p) for p in north]))
        apron = Polygon([self.pixel(p) for p in data["portal_player_clip"]["extension"]])
        self.player_boundary = self.player_boundary.union(apron)
        if self.player_boundary.geom_type != "Polygon" or self.player_boundary.interiors:
            raise ValueError("El límite del paso norte debe formar un único anillo cerrado")
        self.near = Elevations(directory / "terrain-icgc.json")
        self.far = Elevations(directory / "terrain-far.json")
        self.park = load(ROOT / "park-features.json")["features"]
        self.features = {
            entry["id"]: [self.pixel(p) for p in entry.get("points", [])] for entry in self.park
        }

        self.court = next(f for f in self.park if f["kind"] == "court")
        self.surface = ParkSurface(self)
        self.valles = LineString(self.features["eje-valles"])
        self.edge = LineString([r[0] for r in self.surface.profiles["valles"]])

    def verge(self, p):
        # Keep trunks on the strip observed between the kerb and park wall.
        station = self.edge.project(Point(p))
        a = self.edge.interpolate(station).coords[0]
        b = self.valles.interpolate(self.valles.project(Point(a))).coords[0]
        return xy_add(a,direction(a,b),.72 if station>18 else 1.30)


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

    def footprints(self):
        for name, pos, w, h in load(ROOT / "park-wear.json"):
            yield name, self.pixel(pos), w, h

    def wear_zones(self):
        # The baked grass/soil transition finishes inside these faces.
        for name, p, w, h in self.footprints():
            # Four cuts are enough. Keep every detail edge in the material
            # and avoid a fan of tiny terrain triangles around each patch.
            x,y = p
            yield box(x-.90*w,y-.90*h,x+.90*w,y+.90*h), name

    def play_wear(self):
        return unary_union([poly for poly, name in self.wear_zones()])

    def zone_list(self):
        zones = []
        metres_per_pixel = math.hypot(self.affine[0][0], self.affine[1][0])
        materials = {"court": "court", "grass": "grass", "gravel": "saulo",
                     "terrace": "terrace", "footpath": "walk", "portal_paving": "llambordi",
                     "brick_paving": "espiga", "dry_grass": "prat_jocs"}
        from escalera_sw import tree_pit
        from viales import street_zones
        px=self.pixel
        def paving(points,name):
            zones.append((Polygon([px(p) for p in points]),name))
        zones.append((tree_pit(self),"escocell"))
        ramp = self.surface.profiles["ramp"]
        inner = self.surface.profiles["terrace"][2:2+len(ramp)]
        zones.append((Polygon([p[0] for p in ramp+inner[::-1]]),"terrace"))
        # The threshold and the continuous brick course predate the apron infill.
        # Fit the junction to the axis of the covered passage, not the road buffer.
        zones.append((Polygon(self.features["pavimento-del-porxo"]),"llambordi"))
        zones.append((Polygon(self.features["banda-roja-garraf"]),"espiga"))
        paving(((557,459),(571,456),(577,463),(581,474),(574,478),(557,479)),"espiga")
        paving(((576,457),(672,453),(672,468),(585,470)),"llamborda")
        paving(((585,436),(673,435),(673,479),(588,477)),"espiga")
        zones.extend(street_zones(self))
        zones.extend(self.wear_zones())
        priorities = {"court": 0, "portal_paving": 0, "brick_paving": 0, "footpath": 1,
                      "terrace": 2, "grass": 3, "dry_grass": 4, "gravel": 5}
        for item in sorted(self.park, key=lambda p: priorities.get(p["kind"], 5)):
            if item["kind"] not in materials or item["kind"] in ("portal_paving", "brick_paving"):
                continue
            if item["geometry"] == "circle":
                geom = Point(self.pixel(item["center"])).buffer(item["radius_px"] * metres_per_pixel, 6)
            else:
                geom = Polygon(self.features[item["id"]])
            finish = "llosa" if item["id"].startswith("paseo-diagonal-") else materials[item["kind"]]
            zones.append((geom,finish))
        # Creu Reial. The OSM axis is offset towards the benches. Trace the
        # shared paving from the photographs and the door line of the corner.
        head,end = self.pixel((583,463)), self.pixel((651,632))
        along = direction(head,end)
        normal = (-along[1],along[0])
        def course(lo,hi):
            return Polygon([xy_add(p,normal,k) for p,k in
                            ((head,lo),(head,hi),(end,hi),(end,lo))])
        for lo,hi,surface in ((-.095,.095,"franja"),(-1.43,-1.27,"franja"),(1.27,1.43,"franja"),
                              (-1.27,1.27,"llamborda"),(-2.51,2.95,"vorera")):
            zones.append((course(lo,hi),surface))

        zones.append((Polygon([self.pixel(p) for p in ((549,457),(580,454),(600,467),
                                                       (578,497),(558,505),(535,484))]),"portal_pavers"))
        zones.append((Polygon([self.pixel(p) for p in ((575,493),(593,524),(535,558),
                                                       (512,515),(551,493))]),"terrace"))
        road_group = {}
        visible = box(*WORLD)
        for road in load(self.directory / "osm_features.json")["streets"]:
            line = LineString([local(p) for p in road["line"]]).simplify(.18)
            if not line.intersects(visible) or line.distance(self.perimeter)>50:
                continue
            tags = road["tags"]
            highway = tags.get("highway")
            if highway == "residential" and line.distance(Point(self.pixel((288, 478)))) < .6:
                # The mapped axis on the bend is close to the raised park.
                # Follow the observed asymmetric carriageway and tree strip.
                road = self.features["eje-valles"]
                verge = []
                for i,p in enumerate(road):
                    u,v = direction(road[max(0,i-1)],road[min(len(road)-1,i+1)])
                    shift = 0 if i<4 or i>13 else min(1.08,max(0,4.14-self.edge.distance(Point(p))))
                    verge.append(xy_add(p,(-v,u),shift))
                line = LineString(verge)
                road_group.setdefault("formigo",[]).append(line.buffer(2.32,6,cap_style="flat"))
                road_group.setdefault("walk",[]).append(line.buffer(3.42,6))
                continue
            paved = tags.get("surface") in ("paved", "paving_stones", "concrete", "asphalt")
            if highway in ("footway", "path", "steps", "track", "cycleway") and not paved:
                key, width = "saulo", 1.7
            elif highway in ("pedestrian", "living_street", "footway", "steps"):
                key, width = "terrace", 3.8 if highway != "footway" else 1.75
            else:
                key, width = "asphalt", 6.05 if highway == "residential" else 5.2
            # Limit secondary street detail to the approaches visible from the park.
            if line.distance(self.perimeter)>15:
                line=line.simplify(.65)
            road_group.setdefault(key, []).append(line.buffer(width / 2, 3, cap_style="flat"))
            if key == "asphalt" and line.distance(self.perimeter) < 14:
                road_group.setdefault("walk", []).append(line.buffer(width / 2 + 1.05, 6))
        priority = ["formigo","vial", "asphalt", "terrace", "walk", "saulo"]
        zones.extend((unary_union(road_group[k]).simplify(.37), k) for k in priority if k in road_group)
        paving(((257,418),(270,387),(294,351),(303,356),(281,395),(270,422)),"formigo")
        return zones


def build_terrain(vmf, survey):
    zones = survey.zone_list()
    shapes = [shape for shape, _ in zones]
    spatial = STRtree(shapes)
    x0, y0, x1, y1 = survey.surface.bounds
    # The upper terrace owns riser 21. Its front edge must render in addition
    # to blocking traces. Keep the remaining internal triangulation faces hidden.
    seam = LineString([survey.surface.profiles[k][0][0] for k in ("stair_west","stair_east")])
    portal_apron = Polygon(survey.features["banda-roja-garraf"]).buffer(.38)
    def edge_finish(a,b):
        if seam.distance(Point(a)) < .002 and seam.distance(Point(b)) < .002:
            return material("coping")
        return NODRAW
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
        # Fine overlays can lose a sliver during BSP plane quantisation. Keep
        # a grade-following base under the full, uncut original street cell.
        if any(zones[i][1]=="asfalt_garraf" and remaining.intersection(shapes[i]).area>.04
               for i in candidates):
            for ring in faces(remaining):
                vmf.brush(ring,lambda p: plane(p)-.022,-16,material("asfalt_garraf"),NODRAW)
        elif remaining.intersects(portal_apron):
            for ring in faces(remaining):
                vmf.brush(ring,lambda p: plane(p)-.018,-16,material("espiga"),NODRAW)
        for index in candidates:
            part = remaining.intersection(shapes[index])
            if part.area < .012:
                continue
            if remaining.area - part.area < .012:
                part = remaining
            for ring in faces(part):
                name=zones[index][1]
                if name in ("vorada","panot","panot_sud"):
                    # Taper the kerb down at the two pedestrian crossings.
                    x1,x2=[survey.pixel(p)[0] for p in ((318,580),(550,466))]
                    def raised(p):
                        return plane(p)+.091*max(0,min(1,(p[0]-x1)/2,(x2-p[0])/3))
                    pavement=Polygon(ring)
                    # Cut precisely at the four break points to keep coplanar
                    # tops and identical heights at shared vertices.
                    limits=[-300,x1,x1+2,x2-3,x2,300]
                    for left,right in zip(limits,limits[1:]):
                        if left<pavement.bounds[2] and right>pavement.bounds[0]:
                            for slab in faces(pavement.intersection(box(left,-300,right,300))):
                                vmf.brush(slab,raised,-16,material(name),material("vorada"))
                else:
                    vmf.brush(ring, plane, -16, material(name), edge_finish if name=="terrace" else NODRAW)
            remaining = remaining.difference(part)
            if remaining.is_empty:
                break
        for ring in faces(remaining):
            vmf.brush(ring, plane, -16, material(base), NODRAW)
    for polygon, plane in survey.surface.stairs:
        vmf.brush(coords(polygon), plane, -16, material("coping"), material("grao" if polygon.centroid.x < -10 else "coping"))
    vmf.brush(coords(box(*WORLD)), -13, -17, NODRAW)


def profiled_wall(vmf, profile, width, rail=False, finish="masonry"):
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
                bottom = min(ta, tb)+low if mat in ("masonry","tapia") else lambda p: line(p) + low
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
            level(section(width), min(za, zb, zc, zd)-max(ta,tb)-.38, -.085, finish)
            level(section(width+.085), -.085, 0, "coping")


BED_Z=7.595


def porxo_garden(vmf, s):
    """The stone planting pocket between the sidewalk, stair cheek and pier."""
    px=s.pixel
    lip=[(517,438),(517,450),(527,453.5),(555.9,448),(552,425),(534,433)]
    pts=[px(p) for p in lip]
    axis=direction(pts[2],pts[3])
    cap=BED_Z+.138
    for ring in faces(Polygon(pts)):
        vmf.brush(ring,BED_Z,5.93,material("terra_jardi"),material("masonry"))
    # Share the corner with the existing stair cheek and return against the chapel.
    profiled_wall(vmf,[(p,5.99,5.99,cap) for p in pts[1:4]],.285)
    profiled_wall(vmf,[(p,7.23,7.32,cap) for p in pts[4:]+pts[:1]],.26)
    rng=random.Random(1877)
    def plant(name,x,y):
        add_prop(vmf,"santa_oliva/"+name,px((x,y)),BED_Z-.029,rng.randrange(360))
    for row in (((521,439),(525,438),(529,437),(534,436),(538,434),(542,433),
                 (546,431),(550,430)),((521,443),(525,442),(529,441.5),(533,440),
                 (537,439),(541,438),(550,435),(551,440))):
        for x,y in row:
            plant("llorer_jardi",x,y)
    for x,y in ((528,445),(533,444),(538,442)):
        add_prop(vmf,"santa_oliva/matoll",px((x,y)),BED_Z-.34,rng.randrange(360))
    for j in range(3):
        for i in range(12):
            x=520+i*2.88+(j%2)*1.12
            y=min(448.5+.34*(x-520),450.6-.187*(x-527))-j*2.7
            if (x-546)**2+(y-441)**2>5 and x<553:
                name="gerani_vermell" if (i//2+j)%3 else "gerani_rosat"
                plant(name,x+rng.uniform(-.35,.35),y+rng.uniform(-.35,.35))
    for a,b,n in ((pts[1],pts[2],3),(pts[2],pts[3],2)):
        u=direction(a,b)
        for i in range(n):
            pos=xy_add(xy_add(a,u,.277+.765*i),(u[1],-u[0]),.189)
            street_prop(vmf,"heura_penjant",pos,cap-.015,u)
    # Thin visitor information marker. The traffic mirror has its own post.
    q=px((557.25,451))
    street_prop(vmf,"fita_turisme",q,s.ground(q),axis)
    vmf.column(q,.11,s.ground(q)-.1,s.ground(q)+1.62,CLIP)


def valles_furniture(vmf,s):
    px=s.pixel
    axis=direction(px((609,117)),px((604,156)))
    along=direction(px((540,107)),px((581,107)))
    from font_valles import build_fountain
    # Mestre Joan Llongueras. Sidewalk services stand to the east of the free path.
    build_fountain(vmf,s,(622.29,123.34),(603,120.8))
    for name,x,y,rot,width,h in (
        ("senyal_doble",587.9,111.7,(-along[0],-along[1]),.076,3.35),
        ("fanal_nord",614,129,axis,.12,4.14),("fanal_nord",611,149,axis,.12,4.14),
        ("plafo_parc",628.55,116.5,(-.92,-.392),.16,1.52)):
        q=px((x,y))
        z=s.ground(q)
        street_prop(vmf,name,q,z,rot)
        vmf.column(q,width,z-.1,z+h,CLIP)
    # The north face carries the information panel, the west face the doors.
    wall=[px(p) for p in ((637,118),(628,118),(620,141),(612,163),(604,188))]
    profiled_wall(vmf,[(q,s.ground(q),s.ground(q),s.ground(q)+cap)
                       for q,cap in zip(wall,(1.28,1.53,1.22,.93,.62))],.38)
    u=direction(wall[1],wall[2])
    q=xy_add(xy_add(wall[1],u,2.77),(u[1],-u[0]),.188)
    street_prop(vmf,"armari_font",q,s.ground(q)+.68,u)
    # Dense evergreen hedge in front of the cane breaks, clear of the street.
    rng=random.Random(599)
    for i in range(58):
        q=s.valles.interpolate(s.valles.length-4.9-i*.79)
        t=s.valles.interpolate(s.valles.length-4.8-i*.79)
        u=direction(q.coords[0],t.coords[0])
        pos=xy_add(q.coords[0],(-u[1],u[0]),4.08+rng.uniform(-.135,.17))
        add_prop(vmf,"santa_oliva/llorer_jardi",pos,s.ground(pos)-rng.uniform(.29,.50),i*77%360)
    # The east wall runs into a rocky planted bank. Fill its sloping interior.
    back=[px(p) for p in ((642,133),(636,148),(628,173),(616,192))]
    wall=wall[1:]
    raised=(1.436,1.126,.836,.526)
    for i in range(3):
        a,b,c,d=wall[i],wall[i+1],back[i+1],back[i]
        z={a:s.ground(a)+raised[i], b:s.ground(b)+raised[i+1],
           c:s.ground(c)+.042, d:s.ground(d)+.042}
        for tri in ((a,b,d),(d,b,c)):
            vmf.brush(tri,terrain_plane(tri,z.__getitem__),4.64,material("terra_jardi"),material("masonry"))
        u=direction(a,b)
        for j,t in enumerate((.22,.77)):
            p=xy_add(a,u,math.dist(a,b)*t)
            pos=xy_add(p,(-u[1],u[0]),.90)
            add_prop(vmf,"santa_oliva/llorer_jardi",pos,z[a]+t*(z[b]-z[a])-.30,(i*2+j)*93%360)
    # End the bed against the short wall beside the cycle stands.
    a,b,c=px((637,118)),wall[0],back[0]
    z={a:s.ground(a)+1.16,b:s.ground(b)+raised[0],c:s.ground(c)+.042}
    vmf.brush((a,b,c),terrain_plane((a,b,c),z.__getitem__),4.64,material("terra_jardi"),material("masonry"))
    for x,y in ((557,123),(561,122),(565,121),(569,120),(573,119),(577,119),(582,118),(584,126)):
        q=px((x,y))
        add_prop(vmf,"santa_oliva/matoll",q,s.ground(q)-.086,y*39%360)
    for x,y in ((590.5,114.4),):
        q=px((x,y))
        z=s.ground(q)
        vmf.column(q,.131,z-.1,z+.78,material("metal"))
        vmf.column(q,.139,z+.74,z+.785,material("metal"))
    from viales import detail
    detail(vmf,s)


def park_structures(vmf, survey):
    height = survey.ground
    f = survey.features
    profiles = survey.surface.profiles
    for name in ("valles", "garraf", "sw_return", "stair_west", "stair_east"):
        profiled_wall(vmf, profiles[name][:4] if name=="sw_return" else profiles[name], .39 if name in ("valles", "sw_return") else .43)
    profiled_wall(vmf, profiles["property_line"], .38, finish="tapia")
    curve = profiles["terrace"]
    # The two faces meet at the mitre, with no opening under the cap.
    north=[(*node,cap) for node,cap in zip(profiles["north"],(4.47,5.04,5.63))]
    upper = 2 + len(profiles["ramp"])
    profiled_wall(vmf, north+curve[1:upper], .40)
    profiled_wall(vmf, profiles["ramp"]+curve[upper+1:upper+3], .39)
    valles_furniture(vmf,survey)
    porxo_garden(vmf,survey)
    for side in ("west","east"):
        add_prop(vmf,"santa_oliva/passama_"+side,profiles["stair_"+side][3][0],3.68,0)
    profiled_wall(vmf, curve[upper+2:], .46, rail=True)
    from escalera_sw import build_sw
    build_sw(vmf, survey)

    a, b, c, d = f["pergola-parque"]
    deck = max(height(p) for p in (a, b, c, d))
    for left, right in ((a, d), (b, c)):
        vmf.beam(left, right, .16, deck + 2.55, deck + 2.74, material("metal"), .16)
        for t in (0, .5, 1):
            p = xy_add(left, (right[0] - left[0], right[1] - left[1]), t)
            vmf.column(p, .13, height(p) - .23, deck + 2.72, material("metal"))
    u,v=direction(a,b),direction(a,d)
    mid=((a[0]+c[0])/2,(a[1]+c[1])/2)
    for i in range(10):
        p=xy_add(mid,v,(i-4.5)*1.20)
        vmf.beam(xy_add(p,u,-2.445),xy_add(p,u,2.445),.067,deck+2.716,deck+2.811,material("metal"))
    for i in range(5):
        p=xy_add(mid,u,(i-2)*1.20)
        vmf.beam(xy_add(p,v,-5.43),xy_add(p,v,5.43),.065,deck+2.74,deck+2.811,material("metal"))
    for i in range(9):
        for j in range(4):
            p=xy_add(xy_add(mid,v,(i-4)*1.20),u,(j-1.5)*1.20)
            street_prop(vmf,"gelosia_pergola",p,deck+2.815,u if (i+j)%2 else v)
    # Low, open half-ring of coping at the edge of the circular dance floor.
    center = survey.pixel(survey.court["center"])
    radius = survey.court["radius_px"] * math.hypot(survey.affine[0][0], survey.affine[1][0])
    for offset, z in ((.245, 3.12), (.735, 3.28)):
        for i in range(-4, 9):
            a, b = [xy_add(center, (math.cos(j*math.pi/12), math.sin(j*math.pi/12)), radius+offset)
                    for j in (i, i+1)]
            vmf.beam(a, b, .49, 2.71, z, material("coping"), .07)


def build_portal(vmf, survey):
    north, south = survey.pixel((565,418)), survey.pixel((570,448))
    along = direction(south,north)
    right = along[1], -along[0]
    left = -right[0], -right[1]
    base = max(survey.near(north), survey.near(south))
    n_face = xy_add(north,along,.057)
    s_face = xy_add(south,along,-.057)
    west, east = -2.37,2.06
    # Ground floor. Clear span retained from the survey, wider freestanding pier.
    for lo,hi,mat in ((west,-1.55,"paredat"),(1.55,east,"maons")):
        center = (lo+hi)/2
        a,b = [xy_add(p,right,center) for p in (south,north)]
        vmf.beam(a,b,hi-lo,base-1.6,base+2.84,material("maons" if lo<0 else "arrebossat"))
        if lo < 0:
            vmf.beam(xy_add(south,right,west+.09),xy_add(north,right,west+.09),
                     .22,base-1.54,base+6.32,material("paredat"))
        for p in (s_face,n_face):
            def stripe(x0,x1,z0,z1,width,finish):
                vmf.beam(xy_add(p,right,x0),xy_add(p,right,x1),
                         width,base+z0,base+z1,material(finish))
            stripe(lo,hi,-1.54,6.20 if lo<0 else 2.84,.22,mat)
            edge = -1.55 if lo<0 else 1.55
            stripe(edge-.096,edge+.096,-.52,2.63,.24,"maons")
            for i in range(3):
                w = .152+.023*i
                stripe(edge-w,edge+w,2.63+i*.068,2.698+i*.068,.27+.033*i,"maons")
    axis = [xy_add(p,right,(west+east)/2) for p in (south,north)]
    vmf.brush(rectangle(*axis,east-west),base+6.26,base+2.82,
              material("cal"),material("cal"),underside=material("cal"))
    for p,sign in ((s_face,-1),(n_face,1)):
        def band(x0,x1,z0,z1,width,mat):
            vmf.beam(xy_add(p,right,x0),xy_add(p,right,x1),width,
                     base+z0,base+z1,material(mat))
        if sign>0:
            band(-1.88,east,2.81,6.25,.236,"maons")
        else:
            band(1.93,2.07,2.75,6.26,.084,"cal")
        for i in range(2):
            band(-1.54,1.54,2.63+i*.097,2.729+i*.097,.217-i*.013,"dark")
        for i in range(3):
            band(west-.021,east+.02,6.04+i*.082,6.124+i*.082,.22+i*.056,"maons")
        cornice = xy_add(xy_add(p,right,(west+east)/2),along,sign*.08)
        street_prop(vmf,"cornisa_porxo",cornice,base+6.286,right if sign<0 else left)
    for i in range(7):
        p = xy_add(south,along,(.5+i)*math.dist(south,north)/7)
        vmf.beam(xy_add(p,right,-1.55),xy_add(p,right,1.55),.157,
                 base+2.656,base+2.846,material("dark"))
    vmf.brush(rectangle(*axis,east-west+.12,.19),base+6.36,base+6.25,
              material("roof_aged"),material("maons"),underside=material("maons"))
    # Align to the edge of the plaster, with the ironwork just outside the glass.
    street_prop(vmf,"finestral_porxo",xy_add(s_face,right,.285),base+3.095,right)
    street_prop(vmf,"arc_descarrega",xy_add(n_face,along,.122),base+2.906,left)
    joint = [survey.pixel(p) for p in ((574,417.3),(582.1,417.3),(582.1,439.8),(579,445.4))]
    vmf.brush(joint,base+6.33,base-1.6,material("roof_aged"),material("maons"))

    # Two flights parallel to the adjoining house, including the closed spandrel.
    top = survey.pixel((578.35,417.08))
    foot = survey.pixel((578.35,389.94))
    up = direction(foot,top)
    out = up[1],-up[0]
    z = survey.ground(foot)-.031
    def step_pos(x,offset=0):
        return xy_add(xy_add(foot,up,x),out,offset)
    for start,end,low,high,count in ((0,1.92,0,1.44,8),(1.92,2.44,1.44,1.44,1),
                                    (2.44,4.36,1.44,2.88,8),(4.36,5.08,2.88,2.88,1)):
        for i in range(count):
            a,b = [step_pos(start+(end-start)*k/count) for k in (i,i+1)]
            tread = z+low+(high-low)*(i+1)/count
            vmf.beam(a,b,1.15,z-.41,tread-.102,material("cal"))
            vmf.beam(a,b,1.212,tread-.112,tread,material("grao"),.014)
        def rail(p):
            x = (p[0]-foot[0])*up[0]+(p[1]-foot[1])*up[1]
            return z+.963+low+(x-start)*(high-low)/(end-start)
        vmf.beam(step_pos(start,.566),step_pos(end,.566),.053,lambda p:rail(p)-.87,rail,CLIP)
    street_prop(vmf,"barana_escala",step_pos(0,.567),z,up)
    street_prop(vmf,"armari_escala",step_pos(4.14,.582),z+.526,up)
    street_prop(vmf,"porta_capella",step_pos(5.045),z+2.88,out)
    for i in range(3):
        street_prop(vmf,"peu_paret",step_pos(-3.64+3.3*i,-.508),z-.045,up)
    lamp = xy_add(xy_add(south,along,1.05),right,-1.538)
    street_prop(vmf,"aplic_porxo",lamp,base+2.42,along)
    for x,y in ((-.85,1.26),(.14,4.12)):
        center = xy_add(xy_add(south,along,y),right,x)
        vmf.entity("light",(*center,base+2.12),_light="255 236 210 14",
                   _fifty_percent_distance="68",_zero_percent_distance="156")
    for side in (-1,1):
        p = xy_add(xy_add(south,along,2.18+side*.64),right,1.304*side)
        floor = survey.ground(p)
        street_prop(vmf,"test_porxo",p,floor-.026,right)
        vmf.column(p,.322,floor-.12,floor+.49,CLIP)
    for x,y in ((-.714,.82),(.17,.95),(-.343,4.08)):
        p = xy_add(xy_add(south,right,x),along,y)
        street_prop(vmf,"registre",p,survey.ground(p)+.009,right)
    # Cast-iron fountain against the adjoining house, facing Garraf.
    face = direction(survey.pixel((582,440)), survey.pixel((608,440)))
    tap = xy_add(xy_add(south,right,2.84),along,.75)
    level = survey.ground(tap)
    street_prop(vmf,"font_porxo",tap,level,face)
    rim = xy_add(tap,(face[1],-face[0]),.155)
    vmf.beam(xy_add(rim,face,-.29),xy_add(rim,face,.29),.64,level-.16,level+.525,CLIP)
    vmf.beam(xy_add(tap,face,-.18),xy_add(tap,face,.18),.31,level+.495,level+1.22,CLIP)
    marker = xy_add(xy_add(s_face,along,-.32),right,-1.932)
    marker_z = survey.ground(marker)
    street_prop(vmf,"fita_porxo",marker,marker_z,right)
    vmf.column(marker,.191,marker_z-.13,marker_z+1.757,CLIP)
    bollard = xy_add(xy_add(s_face,along,-.56),right,.46)
    bz = survey.ground(bollard)
    # Diagonal, square steel post with a folded sloping cap.
    corners = [xy_add(bollard,u,.109) for u in (right,along,left,(-along[0],-along[1]))]
    vmf.brush(corners,bz+.682,bz-.15,material("metal"))
    vmf.brush(corners,lambda p:bz+.754+.39*sum((p[i]-bollard[i])*along[i] for i in (0,1)),
              bz+.681,material("metal"))


def building_roof(vmf, poly, eave, tile, rise, street=None):
    outline = coords(poly.minimum_rotated_rectangle)
    edges = list(zip(outline, outline[1:] + outline[:1]))
    a, b = street or max(edges, key=lambda pair: math.dist(*pair))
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


def street_prop(vmf, name, p, z, along):
    add_prop(vmf, "santa_oliva/"+name, p, z, math.degrees(math.atan2(along[1], along[0])))


def frontage(vmf, survey, a, b, top, openings, *, finish=None, trim=True):
    along = direction(a, b)
    normal = along[1], -along[0]
    length = math.dist(a,b)
    def pt(f, offset):
        return xy_add(xy_add(a, along, length*f), normal, offset)
    floors = [survey.ground(pt(f,.16)) for f in (.04,.5,.96)]
    grade = floors[1]
    if finish:
        vmf.beam(pt(0,.028),pt(1,.028),.07,min(floors)-.7,top,material(finish))
    if trim:
        vmf.beam(pt(0,.08),pt(1,.08),.31,top-.17,top-.028,material("coping"))
        vmf.beam(pt(0,.14),pt(1,.14),.32,top-.04,top+.035,material("roof_aged"))
        vmf.beam(pt(0,.032),pt(1,.032),.107,min(floors)-.52,grade+.47,material("plaster_gray"))
        if a[0]>13 and a[1]<-14 and top-grade>3.18:
            # Bundled conduits immediately below the balconies of the old quarter.
            for k in (0,.067):
                vmf.beam(pt(0,.098),pt(1,.098),.046,grade+2.715+k,grade+2.759+k,material("dark"))
            vmf.beam(pt(.042,.13),pt(.042+.185/length,.13),.128,
                     grade+2.605,grade+2.86,material("metal"))
        pipe = pt(.042,.102)
        vmf.column(pipe,.09,min(floors)-.12,top-.05,material("metal"))
    for f, dh, model in openings:
        pos = pt(f, .094 if trim else .037)
        z = grade+dh if dh else survey.ground(pt(f,.22))-.045
        if z+(.85 if model=="finestra_alta" else 1.28) > top+.05:
            continue
        from make_facades import variant
        street_prop(vmf,variant(model,a,f,dh),pos,z,along)


def street_details(vmf, survey, definitions):
    px = survey.pixel
    patio = definitions["patio_valles"]
    # The west annexes are present on the orthophoto and in the height raster
    # but the downloaded building parts end at the rear of these plots.
    for a, b, plaster, top, openings in definitions["frontage_west"]:
        is_patio = a == patio["corner"]
        a,b = px(a),px(b)
        along = direction(a,b)
        inward = -along[1],along[0]
        depth = patio["depth"] if is_patio else 3.55
        ring = [a,b,xy_add(b,inward,depth),xy_add(a,inward,depth)]
        vmf.brush(ring,top-.34,-2,material("roof_aged"),material(plaster))
        frontage(vmf,survey,a,b,top-.86,openings,trim=False)
        vmf.beam(a,b,.38,top-.97,top-.83,material("coping"))
        vmf.beam(a,b,.22,top-.4,top,material("gelosia"))
        vmf.beam(a,b,.265,top-.49,top-.37,material(plaster))
        vmf.beam(a,b,.23,top,top+.06,material("roof"))
        n = math.ceil(math.dist(a,b)/3.3)
        for k in range(n+1):
            vmf.column(xy_add(a,along,k*math.dist(a,b)/n),.19,top-.54,top+.11,material(plaster))
        if is_patio:
            # The entrance faces the south courtyard, behind the street gate.
            # The continuous street face only has three high windows.
            rear = ring[-1]
            lateral = lambda dist: xy_add(a,inward,dist)
            vmf.beam(lateral(.06), rear, .065, -.4, top-.35, material("plaster_light"))
            vmf.beam(lateral(.16), rear, .22, top-.40, top, material("gelosia"))
            vmf.beam(lateral(.12), rear, .265, top-.49, top-.37, material("plaster_light"))
            vmf.beam(lateral(.17), rear, .23, top, top+.06, material("roof"))
            for i in range(1,4):
                vmf.column(lateral(i*depth/3),.19,top-.54,top+.11,material("plaster_light"))
            street_prop(vmf,"escala_pati",a,survey.ground(a),(-inward[0],-inward[1]))
            # White plinth, broad charcoal screen and two capped pillars.
            panel = px(patio["fence"])
            z = survey.ground(panel)
            vmf.beam(panel,a,.215,z-.47,z+.55,material("plaster_light"))
            vmf.beam(panel,a,.245,z+.55,z+.60,material("coping"))
            vmf.beam(panel,a,.072,z+.595,z+1.39,material("dark"))
            for point in (panel, a):
                vmf.column(point,.30,z-.32,z+1.55,material("plaster_light"))
                vmf.column(point,.365,z+1.55,z+1.62,material("coping"))
            # The adjacent courtyard is cut into the slope. Follow the two
            # flights with a concrete retaining wall and a steel screen.
            def at(x,d):
                return xy_add(lateral(x),along,-d)
            back,turn,side,end=at(7.05,.03),at(7.05,1.63),at(3.43,1.63),at(3.43,7.64)
            for l,r in ((back,turn),(turn,side),(side,end)):
                vmf.beam(l,r,.205,1.30,6.04,material("plaster_gray"),.052)
            # The parapet turns away from the hidden end of the staircase.
            for l,r in ((back,turn),(turn,side),(side,end)):
                vmf.beam(l,r,.082,6.04,6.85,material("dark"),.025)
                vmf.beam(l,r,.086,6.91,6.95,material("metal"),.024)
            for d in (1.63,3.13,4.63,6.13,7.64):
                vmf.column(at(3.36,d),.076,5.85,6.96,material("metal"))
            for x in (4.62,5.81,7.05):
                vmf.column(at(x,1.57),.076,5.85,6.96,material("metal"))
            for z in (2.43,3.64,4.85):
                vmf.beam(at(3.333,1.54),at(3.333,7.64),.034,z,z+.023,material("metal"))
            vmf.beam(at(3.43,7.64),at(5.85,5.75),.19,1.3,6.04,material("plaster_gray"))
            vmf.beam(at(6.88,1.31),at(3.09,1.31),.205,1.32,
                     lambda p: survey.ground(a)+1.49+sum((p[i]-a[i])*inward[i] for i in range(2))*.656-2.02,
                     material("plaster_light"))
    def fence(first, last, h, finish, cap):
        a,b = px(first),px(last)
        z = survey.ground(a)+h
        vmf.beam(a,b,.225,min(survey.ground(a),survey.ground(b))-.65,z,material(finish))
        vmf.beam(a,b,.26,z,z+.09,material(cap))
    # Set-back storey and glazed roof terrace behind the exposed concrete wall.
    a,b=px((213,456)),px((214,430))
    upper=survey.ground(a)+3.27
    vmf.beam(a,b,1.55,upper-.58,upper+2.86,material("plaster_light"))
    a,b=xy_add(a,(.8,0)),xy_add(b,(.8,0))
    frontage(vmf,survey,a,b,upper+2.86,[(.24,3.62,"persiana"),(.7,3.62,"finestra")],trim=False)
    vmf.beam(a,b,.13,upper+2.87,upper+3.53,material("metal"))
    fence((254,557),(253,479),.90,"plaster_rose","coping")
    fence((252,478),(251,468),1.85,"plaster_rose","coping")
    fence((251,468),patio["fence"],1.63,"dark","dark")
    for a,b in [((254,555),(253,479))]:
        a,b=px(a),px(b)
        z=survey.ground(a)
        for i in range(10):
            vmf.beam(a,b,.112,z+1+i*.113,z+1.106+i*.113,material("dark"))
        if z>1:
            vmf.beam(a,b,.115,z-.33,z+1,material("dark"))
        for p in (a,b):
            vmf.column(p,.38,z-.4,z+2.17,material("plaster_light"))
            vmf.column(p,.44,z+2.17,z+2.24,material("coping"))
    fence((224,468),(227,419),2.52,"plaster_gray","coping")
    a,b=px((224,468)),px((227,419))
    vmf.beam(a,b,.107,survey.ground(a)+2.53,survey.ground(a)+3.36,material("metal"))
    # Narrow continuation on the far side of Creu Reial visible past the corner.
    for left,right,paint,layout in definitions["extensions"]:
        a,b=px(left),px(right)
        axis=direction(a,b)
        inward=-axis[1],axis[0]
        ring=[a,b,xy_add(b,inward,6.06),xy_add(a,inward,6.06)]
        top=survey.ground(a)+8.61
        vmf.brush(ring,top,3.00,material("roof"),material(paint))
        building_roof(vmf,Polygon(ring),top,material("roof"),1.1,(a,b))
        frontage(vmf,survey,a,b,top,layout)
    corner,adjacent = px((599,469)),px((609,493))
    street_axis = direction(corner,adjacent)
    sign=xy_add(xy_add(corner,street_axis,.343),(street_axis[1],-street_axis[0]),.205)
    street_prop(vmf,"placa_creu",sign,survey.ground(sign)+2.36,street_axis)
    # Metallic awning supports and ivy at the exposed end of the Creu Reial row.
    a,b=px((592,524)),px((531,561))
    axis=direction(a,b)
    outward=axis[1],-axis[0]
    def front(d,offset):
        return xy_add(xy_add(a,axis,d),outward,offset)
    z=7.84
    vmf.beam(a,b,.24,5.1,z+5.88,material("plaster_sand"))
    vmf.beam(a,b,.27,z+5.88,z+7.82,material("xapa"))
    vmf.beam(a,b,.34,z+7.82,z+7.97,material("roof_aged"))
    for d in (.17,7.44):
        vmf.beam(front(d,.03),front(d,1.17),.31,5.1,z+4.05,material("plaster_sand"))
        def taper(p):
            k = sum((p[i]-a[i])*outward[i] for i in range(2))
            return z+7.94-3.20*k
        vmf.beam(front(d,.035),front(d,1.16),.31,z+3.99,taper,material("plaster_sand"))
    for d in (1.84,5.18,8.52,11.86):
        vmf.beam(front(d-1.67,.20),front(d+1.67,.20),.10,z+5.90,z+5.98,material("metal"))
    for i in range(4):
        for level in (1.42,2.81):
            street_prop(vmf,"heura_paret",front(2.1+i*2.89,.12),z+level,axis)
    for d in (1.10,7.90):
        vmf.column(front(d,1.52),.098,5.1,z+2.98,material("metal"))
    vmf.beam(front(1.05,1.52),front(7.95,1.52),.099,z+2.89,z+3.01,material("metal"))
    pad = [front(.04,.04),front(10,.04),front(10,4.78),front(4.4,6.12),front(.04,4.8)]
    vmf.brush(pad,z,4.82,material("saulo"),material("corten"))
    # Three fan-shaped steps. Their uphill ends taper into the pavement.
    for i in range(3):
        def tread(j):
            return front(.04+.98*j,4.80+.525*j),front(4.40,6.12+.365*j)
        p0,p1=tread(i)
        q0,q1=tread(i+1)
        vmf.brush([p0,p1,q1,q0],z-(i+1)*.144,5.85,material("saulo"),material("corten"))
    # Street furniture visible in the two photographs on pages 25 and 37.
    for d,off,rot in ((.21,4.74,(-axis[0],-axis[1])),(4.87,7.43,(-axis[0],-axis[1]))):
        pos=front(d,off)
        street_prop(vmf,"senyal_placa",pos,survey.ground(pos),rot)
        vmf.column(pos,.083,survey.ground(pos)-.15,survey.ground(pos)+2.15,CLIP)
    pole = front(4.97,7.58)
    street_prop(vmf,"fanal_placeta",pole,survey.ground(pole),axis)
    # A shallow sag in the service run between the brick house and the end wall.
    wire0,wire1 = px((609,495)),front(.29,.83)
    def wirepoint(i):
        return xy_add(wire0,direction(wire0,wire1),math.dist(wire0,wire1)*i/6)
    def wireheight(p):
        t = math.dist(p,wire0)/math.dist(wire0,wire1)
        return z+4.12-.19*4*t*(1-t)
    for j in range(6):
        vmf.beam(wirepoint(j),wirepoint(j+1),.027,wireheight,lambda p:wireheight(p)+.027,material("dark"))
    street_prop(vmf,"paperera",front(.42,1.36),z,axis)
    for d in (1.66,3.54,5.42,8.77):
        street_prop(vmf,"banc_llistons",front(d,.72),z,axis)
        vmf.beam(front(d-.86,.72),front(d+.86,.72),.4,z-.14,z+.46,CLIP)
    from viales import placeta_steps
    placeta_steps(vmf,front,z)
    for first,last in ((pad[1],front(10,2.91)),(pad[2],pad[3])):
        for h in (.18,.58,.96):
            vmf.beam(first,last,.047,z+h,z+h+.047,material("metal"))
        n=math.ceil(math.dist(first,last)/1.44)
        for i in range(n+1):
            p=xy_add(first,direction(first,last),math.dist(first,last)*i/n)
            vmf.column(p,.06,z,z+1.01,material("metal"))
    for off in (1.99,2.97,3.95,4.68):
        vmf.column(front(.19,off),.113,z-.20,z+.78,material("dark"))
        vmf.column(front(.19,off),.12,z+.64,z+.69,material("coping"))
    for d in (5.0,6.25,7.5,8.75):
        v = 6.12-(d-4.4)*1.34/5.6
        vmf.column(front(d,v),.044,5.14,z+.018,material("corten"))
    for d in (6.49,7.71):
        vmf.beam(front(d,2.63),front(d,3.85),.09,z-.04,z+.05,material("corten"))
    for off in (2.63,3.85):
        vmf.beam(front(6.49,off),front(7.71,off),.09,z-.04,z+.05,material("corten"))
    vmf.column(front(7.1,3.24),.2,z-.1,z+2.34,CLIP)
    street_prop(vmf,"arbrat_placeta",front(7.1,3.24),z,axis)
    # Project ivy onto the outward face of the mitred wall. The height of the
    # adjacent footway determines the root, independently of the land behind.
    boundary = survey.surface.profiles["property_line"]
    groups = ((.67,.88), (.18,.45,.69), (.12,.34,.62,.86), (.28,.55,.73), (.31,))
    for (a,b), offsets in zip(zip(boundary, boundary[1:]), groups):
        axis = direction(a[0], b[0])
        outward = axis[1], -axis[0]
        for j, frac in enumerate(offsets):
            center = xy_add(a[0], axis, frac*math.dist(a[0], b[0]))
            p = xy_add(center, outward, .187)
            z = survey.ground(xy_add(center, outward, .36))
            street_prop(vmf, "heura_paret", p, z - (.08,.35,.16,.03)[j], axis)
    # Low brick boundary and retaining face along the planted side of Garraf.
    for a,b in [((531,562),(490,587)),((490,587),(441,620)),((441,620),(392,649))]:
        a,b=px(a),px(b)
        floor=survey.ground
        vmf.beam(a,b,.25,min(floor(a),floor(b))-1,max(floor(a),floor(b))+1.84,material("historic_brick"))


def build_buildings(vmf, survey, portal_mask):
    data = load(survey.catastro)["buildings"]
    viewport = box(WORLD[0] + 4, WORLD[1] + 4, WORLD[2] - 4, WORLD[3] - 4)
    occupied = []
    palette = ["plaster_sand", "plaster_light", "plaster_rose", "plaster_ochre", "plaster_gray"]
    definitions = load(ROOT/"street-fronts.json")
    targets = [(survey.pixel(a),survey.pixel(b),finish,openings) for src,a,b,finish,openings in definitions["fronts"]]
    matched = set()
    built = 0
    for building in data:
        poly = Polygon([local(p) for p in building["ring"]],
                       [[local(p) for p in ring] for ring in building.get("holes", [])])
        if not poly.is_valid:
            poly = make_valid(poly)
        if poly.area < 5 or not viewport.covers(poly) or (poly.area<18 and poly.distance(survey.perimeter)>48):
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
            if distance_to_park > 24:
                if pitched:
                    eave += rise * .57
                    pitched = False
                # Background massing. Share horizontal planes and suppress
                # sub-metre setbacks on remote buildings outside the clip.
                eave = round(eave*5)/5
                footprint = footprint.simplify(.85 if distance_to_park>45 else .45, preserve_topology=True)
            outline = coords(footprint)
            visible = []
            for a,b in zip(outline,outline[1:]+outline[:1]):
                for i,(l,r,finish,openings) in enumerate(targets):
                    if max(math.dist(l,a),math.dist(r,b)) < .42:
                        visible.append((a,b,finish,openings))
                        matched.add(i)
            if visible:
                plaster = material(visible[0][2])
                if any(m=="brick" for a,b,m,items in visible):
                    plaster=material("brick")
                pitched = footprint.area > 20
            for ring in faces(footprint):
                vmf.brush(ring, eave, bottom, tile, plaster, 32)
            if pitched:
                ridge = visible[0][:2] if visible and center.x>15 and center.y < -11 else None
                building_roof(vmf, footprint, eave, tile, rise, ridge)
            for a,b,finish,openings in visible:
                frontage(vmf,survey,a,b,eave,openings,finish=finish if material(finish)!=plaster else None)
            built += 1
    print(f"Frentes sobre parcela: {len(matched)} de {len(targets)}")
    if len(matched)!=len(targets):
        raise ValueError(f'Frentes sin casar con parcelas {sorted(set(range(len(targets)))-matched)}')
    street_details(vmf,survey,definitions)
    return built, unary_union(occupied)


def crown_name(model, height):
    return f"{model}_h{round(height*100)}"


def bench_heading(survey,item):
    # Aim the seat normal (local -Y), preserving the mapped edge tangent.
    axis=item["axis"]
    u=direction(survey.pixel(axis[:2]),survey.pixel(axis[2:]))
    normal=u[1],-u[0]
    target=direction(survey.pixel(item["center"]),survey.pixel(item["faces"]))
    flip=sum(a*b for a,b in zip(normal,target))<0
    return math.degrees(math.atan2(u[1],u[0])) + (180 if flip else 0)


def build_props(vmf, survey, occupied):
    features = load(ROOT / "park-props.json")["features"]
    models = {
        "tree": ["santa_oliva/arbre_parc", "santa_oliva/arbre_parc_alt"],
        "bench": ["santa_oliva/banc_llistons"],
        "lamp": ["santa_oliva/fanal_valles"],
        "fixture": ["santa_oliva/caseta_escalada"],
        "swing": ["santa_oliva/gronxadors"],
    }
    vegetation = load(ROOT / "vegetation.json")
    crowns = {tuple(pos):(name, height) for pos, ref, name, height in vegetation["crowns"]}

    def plant_model(pos, name, sink):
        if tuple(pos) in crowns:
            expected,height = crowns.pop(tuple(pos))
            assert expected == name
            return "santa_oliva/"+crown_name(name,height), 0
        return "santa_oliva/"+name, sink

    rng = random.Random(1837)
    occupied_guard = occupied.buffer(.6)
    for item in features:
        kind = item.get("kind")
        if kind not in models or "center" not in item:
            continue
        p = survey.pixel(item["center"])
        if item["id"].startswith("arbol-valles-"):
            p=survey.verge(p)
        if item["id"].startswith("farola-valles-"):
            a=survey.edge.interpolate(survey.edge.project(Point(p))).coords[0]
            b=survey.valles.interpolate(survey.valles.project(Point(a))).coords[0]
            p=xy_add(a,direction(a,b),1.52)
        if occupied_guard.contains(Point(p)):
            continue
        yaw = item.get("heading", rng.randrange(360))
        model = rng.choice(models[kind])
        sink = .035
        if kind == "tree":
            model,sink = plant_model(item["center"],item.get("model","arbre_jove"),sink)
        floor = survey.ground(p)
        if item["id"]=="arbol-porxo":
            floor=BED_Z
        pitch=0
        if kind=="fixture":
            model="santa_oliva/"+item["model"]
            width,depth,height=item["clip"]
            d=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            vmf.beam(xy_add(p,d,-width/2),xy_add(p,d,width/2),depth,floor-.13,floor+height,CLIP)
            sink=.006
        if kind=="bench":
            if item["id"].startswith(("banco-norte-","banco-juegos-","banco-paso-norte")):
                model="santa_oliva/banc_passeig"
            yaw=bench_heading(survey,item)
            d=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            za,zb=[survey.ground(xy_add(p,d,k)) for k in (-.68,.68)]
            pitch=-math.degrees(math.atan2(zb-za,1.36))
            floor=(za+zb)/2
            sink=.004
        if kind=="swing":
            d=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            for k in (-1.46,1.46):
                vmf.column(xy_add(p,d,k),.12,floor-.14,floor+2.3,CLIP)
        add_prop(vmf, model, p, floor - sink, yaw, pitch)
        if kind in ("tree", "lamp"):
            width, height = (.24, 2.3) if kind == "tree" else (.096, 2.7)
            vmf.column(p, width, floor - .21, floor + height, CLIP)
        if kind == "bench":
            along = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
            a, b = [xy_add(p, along, distance) for distance in (-.87, .87)]
            vmf.beam(a, b, .34, floor - .16, floor + .47, CLIP)
    for row in vegetation["groups"]:
        for pt in row["positions"]:
            p = survey.pixel(pt)
            if row["zone"]=="valles":
                p=survey.verge(p)
            if row["zone"]=="valles-nord":
                q=survey.valles.interpolate(survey.valles.project(Point(p))).coords[0]
                if math.dist(p,q)<5.9:
                    p=xy_add(q,direction(q,p),5.9)
            if occupied_guard.covers(Point(p)):
                continue
            model,sink = plant_model(pt,row["model"],.08)
            add_prop(vmf,model,p,survey.ground(p)-sink,rng.randrange(360))
            if row["model"] not in ("matoll","canyissar") and survey.perimeter.contains(Point(p)):
                vmf.column(p,.29,survey.ground(p)-.22,survey.ground(p)+2.35,CLIP)
    assert not crowns, crowns
    # Break up the lawn edges, with no collision or overdraw on the paths.
    paths = unary_union([Polygon(points) for key,points in survey.features.items()
                         if key.startswith("paseo-diagonal-")]).buffer(.69)
    paths=paths.union(survey.play_wear().buffer(.55))
    for key in ("juegos-caseta","juegos-columpios","juegos-red","parterre-sur"):
        patch=Polygon(survey.features[key]).buffer(-.55).difference(paths)
        x0,y0,x1,y1=patch.bounds
        for i in range(round((x1-x0)*(y1-y0)*.73)):
            p=(rng.uniform(x0,x1),rng.uniform(y0,y1))
            if patch.contains(Point(p)):
                add_prop(vmf,"santa_oliva/herba_baixa",p,survey.ground(p),rng.randrange(360))
    for key in ("vallado-juegos-norte", "vallado-juegos-sur", "vallado-juegos-central"):
        build_fence(vmf, survey.features[key], survey, key)
    from puertas import build_gates
    from mobiliari import build_furniture
    build_gates(vmf,survey)
    build_furniture(vmf,survey)


def add_prop(vmf, model, p, z, yaw, pitch=0):
    grass = model.endswith("herba_baixa")
    vmf.entity("prop_static", (*p, z), model=f"models/{model}.mdl",
               angles=f"{pitch:.5f} {yaw:.5f} 0", solid="0", fademindist="470" if grass else "-1",
               fademaxdist="840" if grass else "0", screenspacefade="0",
               disableshadows="1" if model.endswith(("graons_valles","heura_penjant","llorer_jardi","gerani_rosat","gerani_vermell",
                                                     "olivera_placa","gelosia_pergola","passama_east","passama_west",
                                                     "heura_paret","herba_baixa","matoll","peu_paret","gronxadors",
                                                     "fanal_valles","xarxa_jocs","canyissar",
                                                     "finestral_porxo","porta_capella","armari_escala")) else "0")


def build_fence(vmf,points,survey,key):
    for index,(a,b) in enumerate(zip(points,points[1:])):
        d=direction(a,b)
        length=math.dist(a,b)
        mid=xy_add(a,d,length*.5)
        street_prop(vmf,f"clos_{key.split('-')[-1]}_{index}",mid,survey.ground(mid),d)
        # A continuous low collision strip follows the visible fence.
        z0, z1 = survey.ground(a), survey.ground(b)

        def slope(p):
            ratio = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / length
            return z0 + ratio * (z1 - z0)

        vmf.beam(a, b, .09, lambda p: slope(p) - .21, lambda p: slope(p) + .78, CLIP)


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
    boundary = list(survey.player_boundary.exterior.coords)
    for a, b in zip(boundary, boundary[1:]):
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
               _lightHDR="255 239 217 292", _ambientHDR="174 194 221 122",
               SunSpreadAngle="6")
    vmf.entity("env_fog_controller", (0, -5, 25), fogcolor="176 189 200",
               fogcolor2="183 198 220", fogstart="4400", fogend="10000",
               fogmaxdensity=".33", fogenable="1", use_angles="0")
    # Restrict HDR adaptation to this map. Keep the same baked sunlight.
    vmf.entity("env_tonemap_controller", (1, -6, 25), targetname="llum_oliva", spawnflags="1")
    vmf.entity("logic_auto", (2, -6, 25), on_spawn=(
        ("llum_oliva", "SetAutoExposureMin", ".64"),
        ("llum_oliva", "SetAutoExposureMax", "1.53"),
        ("llum_oliva", "SetBloomScale", ".18"),
    ))
    build_skybox(vmf, survey)
    vmf.write(args.output)
    print(f"{args.output} | {built} partes catastrales | {len(vmf.detail)} brushes de detalle")


if __name__ == "__main__":
    main()
