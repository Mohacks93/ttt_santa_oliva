"""Check the regenerated street scene, packed resources and Sandbox trace log."""
import argparse
import io
import itertools
import json
import math
import re
import struct
import zipfile
from collections import Counter
from pathlib import Path

from shapely.geometry import LineString, Point

from compile_map import verify_bsp
from generate_map import ROOT, Survey, UNITS, xy_add, direction


def leaf_coverage(data):
    """Read the alpha channel in each DXT5 block, smallest mip first."""
    offset = 80
    for level in range(data[56]):
        count = max(1, (1 << level)//4)**2
        total = 0
        for a,b,raw in struct.iter_unpack("<BB6s8x", data[offset:offset+count*16]):
            table = [a,b]
            if a > b:
                table += [((7-i)*a+i*b)//7 for i in range(1,7)]
            else:
                table += [((5-i)*a+i*b)//5 for i in range(1,5)] + [0,255]
            bits = int.from_bytes(raw,"little")
            total += sum(table[(bits>>(3*n))&7] >= 125 for n in range(16))
        offset += count*16
        yield total/(count*16)


def check_textures():
    folder = ROOT / "assets/materials/santa_oliva"
    patches = " ".join(record[0] for record in json.loads((ROOT / "park-wear.json").read_text()))
    groups = {
        2048: "grass grass_dry relleu saulo masonry",
        1024: ("maons paredat maons_n paredat_n asphalt tree_bark escorca llisto court coping vial llosa walk terrace "
               "gespa_n pedra_n sorra_n ciment_n asfalt_n escocell " + patches),
        128: "brins",
        512: "llamborda franja vorera carril ratlla lama terra_jardi brot_fosc brot_parc brot_plata",
    }
    for size, names in groups.items():
        for name in names.split():
            data = (folder / (name + ".vtf")).read_bytes()
            assert data[:4] == b"VTF\0" and struct.unpack_from("<III", data, 4) == (7, 2, 80), name
            assert struct.unpack_from("<HH", data, 16) == (size, size), name
            alpha = name.startswith("brot_")
            assert struct.unpack_from("<I", data, 52)[0] == (15 if alpha else 13), name
            assert data[56] == size.bit_length(), name
            blocks = sum(max(1, size >> (2 + level)) ** 2 for level in range(data[56]))
            assert len(data) == 80 + blocks * (16 if alpha else 8), name
            if name.endswith("_n"):
                assert struct.unpack_from("<I", data, 20)[0] & 0x80, name
            if alpha:
                coverage = list(leaf_coverage(data))
                assert min(coverage) > .05, name
                assert max(abs(p-coverage[-1]) for p in coverage[2:]) < .06, name
                assert '"$alphatest" "1"' in (folder / (name + ".vmt")).read_text(), name
    for vmt in folder.glob("*.vmt"):
        for stem in re.findall(r'"\$(?:basetexture|bumpmap|detail)"\s+"santa_oliva/([^"]+)"',
                               vmt.read_text(encoding="utf-8-sig"), flags=re.I):
            assert (folder / (stem + ".vtf")).exists(), (vmt.name, stem)
    count = sum(len(names.split()) for names in groups.values())
    print(f"{count} texturas VTF verificadas con todos sus niveles de detalle")


def check_scene():
    check_textures()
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
    axes = []
    clearance = []
    for name,p,yaw in props:
        if name == "banc_llistons":
            along = (math.cos(yaw), math.sin(yaw))
            axis = LineString([xy_add(p,along,k) for k in (-.87,.87)])
            axes.append(axis)
            clearance.append(min(axis.distance(Point(t)) for t in trees))
        if name.split("_h")[0] in species or name in ("herba_baixa", "llum_difusor"):
            floor = next((mat for poly,mat in zones if poly.covers(Point(p))), None)
            if name == "herba_baixa":
                assert floor == "grass", (name,p,floor)
            if survey.perimeter.contains(Point(p)):
                assert floor not in ("llosa", "asphalt"), (name,p,floor)
    assert len(axes) == 18
    gap = min(a.distance(b) for a,b in itertools.combinations(axes,2))
    assert gap > .08, gap
    furniture = json.loads((ROOT / "park-props.json").read_text(encoding="utf-8-sig"))["features"]
    strip = [f for f in furniture if f["id"].startswith("arbol-valles-")]
    assert len(strip) == 13
    for f in strip:
        p = survey.verge(survey.pixel(f["center"]))
        assert min(math.dist(p,q) for q in trees) < .003, f["id"]
        assert next(mat for poly,mat in zones if poly.covers(Point(p))) == "escocell", f["id"]
    for name,p,w,h in survey.footprints():
        assert next(mat for poly,mat in zones if poly.covers(Point(p))) == name
        assert f'"material" "santa_oliva/{name}"' in vmf
    seats = [f for f in furniture if f["kind"] == "bench"]
    assert len(seats) == 14
    for item in seats:
        expected = survey.pixel(item["center"])
        yaw, = [angle for name, pos, angle in props
                if name == "banc_llistons" and math.dist(expected,pos) < .003]
        a = item["axis"]
        dx, dy = direction(survey.pixel(a[:2]),survey.pixel(a[2:]))
        fx, fy = math.sin(yaw), -math.cos(yaw)
        tx, ty = direction(expected,survey.pixel(item["faces"]))
        assert abs(fx*dx + fy*dy) < .001 and fx*tx + fy*ty > .85, item["id"]
    for item in furniture:
        if item["kind"] == "fixture":
            assert counts[item["model"]] == 1, item["id"]
    assert counts["gronxadors"] == 1
    for section, n in (("central",4),("norte",5),("sur",2)):
        for i in range(n):
            assert counts[f"clos_{section}_{i}"] == 1
    print(f"{len(seats)} orientaciones verificadas, separación mínima de ejes {gap:.2f} m")
    assert min(clearance) > .42, min(clearance)
    for name in ("finestral_porxo","barana_escala","arc_descarrega","porta_capella",
                 "armari_escala","fita_porxo","fanal_placeta","arbrat_placeta"):
        assert counts[name] == 1, name
    assert counts["test_porxo"] == 2 and counts["registre"] == 6
    for name,n in (("aparcabicis",3),("passama_west",1),("passama_east",1),("fanal_nord",2),
                   ("senyal_doble",1),("fita_turisme",2),("gelosia_pergola",36),("heura_penjant",5)):
        assert counts[name] == n, (name, counts[name])
    assert counts["arc_valles"] == 3 and counts["ull_de_bou"] == 2
    assert sum(counts[model] for model in counts if re.search(r"_h[0-9]+$", model)) == 14
    print(f"{len(props)} instancias, {len(counts)} modelos en la escena, {len(trees)} árboles")
    print(f"{len(clearance)} bancos, distancia mínima de su eje al tronco {min(clearance):.2f} m")
    print(f"{counts['herba_baixa']} matas de hierba sobre césped")
    return counts


def check_build(log):
    assets = ROOT / "assets"
    files = [p.relative_to(assets).as_posix() for p in assets.rglob("*") if p.is_file()]
    bsp = ROOT / "ttt_santa_oliva.bsp"
    version = verify_bsp(bsp, files)
    # A stale VTF or MDL can have the right name and still pass the load test.
    with bsp.open("rb") as stream:
        header=stream.read(1036)
        assert all(struct.unpack_from("<I",header,12+16*i)[0] for i in (8,53)), "Falta LDR o HDR"
        offset,length=struct.unpack_from("<II",header,8+16*40)
        stream.seek(offset)
        with zipfile.ZipFile(io.BytesIO(stream.read(length))) as pack:
            names={key.replace("\\","/").lower():key for key in pack.namelist()}
            for name in files:
                assert pack.read(names[name.lower()])==(assets/name).read_bytes(), name
    print(f"Iluminación LDR y HDR, {len(files)} archivos idénticos a los de assets")
    data = log.read_text(encoding="utf-8-sig")
    assert "[ERROR]" not in data and "SANTA_PORTAL fraction=1.0000 startsolid=false" in data
    feet = re.search(r"SANTA_FEET count=72 min_mm=([-\d.]+) max_mm=([-\d.]+)", data)
    assert feet and -18 <= float(feet[1]) <= float(feet[2]) <= 6, "Apoyos de banco"
    assert "SANTA_FOOT " not in data
    print(f"72 apoyos de banco, entre {feet[1]} y {feet[2]} mm respecto al suelo del BSP")
    boards = re.findall(r"SANTA_MESH models/santa_oliva/clos_\w+.mdl triangles=(\d+)", data)
    assert len(boards) == 11 and sum(map(int, boards)) < 25000
    for label in ("porxo_up", "porxo_down", "jocs_nord", "jocs_centre", "jocs_est"):
        assert f"SANTA_ROUTE {label} OK " in data
    for target in ("FENCE", "BARRIER mirador", "BARRIER valles", "BARRIER limit_w",
                   "BARRIER limit_n", "BARRIER limit_nord_pas", "BARRIER limit_s"):
        hit = re.search("SANTA_" + target + r" fraction=([\d.]+) startsolid=false", data)
        assert hit and 0 < float(hit[1]) < 1, target
    for label, ext in (("MATERIAL", ".vmt"), ("MODELS", ".mdl")):
        n = sum(p.endswith(ext) for p in files)
        assert f"SANTA_{label} checked={n} errors=0" in data
    for tree in "lledoner ombra_garraf platan pollancre arbre_jove alzina olivera_placa".split():
        mesh = re.search(rf"SANTA_MESH models/santa_oliva/{tree}\.mdl triangles=(\d+)", data)
        assert mesh and int(mesh[1]) >= 4000, tree
    assert "SANTA_CAPTURE_DONE 15" in data and len(list(log.parent.glob("*.jpg"))) == 15
    print(f"BSP v{version}, {len(files)} recursos, portal, 7 barreras y 15 vistas verificados")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    check_scene()
    if args.log:
        check_build(args.log)
