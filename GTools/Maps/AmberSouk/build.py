"""Blender authoring source for Amber Souk. See README.md for the export command."""
import math
from math import pi, cos, sin, atan2, sqrt, tau
from pathlib import Path
import random
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import ART, SOURCE, PREVIEW, blocks, sites, radius, write_layout, width as arena_w, depth as arena_d
import east
import west
import streets
import greenery
import river
import fort
import wharf
import riad
import oasis

random.seed(2048)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
SOURCE.mkdir(parents=True, exist_ok=True)
PREVIEW.parent.mkdir(parents=True, exist_ok=True)
write_layout()

# One padded, mottled albedo atlas. Every parcel gets one UV-mapped mesh / draw call.
swatches = dict(
    chalk='f7e2b5', shell='f5d8a4', sand='e9bc86', amber='d79e67',
    honey='ce935c', clay='bc724e', adobe='d8865a', salt='ebddc7',
    paving='d1b68e', dune='d9c19d', bone='dfcba9', ochre='cea980',
    limestone='cbb397', dust='d8ba93', marble='ead6ae', straw='dfbd8e',
    rock='a78465', grout='ad926f', brown='775541', shadow='62453a',
    deep='2b3030', charcoal='273139', iron='394549', blackwood='3d3331',
    timber='8a5433', walnut='633d2e', oak='aa6e3e', cedar='bc8556',
    door='2a6873', shutter='225162', glass='263f4c', bronze='996636',
    gold='f5b436', brass='cb8630', light='fff0bb', white='fff6df',
    red='b83921', brick='923d2c', orange='ee6020', saffron='f99724',
    teal='006378', ocean='17475d', turquoise='0c98a1', aqua='4eb8ae',
    redtile='a84a30', bluetile='227583', pattern='23606b', rug='a73321',
    leaf='609044', lime='94ab45', pine='2e6045', sage='598050',
    bark='80553e', palm='47794b', moss='98a953', darkleaf='234b3d',
    stain='b69978', mud='a07b5b', stone='987454', water='37b5bb',
    felt='2b8690', wine='8b342a', lapis='28597c', sun='ffd276')
index = {key: n for n, key in enumerate(swatches)}


def make_atlas():
    rng = np.random.default_rng(733)
    size = 256
    rows, cols = np.mgrid[0:size, 0:size]

    def noise(w, h):
        # Bilinearly upsampled, multi-scale pigment, grit and fibres.
        base = rng.standard_normal((h + 1, w + 1))
        x, y = cols*w/size, rows*h/size
        i, j = x.astype(int), y.astype(int)
        u, v = x-i, y-j
        return ((1-u)*base[j,i]+u*base[j,i+1])*(1-v) + ((1-u)*base[j+1,i]+u*base[j+1,i+1])*v

    data = np.ones((2048, 2048, 4), np.float32)
    for n, (key, triplet) in enumerate(swatches.items()):
        color = np.array(list(bytes.fromhex(triplet)))
        pigment = noise(4, 4)*.043 + noise(11, 11)*.033 + noise(32, 32)*.024
        grain = noise(110, 110)*.034 + rng.normal(0, .028, cols.shape)
        tone = 1 + pigment + grain
        if key in ('oak', 'walnut', 'timber', 'cedar', 'bark', 'door', 'shutter'):
            tone += .078*noise(6, 115)+.043*noise(3, 37)
        if key in ('redtile','bluetile'):
            tone += .06*noise(15, 15) - .23*((cols % 25 < 2) | (rows % 17 < 2))
        if key in ('pattern', 'rug'):
            a, b = abs((cols % 64)-32), abs((rows % 64)-32)
            motif = np.maximum(np.maximum(a, b)*1.41, a+b)
            color = np.where(((abs(motif-30)<2) | (motif<10) | (a+b>57))[...,None], [243,194,111], color)
        if key in ('paving','dune','bone','ochre','limestone','dust','marble','straw'):
            edge = np.minimum.reduce([rows, cols, 255-rows, 255-cols]) + pigment*22
            tone -= .14*np.clip((19-edge)/6,0,1) + .035*np.clip((36-edge)/20,0,1)
        x, y = n%8*size, n//8*size
        data[y:y+size, x:x+size, :3] = np.clip(color*tone[...,None]/255, 0, 1)
    return textured_material('SoukAtlas',data)


def textured_material(name, data):
    image = bpy.data.images.new(name, width=data.shape[1], height=data.shape[0], alpha=False)
    image.pixels.foreach_set(data.ravel())
    image.filepath_raw = str(ART / (name+'.png'))
    image.file_format = 'PNG'
    image.save()
    image.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    image_node = nodes.new('ShaderNodeTexImage')
    image_node.image = image
    image_node.location = (-420, 220)
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .87
    mat.node_tree.links.new(image_node.outputs[0], shader.inputs['Base Color'])
    return mat


material = make_atlas()
vertices, faces, uvs = [], [], []
groups = {}
origin = (0, 0, 0)
angle = 0


def frame(x=0, y=0, z=0, rot=0):
    global origin, angle
    origin, angle = (x,y,z), rot


def face(points, color, uv=None, two_sided=False):
    start = len(vertices)
    c, s = cos(angle), sin(angle)
    for x, y, z in points:
        vertices.append((origin[0]+c*x-s*y, origin[1]+s*x+c*y, origin[2]+z))
    faces.append(tuple(range(start, len(vertices))))
    if uv is None:
        if len(points) == 4:
            uv = [(0,0), (1,0), (1,1), (0,1)]
        else:
            uv = [(.5+.48*cos(i*tau/len(points)), .5+.48*sin(i*tau/len(points))) for i in range(len(points))]
    n = index[color]
    coords = [((n%8+.055+.89*u)/8, (n//8+.055+.89*v)/8) for u,v in uv]
    uvs.extend(coords)
    if two_sided:
        # Give canvas and leaves a thin reverse surface, avoiding coplanar shadow artefacts.
        p,q,r = map(Vector, vertices[start:start+3])
        normal = (q-p).cross(r-p).normalized()*.003
        back = len(vertices)
        vertices.extend(tuple(Vector(v)-normal) for v in vertices[start:back])
        faces.append(tuple(range(len(vertices)-1,back-1,-1)))
        uvs.extend(coords[::-1])


def finish(name, collection, x=0, y=0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(a-x,b-y,h) for a,b,h in vertices], [], faces)
    uv = mesh.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.array(uvs, dtype=np.float32).ravel())
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x, y, 0)
    if collection not in groups:
        groups[collection] = bpy.data.collections.new(collection)
        scene.collection.children.link(groups[collection])
    groups[collection].objects.link(obj)
    vertices.clear()
    faces.clear()
    uvs.clear()
    frame()
    return obj


def rect(x, y, z, w, d, color, rot=0):
    c, s = cos(rot), sin(rot)
    face([(x+c*i*w-s*j*d, y+s*i*w+c*j*d, z)
          for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]], color)


def box(x, y, bottom, w, d, h, color, rot=0, top=None):
    c, s = cos(rot), sin(rot)
    base = [(x+c*i*w-s*j*d, y+s*i*w+c*j*d, bottom)
            for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    cap = [(a,b,bottom+h) for a,b,_ in base]
    face(cap, top or color)
    if bottom > 0:
        face([(a,b,z+.001) for a,b,z in base[::-1]], color)
    for i in range(4):
        face([base[i-1],base[i],cap[i],cap[i-1]], color)


def lathe(x, y, rings, color, count=16, phase=0):
    last = None
    for z, r in rings:
        ring = [(x+r*cos(i*tau/count + phase), y+r*sin(i*tau/count + phase), z) for i in range(count)]
        if last:
            for i in range(count):
                face([last[i-1],last[i],ring[i],ring[i-1]],color)
        last = ring
    face(last, color)


def band(x,y,z,r1,r2,color,count=48,start=0,extent=tau):
    for i in range(count):
        a, b = start+extent*i/count, start+extent*(i+1)/count
        face([(x+cos(t)*r,y+sin(t)*r,z) for t,r in ((a,r1),(a,r2),(b,r2),(b,r1))],color)


def stroke(a,b,width,color):
    x,y,z = a
    dx,dy = b[0]-x,b[1]-y
    rect(x+dx/2,y+dy/2,z,math.hypot(dx,dy)+.01,width,color,atan2(dy,dx))


def star(x,y,z,r,color):
    for i in range(16):
        a, b = i*pi/8, (i+1)*pi/8
        face([(x,y,z), (x+r*cos(a)*(.6 if i%2 else 1),y+r*sin(a)*(.6 if i%2 else 1),z),
              (x+r*cos(b)*(1 if i%2 else .6),y+r*sin(b)*(1 if i%2 else .6),z)],color)


def medallion(x,y,z,r):
    band(x,y,z,r*.71,r,'marble')
    band(x,y,z+.001,r*.74,r*.77,'teal')
    band(x,y,z+.002,r*.93,r*.955,'teal')
    for i in range(28):
        a = i*tau/28
        rect(x+cos(a)*r*.85,y+sin(a)*r*.85,z+.003,r*.095,r*.095,'teal' if i%2 else 'clay',a+pi/4)


def plaza():
    # One continuous physical ground plane carries the UV-mapped street network.
    frame()
    rect(0,0,0,arena_w,arena_d,'grout')
    uvs[:] = [(0,0),(1,0),(1,1),(0,1)]
    paving = finish('Streets','01 Paving')
    paving.data.materials[0] = textured_material('Streets',streets.surface(blocks,arena_w,arena_d))
    rect(0,0,-.018,arena_w+20,arena_d+20,'grout')
    # Kerbs and inset tiles are surface markings only.
    for b in blocks:
        x,y,w,d = (b[k] for k in ('x','z','w','d'))
        if b['name'].startswith('Curtain'):
            continue
        for sign in (-1,1):
            for across in (True,False):
                length = w+.46 if across else d
                n = math.ceil(length/.92)
                for i in range(n):
                    u = length*((i+.5)/n-.5)
                    px = x + (u if across else sign*(w/2+.12))
                    py = y + (sign*(d/2+.12) if across else u)
                    rect(px,py,.003 if across else .004,length/n-.012,.23,
                         random.choice(('grout','rock','stain')),0 if across else pi/2)
    # A has a loading strip and wheel stops painted down the length of the street.
    for x in (-58.65,-53.35):
        for y in range(-29,4,2):
            if not -21<y<-12:
                rect(x,y,.006,.105,1.18,'light')
    for j in range(12):
        rect(-58.62+j*.36,-23.1,.007,.18,1.1,'sun',-.42)
    for y in (-23,-10,-4):
        for s in (-1,1):
            stroke((-56,y+.47,.007),(-56+s*.69,y),.16,'white')
    # B's glazed tile band and quarter stars follow the inner court, outside the plant circle.
    for y in (5.05,12.95):
        for i in range(20):
            rect(47.26+i*.5,y,.009,.48,.23,'bluetile' if i%2 else 'pattern')
    for x in (48.3,55.66):
        for y in (5.83,12.1):
            star(x,y,.009,.54,'teal')
            star(x,y,.010,.36,'sun')
    medallion(1,55,.006,5.4)
    star(1,55,.007,3.1,'teal')
    star(1,55,.009,2.74,'marble')
    star(1,55,.011,1.4,'grout')
    band(8,-49,.006,4.75,5.18,'clay')
    star(8,-49,.007,4.76,'brick')
    star(8,-49,.009,4.24,'straw')
    star(8,-49,.011,2.95,'clay')
    # Glazed inlays point the way past the dye house.
    for y in (-28,-17,-12):
        for k in range(-3,4):
            rect(52+k*.43,y,.006,.27,.27,'bluetile' if k%2 else 'teal',pi/4)
    finish('Ground','01 Paving')


def glyph(x,y,z,size,letter,color,outline=False):
    # Stencil centre lines. Split the bowls of B and add the stencil bridges.
    if letter == 'A':
        strokes = [((-0.43,-.52),(-.085,.51)), ((-.16,.46),(.15,.46)), ((.085,.51),(.43,-.52)),
                   ((-.26,-.085),(.26,-.085))]
    else:
        strokes = [((-.34,-.55),(-.34,.55))]
        for sign in (-1,1):
            path = [(-.34,.475),(.16,.475),(.34,.345),(.34,.14),(.15,0),(-.34,0)]
            strokes += [((a,b*sign),(c,d*sign)) for (a,b),(c,d) in zip(path,path[1:])]
    for i, ((a,b),(c,d)) in enumerate(strokes):
        extra = (.024 if letter=='A' else .05)*size
        t = atan2(d-b,c-a)
        stroke((x+a*size-extra*cos(t),y+b*size-extra*sin(t),z+i*.00008),
               (x+c*size+extra*cos(t),y+d*size+extra*sin(t)),size*(.25 if outline else .17),color)


def markings():
    for i,(x,y) in enumerate(sites):
        tint = 'red' if i==0 else 'teal'
        bright = 'orange' if i==0 else 'turquoise'
        band(x,y,.013,radius-.24,radius,'white',96)
        band(x,y,.014,radius-.195,radius-.045,tint,96)
        for k in range(16):
            band(x,y,.015,2.99,3.13,bright,5,k*tau/16+.036,tau/16-.072)
        for k in range(4):
            a = k*pi/2
            rect(x+3.32*cos(a),y+3.32*sin(a),.016,.36,.51,tint,a)
            rect(x+3.29*cos(a),y+3.29*sin(a),.017,.12,.23,'white',a)
        glyph(x,y,.019,3,'AB'[i],'white',True)
        glyph(x,y,.022,3,'AB'[i],tint)
        finish('Site_'+'AB'[i], '02 Painted wayfinding',x,y).visible_shadow = False
    for end in (-1,1):
        for s in (-1,1):
            x,y = (1+10*s,52) if end==1 else (8+10*s,-50)
            tone = 'red' if s==-1 else 'teal'
            glyph(x,y,.012,1.44,'A' if s==-1 else 'B',tone)
            rect(x+1.24*s,y,.015,.86,.24,tone)
            for a in (-1,1):
                stroke((x+1.57*s,y,.016),(x+1.18*s,y+.38*a),.22,tone)
    finish('Pavement_routes','02 Painted wayfinding').visible_shadow = False


# Facades use a local frame, with -Y pointing out of each wall.
def front(x,z,w,h,depth,color):
    face([(x-w/2,-depth,z),(x+w/2,-depth,z),(x+w/2,-depth,z+h),(x-w/2,-depth,z+h)],color)


def arch(x, z, r, base, color):
    top = z+base
    front(x,z,r*2,base,.026,color)
    for i in range(12):
        a,b = i*pi/12,(i+1)*pi/12
        face([(x,-.026,top),(x+r*cos(a),-.026,top+r*sin(a)),(x+r*cos(b),-.026,top+r*sin(b))],color)
        face([(x+t*cos(k),-.045,top+t*sin(k)) for k,t in
              [(a,r),(a,r+.15),(b,r+.15),(b,r)]], 'chalk' if i%2 else 'sand')
    for side in (-1,1):
        box(x+side*(r+.072),-.032,z,.144,.085,base,'shell')
        box(x+side*(r+.072),-.05,top-.06,.22,.11,.12,'chalk')
    if z < .1:
        for n in range(10):
            u = r*((n+.5)/5-1)
            front(x+u,z+.04,r*.182,base+sqrt(r*r-u*u)-.11,.052,
                  'door' if color=='glass' else random.choice(('walnut','timber')))
        front(x,z+.05,.046,base+r-.08,.065,'deep')
        for side in (-1,1):
            for k in (.28,1.21):
                front(x+r*.52*side,z+k,r*.88,.075,.059,'iron')
            box(x+side*.12,-.09,z+.82,.093,.07,.11,'gold')
    else:
        box(x,-.09,z-.105,r*2+.4,.21,.11,'chalk')
        for n in (-1,0,1):
            front(x+n*r*.48,z,.035,base+r*.8,.055,'blackwood')
        for n in range(3):
            front(x,z+base*(n+1)/4,r*2,.035,.054,'blackwood')


def lamp(x,z):
    box(x,-.14,z+.44,.065,.36,.07,'iron')
    lathe(x,-.245,[(z,.055),(z+.09,.14),(z+.35,.12),(z+.46,.04)],'bronze',6)
    lathe(x,-.245,[(z+.1,.145),(z+.32,.133)],'sun',6)


def canopy(x,z,width,length,accent):
    # Scalloped cloth slopes out slightly above the lintel. It never spans a lane.
    n = max(5,int(width/.32)) | 1
    for i in range(n):
        tint = 'chalk' if i%2 else accent
        a = x+width*(i/n-.5)
        b = a+width/n
        face([(a,-.04,z),(a,-length,z-.29),(b,-length,z-.29),(b,-.04,z)],tint,two_sided=True)
        face([(a,-length,z-.29),(a,-length,z-.45),((a+b)/2,-length,z-.52),
              (b,-length,z-.45),(b,-length,z-.29)],tint,two_sided=True)
    box(x,-length+.04,z-.34,width+.13,.06,.06,'walnut')


def facade(w,h,accent,narrow=False):
    if w<2.9:
        return
    n = max(1,int(w/2.7))
    for i in range(n):
        u = ((i+.5)/n-.5)*w
        if not narrow and i == n//2:
            arch(u,.035,.77,1.54, 'glass' if random.random()>.48 else 'blackwood')
            lamp(u-1.11,1.74)
            if h>=3.45 and random.random()>.27:
                canopy(u,2.81,2.55,.57,accent)
        else:
            arch(u,1.02,.425,.81,'glass')
            if not narrow:
                for sign in (-1,1):
                    front(u+.76*sign,1.02,.35,1.04,.033,'shutter')
                    for j in range(7):
                        front(u+.76*sign,1.07+j*.137,.31,.078,.04,'door')
        if h>4.6:
            arch(u,3.15,.36,.58,'shutter')
        for j in range(3):
            box(u+(j-1)*.24,-.065,h-.47,.12,.215,.12,'walnut')
    if w>5:
        # Drainpipes, masonry courses and anchors, kept flush with the playable footprint.
        u = w/2-.28
        lathe(u,-.079,[(.14,.069),(.36,.057),(h-.32,.057),(h-.16,.098)],'bronze',8)
        for z in (.32,1.72,h-.57):
            lathe(u,-.079,[(z,.08),(z+.065,.08)],'iron',8)
        for j in range(math.ceil((h-.9)/.32)):
            box(-w/2+.18,-.024,.55+j*.32,.35+.16*(j%2),.052,.31,'sand' if j%3 else 'amber')
    count = int(w/.86)
    for j in range(count):
        box(w*((j+.5)/count-.5),-.047,.074,w/count-.015,.065,.344,random.choice(('rock','stone','mud')))


def dome(x,y,z,r,tint):
    lathe(x,y,[(z,r),(z+.15,r),(z+.28,r*.92)],'chalk',24)
    lathe(x,y,[(z+.27,r*.93),(z+.42,r*.93)],'brass',24)
    lathe(x,y,[(z+.42+r*.96*sin(i*pi/18),r*.92*cos(i*pi/18)) for i in range(9)],tint,24)
    top = z+.42+r*.93
    lathe(x,y,[(top,.18),(top+.18,.18),(top+.30,.06),(top+.44,.124),(top+.57,.06),(top+.83,.012)],'gold',10)


def palm(x,y,z,scale):
    def p(a, b, h):
        return x+a*scale, y+b*scale, z+h*scale
    lathe(x,y,[(z+t*scale,r*scale) for t,r in [(0,.24),(1,.19),(2,.13),(2.6,.20)]],'bark',9)
    for i in range(13):
        a = i*2.4
        c,s = cos(a),sin(a)
        reach,drop = random.uniform(1.16,2.24),random.uniform(.44,1.12)
        tint = random.choice(('sage','palm','leaf','pine','lime'))
        def leaf(t,v):
            u = reach*t
            return p(c*u-s*v,s*u+c*v,2.55+sin(t*pi*.91)*.62-drop*t*t+(i%3)*t*.45-abs(v)*.66)
        for j in range(7):
            t = j/7
            span = sin((j+.74)/7.5*pi)*.36
            for side in (-1,1):
                face([leaf(t,0),leaf(t+.142,0),leaf(t+.222,side*span*.6),
                      leaf(t+.093,side*span)],tint if side==1 else 'palm',two_sided=True)


def pot(x,y,h,r):
    lathe(x,y,[(h,.63*r),(h+r*.82,r),(h+r*1.22,r*.86),
               (h+r*1.25,r*1.02),(h+r*1.49,r*1.02)],'clay',12)
    lathe(x,y,[(h+r*1.23,r*1.04),(h+1.36*r,r*1.04)],'ochre',12)
    lathe(x,y,[(h+r*1.48,.83*r),(h+r*1.51,.83*r)],'shadow',12)
    for n in range(19):
        a = n*2.4
        reach = (1.52-n/17)*r
        def point(t, s, z):
            return (x+t*reach*cos(a)-s*r*sin(a), y+t*reach*sin(a)+s*r*cos(a), h+r*(z+1.51))
        end = 1.09+n*.09
        for side in (-1,1):
            face([point(0,0,0),point(.46,.31*side,.83),point(1,0,end),point(.33,0,1)],
                 ('pine','sage','leaf','lime')[n%4],two_sided=True)


def terrace(w,d,h,sign):
    # A textile drying rack with real volume and a small shade pergola.
    ox,oy = -sign*w*.18,d*.21
    for dx in (-1,1):
        for dy in (-1,1):
            box(ox+dx*1.34,oy+dy*.91,h,.135,.135,1.43,'walnut')
        box(ox+dx*1.34,oy,h+1.41,.15,2.46,.15,'oak')
    for n in range(8):
        box(ox,oy+(n-3.5)*.29,h+1.56,3.17,.165,.085,'timber')
    for n in range(4):
        pot(sign*(1.22+.64*n),d*.31,h,.21+.035*(n%3))
    for n in range(3):
        box(ox+.62*n-1.12,oy-.09,h+.05,.58,1.46,.08,
            ['sun','red','orange'][n] if sign<0 else ['teal','lapis','aqua'][n])


def observatory(w,d,h):
    # Brass armillary above the southern gate, with two sighting rings and a stone dial.
    medallion(0,0,h+.02,8.15)
    for n in range(36):
        a = n*tau/36
        rect(5.18*cos(a),5.18*sin(a),h+.025,1 if n%3==0 else .48,.1,'bronze',a)
    lathe(0,0,[(h,3.75),(h+.45,3.75),(h+.45,3.13),(h+.96,3.13),
               (h+1.08,2.4),(h+1.27,2.4)],'marble',24)
    lathe(0,0,[(h+1.27,1.72),(h+1.93,.69),(h+2.35,.72)],'teal',16)
    center=h+4.0
    for tilt, spin, radius, color in [(1.07,.6,3.06,'brass'),(-1.2,.2,2.82,'gold'),
                                       (.41,.12,2.68,'bronze'),(1.57,1.27,2.34,'bronze')]:
        def point(a):
            u,v=radius*cos(a),radius*sin(a)*cos(tilt)
            return (u*cos(spin)-v*sin(spin),v*cos(spin)+u*sin(spin),center+radius*sin(a)*sin(tilt))
        for i in range(40):
            west._beam(tools,point(i*tau/40),point((i+1)*tau/40),.17,color)
    lathe(0,0,[(center-1.08*cos(i*pi/12),max(.02,1.08*sin(i*pi/12))) for i in range(13)],'gold',24)
    for sx in (-1,1):
        for sy in (-1,1):
            u,v=sx*(w/2-2.15),sy*(d/2-2.15)
            box(u,v,h,2.95,2.95,.96,'shell',top='teal')
            dome(u,v,h+.96,1.26,'bluetile')


def building(b):
    x,y,w,d,h = (b[k] for k in ('x','z','w','d','h'))
    kind = b['name'].split('_')[0]
    exterior = kind in ('Curtain','Tower')
    accent = 'red' if x<0 else 'teal'
    tile = 'redtile' if x<0 else 'bluetile'
    plaster = random.choice(('amber','sand','sand','honey','adobe','shell'))
    if kind == 'Chapel':
        plaster = 'salt'
    frame(x,y)
    box(0,0,-.08,w,d,h-.08,plaster)
    box(0,0,.01,w+.052,d+.052,.44,'rock')
    box(0,0,.45,w+.082,d+.082,.085,'shell')
    box(0,0,h-.34,w+.08,d+.08,.16,tile if not exterior else 'clay')
    box(0,0,h-.18,w+.19,d+.19,.18,'chalk',top='stain' if exterior else 'ochre')
    for k in range(4):
        length, depth = (w,d) if k%2==0 else (d,w)
        a = k*pi/2
        cx, cy = x+sin(a)*depth/2, y-cos(a)*depth/2
        frame(cx, cy, 0, a)
        box(0,.13,h,length-(.52 if k%2 else 0),.26,.24,'sand',top='chalk')
        if kind in ('Wall','Curtain','Tower'):
            for i in range(round(length/1.08)):
                u = length*((i+.5)/round(length/1.08)-.5)
                box(u,.14,h+.24,.54,.27,.29,plaster,top='chalk')
        # Facades along touching parcel boundaries should stay plain.
        px, py = cx+.5*sin(a), cy-.5*cos(a)
        if abs(px)>arena_w/2+.3 or abs(py)>arena_d/2+.3 or any(abs(px-o['x'])<o['w']/2 and
                abs(py-o['z'])<o['d']/2 for o in blocks):
            continue
        if kind == 'Wall':
            for t in (-1,1):
                box(t*(length/2-.17),-.045,0,.34,.16,h-.15,'sand')
            if length>3.5:
                front(0,.94,1.45,1.25,.05,'rug' if x<0 else 'pattern')
        else:
            facade(length,h,accent,exterior)
    frame(x,y)
    if kind == 'Chapel' and x<0:
        # West customs house. Timber windcatcher and two terracotta-tiled slopes.
        for side in (-1,1):
            for j in range(7):
                u,v = side*(.12+.375*j), side*(.12+.375*(j+1))
                face([(q,yy,h+1.28-.37*abs(q)) for q,yy in
                      [(u,-4.36),(v,-4.36),(v,4.36),(u,4.36)]][::side],'redtile',two_sided=True)
            for y0 in (-4.36,4.36):
                face([(0,y0,h), (side*2.75,y0,h), (side*2.75,y0,h+.265),(0,y0,h+1.28)],'honey',two_sided=True)
        box(0,0,h+1.23,.32,8.93,.15,'adobe')
        box(0,1,h+.91,2.25,2.25,1.78,'amber')
        box(0,1,h+2.67,2.51,2.51,.17,'chalk')
        box(0,1,h+2.84,2.27,2.27,.19,'redtile')
        for i in range(4):
            a=i*pi/2
            frame(x+1.13*sin(a),y+1-1.13*cos(a),h,a)
            for n in (-1,0,1):
                front(n*.56,1.55,.34,.87,.014,'blackwood')
                for t in range(4):
                    front(n*.56,1.62+t*.2,.35,.065,.017,'timber')
    elif kind in ('Chapel','Tower'):
        for sign in (-1,1):
            box(0,sign*(d/2-.97),h,w-1.69,.92,.045,tile)
            box(sign*(w/2-.96),0,h,.93,d-2.83,.052,tile)
        dome(0,0,h,1.58 if kind=='Chapel' else 2.33,tile)
        for sx in (-1,1):
            for sy in (-1,1):
                xx, yy = sx*(w/2-.47), sy*(d/2-.47)
                box(xx,yy,h,.71,.71,.57,'shell')
                box(xx,yy,h+.55,.76,.76,.12,accent)
                lathe(xx,yy,[(h+.67,.27),(h+.85,.215),(h+1.04,.02)],'brass',8)
    elif kind == 'House' and min(w,d)>=20:
        observatory(w,d,h)
    elif kind == 'House' and (y>51 or x>60 and y<0):
        # Open-air carpet sellers. Lean-to roofs shade the drying racks.
        sign = 1 if x>0 else -1
        for i,tint in enumerate(('pattern','brick','rug','teal','saffron')):
            u,v=((i-2)*1.64,0) if w>d else (0,(i-2)*1.64)
            box(u,v,h,1.4,3.31,.045,tint,0 if w>d else pi/2)
            for end in (-1,1):
                rect(u+(1.32*end if d>=w else 0),v+(1.32*end if w>d else 0),h+.055,
                     1.4,.11,'chalk',0 if w>d else pi/2)
        if d>13:
            for j in range(4):
                pot((j-1.5)*1.3,6,h,.42)
    elif kind == 'House':
        # Sun-drying carpets, vent stacks and date palms on enclosed roof gardens.
        sign = 1 if x>0 else -1
        box(-sign*w*.20,d*.15,h,2.4,1.54,.04,'rug' if x<0 else 'pattern',.14)
        box(-sign*w*.29,-d*.29,h,.94,.77,.66,'amber')
        box(-sign*w*.29,-d*.29,h+.66,1.1,.92,.12,'chalk')
        box(-sign*w*.29,-d*.29,h+.78,.8,.61,.02,'darkleaf')
        if min(w,d)>=7:
            terrace(w,d,h,sign)
            box(sign*w*.23,d*-.12,h,1.8,1.8,.38,'rock',top='shadow')
            palm(sign*w*.23,d*-.12,h+.33,1.13)
            palm(sign*w*.18,d*-.19,h+.33,.76)
    elif kind=='Wall':
        box(0,0,h,w-.62,d-.62,.04,'mud')
        for j in (-1,1):
            pot(0,j*(d*.5-.78),h+.04,.32)
        if x>48 and y>0 and w>7:
            for i in (-1,1):
                palm(i*w*.32,0,h,.74)
            frame(x,y-d/2,0)
            canopy(0,h-.09,w-.51,.56,'teal')
        if x>48 and y<0 and w>4:
            frame(x,y-d/2,0)
            front(0,.75,1.65,1.6,.12,'teal')
            vertical_letter('B',1.54,.13,1.16)
    elif kind == 'Curtain' and (abs(x)<10 or abs(y)<10):
        if abs(x)<10:
            palm(-3,0,h,.9)
            palm(3,0,h,1.1)
        else:
            palm(0,-1,h,1.15)
            palm(0,1,h,.84)


def cargo(b):
    x,y,w,d,h = (b[k] for k in ('x','z','w','d','h'))
    tone = 'red' if x<0 else 'teal'
    for level in (0,1):
        z = level*h/2
        frame(x,y,z)
        box(0,0,.01,w-.095,d-.095,h/2-.04,'walnut')
        for k in range(4):
            a = k*pi/2
            u,v = (w,d) if k%2==0 else (d,w)
            frame(x+sin(a)*v/2,y-cos(a)*v/2,z,a)
            for j in range(6):
                front(0,j*.206+.065,u-.18,.20,-.035,random.choice(('timber','oak','cedar')))
            for sign in (-1,1):
                box(sign*(u/2-.09),.045,0,.16,.09,h/2,'timber')
                box(0,.04,.045 if sign<0 else h/2-.18,u-.29,.08,.14,'oak')
                front(sign*(u/2-.13),.03,.08,h/2-.06,.008,'iron')
                for top in (.09,h/2-.145):
                    front(sign*(u/2-.13),top,.038,.038,.012,'stain')
            delta = u/2-.16
            face([(-delta,-.012,.18),(-delta+.26,-.012,.18),(delta,-.012,1.17),
                  (delta-.26,-.012,1.17)],'cedar')
            front(-u*.21,.82,.43,.225,.017,'marble')
            front(-u*.21,.93,.36,.06,.019,tone)
            front(-u*.21,.875,.25,.022,.019,'iron')
        frame(x,y,z)
        for j in range(8):
            rect(0,(j-3.5)*(d-.14)/8,h/2-.015,w-.14,(d-.14)/8-.013,random.choice(('oak','cedar')))
        for side in (-1,1):
            box(side*(w/2-.13),0,h/2-.012,.11,d,.026,'iron')
            box(0,side*(d/2-.13),h/2-.009,w-.17,.13,.031,'timber')
        if level==1:
            rect(0,0,h/2,.58,.44,'chalk',.08)
            rect(0,0,h/2+.004,.44,.33,tone,.08)
            for sign in (-1,1):
                rect(sign*.104,0,h/2+.009,.046,.19,'white',.08)


def vertical_letter(letter, height, depth, size):
    start = len(vertices)
    glyph(0,0,depth,size,letter,'white')
    for q in range(start,len(vertices)):
        px,py,pz = vertices[q]
        normal = (px-origin[0])*sin(angle)-(py-origin[1])*cos(angle)
        vertices[q] = (px+(pz-normal)*sin(angle), py-(pz-normal)*cos(angle), origin[2]+height-normal)


def freight(b):
    x,y,w,d,h = (b[k] for k in ('x','z','w','d','h'))
    frame(x,y)
    box(0,0,.01,w,d,h-.01,'brick')
    for i in range(20):
        box(w*((i+.5)/20-.5),0,h,.13,d-.19,.035,'red')
    box(0,0,h+.038,2.32,2.32,.037,'white',pi/4)
    rect(0,0,h+.08,2.14,2.14,'red',pi/4)
    glyph(0,0,h+.092,1.49,'A','white')
    for i in range(4):
        a = i*pi/2
        u,v = (w,d) if i%2==0 else (d,w)
        frame(x+sin(a)*v/2,y-cos(a)*v/2,0,a)
        for k in range(2):
            box(0,-.018,k*(h-.15),u,.098,.15,'wine')
            box((k-.5)*(u-.17),-.02,0,.17,.09,h,'wine')
        if i%2==0:
            for k in range(19):
                box((k-9)*.32,-.032,.15,.128,.084,h-.3,'red')
            box(0,-.092,.56,1.87,.063,1.82,'red')
            vertical_letter('A',1.46,.128,1.32)
            for end in (-1,1):
                front(end*2.35,1.94,.68,.29,.083,'chalk')
                front(end*2.35,2.04,.53,.06,.09,'iron')
        else:
            for j in (-1,1):
                box(j*u*.234,-.044,.24,u*.445,.09,h-.48,'red')
                for k in (-1,1):
                    box(j*u*.234+k*.4,-.114,.17,.049,.05,h-.34,'iron')
                box(j*u*.234,-.143,1.04,.82,.061,.09,'brass')


def goods(u, width, accent, j):
    # Body of the booth stays flush with the collision box. Shelves are shallower
    # than the player's radius, even along the front of a basket.
    box(u,-.124,.66,width,.205,.089,'oak')
    for s in (-1,1):
        box(u+s*width*.36,-.128,.49,.068,.174,.17,'walnut')
    for i in range(3):
        x = u+width*(i-1)*.31
        if (i+j)%3==0:
            c = 'adobe' if accent=='red' else 'turquoise'
            lathe(x,-.151,[(.75,.055),(.83,.121),(.95,.125),(1.08,.069),(1.19,.064),(1.23,.084)],c,12)
            lathe(x,-.151,[(.90,.127),(.94,.127)],'gold',12)
            lathe(x,-.151,[(1.232,.058),(1.235,.058)],'blackwood',12)
        elif (i+j)%3==1:
            for k in range(4):
                box(x,-.126,.753+k*.079,width*.246,.202,.073,
                    [accent,'sun','felt','rug'][k],.09*(k%2))
        else:
            box(x,-.144,.748,width*.26,.206,.149,'cedar')
            for n in range(4):
                for k in range(2):
                    px = x+(n-1.5)*.103
                    lathe(px,-.094-k*.113,[(.881,.045),(.931,.061),(.974,.032)],
                          ('orange' if i else 'lime'),7)


def market(b):
    x,y,w,d,h = (b[k] for k in ('x','z','w','d','h'))
    frame(x,y)
    accent = 'teal' if x>0 or (x==0 and y>0) else 'red'
    fabric = 'turquoise' if accent=='teal' else 'orange'
    box(0,0,-.05,w,d,h+.05,'honey',top='walnut')
    for k in range(4):
        a = k*pi/2
        u,v = (w,d) if k%2==0 else (d,w)
        frame(x+sin(a)*v/2,y-cos(a)*v/2,0,a)
        box(0,-.035,0,u,.08,.38,'rock')
        n = max(1,round(u/3.1))
        for j in range(n):
            t = u*((j+.5)/n-.5)
            width = u/n-.54
            front(t,.29,width+.25,2.32,.05,'blackwood')
            for i in range(12):
                front(t,.32+.179*i,width,.161,.064,'timber' if i%3 else 'oak')
            for s in (-1,1):
                box(t+s*width*.45,-.08,.32,.08,.09,2.18,'walnut')
                box(t,-.095,1.28+s*.76,width,.065,.06,'iron')
            front(t,1.14,.83,.93,.137,'pattern' if accent=='teal' else 'rug')
            if not (abs(x)>30 and k%2):
                goods(t,width,accent,j)
            if j<n-1:
                lamp(t+u/n*.5,1.8)
            if abs(x)>30 and k%2 and j==0:
                box(0,-.14,.62,1.48,.07,1.64,'gold')
                front(0,.67,1.36,1.54,.18,accent)
                vertical_letter('A' if x<0 else 'B',1.44,.19,1.08)
        canopy(0,h-.1,u,.38,accent)
    frame(x,y)
    for i in (-1,1):
        for j in (-1,1):
            box(i*(w/2-.114),j*(d/2-.114),0,.28,.28,h+.29,'walnut')
            box(i*(w/2-.114),j*(d/2-.114),h+.29,.31,.31,.09,'brass')
    n = round(w/.52)
    for j in range(n):
        col = 'chalk' if j%2 else accent
        a = (j/n-.5)*w
        for k in range(8):
            def point(q, r):
                return a+w*q/n,(r/8-.5)*d,h+.14+.38*sin(r*pi/8)
            face([point(0,k),point(1,k),point(1,k+1),point(0,k+1)],col,two_sided=True)
    if abs(x)>30:
        for side in (-1,1):
            box(side*w*.36,0,h+.27,1.34,1.34,.282,'timber',pi/4)
            rect(side*w*.36,0,h+.56,1.34,1.34,accent,pi/4)
            star(side*w*.36,0,h+.58,.7,'light')
            star(side*w*.36,0,h+.59,.4,fabric)
        box(0,0,h+.15,2.36,2.36,.40,'walnut',pi/4)
        rect(0,0,h+.56,2.36,2.36,accent,pi/4)
        rect(0,0,h+.57,2.14,2.14,'chalk',pi/4)
        rect(0,0,h+.58,2,2,accent,pi/4)
        glyph(0,0,h+.59,1.43,'A' if x<0 else 'B','white')
    else:
        for i in (-1,1):
            box(i*1.62,0,h+.23,1.81,1.81,.31,'walnut',pi/4)
            rect(i*1.62,0,h+.55,1.81,1.81,'red' if i<0 else 'teal',pi/4)
            glyph(i*1.62,0,h+.57,1.22,'A' if i<0 else 'B','white')


def cistern(b):
    # Enclosed tiled reservoir. Square plinth matches the full, non-walkable footprint.
    x,y,w,d = (b[k] for k in ('x','z','w','d'))
    frame(x,y)
    box(0,0,0,w,d,2.85,'shell')
    box(0,0,.09,w+.02,d+.02,.56,'pattern')
    box(0,0,2.64,w+.05,d+.05,.34,'bluetile')
    box(0,0,2.98,w+.12,d+.12,.12,'chalk')
    for i in range(4):
        a = i*pi/2
        frame(x+w*.5*sin(a),y-d*.5*cos(a),0,a)
        for u in (-1.48,0,1.48):
            arch(u,.91,.42,1.01,'door')
    frame(x,y)
    lathe(0,0,[(3.1,2.05),(3.37,2.05),(3.43,1.93)],'teal',16)
    band(0,0,3.45,1.77,2.05,'gold',16)
    lathe(0,0,[(3.43,1.77),(3.44,1.77)],'water',32)
    star(0,0,3.46,1.6,'teal')
    star(0,0,3.47,1.37,'aqua')
    lathe(0,0,[(3.47,.5),(3.67,.48),(3.74,.22),(4.07,.21),(4.24,.83),(4.34,.87)],'chalk',16)
    band(0,0,4.36,.74,.87,'gold',16)
    lathe(0,0,[(4.35,.74),(4.36,.74)],'water',24)
    lathe(0,0,[(4.36,.18),(4.64,.14),(4.76,.23),(5.09,.015)],'brass',12)


def skyline():
    # The perimeter has a second row of buildings visible from street level only.
    # Put them outside the walkable floor, far enough away to leave all camera orbits clear.
    for k in range(4):
        a = k*pi/2
        for j in range(-9,10):
            t = j*8.95
            depth = (arena_d if k%2==0 else arena_w)/2+11+random.random()*3.6
            frame(t*cos(a)+depth*sin(a),t*sin(a)-depth*cos(a),0,a+pi)
            h = random.uniform(6.8,12.6)
            col = random.choice(('amber','sand','adobe','shell','clay'))
            box(0,3,-1,8.9,6,h+1,col)
            for z in (h-.32,h-3.36):
                box(0,3,z,9.1,6.29,.21,'chalk')
                for u in (-3.1,-1.55,0,1.55,3.1):
                    front(u,z-2,.66,1.13,.036,'shutter')
                    box(u,-.11,z-2.16,.88,.25,.16,'chalk')
            if j%4==0:
                dome(0,3,h,2.1,'bluetile' if j>0 else 'redtile')
            elif j%3==0:
                palm(1.2,2,h,1.41)
            else:
                box(1,2.4,h,2.72,3.1,1.24,'honey')
                box(1,2.4,h+1.24,2.91,3.35,.16,'shell')
                lathe(2,2,[(h,.04),(h+3.3,.04)],'iron',6)
                for z in (h+3.27,h+2.82):
                    box(2,2,z,1.89,.05,.06,'iron')
        finish('Skyline_'+str(k),'05 Skyline')


plaza()
markings()
tools = SimpleNamespace(**globals())
west.harbor(tools)
greenery.pathside(tools, streets.verges)
river.build(tools, streets.channel, streets.crossings)
for parcel in blocks:
    kind = parcel['name'].split('_')[0]
    if kind in ('Wharf','Fort','Riad','Oasis'):
        dict(Wharf=wharf,Fort=fort,Riad=riad,Oasis=oasis)[kind].build(parcel, tools)
    elif kind in ('Depot','Gantry','Quay'):
        west.build(parcel, tools)
    elif kind == 'Hedge':
        east.hedge(parcel, tools)
    elif kind in ('Hammam','Garden'):
        east.build(parcel, tools)
    else:
        dict(Crate=cargo, Well=cistern, Bazaar=market, Freight=freight).get(kind,building)(parcel)
    finish(parcel['name'], '03 Cover' if kind in ('Crate','Wall') else '04 Old town',parcel['x'],parcel['z'])
skyline()


# The Blender file keeps the render rig. Export only geometry to the game.
bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(ART / 'AmberSouk.fbx'), object_types={'MESH'},
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
    mesh_smooth_type='OFF', use_triangles=True, bake_anim=False, path_mode='STRIP',
    use_custom_props=False, embed_textures=False)
print('SOUK_EXPORT',len(blocks),'colliders',sum(len(p.vertices)-2 for m in bpy.data.meshes for p in m.polygons),'tris',flush=True)

scene.world = bpy.data.worlds.new('Sky')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs[0].default_value = (.51,.73,1,1)
bg.inputs[1].default_value = .7
sun = bpy.data.lights.new('Afternoon',type='SUN')
sun.energy = 4.1
sun.angle = .11
sun.color = (1,.845,.66)
light = bpy.data.objects.new('Afternoon',sun)
scene.collection.objects.link(light)
light.location = (-19,-30,45)
light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
camera = bpy.data.objects.new('Overview',bpy.data.cameras.new('Orthographic'))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = 'ORTHO'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 10
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.use_persistent_data = True
scene.render.filepath = '//AmberSouk.png'


def shot(name, aim, delta, width, size):
    camera.data.ortho_scale = width
    camera.location = Vector(aim)+Vector(delta)
    camera.rotation_euler = (-Vector(delta)).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x,scene.render.resolution_y = size
    scene.render.filepath = str(name)


def perspective(name, pos, aim, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = lens
    return cam


street = perspective('Street', (56.6,13.2,1.72), (50,4.8,1.32), 20)
vista = perspective('Vista', (-42,-11,22), (-54,7.4,1.5), 26)
market_view = perspective('Market',(40,-4,19),(51,8,1.7),26)
long_view = perspective('LongA',(-57,-18,2.4),(-51,3.6,1.9),26)
shot(SOURCE/'AmberSouk.png',(0,0,0),(0,-60,156),155,(2304,1920))
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 125
        area.spaces.active.shading.color_type = 'TEXTURE'
        area.spaces.active.overlay.show_overlays = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'AmberSouk.blend'),compress=True)
if '--no-render' not in sys.argv:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = dev.type=='OPTIX'
        if any(d.use for d in prefs.devices):
            scene.cycles.device = 'GPU'
    except TypeError:
        pass
    bpy.ops.render.render(write_still=True)
    shot(PREVIEW,(51,7,1),(12,-20,26),31,(1280,720))
    scene.cycles.samples = 20
    bpy.ops.render.render(write_still=True)
    shot(SOURCE/'Plan.png',(0,0,0),(0,0,180),153,(2142,1932))
    camera.rotation_euler = (0,0,0)
    scene.cycles.samples = 8
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_x,scene.render.resolution_y = 1600,900
    scene.cycles.samples = 18
    for cam in (street,vista,market_view,long_view):
        scene.camera = cam
        scene.render.filepath = str(SOURCE/(cam.name+'.png'))
        bpy.ops.render.render(write_still=True)
    # Studio view of the playable block only. The distant town remains in the FBX.
    scene.camera = camera
    groups['05 Skyline'].hide_render = True
    shot(SOURCE/'Overview.png',(-5,0,0),(60,-142,141),217,(2288,1584))
    frame()
    rect(0,0,-.016,500,500,'sand')
    stage = finish('Backdrop','Studio')
    stage.data.materials.clear()
    scene.cycles.samples = 12
    bpy.ops.render.render(write_still=True)
print('AMBER_BLENDER_PASS')
