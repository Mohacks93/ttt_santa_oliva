"""Mobiliari del passeig del mirador, R9.

La vista de Vallès aportada por el usuario muestra los bancos de listones
oscuros, dos juntos y uno separado junto a la valla, más una hilera en el
arranque de la curva de piedra. El recuento en segundo plano, las distancias
y el tipo de papelera se estiman. Los ejes están en la captura 2, como en
park-props.json. En R11 los bancos exteriores se alinean con los tramos
del nuevo contorno sin invadir las entradas de Vallès.
"""
import math

from generate_map import CLIP, ROOT, add_prop, bench_heading, xy_add


def _seat(name, center, axis, faces):
    return dict(id=name, kind="bench", model="banc_passeig", center=center,
                axis=axis, faces=faces)


BENCHES = (
    _seat("banco-valla-1", (512.95,235.6), (504,225,519,264), (554,220)),
    _seat("banco-valla-2", (516.73,245.4), (504,225,519,264), (554,231)),
    _seat("banco-valla-3", (523.78,263.7), (504,225,519,264), (555,252)),
    _seat("banco-curva-1", (542.04,316.69), (549,317,536,327), (530,301)),
    _seat("banco-curva-2", (533.32,323.4), (537.17,320.44,530.10,327.03), (521,310)),
    _seat("banco-curva-3", (526.13,331.71), (536,327,525,340), (510,318)),
    _seat("banco-curva-4", (519.44,340.42), (522.16,336.40,516.87,344.54), (501,328)),
)

BINS = (
    dict(id="papelera-fuente", kind="bin", model="paperera_passeig",
         center=(613.8,146.5), axis=(620,141,612,163), faces=(597,140)),
    dict(id="papelera-rampa", kind="bin", model="paperera_passeig",
         center=(561,188), axis=(568.5,169,565.5,202), faces=(540,186)),
    dict(id="papelera-valla", kind="bin", model="paperera_passeig",
         center=(509.45,226.75), axis=(504,225,519,264), faces=(554,210)),
    dict(id="papelera-curva", kind="bin", model="paperera_passeig",
         center=(549.88,309.78), axis=(560,306,549,317), faces=(537,297)),
)


def build_furniture(vmf, survey):
    for item in BENCHES + BINS:
        seat = item["kind"] == "bench"
        p = survey.pixel(item["center"])
        yaw = bench_heading(survey, item)
        u = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        arm = .682 if seat else .247
        z0, z1 = [survey.ground(xy_add(p,u,k)) for k in (-arm,arm)]
        pitch = -math.degrees(math.atan2(z1-z0,2*arm))
        floor = (z0+z1)/2 - .004
        add_prop(vmf, "santa_oliva/"+item["model"], p, floor, yaw, pitch)
        # A low seat volume and a separate back let the player jump onto
        # the bench while keeping the rear edges solid along the promenade.
        if seat:
            for offset, width, top in ((-.026,.442,.456),(.257,.133,.845)):
                q = xy_add(p, (-u[1],u[0]), offset)
                vmf.beam(xy_add(q,u,-.89),xy_add(q,u,.89),width,
                         floor-.09,floor+top,CLIP)
        else:
            vmf.beam(xy_add(p,u,-.258),xy_add(p,u,.258),.411,
                     floor-.09,floor+.846,CLIP)


WOOD, IRON = "roure_fumat", "forja_parc"


def finishes(cache):
    """Use the same CC0 scan as the existing benches, with a darker stain."""
    import hashlib
    import json
    import numpy as np
    from PIL import Image
    from make_scans import asset, material
    name = "wood_table_worn_Diffuse_1k.jpg"
    scan = cache/name
    info = json.loads((ROOT/"scans.json").read_text(encoding="utf-8-sig"))
    if hashlib.sha256(scan.read_bytes()).hexdigest() != info[name]["sha256"]:
        raise ValueError(f"No se reconoce el escaneo {scan.name}")
    with Image.open(scan) as im:
        oak = np.asarray(im.convert("RGB"), np.float32)
    grey = oak @ [.42,.48,.10]
    stain = (grey-60)[...,None]*1.19 + [78,65,56]
    asset(WOOD, stain + (oak-[83,47,21])*.17)
    material(WOOD, WOOD, "wood", prop=True)
    rng = np.random.default_rng(349)
    grain = rng.normal(0,6,(512,512,1))
    pits = np.minimum(0,grain+10)*1.8
    asset(IRON, [46,48,48]+grain+pits)
    material(IRON, IRON, "metal", prop=True)


def _iron_curve(mesh, x, points, thickness):
    """Sweep a flat iron rib along a cubic Bezier in the local YZ plane."""
    import numpy as np
    from make_streets import xyz
    from make_trees import triangle
    a,b,c,d = np.asarray(points)
    previous = None
    for k in range(10):
        t = k/9
        h = 1-t
        yz = h**3*a + 3*h*h*t*b + 3*h*t*t*c + t**3*d
        dy, dz = h*h*(b-a) + 2*h*t*(c-b) + t*t*(d-c)
        normal = np.array([dz,-dy])*(thickness/2)/math.hypot(dy,dz)
        ring = [xyz(x+.021*i,*(yz+normal*j))
                for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        if k in (0,9):
            p,q,r,s=ring if k==9 else ring[::-1]
            triangle(IRON,(p,q,r),((0,0),(.07,0),(.07,.07)),mesh)
            triangle(IRON,(p,r,s),((0,0),(.07,.07),(0,.07)),mesh)
        if previous is not None:
            for i in range(4):
                j=(i+1)%4
                p,q,r,s=previous[i],previous[j],ring[j],ring[i]
                triangle(IRON,(p,q,r),((0,0),(.17,0),(.17,.18)),mesh)
                triangle(IRON,(p,r,s),((0,0),(.17,.18),(0,.18)),mesh)
        previous = ring


def bench():
    from make_streets import block, save
    from make_playground import timber, chamfered, bolt
    mesh=[]
    # Six boards follow the seat's shallow hollow. The back is raked at
    # twenty degrees. Each board has its own UV origin and eased edges.
    for i in range(6):
        y = -.214+.079*i
        z = .448-.022*math.sin(math.pi*i/5)
        timber(mesh,WOOD,chamfered(.070,.032,.004),(-.905,y,z),(.905,y,z),11+i)
        for x in (-.682,.682):
            bolt(mesh,x,y,z+.016,True)
    for i in range(6):
        y,z = .199+.024*i,.499+.067*i
        shape = [(.941*a+.337*b,-.337*a+.941*b)
                 for a,b in chamfered(.032,.063,.003)]
        timber(mesh,WOOD,shape,(-.905,y,z),(.905,y,z),21+i)
        for x in (-.682,.682):
            bolt(mesh,x,y-.017,z,False)
    for x in (-.682,.682):
        for side in (-1,1):
            y=.26*side
            block(mesh,IRON,x,-y,.013,.087,.108,.042)
            _iron_curve(mesh,x,[(y,.018),(.208*side,.296),
                                (-.212*side,.094),(-.218*side,.418)],.032)
        _iron_curve(mesh,x,[(-.25,.422),(-.14,.383),(.123,.382),(.226,.427)],.036)
        _iron_curve(mesh,x,[(.207,.407),(.238,.557),(.340,.757),(.357,.862)],.037)
        # Cast centre boss and two slim curved braces beneath the seat.
        block(mesh,IRON,x,0,.202,.057,.055,.05)
        for side in (-1,1):
            _iron_curve(mesh,x,[(0,.202),(.116*side,.107),
                                (.186*side,.314),(.115*side,.398)],.014)
    block(mesh,IRON,0,0,.383,1.375,.024,.026)
    save("banc_passeig",mesh,"wood")


def bin_model():
    """Open basket with rolled rim, pierced skirt and pivot pins."""
    from make_streets import xyz, block, save
    from make_trees import triangle, branch
    mesh=[]
    def pt(k,r,z):
        a = k*math.tau/48
        return xyz(r*math.cos(a),r*math.sin(a),z)
    def face(p,q,r,s):
        triangle(IRON,(p,q,r),((0,0),(.11,0),(.11,.45)),mesh)
        triangle(IRON,(p,r,s),((0,0),(.11,.45),(0,.45)),mesh)
    # Continue the inner wall all the way down to the inset bottom.
    profile = [(.186,.247),(.203,.257),(.203,.276),(.196,.286),
               (.208,.663),(.215,.677),(.217,.777),(.225,.785),
               (.225,.808),(.215,.821),(.199,.821),(.193,.811),
               (.193,.788),(.204,.777),(.202,.677),(.194,.663),(.182,.286)]
    for k in range(48):
        for i,((r,z),(rr,zz)) in enumerate(zip(profile,profile[1:])):
            a,b,c,d=pt(k,r,z),pt(k+1,r,z),pt(k+1,rr,zz),pt(k,rr,zz)
            if k%2 and i in (5,13):
                continue
            face(a,b,c,d)
        if k%2:
            for index in (5,6):
                ro,z=profile[index]
                ri=profile[19-index][0]
                pts=[pt(k,ro,z),pt(k+1,ro,z),pt(k+1,ri,z),pt(k,ri,z)]
                face(*(pts if index==5 else pts[::-1]))
            for side in (k,k+1):
                pts=[pt(side,*profile[j]) for j in (5,6,13,14)]
                face(*(pts[::-1] if side==k else pts))
        for idx,sign in ((0,-1),(-1,1)):
            r,z=profile[idx]
            triangle(IRON,(xyz(0,0,z),pt(k,r,z),pt(k+sign,r,z)),
                     ((.5,.5),(.1,.2),(.2,.2)),mesh)
    for side in (-1,1):
        x=side*.247
        block(mesh,IRON,x,0,.014,.080,.103,.044)
        block(mesh,IRON,x,0,.426,.031,.048,.854)
        block(mesh,IRON,x,0,.851,.034,.051,.011)
        branch(xyz(.185*side,0,.596),xyz(.269*side,0,.596),
               1.16,1.16,mesh,IRON)
        block(mesh,"prop_galvanized",.269*side,0,.596,.008,.047,.047)
        block(mesh,IRON,.275*side,0,.596,.010,.022,.022)
    block(mesh,IRON,0,0,.169,.496,.033,.036)
    save("paperera_passeig",mesh,"metal")


if __name__=="__main__":
    import argparse
    from pathlib import Path
    from make_trees import compile_models
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,default=ROOT/".scans")
    finishes(parser.parse_args().cache)
    bench()
    bin_model()
    compile_models(names=("banc_passeig","paperera_passeig"))
