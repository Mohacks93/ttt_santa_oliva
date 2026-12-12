"""Rebuild site-specific static props from the measured park references."""
import argparse
from pathlib import Path

from make_trees import ASSETS, SOURCE, branch, compile_models, triangle, write_prop


def write_aligned_prop(name, mesh, surface):
    # StudioMDL rotates the reference mesh's horizontal axes. Keep the
    # finished prop's longitudinal axis aligned with the VMF yaw.
    aligned = []
    for line in mesh:
        if not line.startswith("0 "):
            aligned.append(line)
            continue
        x, y, z, nx, ny, nz, u, v = line.split()[1:]
        aligned.append(f"0 {y} {-float(x):.5f} {z} {ny} {-float(nx):.5f} {nz} {u} {v}")
    write_prop(name, aligned, surface)


def cuboid(mesh, name, center, size):
    x, y, z = center
    a, b, c = (length / 2 for length in size)
    vertices = [(x + i * a, y + j * b, z + k * c)
                for k in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, j, k, l in ((3,2,1,0), (4,5,6,7), (0,1,5,4),
                      (1,2,6,5), (2,3,7,6), (3,0,4,7)):
        triangle(name, (vertices[i], vertices[j], vertices[k]), ((0,0), (1,0), (1,1)), mesh)
        triangle(name, (vertices[i], vertices[k], vertices[l]), ((0,0), (1,1), (0,1)), mesh)


def bench():
    mesh = []
    for i in range(5):
        cuboid(mesh, "prop_wood_dark", (0, i * 3.4 - 6.8, 17.6), (70, 2.8, 1.15))
    for i in range(5):
        cuboid(mesh, "prop_wood_dark", (0, 7.1 + i * .58, 21.3 + i * 2.55), (70, 1.15, 2.1))
    for x in (-25, 25):
        for a, b in (((x,-9,.4),(x,-5,9)), ((x,-5,9),(x,-7.2,17)),
                     ((x,8,17),(x,4.7,9)), ((x,4.7,9),(x,8.5,.4)),
                     ((x,6.1,14),(x,10.5,33)), ((x,-7.5,16),(x,7.5,16))):
            branch(a, b, .85, .85, mesh, "prop_iron")
    write_aligned_prop("banc_llistons", mesh, "wood")


def lamp():
    mesh = []
    branch((0,0,-6), (0,0,107), 1.15, .95, mesh, "prop_galvanized")
    # Ribbed diffuser with the low cap visible in the park reference.
    rings = [(106, 2.1), (108, 4.1), (111, 5), (114, 5.25), (118, 5.2),
             (121, 4.4), (123, 2.9), (124.4, .45)]
    for i, ((z0, r0), (z1, r1)) in enumerate(zip(rings, rings[1:])):
        branch((0,0,z0), (0,0,z1), r0, r1, mesh,
               "prop_diffuser" if i in (1,2,3,4) else "prop_galvanized")
    for z in (109.5, 111.5, 113.5, 115.5, 117.5):
        branch((0,0,z), (0,0,z+.42), 5.06, 5.06, mesh, "prop_galvanized")
    write_prop("llum_difusor", mesh, "metal")


def fence():
    for name, length in (("tanca_1m", 39.37), ("tanca_2m", 78.74)):
        mesh = []
        count = round(length / 4.5)
        for i in range(count):
            x = length * ((i + .5) / count - .5)
            cuboid(mesh, "prop_wood_dark", (x, 0, 11.6), (2.6, 1.65, 24.5))
        for z in (7.5, 18.5):
            cuboid(mesh, "prop_wood_dark", (0, 1.2, z), (length, 2.2, 1.9))
        write_aligned_prop(name, mesh, "wood")


def swing():
    mesh = []
    for end in (-1, 1):
        for y in (-37, 37):
            branch((end * 64, y, -4), (end * 59, 0, 90), 2.6, 2.6, mesh, "prop_wood_dark")
    branch((-66,0,90), (66,0,90), 3.2, 3.2, mesh, "prop_wood_dark")
    for x in (-27, 27):
        for side in (-1, 1):
            branch((x + side * 8,0,21), (x + side * 9,0,88),
                   .36, .36, mesh, "prop_galvanized")
        cuboid(mesh, "prop_seat", (x,0,21.5), (20, 7, 1.7))
    write_aligned_prop("gronxadors", mesh, "wood")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gmod", type=Path)
    args = parser.parse_args()
    SOURCE.mkdir(exist_ok=True)
    materials = ASSETS / "materials/santa_oliva"
    materials.mkdir(parents=True, exist_ok=True)
    for name, base, tint in (
        ("wood_dark", "wood", ".7 .69 .66"),
        ("iron", "dark", ".9 .93 .94"),
        ("galvanized", "metal", "1.25 1.3 1.35"),
        ("diffuser", "coping", "1.35 1.36 1.33"),
        ("seat", "shutter", ".56 1.12 1.37"),
    ):
        (materials / f"prop_{name}.vmt").write_text(
            f'VertexLitGeneric\n{{\n "$basetexture" "santa_oliva/{base}"\n "$color2" "[{tint}]"\n}}\n',
            encoding="ascii",
        )
    bench()
    lamp()
    fence()
    swing()
    compile_models(args.gmod, names=("banc_llistons", "llum_difusor", "tanca_1m", "tanca_2m", "gronxadors"))


if __name__ == "__main__":
    main()
