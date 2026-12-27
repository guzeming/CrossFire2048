"""Shoes and fitted boots for the five Agents. Coordinates are in millimetres,
relative to the ankle, with the front of the foot towards negative Y.
"""
from math import sin, cos, pi, atan2
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Body, lining, contrast, piping, outsole, edge, lace and metal.
PALETTES = {
    'A1': 'EEE5D4 192346 2852D0 6C99F6 202133 D8CBB6 375BBD B6D7FA',
    'A2': '272534 181928 524B65 C3F334 141622 777384 363449 8EE9D5',
    'A4': '272437 151322 DA203D F45458 211421 6E1222 584E64 D29B6B',
    'A6': '32263E 1E182F 71386A E63292 181222 514564 3D3152 E1B864',
    'A8': 'F1EFF7 273966 12B5BB 79F1EB C8C3D6 BCBCCD EDEFFF 2A69BC',
}


def material(agent, index):
    code = PALETTES[agent].split()[index]
    key = agent + '_Shoes_' + code
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.diffuse_color = tuple(pow((v / 255. + .055) / 1.055, 2.4) if v > 10
                              else v / 3294.6 for v in bytes.fromhex(code)) + (1.,)
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = mat.diffuse_color
    bs.inputs['Roughness'].default_value = .49 if index != 7 else .28
    if index == 7:
        bs.inputs['Metallic'].default_value = .48
    return mat


class Shoe:
    def __init__(self, agent, side):
        self.a = agent
        self.side = side
        self.suffix = 'L' if side > 0 else 'R'
        self.verts, self.faces, self.mats, self.parts = [], [], [], []
        self.surfaces = []
        self.runner = agent in ('A1', 'A8')
        self.heel = agent in ('A4', 'A6')
        self.width = dict(A1=1., A2=.905, A4=.843, A6=.836, A8=.934)[agent]
        self.length = dict(A1=1., A2=.986, A4=.873, A6=.862, A8=.94)[agent]

    def mesh(self, name):
        if name != 'Fastenings':
            self.surfaces.append(BVHTree.FromPolygons(self.verts, self.faces))
        group = self.a + ' / ' + name + '.' + self.suffix
        angle = atan2(33., 137.)
        c, s = cos(angle), sin(angle)
        vertices = []
        for x, y, z in self.verts:
            x *= self.width
            y *= self.length
            vertices.append((self.side * (114.5 + c*x - s*y) * .001,
                             (89.8 + s*x + c*y) * .001, z*.001))
        me = bpy.data.meshes.new(group)
        faces = [face[::-1] for face in self.faces] if self.side < 0 else self.faces
        me.from_pydata(vertices, [], faces)
        keys = list(dict.fromkeys(self.mats))
        for index in keys:
            me.materials.append(material(self.a, index))
        for p, index in zip(me.polygons, self.mats):
            p.material_index = keys.index(index)
        me.update()
        ob = bpy.data.objects.new(group, me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)
        ankle = ob.vertex_groups.new(name='ankle_' + self.suffix)
        toe = ob.vertex_groups.new(name='ball_' + self.suffix)
        shin = ob.vertex_groups.new(name='leg_lower_' + self.suffix)
        for i, (_, y, z) in enumerate(self.verts):
            t = max(0., min(1., (-y*self.length-96.)/72.))
            t = t*t*(3.-2.*t)
            u = max(0., min(1., (z-137.)/88.))
            u = u*u*(3.-2.*u)
            if t:
                toe.add([i],t,'REPLACE')
            if u:
                shin.add([i],u,'REPLACE')
            if 1.-u-t > 1e-6:
                ankle.add([i], 1.-u-t, 'REPLACE')
        self.verts, self.faces, self.mats = [], [], []

    def solid(self, rings, paint, start=1, end=1, split=False):
        # All rings go counterclockwise viewed from the last section.
        n, off = len(rings[0]), len(self.verts)
        def cap(indices, color):
            # The middle point in each projected side stripe can be collinear.
            # Explicit quads avoid degenerate ear clipping on nearly flat seams.
            if split:
                self.faces.extend(tuple(indices[j] for j in face)
                                  for face in ((0,1,4,5),(1,2,3,4)))
                self.mats.extend([color,color])
            else:
                self.faces.append(tuple(indices))
                self.mats.append(color)
        for ring in rings:
            self.verts.extend(ring)
        cap(range(off,off+n)[::-1],start)
        for i in range(len(rings)-1):
            for j in range(n):
                a, b = off+j, off+(j+1)%n
                self.faces.append((a,b,b+n,a+n))
                self.mats.append(paint(i,j) if callable(paint) else paint)
            off += n
        cap(range(off,off+n),end)

    def tube(self, p, q, r, color, n=6):
        d = (Vector(q)-Vector(p)).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        frame = [r*(a*cos(2*pi*i/n)+b*sin(2*pi*i/n)) for i in range(n)]
        self.solid([[Vector(c)+v for v in frame] for c in (p,q)],color,color,color)

    def oval(self, rows, paint, start=1, end=1, n=16):
        self.solid([[(x + rx*sin(2*pi*j/n), y - ry*cos(2*pi*j/n), z)
                     for j in range(n)] for x,y,z,rx,ry in rows],paint,start,end)

    def make(self):
        # Along the last from front tip to heel. Each row is y, centre x,
        # half-width, outsole base, midsole top, vamp height.
        if self.heel:
            self.rows = [
                (-230,-6,5,  10,18,23), (-209,-6,25,4,13,32),
                (-184,-5,47,0,10,46), (-143,-2,54,0,10,56),
                (-115,0,51,4,14,68), (-91,1,45,19,32,89),
                (-58,0,42,60,72,139), (-29,0,44,84,95,166),
                (4,0,47,88,99,168), (35,0,43,89,100,158),
                (54,0,29,92,104,151), (60,0,12,95,107,144)]
        elif self.runner:
            self.rows = [
                (-222,-6,17,13,34,47), (-212,-5,38,7,30,58),
                (-187,-4,57,1,27,66), (-143,-2,64,0,27,77),
                (-110,0,62,0,28,91), (-82,2,58,4,30,113),
                (-55,1,54,7,35,132), (-29,1,53,4,40,140),
                (6,0,56,0,43,138), (35,0,54,0,45,136),
                (54,0,42,3,44,133), (64,0,18,9,47,124)]
        else:
            self.rows = [
                (-223,-6,12,12,23,34), (-214,-5,27,6,17,46),
                (-184,-4,50,0,13,59), (-143,-2,58,0,14,68),
                (-110,0,54,1,16,81), (-83,1,48,6,20,104),
                (-55,0,45,9,23,129), (-29,0,46,4,23,141),
                (4,0,49,0,25,146), (32,0,47,0,26,141),
                (52,0,34,3,26,138), (59,0,15,9,30,129)]
        self.soles()
        self.upper()
        self.ankle()
        self.detail()
        return self.parts

    def soles(self):
        sections = []
        for y,x,w,b,z,h in self.rows:
            d = z-b
            # In the x,z cross-section clockwise winding gives +Y normal.
            pts = [(-.86,0),(-1,.21),(-1.02,.41),(-1.03,.80),(-.94,1),
                   (.94,1),(1.03,.80),(1.02,.41),(1,.21),(.86,0)]
            sections.append([(x+(w+3)*a,y,b+d*f) for a,f in pts])
        def paint(i,j):
            if self.heel:
                if self.a == 'A4' and (i>2 or j in (0,8,9)):
                    return 2
                return 4 if j not in (3,5) else 5
            if j in (9,0,8):
                return 4
            if self.a == 'A2':
                return 3 if j in (1,7) and i>2 else 1
            if i in (0,5,6,9):
                return 2 if j in (1,2,6,7) else 3
            if j in (3,5):
                return 5
            return 0
        self.solid(sections,paint,4,2 if self.runner else 4)
        if self.heel:
            heel = 2 if self.a == 'A4' else 1
            self.oval([(0,29,0,11,14),(0,29,5,12,14),(0,28,53,14,16),
                       (0,24,75,23,27),(0,16,89,37,38),(0,14,95,43,42)],
                      lambda i,j: 4 if i==0 else 5 if i==1 and j in (0,1,14,15) else heel,
                      4,1,10)
        self.mesh('Heel and tread')

    def upper(self):
        # Three hard facets at the sole, rounder upper bevels and a flat tongue.
        self.contour = [(0.,1.),(.37,.97),(.65,.86),(.87,.65),(.98,.34),(.96,0)]
        path = [(-a,b) for a,b in self.contour[1:][::-1]] + self.contour
        def paint(i,j):
            if not self.runner:
                if i==0 and self.a=='A6':
                    return 2
                return 1 if j in (0,9,10) or i>=9 else 0
            if i==0 or i>8:
                return 2
            if i>=3 and 3<=j<=6:
                return 1
            return 0
        self.solid([[(x+w*a,y,z-2+(h-z+2)*f) for a,f in path]
                    for y,x,w,b,z,h in self.rows],paint,2 if self.runner else 0,1)
        self.mesh('Upper')

    def ankle(self):
        # Shaft and collar. A slight lean compensates for the rest shin angle.
        if self.a == 'A1':
            rows=[(0,0,80,45,52),(0,1,116,52,59),(0,0,139,53,61),(0,-1,145,51,60)]
        elif self.a == 'A8':
            rows=[(0,0,87,47,53),(0,0,132,55,62),(0,-6,157,55,62),
                  (0,-7,177,57,65),(0,-7,183,54,61)]
        elif self.a == 'A2':
            rows=[(0,0,100,45,54),(0,0,127,52,60),(-1,-5,160,53,59),(-1,-5,170,52,58)]
        elif self.a == 'A4':
            rows=[(0,5,105,44,49),(0,0,150,53,60),(-1,-5,180,52,58),
                  (-2,-10,209,54,61),(-4,-17,264,69,72),(-4,-18,279,70,74),
                  (-4,-18,286,68,72)]
        else:
            rows=[(0,5,105,44,49),(0,0,149,53,60),(-1,-5,182,54,58),
                  (-2,-10,200,56,61),(-2,-10,205,55,59)]
        def paint(i,j):
            if i == len(rows)-2:
                return 2 if self.a in ('A4','A8') else 1
            if self.runner:
                return 2 if j in (6,7,8,9) else 0
            return 1 if j in (0,7,8,15) else 0
        x,y,z,rx,ry = rows[-1]
        rows.append((x,y,z,rx-7,ry-7))
        rows.append((x,y,z-12,rx-9,ry-9))
        self.oval(rows,lambda i,j: 1 if i>=len(rows)-3 else
                  (2 if self.a in ('A4','A8') and i==len(rows)-4 else paint(i,j)))
        self.mesh('Collar')

    def detail(self):
        def strip(points, mat):
            # Decorative inlaid stripes following the outward curve of the shoe.
            for side in (-1,1):
                rings = []
                mid = [tuple((a+b)/2 for a,b in zip(v,w))
                       for v,w in zip(points,points[1:])]
                samples = [p for pair in zip(points,mid) for p in pair] + points[-1:]
                for x,y,z,span in samples:
                    rim = []
                    for yy in (y-span, y, y+span):
                        hits = [surf.ray_cast((side*100,yy,z),(-side,0,0))[0]
                                for surf in self.surfaces]
                        outer = max((abs(v.x) for v in hits if v is not None), default=x)
                        rim.append((side*(outer+2.4),yy,z))
                    rings.append([(a-6*side,b,c) for a,b,c in rim]+rim[::-1])
                self.solid([r[::-1] for r in rings] if side==1 else rings, mat,mat,mat,split=True)
        if self.runner:
            strip([(58,-103,28,10),(59,-98,49,13),(48,-84,79,15),
                   (30,-72,104,10)],2)
            strip([(51,-63,29,12),(56,-52,50,13),(54,-33,78,19),
                   (49,-13,113,15),(43,9,127,8)],2)
            strip([(53,-73,44,4),(57,-62,60,5),(51,-43,84,5),
                   (39,-31,108,4)],3)
            strip([(42,31,42,14),(47,23,67,17),(46,13,95,18),
                   (39,23,115,6)],2)
            strip([(56,-169,27,4),(58,-162,40,8),(51,-148,55,10),
                   (40,-130,72,7),(27,-124,82,4)],2)
            z = 163 if self.a=='A1' else 200
            self.oval([(0,49,z-64,15,10),(0,60,z-27,13,8),
                       (0,64,z,13,5)],2,1,3,8)
        elif self.a == 'A4':
            strip([(40,20,138,8),(52,7,155,18),(52,-12,182,12),
                   (47,-34,205,5)],2)
            strip([(54,-6,222,3),(57,-19,240,10),(59,-37,262,4)],2)
        elif self.a == 'A6':
            strip([(42,20,121,5),(53,2,154,12),(54,-10,182,6),
                   (51,-23,203,3)],7)
        else:
            strip([(48,-160,18,3),(53,-140,32,5),(51,-113,52,6),
                   (45,-82,74,4)],2)
        if self.runner or self.a=='A4':
            ys = [-142,-126,-110,-94,-78,-62] if self.runner else [-91,-82,-73,-63,-57,-55,-56,-60,-64,-67,-71,-76,-80,-84]
            zs = [78,85,92,104,117,129] if self.runner else [91,105,119,133,149,164,179,194,209,224,239,254,269,282]
            if self.a=='A8':
                ys += [-62,-66]
                zs += [149,168]
            width = 24 if self.runner else 18
            lace = 3.2 if self.runner else 2.05
            self.solid([[(-width-4,y+5,z-8),(-width-4,y-3,z+3),
                         (width+4,y-3,z+3),(width+4,y+5,z-8)]
                        for y,z in zip(ys,zs)],1,1,1)
            for i in range(len(zs)-1):
                for sign in (-1,1):
                    w=width*sign
                    self.tube((w,ys[i]-4,zs[i]+4),
                              (-w,ys[i+1]-4,zs[i+1]+4),lace,6,5)
                    self.tube((w,ys[i]+1,zs[i]), (w,ys[i]-6,zs[i]+5),lace*1.63,7,7)
        else:
            for sign in (-1,1):
                self.tube((sign*39,-106,61), (sign*40,-50,111), 3, 2)
                self.tube((sign*40,-50,111), (sign*47,-24,139), 2, 7)
        self.mesh('Fastenings')


def build(id):
    return [obj for side in (1,-1) for obj in Shoe(id,side).make()]
