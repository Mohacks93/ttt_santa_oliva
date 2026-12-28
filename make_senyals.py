"""Vallès street furniture. Local metres, visible faces towards -Y."""
import math

import numpy as np

from make_porxo import IRON, ZINC, line, quad
from make_scans import asset, material
from make_streets import MODELS, block, save, xyz
from make_trees import compile_models, triangle


ATLAS = "senyalitzacio"


def enamel():
    # Two drawn discs above swatches of steel, weathering steel and paint.
    # All graphics are original, with no imported photographs or lettering.
    v, u = np.indices((256, 256)) + .5
    paint = np.empty((256, 256, 3))
    red, white = (193, 26, 34), (242, 240, 225)
    paint[:] = white
    x, y = u % 128 - 64, v - 64
    radius = np.hypot(x, y)
    paint[radius < 55] = red
    # White centre inside the prohibition ring, arrow towards the side street.
    paint[(u < 128) & (radius < 44)] = white
    arrow = (u >= 128) & (radius < 43) & (abs(x-y)>10)
    paint[(u >= 128) & (radius < 44) & (abs(x - y) > 10)] = (17, 74, 146)
    paint[arrow & (((abs(y-17)<2.7)&(x>-26)&(x<3)) | ((x>-29)&(x<-17)&(abs(y-17)<x+29)))] = white
    rng = np.random.default_rng(4135)
    paint += rng.normal(0, 3, (256, 256, 1))
    grain = rng.normal(0, 6, (128, 128, 1))
    streaks = rng.normal(0, 4, (1, 128, 1))
    paint[128:, :128] = [175, 181, 184] + grain * .5 + streaks
    paint[128:, 128:] = [106, 65, 43] + grain + streaks * 1.7
    paint[128:192, 192:] = [94, 143, 67] + grain[:64, :64] * .6
    paint[192:, 192:] = [102, 62, 132] + grain[:64, :64] * .6
    # StudioMDL interprets SMD V=0 at the bottom of the texture.
    asset(ATLAS, np.flipud(paint))
    material(ATLAS, ATLAS, "metal", prop=True)


def cycle_stand():
    # Sweep one tube through two 100 mm centreline bends. The rings share
    # analytic normals even at the junctions with the three straight lengths.
    mesh = []
    path = [(-.4, -.09, 0.)]
    for i in range(14):
        j = i if i <= 6 else i - 1
        t = math.pi * j / 12
        x = (-.3 if i <= 6 else .3) - .1 * math.cos(t)
        path.append((x, .725 + .1 * math.sin(t), t))
    path.append((.4, -.09, math.pi))
    rings = []
    for j, (x, z, t) in enumerate(path):
        ring = []
        for i in range(13):
            a = math.tau * i / 12
            n = math.cos(a) * math.cos(t), math.sin(a), -math.cos(a) * math.sin(t)
            p = xyz(x, 0, z) + .025 * xyz(*n)
            uv = .056 + .39 * i / 12, .55 + .4 * j / (len(path) - 1)
            ring.append("0 " + " ".join(f"{k:.5f}" for k in (*p, *n, *uv)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(12):
            mesh.extend((ATLAS, a[i], a[i+1], b[i+1], ATLAS, a[i], b[i+1], b[i]))
    save("aparcabicis", mesh, "metal")


def road_sign():
    mesh = []
    line(mesh, [(0, 0, -.11), (0, 0, 3.26)], .037, ZINC)
    for height, u in ((3.08, 64), (2.40, 192)):
        for dz in (-.122, .122):
            block(mesh, ZINC, 0, .044, height+dz, .365, .023, .041)
            block(mesh, IRON, 0, 0, height+dz, .089, .087, .033)
        for i in range(36):
            edge = [(math.cos(j*math.tau/36), math.sin(j*math.tau/36)) for j in (i, i+1)]
            a, b = [xyz(.30*x, -.075, height+.30*z) for x, z in edge]
            c, d = [p + xyz(0, .02, 0) for p in (a, b)]
            uv = [((u+56*x)/256, (64-56*z)/256) for x, z in [(0, 0), *edge]]
            triangle(ATLAS, (xyz(0, -.075, height), a, b), uv, mesh)
            triangle(ZINC, (xyz(0, -.055, height), d, c), ((.5, .5), uv[2], uv[1]), mesh)
            triangle(ZINC, (a, c, d), ((0, 0), (.1, 0), (.1, 1)), mesh)
            triangle(ZINC, (a, d, b), ((0, 0), (.1, 1), (0, 1)), mesh)
    save("senyal_doble", mesh, "metal")


def waymarker():
    mesh = []
    block(mesh, IRON, 0, 0, .05, .205, .08, .20)
    # Folded metal panels have a recessed horizontal joint below each band.
    for bottom, top, v0, v1, u0, u1 in (
        (.104, 1.294, .56, .94, .537, .718),
        (1.299, 1.384, .79, .96, .79, .96),
        (1.389, 1.584, .54, .71, .79, .96),
        (1.589, 1.65, .56, .94, .537, .718),
    ):
        base = [(-.115, .0475), (.115, .0475), (.115, -.0475), (-.115, -.0475)]
        for a, b in zip(base, base[1:] + base[:1]):
            quad(mesh, ATLAS, [(*a, bottom), (*b, bottom), (*b, top), (*a, top)], u0, u1, v1, v0)
        quad(mesh, ATLAS, [(*p, top) for p in base], u0, u1, v0, v1)
        quad(mesh, ATLAS, [(*p, bottom) for p in reversed(base)], u0, u1, v0, v1)
    block(mesh, IRON, 0, 0, 1.45, .218, .082, .383)
    save("fita_turisme", mesh, "metal")


if __name__ == "__main__":
    enamel()
    cycle_stand()
    road_sign()
    waymarker()
    compile_models(names=MODELS)
