"""Despiece del cruce de Vallès y de la cuesta de Garraf. Coordenadas de la ortofoto."""
import math

from shapely.geometry import LineString, Polygon

from generate_map import CLIP, direction, material, profiled_wall, street_prop, xy_add


# Both sides are traced independently. In particular the garage side swings
# away from the straight park wall before the apron beside the Porxo.
PARK = [(304,579),(319,572),(367,547),(400,530),(448,503),(499,473),
        (519,463),(529,461),(551,457)]
SOUTH = [(306,605),(328,596),(378,568),(411,550),(459,523),(511,493),
         (531,483),(540,481),(556,482)]
WALL = [(313.5,564),(320,560.5),(328.5,556),(349,546),(367,536.5),
        (384,527.5),(400,520),(421,508),(448,492),(473,477),(497,463),(517,451)]
NORTH_ROAD = [(478,176),(511,141),(541,111),(566,85),(608,52)]
# The municipal plan (February 2009, p.164) shows the walkway behind the
# parking bays. The ICGC ortho series fixes its two visible ends. The line
# between them is an estimate under the canopy, in image 2 coordinates.
CAMI_GARRAF = [(356,631),(386,615),(445,577),(493,548),(516,532),(526,518),(532,508)]
CAMI_WIDTH = 2.12


def street_zones(s):
    """Output in paint → kerb → paving → fill order, before OSM fallbacks."""
    px=s.pixel
    result=[]
    def face(points,mat):
        shape=Polygon([px(q) for q in points])
        assert shape.is_valid, (points,mat)
        result.append((shape,mat))
    def band(points,width):
        return LineString([px(q) for q in points]).buffer(width/2,2,cap_style="flat",join_style="mitre")

    # Short pedestrian connection to the north. Follow the radius of the
    # low wall, then fan out across the street. Only the outside is striped.
    red=[(540,127),(546,119),(551,114),(558,111),(570,108),(582,108),
         (586,106),(589,101),(595,68),(599,59),(608,52),(612,56),
         (609,69),(604,106),(604,114),(588,114),(571,114),(554,119),(544,131)]
    face(red,"pas_roig")
    result.append((band(red[:11],.19),"ratlla"))
    result.append((band(red[11:15],.19),"ratlla"))
    # One hollow give-way triangle facing traffic coming up Vallès.
    tri=[(553,98),(559,86),(566,93)]
    give=Polygon([px(q) for q in tri])
    result.append((give.difference(give.buffer(-.166,join_style="mitre")),"ratlla"))
    # The footway ends in the square. No red trail along the other road.
    # Northern fork traced over the two curving edge lines and the narrow
    # triangular island between the north exit and Mestre Joan.
    for side in ([(607,52),(619,43),(639,31),(649,22),(656,9),(661,-10),(673,-57)],
                 [(612,56),(626,47),(642,41),(652,40),(661,42),(672,48),(685,58),(691,66)]):
        result.append((band(side,.106),"ratlla"))
    # Split the verge away from the little red walkway before drawing the
    # neighbouring asphalt, so the two ends of the crossing stay flush.
    verge=s.edge.buffer(1.69,single_sided=True).simplify(.22)
    verge=verge.difference(Polygon([px(q) for q in [(531,126),(543,126),(554,119),
                                                     (559,109),(547,100),(529,119)]]))
    result.append((verge,"escocell"))
    curve=[(291,517),(293,450),(299,417),(312,394),(332,365),(386,300),
           (452,223),(491,181),(517,152),(540,127)]
    result.append((band(curve,.097),"ratlla"))
    # Triangular planter below the uphill houses, with a continuous grey rim.
    island=Polygon([px(q) for q in [(623,82),(635,65),(648,56),(657,54),(665,55),
                                     (684,67),(665,94),(646,106),(628,103),(618,98)]])
    result.extend([(island.buffer(-.31,join_style="mitre"),"terra_jardi"),
                   (island,"vorada_plana")])
    # The bike stands and fountain share a level paved apron.
    face([(604,100),(643,105),(655,108),(636,134),(613,156),(604,119)],"llamborda_nord")
    face([(588,114),(604,114),(599,159),(594,202),(579,202),(582,169),(584,151)],"terrace")
    face([(511,129),(552,89),(582,61),(601,40),(631,21),(641,8),
          (648,-10),(659,-56),(688,-56),(680,-21),(676,3),(682,22),(701,36),
          (713,38),(741,31),(839,5),(839,32),(744,53),(718,59),(704,65),(687,83),
          (670,104),(647,135),(627,151),(618,145),(618,117),(604,114),
          (588,114),(571,114),(554,119),(536,143),(531,149)],"asfalt_garraf")
    face([(588,114),(604,114),(618,117),(618,145),(627,151),(647,135),
          (670,104),(687,83),(704,65),(718,59),(744,53),(839,32),
          (840,46),(752,71),(659,153),(624,188),(603,198),(601,202),
          (577,201),(584,151)],"llamborda_nord")
    face([(615,169),(653,132),(703,153),(694,212),(594,202)],"llamborda_nord")
    # Western edge follows the canes to the crest. Carry the paving around
    # the junction instead of leaving a narrow wedge of concrete beside it.
    result.append((band([(504,147),(541,111),(575,78),(606,51),(643,24),(661,-10)],7.34),"asfalt_garraf"))
    result.append((band(NORTH_ROAD,5.25),"formigo"))

    # Transition at the upper end of Garraf, without a jutting kerb across
    # the carriageway. The two painted street edges terminate at the steps.
    face([(549.5,457.3),(551,457),(556,482),(554.5,481.91)],"vorada_plana")
    for chain in (PARK,SOUTH):
        result.append((band(chain,.205),"vorada"))
    result.append((band([(310,576.2),(320,599.4)],3.14),"pas_roig"))
    for chain in (PARK,SOUTH):
        result.append((band(chain,.525),"vorada_plana"))
    face(PARK+SOUTH[::-1],"asfalt_garraf")
    face(PARK+[(556,448),(528,449),(517,451)]+WALL[-2::-1]+[(305,567)],"panot")
    face(SOUTH+[(560,504),(539,520),(526,497),(408,560),(352,594),(317,612)],"panot_sud")
    face([(304,579),(306,605),(231,592),(214,560),(202,550),(206,530),(231,559),
          (266,570),(285,577)],"asfalt_garraf")
    # Concrete in front of the steps, with flush longitudinal separator lines.
    for line in ([(267,510),(269,569)],[(290,510),(292,575)]):
        result.append((band(line,.17),"vorada_plana"))
    face([(259,496),(311,495),(311,521),(313.5,564),(305,567),(304,579),
          (285,577),(266,570)],"formigo")
    face([(517,451),(528,449),(556,448),(551,457),(556,482),(560,504),
          (577,498),(577,464),(584,452),(579,436),(550,438),(526,443)],"portal_pavers")
    # Keep the walking surface on the same triangles as the surrounding soil.
    # The upper bend runs out onto the tiled apron under the placeta.
    walk = band(CAMI_GARRAF,CAMI_WIDTH)
    assert s.player_boundary.contains(walk)
    approach=Polygon([px(q) for q in [(501,541),(518,548),(527,543),(523,536),(516,529)]])
    apron=Polygon([px(q) for q in [(526,519),(526,497),(543,516),(534,523)]])
    result.append((walk.union(approach).union(apron),"llosa"))
    face([(365,617),(412,587),(456,559),(500,531),(521,526),
          (531,562),(490,587),(441,620),(392,649)],"terra_jardi")
    face([(346,589),(528,494),(555,526),(528,552),(423,649),(363,689)],"saulo")
    return result


def detail(vmf,s):
    px=s.pixel

    def prop(name,point,axis,base=0):
        q=px(point)
        street_prop(vmf,name,q,s.ground(q)+base,axis)
    def fitted(name,point,axis,span,z=.012):
        # Align the model to both components of the local road grade.
        q=px(point)
        u=axis
        v=(-u[1],u[0])
        def slope(a):
            p,r=[xy_add(q,a,k*span) for k in (-.5,.5)]
            return math.degrees(math.atan2(s.ground(r)-s.ground(p),span))
        angles=(-slope(u),math.degrees(math.atan2(*u[::-1])),slope(v))
        vmf.entity("prop_static",(*q,s.ground(q)+z),model=f"models/santa_oliva/{name}.mdl",
                   angles="%.5f %.5f %.5f"%angles,solid="0",disableshadows="1")

    east=direction(px((540,107)),px((581,107)))
    along=direction(px((511,493)),px((531,483)))
    for point in [(516,488.38),(521,485.88),(526,483.38)]:
        fitted("embornal_garraf",point,along,.84)
    fitted("embornal_garraf",(546,122),direction(px((545,126)),px((550,119))),.84)
    for pt in ((596,103.8),(602.1,103.8),(596,108.8)):
        fitted("registre",pt,east,.62)
    for x in (591,595.5,600,604.5,609,613.5,618):
        fitted("canal_font",(x,116.5),east,.842,.006)
    fitted("pas_vianants",(580,111),east,.64,.019)
    # The crossing sign stands just beyond the path, clear of the turning area.
    post=(586.95,111.7)
    prop("pas_blau",post,east)
    q=px(post)
    vmf.column(q,.074,s.ground(q)-.09,s.ground(q)+2.36,CLIP)
    for x,y in [(626,109),(631,109.5),(636,110)]:
        q=px((x,y))
        axis=direction(px((620,120)),px((621,110)))
        prop("aparcabicis",(x,y),axis)
        z=s.ground(q)
        vmf.beam(xy_add(q,axis,-.435),xy_add(q,axis,.435),.065,z-.12,z+.85,CLIP)
    for i,pt in enumerate(((633,124),(627,138),(620,154))):
        prop("margallo_nord",pt,(math.cos(i*2),math.sin(i*2)),(.95,.71,.51)[i])
    # Service cupboard on the face of the retaining wall behind the play area.
    a,b=px((558.5,287)),px((560,306))
    axis=direction(a,b)
    p=xy_add(xy_add(a,axis,math.dist(a,b)*.57),(axis[1],-axis[0]),.225)
    street_prop(vmf,"porta_serveis",p,s.ground(p)-.032,axis)
    # Low ground cover around the two olive trees in the island.
    for k,(x,y) in enumerate([(630,87),(634,99),(662,75),(648,106),
                              (661,83),(645,67),(653,64),(670,71),(641,81)]):
        prop("matoll",(x,y),(math.cos(3*k),math.sin(3*k)),-.135)
    prop("placa_parking",(340,592),(-along[1],along[0]))
    q=px((340,592))
    vmf.column(q,.07,s.ground(q)-.1,s.ground(q)+2.35,CLIP)
    # Screens on the dirt car park. Three independent bays follow the slope.
    left=px((364,594))
    for k in range(3):
        q=xy_add(left,along,.855+1.732*k)
        z=s.ground(q)
        street_prop(vmf,"pantalla_garraf",q,z,along)
        vmf.beam(xy_add(q,along,-.83),xy_add(q,along,.83),.124,z-.16,z+1.28,CLIP)

    # Low retaining edge on the planted side, below the private gardens.
    # Keep the ends clear at the car park and the small paved square.
    bed=[px(pt) for pt in ((384,624),(414,605),(447,584),(476,567),(501,551),(520,549))]
    profiled_wall(vmf,[(q,s.ground(q),s.ground(q),s.ground(q)+cap)
                       for q,cap in zip(bed,(.19,.39,.45,.47,.47,.28))],.22)


def placeta_steps(vmf,front,z):
    """Side exit on the west end of the landing, looking down Garraf."""
    # Match the slight fan in the municipal plan and the small offset
    # between the top opening and the walking line below the tree canopy.
    def at(i,side):
        return front(10+.34*i,3.8+.0425*i+.89*side)
    for i in range(8):
        ring=[at(i,-1),at(i,1),at(i+1,1),at(i+1,-1)]
        vmf.brush(ring,z-.132*(i+1),5.87,material("coping"),material("grao"))
    # Solid weathering steel cheeks, three shallow rails and intermediate
    # posts. The upper ends butt into the existing rails on the placeta.
    for side in (-1,1):
        start,end=at(0,side),at(8,side)
        axis=direction(start,end)
        def slope(p):
            return z-1.056*sum((p[k]-start[k])*axis[k] for k in (0,1))/math.dist(start,end)
        vmf.beam(start,end,.098,5.86,lambda p:slope(p)+.07,material("corten"))
        for h in (.18,.58,.96):
            vmf.beam(start,end,.047,lambda p:slope(p)+h,lambda p:slope(p)+h+.047,material("metal"))
        for i in (4,8):
            q=at(i,side)
            vmf.column(q,.06,slope(q)-.012,slope(q)+1.01,material("metal"))
