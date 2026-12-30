"""Original procedural surfaces, joinery and ironwork for the Porxo. Metres."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from make_materials import noise, vtf
from make_streets import DIR, MODELS, block, cards, save, xyz
from make_trees import branch, compile_models, triangle

IRON = "prop_iron"
ZINC = "prop_galvanized"


def texture(name, img, prop=False, surface="brick"):
    shader = "VertexLitGeneric" if prop else "LightmappedGeneric"
    from make_scans import packed
    encode = packed if name in ("dovella", "dovella_clara", "granat", "cirera", "retol_porxo") else vtf
    (DIR / (name + ".vtf")).write_bytes(encode(img))
    (DIR / (name + ".vmt")).write_text(
        f'{shader}\n{{\n "$basetexture" "santa_oliva/{name}"\n "$surfaceprop" "{surface}"\n}}\n',
        encoding="ascii")


def finishes(porxo_only=False):
    rng = np.random.default_rng(1675)
    y, x = np.indices((256, 256))
    def write(name, rgb, prop=False, surface="brick"):
        if porxo_only and not prop:
            return
        texture(name, Image.fromarray(np.uint8(np.clip(rgb, 0, 255))), prop, surface)

    # Offset beds, irregular joints, salt deposits and limewash.
    for mixed, name in enumerate(("maons", "paredat")):
        u = x + noise(rng, 11)*.85 + noise(rng, 85)*.44
        v = y + noise(rng, 9)*.86 + noise(rng, 91)*.41
        tile = np.full((256, 256, 3), [145., 126., 105.])
        row = 0
        while row < 32:
            stone = mixed and row % 8 in (0, 3)
            h = 3 if stone else 1
            n = int(rng.integers(6, 10)) if stone else int(rng.integers(8, 12))
            offset = rng.uniform(0, 256)
            cuts = np.linspace(0, 256, n+1)
            cuts[1:-1] += rng.uniform(-5, 5, n-1)
            for a, b in zip(cuts, cuts[1:]):
                dx = np.abs((u-offset-(a+b)/2+128)%256-128)/((b-a)/2)
                dy = np.abs((v-row*8-4*h+128)%256-128)/(4*h)
                dist = ((dx**4 + dy**4)**.25 if stone else np.maximum(dx, dy))
                d = np.minimum((1-dx)*(b-a)*.5, (1-dy)*4*h)
                if stone:
                    d = (1-dist)*10 + noise(rng, 23)
                rgb = np.array([161, 133, 107] if stone else [176, 113, 81])
                color = rgb+rng.normal(0, 21 if stone else 14)+rng.normal(0, 6, 3)
                tile[d>.55] = color
                tile[(d>.55)&(d<1.6)] += ((v[(d>.55)&(d<1.6)]-row*8)%256<4*h)[:,None]*37-15
            row += h
        wear = np.clip(.21 + noise(rng, 5)*.24 + noise(rng, 24)*.16, 0, .84)[:,:,None]
        grit = 6*noise(rng, 4)+6*noise(rng, 44)+rng.normal(0, 10, x.shape)
        write(name, tile*(1-wear)+wear*[194, 169, 139]+grit[:,:,None])
    for name, rgb, grain in (("cal", [219,208,186], 5), ("arrebossat",[190,169,143],10),
                             ("grao",[109,97,82],13)):
        grit = noise(rng, 5)*.83 + noise(rng, 52)*.51 + rng.normal(0,.82,x.shape)
        chips = np.clip(noise(rng, 12)+noise(rng, 76)*.6-1.6,0,1)
        write(name, rgb+(grain*(grit-2.7*chips))[:,:,None], surface="concrete")
    for name, rgb in (("dovella",[179,115,86]),("dovella_clara",[193,144,106]),
                      ("cirera",[158,84,48]),("granat",[140,39,39])):
        tex = noise(rng,16)*6 + rng.normal(0,11,x.shape)
        if name == "cirera":
            tex += noise(rng,48)[y//13, x]*8
        if name == "granat":
            tex *= .24
        write(name, rgb+tex[:,:,None], True)
    for name,base,color in (("forja_porxo","metal","1.60 1.61 1.65"),
                            ("cirera","cirera","1.49 1.53 1.58")):
        (DIR/(name+".vmt")).write_text(
            f'VertexLitGeneric\n{{\n "$basetexture" "santa_oliva/{base}"\n "$color2" "[{color}]"\n}}\n',
            encoding="ascii")
    # One continuous static reflection. The three panes share a skyline,
    # with a small shift in the reflected light across the glazing bars.
    ridge = 124+12*np.cos(x*.039)+3*np.sin(x*.089)+noise(rng,73)[0]*2
    distant = 112+9*np.sin(x*.044)+noise(rng,39)[0]*1.8
    clouds = np.clip(noise(rng,7)*.7+noise(rng,19)*.3-.52,0,1.4)
    sky = [68,91,125]+y[:,:,None]*[.58,.49,.43]+clouds[:,:,None]*18
    sky = np.where((y<distant)[:,:,None],sky,[94,104,121])
    shadow = [52,60,67]+(noise(rng,34)*4-13*(y>ridge+14))[:,:,None]
    glass = np.where((y<ridge)[:,:,None], sky, shadow)
    glass += np.where(x<71,5,np.where(x>184,-7,0))[:,:,None]
    glass += (np.exp(-((x+y*.22-83)/9)**2)*7)[:,:,None]
    write("reflex",glass,True,"glass")
    for name, color in (("llambordi", [151,148,142]),("espiga", [161,103,84])):
        if name == "espiga":
            u,v = (x+y)/2, (y-x)/2
            # At 45 degrees each module is a pair of bricks.
            i,j = np.floor(u/16),np.floor(v/16)
            vert = (i-j)%4 >= 2
            a = np.where(vert, u%16, (u-j*16)%32)
            b = np.where(vert, (v-(i+1)*16)%32, v%16)
            w,h = np.where(vert,16,32), np.where(vert,32,16)
        else:
            a,b,w,h = (x+(y//16)*16)%32, y%16, 32,16
            u,v=x,y
        border = np.minimum.reduce([a,b,w-1-a,h-1-b])
        variation = np.sin((u-a)*.43+(v-b)*.276)*8 + noise(rng,7)*5
        tint = variation + rng.normal(0,6,x.shape) - 33*(border<.76) + 10*(border==1)
        write(name,color+tint[:,:,None],surface="concrete")


def quad(mesh, mat, pts, u0=0, u1=1, v0=0, v1=1):
    a,b,c,d = [xyz(x,-out,z) for x,out,z in pts]
    triangle(mat,(a,b,c),((u0,v0),(u1,v0),(u1,v1)),mesh)
    triangle(mat,(a,c,d),((u0,v0),(u1,v1),(u0,v1)),mesh)


def line(mesh, points, r=.009, mat=IRON):
    for p,q in zip(points,points[1:]):
        branch(xyz(p[0],-p[1],p[2]),xyz(q[0],-q[1],q[2]),r/.0254,r/.0254,mesh,mat)


def ribbon(mesh, mat, corners, front, back, start=0, end=1):
    quad(mesh,mat,[(x,front,z) for x,z in corners],start,end)
    for (x,z),(xx,zz) in zip(corners, corners[1:]+corners[:1]):
        quad(mesh,mat,[(x,back,z),(xx,back,zz),(xx,front,zz),(x,front,z)])


def portal_lintel(mesh):
    """Relief on the brick arrises and the lintel facing Garraf.

    The chapel prop's origin sits 285 mm right of centre and 3.095 m
    above portal datum. The two brick strips are tied into the VMF jambs.
    """
    rng = random.Random(1675)
    for sign in (-1,1):
        x = sign*1.55-.285
        for i in range(37):
            bottom = -3.195+i*.074
            width = (.178 if i%2 else .239) + rng.uniform(-.011,.011)
            shade = rng.choice(("dovella","dovella_clara","dovella_clara"))
            # Alternating headers and stretchers turned around the inner corner.
            inner = x-sign*.101
            o = .133+rng.uniform(-.003,.003)
            block(mesh,shade,inner+sign*width/2,o-.046,bottom+.033,
                  width,.092,.065+rng.uniform(-.003,.002))
        for j in range(3):
            block(mesh,("dovella","dovella_clara","dovella")[j],
                  x,.103+j*.015,-.431+j*.068,.31+j*.046,.10,.060)
    # Recessed timber and the black angle under the painted soffit.
    block(mesh,"prop_wood_dark",-.285,.086,-.365,2.966,.126,.133)
    block(mesh,IRON,-.285,.134,-.451,2.987,.091,.044)
    block(mesh,"forja_porxo",-.285,.177,-.438,2.97,.012,.014)
    for s in (-1,1):
        for x in (1.238,1.327):
            line(mesh,[(s*x-.285,.148,-.356),(s*x-.285,.168,-.356)],.013,IRON)


def street_sign(mesh):
    """Blue one-way disc and ceramic street plaque above the wall fountain."""
    m=[]
    z=2.19
    block(m,ZINC,0,.083,1.12,.045,.045,2.3)
    for dz in (-.17,.17):
        block(m,ZINC,0,.071,z+dz,.26,.115,.033)
    for i in range(40):
        a,b=[j*math.tau/40 for j in (i,i+1)]
        p,q=[xyz(.313*math.cos(t),-.143,z+.313*math.sin(t)) for t in (a,b)]
        uv=[(.75+.235*x,.742+.235*y)
            for x,y in ((0,0),(math.cos(a),math.sin(a)),(math.cos(b),math.sin(b)))]
        triangle("retol_porxo",(xyz(0,-.143,z),p,q),uv,m)
        r,s=p+xyz(0,.026,0),q+xyz(0,.026,0)
        triangle(ZINC,(p,r,q),((0,0),(0,1),(1,0)),m)
        triangle(ZINC,(q,r,s),((1,0),(0,1),(1,1)),m)
    for h,w,d,out,uv in ((1.766,.65,.185,.115,(.016,.485,.816,.975)),
                          (3.22,.69,.455,.060,(.513,.986,.548,.962))):
        block(m,"marc",0,out*.5,h,w,out,d)
        quad(m,"retol_porxo",[(-w/2,out+.004,h-d/2),(w/2,out+.004,h-d/2),
                             (w/2,out+.004,h+d/2),(-w/2,out+.004,h+d/2)],uv[0],uv[1],1-uv[3],1-uv[2])
    # Match the wall tangent of the white house. SMD coordinates in Source
    # units here precede the StudioMDL alignment carried out by save().
    a=math.radians(.11413-8.47002)
    c,s=math.cos(a),math.sin(a)
    for row in m:
        if not row.startswith("0 "):
            mesh.append(row)
            continue
        x,y,h,nx,ny,nz,u,v=map(float,row.split()[1:])
        p=xyz(3.59-.285,.932,-3.095)+(x*c-y*s,x*s+y*c,h)
        mesh.append("0 "+" ".join(f"{n:.5f}" for n in (*p,nx*c-ny*s,nx*s+ny*c,nz,u,v)))


def chapel():
    mesh = []
    portal_lintel(mesh)
    street_sign(mesh)
    # The window is a segmental arch with slender vertical mullions only.
    def head(t):
        return 2.40+.25*math.sqrt(max(0,1-t*t))
    for j in range(32):
        a,b = (j-16)/16,(j-15)/16
        ha,hb = head(a),head(b)
        x,xx = a*1.04,b*1.04
        quad(mesh,"reflex",[(x,.031,0),(xx,.031,0),(xx,.031,hb),(x,.031,ha)],
             j/32,(j+1)/32,0,hb/2.65)
        ribbon(mesh,"cirera",[(x,ha),(xx,hb),(b*1.15,hb+.111),(a*1.15,ha+.111)],
               .139,.004,j/32,(j+1)/32)
        # A fine glazing bead and a projecting outer moulding.
        ribbon(mesh,"cirera",[(x,ha),(xx,hb),(b*1.064,hb+.027),(a*1.064,ha+.027)],
               .164,.133,j/32,(j+1)/32)
        ribbon(mesh,"cirera",[(a*1.119,ha+.086),(b*1.119,hb+.086),
               (b*1.15,hb+.111),(a*1.15,ha+.111)],.161,.136,j/32,(j+1)/32)
    for s in (-1,1):
        block(mesh,"cirera",s*1.094,.068,1.25,.112,.14,2.50)
        for x in (1.05,1.135):
            block(mesh,"cirera",s*x,.145,1.215,.024,.038,2.43)
        block(mesh,IRON,s*.464,.055,1.302,.083,.061,2.605)
        block(mesh,ZINC,s*.464-.028,.088,1.306,.008,.01,2.58)
        block(mesh,"forja_porxo",s*1.051,.109,.466,.034,.146,.891)
        for z in (.09,.864):
            block(mesh,IRON,s*1.053,.145,z,.097,.127,.053)
    block(mesh,"rajola",0,.089,-.033,2.31,.221,.044)
    for i in range(11):
        block(mesh,"dovella_clara" if i%3==0 else "dovella",(i-5)*.212,.105,-.003,.208,.228,.027)
    for h in (.06,.878):
        block(mesh,"forja_porxo",0,.159,h,2.1,.035,.031)
    for k in range(-8,9):
        x=k*.126
        block(mesh,"forja_porxo",x,.159,.47,.016,.02,.87)
        for z in (.265,.841):
            block(mesh,"forja_porxo",x,.159,z,.037,.036,.024)
        for h,w,d in ((.189,.062,.073),(.783,.023,.052)):
            line(mesh,[(x+dx,.159,h+dz) for dx,dz in ((0,-d),(w,0),(0,d),(-w,0),(0,-d))],.007,"forja_porxo")
    block(mesh,"forja_porxo",0,.159,.904,2.161,.056,.031)
    line(mesh,[(1.49,.117,3.36),(1.54,.18,3.20),(1.54,.18,1.93)],.046,ZINC)
    for h in (2.12,3.12):
        block(mesh,IRON,1.54,.145,h,.112,.182,.032)
    for k in range(3):
        line(mesh,[(1.62+k*.041,.12,3.57),(1.72+k*.032,.14,2.8),
                   (1.66+k*.024,.165,1.15),(1.72,.15,.01+k*.044),(1.803,.13,-.14+k*.04),
                   (1.805,-.54,-.27+k*.039),(2.23,-1.73,-.346+k*.039)],.014)
    save("finestral_porxo",mesh,"metal")
    mesh = []
    for j in range(39):
        def arc(t, outer):
            a = (t/39-.5)*1.003
            r = 3.13 + .266*outer
            return r*math.sin(a), r*math.cos(a)-2.74
        a,b = j+.063,j+.937
        ribbon(mesh,"dovella_clara" if j%5 in (0,3) else "dovella",
               [arc(a,0),arc(b,0),arc(b,1),arc(a,1)],.067+(j%3)*.004,-.01)
    save("arc_descarrega",mesh)
    mesh = []
    for j in range(69):
        block(mesh, "dovella" if j%4 else "dovella_clara", (j-34)*.065, .043,
              .067, .060, .301, .134)
    save("cornisa_porxo",mesh)


def stairs():
    mesh = []
    # Twisted flat bars between the two rails. The projection of their width
    # changes along Z as the square section rotates about the vertical.
    for x0,x1,z0,z1 in ((0,1.92,0,1.44),(1.92,2.44,1.44,1.44),
                        (2.44,4.36,1.44,2.88),(4.36,5.08,2.88,2.88)):
        for h in (.171,.953):
            line(mesh,[(x0,0,z0+h),(x1,0,z1+h)],.022)
        block(mesh,IRON,x0,0,z0+.44,.039,.037,1.071)
        n = round((x1-x0)/.096)
        for k in range(1,n):
            x = x0+(x1-x0)*k/n
            z = z0+(z1-z0)*k/n
            def point(i,s):
                a = i*math.pi/4
                return x+s*.016*math.cos(a),s*.016*math.sin(a),z+.168+i*.049
            for i in range(16):
                for sign in (-1,1):
                    quad(mesh,IRON,[point(i,-sign),point(i,sign),point(i+1,sign),point(i+1,-sign)])
    block(mesh,IRON,5.08,0,3.32,.036,.036,1.06)
    save("barana_escala",mesh,"metal")
    mesh = []
    block(mesh,IRON,0,0,.60,1.27,.048,1.2)
    for x in (-.307,.307):
        block(mesh,"persiana_fosca",x,.021,.60,.603,.037,1.154)
        for z in (.154,1.037):
            block(mesh,ZINC,x*1.94,.04,z,.028,.027,.083)
        block(mesh,IRON,x*.14,.053,.59,.017,.041,.092)
        for i in range(6):
            block(mesh,IRON,x,.043,1.108-i*.026,.43,.01,.011)
    save("armari_escala",mesh,"metal")
    mesh = []
    line(mesh,[(-.437,.067,3.44),(-.437,.079,2.42)],.046,ZINC)
    for h in (2.52,3.23):
        block(mesh,IRON,-.437,.065,h,.10,.13,.027)
    line(mesh,[(-.46,.11,2.51),(-.46,.112,2.02),(-.22,.101,2.143),
               (.16,.09,2.154),(.513,.092,2.107),(.603,.088,2.01),
               (.641,.092,1.34),(.60,.071,.11),(.516,.086,-.108),(.428,.085,-.18)],.012)
    for k in range(3):
        line(mesh,[(-.41+(.109+.013*k)*math.cos(i*math.pi/10),.121+.012*k,
                    2.118+.183*math.sin(i*math.pi/10)) for i in range(21)],.014)
    block(mesh,IRON,0,.027,.948,.755,.074,1.905)
    for k in range(8):
        block(mesh,"buit",(k-3.5)*.09,.054,.959,.085,.041,1.853)
    block(mesh,ZINC,.292,.096,.96,.092,.04,.021)
    block(mesh,"marc",0,.044,1.965,.857,.16,.069)
    save("porta_capella",mesh,"metal")
    mesh = []
    block(mesh,"buit",0,.008,.662,1.02,.054,1.325)
    for x in (-.51,.51):
        block(mesh,IRON,x,.043,.66,.048,.095,1.36)
    for z in (0,1.321):
        block(mesh,IRON,0,.048,z,1.068,.092,.049)
    block(mesh,"rajola",0,.06,-.045,1.111,.165,.053)
    for j in range(1,28):
        z=j*.084
        a,b = max(0,z-1.32),min(z,1.02)
        for s in (-1,1):
            line(mesh,[(s*(a-.51),.064,z-a),(s*(b-.51),.064,z-b)],.0058)
    save("malla_finestra",mesh,"metal")


def marker():
    mesh = []
    # A single local atlas for the visitor map, folded steel, traffic disc,
    # exception panel and ceramic lettering. V increases upwards in the SMD.
    plaque = Image.new("RGB",(512,512),(238,232,210))
    draw = ImageDraw.Draw(plaque)
    ink=(32,55,93)
    red=(114,56,33)
    def label(x,y,text,size,color=ink,anchor="mm"):
        draw.text((x,y),text,font=ImageFont.load_default(size=size),fill=color,anchor=anchor)
    draw.rectangle((7,13,248,255),outline=red,width=4)
    label(128,39,"Portal de",32,red)
    label(128,77,"Santa Oliva",35,red)
    draw.line((27,103,230,103),red,2)
    draw.line([(64,192),(64,119),(189,119),(189,192),(168,192),(168,162),
               (84,162),(84,192),(64,192)],red,4)
    draw.arc((100,126,150,146),180,360,red,3)
    for x in range(100,151,8):
        draw.line((x,136,x,155),red,2)
    draw.line((100,155,150,155),red,2)
    label(128,226,"OLESA DE MONTSERRAT",18,red)
    draw.rectangle((257,0,511,258),fill=(191,192,181))
    draw.ellipse((263,7,505,249),fill=(247,247,240))
    draw.ellipse((271,15,497,241),fill=(22,73,170))
    draw.polygon([(296,128),(369,56),(393,81),(361,112),(469,112),
                  (469,144),(361,144),(393,175),(369,200)],fill=(246,246,236))
    for rect in ((265,276,503,488),(270,281,498,483),(9,419,247,498)):
        draw.rectangle(rect,outline=ink,width=3)
    label(384,324,"CARRER",33)
    label(384,383,"DE",26)
    label(384,440,"SANTA OLIVA",30)
    label(128,462,"EXCEPTE RESIDENTS",21)
    rng=np.random.default_rng(625)
    rust = np.asarray(plaque).copy()
    d=noise(rng,13)*10+noise(rng,50)*6+rng.normal(0,5,(256,256))
    rust[264:410,:256] = np.clip([124,74,45]+d[:146,:,None],0,255)
    plaque=Image.fromarray(rust)
    texture("retol_porxo",plaque,True,"metal")
    edge=[(-.159,.006),(0,.148),(.159,.006),(0,-.105)]
    for i,(a,b) in enumerate(zip(edge,edge[1:]+edge[:1])):
        quad(mesh,"retol_porxo",[(*a,-.06),(*b,-.06),(*b,1.784),(*a,1.784)],
             .023,.467,.22,.464)
        if i<2:
            ax,ay=a
            bx,by=b
            def at(t,z):
                return (ax+t*(bx-ax),ay+t*(by-ay)+.004,z)
            quad(mesh,"retol_porxo",[at(.045,1.242),at(.956,1.242),at(.956,1.62),at(.045,1.62)],
                 .012,.487,.503,.981)
        triangle("retol_porxo",[xyz(0,0,1.82),xyz(a[0],-a[1],1.784),xyz(b[0],-b[1],1.784)],
                 ((.28,.33),(.03,.24),(.48,.43)),mesh)
    save("fita_porxo",mesh,"metal")


def furniture():
    marker()
    mesh = []
    for k in range(20):
        def at(i,r,z):
            a=i*math.tau/20
            return r*math.sin(a),r*math.cos(a),z
        for r,z,rr,zz,mat in ((.179,.07,.224,.505,ZINC),(.225,.504,.227,.52,"marc"),
                              (.227,.52,.196,.521,ZINC),(.196,.521,.195,.474,IRON)):
            quad(mesh,mat,[at(k,r,z),at(k+1,r,z),at(k+1,rr,zz),at(k,rr,zz)])
        triangle("buit",[xyz(x,-o,z) for x,o,z in ((0,0,.48),at(k,.197,.48),at(k+1,.197,.48))],
                 [(0,0),(1,0),(1,1)],mesh)
        if k%5==0:
            x,y,z = at(k,.144,.03)
            block(mesh,IRON,x,y,z,.037,.036,.149)
    rng = random.Random(1839)
    for i in range(14):
        cards(mesh,xyz(rng.uniform(-.135,.135),rng.uniform(-.135,.135),rng.uniform(.537,.608)),
              .104,.092,"heura",rng)
    save("test_porxo",mesh,"metal")
    mesh = []
    block(mesh,"buit",0,0,-.017,.451,.451,.043)
    for k in range(-6,7):
        block(mesh,"persiana_fosca",k*.034,0,.006,.014,.438,.012)
        block(mesh,"persiana_fosca",0,k*.034,.005,.439,.017,.01)
    save("registre",mesh,"metal")



def street():
    mesh = []
    rng = random.Random("placeta")
    branch(xyz(0,0,-.17),xyz(.015,0,1.44),2.72,1.69,mesh,"escorca")
    for j in range(11):
        a=j*2.4
        p = xyz(math.cos(a),math.sin(a),rng.uniform(1.73,2.18))
        p[:2] *= rng.uniform(.26,.65)
        branch(xyz(.015,0,rng.uniform(.86,1.42)),p,1.17,.41,mesh,"escorca")
        for i in range(4):
            q=p+xyz(rng.uniform(-.22,.22),rng.uniform(-.22,.22),rng.uniform(-.12,.34))
            cards(mesh,q,.323,.334,rng.choice(("capcada","plata","capcada")),rng,3)
    for x in (-.157,.157):
        block(mesh,"cirera",x,0,.54,.04,.046,1.268)
    block(mesh,IRON,0,0,1.13,.345,.056,.034)
    save("arbrat_placeta",mesh,"wood")
    mesh = []
    branch(xyz(0,0,-.26),xyz(0,0,5.63),2.49,1.76,mesh,ZINC)
    line(mesh,[(0,0,5.61),(.12,0,5.82),(.593,0,5.93)],.04,ZINC)
    block(mesh,ZINC,.74,0,5.93,.67,.294,.10)
    block(mesh,"prop_diffuser",.745,0,5.863,.55,.239,.05)
    block(mesh,IRON,0,0,.021,.247,.244,.045)
    save("fanal_placeta",mesh,"metal")
    mesh = []
    for z in (.05,.102):
        block(mesh,ZINC,0,.032,z,.315,.056,.022)
    block(mesh,ZINC,0,.01,0,.12,.064,.188)
    block(mesh,"prop_diffuser",0,.088,-.134,.099,.098,.172)
    for s in (-1,1):
        block(mesh,IRON,.062*s,.106,-.128,.01,.111,.197)
    block(mesh,ZINC,0,.10,-.228,.142,.118,.023)
    save("aplic_porxo",mesh,"metal")
    # Weathering painted with low-opacity mineral stains, flaking lime and
    # a few broken strokes, independently of any photographic pixels.
    rng = np.random.default_rng(1548)
    y,x = np.indices((256,256))
    mask = (y-150)/107 + .24*noise(rng,5)+.086*noise(rng,30)
    patches = noise(rng,12)+noise(rng,95)*.37
    alpha = np.clip(mask*160 + (patches>1.45)*45,0,168)
    alpha *= np.clip((255-y)*.3,0,1)*np.clip(y*.05,0,1)
    rgb = [89,79,64]+(noise(rng,15)*24+noise(rng,120)*21)[:,:,None]
    rgba = Image.fromarray(np.uint8(np.clip(np.dstack((rgb,alpha)),0,255)))
    pen = ImageDraw.Draw(rgba)
    for i in range(3):
        x,y = rng.integers(16,190),rng.integers(127,210)
        ink = [(59,61,57,118),(78,78,95,96),(76,111,101,110)][i]
        pen.line([(int(x+v*2),int(y+rng.integers(-11,11)+v*.2)) for v in range(19)],ink,1)
        pen.arc((x-2,y-14,x+35,y+9),25,293,ink,1)
    (DIR/"humitat.vtf").write_bytes(vtf(rgba))
    (DIR/"humitat.vmt").write_text(
        'VertexLitGeneric\n{\n "$basetexture" "santa_oliva/humitat"\n "$translucent" "1"\n}\n',encoding="ascii")
    mesh = []
    quad(mesh,"humitat",[(-1.65,0,0),(1.65,0,0),(1.65,0,3.2),(-1.65,0,3.2)])
    save("peu_paret",mesh)


if __name__ == "__main__":
    finishes()
    chapel()
    stairs()
    furniture()
    street()
    compile_models(names=MODELS)
