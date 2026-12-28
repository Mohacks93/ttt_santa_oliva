"""Puertas de listones del parque. Coordenadas locales en metros desde el eje."""
import math

from generate_map import UNITS, direction, material, xy_add


# The first post in a run carries the hinges. The last of the previous run
# carries the keeper. The same offsets locate the fixed fittings in the SMD.
GATES = (("nord", "norte"), ("est", "central"), ("centre", "sur"))
PIVOT = .120
STRAPS = (.167, .606)
SWING = 112


def finishes():
    from make_scans import material as write_material
    for finish, scan, surface, tint in (
        ("llisto", "llisto", "wood", ".80 .76 .77"),
        ("ferro", "dark", "metal", ".90 .93 .94"),
        ("zinc", "metal", "metal", "1.25 1.30 1.35"),
    ):
        write_material("puerta_" + finish, scan, surface, extra=f' "$color" "[{tint}]"\n')


def build_gates(vmf, survey):
    for i, (name, section) in enumerate(GATES):
        a = survey.features["vallado-juegos-" + section][0]
        b = survey.features["vallado-juegos-" + GATES[i-1][1]][-1]
        gate(vmf, name, a, b, survey.ground(a))


def gate(vmf, name, a, b, level):
    axis = direction(a, b)
    normal = -axis[1], axis[0]
    pin = xy_add(a, axis, PIVOT)
    width = math.dist(pin, b) - .087
    assert 1.6 < width < 2.25

    def point(x, y, z):
        xy = xy_add(xy_add(pin, axis, x), normal, y)
        return vmf.vector(vmf.transform((*xy, level + z)))

    # 256 = player use, 32 = toggle. No touch, one-way or passable flags.
    # The east entrance needs more than a quarter turn to clear the path.
    entity = ['entity\n{\n', f' "id" "{vmf.id()}"\n "classname" "func_door_rotating"\n',
              f' "targetname" "porta_jocs_{name}"\n "origin" "{point(0,0,.4)}"\n',
              ' "angles" "0 0 0"\n "spawnpos" "0"\n "spawnflags" "288"\n',
              f' "distance" "{SWING}"\n "speed" "136"\n "wait" "-1"\n "dmg" "0"\n']

    def plank(profile, y0, y1, finish="llisto", grain=0, seed=0):
        """One convex XZ profile extruded along local Y, including end grain."""
        entity.append(f'solid\n{{\n "id" "{vmf.id()}"\n')
        front = [point(x, y0, z) for x,z in profile]
        rear = [point(x, y1, z) for x,z in profile]
        scale = 1.28 * UNITS / 1024 if finish == "llisto" else .11

        def tangent(dx, dz):
            return vmf.vector((axis[0]*dx, axis[1]*dx, dz))

        def face(p, q, r, u, v):
            entity.append(
                f'side\n{{\n "id" "{vmf.id()}"\n "plane" "({p}) ({q}) ({r})"\n'
                f' "material" "{material("puerta_" + finish)}"\n'
                f' "uaxis" "[{u} {seed*633%1024}] {scale:.7f}"\n'
                f' "vaxis" "[{v} {seed*424%1024}] {scale:.7f}"\n'
                ' "rotation" "0"\n "lightmapscale" "4"\n "smoothing_groups" "0"\n}\n'
            )

        u = tangent(math.cos(grain), math.sin(grain))
        v = tangent(-math.sin(grain), math.cos(grain))
        face(front[0], front[2], front[1], u, v)
        face(rear[0], rear[1], rear[2], u, v)
        for i in range(len(profile)):
            along = tangent(*direction(profile[i-1], profile[i]))
            face(front[i-1], front[i], rear[i], along, vmf.vector((*normal, 0)))
        entity.append("}\n")

    def bar(x0, x1, y0, y1, z, height, finish):
        lo, hi = z - height/2, z + height/2
        plank([(x0,lo), (x1,lo), (x1,hi), (x0,hi)], y0, y1, finish)

    # Leave enough space for the steepest point in the full swing of the
    # central leaf. Square-cut moving slats avoid thousands of extra bevel
    # planes on rotated brushes. The fixed fence keeps rounded SMD pickets.
    count = round(width/.15)
    for i in range(count):
        x = (i+.5)*width/count
        profile = [(x-.045,.064), (x+.045,.064), (x+.045,.77), (x-.045,.77)]
        plank(profile, -.023, .023, grain=math.pi/2, seed=137*count+i)

    # Compression brace rises from the bottom hinge to the latch.
    rise = STRAPS[1] - STRAPS[0] - .154
    x0, x1 = .063, width-.063
    plank([(x0,.205), (x1,.205+rise), (x1,.281+rise), (x0,.281)],
          .023, .071, grain=math.atan2(rise, x1-x0), seed=19)
    for h in STRAPS:
        bar(.021, width, .023, .071, h, .076, "llisto")
        # Two long straps attach to the fixed pins on the first post.
        bar(.003, .345, -.046, -.023, h, .055, "ferro")
        bar(-.020, .033, -.035, .035, h, .080, "ferro")

    # A latch plate and a raised pull on each face.
    for face, sign in ((-.023, -1), (.071, 1)):
        def depth(first, last):
            return sorted((face + first*sign, face + last*sign))
        bar(width-.316, width-.032, *depth(0, .020), .606, .096, "ferro")
        for x in (width-.267, width-.081):
            bar(x-.019, x+.019, *depth(.020, .085), .606, .040, "zinc")
        bar(width-.286, width-.062, *depth(.085, .116), .606, .038, "zinc")
    vmf.entities.append("".join(entity) + "}\n")


if __name__ == "__main__":
    finishes()
