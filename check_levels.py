"""Comprobar el terreno, los saltos y las cotas leídas del BSP en Sandbox."""
import argparse
from bisect import bisect_right
from math import sqrt
from pathlib import Path
from statistics import mean

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from generate_map import ROOT, TERRAIN_X, TERRAIN_Y, Survey, terrain_plane, terrain_triangles


def old_ground(survey, p):
    """Referencia de la malla regular usada hasta la revisión d3fd363."""
    x = bisect_right(TERRAIN_X, p[0])-1
    y = bisect_right(TERRAIN_Y, p[1])-1
    a, b = terrain_triangles(TERRAIN_X[x], TERRAIN_Y[y], TERRAIN_X[x+1], TERRAIN_Y[y+1])
    return terrain_plane(a if Polygon(a).covers(Point(p)) else b, survey.near)(p)


def check_stairs(survey):
    for name, a, b, low, high, count in (
        ("mirador", (508, 438), (510, 399.95), 3.68, 7.36, 21),
        ("suroeste", (311, 533), (351, 533), 1.10, 3.21, 15),
    ):
        line = LineString([survey.pixel(a), survey.pixel(b)])
        z = [survey.ground(line.interpolate(i/500, normalized=True).coords[0]) for i in range(501)]
        jumps = [v-u for u, v in zip(z, z[1:]) if abs(v-u) > .04]
        assert len(jumps) == count and all(abs(x-(high-low)/count) < .008 for x in jumps), jumps
        assert abs(z[0]-low) < .02 and abs(z[-1]-high) < .02
        print(f"{name}   {count} contrahuellas, {mean(jumps)*100:.2f} cm de media")


def compare(survey):
    profiles = survey.surface.profiles
    for name in ("valles", "garraf", "terrace", "planter", "property_line"):
        length = LineString([r[0] for r in profiles[name]]).length
        print(f"{name:15} {length:.2f} m")
    # Same raster used by the generator. This checks interpolation, not field accuracy.
    exclusions = unary_union([LineString([r[0] for r in rows]) for key, rows in profiles.items()
                              if key not in ("paving_points", "park_points")]).buffer(2)
    exclusions = unary_union([exclusions] + [Polygon(survey.features[k]).buffer(1) for k in
                                              ("escalera-mirador", "escalera-suroeste")])
    sample = survey.perimeter.difference(exclusions)
    points = [(x, y) for x in range(-48, 31) for y in range(-55, 48) if sample.contains(Point(x, y))]
    print(f"{len(points)} muestras de suelo alejadas de muros y escaleras")
    for title, model in (("d3fd363", lambda p: old_ground(survey, p)), ("actual", survey.ground)):
        errors = [abs(model(p)-survey.near(p)) for p in points]
        print(f"{title}   MAE {mean(errors):.3f} m, RMS {sqrt(mean(e**2 for e in errors)):.3f} m")


def check_north(survey):
    # The north cap is 485 mm wide, the barrier 250 mm wide. Measure the
    # distance between facing edges, in the XY plane, not an aisle centreline.
    cap=LineString([row[0] for row in survey.surface.profiles["north"]])
    widths=[cap.distance(area.exterior)-.485/2-.25/2
            for area in (survey.perimeter,survey.player_boundary)]
    assert .91 < widths[0] < .93 and 2.71 < widths[1] < 2.73, widths
    assert survey.perimeter.difference(survey.player_boundary).area < 1e-8
    # A Source hull has half-width 16 units in both XY axes.
    for y in (103,107):
        route=LineString([survey.pixel((x,y)) for x in (545,600)])
        assert survey.player_boundary.contains(route.buffer(.125+16*.0254*sqrt(2)))
        assert cap.distance(route) > .485/2+16*.0254*sqrt(2)
    print(f"Paso norte, luz en planta de {widths[0]:.3f} a {widths[1]:.3f} m")


def check_engine(survey, log):
    lines = log.read_text(encoding="utf-8-sig").splitlines()
    routes = [line for line in lines if line.startswith("SANTA_ROUTE")]
    expected = {"mirador_up", "mirador_down", "sw_up", "sw_down", "plaza", "access", "valles", "terrace"}
    if any("SANTA_ROUTE placeta_" in line for line in routes) or "ttt_santa_oliva_casas" in log.read_text(encoding="utf-8-sig"):
        expected.update(("placeta_up", "placeta_down"))
    if any("SANTA_ROUTE porxo_" in line for line in routes) or log.parent.name=="revision-porxo":
        expected.update(("porxo_up", "porxo_down"))
    if any("SANTA_ROUTE jocs_" in line for line in routes) or log.parent.name=="revision-parc":
        expected.update(("jocs_nord", "jocs_centre", "jocs_est"))
    if any("SANTA_ROUTE nord_" in line for line in routes) or log.parent.name=="revision-accesos":
        expected.update(("nord_gir", "nord_acces", "nord_rampa", "nord_valles", "nord_terrassa",
                         "nord_interior", "nord_baixada"))
    assert {line.split()[1] for line in routes} == expected and len(routes) == len(expected)
    assert all(" OK " in line for line in routes), routes
    readings = []
    for line in lines:
        if line.startswith("SANTA_LEVEL"):
            _, x, y, z = line.split()
            p = survey.pixel((int(x), int(y)))
            readings.append(abs(survey.ground(p)+120-float(z)))
    assert len(readings) == 13 and max(readings) < .01
    print(f"{len(routes)} recorridos, {len(readings)} cotas, diferencia máxima BSP/malla {max(readings):.4f} m")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    survey = Survey(ROOT/"geodatos")
    patches = [g for g, _ in survey.surface.cells + survey.surface.stairs]
    assert unary_union(patches).symmetric_difference(box(*survey.surface.bounds)).area < .00001
    check_stairs(survey)
    check_north(survey)
    compare(survey)
    if args.log:
        check_engine(survey, args.log)
