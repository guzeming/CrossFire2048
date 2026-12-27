"""Glazed bathhouse and planted courtyards for the east bank."""
from math import cos, sin, pi, tau
from random import Random


def build(b, tools):
    t = tools
    x, y, w, d, h = (b[k] for k in ('x', 'z', 'w', 'd', 'h'))
    bath = b['name'].split('_')[0] == 'Hammam'
    t.frame(x, y)
    # The solid masonry follows the entire parcel, including the corners.
    t.box(0, 0, -.06, w, d, h-.13, 'salt')
    # A single coping slab replaces the four strips that overlapped the roof and each other.
    t.box(0, 0, h-.19, w+.10, d+.10, .19, 'white', top='marble' if bath else 'white')
    for k in range(4):
        a = k*pi/2
        length, depth = (w, d) if k%2 == 0 else (d, w)
        t.frame(x+sin(a)*depth/2, y-cos(a)*depth/2, 0, a)
        n = round(length/.72)
        for j in range(n):
            u = length*((j+.5)/n-.5)
            t.front(u, .03, length/n-.015, .37, .014, 'limestone')
            t.front(u, h-.59, length/n, .39, .014, 'pattern' if bath else 'bluetile')
        t.front(0, h-.67, length, .075, .016, 'brass')
        if bath:
            t.front(0, .4, length, .57, .015, 'teal')
            t.front(0, .97, length, .08, .016, 'gold')
            n = int(length/5)
            for j in range(-n, n+1):
                u = length*j/(2*n+1)
                if j == 0:
                    t.front(0, .02, 2.67, 3.45, .02, 'pattern')
                    t.arch(0, .03, .94, 1.86, 'glass')
                    for side in (-1, 1):
                        t.lamp(side*1.55, 2.02)
                else:
                    t.arch(u, 1.34, .55, .96, 'ocean')
        else:
            n = max(2, round(length/2.2))
            for j in range(n):
                u = length*((j+.5)/n-.5)
                t.front(u, .55, length/n-.24, h-1.37, .016, 'marble')
                t.front(u, .66, length/n-.44, h-1.59, .019, 'white')
                t.front(u, 1.05, .44, .44, .023, 'pattern')
    t.frame(x, y)
    if bath:
        hammam(t, w, d, h)
    else:
        garden(t, w, d, h, Random(b['name']))


def hammam(t, w, d, h):
    r = .325*min(w, d)
    for sx in (-1, 1):
        for sy in (-1, 1):
            u, v = sx*(w/2-r*.38-.57), sy*(d/2-r*.38-.57)
            t.dome(u, v, h, .38*r, 'bluetile')
    t.band(0, 0, h+.012, r, r+.64, 'pattern')
    t.lathe(0, 0, [(h, r+.16), (h+.54, r+.16), (h+.72, r)], 'white', 48)
    t.lathe(0, 0, [(h+.12, r+.18), (h+.42, r+.18)], 'teal', 48)
    t.lathe(0, 0, [(h+.66, r+.08), (h+.8, r+.08)], 'gold', 48)
    # Twelve gold ribs separate gores of turquoise and glazed mosaic.
    def point(a, j):
        angle = j*pi/20
        return r*cos(angle)*cos(a), r*cos(angle)*sin(a), h+.8+.74*r*sin(angle)
    for i in range(12):
        start = i*tau/12
        for k, color in enumerate(('brass', 'teal', 'bluetile', 'turquoise', 'bluetile', 'teal')):
            a = start + (0 if k == 0 else .018+(k-1)*(tau/12-.018)/5)
            b = start + .018+k*(tau/12-.018)/5
            for j in range(10):
                p = [point(a, j), point(b, j), point(b, j+1)]
                if j < 9:
                    p.append(point(a, j+1))
                t.face(p, 'gold' if j == 9 else color)
    z = h+.8+.74*r
    t.lathe(0, 0, [(z-.08,.44), (z+.12,.25), (z+.26,.1), (z+.44,.22),
                   (z+.62,.09), (z+1.06,.018)], 'gold', 12)


def garden(t, w, d, h, rng):
    t.box(0, 0, h, w-.52, d-.52, .075, 'shadow', top='darkleaf')
    nx, ny = round((w-.8)/1.3), round((d-.8)/1.3)
    for i in range(nx):
        for j in range(ny):
            x = (w-.8)*((i+.5)/nx-.5) + rng.uniform(-.12,.12)
            y = (d-.8)*((j+.5)/ny-.5) + rng.uniform(-.12,.12)
            z = h+rng.uniform(.43,.86)
            t.lathe(x, y, [(h+.05,.62), (z-.18,.74), (z,.43)], rng.choice(('pine','palm','sage')), 7)
            # Folded agave blades rise above low clumps of broad foliage.
            for k in range(10):
                a, length = k*2.4, rng.uniform(.56,.88)
                tip = (x+length*cos(a), y+length*sin(a), z+rng.uniform(.04,.68))
                for side in (-1, 1):
                    t.face([(x,y,z-.23), (x+.42*cos(a)-side*.19*sin(a), y+.42*sin(a)+side*.19*cos(a), z+.17),
                            tip, (x+.42*cos(a), y+.42*sin(a), z+.27)],
                           'leaf' if side == 1 else rng.choice(('sage','lime','palm')), two_sided=True)
            if (i+j)%2 == 0:
                tint = rng.choice(('orange','white','saffron','red'))
                for k in range(3):
                    u, v = x+.28*cos(k*tau/3), y+.28*sin(k*tau/3)
                    top = z+.33+.09*k
                    t.lathe(u, v, [(z,.032), (top,.026)], 'pine', 5)
                    t.lathe(u, v, [(top-.04,.055), (top+.09,.17)], tint, 6)
                    t.lathe(u, v, [(top+.09,.06), (top+.13,.046)], 'sun', 6)
    for sign in (-1, 1):
        scale = min(1.08+.17*sign, (min(w,d)-.45)/5, max(w,d)/8)
        offset = sign*(max(w,d)*.5-2.45*scale-.21)
        t.palm(offset if w >= d else .18*sign, offset if d > w else .18*sign, h+.07, scale)


def hedge(b, t):
    """Street-level hedge with a continuous silhouette on all four sides."""
    x, y, w, d, h = (b[k] for k in ('x', 'z', 'w', 'd', 'h'))
    rng = Random(b['name'])
    t.frame(x, y)
    t.box(0, 0, -.04, w, d, .34, 'grout')
    t.box(0, 0, .30, w+.05, d+.05, .10, 'marble', top='chalk')
    t.box(0, 0, .40, w, d, h-.56, 'darkleaf', top='palm')
    for side in range(4):
        a = side*pi/2
        length, depth = (d, w) if side%2 else (w, d)
        t.frame(x+sin(a)*depth/2, y-cos(a)*depth/2, 0, a)
        n = max(2, round(length/.82))
        for i in range(n+1):
            u = length*(i/n-.5)
            # Vary the shoulder and the lower growth independently. End sections
            # taper back to the solid core so the corners still read clearly.
            r = rng.uniform(.06,.12) if 0 < i < n else 0
            edge = [(u,0,.4), (u,-r*.75,rng.uniform(.8,1.2)),
                    (u,-r,h-rng.uniform(.43,.88)), (u,.04,h-.17)]
            if i:
                for j, palette in enumerate((('darkleaf','pine'), ('pine','palm'), ('palm','sage','leaf'))):
                    t.face([prev[j],edge[j],edge[j+1],prev[j+1]],rng.choice(palette))
            prev = edge
            if i == n:
                break
            p = u+length/n*.5
            t.front(p,.035,length/n-.018,.256,.008,rng.choice(('limestone','bone','dust')))
            # Broad flowering stems above a fringe of pointed ground leaves.
            for j in range(5):
                z = .40 if j < 3 else rng.uniform(1.02,1.57)
                lean = (j-1)*.22 if j < 3 else (j-3.5)*.48
                root = p+rng.uniform(-.08,.08)
                t.face([(root,-.02,z), (root+.10+lean*.6,-.145,z+.23),
                        (root+lean,-.13,z+rng.uniform(.36,.62)), (root-.10+lean*.6,-.145,z+.23)],
                       rng.choice(('leaf','lime','sage','moss') if j < 3 else ('leaf','sage','palm')))

    # Offset low-poly crowns break the top edge without openings through the hedge.
    t.frame(x, y)
    nx, ny = max(2, round(w/1.23)), max(2, round(d/1.23))
    for i in range(nx):
        for j in range(ny):
            u, v = w*((i+.5)/nx-.5), d*((j+.5)/ny-.5)
            z = h+rng.uniform(-.04,.13)
            peak = (u+rng.uniform(-.16,.16), v+rng.uniform(-.16,.16), z)
            phase = rng.random()*tau
            rim = []
            for k in range(6):
                a = phase+k*tau/6
                dx, dy = .56*w/nx*cos(a), .56*d/ny*sin(a)
                rim.append(((u+dx,v+dy,h-.26), (u+.84*dx,v+.84*dy,z-rng.uniform(.07,.21))))
            color = rng.choice(('leaf','sage','palm','leaf'))
            for k, (low, high) in enumerate(rim):
                left, upper = rim[k-1]
                t.face([left, low, high, upper], rng.choice(('palm','sage',color)))
                t.face([upper,high,peak], rng.choice((color,color,'leaf','moss')))
            if (i+2*j)%3 == 0:
                # Five petal cups, rooted just beneath the crown.
                px, py, _ = peak
                tint = rng.choice(('white','light','saffron','orange'))
                for k in range(5):
                    a = phase+k*tau/5
                    t.face([(px,py,z-.04)] + [(px+r*cos(a+q),py+r*sin(a+q),z+rise)
                           for q,r,rise in ((-.56,.091,.065),(0,.154,.09),(.56,.091,.065))], tint)
                t.lathe(px,py,[(z-.04,.035),(z+.07,.048)],'gold',5)
