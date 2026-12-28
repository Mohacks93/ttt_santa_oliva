"""Embed a plan of the actual VMF and the test cameras into the offline viewer."""
import math
from pathlib import Path
import re
import sys

from shapely import get_parts
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from generate_map import Survey, UNITS, ORIGIN, load, local
from puertas import GATES


def render():
    survey = Survey(ROOT/"geodatos")
    (a,b,c),(d,e,f) = survey.affine
    scale = math.hypot(a,d)
    def project(x,y):
        x,y = x+ORIGIN[0]-c, y+ORIGIN[1]-f
        return (e*x-b*y)/(a*e-d*b), (a*y-d*x)/(a*e-d*b)
    def screen_angle(yaw):
        return -yaw + math.degrees(math.atan2(d,a))
    vmf = (ROOT/"ttt_santa_oliva.vmf").read_text(encoding="utf-8-sig")
    parts = ['<svg viewBox="241 20 445 640" id="park" role="img" aria-label="Plano de R9 con los límites de juego de R8 y R9, los bancos y las tres puertas" xmlns="http://www.w3.org/2000/svg">']
    parts.append('<rect x="241" y="20" width="445" height="640" rx="14" fill="#eae6d9"/>')
    def projected(points):
        return " ".join(f"{u:.2f},{v:.2f}" for u,v in (project(x,y) for x,y in points))
    # Match the terrain generator's first-wins rule and preserve unpainted holes.
    frame = Polygon([survey.pixel(p) for p in ((241,20),(686,20),(686,660),(241,660))])
    colors = dict(vial="#bfbeb6", asphalt="#bfbeb6", llamborda="#b2b1ab", carril="#cc695c",
                  ratlla="#fffdf9", franja="#fffdf9", saulo="#e2c9a1", grass="#adc383",
                  court="#fffdf9", escocell="#c0ad85", llosa="#fcf9eb", terrace="#d7baa5",
                  walk="#fcf9eb", vorera="#c8826c", espiga="#b76d52", llambordi="#ccc6b5",
                  asfalt_garraf="#aaaead", formigo="#c8c8c2", panot="#fcf9eb",
                  pas_roig="#bd5545", llamborda_nord="#b8b8b0", portal_pavers="#ccc6b5",
                  terra_jardi="#ac9b78", panot_sud="#e7dfd0", vorada_plana="#ddd8cb", vorada="#938d7f")
    for zone, mat in reversed(survey.zone_list()):
        color = colors.get(mat)
        if not color or not zone.intersects(frame):
            continue
        for shape in get_parts(zone.intersection(frame)):
            if shape.geom_type != "Polygon" or shape.area < .01:
                continue
            rings = [shape.exterior, *shape.interiors]
            path = "".join(f'M{projected(r.coords)}Z' for r in rings)
            parts.append(f'<path d="{path}" fill="{color}" fill-rule="evenodd"/>')
    for step,_ in survey.surface.stairs:
        parts.append(f'<polygon points="{projected(step.exterior.coords)}" fill="#fffdf0" stroke="#9e8d75" stroke-width=".58"/>')
    for name in ("north","valles","garraf","sw_return","sw_edge","terrace","planter","stair_west","stair_east","property_line"):
        wall = [node[0] for node in survey.surface.profiles[name]]
        if name == "sw_return":
            wall = wall[:4]  # Match the open top exit in park_structures.
        if name == "sw_edge":
            wall = wall[1:]  # The retaining wall starts at the landing in escalera_sw.build_sw.
        parts.append(f'<polyline points="{projected(wall)}" fill="none" stroke="#947454" stroke-width="2"/>')
    for item in survey.park:
        if item["kind"] == "pergola":
            parts.append(f'<polygon points="{projected(survey.features[item["id"]])}" fill="#b69571"/>')
        elif item["kind"] == "fence":
            parts.append(f'<polyline points="{projected(survey.features[item["id"]])}" stroke="#694027" stroke-width="2.8" fill="none"/>')
    # The green line from the original brief is a survey footprint. Both
    # playable limits also include the extension used to build the player clip.
    old = load(ROOT/"geodatos/perimeter-r8.geojson")["properties"]
    boundary8 = Polygon([local(p) for p in old["epsg25831_ring"]]).union(
        Polygon([survey.pixel(p) for p in old["north_player_clip"]["extension"]]))
    boundary9 = survey.player_boundary  # Survey reads geodatos/perimeter.geojson.
    assert boundary8.geom_type == "Polygon" and not boundary8.interiors
    for extra in get_parts(boundary9.difference(boundary8)):
        if extra.geom_type == "Polygon" and extra.area > .01:
            parts.append(f'<polygon points="{projected(extra.exterior.coords)}" fill="#33b797" fill-opacity=".26"/>')
    # Draw the complete rings. The solid line covers the old dashes wherever
    # their paths coincide, leaving only the changed stretch visible in purple.
    for version, ring, color, dash in ((8, boundary8, "#792d80", ' stroke-dasharray="6 4"'),
                                      (9, boundary9, "#006454", "")):
        outline = projected(ring.exterior.coords)
        parts.append(f'<g id="boundary-r{version}" fill="none" stroke-linejoin="round"{dash}>'
                     f'<title>Límite de juego de R{version}</title>'
                     f'<polyline points="{outline}" stroke="#fffdf3" stroke-width="4.3"/>'
                     f'<polyline points="{outline}" stroke="{color}" stroke-width="2.6"/></g>')
    benches, gates = [], []
    trees = "lledoner ombra_garraf platan pollancre arbre_parc arbre_parc_alt arbre_jove alzina olivera_placa arbrat_placeta alber_escala".split()
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"',block))
        if data.get("classname") != "prop_static":
            continue
        model = Path(data["model"]).stem
        x,y,_ = [float(n)/UNITS for n in data["origin"].split()]
        px,py = project(x,y)
        if model.split("_h")[0] in trees:
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="6" fill="#50713e" opacity=".63"/>')
        elif model == "margallo_nord":
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.5" fill="#728444"/>')
        elif model == "paperera_passeig":
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" class="bin" r="2.8" fill="#40453b" stroke="#fffdf3" stroke-width=".8"/>')
        elif model == "pilona_valles":
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="1.5" fill="#3c4444"/>')
        elif model in ("llorer_jardi", "gerani_vermell", "gerani_rosat"):
            fill = "#50713e" if model == "llorer_jardi" else "#ac4e44"
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.1" fill="{fill}"/>')
        if model in ("banc_llistons", "banc_passeig"):
            theta = screen_angle(float(data["angles"].split()[1]))
            benches.append(f'<path class="seat" transform="translate({px:.2f} {py:.2f}) rotate({theta:.2f})" d="M-5 -2H5V2H-5Z M-3 3H3L0 8Z" fill="#522b1f" stroke="#fff8e4" stroke-width=".7"/>')
    assert benches
    parts.extend(benches)
    parts.append('<g id="labels" fill="#2a3c2b" font-family="system-ui,sans-serif" font-size="16" font-weight="650" stroke="#fcf9eb" stroke-width="3" paint-order="stroke">')
    parts.extend(['<text x="312" y="247" transform="rotate(-48 312 247)">C. Vallès</text>',
                  '<text x="417" y="580" transform="rotate(-29 417 580)">C. del Garraf</text>',
                  '<text x="562" y="414">Porxo</text>','<text x="363" y="456">Pista</text>',
                  '<text x="437" y="66">Cruce norte</text>', '<text x="369" y="259">Juegos</text>',
                  '<text x="312" y="585">Escalera</text>',
                  '<text x="275" y="73" text-anchor="middle">N</text>',
                  '<path d="M275 80l-7 22 7-5 7 5Z"/>'])
    parts.append(f'<path d="M303 96h{10/scale:.3f}" stroke="#4a5640" stroke-width="3"/><text x="303" y="89">10 m</text></g>')
    lua = (ROOT/"tests/capture_casas.lua").read_text(encoding="utf-8-sig")
    shots = re.findall(r'\{"\d\d-[a-z]+",\s*([^}]+)\}',lua)
    assert len(shots)==15
    for i,shot in enumerate(shots):
        x,y,yaw,pitch,height,*fov = map(float,shot.split(','))
        angle = math.radians((fov or [78])[0]/2)
        dx,dy = 64*math.cos(angle),64*math.sin(angle)
        parts.append(f'<g id="aim{i}" class="aim" transform="translate({x} {y}) rotate({screen_angle(yaw):.2f})">'
                     f'<path d="M0 0L{dx:.2f} {-dy:.2f}A64 64 0 0 1 {dx:.2f} {dy:.2f}Z" fill="#0964a3" fill-opacity=".29" stroke="#1269a4" stroke-width="1.3"/>'
                     '<circle r="7" stroke="white" stroke-width="3" fill="#0b5281"/></g>')
    # Link the centre of each entrance, following the same pair of posts as
    # puertas.build_gates, irrespective of how far the leaf is open in a shot.
    links = {"nord": ("07-acces","norte"), "centre": ("04-porta","central"), "est": ("06-est","este")}
    for i, (name, section) in enumerate(GATES):
        first = survey.features["vallado-juegos-" + section][0]
        last = survey.features["vallado-juegos-" + GATES[i-1][1]][-1]
        x,y = project((first[0]+last[0])/2, (first[1]+last[1])/2)
        shot,label = links[name]
        gates.append(f'<a href="#{shot}" class="gate" id="gate-{name}" aria-label="Ver puerta {label}">'
                     f'<title>Puerta {label}</title><g transform="translate({x:.2f} {y:.2f})">'
                     '<circle r="11" fill="transparent"/><path d="M0 -7L7 0 0 7 -7 0Z" '
                     'fill="#ffbc37" stroke="#743217" stroke-linejoin="round" stroke-width="1.8"/></g></a>')
    parts.append('<g id="gates">'+''.join(gates)+'</g>')
    # Select either trace from the table in the viewer.
    routes = {key: tuple(map(float,coords.split(','))) for key,coords in
              re.findall(r'walk\("(nord_roig|nord_creu)",\s*([\d.,\s]+)\)',lua)}
    for key in ("nord_roig","nord_creu"):
        x,y,u,v = routes[key]
        parts.append(f'<g id="route-{key}" class="trace" stroke-linecap="round">'
                     f'<path d="M{x} {y}L{u} {v}" stroke="#fff" stroke-width="5"/>'
                     f'<path d="M{x} {y}L{u} {v}" stroke="#192634" stroke-width="2.4"/>'
                     f'<circle cx="{x}" cy="{y}" r="3" fill="#fff" stroke="#192634" stroke-width="1.5"/>'
                     f'<circle cx="{u}" cy="{v}" r="3" fill="#192634"/></g>')
    return '\n'.join(parts+['</svg>'])


if __name__=="__main__":
    page = ROOT/"Comparar.html"
    html = page.read_text(encoding='utf-8')
    start = html.index('<!-- plano -->')+len('<!-- plano -->')
    stop = html.index('<!-- fin plano -->')
    page.write_text(html[:start]+'\n'+render()+'\n'+html[stop:],encoding='utf-8')
