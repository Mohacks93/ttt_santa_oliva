"""Cross-check paired cameras, visual evidence and packed-asset manifests."""
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def cameras(file):
    text = (ROOT / 'tests' / file).read_text(encoding="utf-8-sig")
    camera = text[text.index("local shots ="):text.index("        local materials =")]
    assert "fov = selected[7] or 78" in camera
    return camera


def main():
    current = cameras('capture_casas.lua')
    assert current == cameras('capture_base_r5.lua')
    slugs = re.findall(r'\{"(\d\d-[a-z]+)"', current)
    assert len(set(slugs)) == 15
    html = (ROOT / 'Comparar.html').read_text(encoding='utf-8')
    from build_plan import render
    assert render() in html, "Regenera el plano con tests/build_plan.py"
    assert slugs == re.findall(r"\['(\d\d-[a-z]+)'", html)
    for folder in ('base-r5','revision-parc'):
        path = ROOT / 'capturas' / folder
        assert 'capturas/' + folder + '/' in html
        assert "SANTA_CAPTURE_DONE 15" in (path/'prueba-motor.txt').read_text(encoding="utf-8-sig")
        for slug in slugs:
            with Image.open(path / (slug + '.jpg')) as jpg:
                assert jpg.size == (1280,720), (folder,slug,jpg.size)
                jpg.load()
                assert jpg.convert("L").getextrema()[1] > 45
    for url in re.findall(r"'(references/commons/[^']+\.jpg)'", html):
        assert (ROOT / url).is_file()
    lua = (ROOT/'tests/capture_casas.lua').read_text(encoding='utf-8-sig')
    # Keep the 60 support-point traces tied to the actual compiled layout.
    seats = []
    for block in (ROOT / 'ttt_santa_oliva.vmf').read_text(encoding="utf-8-sig").split("entity\n{")[1:]:
        data = dict(re.findall(r'"([^"]+)" "([^"]+)"', block))
        if data.get("model", "").endswith("banc_llistons.mdl"):
            seats.append(tuple(map(float,(data["origin"]+" "+data["angles"]).split())))
    manifest = lua.split("local seats = {",1)[1].split("local count, low",1)[0]
    assert len(seats) == 15
    assert seats == [tuple(map(float, s.split(","))) for s in re.findall(r"\{([^{}]+)\}",manifest)]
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
