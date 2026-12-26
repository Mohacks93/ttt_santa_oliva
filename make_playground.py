"""Street View Vallès, spring 2025. Local axes in metres, front at -Y."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from make_porxo import block, quad, ribbon, line, IRON, ZINC
from make_streets import xyz, save, MODELS, DIR
from make_trees import triangle, compile_models
from make_scans import asset, material, packed


def finish():
    rng=np.random.default_rng(2025)
    for name,color in (("llima",[157,190,49]),("butano",[232,76,37]),("blau",[38,104,181]),
                       ("tauler",[204,185,142]),("fanal_gris",[162,162,154]),("groc",[243,186,32])):
        asset(name,color+rng.normal(0,5,(256,256,1)))
        material(name,name,"plastic",prop=True)


def circle(m,mat,x,o,z,r,rev=False):
    for k in range(24):
        a,b=[j*math.pi/12 for j in (k,k+1)]
        if rev:
            a,b=b,a
        triangle(mat,[xyz(x,-o,z)]+[xyz(x+r*math.cos(v),-o,z+r*math.sin(v)) for v in (a,b)],
                 ((0,0),(1,0),(1,1)),m)


def slab(m,mat,x,z,xx,zz,w,h):
    ribbon(m,mat,[(x,z),(xx,zz),(xx,zz+h),(x,z+h)],w/2,-w/2)
    quad(m,mat,[(xx,-w/2,zz),(x,-w/2,z),(x,-w/2,z+h),(xx,-w/2,zz+h)])


def gable(mesh,side):
    # Clip radial sectors to the five edges of the gable. The inside of the
    # playhouse can be seen through both portholes, even at grazing angles.
    peak = 1.336
    eave = peak - .31*1.282/1.56
    contour = [(-.31,-.03),(.31,-.03),(.31,eave),(0.,peak),(-.31,eave)]
    angles = sorted([k*math.tau/32 for k in range(32)] +
                    [math.atan2(z-.95,x)%math.tau for x,z in contour if x])
    def edge(a):
        u,v = math.cos(a),math.sin(a)
        lengths = [2.]
        if abs(u) > 1e-8:
            lengths.append(.31/abs(u))
        if v < -.001:
            lengths.append(-.98/v)
        slope = v + 1.282/1.56*abs(u)
        if slope > .001:
            lengths.append((peak-.95)/slope)
        return min(lengths)
    def pt(a,r,o):
        return r*math.cos(a), o*side, .95+r*math.sin(a)
    for a,b in zip(angles,angles[1:]+[math.tau]):
        if side<0:
            a,b=b,a
        for mat,inner,outer,z0,z1 in (("llima",.18,None,.487,.487),
                                       (IRON,.154,.18,.495,.487),
                                       (ZINC,.146,.154,.490,.495),
                                       (IRON,.146,.146,.422,.490),
                                       ("llima",None,.146,.426,.422)):
            def ring(angle,r,z):
                return pt(angle,edge(angle) if r is None else r,z)
            quad(mesh,mat,[ring(a,inner,z0),ring(a,outer,z1),
                           ring(b,outer,z1),ring(b,inner,z0)])
    for a,b in zip(contour,contour[1:]+contour[:1]):
        quad(mesh,"llima",[(x,o,z) for (x,z),o in
              ((a,side*.457-.030),(b,side*.457-.030),(b,side*.457+.030),(a,side*.457+.030))])
    for x in (-.247,.247):
        for z in (.12,.54,1.015):
            circle(mesh,ZINC,x,side*.489,z,.016,side<0)


def climbing_hold(m,x,o,z,side,index):
    # In-plane axes follow the ramp. The outer lip slopes back to the bolt.
    ax=np.array((.7726,0,-.6349*side))
    ay=np.array((0,1,0))
    n=np.cross(ax,ay)
    origin=xyz(x,-o,z)
    def pt(i,r,h):
        a=i*math.tau/10
        k=r*(1+.11*math.cos(3*a+index))
        return origin+xyz(*(ax*(.077*k*math.cos(a))+
                             ay*(.093*k*math.sin(a)) + n*h))
    color=("butano","blau","groc","llima")[index%4]
    for j in range(10):
        for r,h,rr,hh in ((1,-.004,.92,.032),(.92,.032,.62,.052),(.62,.052,.142,.046)):
            a,b,c,d=pt(j,r,h),pt(j+1,r,h),pt(j+1,rr,hh),pt(j,rr,hh)
            triangle(color,(a,b,c),((0,0),(1,0),(1,1)),m)
            triangle(color,(a,c,d),((0,0),(1,1),(0,1)),m)
        triangle(IRON,(pt(j,.142,.046),pt(j+1,.142,.046),pt(0,0,.041)),((0,0),(1,0),(1,1)),m)


def caseta():
    mesh=[]
    for s in (-1,1):
        gable(mesh,s)
        if s==1:
            slab(mesh,"tauler",-1.56,.058,0,1.34,.957,.054)
        else:
            slab(mesh,"tauler",0,1.34,1.56,.058,.957,.054)
        for k in range(7):
            x=s*(.25+.172*k)
            z=1.394-(1.282/1.56)*abs(x)
            climbing_hold(mesh,x,.219*(-1)**k,z,s,k)
        for o in (-.43,.43):
            line(mesh,[(s*1.52,o,.037),(0,o,1.29)],.036,ZINC)
        # Recessed foot and ridge cap close the space below the panel.
        block(mesh,IRON,s*1.514,0,.035,.086,.851,.12)
    line(mesh,[(0,-.48,1.368),(0,.48,1.368)],.032,ZINC)
    save("caseta_escalada",mesh)


def spring(name,color):
    m=[]
    line(m,[(math.cos(i*.314)*.079,math.sin(i*.314)*.079,.024+i*.0037)
            for i in range(88)],.016,IRON)
    block(m,IRON,0,0,.358,.47,.252,.038)
    block(m,"tauler",0,0,.46,.54,.239,.062)
    block(m,color,-.33,0,.487,.18,.299,.202)
    block(m,color,.33,0,.487,.18,.299,.202)
    for s in (-1,1):
        block(m,color,0,.144*s,.482,.864,.045,.214)
        for x in (-.357,.357):
            circle(m,color,x,.169*s,.502,.123,s<0)
        for x in (-.232,.232):
            circle(m,"marc",x,.174*s,.415,.103,s<0)
            circle(m,IRON,x,.176*s,.415,.052,s<0)
        block(m,color,.306,s*.146,.642,.184,.044,.197)
        circle(m,color,.306,.17*s,.73,.091,s<0)
    line(m,[(.299,-.27,.727),(.299,.27,.727)],.024,IRON)
    block(m,IRON,.217,0,.336,.088,.519,.029)
    save(name,m,"metal")


def nets():
    m=[]
    for s in (-1,1):
        x=s*.975
        line(m,[(x,-.74,-.08),(x,-.32,1.76),(x,-.19,1.85),(x,.19,1.85),
                (x,.32,1.76),(x,.74,-.08)],.038,ZINC)
        block(m,"llisto",x,0,.948,.123,.119,2.01)
        block(m,IRON,x,0,1.973,.141,.135,.071)
    for h in (.18,1.61):
        line(m,[(-.98,0,h),(.98,0,h)],.028,ZINC)
    for i in range(1,8):
        x=(i-4)*.231
        line(m,[(x,0,.18),(x,0,1.61)],.015,IRON)
    for k in range(1,6):
        h=.18+k*.238
        line(m,[(-.98,0,h),(.98,0,h)],.015,IRON)
        for i in range(-3,4):
            block(m,ZINC,i*.231,0,h,.046,.054,.047)
    slab(m,"tauler",.67,.077,1.22,.077,.11,1.29)
    for i in range(5):
        block(m,("llima","groc","butano")[i%3],.95+(-1)**i*.098,.078,.255+i*.231,.11,.08,.063)
    save("xarxa_jocs",m,"metal")
    m=[]
    for o in (-.306,.306):
        for x in (-.37,.37):
            section=[(-.186,.205),(.186,.205)]
            section.extend((.186*math.cos(i*math.pi/12),.961+.186*math.sin(i*math.pi/12))
                           for i in range(13))
            timber(m,"llima",section,(x,-o+.0255,0),(x,-o-.0255,0),0,"picket")
            for dx in (-.104,.104):
                circle(m,ZINC,x+dx,o+math.copysign(.028,o),.366,.014,o<0)
    for i in range(9):
        x=.14*(i-4)
        timber(m,"llisto",chamfered(.12,.057), (x,.39,.29),(x,-.39,.29),i,"picket")
    for x in (-.47,.47):
        block(m,IRON,x,0,.138,.093,.531,.302)
    save("pont_jocs",m)


def light():
    m=[]
    zinc="fanal_gris"
    line(m,[(0,0,-.16),(0,0,.436)],.069,zinc)
    line(m,[(0,0,.42),(0,0,3.54)],.046,zinc)
    for h in (.36,3.31):
        block(m,zinc,0,0,h,.128,.124,.036)
    line(m,[(0,0,3.36),(0,.164,3.52),(0,.263,3.74),(0,.276,3.92)],.036,zinc)
    for k in range(20):
        a,b=[j*math.pi/10 for j in (k,k+1)]
        def pt(a,r,h):
            return .287*r*math.cos(a),.067+.37*r*math.sin(a),h
        for r,z,rr,zz in ((1,3.904,1,3.957),(1,3.957,.6,4.004),(.6,4.004,.012,4.028)):
            quad(m,zinc,[pt(b,r,z),pt(a,r,z),pt(a,rr,zz),pt(b,rr,zz)])
        x,y,z=pt(a,1,3.905)
        xx,yy,zz=pt(b,1,3.905)
        triangle(zinc,(xyz(0,-.067,z),xyz(x,-y,z),xyz(xx,-yy,z)),((0,0),(1,0),(1,1)),m)
    block(m,"prop_diffuser",0,.055,3.892,.263,.20,.034)
    save("fanal_valles",m,"metal")


def chamfered(width, height, bevel=.003):
    a,b=width/2,height/2
    return [(-a+bevel,-b),(a-bevel,-b),(a,-b+bevel),(a,b-bevel),
            (a-bevel,b),(-a+bevel,b),(-a,b-bevel),(-a,-b+bevel)]


def timber(mesh, mat, profile, start, end, seed, kind="rail"):
    """Extrude a convex CCW outline, in metres in the model's XYZ axes."""
    # Each cross section has its positive normal along the extrusion.
    # Pickets run from the back to the front, so the two ends carry the grain.
    def ring(origin):
        x,y,z=origin
        if kind=="picket":
            return [xyz(x+a,y,z+b) for a,b in profile]
        if kind=="post":
            return [xyz(x+a,y+b,z) for a,b in profile]
        return [xyz(x,y+a,z+b) for a,b in profile]

    # A different part of the same 1.28 m wood scan for each board.
    def uv(u,v):
        return (seed*.618034%1+u/1.28,seed*.414214%1+v/1.28)

    first,last=ring(start),ring(end)
    ends=[uv(b,a) if kind=="picket" else uv(a,b) for a,b in profile]
    for i in range(1,len(profile)-1):
        for points,ids in ((first,(0,i+1,i)),(last,(0,i,i+1))):
            triangle(mat,[points[k] for k in ids],[ends[k] for k in ids],mesh)
    length=math.dist(start,end)
    run=0
    for i in range(len(profile)):
        j=(i+1)%len(profile)
        nxt=run+math.dist(profile[i],profile[j])
        a,b,c,d=first[i],first[j],last[j],last[i]
        coords=((0,run),(0,nxt),(length,nxt),(length,run))
        p,q,r,s=[uv(v,u) if kind=="picket" else uv(u,v) for u,v in coords]
        triangle(mat,(a,b,c),(p,q,r),mesh)
        triangle(mat,(a,c,d),(p,r,s),mesh)
        run=nxt


def picket(m,x,z,seed,short_section=False,offset=0.,gate=False):
    # One uninterrupted round top, including the two faces and the narrow rim.
    r,d,base,shoulder,rise=((.046,.0285,-.0485,.707,.046*math.sin(2*math.pi/5))
                            if short_section else
                            (.045,.023,.064 if gate else -.045,.735,.045))
    profile=[(-r,base),(r,base)]
    profile.extend((r*math.cos(k*math.pi/6),shoulder+rise*math.sin(k*math.pi/6))
                   for k in range(7))
    timber(m,"prop_wood_dark",profile,(x,offset+d,z),(x,offset-d,z),seed,"picket")


def bolt(m,x,y,z,seat):
    # Domed fastener on the top of a seat slat or the front of a back slat.
    def point(a):
        dx=.0075*math.cos(a)
        dy=.0075*math.sin(a)
        return xyz(x+dx,y+dy,z+.0006) if seat else xyz(x+dx,y-.0006,z+dy)
    center=xyz(x,y,z+.003) if seat else xyz(x,y-.003,z)
    for k in range(8):
        triangle(ZINC,(center,point(k*math.pi/4),point((k+1)*math.pi/4)),
                 ((.5,.5),(.53,.5),(.53,.53)),m)


def furniture():
    m=[]
    for i in range(6):
        y,z=-.211+.079*i,.443-.021*math.sin(i*.628)
        timber(m,"llisto",chamfered(.071,.032),(-.905,y,z),(.905,y,z),i)
        for x in (-.682,.682):
            bolt(m,x,y,z+.016,True)
    for i in range(6):
        y,z=.224+.019*i,.496+i*.073
        timber(m,"llisto",chamfered(.033,.062),(-.905,y,z),(.905,y,z),i+6)
        for x in (-.682,.682):
            bolt(m,x,y-.0165,z,False)
    for x in (-.682,.682):
        line(m,[(x,.26,-.073),(x,.23,.095),(x,.06,.237),(x,-.21,.404),
                (x,-.254,.514),(x,-.361,.883)],.029,IRON)
        line(m,[(x,-.26,-.073),(x,-.23,.09),(x,.18,.402)],.03,IRON)
        line(m,[(x,-.244,.406),(x,.239,.406)],.022,IRON)
        for o in (-.26,.26):
            block(m,IRON,x,o,.019,.098,.116,.039)
    save("banc_llistons",m,"wood")
    for size in (1,2):
        m=[]
        count=size*7
        for j in range(count):
            x=(j+.5)/7-size*.5
            picket(m,x,0,j,True)
        for i,z in enumerate((.12,.591)):
            timber(m,"prop_wood_dark",chamfered(.052,.066),
                   (-size/2,.033,z),(size/2,.033,z),40+i)
        save(f"tanca_{size}m",m,"wood")
    m=[]
    for s in (-1,1):
        x=s*1.463
        line(m,[(x,-.931,-.092),(x,0,2.334),(x,.931,-.092)],.047,"fanal_gris")
        block(m,"llima",x,0,2.21,.127,.398,.312)
    line(m,[(-1.59,0,2.31),(1.59,0,2.31)],.057,ZINC)
    for x in (-.681,.681):
        for sign in (-1,1):
            line(m,[(x+sign*.214,0,.451),(x+sign*.301,0,2.30)],.011,IRON)
            block(m,IRON,x+sign*.295,0,2.286,.06,.153,.144)
        block(m,IRON,x,0,.444,.479,.226,.051)
    save("gronxadors",m,"metal")


def folded_gate(m,x0,width,grade,seed):
    """Open leaf folded back inside the rail. All distances are in metres."""
    wood="prop_wood_dark"
    x1=x0+.055
    x2=x1+width
    offset=-.157
    bottom=max(grade(x1),grade(x2))
    count=round(width/.15)
    for i in range(count):
        x=x1+width*(i+.5)/count
        picket(m,x,bottom,seed+i,offset=offset,gate=True)
    for k,h in enumerate((.167,.606)):
        z=bottom+h
        timber(m,wood,chamfered(.047,.075),(x1,offset-.043,z),
               (x2,offset-.043,z),seed+k+19)
        # Two pintles facing the swing side and straps with raised bolt heads.
        block(m,IRON,x0,.066,z,.082,.041,.108)
        block(m,IRON,x0,.13,z,.036,.099,.042)
        block(m,IRON,x1+.10,.226,z,.35,.012,.043)
        line(m,[(x0,.215,z-.067),(x0,.215,z+.067)],.019,ZINC)
        block(m,IRON,x0,.197,z,.037,.062,.047)
        for dx in (.038,.184,.247):
            bolt(m,x1+dx,-.232,z,False)
    timber(m,wood,chamfered(.041,.062),(x1+.048,offset-.043,bottom+.204),
           (x2-.048,offset-.043,bottom+.57),seed+33)
    # Latch handle and keeper on the outermost upright.
    block(m,IRON,x2-.074,.21,bottom+.604,.073,.052,.086)
    line(m,[(x2-.073,.235,bottom+.605),(x2-.073,.288,bottom+.605),
            (x2-.223,.288,bottom+.605),(x2-.223,.231,bottom+.605)],.011,ZINC)


def fitted_fences():
    from generate_map import ROOT, Survey, direction, xy_add
    survey=Survey(ROOT/'geodatos')
    # Three lengths of the same perimeter run clockwise in screenshot space.
    # The first upright of each length holds the open gate spanning the gap.
    groups=[(key,survey.features["vallado-juegos-"+key]) for key in ("norte","central","sur")]
    for number,(key,points) in enumerate(groups):
        opening=math.dist(groups[number-1][1][-1],points[0])
        assert 1.8 < opening < 2.45
        for index,(a,b) in enumerate(zip(points,points[1:])):
            m=[]
            length=math.dist(a,b)
            axis=direction(a,b)
            c=xy_add(a,axis,length*.5)
            floor=survey.ground(c)
            def grade(x):
                return survey.ground(xy_add(c,axis,x))-floor
            count=round(length/.151)
            seed=index*97+count
            for i in range(count):
                x=((i+.5)/count-.5)*length
                picket(m,x,grade(x),seed+i)
            n=math.ceil(length/1.82)
            for j in range(n):
                x0=length*(j/n-.5)
                x1=length*((j+1)/n-.5)
                for k,height in enumerate((.151,.606)):
                    timber(m,"prop_wood_dark",chamfered(.052,.068),
                           (x0,.044,grade(x0)+height),(x1,.044,grade(x1)+height),
                           seed+count+j*2+k)
            for j in range(n+1):
                x=length*(j/n-.5)
                z=grade(x)
                if j==n and index<len(points)-2:
                    continue
                size=.116 if (j==0 and index==0) or j==n else .097
                timber(m,"prop_wood_dark",chamfered(size,size,.005),
                       (x,0,z-.056),(x,0,z+.795),seed+count+2*n+j,"post")
                if size>.10:
                    block(m,IRON,x,0,z+.799,.123,.123,.012)
                    block(m,ZINC,x,0,z+.807,.09,.09,.006)
                    if j==n:
                        block(m,IRON,x,.067,z+.6,.08,.028,.106)
            if index==0:
                folded_gate(m,-length/2,opening-.159,grade,seed+512)
            save(f"clos_{key}_{index}",m,"wood")


def signs():
    img=Image.new("RGB",(512,512),(31,93,76))
    draw=ImageDraw.Draw(img)
    draw.rectangle((0,0,512,118),fill=(217,226,209))
    draw.text((23,17),"PARC DEL PORXO",font=ImageFont.load_default(size=38),fill=(34,74,63))
    draw.text((25,67),"SANTA OLIVA",font=ImageFont.load_default(size=28),fill=(34,74,63))
    for k in range(3):
        x=24+k*159
        draw.rectangle((x,161,x+138,364-22*k),fill=(210,212-k*8,180))
        draw.rectangle((x+10,176,x+118,221),fill=(100+k*41,122,104))
        for j in range(6):
            draw.line((x+10,238+j*12,x+104+j*3,238+j*12),fill=(92,88,81),width=3)
    draw.text((24,454),"Olesa de Montserrat",font=ImageFont.load_default(size=22),fill="white")
    (DIR/"taulell.vtf").write_bytes(packed(img))
    material("taulell","taulell","metal",prop=True)
    m=[]
    block(m,"persiana_fosca",0,0,1.36,1.59,.094,1.43)
    quad(m,"taulell",[(-.779,.05,.661),(.779,.05,.661),(.779,.05,2.053),(-.779,.05,2.053)])
    for s in (-1,1):
        block(m,IRON,s*.694,0,.32,.068,.071,.96)
    save("cartell_parc",m,"metal")
    m=[]
    line(m,[(0,0,-.11),(0,0,3.033)],.033,ZINC)
    for h,r,mat in ((2.156,.293,"blau"),(2.893,.383,"vidre")):
        circle(m,"granat",0,.055,h,r)
        circle(m,mat,0,.059,h,r*.855)
        circle(m,ZINC,0,.05,h,r,True)
    line(m,[(-.20,.071,2.349),(.20,.071,1.963)],.032,"granat")
    save("mirall_garraf",m,"metal")


if __name__=="__main__":
    finish()
    caseta()
    spring("molla_roja","butano")
    spring("molla_blava","blau")
    nets()
    light()
    furniture()
    signs()
    fitted_fences()
    compile_models(names=MODELS)
