"""Generate original textures and street fittings for the two junctions."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from make_scans import asset, material
from make_streets import xyz, block, save, MODELS
from make_porxo import line, quad, IRON, ZINC
from make_trees import triangle, compile_models


def surfaces():
    rng=np.random.default_rng(18085)
    def noise(n,k):
        # Periodic interpolation. Wrap the last two samples into the opposite edge.
        a=rng.standard_normal((k,k)).astype(np.float32)
        if k==n:
            return a
        a=Image.fromarray(np.pad(a,2,mode="wrap"))
        return np.asarray(a.resize((n,n),Image.Resampling.BICUBIC,box=(2,2,k+2,k+2)))
    def ground(name,color,data,bump="ciment_n"):
        asset(name,np.array(color)+data[:,:,None])
        material(name,name,"concrete",bump)

    # Mineral aggregate seen under the map's warm sunlight. Fine basalt
    # and pale quartz share a height field, including under worn markings.
    n=2048
    chips=noise(n,890)
    hilite=np.clip((np.abs(chips)-1.21)*1.6,0,1)*np.sign(chips)
    binder=noise(n,138)*2.9+noise(n,36)*2.8+noise(n,5)*3.1
    texture=noise(n,n)*10+chips*9+hilite*23+binder
    # Small porous pits and isolated chips reduce the appearance of sand.
    pits=np.clip((-noise(n,570)-1.45)*1.8,0,1)
    texture-=pits*30
    ground("asfalt_garraf",(97,101,106),texture,"granulat_n")
    n=1024
    def down(a):
        return a.reshape(n,2,n,2).mean((1,3))
    height=down(chips*.4+np.abs(hilite)*.71-pits*1.1)
    nx=(np.roll(height,1,1)-np.roll(height,-1,1))*.29
    ny=(np.roll(height,-1,0)-np.roll(height,1,0))*.29
    normal=np.dstack((nx,ny,np.ones_like(ny)))
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    asset("granulat_n",(normal+1)*127.5,normal=True)
    # A muted iron-oxide coating. Expose aggregate in tiny scattered voids
    # and vary opacity slowly, without using uniform noise on the paint.
    wear=noise(n,10)*.4+noise(n,59)*.33+noise(n,419)*.76+noise(n,n)*.93
    abrasion=np.clip((wear-1.42)*.68,0,.96)[:,:,None]
    oxide=np.array([133,67,62])+(down(texture)*.7+noise(n,7)*2.7)[:,:,None]
    under=np.array([97,101,106])+down(texture)[:,:,None]
    asset("pas_roig",oxide*(1-abrasion)+under*abrasion)
    material("pas_roig","pas_roig","concrete","granulat_n")
    y,x=np.indices((n,n))
    # Scored concrete at the entrance. Tool grooves remain visible close up.
    t=noise(n,n)*11+noise(n,389)*6+noise(n,42)*3.8+noise(n,6)*4
    t-=((y%10==0)*10 + (y%512<2)*37 + (x%512<2)*27)
    ground("formigo",(156,146,134),t)
    n=512
    y,x=np.indices((n,n))
    t=noise(n,n)*15+noise(n,220)*9+noise(n,13)*4+noise(n,4)*2
    for name,color,w,h,offset in [
            ("panot",(146,144,139),16,16,0),("panot_sud",(150,128,117),64,64,0),
            ("llamborda_nord",(141,141,139),64,32,32),("vorada",(164,161,153),256,512,0)]:
        xi=(x+(y//h%2)*offset)%n
        tx,ty=xi%w,y%h
        mortar=(tx==0)|(ty==0)
        highlight=(tx==1)|(ty==1)
        pavers=rng.normal(0,5.6,(n//h,n//w))[y//h,xi//w]
        cut=(tx==w-1)|(ty==h-1)
        if name=="panot":
            cut=((x%64==63)|(y%64==63))
        if name=="vorada":
            mortar=tx<2
            highlight=tx==2
        ground(name,color,.76*t+pavers-42*mortar+13*highlight-17*cut)
    material("vorada_plana","vorada","concrete","ciment_n")
    # White paint darkens at pinholes where the road surface shows through.
    abrasion=np.clip((noise(n,229)*.8+noise(n,10)*.3+noise(n,n)-1.56)*.67,0,1)
    ground("ratlla",(193,192,185),t*.52-abrasion*80,"granulat_n")


def walker(draw,cx,cy,scale,colour):
    def xy(x,y):
        return round(cx+x*scale),round(cy+y*scale)
    draw.ellipse([xy(-5,-39),xy(7,-27)],fill=colour)
    for points,width in [([(-18,1),(-9,-16),(0,-20),(9,-9),(19,-4)],5),
                         ([(0,-21),(-5,4)],11),
                         ([(-5,3),(-10,16),(-20,27)],7),
                         ([(-5,3),(7,12),(11,28)],7)]:
        draw.line([xy(x,y) for x,y in points],fill=colour,width=round(width*scale),joint="curve")


def sign():
    image=Image.new("RGB",(512,512),(221,225,222))
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((12,12,499,499),28,fill=(24,77,143))
    d.polygon([(255,46),(475,431),(36,431)],fill=(236,235,222))
    walker(d,265,299,2.95,(32,35,37))
    for k in range(5):
        d.polygon([(95+67*k,392),(132+67*k,392),(124+70*k,417),(81+70*k,417)],fill=(37,38,34))
    asset("senyal_pas",np.array(image))
    material("senyal_pas","senyal_pas","metal",prop=True)
    mesh=[]
    line(mesh,[(0,0,-.17),(0,0,2.61)],.034,ZINC)
    block(mesh,ZINC,0,.052,2.345,.609,.026,.609)
    for h in (2.16,2.51):
        block(mesh,IRON,0,-.009,h,.086,.092,.032)
        block(mesh,ZINC,0,.032,h,.41,.026,.025)
    quad(mesh,"senyal_pas",[(-.30,.068,2.045),(.30,.068,2.045),(.30,.068,2.645),(-.30,.068,2.645)])
    save("pas_blau",mesh,"metal")

    # Narrow line segments follow the road grade as one piece.
    material("pintura_pas","ratlla","concrete",prop=True)
    mesh=[]
    for coords,w in [([(-.17,-.01),(-.11,.134),(.036,.202),(.101,.09),(.205,.023)],.044),
                     ([(.036,.199),(-.031,-.032)],.103),
                     ([(-.031,-.028),(-.091,-.15),(-.191,-.286)],.065),
                     ([(-.031,-.028),(.095,-.125),(.116,-.285)],.064)]:
        for (x,y),(xx,yy) in zip(coords,coords[1:]):
            a=math.atan2(yy-y,xx-x)
            dx,dy=-math.sin(a)*w/2,math.cos(a)*w/2
            quad(mesh,"pintura_pas",[(u,-v,.002) for u,v in
                 ((x-dx,y-dy),(xx-dx,yy-dy),(xx+dx,yy+dy),(x+dx,y+dy))])
    for i in range(14):
        a,b=[j*math.tau/14 for j in (i,i+1)]
        triangle("pintura_pas",[xyz(.062,.295,0)]+[xyz(.062+.066*math.cos(t),.295+.066*math.sin(t),0)
                 for t in (a,b)],[(0,0),(1,0),(1,1)],mesh)
    save("pas_vianants",mesh)


def hardware():
    mesh=[]
    block(mesh,IRON,0,0,-.034,.87,.348,.04)
    for i in range(21):
        block(mesh,ZINC,(i-10)*.039,0,-.01,.018,.305,.026)
    for side in (-1,1):
        block(mesh,IRON,.416*side,0,-.01,.034,.343,.031)
        block(mesh,IRON,0,.161*side,-.01,.848,.023,.031)
    block(mesh,IRON,0,0,-.011,.84,.025,.03)
    save("embornal_garraf",mesh,"metal")
    mesh=[]
    for x in (-.803,.803):
        block(mesh,IRON,x,0,.55,.067,.067,1.52)
        block(mesh,ZINC,x,0,1.321,.074,.074,.028)
    for i in range(11):
        z=.126+i*.11
        block(mesh,"prop_wood_dark",0,.055,z,1.71,.042,.093)
        for x in (-.805,.805):
            block(mesh,ZINC,x,.079,z,.014,.006,.014)
    save("pantalla_garraf",mesh,"wood")


def street_objects():
    mesh=[]
    block(mesh,IRON,0,-.015,1.04,1.49,.114,2.1)
    for sign in (-1,1):
        block(mesh,ZINC,sign*.705,.067,1.04,.074,.10,2.11)
        block(mesh,"persiana_fosca",sign*.336,.061,1,.662,.044,2.03)
        for h in (.28,1.75):
            # Two banks of pressed metal louvres per door leaf.
            for j in range(7):
                block(mesh,IRON,sign*.349,.085,h+.029*j,.494,.015,.013)
        for h in (.23,1.02,1.87):
            block(mesh,ZINC,sign*.665,.099,h,.023,.042,.084)
        block(mesh,IRON,sign*.336,.092,.096,.655,.015,.077)
    block(mesh,ZINC,0,.063,2.057,1.49,.101,.076)
    block(mesh,IRON,0,.1,2.114,1.56,.16,.04)
    block(mesh,IRON,.075,.102,1.04,.044,.045,.147)
    block(mesh,ZINC,.122,.138,1.074,.136,.038,.025)
    block(mesh,"granit_sw",0,.125,.01,1.53,.29,.085)
    save("porta_serveis",mesh,"metal")

    # The parking pictogram uses a drawn letter, independent of system fonts.
    image=Image.new("RGB",(256,256),(236,234,222))
    d=ImageDraw.Draw(image)
    blue=(22,73,137)
    d.rounded_rectangle((7,7,248,248),12,fill=blue)
    d.rectangle((76,41,108,214),fill="white")
    d.rounded_rectangle((76,41,191,147),46,fill="white")
    d.rectangle((76,41,143,147),fill="white")
    d.rounded_rectangle((91,69,159,119),22,fill=blue)
    d.rectangle((90,69,129,119),fill=blue)
    d.rectangle((76,41,108,214),fill="white")
    asset("senyal_p",np.array(image))
    material("senyal_p","senyal_p","metal",prop=True)
    mesh=[]
    line(mesh,[(0,0,-.15),(0,0,2.61)],.034,ZINC)
    block(mesh,ZINC,0,.052,2.345,.609,.026,.609)
    for h in (2.16,2.51):
        block(mesh,IRON,0,-.009,h,.086,.092,.032)
        block(mesh,ZINC,0,.032,h,.41,.026,.025)
    quad(mesh,"senyal_p",[(-.30,.068,2.045),(.30,.068,2.045),(.30,.068,2.645),(-.30,.068,2.645)])
    save("placa_parking",mesh,"metal")


def palm():
    mesh=[]
    rng=random.Random(9217)
    for k,color in enumerate([(77,101,43),(105,123,53),(54,77,41)]):
        n=128
        y,x=np.indices((n,n))
        vein=10*np.sin(x*.31)+14*(abs(x-64)<2)+12*np.sin(x*.71)-y*.15
        name="fulla_ventall_"+str(k)
        asset(name,np.array(color)+vein[:,:,None])
        material(name,name,"wood",prop=True,extra=' "$nocull" "1"\n')
    for j in range(3):
        base=(rng.uniform(-.26,.26),rng.uniform(-.24,.24),-.48)
        crown=(base[0]*1.3,base[1]*1.3,.19+j*.28)
        line(mesh,[base,crown],.092,"tree_bark")
        for i in range(19):
            a=2.4*i+j
            theta=1.36-i*.078
            r=rng.uniform(.36,.63)
            d=np.array([math.cos(a),math.sin(a),0])
            axis=d*math.cos(theta)+np.array([0,0,math.sin(theta)])
            w=np.array([-d[1],d[0],0])
            core=np.array(crown)+axis*r
            line(mesh,[crown,core],.012,"fulla_ventall_0")
            for n in range(19):
                angle=(n-9)*.113
                f=axis*math.cos(angle)+w*math.sin(angle)
                tip=core+f*rng.uniform(.42,.56)-np.array([0,0,.094])
                mid=core+f*.285
                mat="fulla_ventall_"+str(rng.randrange(3))
                for sign in (-1,1):
                    edge=mid+w*.021*sign-np.array([0,0,.009])
                    triangle(mat,[xyz(*v) for v in (core,edge,mid)],[(.5,0),(.5+.5*sign,.6),(.5,.6)],mesh)
                    triangle(mat,[xyz(*v) for v in (mid,edge,tip)],[(.5,.6),(.5+.5*sign,.6),(.5,1)],mesh)
    save("margallo_nord",mesh,"wood")


if __name__=="__main__":
    surfaces()
    sign()
    hardware()
    palm()
    street_objects()
    compile_models(names=MODELS)
