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
    # Draw a branch in its own UV space. The fourfold raster provides
    # antialiased edges before coverage-preserving DXT5 mip generation.
    rng=random.Random(name)
    ss=4
    img=Image.new("RGBA",(512*ss,512*ss),(*base,0))
    draw=ImageDraw.Draw(img)
    def pt(x,y):
        return round(x*ss),round(y*ss)
    def color(tone):
        return tuple(min(255,round(c*tone)) for c in base)
    def leaf(x,y,a,s,tone):
        u,v=math.cos(a)*s,math.sin(a)*s
        w=rng.uniform(.122,.179) if narrow else rng.uniform(.194,.289)
        bend=rng.uniform(-.082,.082)
        def blade(k,t):
            f=bend*4*k*(1-k)+w*t
            return pt(x+k*u-v*f,y+k*v+u*f)
        mid=[blade(k,0) for k in (0,.25,.5,.75,1)]
        for side in (-1,1):
            t=tone*(.91 if side<0 else 1.07)
            outline=[blade(k,d*side) for k,d in
                     ((.07,.42),(.23,.82),(.45,1),(.62,.85),(.83,.46))]
            draw.polygon([*mid,*reversed(outline)],color(t))
            if not narrow:
                for k in (.19,.34,.49,.64):
                    draw.line([blade(k,0),blade(k+.16,side*.57)],color(t*1.12),2)
        draw.line(mid,color(tone*1.23),3)
    spine=[(256,510),(262,379),(249,248),(263,120),(256,38)]
    draw.line([pt(*v) for v in spine],(89,73,43),4*ss)
    def twig(x,y,dx,dy):
        bend=rng.uniform(-.13,.13)
        def loc(t):
            c=4*bend*t*(1-t)
            return x+dx*t-dy*c,y+dy*t+dx*c
        draw.line([pt(*loc(i/8)) for i in range(9)],(94,79,44),2*ss)
        pairs=6 if narrow else 5
        for j in range(pairs):
            k=(j+.55)/pairs
            for sign in (-1,1):
                t=k+rng.uniform(-.04,.04)
                a=math.atan2(dy,dx)+sign*rng.uniform(.46,1.14)
                leaf(*loc(t),a,rng.uniform(40,64)*(1.08-.29*t),rng.uniform(.78,1.18))
        leaf(*loc(1),math.atan2(dy,dx),rng.uniform(33,49),1.09)
    for k in range(15 if narrow else 13):
        t=k/(15 if narrow else 13)
        y=475-366*t+rng.uniform(-5,5)
        x=np.interp(y,[q[1] for q in reversed(spine)],[q[0] for q in reversed(spine)])
        twig(x,y,(-1 if k%2 else 1)*rng.uniform(144,193)*(1-.66*t**2),
             -rng.uniform(85,159)*(1-t*.58))
    twig(261,149,-5,-101)
    # Preserve the leaf colour behind the cutout. Very low premultiplied
    # alpha from Lanczos used to create neon specks in DXT blocks.
    raster=np.array(img.resize((512,512),Image.Resampling.BOX))
    raster[raster[:,:,3]<42,:3]=base
    img=Image.fromarray(raster)
    (DIR/(name+".vtf")).write_bytes(packed(img,cutout=True))
    material(name,name,"grass",prop=True,extra=' "$alphatest" "1"\n "$alphatestreference" ".49"\n "$nocull" "1"\n "$halflambert" "1"\n')


def smooth_quad(mesh,mat,vertices):
    # Share positions, UVs and vertex normals across bent surfaces. StudioMDL
    # can then index nine vertices per spray instead of splitting all 24.
    for indices in ((0,1,2),(0,2,3)):
        mesh.append(mat)
        mesh.extend(vertices[i] for i in indices)


def vertex(p,n,u,v):
    return "0 "+" ".join(f"{f:.5f}" for f in (*p,*n,u,v))


def spray(mesh,p,axis,r,tilt,mat):
    d=unit(axis)
    lateral=unit(np.cross(d,UP))
    side=lateral*math.cos(tilt)+np.cross(d,lateral)*math.sin(tilt)
    normal=unit(np.cross(side,d))
    outward=unit(p*np.array([1.,1.,.18]) + axis*.45 + UP*r*.35)
    rows=[]
    for i,f in enumerate((0,.51,1.)):
        ctr=p+axis*f+UP*r*(.61*f-.96*f*f)
        row=[]
        for k in (-1,0,1):
            q=ctr+side*r*k+normal*(.22*r*abs(k))
            n=unit(outward+.53*UP+.23*d+.28*side*k-.19*UP*f)
            row.append(vertex(q,n,(k+1)/2,i/2))
        rows.append(row)
    for i in range(2):
        for j in range(2):
            smooth_quad(mesh,mat,[rows[i+a][j+b] for a,b in ((0,0),(0,1),(1,1),(1,0))])


def limb(mesh,bark,path,radii,sides=7,flute=0.):
    """Continuous tapered wood with a transported local frame and bark UVs."""
    ring=None
    length=0.
    ref=np.array([1.,0.,0.])
    for i,(p,r) in enumerate(zip(path,radii)):
        tangent=unit(path[min(i+1,len(path)-1)]-path[max(0,i-1)])
        if abs(np.dot(tangent,ref))>.95:
            ref=UP if abs(tangent[2])<.9 else np.array([0.,1.,0.])
        ref=unit(ref-tangent*np.dot(tangent,ref))
        right=np.cross(tangent,ref)
        if i:
            length+=np.linalg.norm(p-path[i-1])
        new=[]
        for j in range(sides+1):
            a=math.tau*(j%sides)/sides
            n=ref*math.cos(a)+right*math.sin(a)
            radius=r*(1+flute*math.sin(5*a+.28*i))
            new.append(vertex(p+radius*n,n,j/sides,length/51.))
        if ring:
            for j in range(sides):
                smooth_quad(mesh,bark,[ring[j],ring[j+1],new[j+1],new[j]])
        ring=new


def olive_crown(mesh,rng):
    # The Garraf panorama shows a low, thick fork, with a rounded crown rather
    # than a single central leader. The bole and pruning are estimates.
    bark="escorca"
    trunk=[xyz(*p) for p in [(0,0,-.26),(0,0,.03),(-.048,.019,.24),
                              (-.099,.044,.55),(-.04,.082,.92),(-.078,.07,1.14)]]
    limb(mesh,bark,trunk,SU*np.array([.274,.231,.197,.153,.177,.192]),14,.11)
    for k in range(5):
        a=k*math.tau/5+.14
        tip=xyz(.34*math.cos(a),.34*math.sin(a),-.061)
        limb(mesh,bark,[trunk[2],.54*tip+.24*trunk[2],tip],[.098*SU,.064*SU,.018*SU],6)
    for i in range(5):
        a=i*math.tau/5+.35+rng.uniform(-.14,.14)
        radial=xyz(math.cos(a),math.sin(a),0)
        across=xyz(-math.sin(a),math.cos(a),0)
        base=trunk[-1]-UP*SU*rng.uniform(.012,.156)
        shoulder=base+radial*rng.uniform(.26,.43)+UP*SU*.47
        bend=shoulder+radial*.27+across*rng.uniform(-.19,.19)+UP*SU*.34
        hub=bend+radial*.23+UP*SU*rng.uniform(.39,.75)
        limb(mesh,bark,[base,shoulder,bend,hub],SU*np.array([.108,.087,.073,.059]),8,.067)
        for j in range(4):
            # Low peripheral branches curl up into the sphere while two
            # shorter, more upright forks fill the upper and inner crown.
            rise=(.22,.84,1.51,2.31)[j]+rng.uniform(-.15,.15)
            reach=(1.03,1.27,.92,.19)[j]+rng.uniform(-.17,.17)
            end=hub+radial*reach+across*(-1)**j*rng.uniform(.27,.96)+UP*SU*rise
            elbow=.52*hub+.48*end+radial*.19-UP*SU*.08
            limb(mesh,bark,[hub,elbow,end],SU*np.array([.047,.031,.013]),6)
            for k in (-1,0,1):
                tip=end
                if k:
                    tip=.69*end+.31*elbow+across*k*.49+UP*SU*rng.uniform(-.22,.28)
                    limb(mesh,bark,[elbow,tip],[.83,.24],5)
                for m in range(7):
                    az=a+k*1.03+m*2.399+rng.uniform(-.35,.35)
                    length=rng.uniform(.77,1.19)
                    rise=(.49 if j==3 else .07)+rng.uniform(-.79,.73)
                    axis=xyz(math.cos(az)*length,math.sin(az)*length,rise)
                    spray(mesh,tip,axis,SU*length*.53,rng.uniform(-1.5,1.5),"brot_plata")


def park_crown(mesh,name,h,w,mat,rng):
    column=name=="pollancre"
    bark="tree_bark" if name in ("platan","lledoner") else "escorca"
    z0=min(2.46,h*.39)
    root=xyz(0,0,-.32)
    stem=xyz(rng.uniform(-.11,.11),.04,z0)
    size=SU*min(.205,h*.0205)
    collar=xyz(0,0,.111)
    offset=xyz(rng.uniform(-.062,.062),rng.uniform(-.055,.055),0)
    limb(mesh,bark,[root,collar,.47*stem+offset,stem],
         [size*1.49,size,size*.86,size*.74],10,.045)
    for k in range(5):
        a=k*1.27
        branch(collar,xyz(.27*math.cos(a),.27*math.sin(a),-.066),size*.47,.42,mesh,bark)
    top=xyz(.06,.03,h*.91)
    limb(mesh,bark,[stem,top],[size*.75,.56])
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
        limb(mesh,bark,[joint,elbow,end],[size*(.52-.26*t),1.27,.55])
        for k in (-1,0,1):
            foot=end if k==0 else .44*elbow+.56*end
            tip=end+across*k*radius*.42+xyz(0,0,rng.uniform(-.31,.33))
            limb(mesh,bark,[foot,tip],[.72,.24])
            for m in range(7):
                b=a+k*.72+rng.uniform(-1.92,1.92)
                length=min(1.47,w*.54)*rng.uniform(.58,1.06)
                axis=xyz(math.cos(b)*length,math.sin(b)*length,
                         length*rng.uniform(-.69 if not column else -.16,.89 if not column else 1.52))
                if m==0:
                    axis=xyz(-.22*radius*math.cos(a),-.22*radius*math.sin(a),length*.82)
                spray(mesh,tip,axis,SU*length*.445,rng.uniform(-1.43,1.43),
                      "brot_fosc" if rng.random()<.23 else mat)


def plant(name,h,w,mat,target=None):
    rng=random.Random(name+str(target))
    mesh=[]
    if name=="olivera_placa":
        olive_crown(mesh,rng)
    else:
        park_crown(mesh,name,h,w,mat,rng)
    # Normalize SMD in local axes. LiDAR samples determine the top of 14 crowns.
    indices=[i for i,v in enumerate(mesh) if v.startswith("0 ")]
    # Pruned crowns along the ramp keep their surveyed apex elevations.
    spread={("platan",5.03):.51, ("arbre_jove",4.45):.78}.get((name,target),1.)
    scale=(target or h)*SU/max(float(mesh[i].split()[3]) for i in indices)
    for i in indices:
        x,y,z,nx,ny,nz,u,v=map(float,mesh[i].split()[1:])
        # The west wall of the Porxo is 1.846 m from the tree centre in
        # the direction of local +X (yaw 8.47). Keep wood and leaves clear.
        if name=="platan" and not target and z>0:
            # Clearance of the crown above the high pavement on the uphill side.
            t=min(1.,z*scale/(h*SU))
            z*=1+.76*(1-t)
            nz/=1.76-1.52*t
        if name=="olivera_placa" and x>0:
            limit=1.55*SU
            ratio=math.tanh(x/limit)
            x=limit*ratio
            nx/=1-ratio*ratio
        x,y=x*spread,y*spread
        norm=unit(np.array([nx/spread,ny/spread,nz/scale]))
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
    foliage("brot_parc",(78,99,48))
    foliage("brot_fosc",(55,81,39))
    foliage("brot_plata",(93,108,78),True)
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
