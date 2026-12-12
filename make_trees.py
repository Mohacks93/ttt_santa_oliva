"""Generate original mediterranean tree meshes, textures, and Source static props."""
import argparse
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from compile_map import find_gmod, find_tools
from make_materials import SIZE, texture, vtf


ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
SOURCE = ROOT / "model_source"


def unit(v):
    return v / np.linalg.norm(v)


def triangle(material, points, uv, target):
    a, b, c = [np.asarray(p) for p in points]
    normal = unit(np.cross(b - a, c - a))
    target.append(material)
    for p, (u, v) in zip((a, b, c), uv):
        target.append("0 " + " ".join(f"{n:.5f}" for n in (*p, *normal, u, v)))


def branch(a, b, start, end, output, material="tree_bark"):
    a, b = np.asarray(a), np.asarray(b)
    axis = unit(b - a)
    guide = (0, 1, 0) if abs(axis[0]) > .9 else (1, 0, 0)
    side = unit(np.cross(axis, guide))
    forward = np.cross(axis, side)
    vertices = [side * math.cos(i * math.tau / 7) + forward * math.sin(i * math.tau / 7) for i in range(7)]
    for i, d in enumerate(vertices):
        e = vertices[(i + 1) % 7]
        p, q, r, s = a + d * start, a + e * start, b + e * end, b + d * end
        u0, u1 = i / 7, (i + 1) / 7
        h = float(np.linalg.norm(b - a)) / 65
        triangle(material, (p, q, r), ((u0, 0), (u1, 0), (u1, h)), output)
        triangle(material, (p, r, s), ((u0, 0), (u1, h), (u0, h)), output)


def leaves(pos, width, height, rng, output):
    pos = np.asarray(pos)
    heading = rng.uniform(0, math.tau)
    # Three angled cards provide volume from the ground and from above.
    for i in range(3):
        angle = heading + i * math.tau / 3
        side = np.array([math.cos(angle), math.sin(angle), 0]) * width
        vertical = np.array([math.sin(angle) * .6, -math.cos(angle) * .6, rng.uniform(.72, 1)]) * height
        a, b, c, d = (pos - side - vertical, pos + side - vertical,
                      pos + side + vertical, pos - side + vertical)
        triangle("tree_leaves", (a, b, c), ((0, 0), (1, 0), (1, 1)), output)
        triangle("tree_leaves", (a, c, d), ((0, 0), (1, 1), (0, 1)), output)


def model(name, radius, height, mature, seed):
    rng = random.Random(seed)
    mesh = []
    forks = 5 if mature else 4
    trunk_top = np.array((0, 0, height * .38))
    branch((0, 0, -4), trunk_top, 11 if mature else 4.8, 6 if mature else 3, mesh)
    for k in range(forks):
        ang = (k + rng.uniform(-.22, .22)) * math.tau / forks
        reach = radius * rng.uniform(.4, .58)
        end = np.array((reach * math.cos(ang), reach * math.sin(ang), height * rng.uniform(.56, .71)))
        branch(trunk_top * rng.uniform(.61, 1), end, rng.uniform(3.2, 5.3), 1.8, mesh)
        for j in range(4):
            phi = ang + rng.uniform(-1.22, 1.22)
            extension = radius * rng.uniform(.19, .45)
            tip = end + np.array((extension * math.cos(phi), extension * math.sin(phi),
                                  height * rng.uniform(.105, .22)))
            branch(end, tip, 1.8, .45, mesh)
            leaves(tip, rng.uniform(.22, .37) * radius, height * rng.uniform(.113, .16), rng, mesh)
    for j in range(11):
        phi = rng.uniform(0, math.tau)
        r = radius * rng.uniform(.05, .55)
        p = (r * math.cos(phi), r * math.sin(phi), height * rng.uniform(.74, .94))
        leaves(p, rng.uniform(.23, .35) * radius, height * rng.uniform(.10, .145), rng, mesh)
    write_prop(name, mesh, "wood")


def write_prop(name, mesh, surface):
    smd = ('version 1\nnodes\n0 "root" -1\nend\nskeleton\ntime 0\n0 0 0 0 0 0 0\nend\n'
           'triangles\n' + '\n'.join(mesh) + '\nend\n')
    (SOURCE / f"{name}.smd").write_text(smd, encoding="ascii")
    (SOURCE / f"{name}.qc").write_text(
        f'$modelname "santa_oliva/{name}.mdl"\n$staticprop\n$body "body" "{name}.smd"\n'
        f'$cdmaterials "santa_oliva/"\n$surfaceprop "{surface}"\n'
        f'$sequence "idle" "{name}.smd" fps 1\n', encoding="ascii",
    )


def canopy():
    rng = random.Random(6031)
    image = Image.new("RGBA", (SIZE, SIZE), (60, 83, 42, 0))
    draw = ImageDraw.Draw(image)
    for _ in range(85):
        theta = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random()) * 109
        x, y = 128 + r * math.cos(theta), 126 + r * math.sin(theta)
        bx, by = x - 12 * math.cos(theta), y - 12 * math.sin(theta)
        draw.line((bx, by, x, y), fill=(80, 68, 43, 255), width=1)
        for i in range(rng.randint(3, 5)):
            px, py = x + rng.uniform(-9, 9), y + rng.uniform(-9, 9)
            phi = theta + rng.uniform(-1.9, 1.9)
            length = rng.uniform(5.5, 12.5)
            width = rng.uniform(1.7, 3.4)
            dx, dy = math.cos(phi), math.sin(phi)
            shade = rng.randint(-16, 25)
            draw.polygon(((px - dx * length, py - dy * length),
                          (px - dy * width, py + dx * width),
                          (px + dx * length, py + dy * length),
                          (px + dy * width, py - dx * width)),
                         fill=(92 + shade, 119 + shade, 53 + shade // 2, 255))
    return image


def build():
    SOURCE.mkdir(exist_ok=True)
    textures = ASSETS / "materials/santa_oliva"
    textures.mkdir(parents=True, exist_ok=True)
    bark = texture("tree_bark", (91, 77, 59), 23, "wood").transpose(Image.Transpose.ROTATE_90)
    (textures / "tree_bark.vtf").write_bytes(vtf(bark))
    (textures / "tree_leaves.vtf").write_bytes(vtf(canopy()))
    for name in ("tree_bark", "tree_leaves"):
        alpha = ' "$alphatest" "1"\n "$alphatestreference" "0.37"\n "$nocull" "1"\n' if name.endswith("leaves") else ""
        (textures / f"{name}.vmt").write_text(
            f'VertexLitGeneric\n{{\n "$basetexture" "santa_oliva/{name}"\n{alpha}}}\n',
            encoding="ascii",
        )
    model("olivera", 86, 165, True, 203)
    model("arbre_parc", 53, 185, False, 232)
    model("arbre_parc_alt", 71, 237, False, 291)


def compile_models(gmod=None, *, names):
    game = find_gmod(gmod)
    compiler = find_tools(game) / "studiomdl.exe"
    with tempfile.TemporaryDirectory(prefix="santa_model_", dir=ROOT) as folder:
        stage = Path(folder)
        shutil.copyfile(game / "garrysmod/gameinfo.txt", stage / "gameinfo.txt")
        for name in names:
            for suffix in (".qc", ".smd"):
                path = SOURCE / (name + suffix)
                shutil.copyfile(path, stage / path.name)
            qc = stage / f"{name}.qc"
            subprocess.run([compiler, "-game", stage, qc], cwd=stage, check=True)
            expected = stage / f"models/santa_oliva/{qc.stem}.mdl"
            if not expected.is_file():
                raise ValueError(f"No se generó {qc.stem}.mdl.")
        shutil.copytree(stage / "models", ASSETS / "models", dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gmod", type=Path)
    args = parser.parse_args()
    build()
    compile_models(args.gmod, names=("arbre_parc", "arbre_parc_alt", "olivera"))


if __name__ == "__main__":
    main()
