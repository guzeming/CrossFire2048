"""The enclosed dyers' court. All workshop details sit on a single solid parcel."""
from math import cos, pi, sin, tau
from random import Random


def _street(t, length, h, side):
    bays = round(length/5.9)
    step = (length-.48)/bays
    for i in range(bays+1):
        p = (i-bays*.5)*step
        t.box(p,-.025,.02,.42,.18,h-.19,'shell')
        t.box(p,-.047,.035,.47,.23,.63,'limestone')
        t.box(p,-.05,h-.47,.52,.24,.21,'chalk')
        if i == bays:
            break
        u = p+step*.5
        t.front(u,.04,step-.4,.52,.012,'rock')
        t.front(u,.56,step-.4,.08,.016,'sand')
        if i == (bays//3 if side%2 else bays//2):
            # Heavy closed indigo gates with white stone jambs and a timber lintel.
            t.front(u,.025,3.37,3.08,.019,'teal')
            t.arch(u,.04,1.04,1.67,'glass')
            for s in (-1,1):
                t.front(u+s*1.46,.16,.32,2.81,.023,'pattern')
                t.box(u+s*1.8,-.066,0,.23,.23,3.09,'white')
            t.box(u,-.085,3.07,4.12,.29,.19,'walnut',top='cedar')
        elif (i+side)%3 == 0:
            # Cloth samples hang from pegs against the wall, clear of the street.
            t.box(u,-.063,2.84,3.93,.16,.135,'walnut')
            for j, tint in enumerate(('lapis','bluetile','felt')):
                q = u+(j-1)*1.05
                z = .78+.23*((i+j)%3)
                t.front(q,z,.96,2.84-z,.09,tint)
                t.front(q,z+.13,.96,.125,.097,'pattern')
                t.front(q,z+.32,.96,.028,.099,'sun')
        else:
            for s in (-1,1):
                q = u+s*.97
                t.front(q,1.24,1.26,1.28,.025,'glass')
                for j in range(5):
                    t.front(q,1.31+.232*j,1.23,.16,.036,'door' if side%2 else 'oak')
                t.box(q,-.045,1.13,1.52,.22,.115,'white')
            t.box(u,-.07,2.55,3.83,.234,.13,'walnut')
        for j in (-1,0,1):
            t.box(u+j*.42,-.09,h-.33,.145,.25,.14,'timber')


def _shop(t, x1, x2, y1, y2, z, tint, trim):
    """Stepped adobe roof, tiled parapet and slatted roof vent."""
    x, y, w, d = (x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1
    t.box(x,y,0,w,d,z-.19,tint)
    t.box(x,y,z-.19,w+.13,d+.13,.19,'chalk',top='dust')
    for s in (-1,1):
        t.box(x,y+s*(d/2-.13),z,w,.26,.24,tint,top='chalk')
        t.box(x+s*(w/2-.13),y,z,.26,d-.52,.24,tint,top='chalk')
        t.box(x,y+s*(d/2-.42),z,w-.52,.31,.014,trim)
    n = round(w/1.44)
    for i in range(n):
        u = x1+w*(i+.5)/n
        for wall in (y1,y2):
            t.box(u,wall,z-.4,.15,.48,.16,'walnut')
            t.box(u,wall,z-.99,.54,.04,.4,'shutter')
    t.box(x,y,z,2.74,1.79,.21,'shell',top='blackwood')
    for i in range(9):
        t.box(x+(i-4)*.31,y,z+.21,.17,1.84,.085,'oak')
    if d > 12:
        for s in (-1,1):
            v = y+s*d*.29
            t.box(x,v,z,w-.97,3.52,.06,'walnut')
            for i in range(12):
                t.box(x,v+(i-5.5)*.284,z+.06,w-.86,.206,.085,'cedar' if i%3 else 'oak')
            t.rect(x+.32*s,v,z+.152,1.51,3.11,trim,.04*s)


def _vat(t, x, y, r, pigment, rng):
    # Stepped, lime-washed masonry lip around a recessed liquid surface.
    z = rng.uniform(.48,.78)
    t.lathe(x,y,[(0,r),(.19,r*.985),(z-.11,r*.94)],'rock',18)
    t.lathe(x,y,[(z-.11,r*.94),(z-.04,r*.96),(z,r*.93),(z,r*.79),(z-.085,r*.79)],'marble',18)
    t.face([(x+r*.79*cos(i*tau/18),y+r*.79*sin(i*tau/18),z-.065) for i in range(18)],pigment)
    t.band(x,y,z-.059,r*.70,r*.72,'stain',6,.7,1.34)
    if rng.random() < .2:
        t.box(x,y,z,.103,r*2.11,.08,'timber',rng.uniform(-.68,.68))


def _rack(t, length, palette):
    """Two rails carry broad hanks of cloth with a sag and a loose fringed end."""
    for s in (-1,1):
        for i in (-1,0,1):
            t.box(i*(length/2-.11),s*1.22,0,.15,.16,2.42,'walnut')
        t.box(0,s*1.22,2.41,length+.42,.12,.12,'oak')
    for i, color in enumerate(palette):
        left = length*(i/len(palette)-.5)+.08
        right = left+length/len(palette)-.16
        def strip(k, q):
            u = left+(right-left)*q
            ripple = .049*sin(q*5*pi+i)
            if k < 0:
                return u, -1.36-.25*abs(k)/3+ripple, 2.5+k*(.47-.055*(i%3))+.04*sin(q*pi)
            return u, 1.32*(k/3-1), 2.58-(.43+.1*(i%3))*sin(pi*k/6)+ripple
        for k in range(-3,6):
            for j in range(5):
                t.face([strip(k,j/5),strip(k,(j+1)/5),strip(k+1,(j+1)/5),strip(k+1,j/5)],
                       'pattern' if k == -3 else color, two_sided=True)


def build(b, t):
    x, y, w, d, h = (b[k] for k in ('x','z','w','d','h'))
    rng = Random(b['name'])
    t.frame(x,y)
    t.box(0,0,-.05,w,d,h-.11,'salt')
    t.box(0,0,h-.16,w+.18,d+.18,.16,'white',top='ochre')
    for k in range(4):
        a = k*pi/2
        length, span = (w,d) if k%2 == 0 else (d,w)
        t.frame(x+sin(a)*span/2,y-cos(a)*span/2,0,a)
        _street(t,length,h,k)
        t.box(0,.18,h,length-(.72 if k%2 else 0),.36,.44,'shell',top='white')

    # Each workshop has a different footprint. The narrow gaps are roof gutters.
    t.frame(x,y,h)
    W, D = w/2-.77, d/2-.77
    for shop in [
        (-W,-3.7,17.8,D,3.08,'adobe','redtile'),
        (-3.5,6.1,19.52,D-.75,1.86,'salt','bluetile'),
        (6.35,W,17.42,D,2.41,'honey','redtile'),
        (-W,-9.04,-.82,17.5,1.82,'sand','bluetile'),
        (8.97,W,1.4,17.12,2.81,'salt','bluetile'),
        (-W,-5.49,-D,-18.3,2.68,'amber','redtile'),
        (-5.24,1.62,-D+.62,-19.62,1.58,'shell','redtile')
    ]:
        _shop(t,*shop)
    for u, v, z in [(-W+1.6,D-1.63,3.08), (W-1.78,D-1.64,2.41), (-W+1.72,-D+1.84,2.68)]:
        t.lathe(u,v,[(z,.68),(z+.35,.47),(z+.81,.42),(z+.92,.54)],'clay',10)
        t.lathe(u,v,[(z+.92,.55),(z+1.02,.55)],'chalk',10)
        t.rect(u,v,z+1.028,.59,.59,'shadow')

    # Cool indigo and copper dyes share the north yard. The smaller south
    # crescent is for saffron and madder, separated by the crosswise drying loft.
    for v, first, shades in [
        (10.64,-5.77,('lapis','lapis','teal','felt')),
        (7.28,-7.31,('ocean','lapis','teal','turquoise','felt')),
        (3.97,-5.82,('ocean','bluetile','teal','felt')),
        (.68,-3.81,('bluetile','teal','aqua')),
        (-8.27,-8.16,('brick','wine','brick','clay','saffron')),
        (-11.59,-10.03,('wine','brick','adobe','saffron','gold')),
        (-14.96,-8.26,('brick','clay','saffron'))
    ]:
        for i, color in enumerate(shades):
            u = first+i*3.53+rng.uniform(-.08,.08)
            _vat(t,u,v-.039*u+rng.uniform(-.1,.1),rng.uniform(1.37,1.64),color,rng)

    for u,v,size in [(-W+2.58,-3.62,.91),(-9.61,-2.21,.68),
                     (W-2.69,-18.31,.89),(5.36,-17.48,.75),(-6.71,15.14,.87),(6.57,15.39,.74)]:
        t.lathe(u,v,[(0,1.36),(.23,1.29)],'limestone',12)
        t.lathe(u,v,[(.23,1.08),(.24,1.08)],'brown',12)
        t.palm(u,v,.22,size)
    for u,v in [(-7.63,-2.08),(-7.67,-3.14),(6.6,-14.61),(7.01,-15.65),(-4.13,17.09),(3.15,17.27)]:
        t.pot(u,v,0,.32)
    t.medallion(3.04,-16.92,.012,1.89)
    t.star(3.04,-16.92,.018,1.25,'stain')
    for u,v,angle,length,palette in [
        (0,15.07,.024,9.27,('ocean','lapis','felt','chalk')),
        (0,-3.81,-.059,14.38,('teal','felt','salt','straw','saffron','clay')),
        (11.07,-7.44,pi/2,13.68,('brick','adobe','straw','shell','salt')),
        (7.94,-D+2.87,.035,10.73,('salt','salt','bluetile','teal'))
    ]:
        t.frame(x+u,y+v,h,angle)
        _rack(t,length,palette)
    t.frame(x,y)
