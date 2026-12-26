"""Vallès / Garraf. Referencias de marzo de 2025 y junio de 2024.

El rellano intermedio marca el inicio del segundo muro. La planta y el
desnivel son los de park-levels.json. Las juntas de la piedra, el ángulo
del árbol y la separación de las pilonas son aproximaciones visuales.
"""
import math
import random

from shapely.geometry import Polygon

from generate_map import CLIP, ROOT, Survey, add_prop, direction, profiled_wall, xy_add


PIT = (323, 563.5)
POSTS = [(300, 515.5 + 7*i) for i in range(7)]


def tree_pit(s):
    p = s.pixel(PIT)
    a, b = [row[0] for row in s.surface.profiles["sw_edge"][1:3]]
    u = direction(a, b)
    v = (-u[1], u[0])
    return Polygon([xy_add(xy_add(p, u, i*.49), v, j*.49)
                    for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])


def build_sw(vmf, s):
    lip = s.surface.profiles["sw_edge"]
    # Keep the first four risers open on the street side. The stone behind
    # the landing retains the difference between terrace and pavement.
    profiled_wall(vmf, [(*node, 3.60) for node in lip[1:]], .37)
    add_prop(vmf, "santa_oliva/graons_valles", s.pixel((329,538)), 2.15, 0)
    for pt in POSTS:
        p = s.pixel(pt)
        floor = s.ground(p)
        add_prop(vmf, "santa_oliva/pilona_valles", p, floor, -1)
        vmf.column(p, .112, floor-.105, floor+.635, CLIP)
    p = s.pixel(PIT)
    floor = s.ground(p)
    add_prop(vmf, "santa_oliva/alber_escala", p, floor-.03, 0)
    vmf.column(xy_add(p, (-1, 0), .16), .29, floor-.08, floor+2.2, CLIP)
    # The cast iron cover is parallel to the local fall of the paving.
    p = s.pixel((306, 519.5))
    center = s.ground(p)
    dx,dy = [(s.ground(xy_add(p, u, .24)) - s.ground(xy_add(p, u, -.24)))/.48
             for u in ((1,0),(0,1))]
    add_prop(vmf, "santa_oliva/tapa_valles", p, center+.011,
             math.degrees(math.atan2(dy,dx)), -math.degrees(math.atan(math.hypot(dx,dy))))


def finishes():
    import numpy as np
    from PIL import Image
    from make_scans import asset, material
    rng = np.random.default_rng(864)
    def grain(h,w):
        x = Image.fromarray(rng.normal(size=(h,w)).astype(np.float32))
        return np.array(x.resize((512,512), Image.Resampling.BICUBIC))
    grey = grain(512,512)*15 + grain(201,201)*9 + grain(12,12)*4 + grain(32,32)*6
    asset("granit_sw", np.array([161,158,150]) + grey[:,:,None])
    material("granit_sw","granit_sw","concrete",prop=True)
    y,x = np.indices((512,512))
    bark = grain(41,28)*13 + grain(118,65)*16 + grain(512,512)*10
    scars = grain(65,13)+grain(512,110)*.26
    bark -= np.clip((-scars-.93)*2,0,1)*90
    asset("suro_blanc",np.array([189,182,163])+bark[:,:,None])
    material("suro_blanc","suro_blanc","wood",prop=True)
    r = np.hypot(x-256, y-256)
    knurl = np.minimum((x+y)%23, (x-y)%23)
    height = ((knurl>4)&(r<219) | ((r>224)&(r<235)) | (r>244)).astype(float)
    tone = 18*height + (np.roll(height,2,0)-np.roll(height,-2,0))*25 + grain(512,512)*7
    tone -= ((abs(x-256)<9)&(abs(abs(y-256)-171)<25))*47
    asset("fosa_sw", np.array([90,75,61])+tone[:,:,None])
    material("fosa_sw","fosa_sw","metal",prop=True)


def stairs(s):
    import numpy as np
    from make_streets import xyz, save
    from make_trees import triangle
    mesh=[]
    base=np.array(s.pixel((329,538)))
    def face(corners,mat="granit_sw"):
        points = [xyz(*(p-base), z-2.15) for p,z in corners]
        uv = [(p[1]/1.25, (p[0]+z)/1.25) for p,z in corners]
        for ids in ((0,1,2),(2,3,0)):
            triangle(mat, [points[i] for i in ids], [uv[i] for i in ids], mesh)
    # Each flight uses the same cross-sections as the actual walkable world
    # brushes. Split the treads into slabs, with bevels at the nosing.
    count=sum(s.surface.flights["suroeste"])-1
    steps = [(np.asarray(shape.exterior.coords[:4]),plane(shape.exterior.coords[0]))
             for shape,plane in s.surface.stairs[-count:]]
    # The upper landing is a terrain brush. Its vertical NODRAW face must
    # be clad, including the narrow gaps between the stone slabs.
    left,right=[s.surface.profiles[k] for k in ("sw_edge","sw_return")]
    a,b,c,d=np.asarray([left[3][0],right[3][0],right[4][0],left[4][0]])
    z=left[3][1]
    steps.append(((a,b,b+.10*(c-b),a+.10*(d-a)),z))
    face([(a,z-.155),(a,z+.002),(b,z+.002),(b,z-.155)],"prop_iron")
    for index,((a,b,c,d),z) in enumerate(steps):
        width=np.linalg.norm(b-a)
        slabs=round(width/1.26)
        for j in range(slabs):
            lo=(j/slabs)+.003/width
            hi=((j+1)/slabs)-.003/width
            def endpoints(distance):
                return [a+(b-a)*t + distance*((d-a)*(1-t)+(c-b)*t)/np.linalg.norm((d-a)*(1-t)+(c-b)*t)
                        for t in (lo,hi)]
            p,q=endpoints(-.006)
            u,v=endpoints(.004)
            w,e=[d+(c-d)*t for t in (lo,hi)]
            face([(p,z-.145),(p,z+.002),(q,z+.002),(q,z-.145)])
            face([(p,z+.002),(u,z+.010),(v,z+.010),(q,z+.002)])
            face([(u,z+.010),(w,z+.010),(e,z+.010),(v,z+.010)])
            if index==count:
                face([(w,z),(e,z),(e,z+.010),(w,z+.010)])
            for k in (.048,.070):
                p,q=endpoints(k)
                u,v=endpoints(k+.010)
                face([(p,z+.012),(u,z+.012),(v,z+.012),(q,z+.012)],"prop_galvanized")
            # A narrow transverse joint across the broad intermediate landing.
            if index==s.surface.flights["suroeste"][0]-1:
                p,q=endpoints(.763)
                u,v=endpoints(.771)
                face([(p,z+.012),(u,z+.012),(v,z+.012),(q,z+.012)],"prop_iron")
    save("graons_valles",mesh)


def fittings():
    from make_streets import xyz, block, save
    from make_trees import triangle
    mesh=[]
    block(mesh,"prop_iron",0,0,.012,.14,.14,.064)
    block(mesh,"prop_iron",0,0,.264,.108,.108,.69)
    block(mesh,"prop_galvanized",0,0,.615,.108,.108,.012)
    block(mesh,"prop_iron",0,0,.631,.109,.109,.02)
    save("pilona_valles",mesh,"metal")
    mesh=[]
    for i in range(36):
        uv=[(math.cos(k*math.tau/36), math.sin(k*math.tau/36)) for k in (i,i+1)]
        a,b=[xyz(x*.246,y*.246,0) for x,y in uv]
        triangle("fosa_sw",(xyz(0,0,0),a,b),
                 [(.5,.5)]+[(.5+x*.494,.5+y*.494) for x,y in uv],mesh)
        c,d=[p-xyz(0,0,.057) for p in (a,b)]
        triangle("prop_iron",(a,c,d),((0,0),(0,1),(1,1)),mesh)
        triangle("prop_iron",(a,d,b),((0,0),(1,1),(1,0)),mesh)
    save("tapa_valles",mesh,"metal")


def poplar():
    import numpy as np
    from make_canopies import park_crown, unit
    from make_streets import save
    mesh=[]
    park_crown(mesh,"pollancre",8.6,1.88,"brot_parc",random.Random(7731))
    for i,line in enumerate(mesh):
        if line in ("tree_bark","escorca"):
            mesh[i]="suro_blanc"
        elif line.startswith("0 "):
            x,y,z,nx,ny,nz,u,v=map(float,line.split()[1:])
            x-=.176*z
            y-=.028*z
            n=unit(np.array([nx,ny,nz+.176*nx+.028*ny]))
            mesh[i]="0 "+" ".join(f"{val:.5f}" for val in (x,y,z,*n,u,v))
    save("alber_escala",mesh,"wood")


if __name__=="__main__":
    from make_trees import compile_models
    from make_streets import MODELS
    finishes()
    stairs(Survey(ROOT/"geodatos"))
    fittings()
    poplar()
    compile_models(names=MODELS)
