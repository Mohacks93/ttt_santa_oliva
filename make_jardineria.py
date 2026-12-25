"""Shrubbery for the raised bed west of the Porxo. Dimensions in metres."""
import math
import random

import numpy as np
from PIL import Image

from make_canopies import UP, spray, smooth_quad, vertex, limb
from make_scans import packed, material, DIR
from make_streets import xyz, SU, save, MODELS
from make_trees import unit, compile_models

MAT = "flors_porxo"


def atlas():
    # Two rows of four cells. Model each flower on its own curved surface,
    # with a five-lobed corolla and a separate throat and stamens.
    im = np.empty((256,256,4), dtype=np.uint8)
    colors = [(56,91,42),(79,111,42),(104,135,54),(146,163,58),
              (221,33,38),(254,120,146),(253,242,219),(242,198,62)]
    v,u = np.mgrid[0:128,0:64]
    x,y = (u-31.5)/28, (v-63.5)/56
    r,a = np.hypot(x,y), np.arctan2(y,x)
    rng = np.random.default_rng(551)
    for k,color in enumerate(colors):
        if k == 0:
            mask = abs(x) < np.maximum(0,1-y*y)**.97
            gain = 1-.16*y-.10*x+.14*np.cos(5*x+1)
            gain += .21*(abs(x)<.027)+.085*(np.cos(21*y+abs(x)*10)>.82)
        elif k < 4:
            mask = r < .93+.05*np.cos(9*a)+.02*np.cos(37*a)
            gain = 1+.17*r-.19*np.exp(-180*(r-.68)**2)
            gain += .11*(np.cos(9*a)<-.94)-.15*y
        else:
            mask = r < .83+.11*np.cos(5*a)+.05*np.cos(10*a+math.pi)
            gain = .78+.33*r+.062*np.cos(5*a)+.048*np.cos(26*a)
        rgb = gain[:,:,None]*color+rng.normal(0,3,(*r.shape,1))
        if k >= 4:
            rgb[r<.24] = [121,39,26]
            rgb[(r<.14)|((r<.29)&(np.cos(5*a)>.79))] = [255,201,62]
        sub = im[128*(k//4):128*(k//4+1),64*(k%4):64*(k%4+1)]
        sub[:,:,:3] = np.clip(rgb,0,255)
        sub[:,:,3] = 255*mask
    (DIR/(MAT+".vtf")).write_bytes(packed(Image.fromarray(im),cutout=True))
    material(MAT,MAT,"grass",prop=True,extra=' "$alphatest" "1"\n "$alphatestreference" ".47"\n "$nocull" "1"\n "$halflambert" "1"\n')


def radial(a):
    return np.array([math.cos(a),math.sin(a),0.])


def blade(m, k, p, axis, side, n):
    # One indexed patch. A leaf folds along its midrib. Blossoms cup upwards.
    rows = []
    for i in (-1,0,1):
        row = []
        for j in (-1,0,1):
            curve = .21*(i*i+j*j) if k>=4 else .18*abs(j)-.28*i*i
            q = p+axis*i+side*j+n*np.linalg.norm(side)*curve
            norm = unit(n+.27*UP-.25*j*unit(side)+(.20 if k<4 else -.25)*i*unit(axis))
            row.append(vertex(q*SU,norm,(k%4+.50+.49*j)/4,1-(k//4+.50-.49*i)/2))
        rows.append(row)
    for i in (0,1):
        for j in (0,1):
            smooth_quad(m,MAT,[rows[i+u][j+v] for u,v in ((0,0),(0,1),(1,1),(1,0))])


def stem(m, path, r):
    limb(m,"escorca",[p*SU for p in path],SU*np.linspace(r,r*.43,len(path)),4)


def shrub():
    rng = random.Random(7731)
    m = []
    for i in range(34):
        d = radial(2.4*i)
        t = math.sqrt((i+.5)/34)
        top = d*(.45*t)+UP*(1.012-.35*t**3+rng.uniform(-.08,.04))
        p = d*.081-UP*.07
        q = top*.52
        stem(m,[p,q,top],.011)
        for j in range(6):
            b = radial(i*2.4+j*2.18)
            start = top*(.15+.16*j)
            spray(m,start*SU,SU*(b*.165+UP*rng.uniform(.19,.32)),
                  .158*SU,rng.uniform(-1.32,1.32),"brot_fosc" if j<5 else "brot_parc")
        for j in range(7):
            b = radial(i*2.4+j*2.4)
            axis = unit(b+UP*rng.uniform(-.4,1.2))
            side = np.cross(b,UP)
            blade(m,0,top*(1-.038*j)+axis*.069,axis*.078,side*.032,np.cross(side,axis))
    save("llorer_jardi",m,"wood")


def geranium(name,seed,tone):
    rng = random.Random(seed)
    m = []
    for i in range(19):
        d = radial(i*2.4)
        t = math.sqrt((i+.5)/19)
        crown = d*(t*.376)+UP*(.41-.14*t*t+rng.uniform(-.052,.014))
        base = d*.073-UP*.05
        p = crown*.74
        stem(m,[base,p,crown],.004)
        for j in range(4):
            b = radial(i*2.4+j*2.33)
            start = p*(.36+.19*j)
            spray(m,start*SU,SU*(b*.116+UP*.095),SU*.087,j*.9,"brot_parc")
            n = unit(UP+b*.7)
            side = np.cross(b,UP)
            center = start+b*.082+UP*.043
            blade(m,1,center,np.cross(n,side)*.063,side*.061,n)
        k = 6 if i in (3,10,14) else tone
        for j in range(7):
            b = radial(2.4*i+j*math.tau/6)
            n = unit((b*.07 if j==6 else b*1.65)+UP+d*.37)
            side = unit(np.cross(n,UP))
            r = rng.uniform(.020,.028)
            blade(m,k,crown+n*.032,np.cross(n,side)*r,side*r,n)
    save(name,m,"grass")


def trailing():
    # Place origin on outer edge of coping. Interior of the bed lies at +Y.
    rng = random.Random(890)
    m = []
    for i in range(12):
        x = -.434+i*.079
        height = rng.uniform(.19,.58)
        path = [np.array([x,.36,-.043]),np.array([x,.18,.069]),np.array([x,-.021,.067])]
        for j in range(1,5):
            path.append(np.array([x+.051*math.sin(i+1.6*j),rng.uniform(-.104,-.055),-j*height/4]))
        stem(m,path,.006)
        for j,p in enumerate(path[1:],1):
            for sign in (-1,1):
                b = np.array([sign*rng.uniform(.05,.119),-.077,.116 if j<3 else -.079])
                spray(m,p*SU,b*SU,.095*SU,rng.uniform(-1.47,1.47),"brot_parc")
                n = unit(np.array([sign*.38,-.88,.64]))
                side = unit(np.cross(n,UP))
                blade(m,3 if j==6 else 2,p+b*.64,np.cross(n,side)*.041,side*.035,n)
    save("heura_penjant",m,"grass")


if __name__ == "__main__":
    atlas()
    shrub()
    geranium("gerani_vermell",126,4)
    geranium("gerani_rosat",917,5)
    trailing()
    compile_models(names=MODELS)
