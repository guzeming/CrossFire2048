"""Flush timber crossings and shallow gravel bars for Amber Souk."""
from bisect import bisect_right
from math import cos, pi, sin, tau
from random import Random


def _deck(t, x, width, south, north):
    rng = Random(f'bridge:{x}')
    length = north-south
    t.frame(x, (south+north)/2)
    # A dark backing closes the narrow joints between the transverse boards.
    t.box(0, 0, 0, width, length, .016, 'walnut', top='blackwood')
    count = max(1, round(length/.285))
    pitch = length/count
    for i in range(count):
        v = (i+.5)*pitch-length/2
        tint = rng.choice(('cedar', 'oak', 'oak', 'oak', 'timber'))
        t.rect(0, v, .018, width, pitch-.014, tint, pi if i%2 else 0)
        for side in (-1, 1):
            # Folded copper ends, with a pair of dark rivet heads on each strap.
            u = side*(width/2-.069)
            t.rect(u, v, .019, .138, pitch-.013, 'bronze')
            t.rect(u, v, .020, .105, pitch-.024, 'brass')
            for sign in (-1, 1):
                y = v+sign*pitch*.237
                t.face([(u+.022*cos(k*tau/6), y+.022*sin(k*tau/6), .022)
                        for k in range(6)], 'iron')


def _pebble(t, x, y, a, b, rng):
    # Flattened, slightly off-centre facets catch light just above the water.
    phase = rng.random()*tau
    height = rng.uniform(.28,.46)*a
    bottom, top = [], []
    for i in range(7):
        angle = phase+i*tau/7
        size = rng.uniform(.81,1)
        u, v = a*size*cos(angle), b*size*sin(angle)
        bottom.append((x+u, y+v, 0))
        top.append((x+u*.57+a*.09, y+v*.57, height))
    tint = rng.choice(('rock','grout','stone'))
    for i in range(7):
        t.face([bottom[i-1], bottom[i], top[i], top[i-1]], tint)
    t.face(top, rng.choice(('limestone','paving','grout')))


def build(t, channel, crossings):
    xs = [p[0] for p in channel]

    def banks(x):
        i = max(0, min(len(channel)-2, bisect_right(xs, x)-1))
        a, za, ra = channel[i]
        b, zb, rb = channel[i+1]
        f = max(0, min(1, (x-a)/(b-a)))
        z, r = za+(zb-za)*f, ra+(rb-ra)*f
        return z-r, z+r

    def limits(x, half):
        # The piecewise-linear banks reach their extrema at the two cut lines
        # or at an interior knot. Include both even at bends in a wide crossing.
        samples = [banks(x-half), banks(x+half)]
        samples.extend((z-r,z+r) for u,z,r in channel if x-half < u < x+half)
        return zip(*samples)

    for x, width in crossings:
        south, north = limits(x, width/2)
        _deck(t, x, width, min(south)-.32, max(north)+.32)

    t.frame()
    rng = Random(7238)
    x = xs[0]+3
    while x < xs[-1]-2:
        if all(abs(x-center) > width/2+1.2 for center,width in crossings):
            side = rng.choice((-1,1))
            for i in range(rng.randint(3,5)):
                u = x+(i-1.5)*.33+rng.uniform(-.04,.04)
                a = rng.uniform(.085,.184)
                b = a*rng.uniform(.58,.86)
                south, north = limits(u, a)
                low, high = max(south)+b+.16, min(north)-b-.16
                if low < high:
                    inset = min((high-low)/2, rng.uniform(.04,.49))
                    _pebble(t, u, low+inset if side < 0 else high-inset, a, b, rng)
        x += rng.uniform(8.5,13.5)
    t.finish('Fords', '01 Paving')
