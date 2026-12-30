"""Cross-check paired cameras, visual evidence and packed-asset manifests."""
import re
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def cameras(file):
    text = (ROOT / 'tests' / file).read_text(encoding="utf-8-sig")
    camera = text[text.index("local shots ="):text.index('hook.Add("InitPostEntity"')]
    assert "fov = selected[7] or 78" in camera
    return camera


def check_furniture(lua, html):
    """Keep the Lua support traces and gallery markers tied to the VMF."""
    models = Counter()
    positions = {"seats": [], "bins": []}
    doors = []
    vmf = (ROOT / 'ttt_santa_oliva.vmf').read_text(encoding="utf-8-sig")
    for block in vmf.split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"', block))
        if data.get("classname") == "func_door_rotating" and data.get("targetname", "").startswith("porta_jocs_"):
            doors.append(data["targetname"].removeprefix("porta_jocs_"))
        model = Path(data.get("model", "")).stem
        if model in ("escala_pati", "font_valles", "reixa_font", "font_porxo"):
            models[model] += 1
        if model not in ("banc_llistons", "banc_passeig", "paperera_passeig"):
            continue
        models[model] += 1
        group = "bins" if model == "paperera_passeig" else "seats"
        positions[group].append(tuple(map(float, (data["origin"]+" "+data["angles"]).split())))
    assert models["banc_llistons"] + models["banc_passeig"] == 25, models
    assert models["paperera_passeig"] == 4, models
    assert all(models[name]==1 for name in ("escala_pati","font_valles","reixa_font","font_porxo")), models
    assert sorted(doors) == ["centre", "est", "nord"], doors
    assert sorted(re.findall(r'id="gate-([a-z]+)"', html)) == sorted(doors)
    for group, end in (("bins", "local seats = {"), ("seats", "local count, low")):
        manifest = lua.split(f"local {group} = {{", 1)[1].split(end, 1)[0]
        rows = [tuple(map(float, s.split(","))) for s in re.findall(r"\{([^{}]+)\}", manifest)]
        assert positions[group] == rows, f"El manifiesto de {group} y el VMF difieren"


def main():
    current = cameras('capture_casas.lua')
    assert current == cameras('capture_base_r10.lua')
    slugs = re.findall(r'\{"(\d\d-[a-z]+)"', current)
    assert len(set(slugs)) == 15
    html = (ROOT / 'Comparar.html').read_text(encoding='utf-8')
    from build_plan import ROUTES, SERIES, route_geometry, render, render_results
    assert render() in html, "Regenera el plano con tests/build_plan.py"
    assert render_results() in html and "Pendiente</td>" not in html, "Regenera la tabla con tests/build_plan.py"
    assert slugs == re.findall(r"\['(\d\d-[a-z]+)'", html)
    for kind, count in (("gate", 3), ("seat", 25), ("bin", 4), ("pin", 2), ("game", 6)):
        assert html.count(f'class="{kind}"') == count, kind
    for part in ("boundary-r11", "pin-font_porxo", "pin-escala", "cami", "gates"):
        assert f'id="{part}"' in html, part
    for revision in (8, 9, 10):
        archive = f'CompararR{revision}.html'
        assert (ROOT / archive).is_file() and f'href="{archive}"' in html
    routes = re.findall(r'data-route="([^"]+)"', html)
    assert routes == list(ROUTES)
    assert all(f'id="route-{route}"' in html for route in routes)
    assert all(slug in slugs for slug in re.findall(r'href="#([^"]+)"', html))
    lua = (ROOT/'tests/capture_casas.lua').read_text(encoding='utf-8-sig')
    check_furniture(lua, html)
    for folder, script in zip(SERIES, ('capture_base_r10.lua','capture_casas.lua')):
        path = ROOT / 'capturas' / folder
        assert 'capturas/' + folder + '/' in html
        log = (path/'prueba-motor.txt').read_text(encoding="utf-8-sig")
        assert "SANTA_CAPTURE_DONE 15" in log
        assert f'capturas/{folder}/prueba-motor.txt' in html
        checks = (ROOT / 'tests' / script).read_text(encoding='utf-8-sig')
        assert route_geometry(lua)==route_geometry(checks)
        expected_routes = set(re.findall(r'walk\("([^"]+)",', checks))
        expected_routes.update(prefix+name for prefix in ("jocs_", "tornar_")
                               for name in ("nord", "centre", "est"))
        results = re.findall(r'^SANTA_ROUTE (\S+) (BLOCKED|OK)\b', log, re.M)
        observed = {name for name, result in results}
        assert set(routes) <= expected_routes == observed, (folder, expected_routes ^ observed)
        assert len(results)==len(observed), "Recorridos duplicados"
        blocked = {name for name, result in results if result == 'BLOCKED'}
        risers = re.findall(r'^SANTA_RISER x=(\d+) hit=true material=(\S+)',log,re.M)
        assert [int(x) for x,_ in risers] == [503,506,510,514,517]
        expected = "TOOLS/TOOLSNODRAW" if folder == 'base-r10' else "santa_oliva/coping"
        assert all(mat == expected for _,mat in risers), (folder,risers)
        assert len(results) >= 80
        if folder == 'base-r10':
            assert {"cami_1","cami_2","baixada","font_porxo"} <= blocked, (folder, blocked)
        else:
            assert not blocked, (folder, blocked)
        for slug in slugs:
            with Image.open(path / (slug + '.jpg')) as jpg:
                assert jpg.size == (1280,720), (folder,slug,jpg.size)
                jpg.load()
                assert jpg.convert("L").getextrema()[1] > 45
    for url in re.findall(r"'(references/commons/[^']+\.jpg)'", html):
        assert (ROOT / url).is_file()
    assets = ROOT / 'assets'
    for label, ext in (('materials', 'vmt'), ('models', 'mdl')):
        line = next(line for line in lua.splitlines() if f'local {label} = ' in line)
        names = re.findall(r'"([^"]+)"',line)
        files = sorted((assets / label).rglob('*.' + ext))
        expected = [p.relative_to(assets).as_posix() if ext == 'mdl' else p.stem for p in files]
        assert names == expected, label
    print("Cámaras idénticas, 30 imágenes completas e inventarios verificados")


if __name__ == "__main__":
    main()
