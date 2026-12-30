"""Font de fosa del Portal de Santa Oliva. Garraf, juny de 2024.

Local X across the front, -Y towards the street. Dimensions in metres,
estimated against the door of the adjacent house.
"""
import math
from make_streets import xyz, block, save
from make_trees import branch, triangle, compile_models
from make_scans import material
from font_valles import _surface

CAST, EDGE, BLACK, BRASS = "fosa", "fosa_cantell", "prop_iron", "llauto"


def finishes():
    for name, tint in [(CAST,".87 .80 .75"),(EDGE,"1.64 1.50 1.32"),(BRASS,"4.75 2.24 .58")]:
        material(name,"metal","metal",prop=True,extra=f' "$color2" "[{tint}]"\n')


def fountain():
    m = []
    # The D-shaped fluted plinth extends down into the sloped brick apron.
    def outline(radius, z, flutes=False):
        ring = [(-radius,.125,z)]
        for i in range(41):
            angle = math.pi+i*math.pi/40
            r = radius-(.009 if flutes and i%2 else 0)
            ring.append((r*math.cos(angle),-.215+r*math.sin(angle),z))
        return ring+[(radius,.125,z)]
    _surface(m,CAST,[outline(.30,-.066,True),outline(.289,.373,True)])
    _surface(m,EDGE,[outline(.3,.359),outline(.304,.372),outline(.295,.391)])
    for side in (-1,1):
        for i in range(9):
            block(m,CAST,.293*side,-.096+.037*i,.17,.013,.012,.39)
    # A recessed black bowl surrounded by a cast lip, crossed by five bars.
    def oval(rx,ry,z):
        return [(rx*math.cos(a),-.25+ry*math.sin(a),z) for a in (i*math.pi/16 for i in range(32))]
    _surface(m,CAST,[oval(.183,.174,.385),oval(.252,.22,.511),oval(.248,.215,.528)],(False,False))
    _surface(m,EDGE,[oval(.248,.215,.527),oval(.219,.185,.527)],(False,False))
    _surface(m,BLACK,[oval(.219,.185,.527),oval(.174,.132,.404)])
    for i in range(-2,3):
        length=.39*math.sqrt(1-(i*.073/.222)**2)
        block(m,EDGE,i*.073,.25,.504,.017,length,.024)
    block(m,CAST,0,.25,.484,.43,.023,.02)
    # Stepped shoulders and round-headed back plate.
    for z,w,d,h,mat in ((.429,.46,.34,.11,CAST),(.502,.441,.326,.04,EDGE),
                         (.545,.404,.292,.05,CAST),(.579,.413,.303,.025,EDGE)):
        block(m,mat,0,-.021,z,w,d,h)
    def arch(w, bottom, out):
        return [(-w,-out,bottom),(w,-out,bottom)]+[
            (w*math.cos(i*math.pi/18),-out,1.036+w*math.sin(i*math.pi/18)) for i in range(19)]
    _surface(m,CAST,[arch(.18,.585,-.119),arch(.18,.585,.112)],(True,True))
    _surface(m,EDGE,[arch(.16,.595,.111),arch(.149,.609,.128)])
    _surface(m,BLACK,[arch(.133,.622,.127),arch(.133,.622,.133)])
    # Raised ornamental stem, leaves and rosette around the tap.
    def rod(p,q,r,mat):
        branch(xyz(*p),xyz(*q),r*39.37,r*39.37,m,mat)
    rod((0,-.149,.625),(0,-.149,.958),.016,EDGE)
    for i in range(3):
        for sign in (-1,1):
            z=.64+i*.082
            p=(sign*.062,-.158,z+.045)
            branch(xyz(0,-.14,z),xyz(*p),.33,.81,m,EDGE)
            branch(xyz(*p),xyz(sign*.085,-.14,z+.081),.81,.16,m,CAST)
    def tap(radius,depth,z=.982):
        return [(radius*math.cos(i*math.pi/10),-depth,z+radius*math.sin(i*math.pi/10)) for i in range(20)]
    _surface(m,EDGE,[tap(.09,.134),tap(.092,.16),tap(.082,.173)])
    _surface(m,CAST,[tap(.071,.174),tap(.064,.19)])
    _surface(m,BRASS,[tap(r,d) for d,r in ((.189,.041),(.201,.043),(.22,.024),
        (.263,.021),(.275,.031),(.317,.03),(.328,.017),(.34,.017))])
    rod((0,-.297,.97),(0,-.297,.912),.019,BRASS)
    rod((0,-.297,.927),(0,-.297,.908),.024,BRASS)
    block(m,BLACK,0,.297,.908,.027,.028,.002)
    save("font_porxo",m,"metal")


if __name__=="__main__":
    finishes()
    fountain()
    compile_models(names=["font_porxo"])
