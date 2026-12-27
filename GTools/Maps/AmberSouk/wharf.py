"""Raised boatyard, with a half-planked trading dhow on the launching ways."""
from math import cos, pi, sin
from west import _beam


def _quay(t, x, y, w, d, h):
    t.frame(x, y)
    t.box(0, 0, -.08, w, d, h+.08, 'rock', top='grout')
    for k in range(4):
        a = k*pi/2
        length, depth = (w, d) if not k%2 else (d, w)
        t.frame(x+sin(a)*depth/2, y-cos(a)*depth/2, 0, a)
        t.box(0, .03, 0, length, .24, .54, 'stone')
        t.box(0, .29, h-.34, length, .71, .42, 'limestone', top='shell')
        n = round(length/4.7)
        for i in range(n):
            u = length*((i+.5)/n-.5)
            t.box(u, -.035, .05, .44, .27, h+.32, 'walnut', top='oak')
            for z in (.54, h-.59, h+.07):
                t.box(u, -.039, z, .48, .32, .15, 'iron')
            if i:
                v = u-length/(2*n)
                for j in range(4):
                    t.front(v, .55+j*(h-.93)/4, length/n-.45, (h-.93)/4-.024,
                            .023, ('ochre','rock','stain')[(i+j)%3])
        if k in (1, 2):
            # A painted anchor on each street-facing wall. The plinth remains solid.
            u = length/(2*n) if n%2 else 0
            t.front(u, .52, 3.17, 2.91, .058, 'ocean')
            t.front(u, .58, 3.05, 2.79, .061, 'teal')
            t.front(u, 1.12, .17, 1.56, .079, 'chalk')
            t.front(u, 2.27, 1.28, .16, .08, 'chalk')
            for j in range(12):
                a, b = pi*j/6, pi*(j+1)/6
                t.face([(u+r*cos(f),-.085,2.8+r*sin(f)) for f,r in
                        ((a,.17),(a,.31),(b,.31),(b,.17))], 'gold')
            for s in (-1, 1):
                _beam(t, (u,-.098,1.08), (u+s*.91,-.098,1.56), .16, 'chalk')
                t.face([(u+s*.56,-.108,1.66), (u+s*.98,-.108,1.35),
                        (u+s*1.11,-.108,1.98)][::s], 'chalk')


def _dhow(t):
    # Each station describes stern-to-bow position, half-beam, keel and rail elevations.
    stations = [(-12,2.35,1.6,4.5), (-10.5,3.05,1.03,4.22), (-9,3.61,.78,4.03),
                (-7,4.09,.74,3.85), (-5,4.42,.74,3.72), (-3,4.60,.74,3.64),
                (-1,4.65,.74,3.6), (1,4.56,.74,3.63), (3,4.33,.74,3.71),
                (5,3.98,.74,3.86), (7,3.39,.74,4.03), (9,2.65,.89,4.27),
                (11,1.67,1.46,4.55), (12.6,.78,2.55,4.83), (13.7,.09,4.16,5.04)]
    section = [(0,0), (.43,.12), (.72,.29), (.88,.47), (.96,.66), (1,.83), (1,1)]

    def hull(i, j, s, inset=0):
        y, width, base, rail = stations[i]
        u, v = section[j]
        return (s*u*(width-inset), y, base+v*(rail-base))

    # The rails and sheer strakes run through to the stem. The incomplete
    # starboard skin reveals frames and a continuous keelson from overhead.
    for i, (y, width, base, rail) in enumerate(stations):
        if i:
            _beam(t, hull(i-1,0,1), hull(i,0,1), .48, 'walnut')
        for s in (-1, 1):
            for j in range(6):
                if 0 < i < 14:
                    _beam(t, hull(i,j,s,.105), hull(i,j+1,s,.105), .255, 'cedar')
                if not i or (3 < i < 12 and (2 if s == 1 else 4) <= j < 5):
                    continue
                c = ('timber','oak','walnut','timber','teal','ocean')[j]
                t.face([hull(i-1,j,s), hull(i,j,s), hull(i,j+1,s), hull(i-1,j+1,s)][::s],
                       c, two_sided=True)
            if i:
                for j, weight, color in ((5,.108,'chalk'), (6,.24,'brass')):
                    _beam(t, hull(i-1,j,s), hull(i,j,s), weight, color)
        if i in (0, 14):
            for j in range(6):
                t.face([hull(i,j,-1), hull(i,j,1), hull(i,j+1,1), hull(i,j+1,-1)]
                       [::1 if i == 0 else -1] if j else
                       [hull(i,0,1),hull(i,1,1),hull(i,1,-1)][::1 if i == 0 else -1], 'timber')
        if 2 <= i <= 11:
            # Chocks, transverse sleepers and diagonal shores under the turn of the bilge.
            t.box(0, y, .115, 2*(width+1.36), .44, .28, 'timber', top='oak')
            t.box(0, y, .39, 1.31, .58, base-.39, 'blackwood')
            for s in (-1,1):
                _beam(t, (s*(width+1.08),y,.34), hull(i,3,s), .25, 'walnut')
                t.box(s*(width+1.12), y, .39, .57, .5, .24, 'iron')
        if i in (3, 6, 10, 12):
            t.box(0, y, rail-.43, width*2-.12, .38, .29, 'oak', top='straw')

    # A finished quarterdeck, with a framed hatch. The main mast lies on trestles.
    for i in (0,1,2,11,12,13):
        for s in (-1,1):
            for j in range(4):
                def deck(k, f):
                    y, width, _, rail = stations[k]
                    return (s*width*f/4, y, rail-.21)
                t.face([deck(i,j),deck(i,j+1),deck(i+1,j+1),deck(i+1,j)][::s],
                       'oak' if j%2 else 'cedar')
    t.box(0,-9.68,3.79,2.79,2.5,.46,'walnut',top='blackwood')
    for i in range(7):
        t.box((i-3)*.365,-9.68,4.25,.32,2.26,.105,'timber')
    for s in (-1,1):
        t.box(0,-9.68+s*.78,4.36,2.88,.13,.048,'bronze')
        _beam(t, (0,15.55,5.35), hull(12,6,s), .055, 'straw')
        t.box(s*1.5,0,.018,.39,29,.15,'blackwood',top='iron')
    _beam(t, (0,10,4.28), (0,15.7,5.44), .31, 'timber')
    t.lathe(0,-1,[(1,.41),(3.57,.34),(4.93,.31)],'walnut',12)
    t.lathe(0,-1,[(4.55,.34),(4.84,.34)],'straw',12)
    for f in (0,1,2):
        def flag(k, v):
            return (k*.91, -1+.22*sin(k*2), 4.94-.11*k-v*(1.22-.31*k))
        t.face([flag(f,0),flag(f,1),flag(f+1,1),flag(f+1,0)], 'red', two_sided=True)


def _sail_loft(t):
    # Three open bays inside the workyard, with brass-edged ribbed roofs.
    t.box(0,0,.02,5.9,13.7,.23,'walnut',top='timber')
    t.box(-2.77,0,.25,.26,13.45,2.91,'clay')
    for y in (-6.5,-2.17,2.17,6.5):
        t.box(0,y,2.95,5.83,.23,.23,'oak')
        for s in (-1,1):
            t.box(s*2.76,y,.24,.29,.29,2.76,'walnut')
            _beam(t,(s*2.74,y,3.1),(0,y,4.48),.22,'cedar')
            _beam(t,(s*2.74,y,2.15),(s*1.86,y,3.01),.16,'timber')
    t.box(0,0,4.51,.29,14.22,.21,'brick',top='honey')
    for s in (-1,1):
        for j in range(7):
            a, b = 2*j-7, 2*j-5
            t.face([(0,a,4.62),(s*3.11,a,3.07),(s*3.11,b,3.07),(0,b,4.62)][::s],
                   'redtile', two_sided=True)
        t.box(s*3.11,0,2.93,.13,14,.17,'bronze')
    for y in (-4.3,0,4.3):
        t.box(.77,y,.26,1.17,3.09,.87,'oak',top='straw')
        t.lathe(1.95,y,[(.25,.4),(.77,.46),(1.24,.38)],'timber',10)
        t.lathe(1.95,y,[(1.05,.42),(1.14,.42)],'iron',10)


def build(b, t):
    x, y, w, d, h = (b[k] for k in ('x','z','w','d','h'))
    _quay(t,x,y,w,d,h)
    t.frame(x,y,h,.19)
    t.box(0,0,.003,12.9,29,.106,'shadow',top='stone')
    _dhow(t)
    t.frame(x-w/2+4.1,y-6.4,h)
    _sail_loft(t)
    t.frame(x,y,h)
    # Bound bundles of long planks and a tapered mast laid alongside the slip.
    for u,v,length,tiers in ((-w/2+3.37,8.14,10,5),(w/2-3.34,6,13,4),(w/2-3.2,-8.7,8,3)):
        for i in range(tiers):
            for j in range(5):
                t.box(u+.59*(j-2),v+.11*((j+i)%3),.03+i*.31,.56,length,.29,
                      ('oak','cedar','timber')[(j+2*i)%3])
        for s in (-1,1):
            t.box(u,v+s*length*.32,.01,3.03,.18,tiers*.31+.05,'iron')
    for v in (-7,6):
        for s in (-1,1):
            _beam(t,(9+s*.89,v,.02),(9-s*.28,v,1.42),.23,'walnut')
    _beam(t,(9,-13,1.39),(9,13,1.39),.45,'cedar')
    for v in (-10,-9.44,9.44,10):
        t.box(9,v,1.13,.52,.17,.52,'bronze')
    t.frame()
