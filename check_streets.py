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

from shapely.geometry import LineString, MultiLineString, Point, Polygon

from check_levels import R8_ROUTES
from compile_map import verify_bsp
from generate_map import ROOT, Survey, UNITS, xy_add, direction, rectangle
from mobiliari import BENCHES, BINS


FENCE_RUNS = (("norte", 5), ("central", 4), ("sur", 2))
PLAY_MODELS = {"caseta_escalada", "molla_roja", "molla_blava", "xarxa_jocs", "pont_jocs", "gronxadors"}
SEATS = {"banc_llistons", "banc_passeig"}
BIN = "paperera_passeig"


def check_playground(survey, props, furniture, lua):
    # Complete the three doorways temporarily to inspect the outer boundary.
    chains = [survey.features["vallado-juegos-" + name] for name, _ in FENCE_RUNS]
    border = Polygon(list(itertools.chain.from_iterable(chains)))
    assert border.is_valid and Polygon(survey.features["parterre-juegos"]).contains(border)
    assert not {"parterre-central", "parterre-norte"}.intersection(survey.features)
    fence = MultiLineString(chains)
    openings = [LineString([chains[i-1][-1], chain[0]]) for i, chain in enumerate(chains)]
    assert all(1.70 < door.length - .116 < 2.35 for door in openings)

    # Match the VMF origins and local X axes to the fitted sections. A stale
    # pair of internal rails could otherwise pass a model-count check.
    rails = {name: (p, yaw) for name, p, yaw in props if name.startswith("clos_")}
    assert sum(name.startswith("clos_") for name, _, _ in props) == len(rails) == 11
    for (name, count), chain in zip(FENCE_RUNS, chains):
        assert len(chain) == count + 1
        for i, (a, b) in enumerate(zip(chain, chain[1:])):
            model = f"clos_{name}_{i}"
            p, yaw = rails[model]
            assert math.dist(p, LineString([a,b]).centroid.coords[0]) < .003, model
            assert math.dist(direction(a,b), (math.cos(yaw), math.sin(yaw))) < .001, model

    inside = Counter(name for name, p, _ in props if border.contains(Point(p)))
    assert inside["banc_passeig"] == 0 and not inside["banc_llistons"] and not inside[BIN]
    assert all(inside[name] == 1 for name in PLAY_MODELS)
    for item in furniture:
        if item["id"].startswith("banco-juegos-"):
            assert not border.contains(Point(survey.pixel(item["center"])))
        model = "gronxadors" if item["kind"] == "swing" else item.get("model")
        if model in PLAY_MODELS:
            p, = [pos for name, pos, _ in props if name == model]
            assert math.dist(p, survey.pixel(item["center"])) < .003, model

    # R9 opens each leaf before trace-testing the corresponding entrance.
    # Those three walks now share a Lua table with the hinge tests.
    walks = re.findall(r'walk\("(jocs_[a-z]+)",\s*([\d.,\s]+)\)', lua)
    gates = lua.split("local gates=",1)[1].split("for _,g in ipairs(gates)",1)[0]
    walks.extend(("jocs_"+key,coords) for key,coords in
                 re.findall(r'\{"(nord|centre|est)",([\d.,\s]+)\}',gates))
    routes = {}
    for label, coords in walks:
        x,y,u,v = map(float, coords.split(",")[:4])
        route = LineString([survey.pixel((x,y)), survey.pixel((u,v))])
        assert route.distance(fence) > 16/UNITS * math.sqrt(2) + .060, label
        routes[label] = route
    for label, opening in zip(("jocs_nord", "jocs_est", "jocs_centre"), openings):
        assert routes[label].crosses(opening), label
    crossing = routes["jocs_unit"]
    assert border.contains(crossing) and list(crossing.coords)[::-1] == list(routes["jocs_tornada"].coords)
    assert 1.59 < crossing.intersection(Polygon(survey.features["paseo-diagonal-norte"])).length < 1.70
    print(f"Recinto infantil de {border.area:.2f} m², seis juegos, bancos exteriores y tres accesos con las puertas abiertas")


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
        2048: "grass grass_dry relleu saulo masonry asfalt_garraf",
        1024: ("maons paredat maons_n paredat_n asphalt tree_bark escorca llisto court coping vial llosa walk terrace "
               "granulat_n roure_fumat pas_roig formigo gespa_n pedra_n sorra_n ciment_n asfalt_n escocell " + patches),
        128: "brins fulla_ventall_0 fulla_ventall_1 fulla_ventall_2",
        256: "senyal_p",
        512: "granit_sw fosa_sw suro_blanc senyal_pas llamborda_nord forja_parc vorada panot panot_sud llamborda franja vorera carril ratlla lama terra_jardi brot_fosc brot_parc brot_plata",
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
    for name in ("asfalt_garraf","pas_roig","ratlla"):
        assert '"$bumpmap" "santa_oliva/granulat_n"' in (folder/(name+".vmt")).read_text(), name
    for finish,scan in (("ferro","dark"),("llisto","llisto"),("zinc","metal")):
        source = (folder/f"puerta_{finish}.vmt").read_text(encoding="utf-8-sig")
        assert source.startswith("LightmappedGeneric") and f'"$basetexture" "santa_oliva/{scan}"' in source, finish
    for name in ("forja_parc","roure_fumat"):
        source = (folder/(name+".vmt")).read_text(encoding="utf-8-sig")
        assert source.startswith("VertexLitGeneric") and f'"$basetexture" "santa_oliva/{name}"' in source, name
    count = sum(len(names.split()) for names in groups.values())
    print(f"{count} texturas VTF verificadas con todos sus niveles de detalle")


def check_junctions(survey, zones, props):
    from viales import PARK, SOUTH
    def surface(p):
        return next((name for poly,name in zones if poly.covers(Point(p))), None)

    kerbs = [LineString([survey.pixel(q) for q in chain]) for chain in (PARK,SOUTH)]
    widths = []
    for step in range(8,95):
        pt=kerbs[0].interpolate(step*.01,normalized=True)
        other=kerbs[1].interpolate(kerbs[1].project(pt))
        span=LineString([pt,other])
        widths.append(span.length)
        for t in (0,.04,.5,.96,1):
            p=span.interpolate(t,normalized=True)
            assert surface(p)==("asfalt_garraf" if t==.5 else "vorada" if t in (0,1) else "vorada_plana"), (step,t,surface(p))
    assert min(widths)>4.0 and max(widths)<5.0
    for target,pts in {"formigo":[(301,535),(308,533)],"pas_roig":[(570,111),(598,94),(596,75),(604,57)],
                       "asfalt_garraf":[(550,105),(583,70),(616,82),(651,27)],"ratlla":[(626,47)],
                       "llamborda_nord":[(615,119),(607,137)],"panot":[(369,541),(469,485)],
                       "escocell":[(323,563.5)],"terra_jardi":[(639,93),(660,69)]}.items():
        for pt in pts:
            assert surface(survey.pixel(pt))==target,(pt,target,surface(survey.pixel(pt)))
    for name,p,_ in props:
        if name in ("registre", "pas_vianants"):
            continue
        if name.startswith(("arbre","alzina","lledoner","olivera","platan","pollancre","ombra")):
            assert surface(p)!="pas_roig", (name,p)
    print(f"Garraf, 87 secciones con bordillos separados entre {min(widths):.2f} y {max(widths):.2f} m")


def check_furniture(survey, zones, items, placements, trees):
    """Check all four feet, the full footprint and the direction of each seat."""
    inventory = Counter(name for name, _, _ in placements)
    assert inventory == {"banc_llistons":13, "banc_passeig":12, BIN:4}, inventory
    expected = {}
    for item in [i for i in items if i["kind"]=="bench"] + list(BENCHES+BINS):
        key = item["id"]
        model = item.get("model", "banc_llistons")
        if key.startswith(("banco-norte-","banco-juegos-","banco-paso-norte")):
            model = "banc_passeig"
        p = survey.pixel(item["center"])
        axis = item["axis"]
        u = direction(survey.pixel(axis[:2]),survey.pixel(axis[2:]))
        expected[key] = model, p, u, direction(p,survey.pixel(item["faces"]))

    # The four seats on the Placeta sit on a raised platform above the TIN.
    origin = survey.pixel((592,524))
    tangent = direction(origin,survey.pixel((531,561)))
    front = tangent[1],-tangent[0]
    for index, distance in enumerate((1.66,3.54,5.42,8.77)):
        p = xy_add(xy_add(origin,tangent,distance),front,.72)
        expected[f"placeta-{index}"] = "banc_llistons", p, tangent, front

    fence = MultiLineString([survey.features["vallado-juegos-"+name] for name,_ in FENCE_RUNS])
    walls = MultiLineString([[row[0] for row in survey.surface.profiles[name]]
                             for name in ("terrace","ramp")])
    footprints = {}
    feet = []
    for model,(x,y,z),(pitch,yaw,roll) in placements:
        p = (x,y)
        matches = [key for key,(name,q,_,_) in expected.items() if model==name and math.dist(q,p)<.003]
        assert len(matches)==1, (model,p,matches)
        key, = matches
        _,_,axis,face = expected.pop(key)
        u = math.cos(yaw), math.sin(yaw)
        v = math.sin(yaw), -math.cos(yaw)
        assert abs(roll)<1e-5 and abs(v[0]*axis[0]+v[1]*axis[1])<.001, key
        assert v[0]*face[0]+v[1]*face[1]>.85, key

        seat = model in SEATS
        center = xy_add(p,v,-.064) if seat else p
        length,depth = (.905,.64) if seat else (.28,.45)
        shape = Polygon(rectangle(xy_add(center,u,-length),xy_add(center,u,length),depth))
        footprints[key] = shape
        if model in ("banc_passeig",BIN):
            assert fence.distance(shape)>.09 and walls.distance(shape)>.23, key
            assert min(Point(t).distance(shape) for t in trees)>.17, key
        # Source rotates the long axis in pitch before yaw. Positive pitch
        # lowers the right-hand foot. Both transverse offsets are sampled.
        arm = .682 if seat else .247
        for dx in (-arm,arm):
            for dy in ((-.26,.26) if seat else (0,)):
                q = xy_add(xy_add(p,u,dx*math.cos(pitch)),v,dy)
                base = 7.84 if key.startswith("placeta-") else survey.ground(q)
                error = (z - dx*math.sin(pitch) - base)*1000
                assert -18<=error<=6, (key,q,error)
                feet.append(error)
                if model in ("banc_passeig",BIN):
                    mat = next((name for poly,name in zones if poly.covers(Point(q))),"saulo")
                    required = "saulo"
                    if key in ("banco-paso-norte","papelera-fuente"):
                        required="llamborda_nord"
                    assert mat == required, (key,q,mat)
    assert not expected and len(feet)==108, expected
    for a,b in itertools.combinations(footprints,2):
        assert footprints[a].disjoint(footprints[b]), (a,b)
    print(f"25 bancos y cuatro papeleras, ejes y huellas verificados, "
          f"108 apoyos de {min(feet):.2f} a {max(feet):.2f} mm sobre la malla")


def check_ramp_trees(survey, instances):
    """Player traces cannot catch leaves or branches of non-solid models."""
    import numpy as np
    west = survey.surface.profiles["ramp"]
    east = survey.surface.profiles["terrace"][2:2+len(west)]
    axis = [((np.array(a)+b)/2, z) for (a,_,z,_),(b,*_) in zip(west,east)]
    path = LineString([p for p,z in axis])
    tested = 0
    for name,p,angles in instances:
        if path.distance(Point(p[:2])) > 6:
            continue
        pitch,yaw,roll = angles
        assert abs(pitch)+abs(roll) < 1e-6, name
        smd = (ROOT / "model_source" / (name+".smd")).read_text().split("triangles")[1]
        vertices = np.array([line.split()[1:4] for line in smd.splitlines()
                             if line.startswith("0 ")], dtype=float) / UNITS
        c,s = math.cos(yaw),math.sin(yaw)
        vertices = vertices @ np.array([[c,s,0],[-s,c,0],[0,0,1]]) + p
        # Reject triangles whose bounds overlap the centre strip up to head height.
        for (a,z),(b,h) in zip(axis,axis[1:]):
            length = math.dist(a,b)
            u = (b-a)/length
            xy = vertices[:,:2]-a
            along = xy @ u
            across = xy @ (-u[1],u[0])
            above = vertices[:,2] - z - along*((h-z)/length)
            bounds = np.stack((along,across,above),axis=1).reshape(-1,3,3)
            inside = np.all(bounds.min(axis=1) < (length,.65,2.1), axis=1)
            inside &= np.all(bounds.max(axis=1) > (0,-.65,0), axis=1)
            assert not inside.any(), f"{name} invade la rampa junto a {a}"
        tested += 1
    assert tested, "No se encontró el arbolado de la rampa"
    print(f"{tested} árboles y arbustos junto a la rampa, franja central de 1.30 × 2.10 m libre de ramas")


def check_scene():
    check_textures()
    survey = Survey(ROOT / "geodatos")
    zones = survey.zone_list()
    vmf = (ROOT / "ttt_santa_oliva.vmf").read_text(encoding="utf-8-sig")
    lua = (ROOT / "tests/capture_casas.lua").read_text(encoding="utf-8-sig")
    for name in ("puerta_ferro","puerta_zinc","puerta_llisto","asfalt_garraf","pas_roig","ratlla"):
        assert f'"material" "santa_oliva/{name}"' in vmf, name
    props = []
    placements = []
    vegetation = []
    species = "lledoner ombra_garraf platan pollancre arbre_jove alzina olivera_placa arbrat_placeta alber_escala".split()
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"', block))
        if data.get("classname") != "prop_static":
            continue
        model = Path(data["model"])
        assert (ROOT / "assets" / model).is_file(), model
        pos = tuple(float(n) / UNITS for n in data["origin"].split())
        angles = tuple(math.radians(float(a)) for a in data["angles"].split())
        props.append((model.stem, pos[:2], angles[1]))
        if model.stem.split("_h")[0] in species or model.stem in ("matoll","llorer_jardi"):
            vegetation.append((model.stem,pos,angles))
        if model.stem in SEATS or model.stem==BIN:
            placements.append((model.stem,pos,angles))
    counts = Counter(name for name, p, yaw in props)
    check_ramp_trees(survey, vegetation)
    trees = [p for name, p, yaw in props if name.split("_h")[0] in species]
    distances = [math.dist(a,b) for a,b in itertools.combinations(trees,2)]
    assert min(distances) > 1, min(distances)
    axes = []
    clearance = []
    for name,p,yaw in props:
        if name in SEATS:
            along = (math.cos(yaw), math.sin(yaw))
            axis = LineString([xy_add(p,along,k) for k in (-.87,.87)])
            axes.append(axis)
            clearance.append(min(axis.distance(Point(t)) for t in trees))
        if name.split("_h")[0] in species or name in ("herba_baixa", "llum_difusor"):
            floor = next((mat for poly,mat in zones if poly.covers(Point(p))), None)
            if name == "herba_baixa":
                assert floor == "grass", (name,p,floor)
            if name == "alber_escala":
                assert floor == "escocell", (name,p,floor)
            if survey.perimeter.contains(Point(p)):
                assert floor not in ("llosa", "asphalt"), (name,p,floor)
    assert len(axes) == 25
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
    check_furniture(survey,zones,furniture,placements,trees)
    for item in furniture:
        if item["kind"] == "fixture":
            assert counts[item["model"]] == 1, item["id"]
    check_playground(survey, props, furniture, lua)
    check_junctions(survey, zones, props)
    print(f"Separación mínima de ejes de asiento {gap:.2f} m")
    assert min(clearance) > .42, min(clearance)
    for name in ("finestral_porxo","barana_escala","arc_descarrega","porta_capella",
                 "armari_escala","fita_porxo","fanal_placeta","arbrat_placeta","alber_escala"):
        assert counts[name] == 1, name
    assert counts["test_porxo"] == 2 and counts["registre"] == 6
    for name,n in (("porta_serveis",1),("graons_valles",1),("pilona_valles",7),("tapa_valles",1),
                   ("embornal_garraf",4),("pantalla_garraf",3),("margallo_nord",3),
                   ("pas_blau",1),("pas_vianants",1),("placa_parking",1),("aparcabicis",3),("passama_west",1),("passama_east",1),("fanal_nord",2),
                   ("senyal_doble",1),("fita_turisme",1),("font_valles",1),("font_porxo",1),("reixa_font",1),("plafo_parc",1),("armari_font",1),("canal_font",7),("escala_pati",1),("gelosia_pergola",36),("heura_penjant",5)):
        assert counts[name] == n, (name, counts[name])
    assert counts["arc_valles"] == 3 and counts["ull_de_bou"] == 2
    assert sum(counts[model] for model in counts if re.search(r"_h[0-9]+$", model)) == 14
    print(f"{len(props)} instancias, {len(counts)} modelos en la escena, {len(trees)} árboles")
    print(f"{len(clearance)} bancos, distancia mínima de su eje al tronco {min(clearance):.2f} m")
    print(f"{counts['herba_baixa']} matas de hierba sobre césped")
    return counts


def check_road_faces(bsp):
    """Check the rendered VBSP v20 faces, including gaps narrower than a hull trace."""
    import numpy as np
    from shapely.ops import unary_union
    from viales import PARK, SOUTH
    survey = Survey(ROOT/"geodatos")
    # Keep clear of the physical kerb and its gutter. Include the red paint.
    road = Polygon([survey.pixel(q) for q in PARK + SOUTH[::-1]]).buffer(-.38)
    # Project actual stone faces onto the final step. Ignore only the masonry
    # cheeks at the sides and allow 1 mm for BSP vertex quantisation.
    from shapely.geometry import box
    west = survey.surface.profiles["stair_west"]
    a, b = west[0][0], survey.surface.profiles["stair_east"][0][0]
    dx,dy = direction(a,b)
    top = west[0][2]
    rise = (top - west[3][2]) / sum(survey.surface.flights["mirador"])
    step = box(.24,top-rise,math.dist(a,b)-.24,top)
    stone = []
    covered = []
    with bsp.open("rb") as stream:
        header = stream.read(1036)
        assert struct.unpack_from("<I", header, 4)[0] == 20

        def lump(index):
            offset, length = struct.unpack_from("<II", header, 8 + index*16)
            stream.seek(offset)
            return stream.read(length)

        vertices = np.frombuffer(lump(3), "<f4").reshape(-1,3) / UNITS
        edges = np.frombuffer(lump(12), "<u2").reshape(-1,2)
        surfedges = np.frombuffer(lump(13), "<i4")
        texinfo = np.frombuffer(lump(6), "<i4").reshape(-1,18)
        texdata = np.frombuffer(lump(2), "<i4").reshape(-1,8)
        strings = lump(43)
        names = [strings[i:].split(b"\x00",1)[0].lower() for i in np.frombuffer(lump(44), "<i4")]
        faces = lump(7)
        for offset in range(0,len(faces),56):
            start,n,texture = struct.unpack_from("<ihh",faces,offset+4)
            if texture < 0 or n < 3:
                continue
            name = names[texdata[texinfo[texture,17],3]]
            if name == b"santa_oliva/coping":
                sides = surfedges[start:start+n]
                points = vertices[edges[np.abs(sides),(sides < 0).astype(int)]]
                xy = points[:,:2] - a
                if np.abs(xy @ (-dy,dx)).max() < .003:
                    wall = Polygon(np.column_stack((xy @ (dx,dy), points[:,2])))
                    if wall.area > .00001:
                        stone.append(wall.buffer(.001))
                continue
            if name not in (b"santa_oliva/asfalt_garraf", b"santa_oliva/pas_roig",
                            b"santa_oliva/vorada_plana", b"santa_oliva/vorada"):
                continue
            sides = surfedges[start:start+n]
            points = vertices[edges[np.abs(sides),(sides < 0).astype(int)]]
            outline = Polygon(points[:,:2])
            if outline.area < .00001 or not outline.intersects(road):
                continue
            # Exclude backing brushes 22 mm below grade. Allow half a
            # millimetre of rounding at either side of a shared edge.
            x,y,z = points.mean(axis=0)
            if survey.ground((float(x),float(y))) - z < .011:
                covered.append(outline.buffer(.0005))
    gap = step.difference(unary_union(stone)).area
    assert gap < .00001, f"Hueco del mirador de {gap:.6f} m²"
    print(f"Mirador, contrahuella de {rise*100:.2f} cm, {gap:.6f} m² sin cubrir entre los muros")
    missing = road.difference(unary_union(covered)).area
    assert missing < .0001, f"Faltan {missing:.5f} m² de calzada"
    print(f"Garraf, {road.area:.2f} m² del interior de la calzada, {missing:.6f} m² sin cubrir")


def check_build(log, bsp=ROOT/"ttt_santa_oliva.bsp", fast=False):
    assets = ROOT / "assets"
    files = [p.relative_to(assets).as_posix() for p in assets.rglob("*") if p.is_file()]
    version = verify_bsp(bsp, files)
    check_road_faces(bsp)
    # A stale VTF or MDL can have the right name and still pass the load test.
    with bsp.open("rb") as stream:
        header=stream.read(1036)
        assert struct.unpack_from("<I",header,12+16*8)[0], "Falta iluminación LDR"
        if not fast:
            assert struct.unpack_from("<I",header,12+16*53)[0], "Falta iluminación HDR"
        offset,length=struct.unpack_from("<II",header,8+16*40)
        stream.seek(offset)
        with zipfile.ZipFile(io.BytesIO(stream.read(length))) as pack:
            names={key.replace("\\","/").lower():key for key in pack.namelist()}
            for name in files:
                assert pack.read(names[name.lower()])==(assets/name).read_bytes(), name
    lighting = "LDR de prueba" if fast else "LDR y HDR"
    print(f"Iluminación {lighting}, {len(files)} archivos idénticos a los de assets")
    data = log.read_text(encoding="utf-8-sig")
    assert "[ERROR]" not in data and "SANTA_PORTAL fraction=1.0000 startsolid=false" in data
    lane = re.search(r"SANTA_LANE samples=(\d+) errors=0 max_mm=([\d.]+)", data)
    assert lane and int(lane[1]) >= 2600 and float(lane[2]) < 20, "Discontinuidad en Garraf"
    print(f"Garraf, {lane[1]} muestras de asfalto, salto máximo de {lane[2]} mm")
    for label,count,name in (("FEET",100,"banco"),("BINS",8,"papelera")):
        feet = re.search(rf"SANTA_{label} count={count} min_mm=([-\d.]+) max_mm=([-\d.]+)", data)
        assert feet and -18 <= float(feet[1]) <= float(feet[2]) <= 6, f"Apoyos de {name}"
        print(f"{count} apoyos de {name}, entre {feet[1]} y {feet[2]} mm respecto al suelo del BSP")
    assert "SANTA_FOOT " not in data
    meshes = re.findall(r"SANTA_MESH models/santa_oliva/(\w+)\.mdl triangles=(\d+)", data)
    counts = {name: int(count) for name, count in meshes}
    boards = {f"clos_{section}_{i}" for section,n in FENCE_RUNS for i in range(n)}
    assert {name for name in counts if name.startswith("clos_")} == boards
    assert sum(counts[name] for name in boards)<25000
    assert len(counts)==len(meshes)==sum(p.endswith(".mdl") for p in files)
    for name in boards | SEATS | {BIN}:
        source = (ROOT / "model_source" / (name + ".smd")).read_text()
        triangles = source.split("triangles\n", 1)[1].split("end\n", 1)[0].splitlines()
        assert len(triangles) == 4 * counts[name], name
    promenade = {"passeig_"+s for s in "abcde"}
    for label in {"porxo_up", "porxo_down", "jocs_nord", "jocs_centre", "jocs_est"} | R8_ROUTES | promenade:
        assert f"SANTA_ROUTE {label} OK " in data, label
    for target in ("FENCE", "BARRIER mirador", "BARRIER valles", "BARRIER limit_w",
                   "BARRIER limit_n", "BARRIER limit_nord_pas", "BARRIER limit_s"):
        hit = re.search("SANTA_" + target + r" fraction=([\d.]+) startsolid=false", data)
        assert hit and 0 < float(hit[1]) < 1, target
    for label, ext in (("MATERIAL", ".vmt"), ("MODELS", ".mdl")):
        n = sum(p.endswith(ext) for p in files)
        assert f"SANTA_{label} checked={n} errors=0" in data
    for tree in "lledoner ombra_garraf platan pollancre arbre_jove alzina olivera_placa alber_escala".split():
        mesh = re.search(rf"SANTA_MESH models/santa_oliva/{tree}\.mdl triangles=(\d+)", data)
        assert mesh and int(mesh[1]) >= 4000, tree
    assert "SANTA_CAPTURE_DONE 15" in data and len(list(log.parent.glob("*.jpg"))) == 15
    print(f"BSP v{version}, {len(files)} recursos, portal, 7 barreras y 15 vistas verificados")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--bsp", type=Path, default=ROOT/"ttt_santa_oliva.bsp")
    parser.add_argument("--fast", action="store_true", help="Comprobar el BSP de prueba LDR de compile_map --fast")
    args = parser.parse_args()
    check_scene()
    if args.log:
        check_build(args.log, args.bsp, args.fast)
