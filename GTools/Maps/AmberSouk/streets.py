"""Walkable streets, shortcut paths, and low ground cover. Coordinates in metres (X, Z)."""


# Only three longitudinal streets. The two spawn promenades connect their
# ends. There is exactly one crossover on each side of the well.
avenues = [
    # Southern and northern spawn streets.
    (6.7, [(-55,-39),(-50,-47),(-33,-51),(-14,-52),(8,-49),(28,-51),(43,-50),(51,-43)]),
    (6.5, [(-51,41),(-45,47),(-29,50),(-11,51),(1,55),(16,52),(36,51),(47,48),(49,41)]),
    # A long, middle, then the weaving B approach.
    (6.7, [(-55,-39),(-56,-30),(-56,-17),(-56,-5),(-56,4),(-52,10),(-51,22),(-52,32),(-51,41)]),
    (6.0, [(8,-49),(4,-40),(4,-32),(-5,-27),(-5,-17),(-2,-9),(-2,2),
           (2,11),(2,19),(-5,26),(-5,34),(-1,43),(1,55)]),
    (5.5, [(51,-43),(52,-34),(52,-23),(52,-8)]),
    (3.25, [(52,-8),(59.1,-7),(59.1,5.9),(55,6),(52,9)]),
    (4.9, [(49,41),(48.5,30),(47,21),(47,13),(52,9)]),
]
alleys = [
    (3.65, [(-2,-1.1),(-14,-.6),(-26,-.9),(-38,-1.45),(-42,-1.4),(-46,3),(-52,10)]),
    (3.8, [(2,17),(18,17.3),(25,15.8),(39,14.3),(47,13)]),
]

# North/south half-widths. The shallow river occupies the old south cut.
# There are no solid borders or walkable levels above or below the water.
channel = [
    (-72,-20.8,2.6),(-68,-20.3,2.35),(-64,-18.8,2.6),(-60,-17.1,2.15),
    (-57,-16.5,2.1),(-52,-14.3,2.75),(-48,-13.6,2.8),(-45,-12.4,2.3),
    (-43,-11.4,1.55),(-40,-11.4,1.55),(-36,-10.3,2.35),(-31,-10.4,3.0),
    (-27,-10.7,2.55),(-23,-11.6,2.7),(-19,-11.5,2.55),(-14,-10.6,2.2),
    (-10,-10.6,2.3),(-5,-11.6,2.65),(0,-11.4,2.8),(5,-10.8,2.5),
    (9,-11.1,2.6),(13,-11.8,2.7),(17,-11,2.45),(22,-10.3,2.2),
    (26,-10.7,2.25),(31,-11.6,2.6),(34,-12.3,2.4),(37,-13.55,1.45),
    (40,-13.4,1.45),(42,-11.1,1.55),(45,-9.3,2.05),(49,-7.7,2.2),
    (52,-7,2.05),(56,-6.9,1.94),(60,-6.1,2.2),(64,-5.6,2.45)
]
crossings = [(-56,6.25),(-3,5.6),(52,4.6)]

# Rounded beds of traversable grass, also exported as non-solid visibility zones.
verges = [
    # Larger, separate hiding places on the margins of the three streets.
    (-47,-52.2,9,3.6),(-31,-55.5,13,3.8),(-26,-45.7,11,4.4),(-8,-58.2,11,4.1),
    (23,-45.3,11,3.7),(33,-55,12,3.4),(45,-44.6,6.8,2.6),
    (-60.1,-39,4.2,8),(-49.7,-28.5,5,7.3),(-59.3,-25,3,7),
    (-61.6,-11.4,4.3,6.7),(-53.1,-6.9,3.6,9),(-60,12.3,3.4,10),
    (-43.8,7.5,4.3,6),(-50.4,17,3.6,4.4),(-60,25.1,7,3.3),
    (-49.2,30,3.6,10.1),(-55.8,39.5,5,9.2),
    # CT rotates on a single main road past the citadel and palm garden.
    (-46,51,9,3),(-36,46.4,9,3.6),(-23,53.7,10,3.2),(-14,43,7,5),
    (12,45.6,9,4.2),(25.5,56.3,12,4.4),(37,45.4,7.5,3.8),(54,50,5.2,7.4),
    # A connector and B connector. Leave the two central junctions visible.
    (-27.6,2.1,6.2,2.8),(-17,2,8,3.2),(-36,-4.6,9,2.4),
    (22.8,12.8,5,3.1),(25.6,19.3,4,2.7),(37.5,12.5,7,2.4),
    # River approaches and mid.
    (-5.7,-40.4,6.5,5),(7.5,-33.3,4.2,8.5),(-7.9,-24,3.5,8),
    (3.4,-16.6,9,3.7),(4.3,-5.4,9.8,6),(-7.2,5.8,4.5,5.2),
    (7.3,9.2,4,7.9),(-6.6,20,5.2,6.6),(6.4,23,5.7,6.2),
    (-8.4,30,2.6,9.6),(5.3,36.5,7.8,7.1),(-6.4,44.7,5,6.6),
    # B has cover along the outside bends and a short stretch of open paving at the turn.
    (57.4,-37,5.6,9.8),(45.3,-27.4,6,8.2),(60,-18,6.7,7.8),
    (54.65,-17.8,2.75,6.4),(61.6,-3.4,3.6,6),(59.25,5.34,3,3.25),
    (50.2,21.3,4.7,6.7),(52,29,3.6,5),(49.6,36,2.4,6)
]


def rounded(points):
    for _ in range(2):
        refined = [points[0]]
        for (x,y),(u,v) in zip(points, points[1:]):
            # Cap at a metre to keep long approaches straight at a tight corner.
            f = min(.22, 1.12/max(.1, abs(x-u), abs(y-v)))
            refined.extend([(x+f*(u-x),y+f*(v-y)),(u+f*(x-u),v+f*(y-v))])
        points = refined + [points[-1]]
    return points


def segments(roads):
    for width, points in roads:
        p = rounded(points)
        for a, b in zip(p, p[1:]):
            if a != b:
                yield a, b, width/2

def surface(blocks, width, depth, size=4096):
    """Bake weathered paving, mortar and rounded road junctions into one UV sheet."""
    import numpy as np
    rng = np.random.default_rng(411)
    x = ((np.arange(size,dtype=np.float32)+.5)/size-.5)*width
    y = (((np.arange(size,dtype=np.float32)+.5)/size-.5)*depth)[:,None]
    grid = (size,size)

    def region(u,v,w,h):
        i,j = np.searchsorted(x, [u-w, u+w])
        k,l = np.searchsorted(y[:,0], [v-h, v+h])
        return np.s_[k:l,i:j], x[None,i:j]-u, y[k:l]-v

    def lanes(roads):
        field = np.full(grid,20,np.float32)
        for (a,b),(c,d),r in segments(roads):
            s,u,v = region((a+c)/2,(b+d)/2,r+abs(a-c)/2+2,r+abs(b-d)/2+2)
            dx,dy = c-a,d-b
            p = ((u*dx+v*dy)/(dx*dx+dy*dy)).clip(-.5,.5)
            np.minimum(field[s],np.sqrt((u-p*dx)**2+(v-p*dy)**2)-r,out=field[s])
        return field

    major,minor = lanes(avenues),lanes(alleys)
    courts = np.full(grid,20,np.float32)
    for a,b,r in [(8,-49,7.7),(1,55,7.1),(-52,10,7.65),(52,9,5.25)]:
        s,u,v = region(a,b,r+2,r+2)
        courts[s] = np.sqrt(u*u+v*v)-r
    border = np.full(grid,20,np.float32)
    for b in blocks:
        w,d = b['w']/2,b['d']/2
        s,u,v = region(b['x'],b['z'],w+3,d+3)
        dst = np.sqrt(np.maximum(0,np.abs(u)-w)**2+np.maximum(0,np.abs(v)-d)**2)
        np.minimum(border[s],dst,out=border[s])
    grass = np.full(grid,20,np.float32)
    for a,b,w,d in verges:
        s,u,v = region(a,b,w*.6+1.4,d*.6+1.4)
        dst = np.sqrt(np.maximum(0,np.abs(u)-w*.5+.6)**2+np.maximum(0,np.abs(v)-d*.5+.6)**2)-.63
        np.minimum(grass[s],dst,out=grass[s])

    def pigment(n):
        # Stepped up in two passes, preserving continuity across texture strips.
        rand = rng.normal(size=(n+1,n+1)).astype('f')
        p = np.arange(size,dtype='f')*(n/size)
        k = p.astype('i')
        t = (p-k).astype('f')
        t = t*t*(3-2*t)
        line = rand[:,k]*(1-t)+rand[:,k+1]*t
        return (line[k]*(1-t[:,None])+line[k+1]*t[:,None]).astype('f')

    cloud = pigment(27)*.037+pigment(86)*.033+pigment(238)*.026+pigment(570)*.025
    noise = rng.standard_normal(grid,dtype='f')*.027
    knots, centers, radii = zip(*channel)
    stream = np.interp(x,knots,centers).astype('f')
    radius = np.interp(x,knots,radii).astype('f')
    colors = np.ones((size,size,4),np.float32)
    samples = rng.normal(size=(512,512)).astype('f')
    for i in range(0,size,128):
        s = np.s_[i:i+128,:]
        z = y[s]
        grit, stain = noise[s], cloud[s]
        main, path, court = major[s],minor[s],courts[s]
        edge = np.minimum(np.minimum(main,path),court)
        rgb = colors[s][:,:,:3]

        def stone(dx,dz):
            a,b = z/dz, x/dx
            j = np.floor(a).astype('i')
            b = b+(j%2).astype('f')*.5
            k = np.floor(b).astype('i')
            h = samples[j%512,k%512]
            u,v = (b-k).astype('f'),(a-j).astype('f')
            dist = np.minimum(np.minimum(u,1-u)*dx,np.minimum(v,1-v)*dz)+grit*.15
            return 1+h*.046-.24*np.clip((.039-dist)*31,0,1)+.066*np.clip(1-np.abs(dist-.052)*36,0,1)

        def layer(mask, color, tone=1):
            paint = np.asarray(color,dtype='f')
            if np.isscalar(tone):
                rgb[mask] = paint*tone
            else:
                rgb[mask] = paint*tone[mask,None]

        slab = stone(1.44,.98)
        rgb[:] = slab[:,:,None]*np.asarray([217,186,145],dtype='f')
        # Ochre shortcut paths with worn paving set into fine sand.
        layer(path<.18,(181,119,71))
        layer(path<-.08,(236,180,105),.46+.54*stone(1.08,.75))
        # Main roads have smaller grey basalt setts and a paler pair of wheel ruts.
        road = stone(.76,.48)
        tracks = .09*np.exp(-((main+1.38)/.28)**2)
        layer(main<.18,(116,102,89))
        layer(main<-.06,(146,138,129),road+tracks)
        layer(court<.17,(227,202,163),slab)
        layer((court<.19)&(court>-.08),(186,140,88))
        # Keep the curb continuous around the union of all road surfaces.
        layer((edge>-.025)&(edge<.36),(132,101,76))
        layer((edge>.048)&(edge<.286),(244,222,174),.48+.52*stone(.73,.73))
        overgrowth = (np.clip(1-(grass[s]+stain*3+.10)*1.48,0,1)*np.clip((edge+.48)*1.75,0,1))[:,:,None]
        rgb[:] = rgb*(1-overgrowth)+overgrowth*np.asarray([132,148,79],dtype='f')
        # Sand shallows, dark central current, narrow broken foam and glints.
        side = z-stream
        bank = np.abs(side)-radius+.11*np.sin(x*2+stain*4)+stain*.68
        bank[:,x>64] = 30
        layer(bank<.43,(158,147,99))
        layer(bank<.31,(234,209,155))
        layer(bank<.09,(178,215,178))
        water = bank<0
        shallow = np.exp(np.minimum(bank,0)*1.3)[:,:,None]
        depth_color = np.array([30,150,165],dtype='f')+np.array([90,63,27],dtype='f')*shallow
        rgb[water] = depth_color[water]
        ripple = np.cos(z*23+np.sin(x*2.1+z*2.5)+np.sin(x*.85+side*2)*1.6+stain*4)
        glints = (ripple>.94)&(np.sin(x*3.1+z*6.4+stain*7)>.47)
        layer(water&glints,(132,216,215))
        layer(water&(bank>-.17)&(ripple>-.4),(201,245,222))
        ao = .22*np.exp(-np.maximum(border[s],0)*1.86)
        rgb *= (1+grit+stain-ao)[:,:,None]/255
    return colors.clip(0,1,out=colors)
