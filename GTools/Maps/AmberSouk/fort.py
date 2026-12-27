"""Sandstone citadel and enclosed drill court on the north-west ridge."""
from math import cos, pi, sin, sqrt, tau
from random import Random


def _gate(t):
    # A sealed timber portcullis, with a recessed arch and individually cut voussoirs.
    r, spring = 2.04, 2.11
    t.front(0, .01, 2*r, spring, .081, 'blackwood')
    for j in range(17):
        a, b = j*pi/17, (j+1)*pi/17
        t.face([(0,-.081,spring), (r*cos(a),-.081,spring+r*sin(a)),
                (r*cos(b),-.081,spring+r*sin(b))], 'blackwood')
        outer = r+(.54 if j == 8 else .36)
        t.face([(cos(u)*s,-.089,spring+sin(u)*s)
                for u,s in ((a,r),(a,outer),(b,outer),(b,r))], ('shell','sand','chalk')[j%3])
    for j in range(16):
        u = (j-7.5)*r/8
        height = spring+sqrt(max(0, r*r-(abs(u)+r/16)**2))
        t.front(u, .03, .236, height-.045, .097, 'timber' if j%3 else 'oak')
    for side in (-1, 1):
        for j in range(5):
            t.box(side*(r+.18), -.035, j*spring/5, .36, .12, spring/5-.012, 'sand' if j%2 else 'shell')
        for z in (.38, 1.14, 2.01, 2.83):
            width = 1.96 if z < 2.1 else 1.76
            t.box(side*(width/2+.04), -.106, z, width, .051, .156, 'iron')
            for j in range(4):
                t.front(side*(.16+j*.47), z+.045, .063, .063, .136, 'brass')
        t.box(side*.086, -.118, .027, .095, .054, 3.95, 'charcoal')
        t.box(side*2.9, -.035, 0, .73, .28, 4.87, 'amber')
        t.box(side*2.9, -.033, 4.58, .85, .37, .29, 'shell')
    t.box(0, -.153, 1.34, 3.55, .105, .235, 'walnut', top='cedar')
    for side in (-1,1):
        t.front(side*1.33, 1.29, .16, .33, .211, 'bronze')


def _wall(t, length, h, side, rng):
    # Battered piers, lower courses, arrow loops and a sand-coloured wall walk.
    t.box(0, .018, .02, length-.03, .21, .57, 'stone')
    t.front(0, .59, length-.06, .13, .086, 'ochre')
    t.front(0, h-.61, length-.08, .18, .045, 'clay')
    t.front(0, h-.43, length-.08, .08, .05, 'shell')
    for s in (-1, 1):
        for j in range(7):
            span = rng.uniform(.62,1.06)
            t.front(s*(length-span)*.5, .74+j*.45, span, .433, .069, rng.choice(('sand','amber','honey')))
        for u in (length*.245, length*.39):
            t.box(s*u, .027, .04, .77, .33, 1.08, 'rock')
            t.box(s*u, .012, 1.12, .58, .24, h-1.29, 'honey')
            t.box(s*u, -.01, h-.52, .69, .28, .27, 'shell')
        for u in (length*.163, length*.323):
            t.front(s*u, 1.86, .39, 1.18, .025, 'clay')
            t.front(s*u, 1.95, .158, .98, .032, 'blackwood')
            t.front(s*u, 2.46, .32, .12, .034, 'blackwood')
    t.box(0, .99, h-.09, length-4.5, 1.98, .42, 'honey', top='paving')
    t.box(0, .24, h+.33, length-5.4, .48, .45, 'sand', top='shell')
    count = round((length-6.2)/1.89)
    for j in range(count):
        u = (j-(count-1)*.5)*(length-6.2)/count
        if side == 0 and abs(u) < 3.25:
            continue
        t.box(u, .26, h+.78, 1.05, .50, .56, 'amber')
        t.box(u, .26, h+1.34, .87, .48, .14, 'shell')
    if side == 0:
        _gate(t)
        t.box(0, 1.42, h+.29, 6.5, 2.84, .78, 'honey', top='ochre')
        for j in (-2,-1,0,1,2):
            t.box(j*1.37, .34, h+1.07, .88, .67, .68, 'sand', top='chalk')
    else:
        # Swallowtail standards on the blind flanks.
        for s in (-1, 1):
            u = 2.15*s
            t.box(u, -.093, h-.21, 2.02, .14, .115, 'bronze')
            for k in (-1,1):
                t.face([(u,-.105,h-.2), (u,-.128,1.69), (u+k*.74,-.126,1.06),
                        (u+k*.74,-.105,h-.2)][::k], 'wine')
            t.front(u, 2.15, 1.23, 1.37, .14, 'rug')


def _flag(t, x, y, z):
    top = 8.77
    t.lathe(x,y,[(z,.102),(top,.052),(top+.048,.098),(top+.178,.012)], 'brass', 9)

    def cloth(f, v):
        return (x+2.51*f, y+.32*f+.24*sin(2.45*pi*f),
                top-.11-v*(1.16-.28*f)-.24*f+.09*sin(f*tau))
    for j in range(9):
        a, b = j/9, (j+1)/9
        for u, v, tint in ((0,.13,'gold'),(.13,.89,'red'),(.89,1,'sun')):
            t.face([cloth(a,u),cloth(a,v),cloth(b,v),cloth(b,u)], tint, two_sided=True)


def _tower(t, x, y, h, radius, cap, index):
    r = radius
    t.lathe(x,y,[(h-.01,r), (h+.38,r), (h+.79,r-.27), (cap-.47,r-.28),
                 (cap-.25,r), (cap,r)], 'amber', 24)
    t.lathe(x,y,[(cap-.45,r-.18), (cap-.26,r+.035), (cap-.12,r+.035)], 'shell', 24)
    t.band(x,y,cap+.009,r-.48,r,'chalk',24)
    t.band(x,y,cap+.01,.32,r-.48,'ochre',24)
    # Wedge-shaped merlons follow the drum rather than overhanging the corners.
    for j in range(12):
        a, b = j*pi/6, j*pi/6+.29
        def level(z):
            return [(x+s*cos(u),y+s*sin(u),z) for u,s in ((a,r-.52),(a,r),(b,r),(b,r-.52))]
        lower, upper = level(cap+.006), level(cap+.66)
        t.face(upper, 'chalk')
        for i in range(4):
            t.face([lower[i-1],lower[i],upper[i],upper[i-1]], 'sand')
        if j%2 == 0:
            u = a+.14
            t.face([(x+(r-.235)*cos(u+s),y+(r-.235)*sin(u+s),z)
                    for s,z in ((-.036,cap-1.35),(.036,cap-1.35),(.036,cap-.62),(-.036,cap-.62))], 'shadow')
    if index in (0, 2):
        t.lathe(x,y,[(cap+.012,.67),(cap+.22,.51),(cap+.33,.3)], 'stone', 8)
        _flag(t,x,y,cap+.32)
    elif index == 1:
        t.star(x,y,cap+.021,1.85,'rug')
        t.star(x,y,cap+.031,1.34,'gold')
        t.star(x,y,cap+.042,.96,'redtile')
    else:
        t.box(x,y,cap+.012,2.36,1.96,.12,'blackwood')
        for i in range(7):
            t.rect(x+(i-3)*.31,y,cap+.14,.296,1.82,'timber')
        for s in (-1,1):
            t.rect(x,y+s*.61,cap+.15,2.35,.14,'bronze')


def _shade(t, w, d, colors):
    # Stitched panels on a raised ridge rope, curved under their own weight.
    for s in (-1,1):
        for p in (-1,0,1):
            top = 3.25 if p == 0 else 2.43
            t.lathe(p*w/2,s*d/2,[(0,.096),(top,.08),(top+.11,.015)], 'walnut', 8)

    def canvas(u,v):
        return (w*(u-.5), d*(v-.5), 2.33+.82*(1-abs(2*u-1))-.49*sin(pi*v)-.13*abs(sin(2*pi*u)))
    for i, color in enumerate(colors):
        low, high = i/len(colors), (i+1)/len(colors)
        for j in range(8):
            a,b = j/8,(j+1)/8
            t.face([canvas(a,low),canvas(b,low),canvas(b,high),canvas(a,high)], color, two_sided=True)
        for k in (0,1):
            a,b = canvas(k,low),canvas(k,high)
            t.face([a,b,(b[0],b[1],b[2]-.21),(a[0],a[1],a[2]-.21)], 'gold', two_sided=True)


def _court(t, x, y, w, d, h):
    t.frame(x,y,h)
    # Sparring circle, scuffed chalk and a broad stone approach to the south gate.
    t.lathe(1,-1,[(.005,5.62),(.042,5.61)], 'dust', 48)
    for r, width, color in ((5.38,.17,'chalk'),(4.98,.095,'clay'),(1.92,.09,'shell')):
        t.band(1,-1,.05,r-width,r,color,56)
    for i in range(8):
        a = i*pi/4
        t.rect(1+5.03*cos(a),-1+5.03*sin(a),.057,.47,.27,'brick',a)
    t.star(1,-1,.051,1.56,'stain')
    t.star(1,-1,.056,1.1,'chalk')
    for s in (-1,1):
        t.rect(1+s*3,-1,.052,.12,2.31,'chalk')
    for j in range(7):
        t.rect(0,-d/2+3.48+j*.88,.016,3.23,.855,'limestone' if j%2 else 'paving')

    # West grandstand and smaller angled shelter on the far side.
    t.frame(x-w/2+6.3,y+.6,h)
    for j in range(3):
        t.box(-2.35+j*.91,0,0,.84,9,.77-j*.19,'walnut',top='cedar')
    _shade(t,6.5,12.3,['wine','gold','red','rug','wine','red','wine','rug','red','gold','wine'])
    t.frame(x+.61,y+d/2-6.18,h,pi/2+.09)
    t.rect(0,0,.02,3.94,8.15,'rug')
    _shade(t,4.45,9.28,['cedar','chalk','shell','chalk','adobe','chalk','shell','chalk','cedar'])

    # Freestanding straw archery butts, with the targets facing into the court.
    for u,v,a in ((w/2-5.43,-4.79,-.73),(w/2-4.36,.74,-1.72),(w/2-6.27,5.44,-2.08)):
        t.frame(x+u,y+v,h,a)
        for s in (-1,1):
            t.box(s*.41,.21,0,.135,.14,1.82,'walnut')
            t.box(s*.41,.33,0,.21,1.28,.12,'timber')
        for k,(r,tone) in enumerate(((.94,'straw'),(.78,'brick'),(.59,'chalk'),(.43,'red'),(.22,'sun'))):
            t.face([(r*cos(j*tau/16),-.016*k,1.37+r*sin(j*tau/16)) for j in range(16)], tone, two_sided=True)


def build(b,t):
    x, y, w, d, h = (b[k] for k in ('x','z','w','d','h'))
    rng = Random(b['name'])
    t.frame(x,y)
    t.box(0,0,0,w,d,h,'sand',top='straw')
    for k in range(4):
        a = k*pi/2
        length, depth = (w,d) if k%2 == 0 else (d,w)
        t.frame(x+depth*.5*sin(a),y-depth*.5*cos(a),0,a)
        _wall(t,length,h,k,rng)
    t.frame(x,y)
    for i,(sx,sy,r,cap) in enumerate(((-1,-1,3.26,7.12),(1,-1,3.02,6.64),
                                       (1,1,3.77,7.35),(-1,1,2.87,6.49))):
        _tower(t,sx*(w/2-r),sy*(d/2-r),h,r,cap,i)
    _court(t,x,y,w,d,h)
    t.frame()
