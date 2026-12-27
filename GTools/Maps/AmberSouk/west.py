"""The bonded warehouses and steam derrick of the west loading yard."""
from math import ceil, cos, pi, sin, tau
from random import Random
from mathutils import Vector


def _beam(t, start, end, width, color):
    """Square section timber, strut or cable, in the current parcel frame."""
    p, q = Vector(start), Vector(end)
    axis = (q-p).normalized()
    normal = Vector((0, 0, 1) if abs(axis.z) < .95 else (0, 1, 0))
    a = axis.cross(normal).normalized() * (width/2)
    b = axis.cross(a)
    rim = [-a-b, a-b, a+b, -a+b]
    t.face([q+r for r in rim], color)
    t.face([p+r for r in reversed(rim)], color)
    for i, r in enumerate(rim):
        s = rim[i-1]
        t.face([p+s, p+r, q+r, q+s], color)


def _loading_door(t, x, w, h):
    # Recessed steel slats, roller housing and striped guards, all nearly flush.
    t.front(x, .02, w+.24, h+.09, .034, 'charcoal')
    n = ceil(h/.16)
    for i in range(n):
        z = .035+i*h/n
        t.front(x, z, w, h/n-.009, .056, 'iron')
        t.front(x, z+h/n-.039, w, .022, .058, 'grout')
    t.box(x, -.072, h, w+.44, .19, .23, 'bronze', top='brass')
    for side in (-1, 1):
        u = x+side*(w/2+.08)
        t.box(u, -.052, .01, .14, .14, h-.01, 'charcoal')
        for j in range(4):
            z = .07+j*.28
            t.face([(u-.072,-.126,z), (u+.072,-.126,z+.08),
                    (u+.072,-.126,z+.21), (u-.072,-.126,z+.13)], 'gold')
        t.box(x+side*w*.3, -.082, .61, .32, .068, .06, 'brass')
    t.front(x, .09, w, .13, .069, 'brick')


def _timber_panel(t, x, w, h):
    t.front(x, .49, w, h-.78, .024, 'blackwood')
    for i in range(9):
        t.front(x+w*((i+.5)/9-.5), .54, w/9-.02, h-1.01, .04, 'timber' if i%3 else 'oak')
    for side in (-1, 1):
        _beam(t, (x-side*w*.47,-.083,.58), (x+side*w*.47,-.083,h-1.48), .115, 'walnut')
    t.front(x, h-1.39, w-.13, .83, .06, 'glass')
    for i in range(6):
        t.front(x+w*(i-2.5)/6, h-1.38, .048, .83, .071, 'brass')
    for z in (.48, h-1.48, h-.53):
        t.box(x, -.077, z, w, .15, .12, 'walnut', top='cedar')


def _depot(t, x, y, w, d, h):
    # Align long ridges with the parcel. End walls thus face different streets.
    angle = 0 if w >= d else pi/2
    length, span = max(w, d), min(w, d)
    rise = min(2.12, span*.203)
    ridge, edge = h+rise, span/2+.16
    t.frame(x, y, 0, angle)
    t.box(0, 0, -.04, length, span, h+.04, 'adobe', top='shadow')
    t.box(0, 0, .02, length+.04, span+.04, .43, 'stone')
    t.box(0, 0, h-.22, length+.11, span+.1, .22, 'walnut')
    for k in range(4):
        a = angle+k*pi/2
        u, v = (length, span) if k%2 == 0 else (span, length)
        t.frame(x+sin(a)*v/2, y-cos(a)*v/2, 0, a)
        n = max(1, round(u/4.5))
        bay = (u-.42)/n
        for i in range(n+1):
            p = (i-n/2)*bay
            t.box(p, -.029, .03, .23, .16, h-.09, 'brick')
            t.box(p, -.048, .04, .29, .18, .59, 'rock')
            if i == n:
                break
            if k%2 or i%3 == 1:
                _timber_panel(t, p+bay/2, bay-.29, h)
            else:
                _loading_door(t, p+bay/2, bay-.76, h-.81)
                t.lamp(p, h-1.1)
        if k%2:
            t.face([(-u/2,0,h), (u/2,0,h), (0,0,ridge)], 'clay')
            for sign in (-1, 1):
                _beam(t, (0,-.067,ridge), (sign*edge,-.067,h), .16, 'walnut')
                _beam(t, (sign*u*.25,-.058,h), (0,-.058,ridge-.12), .11, 'timber')
            t.front(0, h+.03, 1.04, rise*.57, .084, 'charcoal')
            for j in range(5):
                t.front(0, h+.06+j*rise*.105, 1.07, .053, .094, 'cedar')

    # Battened tile courses, skylights with raised mullions and twin chimney cowls.
    t.frame(x, y, 0, angle)
    half = length/2+.15
    bays = ceil(length/3.5)
    for side in (-1, 1):
        def roof(u, f, dz=0):
            return (u, side*edge*f, ridge-f*rise+dz)

        for i in range(bays):
            a, b = half*(2*i/bays-1), half*(2*(i+1)/bays-1)
            for j in range(3):
                f, g = j/3, (j+1)/3
                t.face([roof(a,f), roof(b,f), roof(b,g), roof(a,g)][::side], 'redtile', two_sided=True)
            _beam(t, roof(a,0), roof(a,1), .085, 'brick')
            if i%2 or bays == 1:
                u = (a+b)/2
                t.face([roof(u-.82,.28,.045), roof(u+.82,.28,.045),
                        roof(u+.82,.70,.045), roof(u-.82,.70,.045)][::side], 'glass')
                for dx in (-.82, -.27, .27, .82):
                    _beam(t, roof(u+dx,.28,.09), roof(u+dx,.7,.09), .069, 'bronze')
                for f in (.28, .49, .70):
                    _beam(t, roof(u-.86,f,.09), roof(u+.86,f,.09), .08, 'cedar')
        _beam(t, roof(half,0), roof(half,1), .085, 'brick')
        t.box(0, side*edge, h-.13, half*2, .127, .17, 'bronze')
    t.box(0, 0, ridge-.08, 2*half+.16, .24, .19, 'clay', top='adobe')
    for sign in (-1, 1):
        u, v = -length*.33+sign*.44, edge*.18
        t.lathe(u, v, [(ridge-.6,.245), (ridge+.08,.245), (ridge+.16,.17),
                       (ridge+.57,.17)], 'iron', 10)
        t.lathe(u, v, [(ridge+.44,.205), (ridge+.50,.205)], 'brass', 10)
        t.lathe(u, v, [(ridge+.56,.31), (ridge+.75,.055)], 'bronze', 10)


def _gantry(t, x, y, w, d, h):
    # A solid freight shed, with a warning stripe and a yard sign facing both approaches.
    t.frame(x, y)
    t.box(0, 0, -.04, w, d, h-.12, 'brick')
    t.box(0, 0, h-.16, w, d, .16, 'charcoal', top='stone')
    for k in range(4):
        a = k*pi/2
        u, v = (w, d) if k%2 == 0 else (d, w)
        t.frame(x+sin(a)*v/2, y-cos(a)*v/2, 0, a)
        for s in (-1, 1):
            t.box(s*(u/2-.24), -.018, 0, .33, .115, h, 'iron')
        if k%2:
            _timber_panel(t, 0, u-.95, h)
        else:
            _loading_door(t, -1.22, u*.51, h-.52)
            t.front(2.05, .48, 2.15, 2.15, .05, 'sun')
            t.front(2.05, .57, 1.97, 1.97, .06, 'red')
            t.frame(x+2.05*cos(a), y+2.05*sin(a)-cos(a)*v/2, 0, a)
            t.vertical_letter('A', 1.55, .075, 1.45)

    # Open trusses keep the boom legible from overhead. All moving parts stay
    # within the 8 x 6 m shed, including the counterweight behind the turntable.
    t.frame(x, y, h, -.24)
    t.lathe(-1, 0, [(0,1.63), (.18,1.63), (.39,1.31), (.51,1.31)], 'iron', 24)
    t.lathe(-1, 0, [(.32,1.45), (.44,1.45)], 'brass', 24)
    for j in range(12):
        a = j*tau/12
        t.lathe(-1+1.49*cos(a), 1.49*sin(a), [(.22,.071), (.31,.071)], 'gold', 6)
    t.box(-1.64, 0, .5, 3.52, 2.19, .24, 'bronze', top='brass')
    for i in range(3):
        t.box(-2.93, 0, .75+i*.299, .92, 1.97, .28, 'charcoal', top='iron')
    for s in (-1, 1):
        t.box(-2.93, s*.62, 1.63, .95, .125, .07, 'gold')
        # Splayed mast and the stays supporting the rising lattice jib.
        _beam(t, (-1.91,s*.72,.73), (-1.36,s*.38,5.17), .23, 'brass')
        _beam(t, (-.56,s*.72,.73), (-1.36,s*.38,5.17), .21, 'gold')
        _beam(t, (-3.21,s*.65,1.61), (-1.36,s*.38,5.15), .065, 'iron')
        _beam(t, (-1.36,s*.38,5.15), (3.17,s*.29,4.21), .067, 'charcoal')
        for j in range(4):
            z = 1.18+j*.87
            _beam(t, (-1.89+.11*z,s*(.78-.077*z),z),
                  (-.42-.18*z,s*(.78-.077*z),z+.7), .085, 'bronze')

        def joint(i, upper):
            return (-.89+i*.675, s*(.47-i*.028), 1.71+i*.31+upper*.68)

        for level in (0, 1):
            _beam(t, joint(0,level), joint(6,level), .146, 'gold' if level else 'brass')
        for i in range(6):
            _beam(t, joint(i,i%2), joint(i+1,1-i%2), .095, 'brass')
            u, v, z = joint(i,1)
            _beam(t, (u,0,z), (u,v,z), .11, 'bronze')
    t.box(-1.36, 0, 5.03, .52, 1.03, .31, 'gold')
    t.lathe(-1.36, 0, [(5.34,.135), (5.53,.135), (5.61,.064)], 'orange', 8)
    # Glazed operator's cab, brass edging, and a broad hook on paired cables.
    t.box(-1.29, -.955, .72, 1.41, .85, .62, 'brass')
    t.box(-1.29, -.955, 1.34, 1.38, .84, .99, 'glass')
    for dx in (-.675, 0, .675):
        for s in (-1, 1):
            t.box(-1.29+dx, -.955+s*.415, 1.31, .068, .082, 1.07, 'gold')
    t.box(-1.29, -.955, 2.33, 1.63, .99, .14, 'gold')
    t.box(3.15, 0, 3.51, .37, .79, .80, 'bronze', top='gold')
    for s in (-1, 1):
        _beam(t, (3.15,s*.13,3.54), (3.15,s*.13,1.88), .046, 'charcoal')
    t.box(3.15, 0, 1.57, .47, .42, .39, 'gold')
    path = [(3.15,1.61), (3.15,1.36), (3.35,1.13), (3.22,.91), (2.97,.89), (2.84,1.14)]
    for (u,z), (v,r) in zip(path,path[1:]):
        _beam(t, (u,0,z), (v,0,r), .105, 'iron')


def _quay(t, x, y, w, d, h):
    t.frame(x, y)
    t.box(0, 0, -.1, w, d, h-.12, 'rock')
    for i in range(10):
        t.box(0, (i-4.5)*1.6, h-.22, w+.08, 1.57, .22, 'limestone', top='shell')
    for i in range(-6,8,4):
        t.box(-.84, i, -.06, .53, .54, h+.42, 'walnut', top='timber')
        t.box(-.84, i, h-.13, .56, .57, .13, 'iron')
        t.box(.986, i, 0, .18, .54, h-.23, 'honey')
        t.box(-.84, i, h+.22, .58, .58, .07, 'brass')
        t.lathe(.06, i, [(h,.28),(h+.13,.21),(h+.31,.19),(h+.39,.26),(h+.46,.26)],'iron',10)
    for i in range(4):
        t.box(.79, 0, .6+i*.58, .44, d, .036, 'mud')


def _boat(t, x, y, heading, color):
    t.frame(x, y, 0, heading)
    # Planked lateen skiffs with a curved sheer and a furled sail.
    outline = [(-.75,-3.65),(.75,-3.65),(1.31,-1.7),(1.23,1.4),(.80,2.8),
               (0,4.36),(-.80,2.8),(-1.23,1.4),(-1.31,-1.7)]
    rings = []
    for z, s, c in [(-.04,.73,'walnut'),(.62,.96,color),(.77,1,'chalk'),(.91,1.02,'cedar')]:
        ring = [(u*s,v*s,z+.023*v*v) for u,v in outline]
        if rings:
            prev = rings[-1]
            for i in range(len(ring)):
                t.face([prev[i-1],prev[i],ring[i],ring[i-1]],c)
        rings.append(ring)
    t.face(ring, 'timber')
    for u in (-2.3,-1.1,.1,1.3,2.5):
        t.box(0,u,1.03,.8 if u>2 else 1.86,.27,.13,'cedar')
    t.lathe(0,.7,[(.95,.108),(4.3,.078)],'walnut',8)
    _beam(t,(0,-2.8,2.7),(0,3.4,4.4),.11,'timber')
    _beam(t,(0,-2.6,2.61),(0,3.17,4.18),.27,'chalk')
    _beam(t,(0,.7,4.3),(0,-3.46,1.26),.035,'bronze')
    t.face([(0,.7,4.26),(0,.7,4.92),(.41,-.76,4.51)],color,two_sided=True)


def harbor(t):
    # The canal and piers sit beyond the solid quay. Nothing here enters the navmesh.
    rng = Random(37)
    t.frame()
    t.rect(-79,0,-.009,10,128,'water')
    for i in range(680):
        x,y = rng.uniform(-83.65,-74.35), rng.uniform(-63,63)
        t.rect(x,y,-.006,.03+rng.random()*.12,rng.uniform(.31,1.72),
               rng.choice(('aqua','aqua','turquoise','aqua','white')),.25)
    for y in (-46,-26,2,21,49):
        t.frame(-77.44,y)
        for i in range(20):
            t.box((i-9.5)*.35,0,.29,.338,2.4,.22,rng.choice(('oak','cedar','timber')))
        for u in (-3,0,3):
            for v in (-1.06,1.06):
                t.lathe(u,v,[(-.05,.16),(.91,.16)],'walnut',9)
                t.lathe(u,v,[(.73,.174),(.86,.174)],'straw',9)
    for x,y,a,c in [(-78,-39,.09,'red'),(-80,-20,-.12,'teal'),(-77,-4,3.21,'teal'),
                    (-79,8,-.04,'orange'),(-78,42,3.2,'red'),(-80,55,.03,'teal')]:
        _boat(t, x, y, a, c)
    t.finish('Port','01 Paving',-79,0)


def build(b, tools):
    kind = b['name'].split('_')[0]
    builder = {'Depot': _depot, 'Gantry': _gantry, 'Quay': _quay}[kind]
    builder(tools, *(b[k] for k in ('x', 'z', 'w', 'd', 'h')))
    tools.frame()
