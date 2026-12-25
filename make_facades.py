"""Joinery for Santa Oliva, Creu Reial and Vallès. Dimensions in metres.

The front widths, opening centres and heights come from street-fronts.json.
Enfo's historic view of Santa Oliva informs the thin railing, bevelled stone
returns and utility hardware. Shutter positions, glass and hardware are inferred.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from make_scans import asset, material, packed
from make_streets import DIR, MODELS, block, save, xyz
from make_trees import compile_models, triangle


def variant(model, a, f, dh):
    # The three openings in the cream wall at the bend include different shades.
    if model == "finestra" and a[0] < -34 and abs(dh - 3.52) < .001:
        return ("finestra_lona" if f < .3 else "finestra_clara" if f < .7 else model)
    if a[0] > 15 and a[1] > -13:  # retain the park-facing Porxo schedule
        return model
    if model == "finestra" and (a[0] < 0 or f > .6):
        return "finestra_clara"
    if model == "persiana" and (f > .6 or dh < 2):
        return "persiana_mitja"
    if model == "porta" and (f > .55 or a[1] < -22):
        return "porta_fosca"
    if model == "balco" and (a[1] < -20 or a[0] > 34):
        return "balco_clar"
    return model


def finishes():
    rng = np.random.default_rng(8149)

    def noise(n, size=512):
        field = rng.normal(0, 1, (n, n)).astype(np.float32)
        halo = np.pad(field, 2, mode="wrap")
        d = size * 2 // n
        img = Image.fromarray(halo).resize((size+2*d,)*2, Image.Resampling.BICUBIC)
        return np.asarray(img)[d:-d,d:-d]

    # 512 texels with the VMF's .38 scale make one ~4.94 m limewash repeat.
    y,x = np.indices((512,512))
    for name,color in (("light",(202,191,169)),("sand",(191,166,128)),
                       ("gray",(148,145,136)),("rose",(177,134,115)),
                       ("ochre",(193,154,99))):
        broad = noise(4)*3.2 + noise(16)*2.1
        grit = rng.normal(0,6,x.shape)
        aggregate = noise(128)*4 + grit
        pitting = np.maximum(0,(noise(32)+.078*grit-1.6))*17
        run = np.roll(noise(64),1,0)
        streaks = np.mean([np.roll(run,q,0) for q in range(-19,20,3)],axis=0)
        tone = broad + aggregate - pitting - np.maximum(0,streaks-.19)*10
        asset("plaster_"+name, color+tone[...,None])
    v = (y + .24*noise(32)+.15*noise(256))%512
    row = np.floor(v/8).astype(int)
    u = (x + .42*noise(32) + 16*(row%2))%512
    joints = np.minimum.reduce([u%32,32-u%32,v%8,8-v%8])
    tiles = rng.normal(0,1,(64,16))[row,np.floor(u/32).astype(int)]
    tile = (np.array([156,99,69]) + tiles[...,None]*[17,12,10]
            + (noise(64)*6+noise(256)*7)[...,None])
    mortar = np.clip(1.09-joints+.11*noise(256),0,1)[...,None]
    asset("brick", tile*(1-mortar)+[166,145,120]*mortar+rng.normal(0,6,(512,512,1)))

    # Simulated blinds and diffuse reflections, with occlusion from reveals.
    y,x = np.indices((256,256))
    sx,sy = x/255,y/255
    margin = np.minimum.reduce([x,255-x,y,255-y])
    ambient = (.58+.42*np.clip(margin/19,0,1))*(.71+.29*np.clip(y/41,0,1))
    for name, shift, base in (("vidriera",.12,[50,59,61]),("cortina",.41,[84,82,72])):
        t = sx + sy*.26 + .004*noise(8,256)
        sky = np.clip(1-sy*1.52,0,1)**1.4
        indirect = ((t+shift)%1.3<.45)*(21-9*sy)
        folds = (3*np.cos(sx*68)+5*np.sin(sx*29)) if shift>.2 else 1
        reflected = base+sky[...,None]*[35,45,53]+(folds+indirect+noise(64,256)*2)[...,None]
        asset(name,reflected*ambient[...,None])
        material(name,name,"glass",prop=True)
    # Fine louvres are shaded in texture to avoid moiré from dozens of cuboids.
    for name,color,period in (("lamela_cendra",[94,91,78],8),
                              ("lamela_vi",[112,45,35],10),
                              ("lamela_garatge",[112,107,93],8)):
        t = y*period/256*4
        opacity = np.where(t%1<.14,.55,np.where(t%1<.27,1.27,1.03-(t%1)*.12))
        asset(name,np.array(color)*(opacity*ambient)[...,None]+rng.normal(0,3,(256,256,1)))
        material(name,name,"metal",prop=True)

    # Recessed gallery behind the segmental arches. Project one whole wall
    # instead of stretching it across each of the 32 individual strips.
    plane = np.array([53,48,41])+np.zeros((256,256,3))
    plane += (noise(32,256)*3+sx*12+sy*18)[...,None]
    plane[sy>.84] += 18
    plane[(sx>.18)&(sx<.57)&(sy>.23)&(sy<.85)] *= .60
    plane[(sx>.21)&(sx<.54)&(sy>.25)&(sy<.81)] += [3,9,13]
    plane[(sx>.7)&(sx<.93)&(sy>.25)&(sy<.61)] *= .55
    plane *= (.56+.44*np.clip((sy-.2)*2.2,0,1))[...,None]
    asset("galeria",plane*ambient[...,None])
    material("galeria","galeria","concrete",prop=True)
    # One small enamel badge. No address or fictitious permit number.
    plate = Image.new("RGB",(128,128),(220,191,94))
    draw = ImageDraw.Draw(plate)
    draw.ellipse((18,10,110,102),fill=(43,61,86),outline=(153,40,31),width=10)
    draw.line((35,26,93,85),fill=(153,40,31),width=10)
    draw.line((17,115,111,115),fill=(73,57,38),width=4)
    (DIR / "gual.vtf").write_bytes(packed(plate))
    material("gual","gual","metal",prop=True)


def panel(m, mat, x, out, z, w, h):
    # Front face with an uninterrupted UV field. SMD V starts at the bottom.
    a,b,c,d = [xyz(x+w*i,-out,z+h*j) for i,j in ((-.5,0),(.5,0),(.5,1),(-.5,1))]
    triangle(mat,(a,b,c),((0,0),(1,0),(1,1)),m)
    triangle(mat,(a,c,d),((0,0),(1,1),(0,1)),m)


def arch():
    m=[]
    def crown(x):
        return .99+.55*(1-(x/1.26)**2)
    for k in range(32):
        a,b = [(i/16-1)*1.265 for i in (k,k+1)]
        h,j = crown(a),crown(b)
        for mat,base_a,base_b,lo,top_a,top_b,hi in (
            ("galeria",0,0,.002,h-.048,j-.048,.002),
            ("marc",h-.048,j-.048,.002,h-.016,j-.016,.158),
            ("blanc",h-.016,j-.016,.158,h+.086,j+.086,.158),
            ("marc",h+.086,j+.086,.158,h+.086,j+.086,-.041)):
            vertices = [xyz(x,-o,z) for x,z,o in ((a,base_a,lo),(b,base_b,lo),
                                                   (b,top_b,hi),(a,top_a,hi))]
            uv = ((k/32,base_a/1.7),((k+1)/32,base_b/1.7),
                  ((k+1)/32,top_b/1.7),(k/32,top_a/1.7))
            for ids in ((0,1,2),(0,2,3)):
                triangle(mat,[vertices[i] for i in ids],[uv[i] for i in ids],m)
    for s in (-1,1):
        block(m,"marc",s*1.261,.068,.474,.042,.206,.948)
        block(m,"blanc",s*1.305,.058,.517,.084,.20,1.034)
    block(m,"prop_galvanized",.51,.062,.676,.025,.02,1.352)
    block(m,"marc",0,.106,0,2.73,.34,.084)
    block(m,"blanc",0,.185,-.068,2.67,.125,.061)
    save("arc_valles",m)

IRON="prop_iron"
ZINC="prop_galvanized"


def balcony(m, double):
    width=3.32 if double else 1.72
    block(m,"marc",0,.319,-.094,width+.13,.78,.149)
    block(m,"rajola",0,.322,-.009,width+.146,.79,.036)
    block(m,"blanc",0,.651,-.061,width+.149,.14,.031)
    # Thin uprights, base channel and a continuous cap with side returns.
    n=round(width/.119)
    for i in range(n+1):
        d=.029 if i in (0,n) else .014
        block(m,IRON,width*(i/n-.5),.661,.485,d,d,.935)
    for z in (.071,.935):
        block(m,IRON,0,.661,z,width+.04,.033,.031)
        for s in (-1,1):
            block(m,IRON,s*width/2,.345,z,.026,.635,.031)
    for s in (-1,1):
        for i in range(1,6):
            block(m,IRON,s*width/2,.11*i,.489,.015,.015,.89)


def joinery(name, w, h):
    m=[]
    bal=name.startswith("balco")
    wine=name in ("balco_obert","portic")
    double=name=="balco_doble"
    garage=name.startswith("garatge")
    door=name.startswith("porta")
    light=name in ("finestra_clara","balco_clar","porta_blanca","garatge_clar")
    frame="blanc" if light else "fusta"
    for mid in ((-.93,.93) if double else (0,)):
        def part(mat,x,o,z,width,depth,height):
            block(m,mat,mid+x,o,z,width,depth,height)
        # Recessed glass against the wall, raised surrounds and shadowed reveals.
        # The nearest edge of a frontage lies 37-94 mm behind its prop anchor.
        for s in (-1,1):
            part("marc",s*(w*.5+.028),.045,h*.5,.087,.21,h+.082)
            part("blanc",s*(w*.5+.014),.149,h*.5,.035,.026,h+.046)
        part("marc",0,.045,h+.042,w+.148,.211,.085)
        part("blanc",0,.153,h+.073,w+.165,.029,.036)
        if garage:
            part("persiana_fosca",0,.009,h*.5,w,.054,h)
            if light:
                for i in range(22):
                    part("blanc",w*((i+.5)/22-.5),.061,h/2,w/22-.009,.052,h)
                for z in (.092,h-.07):
                    part("marc",0,.094,z,w,.044,.093)
                part("marc",0,.09,h/2,.06,.053,h)
                part(IRON,.09,.153,1.04,.034,.041,.219)
            else:
                panel(m,"lamela_garatge",mid,.055,.022,w-.018,h-.022)
                part(IRON,0,.073,.042,w-.019,.053,.064)
                part(ZINC,.01,.082,.968,.065,.037,.089)
                panel(m,"gual",mid-.33,.063,1.45,.237,.286)
            continue
        if door:
            paint="blanc" if light else "prop_wood_dark" if name=="porta_fosca" else "fusta"
            part(IRON,0,.013,h*.5,w,.051,h)
            for s in (-1,1):
                c=s*w*.239
                part(paint,c,.054,h*.5,w*.47,.041,h)
                panel(m,"vidriera",mid+c,.076,h-.354,w*.40,.267)
                for z,d in ((.498,.786),(1.463,.899)):
                    part("marc" if light else IRON,c,.076,z,w*.366,.018,d)
                    part(paint,c,.088,z,w*.343,.026,d-.044)
            part(ZINC,0,.123,.039,w-.03,.072,.062)
            part(IRON,.076,.124,1.067,.049,.048,.253)
            part(ZINC,.131,.161,1.11,.141,.032,.026)
            part(IRON,-w*.22,.111,1.284,w*.223,.031,.044)
            # Entry buzzer inset into the outer stone return.
            part(ZINC,-w*.5-.027,.167,1.42,.075,.026,.171)
            for k in range(3):
                part(IRON,-w*.5-.027,.182,1.37+.042*k,.04,.01,.018)
            continue
        glass="cortina" if light or name in ("finestra_lona","persiana_mitja") else "vidriera"
        panel(m,glass,mid,.014,0,w,h)
        for x in (-w*.461,0,w*.461):
            part(frame,x,.041,h/2,.054,.072,h)
        for z in (.046,h-.046,h*(.727 if not bal else .821)):
            part(frame,0,.047,z,w-.058,.067,.058)
        if bal:
            part(frame,0,.054,.144,w-.055,.056,.195)
        if wine:
            for s in (-1,1):
                c=s*w*.759
                part("vi",c,.102,h/2,w*.431,.087,h)
                panel(m,"lamela_vi",mid+c,.148,.046,w*.37,h-.092)
                for z in (.133,h-.132):
                    part(IRON,c,.163,z,w*.419,.024,.028)
        if name=="reixa":
            for k in range(-4,5):
                part(IRON,k*.099,.187,h/2,.019,.019,h)
            for z in (.13,h-.13):
                part(IRON,0,.176,z,w+.055,.038,.031)
        if name in ("persiana","persiana_mitja","finestra_lona","balco","balco_doble"):
            height={"persiana":h-.05,"persiana_mitja":.719,
                    "finestra_lona":.355}.get(name,.612 if mid<=0 else .474)
            panel(m,"lamela_cendra",mid,.102,h-height,w-.051,height)
            part("persiana_fosca",0,.106,h-height,w-.051,.035,.033)
            for s in (-1,1):
                part("persiana_fosca",s*(w*.5-.027),.094,h/2,.026,.046,h)
        if not bal:
            part("marc",0,.068,-.068,w+.148,.212,.071)
            part("rajola",0,.102,-.019,w+.194,.284,.042)
    if bal:
        balcony(m,double)
    save(name,m)


def bullseye():
    mesh=[]
    # Circular render reveal, recessed blue glass, steel surround and four mullions.
    for i in range(40):
        a,b=[j*math.tau/40 for j in (i,i+1)]
        def v(angle,r,d):
            return xyz(math.cos(angle)*r,-d,.37+math.sin(angle)*r)
        triangle("reflex",(xyz(0,-.013,.37),v(a,.29,.013),v(b,.29,.013)),
                 ((.5,.5),(.5+.5*math.cos(a),.5+.5*math.sin(a)),
                  (.5+.5*math.cos(b),.5+.5*math.sin(b))),mesh)
        for mat,r,d,rr,dd in (("prop_iron",.286,.052,.266,.013),
                              ("blanc",.356,.095,.286,.052),("marc",.356,-.052,.356,.095)):
            p,q,u,w=v(a,r,d),v(b,r,d),v(b,rr,dd),v(a,rr,dd)
            triangle(mat,(p,q,u),((0,0),(1,0),(1,1)),mesh)
            triangle(mat,(p,u,w),((0,0),(1,1),(0,1)),mesh)
    for x in (-.18,-.06,.06,.18):
        block(mesh,"prop_iron",x,.055,.37,.017,.024,2*math.sqrt(.29**2-x*x))
    save("ull_de_bou",mesh)


def build():
    finishes()
    arch()
    bullseye()
    for w,h,names in (
        (.99,1.24,"finestra finestra_clara finestra_lona"),
        (.94,1.34,"reixa"),(1.06,1.27,"persiana persiana_mitja"),
        (.93,.78,"finestra_alta"),(1.02,1.42,"portic"),
        (1.08,2.15,"balco balco_clar"),(1.12,2.22,"balco_obert"),
        (1.05,2.2,"balco_doble"),(1.05,2.37,"porta porta_fosca"),
        (1.45,2.48,"porta_blanca"),(2.55,2.4,"garatge"),(2.76,2.60,"garatge_clar")
    ):
        for name in names.split():
            joinery(name,w,h)


if __name__=="__main__":
    build()
    compile_models(names=MODELS)
