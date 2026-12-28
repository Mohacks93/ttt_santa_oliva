"""Font del carrer del Mestre Joan Llongueras, en el acceso de Vallès.

La panorámica de marzo de 2025 muestra el poste recto sin cubeta, el caño
horizontal y el sumidero estrecho a ras del suelo. Las dimensiones, el dibujo
del metal y el pulsador son estimaciones visuales. El grifo mira a +X local.
"""
import math

from generate_map import CLIP, direction, street_prop, xy_add


def build_fountain(vmf, survey, center, faces):
    """Ubicar el poste y orientar el desagüe. Ambos puntos son píxeles de la captura 2."""
    p = survey.pixel(center)
    u = direction(p, survey.pixel(faces))
    v = -u[1], u[0]
    ground = survey.ground
    z = ground(p)
    street_prop(vmf, "font_valles", p, z, u)
    vmf.beam(xy_add(p,u,-.09), xy_add(p,u,.09), .20, z-.12, z+1.05, CLIP)

    # Keep the tap plumb. Only the drain follows the two grades of the paving.
    mid = xy_add(p,u,.455)
    def grade(axis, half):
        return (ground(xy_add(mid,axis,half))-ground(xy_add(mid,axis,-half)))/(2*half)
    pitch = -math.atan(grade(u,.385))
    roll = math.atan(grade(v,.115)*math.cos(pitch))
    angles = " ".join(f"{math.degrees(k):.5f}" for k in (pitch,math.atan2(u[1],u[0]),roll))
    vmf.entity("prop_static", (*mid, ground(mid)), model="models/santa_oliva/reixa_font.mdl",
               angles=angles, solid="0", disableshadows="1", fademindist="-1", fademaxdist="0")


def finishes():
    """Reuse the local steel texture. Only the small splash mask needs a new VTF."""
    import numpy as np
    from PIL import Image
    from make_scans import DIR, material, packed
    for name,tint in (("font_acer","1.32 1.36 1.39"),("font_crom","5.8 6.1 6.5")):
        material(name,"metal","metal",prop=True,extra=f' "$color2" "[{tint}]"\n')
    rng = np.random.default_rng(11690)
    def noise(n):
        layer = Image.fromarray(rng.standard_normal((n,n)).astype("float32"))
        return np.asarray(layer.resize((128,128),Image.Resampling.BICUBIC))
    y,x = np.indices((128,128))
    # Longitudinal strip. More water falls at the end below the spout.
    r = np.hypot(np.maximum(abs(x-62)-34,0), y-64)
    edge = noise(9)*.13 + noise(34)*.12 + noise(128)*.09
    splash = np.clip(1.47-r/23 + edge,0,1)*np.clip((135-x)/77,.24,1)
    moss = np.clip(noise(13)*.38 + noise(90)*.22 + .31,0,1)
    rgb = [50,45,38]+moss[:,:,None]*[12,34,-1]+noise(128)[:,:,None]*10
    rgba = np.dstack((rgb, splash*(86+76*moss)))
    (DIR/"font_humida.vtf").write_bytes(packed(Image.fromarray(np.uint8(np.clip(rgba,0,255)))))
    material("font_humida","font_humida","concrete",prop=True,extra=' "$translucent" "1"\n')


STEEL, CHROME, IRON, ZINC = "font_acer","font_crom","prop_iron","prop_galvanized"


def _surface(mesh, mat, rings, caps=(False,True)):
    """Sweep a convex profile in metres and cap exposed ends only."""
    from make_streets import xyz
    from make_trees import triangle
    rows = [[xyz(*pt) for pt in ring] for ring in rings]
    n = len(rows[0])
    for low,high in zip(rows,rows[1:]):
        for i in range(n):
            j = (i+1)%n
            a,b,c,d = low[i],low[j],high[j],high[i]
            w,h = math.dist(a,b)/42,math.dist(b,c)/42
            triangle(mat,(a,b,c),((0,0),(w,0),(w,h)),mesh)
            triangle(mat,(a,c,d),((0,0),(w,h),(0,h)),mesh)
    for exposed,row in zip(caps,(rows[0][::-1], rows[-1])):
        if not exposed:
            continue
        for k in range(1,n-1):
            triangle(mat,(row[0],row[k],row[k+1]),((0,0),(.11,0),(.11,.11)),mesh)


def _post(mesh, mat, levels):
    """Horizontal rectangular rings with chamfered corners, centred at the origin."""
    rings = []
    for z,a,b,c in levels:
        rings.append([(x,y,z) for x,y in ((a,-b+c),(a,b-c),(a-c,b),(-a+c,b),
                                            (-a,b-c),(-a,-b+c),(-a+c,-b),(a-c,-b))])
    _surface(mesh,mat,rings)


def _turned(mesh, mat, pos, axis, profile, n=12, caps=(False,True)):
    """Turned plumbing fittings. The profile gives axial station and radius."""
    x,y,z = pos
    def ring_point(t,r,i):
        a = i*math.tau/n
        s,h = r*math.cos(a),r*math.sin(a)
        if axis=="x":
            return (x+t,y+s,z+h)
        return (x+s,y+h,z+t)
    _surface(mesh,mat,[[ring_point(t,r,i) for i in range(n)] for t,r in profile],caps)


def fountain():
    from make_streets import save
    mesh = []
    # Flush cover with a dark reveal. The foot extends into the paving.
    _post(mesh, STEEL, [(-.054,.09,.10,.006),(1.036,.09,.10,.006),
                        (1.038,.088,.098,.005)])
    _post(mesh, IRON, [(1.037,.087,.097,.005),(1.042,.087,.097,.005)])
    _post(mesh, STEEL, [(1.041,.091,.101,.006),(1.047,.091,.101,.006),
                        (1.050,.088,.098,.005)])
    tap = (.089,0,.96)
    _turned(mesh,IRON,tap,"x",[(0,.035),(.004,.035)])
    _turned(mesh,CHROME,tap,"x",[(.004,.033),(.009,.033),(.015,.024),(.017,.020)])
    _turned(mesh,ZINC,tap,"x",[(.017,.020),(.026,.020)],6,(True,True))
    _turned(mesh,CHROME,tap,"x",[(.026,.018),(.051,.018),(.056,.023),
                                  (.122,.023),(.127,.020)],14)
    # Separate push button, gasket and downward-facing aerator with dark core.
    _turned(mesh,IRON,tap,"x",[(.127,.016),(.130,.016)])
    _turned(mesh,CHROME,tap,"x",[(.130,.014),(.140,.014),(.142,.012)])
    _turned(mesh,CHROME,(.181,0,.96),"z",[(-.047,.011),(-.049,.011),(-.049,.016),
                                         (-.045,.017),(-.036,.017),(-.034,.014),
                                         (-.010,.014)],caps=(False,False))
    _turned(mesh,IRON,(.181,0,.96),"z",[(-.047,.011),(-.045,.011)],caps=(True,False))
    save("font_valles",mesh,"metal")


def drain():
    from make_streets import save, xyz
    from make_trees import triangle
    mesh = []
    _post(mesh, IRON, [(-.021,.385,.115,.027),(.006,.385,.115,.027),
                       (.008,.382,.112,.025)])
    _post(mesh, "forja_parc", [(.007,.372,.101,.020),(.009,.372,.101,.020)])
    # The silver tops of the shallow herringbone ribs sit within the dark casting.
    # Their short sides are hidden behind the rim and the central join.
    for i in range(19):
        x = -.334+i*.035
        center = [xyz(x+.034,0,.010),xyz(x+.023,0,.010)]
        for side in (-1,1):
            a,b = center[::side]
            c,d = [xyz(x+dx,side*.091,.0091) for dx in (-.018,-.007)][::side]
            triangle(ZINC,(a,c,b),((0,0),(.01,.1),(.01,0)),mesh)
            triangle(ZINC,(a,d,c),((0,0),(0,.1),(.01,.1)),mesh)
    for x in (-.359,.359):
        for y in (-.077,.077):
            _turned(mesh,ZINC,(x,y,0),"z",[(.008,.0055),(.011,.0055)],6)
    # Pavement is still visible through the translucent damp edge.
    pts = [xyz(x,y,.0028) for x,y in ((-.595,-.393),(.595,-.393),(.595,.393),(-.595,.393))]
    triangle("font_humida",pts[:3],((0,0),(1,0),(1,1)),mesh)
    triangle("font_humida",(pts[0],pts[2],pts[3]),((0,0),(1,1),(0,1)),mesh)
    save("reixa_font",mesh,"metal")


if __name__=="__main__":
    from make_trees import compile_models
    finishes()
    fountain()
    drain()
    compile_models(names=("font_valles","reixa_font"))
