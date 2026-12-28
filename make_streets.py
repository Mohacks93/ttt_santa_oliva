"""Build the street-facing joinery and vegetation of Santa Oliva in local metres."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from generate_map import ROOT, crown_name, load
from make_materials import vtf
from make_park_props import write_aligned_prop, cuboid
from make_trees import ASSETS, SOURCE, compile_models, triangle, branch

SU = 100 / 2.54
MODELS = []
DIR = ASSETS / "materials/santa_oliva"


def xyz(*p):
    return np.array(p)*SU


def block(mesh, mat, x, out, z, w, d, h):
    # Local X goes right when looking at the facade. -Y projects into the street.
    cuboid(mesh, mat, xyz(x, -out, z), xyz(w, d, h))


def save(name, mesh, surface="concrete"):
    write_aligned_prop(name, mesh, surface)
    MODELS.append(name)


def rail(mesh, w):
    for h in (.09, .92):
        block(mesh, "prop_iron", 0, .66, h, w, .035, .034)
        for side in (-1, 1):
            block(mesh, "prop_iron", side*w/2, .34, h, .033, .66, .036)
    n = round(w/.123)
    for i in range(n+1):
        block(mesh, "prop_iron", w*(i/n-.5), .66, .46, .018, .021, .92)
    for side in (-1, 1):
        for i in range(1, 6):
            block(mesh, "prop_iron", side*w/2, i*.109, .46, .018, .018, .92)


def patio_valles():
    """South courtyard and the three timber windows, Carrer Vallès, March 2025.

    The VMF positions the mesh at the outer corner of the white return.
    Local X points towards the street and Y along the front. Risers and
    clearances in the private garden are estimated from the two panoramas.
    """
    m = []
    steel, zinc = "prop_iron", "prop_galvanized"

    def quad(mat,a,b,c,d):
        for points,uv in (((a,b,c),((0,0),(1,0),(1,1))),
                          ((a,c,d),((0,0),(1,1),(0,1)))):
            triangle(mat, [xyz(*p) for p in points], uv, m)

    def handrail(a,b,n):
        # Use rectangular steel sections with two slim horizontal bars.
        a,b = np.array(a),np.array(b)
        dx,dy,_ = b-a
        axis = np.array((-dy,dx,0.))/math.hypot(dx,dy)
        for i in range(n):
            x,y,z = a+(b-a)*i/n
            block(m,steel,x,-y,z+.416,.033,.033,1.087)
        for z,w in ((.304,.014),(.598,.014),(.932,.034)):
            offsets = [axis*(i*w/2) + (0,0,z+j*w/2)
                       for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for u,v in zip(offsets,offsets[1:]+offsets[:1]):
                quad(steel,a+u,a+v,b+v,b+u)

    # Each step has its own horizontal plane. The sides meet a sloping
    # underside instead of re-applying the cumulative rise to a box height.
    def flight(origin,axis,count,rise,width):
        start=np.array(origin)
        u=np.array(axis)
        v=np.array((-u[1],u[0],0.))
        def q(i,x,z):
            return start+u*(.28*i)+v*(width*x)+(0,0,rise*z)
        for i in range(count):
            a,b,c,d=q(i,0,i),q(i,1,i),q(i,1,i+1),q(i,0,i+1)
            e,f=q(i+1,0,i+1),q(i+1,1,i+1)
            quad("marc",a,d,c,b)
            quad("marc",d,e,f,c)
            # Narrow shadow cast by the tile nose across the riser.
            drop=np.array((0,0,.022))
            lip=u*.006
            quad("persiana_fosca",d-lip-drop,d-lip,c-lip,c-lip-drop)
            for side,(l,r) in enumerate(((d,e),(c,f))):
                p=q(i,side,i-.97)
                s=q(i+1,side,i+.03)
                quad("blanc",*((p,s,r,l) if not side else (p,l,r,s)))
        quad("blanc",q(0,0,-.97),q(0,1,-.97),q(count,1,count-.97),q(count,0,count-.97))

    landing = 1.72
    flight((-1.87,-4.25,0),(0,1,0),10,.172,1.21)
    flight((-3.08,-.08,landing),(-1,0,0),12,.185,1.37)
    block(m,"marc",-1.69,.75,landing-.106,2.78,1.4,.212)
    block(m,"blanc",-1.64,.745,.66,2.47,1.28,1.735)
    block(m,"marc",-6.715,.765,3.83,.55,1.37,.22)
    handrail((-1.94,-4.15,.172),(-1.94,-1.4,landing),4)
    handrail((-1.94,-1.4,landing),(-.356,-1.4,landing),2)
    handrail((-.356,-1.4,landing),(-.356,-.07,landing),2)
    block(m,steel,-.356,.07,landing+.464,.033,.033,.972)

    # Narrow grey entry door with recessed grille and a round wall light.
    x=-1.195
    block(m,"persiana_fosca",x,.056,landing+1.046,.87,.09,2.092)
    block(m,"cortina",x,.105,landing+1.26,.68,.018,1.42)
    for i in range(10):
        block(m,zinc,x+(i-4.5)*.069,.124,landing+1.26,.013,.024,1.428)
    for s in (-1,1):
        block(m,zinc,x+s*.441,.09,landing+1.04,.045,.086,2.16)
    block(m,zinc,x,.086,landing+2.10,.932,.083,.045)
    block(m,steel,x-.317,.163,landing+.975,.111,.072,.036)
    branch(xyz(x,-.036,landing+2.38),xyz(x,-.128,landing+2.38),4.6,4.6,m,steel)
    branch(xyz(x,-.128,landing+2.38),xyz(x,-.174,landing+2.38),3.64,3.13,m,"prop_diffuser")
    # Exterior vent pipe returning over the ceramic parapet.
    branch(xyz(-.508,-.148,4.845),xyz(-.508,-.148,6.865),3.44,3.44,m,zinc)
    for z in (4.883,5.493,6.747):
        branch(xyz(-.508,-.148,z),xyz(-.508,-.148,z+.036),3.94,3.94,m,steel)
    branch(xyz(-.508,-.148,6.864),xyz(-.508,-.148,6.932),5.15,5.15,m,steel)

    # Two terra-cotta pots on the wall side of the upper treads.
    for i in (1,5):
        x,y,z=-3.08-.28*(i+.5),-.294,landing+.185*(i+1)
        branch(xyz(x,y,z),xyz(x,y,z+.244),3.49,5.46,m,"rajola")
        branch(xyz(x,y,z+.216),xyz(x,y,z+.263),5.8,5.8,m,"rajola")
        for a in (0,math.pi*.5):
            d=.203*math.cos(a)
            e=.203*math.sin(a)
            quad("brot_fosc",(x-d,y-e,z+.236),(x+d,y+e,z+.236),
                 (x+d,y+e,z+.69),(x-d,y-e,z+.69))
    save("escala_pati",m)

    for name,w,h in [("finestra_pati",1.24,1.18),("finestral_pati",1.71,1.59)]:
        m=[]
        for i in (-1,1):
            center=i*w*.25
            quad("cortina",(center-w*.25,-.011,0),(center+w*.25,-.011,0),
                 (center+w*.25,-.011,h),(center-w*.25,-.011,h))
        for pos in (-1,0,1):
            block(m,"fusta",pos*(w/2-.032),.041,h/2,.065,.067,h)
        for z in (.037,h-.037,h-.388):
            block(m,"fusta",0,.044,z,w-.051,.072,.06)
        block(m,"marc",0,.041,-.055,w+.062,.171,.071)
        block(m,"rajola",0,.067,-.019,w+.089,.218,.029)
        save(name,m)


def joinery():
    for name, w, h, style in (
        ("finestra", .99, 1.24, "window"), ("reixa", .94, 1.34, "bars"),
        ("persiana", 1.06, 1.27, "shutter"), ("finestra_alta", .93, .78, "small"),
        ("portic", 1.02, 1.42, "wine"), ("balco", 1.08, 2.15, "balcony"),
        ("balco_obert", 1.12, 2.22, "wine_balcony"), ("balco_doble", 1.05, 2.2, "double"),
        ("porta", 1.05, 2.37, "door"), ("porta_blanca", 1.45, 2.48, "white"),
        ("garatge", 2.55, 2.4, "garage"), ("garatge_clar", 2.76, 2.60, "panel"),
    ):
        mesh = []
        door = style in ("door", "white", "garage", "panel")
        balcony = style in ("balcony", "wine_balcony", "double")
        for center in ([-.93, .93] if style == "double" else [0]):
            def part(mat, x, y, z, width, depth, height):
                block(mesh, mat, center+x, y, z, width, depth, height)
            part("prop_iron", 0, .022, h/2, w, .061, h)
            for x in (-w/2, w/2):
                part("marc", x, .065, h/2, .088, .15, h+.11)
            part("marc", 0, .06, h+.045, w+.16, .15, .09)
            if style in ("garage", "panel"):
                n = 21 if style == "panel" else 15
                for i in range(n):
                    if style == "panel":
                        part("marc", w*((i+.5)/n-.5), .071, h/2, w/n-.011, .048, h)
                    else:
                        part("fusta", 0, .07, h*((i+.5)/n), w-.05, .044, h/n-.012)
            elif door:
                paint = "blanc" if style == "white" else "fusta"
                for side in (-1, 1):
                    part(paint, side*w*.242, .068, h/2, w*.47, .049, h)
                    for z in (.5, 1.48):
                        part(paint, side*w*.242, .101, z, w*.36, .033, .78)
                    part("vidre", side*w*.242, .1, h-.19, w*.36, .018, .245)
                part("prop_iron", .105, .15, 1.04, .035, .095, .26)
            else:
                part("vidre", 0, .058, h/2, w-.07, .042, h-.06)
                for x in (-w*.45, 0, w*.45):
                    part("fusta", x, .096, h/2, .05, .062, h)
                for z in (.05, h*.71, h-.046):
                    part("fusta", 0, .097, z, w-.07, .062, .055)
                if style in ("shutter", "double", "balcony"):
                    for i in range(20 if style=="shutter" else 10):
                        part("persiana_fosca", 0, .137, h-.034-i*.061, w-.065, .049, .056)
                if style == "bars":
                    for i in range(-4, 5):
                        part("prop_iron", i*.10, .183, h/2, .021, .021, h)
                    for z in (.14, h-.14):
                        part("prop_iron", 0, .175, z, w, .042, .036)
                if style.startswith("wine"):
                    for side in (-1, 1):
                        part("vi", side*w*.762, .104, h/2, w*.432, .081, h)
                        for z in (.14, h-.14):
                            part("prop_iron", side*w*.762, .147, z, w*.4, .024, .044)
                if not balcony:
                    part("rajola", 0, .12, -.046, w+.20, .30, .092)
        if balcony:
            width = 3.32 if style == "double" else 1.72
            block(mesh, "marc", 0, .325, -.10, width+.12, .78, .16)
            block(mesh, "rajola", 0, .33, -.015, width+.15, .80, .04)
            rail(mesh, width)
        save(name, mesh)

    mesh = []
    # Segmental arch set into the white frontage on the curve of Vallès.
    def strip(mat, a, b, low_a, low_b, top_a, top_b, depth):
        p,q,r,t = xyz(a,-depth,low_a),xyz(b,-depth,low_b),xyz(b,-depth,top_b),xyz(a,-depth,top_a)
        triangle(mat,(p,q,r),((0,0),(1,0),(1,1)),mesh)
        triangle(mat,(p,r,t),((0,0),(1,1),(0,1)),mesh)
    def crown(x):
        return .99 + .55*(1-(x/1.26)**2)
    for i in range(32):
        a,b = [(k/16-1)*1.265 for k in (i,i+1)]
        h0,h1 = crown(a),crown(b)
        strip("buit",a,b,0,0,h0,h1,.049)
        strip("marc",a,b,h0-.105,h1-.105,h0,h1,.087)
        strip("blanc",a,b,h0,h1,h0+.095,h1+.095,.174)
        u,v,w,t=xyz(a,-.174,h0),xyz(b,-.174,h1),xyz(b,-.04,h1),xyz(a,-.04,h0)
        triangle("marc",(u,w,v),((0,0),(1,1),(1,0)),mesh)
        triangle("marc",(u,t,w),((0,0),(0,1),(1,1)),mesh)
    block(mesh,"prop_galvanized",.51,.112,.65,.025,.02,1.30)
    for x in (-1.30,1.30):
        block(mesh, "blanc", x, .09, .525, .09, .20, 1.05)
    block(mesh, "marc", 0, .133, 0, 2.73, .32, .078)
    save("arc_valles", mesh)
    mesh = []
    for side in (-1,1):
        block(mesh, "prop_iron", side*.17, .57, -.17, .025,.32,.38)
    for z, w in ((.05,.44),(-.39,.31)):
        block(mesh, "prop_iron", 0,.57,z,w,w,.055)
    block(mesh, "prop_diffuser", 0,.57,-.16,.29,.29,.41)
    block(mesh, "prop_iron", 0,.28,-.43,.045,.67,.042)
    branch(xyz(0,0,-.8), xyz(0,-.5,-.43), .93, .93, mesh, "prop_iron")
    save("fanal_paret", mesh, "metal")
    patio_valles()
    mesh = []
    branch(xyz(0,0,-.25),xyz(0,0,2.88),1.25,1.25,mesh,"prop_galvanized")
    block(mesh,"prop_galvanized",0,.055,2.43,.67,.05,.67)
    for z in (2.24,2.62):
        block(mesh,"prop_iron",0,-.02,z,.34,.044,.035)
    # Circular white sign with red rim on its street face.
    for i in range(32):
        a,b = [k*math.tau/32 for k in (i,i+1)]
        for r,depth,finish in ((.312,.086,"vi"),(.239,.09,"blanc")):
            q,w = [xyz(r*math.cos(v),-depth,2.43+r*math.sin(v)) for v in (a,b)]
            triangle(finish,(xyz(0,-depth,2.43),q,w),((.5,.5),(0,0),(1,0)),mesh)
    save("senyal_placa",mesh,"metal")
    mesh = []
    for side in (-1,1):
        block(mesh,"prop_galvanized",side*.224,0,.415,.029,.039,.89)
    for i in range(20):
        a,b = [k*math.tau/20 for k in (i,i+1)]
        for z,r,h,mat in ((.445,.20,.53,"prop_iron"),(.72,.214,.044,"prop_galvanized"),
                          (.23,.205,.048,"prop_galvanized")):
            branch(xyz(r*math.cos(a),r*math.sin(a),z-h/2),
                   xyz(r*math.cos(a),r*math.sin(a),z+h/2),1.37,1.37,mesh,mat)
    block(mesh,"prop_iron",0,0,.28,.27,.27,.025)
    save("paperera",mesh,"metal")

    # Enamel street plaque. Generate lettering locally, keeping the font out of the BSP.
    plaque = Image.new("RGB",(256,256),(234,230,210))
    pen = ImageDraw.Draw(plaque)
    ink = (39,66,103)
    pen.rounded_rectangle((4,7,251,248),radius=9,width=5,outline=ink)
    pen.rounded_rectangle((10,14,245,242),radius=6,width=2,outline=ink)
    for label,y in (("CARRER",49),("DE LA",127),("CREU REIAL",203)):
        pen.text((128,y),label,font=ImageFont.load_default(size=36),fill=ink,anchor="mm")
    (DIR / "placa_carrer.vtf").write_bytes(vtf(plaque))
    (DIR / "placa_carrer.vmt").write_text(
        'VertexLitGeneric\n{\n "$basetexture" "santa_oliva/placa_carrer"\n}\n',encoding="ascii")
    mesh = []
    block(mesh,"marc",0,0,0,.56,.05,.329)
    a,b,c,d = [xyz(x,-.027,z) for x,z in ((-.27,-.157),(.27,-.157),(.27,.157),(-.27,.157))]
    triangle("placa_carrer",(a,b,c),((0,0),(1,0),(1,1)),mesh)
    triangle("placa_carrer",(a,c,d),((0,0),(1,1),(0,1)),mesh)
    save("placa_creu",mesh)



def materials():
    for name, base, tint in (
        ("marc","coping","1.05 1.04 1.05"), ("blanc","plaster_light","1.19 1.20 1.23"),
        ("vidre","glass",".68 .82 .95"), ("fusta","wood",".78 .74 .71"),
        ("persiana_fosca","metal",".82 .80 .74"), ("vi","wood",".94 .47 .51"),
        ("rajola","roof","1.24 1.13 .98"), ("buit","dark",".82 .75 .70"),
        ("canya","wood","1.36 1.65 1.04"), ("escorca","tree_bark","1.26 1.25 1.15"),
    ):
        (DIR / (name+".vmt")).write_text(
            f'VertexLitGeneric\n{{\n "$basetexture" "santa_oliva/{base}"\n "$color2" "[{tint}]"\n}}\n',
            encoding="ascii")
    for mat, shade, narrow in (("capcada", (83,110,45), False), ("ombra", (51,85,42), False),
                               ("heura",(77,115,48),False), ("canyes",(148,144,72),True),
                               ("plata",(107,126,78),False)):
        rng = random.Random(mat)
        image = Image.new("RGBA",(256,256),(*shade,0))
        pen = ImageDraw.Draw(image)
        for i in range(510 if not narrow else 102):
            theta = rng.uniform(0, math.tau)
            r = rng.random()**.59*112
            x, y = 128+math.cos(theta)*r,128+math.sin(theta)*r
            if narrow:
                x,y = rng.uniform(24,232),rng.uniform(64,202)
            d = rng.randint(-29,32)
            c = tuple(v+d for v in shade)+(255,)
            a = theta+rng.uniform(-1,1) if not narrow else rng.uniform(-.7,.7)-math.pi/2
            w = rng.uniform(2.8,6.65) if not narrow else rng.uniform(1,3.8)
            l = w*1.65 if not narrow else rng.uniform(33,69)
            u, v = math.cos(a),math.sin(a)
            pen.polygon([(x-u*l,y-v*l),(x+v*w,y-u*w),(x+.48*u*l+v*w*.76,y+.48*v*l-u*w*.76),
                         (x+u*l,y+v*l),(x-v*w,y+u*w)],fill=c)
        (DIR / (mat+".vtf")).write_bytes(vtf(image))
        (DIR / (mat+".vmt")).write_text(
            f'VertexLitGeneric\n{{\n "$basetexture" "santa_oliva/{mat}"\n "$alphatest" "1"\n'
            ' "$alphatestreference" "0.39"\n "$nocull" "1"\n}\n', encoding="ascii")

def cards(mesh, pos, w, h, mat, rng, n=3):
    start = rng.uniform(0, math.tau)
    for i in range(n):
        a = start + i*math.tau/n
        u = xyz(math.cos(a),math.sin(a),0)*w
        tilt = rng.uniform(-.61,.61)
        v = xyz(-math.sin(a)*tilt,math.cos(a)*tilt,1)*h
        q = (pos-u-v,pos+u-v,pos+u+v,pos-u+v)
        triangle(mat, (q[0],q[1],q[2]), ((0,0),(1,0),(1,1)), mesh)
        triangle(mat, (q[0],q[2],q[3]), ((0,0),(1,1),(0,1)), mesh)


def plant(name, height, radius, colour, *, target=None):
    rng = random.Random(name)
    mesh = []
    slim = radius/height < .19
    bark = "escorca" if slim else "tree_bark"
    foot = xyz(0,0,-.55)
    crotch = xyz(.03,-.05,min(2.44,height*.42))
    core = xyz(rng.uniform(-.19,.19), .02, height*.79)
    branch(foot,crotch,min(7.5,height*.81),min(5.1,height*.57),mesh,bark)
    branch(crotch,core,height*.57,.81,mesh,bark)
    for i in range(10):
        f = i/10
        a = i*2.4+rng.uniform(-.26,.26)
        t = crotch+(core-crotch)*f
        r = radius*rng.uniform(.51,.81)*(1-f**3*.62)
        tip = xyz(math.cos(a)*r,math.sin(a)*r,height*(.57+.32*f))
        elbow = .55*(tip-t)+t+xyz(.03,.04,-.22)
        branch(t,elbow,2.4-f,1.45,mesh,bark)
        branch(elbow,tip,1.46,.51,mesh,bark)
        for k in (-1,0,1):
            pt = tip+xyz(-k*math.sin(a)*r*.38,k*math.cos(a)*r*.38,rng.uniform(-.42,.48))
            if k:
                branch(elbow,pt,1.04,.28,mesh,bark)
            mat = colour if rng.random()>.24 or colour=="plata" else "ombra"
            cards(mesh, pt, radius*rng.uniform(.33,.51), height*rng.uniform(.104,.156), mat,rng)
    for i in range(10):
        cards(mesh,xyz(rng.uniform(-.3,.3)*radius,rng.uniform(-.3,.3)*radius,
                       height*rng.uniform(.60,.90)),radius*.45,height*.13,colour,rng)
    if target is not None:
        # Rescale about the foot and transform normals by the inverse transpose.
        vertices = [i for i,line in enumerate(mesh) if line.startswith("0 ")]
        factor = target*SU/max(float(mesh[i].split()[3]) for i in vertices)
        for i in vertices:
            x,y,z,nx,ny,nz,u,v = map(float,mesh[i].split()[1:])
            normal = np.array((nx,ny,nz/factor))
            normal /= np.linalg.norm(normal)
            mesh[i] = "0 " + " ".join(f"{n:.5f}" for n in (x,y,z*factor,*normal,u,v))
        name = crown_name(name,target)
    save(name, mesh, "wood")


def planting():
    for args in (("lledoner",8.2,3.35,"capcada"),("ombra_garraf",7.5,3.09,"ombra"),
                 ("platan",6.2,2.55,"capcada"),("pollancre",12.3,1.78,"plata"),
                 ("arbre_jove",4.55,1.49,"capcada"),("alzina",5.2,2.55,"ombra"),
                 ("olivera_placa",5.85,2.72,"plata")):
        plant(*args)
        for pos, ref, name, height in load(ROOT / "vegetation.json")["crowns"]:
            if args[0] == name:
                plant(*args,target=height)
    rng = random.Random(1356)
    # Short blades with bending tips. Keep the terrain visible between clumps.
    mesh = []
    for i in range(84):
        x,y = rng.uniform(-.52,.52),rng.uniform(-.52,.52)
        a = rng.uniform(0,math.tau)
        vec = xyz(math.cos(a),math.sin(a),0)*.011
        foot = xyz(x,y,-.035)
        tip = xyz(x+rng.uniform(-.048,.048),y+rng.uniform(-.048,.048),rng.uniform(.035,.106))
        triangle("herba",(foot-vec,foot+vec,tip),((0,0),(1,0),(.5,1)),mesh)
    (DIR / "herba.vmt").write_text(
        'VertexLitGeneric\n{\n "$basetexture" "santa_oliva/grass"\n "$nocull" "1"\n "$color2" "[1.17 1.24 .86]"\n}\n',encoding="ascii")
    save("herba_baixa",mesh,"grass")
    for name in ("matoll","canyissar","heura_paret"):
        mesh = []
        for i in range(24):
            if name == "canyissar":
                p = xyz(rng.uniform(-1.6,1.6),rng.uniform(-.6,.6),-.55)
                q = p+xyz(rng.uniform(-.7,.7),rng.uniform(-.4,.4),rng.uniform(2.3,4.1))
                branch(p,q,.8,.33,mesh,"canya")
                cards(mesh,q,.52,1.04,rng.choice(("canyes","plata","canyes")),rng,2)
            elif name == "heura_paret":
                x = (i%6-2.5)*.49
                z = i//6*.86 + rng.uniform(-.4,.4)
                cards(mesh,xyz(x,-.10,z),.51,.85,"heura",rng,2)
            else:
                cards(mesh,xyz(rng.uniform(-1,1),rng.uniform(-.65,.65),rng.uniform(.08,1.13)),
                      .77,.66,rng.choice(("capcada","ombra","plata")),rng,2)
        save(name, mesh, "wood")


if __name__ == "__main__":
    SOURCE.mkdir(exist_ok=True)
    materials()
    joinery()
    planting()
    compile_models(names=MODELS)
