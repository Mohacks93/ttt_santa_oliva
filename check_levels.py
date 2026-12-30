"""Comprobar el terreno, los saltos y las cotas leídas del BSP en Sandbox."""
import argparse
import json
import re
from bisect import bisect_right
from math import sqrt
from pathlib import Path
from statistics import mean

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from generate_map import ROOT, TERRAIN_X, TERRAIN_Y, Survey, terrain_plane, terrain_triangles


R8_ROUTES = {"jocs_unit", "jocs_tornada", "garraf_asc", "garraf_desc",
             "sw_centre", "sw_retorn", "nord_corba", "sw_sortida", "sw_entrada", "sw_pilones"}


R9_ROUTES = {"nord_roig", "nord_creu", "nord_retorn", "nord_tornada", "nord_amplada",
             "nord_asfalt", "nord_lateral", "nord_mestre", "passeig_a", "passeig_b",
             "passeig_c", "passeig_d", "passeig_e", "tornar_nord", "tornar_centre", "tornar_est"}


RAMP_PATH = ("rampa_peu", "rampa_tram", "rampa_alt", "rampa_final", "rampa_sortida")
R10_ROUTES = set(RAMP_PATH) | {k+"_inv" for k in RAMP_PATH} | {
    "font_carrer","font_banc","font_pas","valles_casa"}


def check_ramp(survey):
    lower=survey.surface.profiles["ramp"]
    upper=survey.surface.profiles["terrace"][2:2+len(lower)]
    assert len(lower)==5 and lower[-1][0]!=upper[-1][0]
    middle=[]
    for (a,_,low,_),(b,high,_,_) in zip(lower,upper):
        assert abs(low-high)<1e-6
        middle.append(tuple((x+y)/2 for x,y in zip(a,b)))
    path=LineString(middle)
    free=min(LineString([row[0] for row in lower]).distance(path)-.475/2,
             LineString([row[0] for row in upper]).distance(path)-.485/2)
    assert free>1, free
    z=[survey.ground(path.interpolate(i/256,normalized=True).coords[0]) for i in range(257)]
    slope=[256*(b-a)/path.length for a,b in zip(z,z[1:])]
    assert min(slope)>.11 and max(slope)<.14
    assert abs(z[-1]-6.52)<.001 and abs(z[0]-3.71)<.001
    print(f"Rampa de {path.length:.2f} m, desnivel {z[-1]-z[0]:.2f} m y paso libre de al menos {free*2:.2f} m")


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
    for name in ("valles", "garraf", "terrace", "ramp", "property_line"):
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
    r8=json.loads((ROOT/"geodatos/perimeter-r8.geojson").read_text(encoding="utf-8-sig"))
    clip=r8["properties"]["north_player_clip"]["extension"]
    old=survey.perimeter.union(Polygon([survey.pixel(p) for p in clip]))
    widths=[cap.distance(area.exterior)-.485/2-.25/2
            for area in (survey.perimeter,old,survey.player_boundary)]
    assert .91 < widths[0] < .93 and 2.71 < widths[1] < 2.73 and 6.38 < widths[2] < 6.39, widths
    assert old.difference(survey.player_boundary).area < 1e-8
    north=survey.perimeter.union(Polygon([survey.pixel(p) for p in
          json.loads((ROOT/"geodatos/perimeter.geojson").read_text())["properties"]["north_player_clip"]["extension"]]))
    added=north.area-old.area
    assert survey.player_boundary.contains(LineString([survey.pixel(q) for q in
        ((570,456),(599,454))]).buffer(.125+16*.0254*sqrt(2)))
    print(f"Acera del Porxo, +{survey.player_boundary.area-north.area:.2f} m² de margen")
    assert 167.5 < added < 167.6
    for segment in (((600,104),(604,57)),((546,104),(596,65)),((569,82),(616,82))):
        swept=LineString([survey.pixel(p) for p in segment]).buffer(.125+16*.0254*sqrt(2))
        assert survey.player_boundary.contains(swept) and not old.contains(swept)
    assert survey.perimeter.difference(survey.player_boundary).area < 1e-8
    # A Source hull has half-width 16 units in both XY axes.
    for y in (103,107):
        route=LineString([survey.pixel((x,y)) for x in (545,600)])
        assert survey.player_boundary.contains(route.buffer(.125+16*.0254*sqrt(2)))
        assert cap.distance(route) > .485/2+16*.0254*sqrt(2)
    print(f"Paso norte, luz en planta de {widths[1]:.3f} a {widths[2]:.3f} m, +{added:.2f} m² dentro del perímetro")


def check_engine(survey, log):
    data = log.read_text(encoding="utf-8-sig")
    lines = data.splitlines()
    routes = [line for line in lines if line.startswith("SANTA_ROUTE")]
    labels = {line.split()[1] for line in routes}
    r8 = (log.parent.name == "revision-viales" or "alber_escala.mdl" in data
          or bool(labels & R8_ROUTES))
    expected = {"mirador_up", "mirador_down", "sw_up", "sw_down", "plaza", "access", "valles", "terrace"}
    if r8 or any("SANTA_ROUTE placeta_" in line for line in routes) or "ttt_santa_oliva_casas" in data:
        expected.update(("placeta_up", "placeta_down"))
    if r8 or any("SANTA_ROUTE porxo_" in line for line in routes) or log.parent.name=="revision-porxo":
        expected.update(("porxo_up", "porxo_down"))
    if r8 or any("SANTA_ROUTE jocs_" in line for line in routes) or log.parent.name=="revision-parc":
        expected.update(("jocs_nord", "jocs_centre", "jocs_est"))
    if r8 or any("SANTA_ROUTE nord_" in line for line in routes) or log.parent.name=="revision-accesos":
        expected.update(("nord_gir", "nord_acces", "nord_rampa", "nord_valles", "nord_terrassa",
                         "nord_interior", "nord_baixada"))
    if r8:
        expected.update(R8_ROUTES)
    if "paperera_passeig.mdl" in data or log.parent.name=="revision-puertas" or labels & R9_ROUTES:
        expected.update(R9_ROUTES)
        gates = re.findall(r"^SANTA_GATE (\w+) (\w+) yaw=([-\d.]+) hit=(\w+) clear=(\w+)",data,re.M)
        assert len(gates)==15
        for name in ("nord","centre","est"):
            assert data.count("SANTA_USE porta_jocs_"+name)>=4, name
            actions=re.findall(r"^SANTA_ACTOR "+name+r" side=(\d) yaw=([-\d.]+) lost=(-?\d+)",data,re.M)
            assert [side for side,_,_ in actions[:4]]==["1","0","2","0"],(name,actions)
            assert all(int(loss)==0 for _,_,loss in actions)
            states=[(stage,abs(float(yaw)),hit,clear) for gate,stage,yaw,hit,clear in gates if gate==name]
            assert states==[(stage,112 if opened else 0,str(not opened).lower(),str(opened).lower())
                            for stage,opened in [("closed",False),("open",True),("latched",False),
                                                 ("return",True),("shut",False)]],(name,states)
        print("Tres puertas, dos ciclos de uso por puerta con colisión al cerrar y paso en ambos sentidos")
    if "font_valles.mdl" in data or log.parent.name=="revision-rampa" or labels & R10_ROUTES:
        expected.update(R10_ROUTES)
        for key in RAMP_PATH:
            def profile(label):
                line=next(row for row in routes if row.startswith(f"SANTA_ROUTE {label} "))
                match=re.search(r"from=([\d.]+) to=([\d.]+) maxstep=([\d.]+)",line)
                assert match,line
                start,end,delta=map(float,match.groups())
                assert delta<.04,line
                return start,end
            a,b=profile(key)
            c,d=profile(key+"_inv")
            assert abs(a-d)<.01 and abs(b-c)<.01,(key,a,b,c,d)
    if "font_porxo.mdl" in data:
        for name in ("baixada","enllac","font_porxo",*(f"cami_{i}" for i in range(1,7))):
            expected.update((name,name+"_inv"))
        risers=re.findall(r"^SANTA_RISER x=(\d+) hit=true material=santa_oliva/coping",data,re.M|re.I)
        assert risers==["503","506","510","514","517"],risers
    assert labels == expected, (expected - labels, labels - expected)
    assert len(routes) == len(expected), "Recorridos duplicados en el registro"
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
    check_ramp(survey)
    compare(survey)
    if args.log:
        check_engine(survey, args.log)
