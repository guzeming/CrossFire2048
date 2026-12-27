"""The optional Kestrel and Porcelain accessories. Dimensions in millimetres."""
from math import sin, cos, pi
from mathutils import Vector, Matrix
import bpy


def finish(agent, code):
    name = agent + '_Companion_' + code
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    mat.diffuse_color = tuple(pow((v/255.+.055)/1.055, 2.4) if v>10 else v/3294.6
                              for v in bytes.fromhex(code))+(1.,)
    bs.inputs['Base Color'].default_value = mat.diffuse_color
    bs.inputs['Metallic'].default_value = .48 if code in (CARBON,STEEL,BRASS) else .18
    bs.inputs['Roughness'].default_value = .34
    if code in (LAMP,SUN):
        bs.inputs['Emission Color'].default_value = mat.diffuse_color
        bs.inputs['Emission Strength'].default_value = 2.
    return mat


CARBON, INK, STEEL = '202038','0A0B1A','4F536D'
RED, CRIMSON, FLAME = 'DA162E','850F28','FF4537'
BRASS, SUN = 'DD893A','FFBC40'
CHINA, FROST, BLUE = 'FFF8F4','CCCFE9','2D51AC'
LAMP, JADE = '48FFF4','0AB9CD'


class Gadget:
    def __init__(self, agent, angle):
        self.agent = agent
        self.angle = angle
        self.parts = []
        self.verts, self.faces, self.paints = [], [], []

    def mesh(self, label):
        name = self.agent + ' / ' + label
        me = bpy.data.meshes.new(name)
        rot = Matrix.Rotation(self.angle,3,'Z')
        pos = Vector((.46,-.02,1.74))
        me.from_pydata([pos+rot@Vector(v)*.001 for v in self.verts],[],self.faces)
        codes = list(dict.fromkeys(self.paints))
        for code in codes:
            me.materials.append(finish(self.agent, code))
        for face,c in zip(me.polygons,self.paints):
            face.material_index = codes.index(c)
        me.update()
        obj = bpy.data.objects.new(name,me)
        bpy.context.collection.objects.link(obj)
        self.parts.append(obj)
        self.verts, self.faces, self.paints = [], [], []

    def rings(self, rings, colors, cap=None):
        # Require positive winding towards the next section for both wings.
        v = [Vector(x) for x in rings[0]]
        d = Vector(rings[-1][0])-v[0]
        if (v[1]-v[0]).cross(v[2]-v[1]).dot(d)<0:
            rings = [r[::-1] for r in rings]
        i,n = len(self.verts),len(v)
        for ring in rings:
            self.verts.extend(ring)
        self.faces.append(tuple(reversed(range(i,i+n))))
        self.paints.append(colors[0])
        for c in colors:
            for j in range(n):
                a,b = i+j, i+(j+1)%n
                self.faces.append((a,b,b+n,a+n))
                self.paints.append(c)
            i+=n
        self.faces.append(tuple(range(i,i+n)))
        self.paints.append(cap or colors[-1])

    def body(self, rows, colors, sides=10):
        self.rings([[(rx*sin(j*2*pi/sides),y-ry*cos(j*2*pi/sides),z)
                     for j in range(sides)] for z,y,rx,ry in rows], colors)

    def pin(self, p, q, r, color, neck=None, n=10):
        d = (Vector(q)-Vector(p)).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        pattern = [u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
        self.rings([[Vector(c)+width*b for b in pattern]
                    for c,width in ((p,r),(q,neck or r))],[color])

    def blade(self, a, b, width, thick, color, tip, normal=(1,0,0), ridge=.45):
        # Slim, faceted pointed shells, with a raised central rib.
        p, q = Vector(a), Vector(b)
        d = (q-p).normalized()
        t = d.cross(Vector(normal)).normalized()
        n = t.cross(d)
        self.rings([[p.lerp(q,f)+t*(w*width*sw)+n*(h*thick*sh)
                     for w,h in ((0,1),(-1,0),(0,-.62),(1,0))]
                    for f,sw,sh in ((0,.32,.6),(ridge,1,1),(.87,.28,.44),(1,.035,.085))],
                   [color,color,tip])


def kestrel():
    g = Gadget('A4',-1.05)
    # The breast and neck overlap to allow the head to pivot independently.
    g.body([(-62,25,16,23),(-41,17,34,41),(-4,0,41,45),
            (27,-10,38,39),(46,-18,22,26),(68,-20,20,21)],
           [INK,CARBON,CRIMSON,CARBON,STEEL])
    g.body([(-42,5,16,21),(-10,-14,30,35),(24,-17,33,37),
            (34,-20,18,29)], [CRIMSON,RED,FLAME],8)
    g.blade((0,-51,28),(0,-43,-27),10,4,INK,BRASS,(0,-1,0))
    g.mesh('Kestrel | Keel')
    g.body([(45,-22,20,22),(62,-27,31,32),(77,-27,36,37),
            (91,-21,39,42),(108,-17,29,30),(113,-12,16,20)],
           [INK,CARBON,INK,RED,FLAME])
    g.pin((0,-48,79),(0,-83,74),16,BRASS,8,6)
    g.pin((0,-81,76),(0,-90,60),9,INK,1,6)
    for s in (-1,1):
        g.blade((s*15,-59,93),(s*46,47,99),11,10,RED,INK,(s,0,0))
        g.blade((s*19,-42,105),(s*36,32,113),10,7,FLAME,CRIMSON,(s,0,0))
        g.blade((s*23,-45,63),(s*30,18,42),12,7,STEEL,RED,(s,0,0))
        g.pin((s*21,-39,81),(s*37,-48,81),11,INK,10)
        g.pin((s*36,-47,81),(s*39,-49,81),8,BRASS,7)
        g.pin((s*38,-49,81),(s*40,-50,81),5.3,SUN,4.6)
        g.pin((s*40,-50,81),(s*41,-51,81),2,INK)
    g.mesh('Kestrel | Optics')
    for s in (-1,1):
        norm = (s,0,0)
        # Individual tapered overlapping primary feathers, dark tips and red coverts.
        for i in range(4):
            x = (32+4*i)*s
            g.blade((x,-7-i*9,20-i*6),
                    (x*.70,126-i*22,-96+i*10),15-i,8,INK if i%2==0 else CARBON,
                    CRIMSON,norm)
        g.blade((35*s,-21,34),(50*s,103,-43),29,14,RED,CRIMSON,norm)
        g.blade((43*s,-26,22),(60*s,62,-56),19,8,CRIMSON,RED,norm)
        g.blade((42*s,-27,29),(63*s,55,-17),14,11,FLAME,INK,norm)
        g.blade((57*s,8,13),(61*s,31,-4),3,2,BRASS,SUN,norm)
        g.pin((s*31,-14,12),(s*53,-14,12),13,INK,11)
        g.pin((s*52,-14,12),(s*55,-14,12),8,STEEL)
        g.pin((s*54,-14,12),(s*56,-14,12),4,BRASS)
        g.mesh('Kestrel | Folded wing.'+('L' if s>0 else 'R'))
    for i in range(-2,3):
        g.blade((i*6,28,-26),(i*16,146-8*abs(i),-123+6*abs(i)),
                12,6,CARBON if i%2 else CRIMSON,FLAME,(0,1,1))
    for s in (-1,1):
        g.pin((s*19,9,-31),(s*19,4,-68),9,INK,6)
        g.pin((s*19,4,-65),(s*19,-6,-91),5,BRASS,4)
        for j in (-1,1):
            g.pin((s*19,-6,-89),(s*19+j*6,-26,-94),4,STEEL,3)
            g.pin((s*19+j*6,-26,-94),(s*19+j*7,-27,-103),3,INK,1)
    g.mesh('Kestrel | Tail and talons')
    return g.parts


def petal():
    g = Gadget('A8',-.44)
    # Layered iris with a tiny, illuminated medical cross.
    for a,b,r,t,c in [(25,15,10,26,CHINA),(15,5,26,31,FROST),
                      (5,-6,31,30,BLUE),(-6,-13,30,27,CARBON),
                      (-13,-15,27,25,JADE),(-15,-21,25,23,INK),
                      (-21,-23,19,17,STEEL),(-23,-26,16,14,JADE),
                      (-26,-29,14,11,LAMP)]:
        g.pin((0,a,0),(0,b,0),r,c,t,16)
    for x,z in ((8,0),(0,8)):
        g.pin((-x,-30,-z),(x,-30,z),2.5,BLUE,n=4)
    for i in range(8):
        x,z = 25*cos(i*pi/4),25*sin(i*pi/4)
        g.pin((x,-14,z),(x,-18,z),1.6,CHINA,n=6)
    g.mesh('Petal | Iris')
    for s in (-1,1):
        for j in (-1,1):
            root = Vector((s*21,1,12*j))
            end = Vector((s*(101 if j>0 else 89),10,76 if j>0 else -58))
            d = (end-root).normalized()
            up = Vector((-d.z,0,d.x)).normalized()
            g.pin(root,root+d*20,7,CARBON,6)
            pivot = root+d*12
            for depth,r,color in ((8,8,BLUE),(10,6,JADE),(12,4,LAMP)):
                g.pin(pivot,pivot+Vector((0,-depth,0)),r,color)
            norm = (0,-1,.08)
            g.blade(root+d*15,end,23,9,BLUE,JADE,norm,.49)
            g.blade(root+d*17+Vector((0,-3,0)),end+Vector((0,-3,0)),
                    21,10,CHINA,FROST,norm,.46)
            p = root+d*21+Vector((0,-11,0))
            g.blade(p,p+d*30+up*5,4,3,FROST,JADE,norm)
            g.blade(root+d*18+up*12,end-d*16+up*9,6,3,FROST,BLUE,norm)
            g.mesh('Petal | '+('Upper' if j>0 else 'Lower')+('.L' if s>0 else '.R'))
    return g.parts


def build(id):
    if id=='A4':
        return kestrel()
    if id=='A8':
        return petal()
    return []
