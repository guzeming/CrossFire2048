"""Stylized portrait meshes. Design coordinates are millimetres about the eye line."""
from math import sin, cos, pi, sqrt, exp
from mathutils import Vector
import bpy

SKIN = {'A4':'DB8866','A6':'84443A','A8':'F3B295'}
INK='191322'
GOLD='F3AC3A'
JADE='00E3E4'
WHITE='FFF9E9'


def srgb(hexcolor):
    def linear(v):
        return v / 12.92 if v < .04045 else ((v + .055)/1.055)**2.4
    return tuple(linear(c / 255) for c in bytes.fromhex(hexcolor)) + (1,)


class Portrait:
    def __init__(self, id):
        self.id = id
        self.skin = SKIN[id]
        self.hair = self.pick('191929', '7563AF', '19182A')
        self.highlight = self.pick('38374E','CBABE9','3B344C')
        self.parts = []
        self.vertices, self.faces, self.paints = [], [], []
        self.group = 'Face'

    def pick(self, a, b, c):
        return {'A4':a, 'A6':b, 'A8':c}[self.id]

    def finish(self, next_group=''):
        key = self.id + ' / ' + self.group
        me = bpy.data.meshes.new(key)
        me.from_pydata([(.001*x,.001*y,1.843+.001*z) for x,y,z in self.vertices],[],self.faces)
        keys = list(dict.fromkeys(c for c,sm in self.paints))
        for c in keys:
            token = self.id+'_Portrait_'+c
            m = bpy.data.materials.get(token)
            if not m:
                m = bpy.data.materials.new(token)
                m.use_nodes=True
                m.diffuse_color = srgb(c)
                bsdf = m.node_tree.nodes.get('Principled BSDF')
                bsdf.inputs['Base Color'].default_value=m.diffuse_color
                bsdf.inputs['Roughness'].default_value=.29 if c in (JADE,GOLD) else .57
                if c==GOLD:
                    bsdf.inputs['Metallic'].default_value=.55
            me.materials.append(m)
        for p,(c,sm) in zip(me.polygons, self.paints):
            p.material_index=keys.index(c)
            p.use_smooth=sm
        me.update()
        ob=bpy.data.objects.new(key,me)
        bpy.context.collection.objects.link(ob)
        ob.vertex_groups.new(name='head_0').add(list(range(len(me.vertices))),1,'REPLACE')
        self.parts.append(ob)
        self.vertices, self.faces, self.paints = [], [], []
        self.group=next_group

    def pts(self, points):
        base=len(self.vertices)
        self.vertices.extend(points)
        return list(range(base,len(self.vertices)))

    def poly(self, indices, color, smooth=False):
        self.faces.append(tuple(indices))
        self.paints.append((color,smooth))

    def strip(self, a,b,col,smooth=False,closed=True):
        for i in range(len(a) if closed else len(a)-1):
            j=(i+1)%len(a)
            self.poly((a[i],a[j],b[j],b[i]),col,smooth)

    def sweep(self, path, col, normal=(0,-1,0), n=7, smooth=False, glint=None):
        """Successive elliptic sections along a strand or accessory."""
        strand=self.group=='Locks' and len(path)>2 and col not in (GOLD,JADE)
        if strand:
            path=self.smoothpath([(*p[:4],p[4] if len(p)>4 else p[3]) for p in path],3 if len(path)<10 else 2)
            smooth=True
        elif len(path)>2 and self.group in ('Pendulums','Optics'):
            n=max(n,9)
        prev=None
        points = [Vector(p[:3]) for p in path]
        for i, (p, row) in enumerate(zip(points,path)):
            w=max(.15,row[3])
            h=max(.15,row[4]) if len(row)>4 else w
            t=(points[min(i+1,len(path)-1)]-points[max(0,i-1)]).normalized()
            axis=Vector(normal)
            if abs(axis.dot(t))>.997: axis = Vector((1,0,0)) if abs(t.x)<.8 else Vector((0,1,0))
            cross=axis.cross(t).normalized()
            if i>0 and last.dot(cross)<0: cross=-cross
            last=cross
            perp=t.cross(cross).normalized()
            u=i/(len(path)-1)
            if strand:
                # Slowly wind the highlight across the sweep, breaking the rim into filaments.
                spans=[0,.11,.16,.40,.56,.72,.97,1.34,1.76,2.45,3.48,4.50,5.11,5.63]
                twist=-.45+u*.28+.31*sin(3.2*u+p.x*.01)
                angles=[a+twist for a in spans]
                n=len(angles)
            else:
                angles=[2*pi*k/n for k in range(n)]
            ring=self.pts([p+perp*(h*cos(a))+cross*(w*sin(a)) for a in angles])
            if prev is None:
                self.poly(ring,col)
            else:
                for k in range(n):
                    j=(k+1)%n
                    paint=glint if glint and (k==0 or (k==3 and .2<u<.89) or (k==13 and .35<u<.62)) else col
                    self.poly((prev[k],ring[k],ring[j],prev[j]),paint,smooth)
            prev=ring
        self.poly(prev[::-1],col)

    # Independent profile cages for the narrow, angular Kestrel, Night String's
    # higher zygomatic arch and Porcelain's shorter chin and rounder cheeks.
    profiles = {
        'A4': [
            (-113,5,-51,-39),(-110,15,-59,-13),(-103,25,-63,13),(-96,36,-63,37),
            (-86,49,-62,62),(-77,56,-64,75),(-67,61,-66,90),(-54,66,-64,101),
            (-42,70,-63,111),(-27,77,-61,121),(-17,79,-59,127),(-6,79,-57,131),
            (5,78,-59,133),(16,79,-62,135),(28,80,-63,135),(47,78,-58,133),
            (69,77,-50,128),(85,70,-37,119),(103,58,-21,101),(113,45,-8,87),
            (121,25,9,68),(123,7,31,46)],
        'A6': [
            (-117,7,-49,-29),(-115,15,-56,-11),(-110,26,-61,16),(-104,35,-63,40),
            (-96,46,-63,58),(-85,55,-63,77),(-76,60,-65,86),(-69,62,-66,92),
            (-52,66,-65,106),(-40,72,-64,116),(-26,80,-61,124),(-18,82,-59,127),
            (-8,81,-57,131),(2,79,-54,133),(13,78,-58,136),(23,79,-63,137),
            (34,79,-62,137),(51,78,-59,135),(68,75,-53,129),(83,69,-41,119),
            (98,61,-29,108),(108,50,-16,95),(117,33,2,77),(122,17,19,57),(123,7,31,46)],
        'A8': [
            (-105,6,-49,-28),(-102,16,-55,-9),(-98,25,-59,12),(-92,34,-60,33),
            (-84,43,-61,53),(-72,55,-63,75),(-63,60,-64,84),(-54,66,-63,99),
            (-45,71,-62,111),(-36,76,-60,118),(-22,81,-59,125),(-10,82,-58,131),
            (1,81,-60,133),(14,82,-63,136),(24,83,-65,137),(34,83,-65,137),
            (52,81,-59,135),(70,78,-53,128),(84,73,-41,119),(97,65,-31,110),
            (108,52,-16,96),(117,33,2,77),(122,17,19,57),(123,7,31,46)]}

    @staticmethod
    def smoothpath(rows, steps):
        result=[]
        for i in range(len(rows)-1):
            p0,p1,p2,p3=rows[max(i-1,0)],rows[i],rows[i+1],rows[min(i+2,len(rows)-1)]
            for j in range(steps):
                t=j/steps
                row=tuple(b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-a-3*c+d))) for a,b,c,d in zip(p0,p1,p2,p3))
                result.append(row)
        return result+[rows[-1]]

    def section(self,z):
        from bisect import bisect_right
        idx = max(0,min(len(self.profile)-2,bisect_right(self.levels,z)-1))
        a,b=self.profile[idx],self.profile[idx+1]
        t=(z-a[0])/(b[0]-a[0])
        return (a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t, a[3]+(b[3]-a[3])*t)

    def front(self,x,z):
        w,y,rear=self.section(z)
        q=abs(x)
        mid=min(33,(y+rear)*.5)
        power=self.pick(2.36,2.17,2.33)
        y=mid-(mid-y)*sqrt(max(0,1-(q/w)**power))
        if z > 55 or z < -108: return y
        def shape(a,b,c,d):
            return exp(-((q-a)/c)**2-((z-b)/d)**2)
        # Brow ridge, orbital recess, side plane of the forehead.
        y += self.pick(2.5,3.2,1)*shape(34,1,19,14)
        y -= self.pick(4,5,2)*shape(32,19,23,9)
        y += self.pick(1,4,0)*shape(64,10,11,23)
        if self.id=='A4':
            y -= 6*shape(48,-25,21,19)
            y += 1.3*shape(44,-51,14,17)
            y -= 3*shape(30,-50,17,16)
            y += 1.6*shape(35,-58,6,6)
        elif self.id=='A6':
            y -= 8*shape(51,-21,21,18)
            y += 2.5*shape(44,-52,16,20)
            y -= 1.25*shape(5,-101,18,10)
            y -= 1.6*shape(23,-68,14,16)
        else:
            y -= 10*shape(42,-32,25,23)
            y += 1.85*shape(33,-54,4.8,5.8)
            y -= 1.5*shape(16,-62,10,10)
        # Nasal bridge, tip, alar wings, philtrum and labiomental groove.
        ztip=self.pick(-36,-41,-32)
        y -= self.pick(13,16,8.6)*shape(0,ztip*.5,self.pick(8,9,8.5),33)
        y -= self.pick(15,17,13)*shape(0,ztip,self.pick(10,12,10),self.pick(9,12,8))
        y -= self.pick(7,11,6.5)*shape(self.pick(11,14,10),ztip-6,5.8,6.1)
        y += self.pick(2.1,2.8,1.6)*shape(0,ztip-17,3.8,6.2)
        y += self.pick(.8,.8,1.1)*shape(0,self.pick(-81,-91,-76),16,6.5)
        d=abs(z-.19*(q-34))
        if d<21 and 6<q<66:
            t=min(1,(21-d)/12,(q-6)/9,(66-q)/10)
            y+=(self.orbit(q,z)-y)*t*t*(3-2*t)
        return y

    def orbit(self,x,z):
        x0=x-34.4
        return self.pick(-54,-52,-55.6)+x0*.42+.007*x0*x0+.011*z*z

    def face(self):
        self.profile=self.smoothpath(self.profiles[self.id],3)
        self.levels = [r[0] for r in self.profile]
        for j,(z,w,y,rear) in enumerate(self.profile):
            flat=min(33,(y+rear)*.5)
            arc=[]
            for k in range(-36,37):
                t=k/37
                x=w*sin(t*(1.16+.41*t*t))
                arc.append((x,self.front(x,z),z))
            for k in range(21):
                a=k*pi/20
                arc.append((w*cos(a),flat+(rear-flat)*sin(a),z))
            ring=self.pts(arc)
            if j: self.strip(last,ring,self.skin,True)
            else: self.poly(ring[::-1],self.skin)
            last=ring
        self.poly(last,self.skin)
        shadow=self.pick('AC4B32','5B2333','D47961')
        for s in [-1,1]:
            self.sweep([(72*s,7,-49,5,4),(79*s,5,-43,10,9),(83*s,5,-23,12,10),(85*s,8,-3,14,11),(84*s,10,6,8,7),(82*s,11,9,3,3)],self.skin,n=12,smooth=True)
            self.sweep([(82*s,-5,-36,3),(88*s,-5,-15,6),(85*s,-2,2,4)],shadow,n=10,smooth=True)
            self.sweep([(79*s,-4,-33,2),(80*s,-6,-19,3),(87*s,-6,-9,2),(92*s,-3,-3,1.3)],self.skin,smooth=True)
            self.sweep(self.smoothpath([(87*s,-4,-28,1.3),(92*s,-2,-14,2.8),(91*s,-2,-3,2.2),(85*s,-2,3,1.5)],3),self.skin,smooth=True)
        self.finish('Expression')
        for s in [-1,1]:
            self.eye(s)
            self.nose(s)
            self.smile(s)
        if self.id=='A6':
            self.patch([(42,-20),(44,-17),(46,-20),(44,-22)],'350F2F',1.4)
        self.finish('Hairline')

    def patch(self, contour, color, offset):
        pts=[(x,self.front(x,z)-offset,z) for x,z in contour]
        area=sum(x*contour[(i+1)%len(contour)][1]-z*contour[(i+1)%len(contour)][0] for i,(x,z) in enumerate(contour))
        self.poly(self.pts(pts if area>0 else pts[::-1]),color)

    def paint(self,s,rows,color,off=1,bulge=0,steps=1,depth=None):
        depth=depth or self.front
        for k,row in enumerate(rows):
            x,lo,hi=row[:3]
            rise=row[3] if len(row)>3 else 1
            pts=[]
            for j in range(steps+1):
                t=j/steps
                z=lo+(hi-lo)*t
                pts.append((x*s,depth(x,z)-off-bulge*rise*4*t*(1-t),z))
            edge=self.pts(pts)
            if k:
                for j in range(steps):
                    self.poly((last[j],edge[j],edge[j+1],last[j+1])[::s],color,True)
            last=edge

    def eye(self,s):
        inner=self.pick(14,12.5,13.5)
        outer=self.pick(55,57,55)
        center=(inner+outer)*.5
        def lid(x):
            t=(x-inner)/(outer-inner)
            h=self.pick(-5.2,-3.6,-4.3)+self.pick(11,10,7.1)*t
            a=max(0,4*t*(1-t))**self.pick(.75,.88,.79)
            return h-a*self.pick(4.9,5.6,5.95), h+a*self.pick(6.4,7.3,8.0)*(1.08-.19*t)
        def depth(x,z):
            # White of the eye on a convex patch nestled between the upper and lower lid.
            return min(self.front(x,z),self.orbit(x,z))
        xs=[inner+(outer-inner)*(.002+.996*(i/24)) for i in range(25)]
        rim=[(x,*lid(x)) for x in xs]
        makeup=self.pick('B34528','532143','D4725D')
        liner=self.pick('4A1925','2C0F28','6E2927')
        # Upper lid colour and subtle bronze edge. Extend the wing outside the eye.
        shadow=[(x,hi-.7,hi+2+self.pick(6,9,5)*(1-((x-center)/23)**2)) for x,lo,hi in rim]
        self.paint(s,shadow,makeup,1.3,.35,steps=3)
        self.paint(s,[(x,z+.4,z+1.2) for x,_,z in shadow[3:-2]],liner,1.8)
        self.paint(s,[(x,lo,hi) for x,lo,hi in rim],self.pick('FBE9CB','F1DED4','FFF3E2'),.85,0,steps=4,depth=depth)
        # Fully mesh-based clipped iris, pupil, sparkle and lower colour crescent.
        cx=self.pick(31.5,31.4,32.5)+s*self.pick(2.8,-2.45,1.85)
        cz=self.pick(.8,2.45,.5)
        def oval(dx,dz,w,h,col,d):
            path=[]
            for i in range(21):
                t=(i-10)/10.05
                x=cx+s*dx+w*t
                lo,hi=lid(x)
                z=h*sqrt(max(0,1-t*t))
                bottom=max(lo+.16,cz+dz-z)
                top=min(hi-.1,cz+dz+z)
                if top>bottom+.03:path.append((x,bottom,top))
            if len(path)>1:self.paint(s,path,col,.7+d*.46,0,steps=3 if h>4 else 1,depth=depth)
        sz=self.pick(7.7,8.2,9.4)
        oval(0,0,sz,sz,'150F1E',1.9)
        oval(0,0,sz-1.25,sz-1,self.pick('954415','65305D','492338'),2.38)
        oval(0,-3,sz-2.05,4.1,self.pick('FFBC28','AE619B','A65832'),2.83)
        oval(0,-4.6,sz-3.3,1.8,self.pick('FFDB89','DE94D6','F2A762'),3.08)
        oval(0,.8,sz*.57,sz*.7,'120B14',3.55)
        oval(-2.35,2.5,1.93,1.8,WHITE,3.95)
        oval(2.6,-3.25,.87,.72,'FFF2FC',4.06)
        oval(-4.7,1.1,.56,.65,WHITE,4.05)
        # A winged, tapered upper lash line with short individual strokes.
        lc=self.pick('24101A','160F25','331B21')
        upper=[(x,hi-.85,hi+1+2.9*(x-inner)/(outer-inner)) for x,lo,hi in rim]
        wing=upper[-1][1]+self.pick(7.3,9.8,6.4)
        upper += [(outer+4,wing-4.7,wing-1.8),(outer+9,wing-.16,wing)]
        self.paint(s,upper,lc,2.8,depth=depth)
        self.paint(s,[(x,lo-.45-1.1*(x-inner)/(outer-inner),lo+.45) for x,lo,hi in rim[9:]],liner,2.8,depth=depth)
        for k in range(4):
            x=outer-9+2.7*k
            _,z=lid(x)
            self.paint(s,[(x,z+.6,z+2.1),(x+3,z+2,z+3.8),(x+6+k,z+4+k*.9,z+4.1+k*.9)],lc,2.85,depth=depth)
        # Thin highlight on the wet line and shadow at lower edge.
        self.paint(s,[(x,lo-1.6,lo-1) for x,lo,hi in rim[3:12]],self.pick('FAC495','CC8269','FFD7BE'),3.1,depth=depth)
        if self.id=='A6':
            self.paint(s,[(x,hi+1,hi+4.2) for x,lo,hi in rim[6:21]],'963979',3,depth=depth)
            self.paint(s,[(x,hi+3,hi+3.9) for x,lo,hi in rim[8:14]],'FFABBC',3.7,depth=depth)
        # Different expression silhouettes, including brow asymmetry and soft ends.
        brow=self.pick(
            [(14,15,19),(21,16,22),(31,20,27),(43,25,31),(51,23,28),(61,17,17.5)],
            [(11,14,19),(19,14,23),(36,23,30),(47,25,31),(55,23,27),(65,17,17.3)],
            [(15,18,20),(21,18,24),(31,21,27),(40,23,28),(50,22,25.7),(59,18,18.5)])
        lift=self.pick(4.6 if s<0 else -1.9,-1.2 if s<0 else .7,1 if s<0 else -.8)
        self.paint(s,[(x,a+lift,b+lift) for x,a,b in self.smoothpath(brow,3)],self.pick('22131D','211523','321D23'),1.24,.85,steps=2)
        for k in range(3):
            x,a,b=brow[0]
            self.paint(s,[(x+k*1.7-1.6,a+lift+.2,a+lift+.8),(x+2+k*1.7,b+lift-1.5,b+lift-.8)],INK,1.6)

    def nose(self,s):
        width=self.pick(12,14.3,10.6)
        zbase=self.pick(-43,-48,-38)
        rows=[]
        for i in range(12):
            t=i/11
            x=width*(.28+.9*t)
            z=zbase+2.1*sin(pi*t)+.95*t
            rows.append((x,z-1.65*sin(pi*t)-.1,z+.65*sin(pi*t)+.1))
        self.paint(s,rows,self.pick('72282A','40141D','A35641'),1.3)
        crease=[(x+1.3,z-1.65,z-1.2) for x,z,_ in rows[2:]]
        self.paint(s,crease,self.pick('E1966C','A35947','FFC2AA'),1.2)
        # A small facet at the nose tip.
        if s==1:
            self.patch([(-2.7,zbase+9),(-.4,zbase+8),(1,zbase+9.1),(-1.6,zbase+9.9)],self.pick('F6AA7F','AF7061','FFC9A4'),1)

    def smile(self,s):
        # Independent cupid's bows, thickness, smile and opening on the three faces.
        if self.id=='A4':
            path=[(0,-69,4.2,5.2,3.4),(6,-68.8,5.4,5,3.8),(14,-68.4,4.1,4.2,3.4),
                  (22,-67,2.7,3.3,2.3),(28,-65,1.8,2,1.6),(32,-63,.35,.4,.23)]
        elif self.id=='A6':
            path=[(0,-73,6.5,9.4,2.3),(7,-71.5,9,9,2),(15,-71.6,6.5,7.7,1.8),
                  (22,-73,3.4,5.2,1.1),(27,-73.3,2,2.5,.7),(31,-72,.4,.4,.38)]
        else:
            path=[(0,-61,3.1,5.3,1.8),(5,-60.5,4,5.9,2.3),(12,-59.8,3.1,5.8,2),
                  (20,-58,2.3,3.65,1.2),(25,-56.5,1.3,2,.78),(29,-54,.36,.38,.42)]
        rows=self.smoothpath(path,4)
        upper,lower,rim,teeth,shine=[],[],[],[],[]
        for x,z,u,l,g in rows:
            t=x/path[-1][0]
            z += (s*t*t)*self.pick(-5.4,-.9,1.9)
            g=max(.21,g)
            weight=1-.85*t*t
            upper.append((x,z,z+u,weight))
            lower.append((x,z-g-l,z-g,weight))
            rim.append((x,z-g-.35,z+.35))
            if x<self.pick(25,10,18):
                teeth.append((x,z-g*.74,z-.11))
            if 1<x<13:shine.append((x,z-g-l*.49,z-g-l*.33))
        self.paint(s,upper,self.pick('9F2535','371432','AF493A'),1.7,2.8,steps=4)
        self.paint(s,lower,self.pick('EB4645','75234E','E56B57'),1.75,3.1,steps=5)
        self.paint(s,rim,'33121E',2.2,steps=2)
        if teeth:self.paint(s,teeth,self.pick('FFF1D7','C99797','FFEACE'),2.5,steps=2)
        if s<0:self.paint(s,shine,self.pick('FF9485','BD6288','FFA989'),5.4)
        if self.id=='A8':
            self.paint(s,[(29,-55,-54.2),(31,-54.6,-53.3),(33,-52.6,-52.2)],'B06152',1.4)

    def crown(self):
        # Sloped hairline and low neckline; the front pieces overlap this base.
        for j in range(11):
            edge=[]
            for i in range(36):
                a = i*pi/18
                f = cos(a)
                zmin = 1 + 58*max(0,f)**.72 + 71*min(0,f) + 5*cos(8*a)
                zmin -= 24 if self.id=='A8' else 0
                z = zmin+(132-zmin)*(j/10)
                radius = sqrt(max(.038,1-((z-20)/116)**2))
                edge.append((90*radius*sin(a),31-(110 if f>0 else 123)*radius*cos(a),z))
            idx=self.pts(edge)
            if j:
                self.strip(old,idx,self.hair,True)
            else: self.poly(idx[::-1],self.hair)
            old=idx
        self.poly(old,self.hair)
        self.finish('Locks')
        if self.id=='A8':
            for s in [-1,1]:
                for i in range(6):
                    z=-59+i*21
                    self.sweep([(0,145-.003*(z-20)**2,z,10,5),
                                (37*s,141-.003*(z-12)**2,z+14,16,7),
                                (65*s,118-.002*(z+9)**2,z+29,16,8),
                                (82*s,84,53+i*6,13,7),
                                (95*s,62,88,4,2)],'191728',normal=(s*.4,1,.25),glint='403645')
        if self.id=='A4':
            for s in [-1,1]:
                for i in range(5):
                    x=55+6*i
                    self.sweep([(x*s,-51+i*8,53-8*i,7,4),
                                ((67+5*i)*s,-17,76-15*i,13,6),
                                ((71+5*i)*s,32,86-16*i,14,6),
                                ((53+5*i)*s,84,91-11*i,15,6),
                                (21*s,121,105,6,4)],'231E2F',normal=(s,.1,.35),glint='473D54')

    def kestrel(self):
        for s in [-1,1]:
            self.sweep([(8*s,-61,65,6,5),(32*s,-56,86,15,9),(70*s,-27,87,15,10),(85*s,35,65,13,9),(66*s,92,72,9),(22*s,113,96,3)],self.hair,glint=self.highlight,normal=(s,-1,.5))
            self.sweep([(45*s,-49,58,11,6),(72*s,-31,31,9,6),(83*s,-17,-12,5),(78*s,-21,-39,.7)],self.hair)
            self.sweep([(64*s,-40,35,6),(83*s,-26,38,7),(91*s,45,44,9),(66*s,106,72,6),(21*s,125,97,2)],'93122D',normal=(s,-.4,0))
        for j in range(5):
            self.sweep([(-20-j*5,-44+j*3,43,1),(-6-j*6,-72+j*4,68+3*j,6,5),
                        (11-j*10,-39+j*3,108,11,8),(21-j*14,22,130-j*3,12,8),
                        (24-j*11,76,119-j*2,12,9),(10,118,97,7)],self.hair,glint=self.highlight,normal=(0,-1,1))
        self.sweep([(-43,-53,64,10),(-69,-55,68,11),(-92,-35,32,7),(-91,-16,-13,3),(-102,-9,-29,.7)],self.hair,glint='C52037')
        self.sweep([(16,-55,71,9),(52,-69,69,10),(80,-54,45,6),(86,-38,12,.5)],self.hair,glint='493D52')
        self.sweep([(0,88,93,31),(0,122,113,38),(0,149,119,35)],'BE1C26',normal=(0,0,1),n=12)
        self.sweep([(0,134,115,37),(0,141,117,38)],GOLD,normal=(0,0,1),n=12)
        # Split feathers of hair, swept off to the right behind the shoulders.
        tail_specs=[
            (118,'D21830',4,[(-38,187),(-95,203),(-166,178),(-197,150),(-236,64),(-299,36)]),
            (127,'22162E',15,[(-33,168),(-85,194),(-159,173),(-187,134),(-249,46),(-309,28)]),
            (125,'B91A34',12,[(-43,150),(-99,161),(-163,132),(-200,74),(-262,1),(-343,29)]),
            (136,'281323',20,[(-60,145),(-119,150),(-172,118),(-213,48),(-277,-4),(-330,1)]),
            (128,'D80230',13,[(-44,111),(-105,113),(-154,83),(-180,0),(-226,-77),(-273,-100)]),
            (114,'7E0D2B',4,[(-42,113),(-107,100),(-144,73),(-177,-15),(-213,-95),(-240,-129)]),
            (148,'171425',25,[(-58,129),(-135,127),(-193,77),(-211,18),(-287,-62),(-360,-32)]),
            (143,'191321',17,[(-45,114),(-97,113),(-145,67),(-164,-10),(-209,-85),(-282,-103)]),
            (152,'BC1639',11,[(-55,159),(-124,165),(-186,140),(-232,97),(-288,82),(-354,100)]),
            (156,'201328',12,[(-57,129),(-124,146),(-183,134),(-237,85),(-291,81),(-338,109)]),
            (157,'E41A38',11,[(-57,102),(-124,98),(-189,37),(-221,-22),(-299,-80),(-358,-47)])]
        for y,paint,w,knots in tail_specs:
            path=[(0,128,110,.70*w,.42*w)]
            for k,(x,z) in enumerate(knots):
                width=w*[.89,1.2,1.15,.89,.58,.02][k]
                path.append((x,y+11*k,z,width,width*.49))
            self.sweep(path,paint,normal=(0,-1,.05),glint=('FF4A52' if paint[0] in 'BCDE' else self.highlight))
        for s in [-1,1]:
            self.sweep([(0,-21,76,8),(39*s,-62,85,13,8),(69*s,-69,68,10,6),
                        (84*s,-68,35,5,3),(75*s,-72,15,.3,.25)],self.hair,glint='594358')
        self.sweep([(-6,-68,80,7),(-26,-77,64,6),(-58,-71,47,4),(-83,-48,40,.3)],self.hair,glint='754258')
        self.finish('Optics')
        for s in [-1,1]:
            self.sweep([(80*s,-7,-40,4),(80*s,-7,-45,5),(80*s,-8,-50,2)],GOLD)
            self.sweep([(80*s,-8,-48,1.6),(91*s,-10,-70,2.7),(72*s,-11,-70,2.7),(80*s,-8,-48,1.6)],GOLD,n=6)
            self.sweep([(80*s,-8,-49,1.2),(81*s,-10,-62,3.1),(81*s,-11,-66,.3)],'E74416',n=6)
            self.sweep([(67*s,-51,8,3),(85*s,-21,8,3.7),(88*s,5,3,2)],GOLD)
            # Tinted amber lens with a dark mirrored upper edge.
            rings=[(9,-78,3,-1),(17,-75,6,-8),(31,-72,9,-12),(48,-64,13,-9),(66,-48,16,-1),(74,-38,15,11)]
            rings=self.smoothpath(rings,3)
            for k,paint in enumerate(('FFA82D','EE7D0C','903419','1C1420','FFD55A')):
                prev=None
                for x,y,top,bot in rings:
                    zs=[bot,bot+(top-bot)*.22,top-(top-bot)*.28,top-1.6,top+1.,top+1.7]
                    row=self.pts([(s*x,y+(top-z)*.07,z) for z in (zs[k],zs[k+1])])
                    if prev: self.poly((prev[0],row[0],row[1],prev[1])[::s],paint)
                    prev=row
            self.sweep([(0,-79,4,2),(9*s,-78,4,2),(13*s,-77,6,1.4)],INK,n=5)
            self.sweep([(0,-80,5.1,.5),(9*s,-79,5.1,.6),(13*s,-78,7,.45)],GOLD,n=5)
            self.sweep([(22*s,-76,5,.5),(33*s,-73,1.5,1.1),(49*s,-66,-5,.45)],'FFFCB6',n=4)
            self.sweep([(19*s,-76,3,.25),(34*s,-73,-4,.45)],'FFE87A',n=4)
            self.sweep([(50*s,-65,10,.6),(61*s,-56,12,1.1),(71*s,-43,14,.25)],'FEAB16',n=4)
            self.sweep([(67*s,-48,10,1),(68*s,-49,10,2),(69*s,-50,10,1)],'FFF1AF')
            self.sweep([(68*s,-47,8,2),(73*s,-39,9,4),(83*s,-10,6,3)],'9D4820')
            def tint(x,z):return -77+(x-9)*.068+.008*(x-9)**2
            eye=[(13,-1.9,-1.2),(20,-3,1),(27,-3,4),(36,-2,6),(46,1,8.2),(54,5,9.1),(61,9,9.5)]
            self.paint(s,eye,'FFBD50',1.75,depth=tint)
            self.paint(s,[(x,z-.4,z+1.55) for x,_,z in eye],'5A1D0B',2.25,depth=tint)
            self.paint(s,[(25,1.5,3.4),(26,-1,4),(30,-2.6,5.1),(34,-2.2,5.6),(38,.5,6.25),(39,4.3,6.6)],'64270F',2.45,depth=tint)
            self.paint(s,[(28,2,2.7),(29,1.7,3.5),(30.5,2,3)],'FFF6CD',2.75,depth=tint)

    def night(self):
        # Side-swept lavender bob with overlapping long tapered planes.
        for i in range(14):
            a=(i/13)*pi
            si,co=sin(a),cos(a)
            end=-75+17*co+5*cos(i*2.4)
            self.sweep([(17,37,112,19),(63*co,40+85*si,99,22,15),(86*co,37+117*si,43,24,16),
                        (92*co-5,30+120*si,-21,22,12),(100*co-13,25+115*si,end,16,5)],
                       'A388D6' if i%3 else '8D75B9',
                       normal=(co,si,.1),glint='CDB1E5')
        for i in range(6):
            self.sweep([(37+4*i,-28+11*i,54,14),(31+4*i,-53+12*i,90+4*cos(i),21,17),
                    (6,-57+14*i,104+5*i,24,18),(-33-2*i,-71+13*i,90+4*i,26,16),
                    (-55-3*i,-77+12*i,60+5*i,28,16),
                    (-64-7*i,-72+11*i,15+4*i,26,12),(-79-6*i,-67+8*i,-28-4*i,22,10),
                    (-116-7*i,-57+10*i,-62-3*i-9*cos(i*2),6+1*i,3)],
                    ['C4A9F1','AF8CDC','A994DA','8C72B9','9777BD','7E66AA'][i],
                    normal=(-.25,-1,.25),glint='E7D0F6')
        self.sweep([(44,-39,74,9),(19,-64,87,12),(-18,-79,63,12),(-39,-86,17,9),(-54,-84,-12,4),(-80,-78,-51,.8)],'B29AE0',glint='F5E1FD')
        for i in range(4):
            self.sweep([(42,-45,80,2),(5,-78,82+i*4,3),(-29-i*3,-84,44+i*4,4),
                        (-56-i*4,-91,-9+i*3,3.8),(-99-i*5,-84,-52+4*i,2),
                        (-148-i*4,-64,-76+12*i,.25)],['A788D3','D3B3ED','DDC1F4','B69EDF'][i],glint='F3D4FF')
        self.sweep([(43,-37,71,9),(35,-65,98,14),(4,-82,108,17),(-41,-87,83,15),
                    (-76,-87,42,10),(-96,-82,-11,5),(-129,-68,-47,.35)],'C3ACE7',glint='FCE0FF')
        self.sweep([(44,-38,72,14),(70,-30,64,13),(83,-10,34,14),(80,13,15,12),(91,32,-43,12)],'C8A4E7',glint='E1BDEB')
        self.finish('Pendulums')
        for s in [-1,1]:
            self.sweep([(86*s,-9,-37,5),(86*s,-9,-47,5),(86*s,-9,-51,2)],GOLD,n=6)
            self.sweep([(86*s,-9,-50,1),(86*s,-9,-97,1)],GOLD,n=5)
            self.sweep([(86*s,-9,-78,1),(86*s,-9,-98,4,3),(86*s,-9,-111,.25)],GOLD,n=5)
            self.sweep([(93*s,-4,-38,1),(93*s,-4,-73,1.5)],'FFE585',n=5)

    def porcelain(self):
        # A straight cut fringe with small breaks over the eyebrows.
        for i in range(-5,6):
            a=i*.215
            si,co=sin(a),cos(a)
            x=si*89
            end=34+cos(5*a)*4+1.7*cos(37*a)+sin(i*2)*2
            if abs(i)==5: end=12
            self.sweep([(si*32,11,123,11),(si*61,31-83*co,99,14,16),
                      (x*.93,29-105*co,63,12,11),(x*.97+2,31-110*co,end+9,11,9),
                      (x+4*sin(i*.45),29-106*co,end,9,4)],
                      self.hair,normal=(si,-co,.15),glint=self.highlight if i%3 else '292333')
            self.sweep([(si*61,20-82*co,91,1.6),(x*.9-5,18-110*co,62,2.1),
                       (x*.95-2,22-109*co,end+7,1.4),(x+3,26-107*co,end-3,.25)],
                       self.hair,normal=(si,-co,.25),glint='4B4256')
        for s in [-1,1]:
            for i in range(5):
                self.sweep([(18*s,14+8*i,128-i,7),(52*s,8*i-14,112-i*4,12,8),
                            (76*s,8*i-24,81-i*4,13,8),(87*s,7*i-9,45-i*4,12,7),
                            (87*s,35+i*7,31,9,6),(96*s,57,66,3)],
                            '211B2C',normal=(s,-.4,.1),glint='443751')
            self.sweep([(68*s,-9,68,10),(82*s,-22,28,9),(77*s,-39,-6,8,6),(82*s,-32,-33,5),(88*s,-27,-54,.4)],self.hair,glint=self.highlight)
            self.sweep([(64*s,-26,65,6),(79*s,-43,22,6),(74*s,-56,-4,4),(75*s,-46,-27,2),(81*s,-42,-45,.25)],'241F30',glint='56445C')
            self.sweep([(73*s,43,59,25),(92*s,60,79,28),(105*s,69,89,20)],'124156',normal=(0,-1,0))
            # Open braided loops with layered turns and turquoise sticks.
            for j in range(2):
                arc=[]
                for k in range(14):
                    a=2*pi*k/13
                    radius=13+2.2*sin(5*a+j*pi)
                    arc.append((s*(96-25*cos(a)+6*sin(a)),60+16*j+7*sin(2*a),86+33*sin(a)-17*cos(a)+j*2,radius,radius))
                self.sweep(arc,'221D2D' if j else self.hair,n=8,glint=self.highlight)
            for j in range(2):
                self.sweep([(65*s,45+11*j,61,2),(138*s,46+7*j,85+14*j,3),(146*s,46+7*j,88+16*j,4.5)],JADE,n=6)
            tail=[(74*s,83,52,12),(94*s,110,11,14),(106*s,101,-27,11),
                  (89*s,102,-54,10),(69*s,114,-62,8),(58*s,120,-49,4)]
            self.sweep(tail,self.hair,glint=self.highlight)
            for k,(x,y,z,r) in enumerate(tail[1:-1]):
                self.sweep([(x-5*s,y,z+7,r),(x+5*s,y,z-6,r*.91)],'30273A',glint='4D3A51')
            self.sweep([(61*s,116,-57,8),(58*s,120,-49,7)],JADE)
            self.sweep([(84*s,-10,-36,4),(84*s,-10,-45,5),(84*s,-10,-54,3)],JADE)


def build(id):
    portrait=Portrait(id)
    portrait.face()
    portrait.crown()
    {'A4':portrait.kestrel,'A6':portrait.night,'A8':portrait.porcelain}[id]()
    portrait.finish()
    return portrait.parts



