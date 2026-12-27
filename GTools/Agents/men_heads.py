"""Breaker and Refraction. Facial planes and swept locks in millimetres about z=1.8m."""
import bpy
import bmesh
from mathutils import Vector
from math import sin, cos, pi, sqrt, exp
from functools import lru_cache
from collections import defaultdict

# Facial maquette. The centre columns run down the nasal bridge,
# philtrum, mental crease and chin; the outer columns pick out the
# zygomatic arches and the mandibular angle below the earlobe.
# z, half-width, depth at x=0,5,9,13,17,24,33,44,53, temple, occiput.
SHAPE = [
(-83, 16,[-49,-49,-49,-48,-48,-47,-45,-42,-39],-32,  2),
(-80, 24,[-61,-61,-61,-60,-60,-59,-57,-54,-48],-17, 32),
(-75, 33,[-65,-65,-65,-65,-64,-64,-62,-59,-49], -5, 54),
(-68, 43,[-67,-67,-67,-66,-66,-65,-63,-57,-44],  7, 76),
(-60, 53,[-66,-66,-66,-65,-65,-64,-58,-51,-37], 18, 88),
(-51, 62,[-64,-64,-64,-64,-63,-61,-55,-46,-35], 25, 99),
(-46, 66,[-64,-64,-63,-63,-62,-60,-54,-44,-31], 27,106),
(-40, 66,[-70,-70,-70,-68,-66,-62,-55,-44,-30], 27,111),
(-34, 66,[-71,-71,-71,-70,-68,-64,-56,-44,-30], 27,115),
(-28, 66,[-72,-72,-71,-71,-69,-65,-57,-45,-32], 27,119),
(-22, 66,[-70,-71,-70,-69,-67,-63,-57,-50,-36], 27,123),
(-14, 67,[-68,-69,-68,-65,-63,-61,-59,-55,-42], 27,128),
(-10, 68,[-73,-71,-68,-65,-62,-60,-59,-56,-44], 28,130),
( -7, 69,[-80,-76,-73,-72,-63,-60,-59,-57,-48], 28,131),
( -3, 71,[-88,-83,-78,-76,-65,-60,-60,-58,-50], 29,132),
(  1, 72,[-92,-89,-79,-76,-65,-60,-60,-59,-51], 29,133),
(  5, 73,[-91,-88,-78,-70,-63,-60,-61,-59,-53], 30,134),
( 11, 75,[-87,-83,-73,-65,-62,-60,-62,-61,-55], 30,135),
( 19, 77,[-81,-78,-70,-64,-61,-61,-63,-62,-56], 31,136),
( 26, 78,[-76,-74,-67,-62,-59,-60,-62,-60,-53], 31,137),
( 33, 78,[-71,-68,-63,-59,-57,-57,-58,-57,-50], 32,138),
( 40, 77,[-68,-66,-62,-58,-56,-56,-57,-55,-48], 33,139),
( 47, 76,[-69,-67,-62,-58,-56,-56,-57,-56,-47], 33,139),
( 51, 76,[-70,-69,-66,-62,-60,-59,-60,-58,-48], 33,139),
( 57, 76,[-71,-71,-70,-69,-68,-67,-66,-62,-52], 33,139),
( 63, 76,[-71,-71,-71,-70,-70,-69,-67,-62,-52], 33,138),
( 71, 77,[-70,-70,-70,-69,-68,-67,-65,-60,-51], 33,137),
( 84, 78,[-68,-68,-67,-67,-66,-65,-63,-59,-50], 33,134),
( 97, 78,[-64,-64,-63,-63,-62,-61,-59,-55,-46], 34,130),
(118, 75,[-55,-55,-55,-55,-54,-52,-49,-45,-38], 34,121),
(137, 66,[-39,-39,-39,-39,-38,-36,-33,-28,-22], 34,108),
(154, 45,[-17,-17,-17,-16,-15,-13, -9, -6, -2], 35, 88),
(163, 24,[  4,  4,  5,  6,  7,  8, 10, 11, 13], 35, 65),
(166,  7,[ 25, 25, 25, 25, 26, 26, 26, 27, 27], 35, 45)]

def hermite(a,b,c,d,t):
    return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))

def subdivide(pts,n,closed=False):
    p = [pts[-1] if closed else pts[0]] + pts + (pts[:2] if closed else [pts[-1]])
    return [hermite(*p[i:i+4],j/n) for i in range(len(p)-3) for j in range(n)]+([] if closed else [pts[-1]])

def row(r):
    z,w,face,t,b=r
    k=min(1,w/69)
    return [(x*k,y,z) for x,y in zip((0,5,9,13,17,24,33,44,53),face)]+[
        (w*.86,face[-1]*.74+t*.26,z),(w*.97,face[-1]*.30+t*.7,z),
        (w,t,z),(w*.93,t+.44*(b-t),z),(w*.74,t+.74*(b-t),z),
        (w*.42,t+.94*(b-t),z),(0,b,z)]

@lru_cache(maxsize=1)
def face_rings():
    rows=[]
    for r in SHAPE:
        v=row(r)
        rows.append(subdivide([Vector(p) for p in v+[(-x,y,z) for x,y,z in reversed(v[1:-1])]],3,True))
    rings = [list(r) for r in zip(*(subdivide(list(strip),2) for strip in zip(*rows)))]
    for _ in range(12):
        old = [ring[:] for ring in rings]
        for i in range(1,len(rings)-1):
            for j,p in enumerate(old[i]):
                k=max(0,min(1,(abs(p.x)-13)/22))
                a=.10+(.31 if p.z<15 else .14)*k
                avg=(old[i-1][j]+old[i+1][j])*.5
                rings[i][j]=p.lerp(avg,a)
    return rings

def at(x,z):
    def sample(pts):
        for (a,c,_),(b,d,_) in zip(pts,pts[1:]):
            if a<=abs(x)<=b:return c+(d-c)*(abs(x)-a)/(b-a)
        return 20
    rings=face_rings()
    for r,s in zip(rings,rings[1:]):
        if r[0].z<=z<=s[0].z:
            return sample(r)+(sample(s)-sample(r))*(z-r[0].z)/(s[0].z-r[0].z)
    return 0

class Model:
    def __init__(self,code):
        self.code=code
        self.materials={}
        self.geometry=defaultdict(lambda:([],[],[]))
        self.color('Skin','CF8058' if code=='A1' else 'CE906A')
        self.color('Bronze','995135')
        self.color('Inner','743832')
        self.color('Ink','181321')
        self.color('Crystal','F3EBD8')
        self.color('Gold','F6BF6C',metal=.55)
        self.color('Shadow','462323')
        if code=='A1':
            self.color('Lid','A45E42')
            self.color('Fold','6A3124')
            self.color('Lower lip','C67251')
            self.color('Upper lip','9B4933')
            self.color('Sclera','D4B999')
            self.color('Honey','AF6037')
            self.color('Gleam','FFFEF3')
            self.color('Enamel','E9CFB0')
            self.color('Highlight','EA9665')
            self.color('Hair','181729')
            self.color('Sweep','302F4E')
            self.color('Glint','484566')
            self.color('Deep','0F1020')
            self.color('Reef','00788E')
            self.color('Spray','17B4BE')
            self.color('Root','073950')
        else:
            self.color('Hair','C8C0CD')
            self.color('Sweep','E9E1DD')
            self.color('Glint','FFF5DC')
            self.color('Deep','756981')
            self.color('Reef','615869')
            self.color('Spray','938390')
            self.color('Root','483643')
            for n,c in [('Graphite','141631'),('Indigo','222448'),('Glass','383767'),
                        ('Flash','4A497E'),('Base','0B1221'),('Rim','848CA9')]:
                self.color(n,c,.36,.28)
            self.color('Ion','0099FC',em=.8)
            self.color('Beam','66FFFF',em=3.0)

    def color(self,name,c,metal=0.0,rough=.58,em=0):
        val=[int(c[i:i+2],16)/255 for i in (0,2,4)]
        col=[x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in val]+[1.]
        m=bpy.data.materials.new(self.code+'.Head.'+name)
        m.diffuse_color=col
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=col
        p.inputs['Roughness'].default_value=rough
        p.inputs['Metallic'].default_value=metal
        p.inputs['Specular IOR Level'].default_value=.17
        if em:
            p.inputs['Emission Color'].default_value=col
            p.inputs['Emission Strength'].default_value=em
        self.materials[name]=m

    def mesh(self,name,points,faces,paint,smooth=False):
        v,f,attr=self.geometry[name]
        off=len(v)
        v.extend([(x*.001,y*.001,1.8+z*.001) for x,y,z in points])
        for i,face in enumerate(faces):
            f.append([off+k for k in face])
            attr.append((paint if isinstance(paint,str) else paint[i],smooth))

    def rings(self,name,rows,paint,smooth=False,cap=True):
        n=len(rows[0]); h=len(rows)
        fs=[[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(h-1) for i in range(n)]
        if cap:
            fs.extend([list(range(n))[::-1],list(range((h-1)*n,h*n))])
        if not isinstance(paint,str):paint=paint*(h-1)+([paint[0]]*2 if cap else [])
        self.mesh(name,[pt for ring in rows for pt in ring],fs,paint,smooth)

    def ball(self,name,pos,r,paint,n=10):
        x,y,z=pos; a,b,c=r
        rows=[]
        for lat in (-1.37,-.82,-.4,0,.4,.82,1.37):
            rows.append([(x+a*cos(lat)*cos(2*pi*i/n),y+b*cos(lat)*sin(2*pi*i/n),z+c*sin(lat)) for i in range(n)])
        self.rings(name,rows,paint,True)

    def flush(self):
        result=[]
        for name,(vs,fs,attrs) in self.geometry.items():
            title=self.code+' | '+name
            mesh=bpy.data.meshes.new(title)
            mesh.from_pydata(vs,[],fs)
            palette=list(dict.fromkeys(a[0] for a in attrs))
            for k in palette:mesh.materials.append(self.materials[k])
            for face,(key,s) in zip(mesh.polygons,attrs):
                face.material_index=palette.index(key)
                face.use_smooth=s
            bm=bmesh.new()
            bm.from_mesh(mesh)
            if name in ('Iris','Glare','Eyelids','Brows','Mouth','Nose','Eyes','Creases'):
                for f in bm.faces:
                    if f.normal.y>0:f.normal_flip()
            else:
                bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
            bm.to_mesh(mesh);bm.free();mesh.update()
            obj=bpy.data.objects.new(title,mesh)
            bpy.context.collection.objects.link(obj)
            obj.vertex_groups.new(name='head_0').add(list(range(len(vs))),1.0,'REPLACE')
            result.append(obj)
        return result

def skull(m):
    rows=[]
    for ring in face_rings():
        pts=list(ring)
        if m.code=='A2':
            pts=[(x*(.90+.045*max(-1,min(1,z/40))),y+3-min(1,max(0,(z-40)/50))*8,
                  z+1-min(1,max(0,(z-70)/40))*6) for x,y,z in pts]
        rows.append(pts)
    m.rings('Facial planes',rows,'Skin',True)
    for s in (-1,1):
        # attached, swept ear shell with rolling helix
        ear=[(73,19,41),(83,10,49),(93,13,49),(99,25,42),(98,33,27),(91,30,12),(85,26,-3),(77,17,-9),(73,10,-3),(75,7,15)]
        center=Vector((85,10,22))
        bands=[]
        for k,d in [(.42,17),(.85,11),(1,0),(.88,-6),(.69,-6),(.64,-2),(.33,0)]:
            band=[]
            for p in ear:
                x,y,z=center.lerp(Vector(p),k)
                band.append((x*s,y+d,z))
            bands.append(subdivide([Vector(p) for p in band],2,True))
        m.rings('Ears',bands,'Skin',True)
        m.ball('Ears',(s*86,10,21),(6,3,13),'Bronze')
        m.ball('Ears',(s*83,7,17),(3,2,6),'Inner')
        m.ball('Ears',(s*83,11,1),(4,3,4),'Gold')
        if m.code=='A2' or s<0:
            loop=[]
            for i in range(15):
                q=i*2*pi/14
                loop.append([(s*(84+1.7*cos(t)),13+(7+1.7*sin(t))*sin(q),-5+(10+1.7*sin(t))*cos(q)) for t in [j*2*pi/6 for j in range(6)]])
            m.rings('Ears',loop,'Gold',True,False)

def expression(m):
    def ribbon(name, controls, paint, depth=.65, bulge=0, n=4, segments=4):
        lines = subdivide([Vector(p) for p in controls],n)
        pts=[]
        for j,(x,hi,lo) in enumerate(lines):
            for k in range(segments+1):
                t=k/segments
                z=(1-t)*hi+t*lo
                offset=depth+bulge*sin(pi*t)*sin(j*pi/(len(lines)-1))
                pts.append((x,at(x,z)-offset,z))
        w=segments+1
        fs=[[k,k+1,k+1+w,k+w] for k in range(len(pts)-w) if (k+1)%w]
        m.mesh(name,pts,fs,paint,True)

    for s in (-1,1):
        bias=1.6 if s<0 else -.65
        def eye(lines,c,depth=.6,bulge=.0,name='Eyelids'):
            ribbon(name,[(x*s,a+bias,b+bias) for x,a,b in lines],c,depth,bulge)
        eye([(12,43,40),(18,49,42),(30,51,44),(41,52,47),(50,50,48),(55,51,50.8)],'Lid',.3,1.6)
        eye([(14,46,45),(22,49,47.8),(33,50.6,49.5),(45,51,50.3),(52,52,51.9)],'Fold',1.4,1.2)
        eye([(13,39,38.8),(20,39,35),(30,38,33),(43,41,37),(53,47,46.8)],'Lower lip',.4,.75)
        eye([(15,36,35.7),(23,34,33.3),(31,33,32.5),(42,36,35.8)],'Bronze',1.2)
        # Tapered upper lid and tear duct. The iris and pupil are clipped
        # into the living aperture before being projected over the cornea.
        eye([(12,39.4,39),(19,44.4,38),(29,47,37.4),(40,48.8,39.3),
             (47,49.5,43.4),(54,50.2,48),(57,51,50.7)],'Ink',2.2,.8)
        profile = [(14,39.6,39.3),(19,42.3,38.7),(28,44.3,38.2),
                   (36,45.6,39.3),(44,46.5,41.8),(50,47.5,47.1)]
        eye(profile,'Sclera',3.2,2.1,'Eyes')
        eye([(49,47.9,47.2),(54,49,48.3),(59,50,49.9)],'Ink',1.6)
        eye([(15,43.1,42.4),(21,45.8,44.5),(30,47.8,47.2),(45,49.6,49.3)],'Shadow',2.5,.7)
        def iris(cx,cz,rx,rz,c,offset):
            lines=[]
            for j in range(25):
                t=(j+.08)/24.16*pi
                x=cx-rx*cos(t)
                for (x1,a,b),(x2,u,v) in zip(profile,profile[1:]):
                    if x1<=x<=x2:
                        q=(x-x1)/(x2-x1)
                        hi=min(cz+rz*sin(t),a*(1-q)+u*q+.75)
                        lo=max(cz-rz*sin(t),b*(1-q)+v*q-.15)
                        if hi>lo:lines.append((s*x,hi+bias,lo+bias))
                        break
            if len(lines)>1:
                ribbon('Iris',lines,c,offset,.33,n=1)
        x=31.3+s*.8
        iris(x,43.5,6.8,6.8,'Ink',5.4)
        iris(x,43.2,5.24,5.27,'Honey',5.81)
        iris(x,43.7,4.41,5.04,'Shadow',6.12)
        iris(x,43.55,3.48,4.1,'Ink',6.37)
        iris(x-s*1.85,43.69,1.05,1.02,'Gleam',6.82)
        iris(x+s*3,40.2,.55,.46,'Crystal',6.9)
        # A low, sweeping brow with a shaved break on the right.
        brow=[(9,58,54),(14,60,52),(24,64,54),(35,68,58),(42,69,61)]
        tail=[(46,69,62),(51,68,63),(57,65,62),(64,58,57.5)]
        if s<0:
            eye(brow,'Hair',1.15,1.6,'Brows')
            eye(tail,'Hair',1.15,1.,'Brows')
        else:
            eye(brow+tail,'Hair',1.15,1.65,'Brows')
        for i in range(3):
            eye([(10+i*2,55+i,54+i),(13+i*2,59+i,58+i),(17+i*2,62+i,61.7+i)],'Ink',1.5,.6,'Brows')
        # Individual nostril wings, septal shadow, smile crease and orbital highlights.
        def line(pts,c,d=.52,name='Nose'):
            ribbon(name,[(x*s,h,l) for x,h,l in pts],c,d,.32)
        line([(2,-6,-7),(6,-4,-7.6),(10,-4.8,-7.5),(14,-6.2,-6.7)],'Fold')
        line([(4,-6,-6.5),(7,-4.8,-6.9),(11,-5.4,-6.7),(13,-6.5,-6.6)],'Shadow',1.)
        line([(12,-7,-7.2),(14,-5,-6.3),(15,0,-4.6),(15.4,1,.5)],'Bronze')
        line([(6,10,8.8),(7,4,3),(8,1,.8)],'Highlight')
        line([(48,39,38.8),(54,42,41.1),(59,42,41.9)],'Bronze',.6,'Creases')
    ribbon('Nose',[(-4,2,1),(-2,5,2.2),(2,4,2),(4,2,1.8)],'Highlight')
    # Sculpted lips follow a rising, off-centre smirk. Individual upper
    # incisors sit in a continuous dark recess, with a warm gumline.
    lip=[(-39,-19,-19.7),(-33,-23,-27),(-25,-26,-34),(-15,-27,-37),
         (-6,-27.4,-38),(0,-28,-38.8),(8,-28.6,-39),(16,-29,-38.4),
         (24,-29.8,-36.6),(31,-29,-32),(35,-27,-27.3)]
    ribbon('Mouth',[(x,a+2,b-2) for x,a,b in lip[1:-1]],'Upper lip',.32,.8)
    ribbon('Mouth',[(x,b,b-4*sin(pi*(j+.5)/9)) for j,(x,a,b) in enumerate(lip[1:-1])],
           'Lower lip',.42,1.8)
    ribbon('Mouth',lip,'Shadow',1.14,.42)
    ribbon('Mouth',[(-28,-25,-27),(-20,-27.3,-33.3),(-9,-28.4,-35.1),(0,-29.3,-36.2),
                    (11,-30.4,-36.1),(21,-30.6,-35.4),(25,-30.8,-31.5)],'Sclera',1.64,.21)
    teeth=[(-26,-26.6,-29),(-23,-27.5,-31.8),(-17,-28,-33.9),(-10,-28.5,-34.9),
           (-2,-29.5,-35.9),(6,-30,-36.2),(13,-30.6,-35.7),(19,-30.8,-35.1),(23,-31,-33.6)]
    for i,((x,h,l),(u,a,b)) in enumerate(zip(teeth,teeth[1:])):
        ribbon('Mouth',[(x+.15,h+.48,l+.85),((x+u)/2,(h+a)/2,(l+b)/2-.25),
                        (u-.15,a+.48,b+.8)],'Enamel' if i in (0,1,6,7) else 'Crystal',1.98,.16)
    ribbon('Mouth',[(-19,-40,-40.2),(-9,-41,-42.1),(1,-41.7,-42.7),(10,-42,-42.4)],'Highlight',2.34)
    ribbon('Mouth',[(-16,-44,-44.4),(-6,-45,-46.7),(6,-46,-47.5),(15,-45.5,-45.9)],'Bronze',1.1)
    ribbon('Mouth',[(-42,-23,-23.4),(-40,-18,-21),(-36,-15,-16.3),(-31,-14,-14.2)],'Bronze')
    ribbon('Mouth',[(32,-23,-23.3),(35,-25,-27),(36,-26,-29)],'Bronze')


def visor(m):
    # A folded dark glass shield, raked upward at the temples.
    half=[[(0,-77,-94),(17,-71,-87),(32,-59,-79),(47,-39,-68),(58,-2,-58)],
          [(0,-92,-54),(22,-83,-50),(47,-68,-42),(62,-43,-34),(73,-1,-26)],
          [(0,-101,-2),(27,-88,3),(49,-76,9),(64,-54,12),(80,-4,12)],
          [(0,-91,38),(28,-86,45),(52,-70,50),(67,-53,55),(82,-4,56)],
          [(0,-80,79),(27,-76,86),(56,-68,102),(72,-53,113),(83,-7,126)]]
    rows=[]
    for h in half:
        front=[(-x,y,z) for x,y,z in reversed(h[1:])]+h
        rows.append(front+[(x,y+11,z) for x,y,z in reversed(front)])
    mats=['Graphite','Indigo','Base','Graphite','Indigo','Graphite','Indigo','Graphite','Rim']+['Base']*8+['Rim']
    m.rings('Prism shell',rows,mats)
    # Dark soft liner, tucked behind the polished upper lip of the mask.
    seal=[]
    for t in (0,.35,1):
        line=[(x*(1-.13*t),y+3+7*t,z-10+(131-z)*t) for x,y,z in rows[-1][:9]]
        seal.append(line+[(x,y+12,z) for x,y,z in reversed(line)])
    m.rings('Liner',seal,'Base',True)
    for i,k in enumerate(['Glass','Flash','Glass','Indigo','Graphite','Glass','Flash','Indigo']):
        a,b,c,d=rows[3][i],rows[3][i+1],rows[4][i+1],rows[4][i]
        p=[(x,y-.45,z) for x,y,z in [a,b,c,d]]
        m.mesh('Glare',p,[[0,1,2]],k)
    for side in (-1,1):
        border=[]
        for x,y,z in half[-1]:
            border.append([(x*side,y-.6,z),(x*side,y+.1,z+1.7),(x*side,y+4,z+.5),(x*side,y+3,z-1)])
        m.rings('Bevel',border,['Glass','Rim','Graphite','Graphite'])
        for i in range(2):
            x,y,z=half[2+i][-1]
            a=x*side
            m.ball('Bevel',(a,y+1,z),(2,2,2),'Rim')
    # Project the emissive stroke onto the cut planes at 2mm spacing.
    from mathutils.bvhtree import BVHTree
    vs,fs,attr=m.geometry['Prism shell']
    old=fs[:]
    paints=attr[:]
    fs.clear()
    attr.clear()
    for face,c in zip(old,paints):
        if len(face)==4:
            a,b,d,e=face
            fs.extend([[a,b,d],[a,d,e]])
            attr.extend([c,c])
        else:
            fs.append(face)
            attr.append(c)
    bvh=BVHTree.FromPolygons([Vector(p)*1000-Vector((0,0,1800)) for p in vs],fs)
    for w,offset,paint in [(6.4,1.7,'Ion'),(2.6,2.35,'Beam')]:
        points=[]
        for i in range(77):
            t=i/76
            x=-68+144*t
            z=-29+38*t+81*t*t
            a=w*max(.035,sin(pi*t)**.8)
            for zz in (z+a,z-a):
                p=bvh.ray_cast(Vector((x,-200,zz)),Vector((0,1,0)))[0]
                points.append((x,p.y-offset,zz))
        m.mesh('Glare',points,[[i,i+1,i+3,i+2] for i in range(0,len(points)-2,2)],paint)

def coiffure(m):
    silver=m.code=='A2'
    # Clipped nape and undercut
    rings=[]
    for z,w,y,d,sl in [(29,81,40,102,65),(57,84,40,104,48),(81,86,41,105,29),(126,78,35,88,4),(157,55,32,65,0),(166,36,34,36,0)]:
        rings.append([(w*sin(t),y-d*cos(t),z+sl*cos(t)) for t in [j*pi/24 for j in range(48)]])
    m.rings('Undercut',rings,'Reef' if silver else 'Deep',True)
    def lock(curve,side,width,thick,low=False,bright=False,fine=False):
        rows=[]
        axis=Vector(side)
        c=list(map(Vector,curve))
        pts=subdivide(c,3 if fine else 5)
        for k,p in enumerate(pts):
            t=k/(len(pts)-1)
            q=.009+.95*sin(pi*(.08+t*.92))**1.05*(1.23-.65*t)
            tangent=(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)]).normalized()
            normal=tangent.cross(axis).normalized()
            cross=normal.cross(tangent).normalized()
            axis=cross
            rows.append([p+cross*x*width*q+normal*y*thick*q for x,y in [
                (1,0),(.78,.54),(.47,.83),(.31,.94),(.16,.96),(-.32,.81),
                (-.77,.51),(-1,0),(-.76,-.46),(-.23,-.79),(.42,-.68),(.87,-.36)]])
        c=(['Reef','Reef','Spray','Spray','Reef','Reef','Root','Root','Root','Reef','Reef','Root']
           if low else ['Hair','Sweep','Glint' if bright else 'Sweep','Sweep','Hair','Hair','Deep','Deep','Hair','Hair','Hair','Hair'])
        m.rings('Teal tips' if low else 'Flyaways' if fine else 'Crest',rows,c,True)
    if not silver:
        for s in (-1,1):
            for i in range(4):
                k=i*14
                lock([(s*55,72,74-k),(s*64,96,49-k),(s*68,118,30-k),(s*78,140,23-k),(s*(95-i*6),171-i*5,34-k-6*i)],(0,0,1),22,18,True)
            lock([(s*62,45,36),(s*74,70,23),(s*80,92,7),(s*93,118,-2),(s*113,145,11)],(0,0,1),15,11,True)
            lock([(s*54,57,11),(s*72,80,-2),(s*79,109,-25),(s*86,136,-31),(s*104,155,-28)],(0,0,1),14,10,True)
            lock([(s*69,51,32),(s*79,76,18),(s*83,99,-12),(s*100,130,-16),(s*109,139,-13)],(0,0,1),5,5,True,fine=True)
            lock([(s*27,111,53),(s*36,130,17),(s*31,137,-11),(s*41,139,-26),(s*52,125,-53)],(1,0,0),24,16,True)
        lock([(0,107,63),(3,133,22),(-5,139,-10),(-8,138,-33),(-12,123,-61)],(1,0,0),30,19,True)
    for s in (-1,1):
        for n in range(3):
            k=n*26
            lock([(s*(56-n*9),-31,91+k*.67),(s*(81-n*8),-4,99+k),(s*(81-n*14),56,88+k),(s*(87-n*17),111,72+k),(s*(105-n*27),156-n*7,86+k)],(0,0,1),29,19,bright=n==1)
        lock([(s*23,70,145),(s*39,113,131),(s*47,136,100),(s*59,144,78),(s*67,137,48)],(1,0,0),35,23)
    for i in range(-2,3):
        a=22*i
        lock([(a*.68+15,-37,94),(a+12,-47,135-abs(i)*5),(a-7,-4,160-abs(i)*9),
              (a-24,54,171-abs(i)*9),(a-35,117+10*(i%2),190-abs(i)*14)],(1,0,0),25,29,bright=i==0)
    if not silver:
        lock([(28,-38,107),(8,-63,143),(-43,-47,154),(-84,-5,145),(-122,28,162)],(0,0,1),26,22,bright=True)
        lock([(35,-44,105),(22,-59,143),(-22,-3,176),(-63,35,181),(-91,59,206)],(0,0,1),25,23)
        lock([(38,-58,100),(20,-77,134),(-20,-76,154),(-73,-51,145),(-122,-19,178)],(0,0,1),16,15,bright=True)
        lock([(28,-48,121),(4,-76,153),(-28,-64,170),(-65,-22,172),(-99,9,183)],(0,0,1),10,7,fine=True)
        lock([(27,-58,112),(8,-76,132),(-34,-68,129),(-81,-53,127),(-106,-26,147)],(0,0,1),12,7,fine=True)
        lock([(21,-55,113),(-5,-70,112),(-33,-69,100),(-43,-70,73),(-35,-73,52)],(1,0,0),12,9,bright=True)
        for s in (-1,1):
            lock([(s*4,-42,115),(s*35,-58,125),(s*57,-45,110),(s*69,-34,82),(s*77,-27,40)],(1,0,0),24,18)
            lock([(s*13,-45,116),(s*36-11,-64,146),(s*62-7,-58,125),(s*67,-55,88),(s*55,-60,58)],(1,0,0),16,15,bright=True)
            lock([(s*29,-38,108),(s*53,-41,133),(s*87,-36,116),(s*98,-15,99),(s*123,1,116)],(0,0,1),25,17)
            lock([(s*19,-56,111),(s*44,-78,135),(s*68,-59,108),(s*71,-54,78),(s*86,-48,63)],(1,0,0),6,5,fine=True)
            lock([(s*44,-32,90),(s*78,-29,110),(s*93,6,96),(s*106,33,99),(s*130,57,124)],(0,0,1),10,6,fine=True)
    else:
        for i in range(5):
            lock([(18+i*8,-56,82+i*6),(1+i*11,-67,112+i*6),(-37+i*15,-55,131+i*10),
                  (-78+i*17,-29,129+i*16),(-115+i*19,11,108+i*24)],(0,0,1),16,21,bright=i in (1,3))
        for i in range(5):
            lock([(25+i*6,-54,87+i*3),(7+i*11,-78,104+i*7),(-28+i*14,-76,118+i*12),
                  (-70+i*16,-59,113+i*17),(-101+i*17,-41,92+i*26)],(0,0,1),7,7,bright=i%2==0,fine=True)
        lock([(44,-42,96),(39,-57,124),(18,-21,165),(16,19,179),(48,49,193)],(1,0,0),26,21)
        for s in (-1,1):
            for i in range(3):
                lock([(s*62,-24,105+i*10),(s*77,-5,101+i*15),(s*85,30,94+i*18),
                      (s*94,77,78+i*22),(s*106,118,75+i*24)],(0,0,1),8,6,bright=True,fine=True)
    lock([(12,91,117),(0,111,126),(-5,134,96),(0,153,64),(21,169,43)],(1,0,0),43,24)

def build(id):
    if id not in ('A1','A2'):raise ValueError(id)
    m=Model(id)
    skull(m)
    if id=='A1':expression(m)
    else:visor(m)
    coiffure(m)
    return m.flush()
