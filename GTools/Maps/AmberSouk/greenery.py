"""Walk-through cover grass for Amber Souk. All geometry shares one visual mesh."""
from math import ceil, cos, hypot, pi, sin, sqrt, tau
from random import Random


def _understory(t, point, rng, length, span, radius, phase):
    # Trace the same circular ends as the concealment zones. A low continuous bed
    # keeps the whole zone readable at map zoom, beneath the individual blades.
    end = length/2-radius
    steps = max(1, ceil(2*end/.64))
    arc = [radius-.008] + [radius*sin(i*pi/8) for i in (3, 2, 1)]
    cuts = [-end-a for a in arc] + [end*(2*i/steps-1) for i in range(steps+1)] + [end+a for a in reversed(arc)]
    previous = None
    for index, u in enumerate(cuts):
        over = max(abs(u)-end, 0)
        reach = span/2-radius+sqrt(max(0, radius*radius-over*over))
        rise = 0 if index in (0, len(cuts)-1) else min(1, (length/2-abs(u))/.44)
        h = rise*(.32+.057*sin(phase+1.7*u))
        row = [
            point(u, -reach, .025),
            point(u, -reach*rng.uniform(.56,.76), .025+h*rng.uniform(.65,1)),
            point(u, reach*.12*sin(phase+u), .025+h),
            point(u, reach*rng.uniform(.56,.76), .025+h*rng.uniform(.66,1)),
            point(u, reach, .025),
        ]
        if previous:
            for i, tone in enumerate(('palm', 'leaf', 'leaf', 'sage')):
                t.face([previous[i], row[i], row[i+1], previous[i+1]], tone)
        previous = row
    return 8*(len(cuts)-1)


def _tuft(t, point, rng, u, v, wave, wind):
    # The stalks share a wind direction but spread from separate roots. Five
    # tapered blades and one curved spear use fourteen triangles including backs.
    start = rng.random()*tau
    height = .856+.055*wave+rng.uniform(-.041,.041)
    drift = .285+.07*wave
    dx, dy = drift*cos(wind), drift*sin(wind)
    for i in range(6):
        a = start+2.4*i
        c, s = cos(a), sin(a)
        root_u, root_v = u+.092*c, v+.092*s
        reach = rng.uniform(.28,.51)
        du, dv = c*reach+dx, s*reach+dy
        half = rng.uniform(.064,.098)
        h = min(.995, height+rng.uniform(-.06,.064))
        tip = point(root_u+du, root_v+dv, h)
        if i == 0:
            # The bent leaf catches light above the darker roots at shallow angles.
            a1 = root_u+du*.34
            b1 = root_v+dv*.34
            t.face([point(root_u,root_v,.035), point(a1+s*.107,b1-c*.107,h*.58),
                    tip, point(a1-s*.107,b1+c*.107,h*.58)], 'lime', two_sided=True)
        else:
            tint = 'leaf' if i == 1 else 'moss' if i == 2 or wave < -.63 else 'lime'
            t.face([point(root_u+s*half,root_v-c*half,.045), tip,
                    point(root_u-s*half,root_v+c*half,.045)], tint, two_sided=True)


def pathside(t, patches):
    # Distribute the shared budget by patch size so the widest verges still read
    # as tall grass. Local random streams leave all other scene details unchanged.
    weights = [sqrt(w*d) for _, _, w, d in patches]
    total = sum(weights)
    for (x, z, w, d), weight in zip(patches, weights):
        t.frame(x, z)
        rng = Random(f'grass:{x}:{z}')
        length, span = max(w, d), min(w, d)
        radius = min(.7, span*.5)
        inner_u, inner_v = length*.5-radius, span*.5-radius
        phase = rng.random()*tau
        wind = .42 + rng.uniform(-.35,.35) - (pi/2 if w < d else 0)

        def point(u, v, h, inset=.008):
            # Project overhanging tips onto the rounded boundary, leaving room
            # for the reverse face offset added by build.face.
            a = max(-inner_u, min(inner_u, u))
            b = max(-inner_v, min(inner_v, v))
            reach = hypot(u-a, v-b)
            if reach > radius-inset:
                scale = (radius-inset)/reach
                u, v = a+(u-a)*scale, b+(v-b)*scale
            return (u, v, h) if w >= d else (-v, u, h)

        bed = _understory(t, point, rng, length, span, radius, phase)
        count = max(1, (int(119000*weight/total)-bed)//14)
        rows = max(1, round(sqrt(count*span/length)))
        for j in range(rows):
            n = count//rows + int(j < count%rows)
            for i in range(n):
                u = length*((i+rng.uniform(.19,.81))/n-.5)
                v = span*((j+rng.uniform(.17,.83))/rows-.5)
                # Inset roots further than the blade tips to preserve their spread.
                px, py, _ = point(u, v, 0, .23)
                u, v = (px, py) if w >= d else (py, -px)
                wave = sin(u*1.76+v*1.11+phase)
                _tuft(t, point, rng, u, v, wave, wind+.39*wave)
    t.finish('Grasses', '01 Paving')
