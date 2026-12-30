"""Embed a plan of the actual VMF and the test cameras into the offline viewer."""
import math
from pathlib import Path
import re
import sys

from shapely import get_parts, union_all
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from generate_map import Survey, UNITS, ORIGIN, load, direction, xy_add
from puertas import GATES


SERIES = ("base-r10", "revision-cami")
CAMI = tuple(f"cami_{i}" for i in range(1,7))
ROUTES = {
    # Label, area, name of reverse trip in the engine log.
    **{key: (label,0,key+"_inv") for key,label in zip(CAMI,(
        "Desde el aparcamiento", "Entre la tapia y los árboles", "Paseo de Garraf",
        "Desvío a la placeta", "Curva de la acera", "Salida a la calle"))},
    "baixada": ("Escalones de la placeta",0,"baixada_inv"),
    "enllac": ("Enlace con el camino",0,"enllac_inv"),
    "mirador_up": ("Escalera del mirador",1,"mirador_down"),
    "jocs_unit": ("Paso dentro del recinto",2,"jocs_tornada"),
    "font_porxo": ("Paseo frente a la fuente",3,"font_porxo_inv"),
}


def route_geometry(lua):
    """Use the precise endpoints of each trace, in registration pixels."""
    traces = {key: tuple(map(float, coords.split(','))) for key, coords in
              re.findall(r'walk\("(\w+)",\s*([\d.,\s]+)\)', lua)}
    for name,(_,_,reverse) in ROUTES.items():
        assert traces[reverse] == traces[name][2:]+traces[name][:2], name
    for a,b in zip(CAMI,CAMI[1:]):
        assert traces[a][2:]==traces[b][:2], (a,b)
    return {key:traces[key] for key in ROUTES}


def render_results():
    """Only mark a segment as clear if the log confirms both directions."""
    logs, risers = [], []
    for folder in SERIES:
        path = ROOT / "capturas" / folder / "prueba-motor.txt"
        data = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
        logs.append(dict(re.findall(r"^SANTA_ROUTE (\w+) (OK|BLOCKED)\b",data,re.M)))
        hits = re.findall(r"^SANTA_RISER x=\d+ hit=true material=(\S+)",data,re.M)
        risers.append(f"{sum(v.lower()=='santa_oliva/coping' for v in hits)} de {len(hits)}" if hits else "Pendiente")
    rows = []
    for name,(label,area,reverse) in ROUTES.items():
        cells = []
        for log in logs:
            directions = [log.get(name),log.get(reverse)]
            if None in directions:
                cells.append('<td>Pendiente</td>')
                continue
            blocked = "BLOCKED" in directions
            status = "Bloqueado" if blocked else "Libre"
            if len(set(directions))==2:
                status = "Corte al ir" if directions[0]=="BLOCKED" else "Corte al volver"
            cells.append(f'<td data-blocked="{str(blocked).lower()}">{status}</td>')
        rows.append(f'<tr data-route="{name}" data-area="{area}"><th scope="row">{label}</th>{"".join(cells)}'
                    '<td><button type="button" aria-controls="park" aria-pressed="false" '
                    f'aria-label="Resaltar {label.lower()} en el plano">Ver ruta</button></td></tr>')
        if name=="mirador_up":
            rows.append('<tr data-area="1" id="riser"><th scope="row">Puntos con piedra visible</th>'
                        f'<td>{risers[0]}</td><td>{risers[1]}</td><td><a href="#02-grao">Detalle</a></td></tr>')
    return "\n".join(rows)


def patio_steps(x, y, yaw):
    """Project the top faces of the patio stairs from the aligned Source mesh."""
    data = (ROOT / 'model_source/escala_pati.smd').read_text(encoding="utf-8-sig")
    triangles = data.split("triangles\n",1)[1].split("end\n",1)[0].splitlines()
    u,v = math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    levels = {}
    for i in range(0,len(triangles),4):
        if triangles[i] != "marc":
            continue
        verts = [list(map(float,row.split()[1:7])) for row in triangles[i+1:i+4]]
        if min(vertex[5] for vertex in verts)<.99:
            continue
        # Undo the interchange of X and Y in write_aligned_prop, then apply VMF yaw.
        xy = [(x+(-b*u-a*v)/UNITS, y+(-b*v+a*u)/UNITS) for a,b,*_ in verts]
        levels.setdefault(verts[0][2],[]).append(Polygon(xy))
    return [union_all(faces) for faces in levels.values()]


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
    parts = ['<svg viewBox="218 20 468 640" id="park" role="group" aria-label="Plano de R11 con el camino, el mirador, los juegos y la fuente del Porxo" xmlns="http://www.w3.org/2000/svg">']
    parts.append('<rect x="218" y="20" width="468" height="640" rx="14" fill="#eae6d9"/>')
    def projected(points):
        return " ".join(f"{u:.2f},{v:.2f}" for u,v in (project(x,y) for x,y in points))
    # Match the terrain generator's first-wins rule and preserve unpainted holes.
    frame = Polygon([survey.pixel(p) for p in ((218,20),(686,20),(686,660),(218,660))])
    colors = dict(vial="#bfbeb6", asphalt="#bfbeb6", llamborda="#b2b1ab", carril="#cc695c",
                  ratlla="#fffdf9", franja="#fffdf9", saulo="#e2c9a1", grass="#adc383", grass_dry="#c8c185", prat_jocs="#c2c88a",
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
    street = load(ROOT/"street-fronts.json")
    patio = street["patio_valles"]
    for first,last,*_ in street["frontage_west"]:
        origin,end = survey.pixel(first),survey.pixel(last)
        dx,dy = direction(origin,end)
        depth = patio["depth"] if first==patio["corner"] else 3.55
        ring = [origin,end,xy_add(end,(-dy,dx),depth),xy_add(origin,(-dy,dx),depth)]
        parts.append(f'<polygon points="{projected(ring)}" fill="#ead49d" stroke="#846743" stroke-width="1"/>')
    fence = [survey.pixel(patio[k]) for k in ("corner","fence")]
    parts.append(f'<polyline points="{projected(fence)}" stroke="#464542" stroke-width="1.7"/>')
    for name in ("north","valles","garraf","sw_return","sw_edge","terrace","ramp","stair_west","stair_east","property_line"):
        wall = [node[0] for node in survey.surface.profiles[name]]
        if name == "sw_return":
            wall = wall[:4]  # Match the open top exit in park_structures.
        if name == "sw_edge":
            wall = wall[1:]  # The retaining wall starts at the landing in escalera_sw.build_sw.
        # The terrace terrain includes the landing in its outline. There is
        # no retaining wall across that edge, matching park_structures.
        landing = 2+len(survey.surface.profiles["ramp"])
        runs = (wall[:landing],wall[landing:]) if name=="terrace" else (wall,)
        for run in runs:
            parts.append(f'<polyline points="{projected(run)}" fill="none" stroke="#947454" stroke-width="2"/>')
    for item in survey.park:
        if item["kind"] == "pergola":
            parts.append(f'<polygon points="{projected(survey.features[item["id"]])}" fill="#b69571"/>')
        elif item["kind"] == "fence":
            parts.append(f'<polyline points="{projected(survey.features[item["id"]])}" stroke="#694027" stroke-width="2.8" fill="none"/>')
    outline = projected(survey.player_boundary.exterior.coords)
    parts.append('<g id="boundary-r11" fill="none" stroke-linejoin="round">'
                 '<title>Límite de juego de R11</title>'
                 f'<polyline points="{outline}" stroke="#fffdf3" stroke-width="4.3"/>'
                 f'<polyline points="{outline}" stroke="#006454" stroke-width="2.6"/></g>')
    benches, gates, pins = [], [], {"escala": (509.,400.)}
    games = {
        "gronxadors": ("11-gronxadors","Columpios"),
        "caseta_escalada": ("10-valles","Caseta"),
        "pont_jocs": ("10-valles","Puente"),
        "xarxa_jocs": ("12-molles","Red"),
        "molla_roja": ("12-molles","Muelle rojo"),
        "molla_blava": ("12-molles","Muelle azul"),
    }
    game_links = []
    parts.append('<path d="M553 419L577 415 582 446 558 450Z" fill="#c2855c" stroke="#874720"/>')
    trees = "lledoner ombra_garraf platan pollancre arbre_parc arbre_parc_alt arbre_jove alzina olivera_placa arbrat_placeta alber_escala".split()
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"',block))
        if data.get("classname") != "prop_static":
            continue
        model = Path(data["model"]).stem
        x,y,_ = [float(n)/UNITS for n in data["origin"].split()]
        px,py = project(x,y)
        if model in games:
            slug,label=games[model]
            angle=screen_angle(float(data["angles"].split()[1]))
            game_links.append(f'<a id="game-{model}" class="game" href="#{slug}" transform="translate({px:.2f} {py:.2f}) rotate({angle:.2f})" '
                              f'aria-label="{label}"><title>{label}</title><circle r="8" fill="transparent"/>'
                              '<rect x="-5.5" y="-3" width="11" height="6" rx="1.5" stroke="#fff9e9" stroke-width=".95" fill="#8a3c6b"/></a>')
        if model in ("escala_pati", "font_porxo"):
            assert model not in pins, model
            if model=="escala_pati":
                treads = patio_steps(x,y,float(data["angles"].split()[1]))
                for step in treads:
                    for face in get_parts(step):
                        parts.append(f'<polygon points="{projected(face.exterior.coords)}" fill="#f3e4d7" stroke="#944522" stroke-width=".48"/>')
                if treads:
                    px,py = project(*union_all(treads).centroid.coords[0])
            if model=="font_porxo":
                pins[model] = (px,py)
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
    parts.extend(game_links)
    parts.append('<g id="labels" fill="#2a3c2b" font-family="system-ui,sans-serif" font-size="16" font-weight="650" stroke="#fcf9eb" stroke-width="3" paint-order="stroke">')
    parts.extend(['<text x="312" y="247" transform="rotate(-48 312 247)">C. Vallès</text>',
                  '<text x="417" y="580" transform="rotate(-29 417 580)">C. del Garraf</text>',
                  '<text x="562" y="414">Porxo</text>','<text x="363" y="456">Pista</text>',
                  '<text x="437" y="66">Cruce norte</text>', '<text x="369" y="259">Juegos</text>',
                  '<text x="312" y="585">Escalera sur</text>',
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
        gates.append(f'<a href="CompararR9.html#{shot}" class="gate" id="gate-{name}" aria-label="Ver puerta {label} en R9">'
                     f'<title>Puerta {label}</title><g transform="translate({x:.2f} {y:.2f})">'
                     '<circle r="11" fill="transparent"/><path d="M0 -7L7 0 0 7 -7 0Z" '
                     'fill="#ffbc37" stroke="#743217" stroke-linejoin="round" stroke-width="1.8"/></g></a>')
    parts.append('<g id="gates">'+''.join(gates)+'</g>')
    traces = route_geometry(lua)
    points = [traces[CAMI[0]][:2]] + [traces[key][2:] for key in CAMI]
    path = "M" + "L".join(f"{x} {y}" for x,y in points)
    parts.append('<a id="cami" href="#01-cami" aria-label="Camino de Garraf" fill="none" '
                 'stroke-linecap="round" stroke-linejoin="round"><title>Camino junto a Garraf</title>'
                 f'<path d="{path}" stroke="transparent" stroke-width="16"/>'
                 f'<path d="{path}" stroke="#fffdf3" stroke-width="7"/>'
                 f'<path d="{path}" stroke="#a74821" stroke-width="4.5"/></a>')
    for key,(x,y,u,v) in traces.items():
        parts.append(f'<g id="route-{key}" class="trace" stroke-linecap="round">'
                     f'<path d="M{x} {y}L{u} {v}" stroke="#fff" stroke-width="5.6"/>'
                     f'<path d="M{x} {y}L{u} {v}" stroke="#192634" stroke-width="3.3"/>'
                     f'<circle cx="{x}" cy="{y}" r="3" fill="#fff" stroke="#192634" stroke-width="1.5"/>'
                     f'<circle cx="{u}" cy="{v}" r="3" fill="#192634"/></g>')
    for model, slug, label, icon in (
            ("font_porxo", "13-font", "Fuente antigua del Porxo",
             '<path d="M0 -7Q-5 0 -5 2A5 5 0 1 0 5 2Q5 0 0 -7Z" fill="#11618c"/>'),
            ("escala", "02-grao", "Escalera del mirador",
             '<path d="M-6 6V2H-2V-2H2V-6H6M-6 6H6V-6" fill="#873827" stroke="#873827" stroke-width="1.2"/>')):
        if model in pins:
            px,py = pins[model]
            parts.append(f'<a id="pin-{model}" class="pin" href="#{slug}" transform="translate({px:.2f} {py:.2f})" '
                         f'aria-label="Ver {label.lower()}"><title>{label}</title><g>'
                         f'<circle r="9" stroke="#5d503e" stroke-width=".8" fill="#fffdf3"/>{icon}</g></a>')
    return '\n'.join(parts+['</svg>'])


if __name__=="__main__":
    page = ROOT/"Comparar.html"
    html = page.read_text(encoding='utf-8')
    for key, renderer in (("plano",render),("pruebas",render_results)):
        marker = f'<!-- {key} -->'
        start = html.index(marker)+len(marker)
        stop = html.index(f'<!-- fin {key} -->')
        html = html[:start]+'\n'+renderer()+'\n'+html[stop:]
    page.write_text(html,encoding='utf-8')
