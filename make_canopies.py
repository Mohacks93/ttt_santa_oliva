"""Branched park trees and swept sprays. No whole-tree billboards."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from make_scans import packed, material, DIR
from make_streets import xyz, SU, save, MODELS, ROOT, crown_name, load
from make_trees import branch, triangle, compile_models, unit

UP=np.array([0.,0.,1.])


def foliage(name,base,narrow=False):
    # Generate a single twig, including petioles and folded leaves with midribs.
    rng=random.Random(name)
    img=Image.new("RGBA",(512,512),(*base,0))
    draw=ImageDraw.Draw(img)
    def leaf(x,y,a,s):
        u,v=math.cos(a)*s,math.sin(a)*s
        w=rng.uniform(.08,.14) if narrow else rng.uniform(.215,.312)
        tone=rng.uniform(.76,1.25)
        mid=[(x,y),(x+u*.48-v*.04,y+v*.48+u*.04),(x+u,y+v)]
        for side in (-1,1):
            t=tone*(.90 if side<0 else 1.08)
            pts=[(x+u*k-v*d*side*w,y+v*k+u*d*side*w)
                 for k,d in ((.1,.52),(.36,1),(.67,.78),(.85,.45))]
            draw.polygon([*mid,*reversed(pts)],tuple(int(q*t) for q in base))
        draw.line(mid,tuple(int(q*tone*1.35) for q in base),1)
    def twig(x,y,dx,dy):
        draw.line((x,y,x+dx,y+dy),(97,82,45,255),3)
        for i in range(10):
            t=(i+1)/11
            a=math.atan2(dy,dx)+(-1 if i%2 else 1)*rng.uniform(.50,1.29)
            leaf(x+dx*t,y+dy*t,a,rng.uniform(31,59)*(1.12-.32*t))
    draw.line([(256,511),(247,266),(267,52)],(86,68,35),5)
    for k in range(12):
        t=k/12
        twig(250+9*t,478-359*t,(-1 if k%2 else 1)*rng.uniform(135,191)*(1-t**3),
             -rng.uniform(85,150)*(1-t*.58))
    twig(261,149,10,-112)
    (DIR/(name+".vtf")).write_bytes(packed(img,cutout=True))
    material(name,name,"grass",prop=True,extra=' "$alphatest" "1"\n "$alphatestreference" ".49"\n "$nocull" "1"\n "$halflambert" "1"\n')


def spray(mesh,p,axis,r,tilt,mat):
    # Three rows bent in two directions, root anchored at the woody branch.
    d=unit(axis)
    lateral=unit(np.cross(d,UP))
    side=lateral*math.cos(tilt)+np.cross(d,lateral)*math.sin(tilt)
    normal=unit(np.cross(side,d))
    rows=[]
    for f in (0,.51,1.):
        ctr=p+axis*f+UP*r*(.65*f-.93*f*f)
        rows.append([ctr+side*r*k+normal*(.22*r*abs(k)) for k in (-1,0,1)])
    for i in range(2):
        for j in range(2):
            for ids in (((0,0),(0,1),(1,1)),((0,0),(1,1),(1,0))):
                triangle(mat,[rows[i+a][j+b] for a,b in ids],
                         [((j+b)/2,(i+a)/2) for a,b in ids],mesh)


def plant(name,h,w,mat,target=None):
    rng=random.Random(name+str(target))
    mesh=[]
    column=name=="pollancre"
    olive=name=="olivera_placa"
    bark="tree_bark" if name in ("platan","lledoner","olivera_placa") else "escorca"
    z0=1.05 if olive else min(2.46,h*.39)
    root=xyz(0,0,-.32)
    stem=xyz(rng.uniform(-.11,.11),.04,z0)
    size=SU*min(.205,h*.0205)
    collar=xyz(0,0,.111)
    branch(root,collar,size*1.49,size,mesh,bark)
    branch(collar,stem,size,size*.74,mesh,bark)
    for k in range(5):
        a=k*1.27
        branch(collar,xyz(.27*math.cos(a),.27*math.sin(a),-.066),size*.47,.42,mesh,bark)
    top=xyz(.06,.03,h*.91)
    branch(stem,top,size*.68,.56,mesh,bark)
    for i in range(17):
        t=(i+.3)/17
        a=i*2.399+rng.uniform(-.23,.23)
        radial=xyz(math.cos(a),math.sin(a),0)
        across=xyz(-math.sin(a),math.cos(a),0)
        joint=stem+(top-stem)*(t*(.96 if column else .79))
        radius=w*(1-.63*t**3)*rng.uniform(.46,.79)
        altitude=z0+(h-z0)*(.21+.63*t)+rng.uniform(-.24,.21)
        end=radial*radius+xyz(0,0,altitude)
        elbow=joint*.62+end*.38+across*rng.uniform(-.23,.23)
        branch(joint,elbow,size*(.47-.21*t),1.27,mesh,bark)
        branch(elbow,end,1.27,.55,mesh,bark)
        for k in (-1,0,1):
            foot=end if k==0 else .44*elbow+.56*end
            tip=end+across*k*radius*.42+xyz(0,0,rng.uniform(-.31,.33))
            branch(foot,tip,.72,.24,mesh,bark)
            for m in range(7):
                b=a+k*.72+rng.uniform(-1.92,1.92)
                length=min(1.47,w*.54)*rng.uniform(.58,1.06)
                axis=xyz(math.cos(b)*length,math.sin(b)*length,
                         length*rng.uniform(-.69 if not column else -.16,.89 if not column else 1.52))
                if m==0:
                    axis=xyz(-.22*radius*math.cos(a),-.22*radius*math.sin(a),length*.82)
                spray(mesh,tip,axis,SU*length*.49,rng.uniform(-1.43,1.43),
                      "brot_fosc" if rng.random()<.23 and not olive else mat)
    # Normalize SMD in local axes. LiDAR samples determine the top of 14 crowns.
    indices=[i for i,v in enumerate(mesh) if v.startswith("0 ")]
    scale=(target or h)*SU/max(float(mesh[i].split()[3]) for i in indices)
    for i in indices:
        x,y,z,nx,ny,nz,u,v=map(float,mesh[i].split()[1:])
        norm=unit(np.array([nx,ny,nz/scale]))
        mesh[i]="0 "+" ".join(f"{n:.5f}" for n in (x,y,z*scale,*norm,u,v))
    save(crown_name(name,target) if target else name,mesh,"wood")


def blade_material():
    # SMD V=0 maps to the bottom row. Leave a margin at both ends for mip filtering.
    y,x=np.indices((128,128),dtype=np.float32)
    t=(1-y/127)[...,None]
    root=np.array([74,77,39])
    mid=np.array([118,128,65])
    tip=np.array([152,159,93])
    rgb=(1-t)**2*root+2*t*(1-t)*mid+t*t*tip
    cross=x-63.5-1.6*np.sin(y*.043)
    grain=2*np.sin(x*.71+y*.025)+1.5*np.sin(x*1.94)
    vein=19*np.exp(-(cross/3.3)**2)-5*np.exp(-((cross+6)/3.2)**2)
    value=rgb+(grain+vein-.12*np.abs(cross))[...,None]
    image=Image.fromarray(np.uint8(np.clip(value,0,255)))
    (DIR/"brins.vtf").write_bytes(packed(image))
    for name,tint in (("herba","1.01 1.02 .95"),("jonc","1.12 .98 .86")):
        material(name,"brins","grass",prop=True,
                 extra=f' "$nocull" "1"\n "$halflambert" "1"\n "$color2" "[{tint}]"\n')


def ivy():
    # Anchors lie on the facade. The vining stems and sprays grow towards local -Y.
    mesh=[]
    rng=random.Random(7462)
    for x0,x1,height in ((-1.10,-1.34,1.21),(-.98,-.62,2.38),(-.51,-.14,2.54),
                         (-.43,-.91,2.00),(.39,.75,1.74),(.59,.22,2.30),(.95,1.34,1.50)):
        count=math.ceil(height/.22)
        phase=rng.random()*math.tau
        last=xyz(x0,-.021,-.04)
        for i in range(1,count+1):
            t=i/count
            x=x0+(x1-x0)*t+.086*math.sin(phase+t*8)
            end=xyz(x,-rng.uniform(.021,.055),height*t)
            branch(last,end,.49-.34*(t-1/count),.49-.34*t,mesh,"escorca")
            for sign in (-1,1):
                p=last+(end-last)*rng.uniform(.06,.91)
                q=p+xyz(sign*rng.uniform(.035,.145),-rng.uniform(.026,.087),.043)
                branch(p,q,.17,.092,mesh,"escorca")
                # Curve the leaf clusters away from the support and back down.
                for layer in (0,1):
                    dx=sign*rng.uniform(.12,.34)
                    dz=rng.uniform(.16,.39) if layer==0 and t<.9 else rng.uniform(-.35,-.10)
                    if q[2]/SU+dz<.12:
                        dz=abs(dz)
                    axis=xyz(dx,-rng.uniform(.012,.091),dz)
                    side=unit(np.cross(axis,(0,-1,0)))
                    width=SU*rng.uniform(.115,.224)
                    rows=[]
                    for f in (0,.5,1.):
                        centre=q+axis*f+xyz(0,-.043*math.sin(f*math.pi),-.045*f*f)
                        rows.append([centre+side*k*width+xyz(0,.034*abs(k),0)
                                     for k in (-1,0,1)])
                    mat=rng.choice(("brot_fosc","brot_fosc","brot_parc"))
                    for a in range(2):
                        for b in range(2):
                            for corners in (((0,0),(0,1),(1,1)),((0,0),(1,1),(1,0))):
                                triangle(mat,[rows[a+u][b+v] for u,v in corners],
                                         [((b+v)/2,(a+u)/2) for u,v in corners],mesh)
            last=end
    save("heura_paret",mesh,"wood")


def undergrowth():
    rng=random.Random(517)
    ivy()
    for name in ("matoll","canyissar"):
        mesh=[]
        for i in range(44):
            if name=="canyissar":
                p=xyz(rng.uniform(-1.45,1.45),rng.uniform(-.64,.64),-.51)
                q=p+xyz(rng.uniform(-.44,.44),rng.uniform(-.44,.44),rng.uniform(2.4,4.35))
                branch(p,q,.91,.39,mesh,"canya")
                for k in range(7):
                    a=i+k*2.39
                    foot=q-UP*SU*.21*k
                    side=xyz(math.cos(a),math.sin(a),0)
                    width=xyz(-math.sin(a),math.cos(a),0)*.032
                    arch=foot+side*.29+UP*SU*.24
                    tip=foot+side*.65+UP*SU*rng.uniform(-.28,.21)
                    triangle("jonc",(foot,arch-width,arch+width),((.5,.04),(.04,.55),(.96,.55)),mesh)
                    triangle("jonc",(arch-width,tip,arch+width),((.04,.55),(.5,.96),(.96,.55)),mesh)
            else:
                p=xyz(rng.uniform(-.75,.75),rng.uniform(-.51,.51),-.17)
                q=p+xyz(rng.uniform(-.42,.42),rng.uniform(-.38,.38),rng.uniform(.53,1.08))
                branch(p,q,.49,.18,mesh,"escorca")
                for k in (-1,1):
                    spray(mesh,q,xyz(.47*k,rng.uniform(-.46,.46),.54),SU*.42,i*1.39,"brot_parc")
        save(name,mesh,"wood")
    mesh=[]
    for i in range(48):
        x,y=rng.uniform(-.49,.49),rng.uniform(-.49,.49)
        h=rng.uniform(.038,.085)
        for k in range(4):
            a=k*2.4+i
            rad=xyz(math.cos(a),math.sin(a),0)
            p=xyz(x,y,-.021)+rad*rng.uniform(.01,.048)
            w=xyz(-math.sin(a),math.cos(a),0)*rng.uniform(.004,.008)
            q=p+rad*.017+UP*SU*h*.67
            tip=p+rad*h*.67+UP*SU*h
            points=(p-w,p+w,q-w*.59,q+w*.59,tip)
            uv=((.04,.04),(.96,.04),(.20,.65),(.80,.65),(.5,.96))
            for ids in ((0,3,1),(0,2,3),(2,4,3)):
                triangle("jonc" if k==1 else "herba",
                         [points[j] for j in ids],[uv[j] for j in ids],mesh)
    # Blend toward the lawn normal. Avoid black backs on thin two-sided blades.
    for i, row in enumerate(mesh):
        if row.startswith("0 "):
            parts = row.split()
            n = unit(np.array([float(v) for v in parts[4:7]]) + 1.6*UP)
            parts[4:7] = [f"{v:.5f}" for v in n]
            mesh[i] = " ".join(parts)
    save("herba_baixa",mesh,"grass")


if __name__=="__main__":
    foliage("brot_parc",(85,108,49))
    foliage("brot_fosc",(55,81,39))
    foliage("brot_plata",(95,110,71),True)
    blade_material()
    for args in (("lledoner",8.2,3.35,"brot_parc"),("ombra_garraf",7.5,3.09,"brot_fosc"),
                 ("platan",6.2,2.55,"brot_parc"),("pollancre",12.3,1.78,"brot_parc"),
                 ("arbre_jove",4.55,1.49,"brot_parc"),("alzina",5.2,2.55,"brot_fosc"),
                 ("olivera_placa",5.85,2.72,"brot_plata")):
        plant(*args)
        for pos, ref, name, height in load(ROOT/"vegetation.json")["crowns"]:
            if args[0]==name:
                plant(*args,target=height)
    undergrowth()
    compile_models(names=MODELS)
