"""Embed a plan of the actual VMF and the test cameras into the offline viewer."""
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from generate_map import Survey, UNITS, ORIGIN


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
    parts = ['<svg viewBox="252 71 393 528" id="park" role="img" aria-label="Plano del parque, ampliación del paso norte y sentido de los dieciocho bancos" xmlns="http://www.w3.org/2000/svg">']
    parts.append('<rect x="252" y="71" width="393" height="528" rx="14" fill="#efebde"/>')
    palette = dict(road_axis="#d5d3c8",gravel="#e2c9a1",grass="#aaba80",court="#fcf9eb",footpath="#fcf9eb",
                   low_wall="#957956",stairs="#e9dcc6",terrace="#d7baa5",pergola="#a18564",
                   portal_paving="#957956",brick_paving="#b76d52",retaining_wall="#947454",fence="#775131")
    order = list(palette)
    for item in sorted(survey.park,key=lambda f:order.index(f["kind"])):
        kind = item['kind']
        color = palette[kind]
        if item['geometry']=='circle':
            x,y = item['center']
            parts.append(f'<circle cx="{x}" cy="{y}" r="{item["radius_px"]}" fill="{color}"/>')
        else:
            coords = " ".join(f"{x},{y}" for x,y in item['points'])
            if item['geometry']=='line':
                width = 25 if kind=='road_axis' else 2
                parts.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="{width}" fill="none"/>')
            else:
                parts.append(f'<polygon points="{coords}" fill="{color}"/>')
    def projected(points):
        return " ".join(f"{u:.2f},{v:.2f}" for u,v in (project(x,y) for x,y in points))
    for zone, mat in survey.zone_list():
        if mat == "carril":
            parts.append(f'<polygon points="{projected(zone.exterior.coords)}" fill="#bf6959" stroke="#fffdf9" stroke-width="1"/>')
    wall = [node[0] for node in survey.surface.profiles["north"]]
    parts.append(f'<polyline points="{projected(wall)}" fill="none" stroke="#947454" stroke-width="2"/>')
    benches = []
    trees = "lledoner ombra_garraf platan pollancre arbre_jove alzina olivera_placa arbrat_placeta".split()
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"',block))
        if data.get("classname") != "prop_static":
            continue
        model = Path(data["model"]).stem
        x,y,_ = [float(n)/UNITS for n in data["origin"].split()]
        px,py = project(x,y)
        if model.split("_h")[0] in trees:
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="6" fill="#50713e" opacity=".63"/>')
        elif model in ("llorer_jardi", "gerani_vermell", "gerani_rosat"):
            fill = "#50713e" if model == "llorer_jardi" else "#ac4e44"
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.1" fill="{fill}"/>')
        if model=="banc_llistons":
            theta = screen_angle(float(data["angles"].split()[1]))
            benches.append(f'<path class="seat" transform="translate({px:.2f} {py:.2f}) rotate({theta:.2f})" d="M-5 -2H5V2H-5Z M-3 3H3L0 8Z" fill="#522b1f" stroke="#fff8e4" stroke-width=".7"/>')
    assert len(benches)==18
    parts.extend(benches)
    # Show the actual change of player boundary, independently of the survey.
    extra = survey.player_boundary.difference(survey.perimeter)
    assert extra.geom_type == "Polygon" and not extra.interiors
    coords = projected(extra.exterior.coords)
    parts.append(f'<polygon id="pas" points="{coords}" fill="#f3b73c" stroke="#86370e" stroke-width="2"/>')
    parts.append('<g fill="#4a5640" font-family="system-ui,sans-serif" font-size="13" font-weight="600">')
    parts.extend(['<text x="298" y="170">C. Vallès</text>','<text x="360" y="542">C. del Garraf</text>',
                  '<text x="490" y="478">Porxo</text>','<text x="371" y="454">Pista</text>',
                  '<text x="281" y="110" text-anchor="middle">N</text>',
                  '<path d="M281 117l-7 22 7-5 7 5Z"/>'])
    parts.append(f'<path d="M275 580h{10/scale:.3f}" stroke="#4a5640" stroke-width="3"/><text x="275" y="573">10 m</text></g>')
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
    return '\n'.join(parts+['</svg>'])


if __name__=="__main__":
    page = ROOT/"Comparar.html"
    html = page.read_text(encoding='utf-8')
    start = html.index('<!-- plano -->')+len('<!-- plano -->')
    stop = html.index('<!-- fin plano -->')
    page.write_text(html[:start]+'\n'+render()+'\n'+html[stop:],encoding='utf-8')
