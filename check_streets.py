"""Check the regenerated street scene, packed resources and Sandbox trace log."""
import argparse
import itertools
import math
import re
from collections import Counter
from pathlib import Path

from shapely.geometry import LineString, Point

from compile_map import verify_bsp
from generate_map import ROOT, Survey, UNITS, xy_add


def check_scene():
    survey = Survey(ROOT / "geodatos")
    zones = survey.zone_list()
    vmf = (ROOT / "ttt_santa_oliva.vmf").read_text(encoding="utf-8-sig")
    props = []
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"', block))
        if data.get("classname") != "prop_static":
            continue
        model = Path(data["model"])
        assert (ROOT / "assets" / model).is_file(), model
        pos = tuple(float(n) / UNITS for n in data["origin"].split())
        yaw = math.radians(float(data["angles"].split()[1]))
        props.append((model.stem, pos[:2], yaw))
    counts = Counter(name for name, p, yaw in props)
    species = "lledoner ombra_garraf platan pollancre arbre_jove alzina olivera_placa arbrat_placeta".split()
    trees = [p for name, p, yaw in props if name.split("_h")[0] in species]
    distances = [math.dist(a,b) for a,b in itertools.combinations(trees,2)]
    assert min(distances) > 1, min(distances)
    clearance = []
    for name,p,yaw in props:
        if name == "banc_llistons":
            along = (math.cos(yaw), math.sin(yaw))
            axis = LineString([xy_add(p,along,k) for k in (-.87,.87)])
            clearance.append(min(axis.distance(Point(t)) for t in trees))
        if name.split("_h")[0] in species or name in ("herba_baixa", "llum_difusor"):
            floor = next((mat for poly,mat in zones if poly.covers(Point(p))), None)
            if name == "herba_baixa":
                assert floor == "grass", (name,p,floor)
            if survey.perimeter.contains(Point(p)):
                assert floor not in ("llosa", "asphalt"), (name,p,floor)
    assert min(clearance) > .42, min(clearance)
    for name in ("finestral_porxo","barana_escala","arc_descarrega","porta_capella",
                 "armari_escala","fita_porxo","fanal_placeta","arbrat_placeta"):
        assert counts[name] == 1, name
    assert counts["test_porxo"] == 2 and counts["registre"] == 3
    assert counts["arc_valles"] == 3
    assert sum(counts[model] for model in counts if re.search(r"_h[0-9]+$", model)) == 14
    print(f"{len(props)} instancias, {len(counts)} modelos en la escena, {len(trees)} árboles")
    print(f"{len(clearance)} bancos, distancia mínima de su eje al tronco {min(clearance):.2f} m")
    print(f"{counts['herba_baixa']} matas de hierba sobre césped")
    return counts


def check_build(log):
    assets = ROOT / "assets"
    files = [p.relative_to(assets).as_posix() for p in assets.rglob("*") if p.is_file()]
    version = verify_bsp(ROOT / "ttt_santa_oliva.bsp", files)
    data = log.read_text(encoding="utf-8-sig")
    assert "[ERROR]" not in data and "SANTA_PORTAL fraction=1.0000 startsolid=false" in data
    for label in ("porxo_up", "porxo_down"):
        assert f"SANTA_ROUTE {label} OK " in data
    for target in ("FENCE", "BARRIER mirador", "BARRIER valles", "BARRIER limit_w",
                   "BARRIER limit_n", "BARRIER limit_s"):
        hit = re.search("SANTA_" + target + r" fraction=([\d.]+) startsolid=false", data)
        assert hit and 0 < float(hit[1]) < 1, target
    for label, ext in (("MATERIAL", ".vmt"), ("MODELS", ".mdl")):
        n = sum(p.endswith(ext) for p in files)
        assert f"SANTA_{label} checked={n} errors=0" in data
    assert "SANTA_CAPTURE_DONE 15" in data and len(list(log.parent.glob("*.jpg"))) == 15
    print(f"BSP v{version}, {len(files)} recursos, portal, 6 barreras y 15 vistas verificados")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    check_scene()
    if args.log:
        check_build(args.log)
