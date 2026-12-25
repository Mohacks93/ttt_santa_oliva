"""Pasamanos, celosía de la pérgola y pavimentos del acceso a Vallès."""
import numpy as np
from PIL import Image
from generate_map import ROOT, Survey, direction, xy_add
from make_streets import MODELS, save, block
from make_porxo import line, ZINC, IRON
from make_scans import asset, material
from make_trees import compile_models


def finishes():
    rng = np.random.default_rng(763)
    def noise(h, w):
        values = Image.fromarray(rng.normal(size=(h,w)).astype(np.float32))
        return np.asarray(values.resize((512,512), Image.Resampling.BICUBIC))
    sand = noise(512,512)*10 + noise(120,120)*4 + noise(14,14)*3
    wear = np.clip(noise(48,48)*.09 + noise(6,6)*.07 + noise(512,512)*.14,.0,.76)
    road = np.array([161,86,73]) + sand[:,:,None] + wear[:,:,None]*[-38,32,41]
    # Coarse, shaded compost underneath the olive, using the existing soil normal.
    mulch = noise(512,512)*12 + noise(170,170)*13 + noise(31,31)*7 + noise(8,8)*6
    asset("terra_jardi",np.array([83,64,43])+mulch[:,:,None])
    material("terra_jardi","terra_jardi","dirt","sorra_n")
    asset("carril",road)
    material("carril","carril","concrete","asfalt_n")
    asset("ratlla",np.array([208,206,190])+sand[:,:,None]-wear[:,:,None]*108)
    material("ratlla","ratlla","concrete")
    grain = noise(480,4)*10 + noise(194,8)*12 + noise(8,5)*4
    asset("lama",np.array([142,115,89])+grain[:,:,None])
    material("lama","lama","wood",prop=True)
    material("lama_fosca","lama","wood",prop=True,extra=' "$color2" "[.78 .78 .75]"\n')


def paving_and_pier():
    """Metric courses with offset joints, aggregate and eroded arrises."""
    rng=np.random.default_rng(77403)
    for name,color,cols,rows,n in (
        ("llamborda",[105,106,108],10,8,512),
        ("franja",[191,185,170],10,8,512),
        ("vorera",[159,100,81],10,8,512),
        ("maons",[171,108,79],9,32,1024),
        ("paredat",[166,139,112],8,32,1024)):
        def texture(k):
            a=Image.fromarray(rng.normal(size=(k,k)).astype(np.float32))
            return np.asarray(a.resize((n,n),Image.Resampling.BICUBIC))
        y,x=np.indices((n,n),dtype=np.float32)
        grit=texture(n)
        chalk=texture(37)
        arris=texture(n//5)
        coarse=texture(7)
        mixed=name=="paredat"
        wall=n==1024
        warp=2.3 if mixed else .56 if wall else .25
        u=x+texture(32)*warp + arris*warp*.32
        v=y+texture(31)*warp + texture(n//6)*warp*.42
        rgb=np.empty((n,n,3),dtype=np.float32)
        depth=np.zeros((n,n),dtype=np.float32)
        row=0
        while row<rows:
            stone=mixed and row%8 in (0,3)
            h=3 if stone else 1
            r=(v-row*n/rows)%n
            mask=r<h*n/rows
            count=int(rng.integers(6,9)) if stone else cols
            width=n/count
            phase=rng.uniform(0,width) if stone else (row%2)*width*.5
            z=(u[mask]+phase)%n
            cuts=np.linspace(0,n,count+1)
            if stone:
                cuts[1:-1]+=rng.uniform(-28,28,count-1)
            idx=np.searchsorted(cuts,z,side="right").clip(1,count)-1
            l,rgt=cuts[idx],cuts[idx+1]
            dx=np.minimum(z-l,rgt-z)
            dy=np.minimum(r[mask],h*n/rows-r[mask])
            d=np.minimum(dx,dy)
            if stone:
                d-=np.maximum(0,12.-np.hypot(dx,dy))*.73
            d+=grit[mask]*.38+arris[mask]*(1.85 if stone else .44)
            tone=color if not mixed or stone else [166,104,75]
            base=tone+rng.normal(0,14 if stone else 8,(count,1))+rng.normal(0,4,(count,3))
            joint=np.clip((d-(2.1 if wall else .54))/(2.2 if wall else .98),0,1)
            dark=[138,122,103] if wall else [68,63,59]
            rgb[mask]=dark+(base[idx]-dark)*joint[:,None]
            depth[mask]=np.clip(d/(6.1 if wall else 2.4),0,1)
            row+=h
        if wall:
            lime=np.clip(coarse*.12+chalk*.11+.16,0,.7)[:,:,None]
            rgb=rgb*(1-lime)+[201,178,151]*lime
        rgb+=(grit*9.3+chalk*4.8+coarse*4.1+arris*5.2)[:,:,None]
        rgb+=(np.roll(depth,1,0)-np.roll(depth,-1,0))[:,:,None]*-16
        asset(name,rgb)
        if wall:
            height=depth*2.35+grit*.093+arris*.34+chalk*.38
            normal=np.stack([np.roll(height,1,1)-np.roll(height,-1,1),
                             np.roll(height,-1,0)-np.roll(height,1,0),np.full_like(height,2.4)],axis=2)
            normal=normal/np.linalg.norm(normal,axis=2,keepdims=True)
            asset(name+"_n",127.5*(1+normal),normal=True)
        material(name,name,"brick" if wall else "concrete",name+"_n" if wall else None)


def lattice():
    # Clipped rectangular slats rotate through 90 degrees on the adjacent panel.
    mesh = []
    for i in range(10):
        p = -.54+i*.12
        block(mesh,"lama_fosca" if i%4==0 else "lama",0,p,.046,1.188,.086,.084)
    for x in (-.53,.53):
        block(mesh,ZINC,x,0,-.021,.048,1.19,.052)
        for out in (-.56,.56):
            block(mesh,IRON,x,out,-.054,.031,.034,.02)
    save("gelosia_pergola",mesh,"wood")


def handrails():
    s = Survey(ROOT/"geodatos")
    for side,sign in (("west",1),("east",-1)):
        m = []
        steps = s.surface.profiles["stair_"+side][:4]
        origin = steps[3][0]
        offset = direction(s.pixel((0,0)),s.pixel((1,0)))
        nodes = []
        for j,(p,low,high,_) in enumerate(reversed(steps)):
            x,y = xy_add(p,offset,sign*.385)
            z = (high if side=="west" else low)-3.68
            nodes.append((x-origin[0],origin[1]-y,z+.985))
        for a,b in zip(nodes,nodes[1:]):
            line(m,[a,b],.025,ZINC)
            for u in ((.05,.51,.95) if a[2]!=b[2] else (.5,)):
                x,y,z = [v+(w-v)*u for v,w in zip(a,b)]
                line(m,[(x,y,z),(x,y,z-1.08)],.019,ZINC)
                line(m,[(x,y,z-.19),(x-sign*.19,y,z-.19)],.016,ZINC)
        for idx,dirn in ((0,1),(-1,-1)):
            x,y,z = nodes[idx]
            line(m,[(x,y,z),(x,y+dirn*.24,z),(x,y+dirn*.31,z-.065),
                    (x,y+dirn*.31,z-.195),(x,y+dirn*.25,z-.25),
                    (x-sign*.21,y+dirn*.25,z-.25)],.025,ZINC)
        save("passama_"+side,m,"metal")


def streetlight():
    m = []
    block(m,ZINC,0,0,2.035,.112,.112,4.27)
    block(m,IRON,0,0,.142,.162,.162,.335)
    block(m,ZINC,0,.42,4.15,.135,.95,.093)
    block(m,IRON,0,.798,4.13,.335,.594,.10)
    block(m,"prop_diffuser",0,.80,4.075,.279,.522,.029)
    save("fanal_nord",m,"metal")


if __name__=="__main__":
    finishes()
    paving_and_pier()
    lattice()
    handrails()
    streetlight()
    compile_models(names=MODELS)
