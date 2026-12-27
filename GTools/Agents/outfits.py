"""Reef character clothing and accessories, metric Z-up rest space of the loadout rig.
The profiles here use millimetres; the Blender meshes themselves are in metres.
"""
import bpy, bmesh, math
from math import cos, sin, pi, radians, atan2
from mathutils import Vector as V, Matrix
from collections import defaultdict

INK='171932'; ONYX='0b1022'; NAVY='262942'; SLATE='393954'; GREY='62617b'
WHITE='f6ead8'; IVORY='fff6e4'; BONE='cec3c2'; GOLD='f9b557'; BRASS='986334'; STEEL='aba9b9'
SKINS={'A1':'c27e5a','A2':'d09571','A4':'db8866','A6':'84443a','A8':'f3b295'}
COLORS={'A1':'2850e6','A2':'6fe6ce','A4':'ed2539','A6':'ea3687','A8':'19cfc7'}
BLUE='2044cd'; COBALT='112582'; AQUA='41dae8'; MINT='7edacb'; LIME='d2f448'
RED='df182d'; BLOOD='980f28'; WINE='571333'; PINK='f82989'; PURPLE='422453'
SILK='ece5eb'; TEAL='077694'; CHINA='1b43b2'
def lin(x):
    v=int(x,16)/255
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def paint(c):
    key='Tint '+c
    m=bpy.data.materials.get(key)
    if not m:
        m=bpy.data.materials.new(key)
        m.use_nodes=True
        col=tuple(lin(c[i:i+2]) for i in (0,2,4))+(1,)
        m.diffuse_color=col
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=col
        p.inputs['Roughness'].default_value=.54
        if c in (STEEL,BRASS,GOLD):
            p.inputs['Metallic'].default_value=.56
            p.inputs['Roughness'].default_value=.28
        if c in (PINK,LIME,AQUA,'bafffc','fda6df'):
            p.inputs['Emission Color'].default_value=col
            p.inputs['Emission Strength'].default_value=.36
    return m
def sat(x):return min(1,max(0,x))
def tw(a,b,t):
    if a==b:return {a:1.0}
    t=sat(t)
    return {a:1-t,b:t} if t>0 and t<1 else {a:1} if t<=0 else {b:1}
def chain(t,stops):
    for (x,a),(y,b) in zip(stops,stops[1:]):
        if t<=y:return tw(a,b,(t-x)/(y-x))
    return {stops[-1][1]:1}
def spine(p):
    return chain(p[2],[(1090,'pelvis'),(1150,'spine_0'),(1240,'spine_1'),(1400,'spine_2'),(1540,'spine_3')])
def side(s):return 'L' if s>0 else 'R'
def legw(p,s):
    n=side(s)
    return chain(p[2],[(160,'leg_lower_'+n),(478,'leg_lower_'+n),(595,'leg_upper_'+n),(920,'leg_upper_'+n),(1070,'pelvis')])
def mesh(name,vs,fs,cs,bone,*,smooth=False,flip=False,rounding=0,thickness=0,recalc=True):
    vs=[V(x) for x in vs]
    m=bpy.data.meshes.new(name)
    m.from_pydata([v*.001 for v in vs],[],[tuple(reversed(f)) if flip else tuple(f) for f in fs])
    if isinstance(cs,str):cs=[cs]*len(fs)
    unique=list(dict.fromkeys(cs))
    for x in unique:m.materials.append(paint(x))
    for p,c in zip(m.polygons,cs):p.material_index=unique.index(c);p.use_smooth=smooth
    if recalc:
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob)
    groups=defaultdict(list)
    for i,p in enumerate(vs):
        w=bone(p) if callable(bone) else bone[i] if isinstance(bone,list) else bone
        if isinstance(w,str):w={w:1.0}
        for key,t in w.items():
            if t>.00001: groups[key,round(t,5)].append(i)
    for (key,t),idx in groups.items():
        vg=ob.vertex_groups.get(key) or ob.vertex_groups.new(name=key)
        vg.add(idx,t,'REPLACE')
    if thickness:
        md=ob.modifiers.new('Fabric thickness','SOLIDIFY');md.thickness=thickness/1000;md.offset=0
    if rounding:
        md=ob.modifiers.new('Edge light','BEVEL');md.width=rounding/1000;md.segments=2
        md.harden_normals=True
    return ob

def sweep(name,rows,c,w,closed=True,caps=True,smooth=False,facets=False,**kw):
    n=len(rows[0]);fs=[];cs=[]
    for i in range(len(rows)-1):
        for j in range(n if closed else n-1):
            a=n*i+j;b=n*i+(j+1)%n
            f=(a,b,b+n,a+n)
            col=c(i,j) if callable(c) else c
            if facets:
                if (i+j)%2:f=f[1:]+f[:1]
                fs.extend([(f[0],f[1],f[2]),(f[0],f[2],f[3])]);cs.extend([col,col])
            else:fs.append(f);cs.append(col)
    vs=[v for row in rows for v in row]
    if caps and closed:
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        cs.extend([cs[0],cs[-1]])
    return mesh(name,vs,fs,cs,w,smooth=smooth,**kw)
def band(name,path,c,w,thickness=3,smooth=False):
    return sweep(name,path,c,w,closed=False,caps=False,thickness=thickness,smooth=smooth,facets=not smooth)
def patch(name,pts,c,w,d=1.6):
    return mesh(name,pts,[tuple(range(len(pts)))],c,w,thickness=d)
def thread(name,path,r,c,w,n=7):
    rows=[];x=None;ps=[V(p) for p in path]
    for i,p in enumerate(ps):
        t=(ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)]).normalized()
        if x is None:x=t.orthogonal().normalized()
        y=t.cross(x).normalized();x=y.cross(t)
        rad=r if isinstance(r,(float,int)) else r[i]
        rows.append([p+rad*(x*cos(2*pi*j/n)+y*sin(2*pi*j/n)) for j in range(n)])
    return sweep(name,rows,c,w,smooth=True)
def block(name,center,dims,c,w,rot=0,edge=2):
    mat=Matrix.Rotation(radians(rot),3,'Y')
    a,b,d=[v*.5 for v in dims]
    vs=[V(center)+mat@V((x,y,z)) for z in (-d,d) for x,y in ((-a,-b),(a,-b),(a,b),(-a,b))]
    return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c,w,rounding=edge)
def rivet(name,p,r,depth,c,w,axis=(0,1,0),n=12):
    v=V(axis).normalized();u=v.orthogonal().normalized();q=v.cross(u)
    rows=[[V(p)+v*d+rr*(u*cos(j*2*pi/n)+q*sin(j*2*pi/n)) for j in range(n)] for d,rr in [(-depth/2,.85*r),(-depth*.24,r),(depth*.24,r),(depth/2,.85*r)]]
    return sweep(name,rows,c,w)
def oval(z,x,y,cy=55,cx=0,angle=0):
    return V((cx+x*sin(angle),cy-y*cos(angle),z))
def torso(name,prof,c,w=spine,n=40,cut=0,delta=None,smooth=True,lift=0,open_top=False):
    rows=[]
    for i,t in enumerate(prof):
        z,x,y,cy=t[:4];opening=t[4] if len(t)>4 else cut
        row=[]
        for j in range(n+1 if cut else n):
            a=opening+(2*pi-2*opening)*j/n
            pt=oval(z,x,y,cy,angle=a)
            pt.z+=lift*sin(a)
            if delta:pt=delta(pt,i,a,j)
            row.append(pt)
        rows.append(row)
    return sweep(name,rows,c,w,closed=not cut,caps=not (cut or open_top),smooth=smooth,facets=not smooth,thickness=4 if cut or open_top else 0)
def profile(z,levels):
    for p,q in zip(levels,levels[1:]):
        if z<=q[0]:
            f=sat((z-p[0])/(q[0]-p[0]))
            return tuple(a*(1-f)+b*f for a,b in zip(p[1:],q[1:]))
    return levels[-1][1:]
def chestpoint(z,a,offset=0):
    x,y,cy=profile(z,base)
    return oval(z,x+offset,y+offset,cy,angle=a)
def logo(name,p,c,bone,scale=1,back=False):
    x,y,z=p
    for k in [-1,1]:
        block(name,(x+10*k*scale,y,z),(12*scale,2.4,36*scale),c,bone,-30 if back else 30,.65)
def core():
    global base
    # Overlapping sections for the pelvic girdle, fitted top and neckline.
    if female:
        base=[(946,50,61,58),(986,128,94,55),(1055,181,126,58),(1120,163,110,60),(1170,143,98,58),(1230,123,86,53),(1280,118,88,50),(1355,137,101,52),(1410,149,111,49),(1460,165,133,39),(1505,171,129,40),(1545,182,108,53),(1580,189,91,63),(1607,167,79,65),(1628,117,70,63),(1647,64,55,60)]
    else:
        base=[(946,60,70,58),(980,132,99,55),(1045,171,120,60),(1120,162,107,55),(1182,145,102,51),(1230,134,99,49),(1300,142,105,55),(1360,161,117,55),(1424,185,127,53),(1490,202,139,51),(1535,214,128,56),(1580,212,106,66),(1610,188,91,66),(1630,133,80,65),(1654,72,59,61)]
    def tone(i,j):
        if i<=3:return {'A1':'2c2a41','A2':'232237','A4':'191628','A6':'211730','A8':'282749'}[id]
        if id=='A4' and i in (5,6):return skin
        if id=='A6':return '361d4d' if j not in range(11,29) else '281437'
        if id=='A8':return '243473'
        return INK if j not in (9,10,29,30) else ONYX
    torso('01 • Compression layer',base,tone)
    def neckw(p):return chain(p.z,[(1615,'spine_3'),(1680,'neck_0'),(1735,'neck_0'),(1790,'head_0')])
    if female:neck=[(1605,84,66,60),(1650,61,54,57),(1695,46,46,44),(1740,44,48,32),(1779,45,48,22)]
    else:neck=[(1610,99,77,60),(1660,69,66,57),(1705,57,56,45),(1755,54,55,35),(1800,52,53,35)]
    torso('01 • Neck',neck,skin,neckw,n=36)
    if id in ('A2','A6'):
        torso('01 • High neck',[(1598,134,99,60),(1653,76 if female else 86,72,56),(1708,63 if female else 73,65,44),(1716,63 if female else 73,65,44)],lambda i,j:(GOLD if female else SLATE) if i==2 else '241431' if female else ONYX,neckw,open_top=True)
    if id in ('A1','A4','A8'):
        for i,(z,h,clr) in enumerate([(1595,18,ONYX),(1370 if id!='A4' else 1380,18,NAVY)]):
            if i and id!='A4':continue
            rows=[[chestpoint(z+k*h-25*cos(t),t,4) for t in [(-1+j/8) for j in range(17)]] for k in (0,1)]
            band('01 • Edge rib',rows,clr,'spine_3' if not i else spine)
    if id=='A4':
        torso('01 • Torso',[(1158,144,99,56),(1220,127,90,53),(1276,122,91,51),(1335,136,100,52),(1366,144,105,51)],skin)
        torso('01 • Crop binding',[(1346,142,106,52),(1354,142,106,51),(1381,151,112,50)],lambda i,j:SLATE if i==0 else ONYX)


def legs(s):
    # Joint-centred ellipses follow the shared knee and ankle rest positions.
    if id=='A1':
        sizes=[(108,39,45),(177,40,43),(238,42,47),(249,59,61),(280,61,59),(312,81,77),(348,71,73),(424,76,77),(498,61,63),(536,70,73),(568,89,80),(603,73,83),(668,96,91),(758,95,103),(839,103,108),(940,104,113),(1005,98,110),(1058,83,102)]
    elif id=='A2':
        sizes=[(129,40,44),(177,51,59),(191,63,67),(302,65,75),(403,69,79),(478,61,65),(534,60,68),(575,71,77),(671,81,88),(802,93,101),(930,100,112),(1010,98,106),(1060,80,96)]
    elif id=='A4':
        sizes=[(238,44,49),(285,51,56),(326,60,66),(401,69,76),(469,59,69),(515,55,63),(545,62,68),(581,65,70),(655,71,81),(775,86,100),(885,97,115),(986,100,115),(1051,90,108),(1090,77,90)]
    elif id=='A6':
        sizes=[(168,38,41),(205,49,53),(242,62,65),(318,58,63),(408,62,69),(497,54,57),(540,56,64),(576,62,69),(655,73,79),(775,83,96),(885,94,108),(991,98,110),(1050,85,100)]
    else:
        sizes=[(133,39,45),(206,43,45),(324,54,62),(400,63,72),(475,53,67),(516,50,61),(544,56,62),(572,60,68),(646,71,82),(778,84,99),(884,95,112),(992,99,115),(1051,87,105)]
    def point(z,a,r=0):
        rx,ry=profile(z,sizes)
        cx=s*(94+18*sat((1020-z)/475)+3*sat((540-z)/400))
        cy=43+44*sat((528-z)/349)+15*sat((z-760)/220)+10*max(0,1-abs(z-388)/123)
        return oval(z,rx+r,ry+r,cy,cx,s*a)
    if sizes[-1][0]<1090:sizes.extend([(1092,72,92),(1120,59,73)])
    n=28;rows=[]
    for i,(z,rx,ry) in enumerate(sizes):
        row=[]
        for j in range(n):
            t=j*pi*2/n
            p=point(z,t)
            if id=='A1' and 280<z<915:
                p.z+=22*sin(2*t+.56*i+1.2*s)+7*cos(3*t-i*2)
                p.x+=sin(t*3+.8*i)*6
            if id in ('A2','A6') and 170<z<250:p.z+=11*cos(t*3)
            row.append(p)
        rows.append(row)
    def paintleg(i,j):
        if id=='A1' and i<2:return skin
        if id=='A4':return '191628' if j not in (4,5,6) else '100f1a'
        if id=='A6':return '211730' if j not in (3,4,5) else '2e2043'
        if id=='A8':return '282749' if j not in (4,5,6,7) else '1f203b'
        if id=='A2':return '121526' if j in (3,4,5,6,7,8) else '232237'
        return '202035' if j in (2,3,4,5) else '2c2a41'
    w=lambda p:legw(p,s)
    sweep('02 • Trouser '+side(s),rows,paintleg,w,facets=id in ('A1','A2'),smooth=True)
    def strip(z0,z1,t0,t1,width,c,r=4):
        pts=[]
        for j in range(13):
            t=j/12;a=t0*(1-t)+t1*t;z=z0*(1-t)+z1*t
            pts.append([point(z,a+k*width,r) for k in (-.5,.5)])
        band('02 • Inlay',pts,c,w,1.5,True)
    # Narrow welt edges, folded panel seams and the slanted opening on the hip.
    if id in ('A1','A2','A4'):
        strip(884,1043,.46,1.42,.13,ONYX,6)
        strip(879,1038,.47,1.43,.027,GREY,8)
        strip(803,899,1.29,1.43,.21,NAVY,6)
        strip(797,890,1.38,1.52,.025,SLATE,8)
        for z0,z1,a,b in [(481,552,.73,1.16),(552,626,1.16,.64)]:
            strip(z0,z1,a,b,.047,SLATE if id=='A1' else NAVY,6)
    if id=='A1':
        if s<0:
            for z in [585,657]:
                strip(z,z+115,-.03,.97,.21,WHITE,10)
        strip(300,899,1.7,1.6,.064,BLUE,6)
    if id=='A4':
        strip(296,875,1.69,1.48,.09,BLOOD)
        strip(298,447,1.67,1.51,.16,RED)
        if s>0:
            for z in [568,650]:strip(z,z+215,-.15,1.1,.19,WHITE)
        else:
            sweep('02 • Utility strap',[[point(z+21*cos(t),t,7) for t in [i*pi/12 for i in range(24)]] for z in (707,750)],NAVY,w,caps=False,thickness=5)
            block('02 • Thigh case',(-189,11,753),(66,128,145),INK,w,9,9)
            block('02 • Thigh flap',(-218,9,788),(27,135,63),BLOOD,w,9,6)
            block('02 • Alloy buckle',(-164,-45,740),(52,14,51),STEEL,w,15,3)
    if id=='A2':
        strip(180,840,.42,.98,.052,SLATE)
        strip(180,355,.45,.51,.025,LIME)
    if id=='A6':strip(212,865,1.32,1.23,.052,'855383')
    if id=='A8':
        strip(180,608,1.28,1.5,.069,TEAL)
        if s<0:
            for z in (666,740):strip(z,z+112,.12,.96,.29,WHITE)
        else:strip(533,644,1,2,.35,'3b4275')
def arm(s):
    n=side(s);S=V((182.4*s,84.8,1566));E=V((373.4*s,114.3,1337.4));H=V((532.4*s,31.4,1120.4))
    def cen(t):return S.lerp(E,t) if t<=1 else E.lerp(H,t-1)
    def aw(t):
        if t<0:return tw('clavicle_'+n,'arm_upper_'+n,(t+.32)/.46)
        return chain(t,[(-.01,'arm_upper_'+n),(.84,'arm_upper_'+n),(1.15,'arm_lower_'+n),(1.86,'arm_lower_'+n),(2.03,'hand_'+n)])
    def surf(t,r,d,a):
        axis=(E-S).lerp(H-E,sat((t-.78)*2.22)).normalized()
        lateral=V((-s*axis.z,0,s*axis.x)).normalized()
        fwd=axis.cross(lateral)*s
        return cen(t)+lateral*sin(a)*r+fwd*cos(a)*d
    def tube(name,prof,c,crinkle=0,smooth=True,shift=0,num=24):
        rows=[];weights=[]
        for i,(t,r,d) in enumerate(prof):
            row=[]
            for k in range(num):
                a=k*2*pi/num
                b=crinkle if i>1 and i<len(prof)-1 else 0
                u=t+b*(.05*cos(a*2+i*1.47+s)+.015*sin(3*a-i))+shift*sin(a)
                row.append(surf(u,r+b*6*cos(3*a-i),d+b*8*sin(4*a+i),a))
                weights.append(aw(u))
            rows.append(row)
        return sweep(name+' '+n,rows,c,weights,facets=crinkle>0,smooth=smooth)
    sleeved=(id=='A1' and s<0) or id in ('A4','A8')
    size=.86 if female else 1
    if not sleeved or id=='A4':
        prof=[(-.23,35,43),(-.18,50,57),(-.12,66,70),(-.05,75,78),(.04,81,82),(.11,82,80),(.19,79,75),(.28,73,71),(.39,67,68),(.55,62,72),(.70,57,66),(.86,49,55),(.98,49,50),(1.045,48,51),(1.18,53,56),(1.31,54,56),(1.46,48,52),(1.67,39,45),(1.85,33,39),(2.03,31,39)]
        tube('03 • Arm',[(t,r*size,d*size) for t,r,d in prof],skin)
        if not sleeved:
            tube('03 • Armhole piping',[(-.205,63*size,64*size),(-.13,74*size,77*size),(-.06,81*size,85*size),(-.018,82*size,85*size),(.008,82*size,85*size)],lambda i,j:('b99770' if id=='A6' else NAVY) if i==3 else ONYX,shift=-.01)
        if id=='A1' and s>0:
            for l in range(3):
                path=[]
                for i in range(13):
                    a=-.9+i*.275;t=.21+.167*l+.09*sin(a*1.65+l)
                    path.append([surf(t+u,*[x+1.9 for x in profile(t+u,prof)],a) for u in (0,.085*(1-i/15))])
                band('03 • Undertow ink',path,COBALT,'arm_upper_L',1.5)
            tube('03 • Glass gauntlet',[(1.19,58,61),(1.24,63,66),(1.32,64,66),(1.68,49,53),(1.85,44,48),(1.9,41,46)],lambda i,j: (AQUA if i in (0,4) else [TEAL,'008ab3','17b7d3','62dfea','bafffc','4eb5ce'][j%6]),smooth=False,num=12)
        elif id=='A2' and s>0:
            tube('03 • Mirror guard',[(1.23,59,61),(1.27,62,63),(1.45,55,59),(1.8,42,43),(1.9,39,42)],lambda i,j:ONYX if i==0 else SILK if j%6<4 else 'b4b0cc',smooth=False,shift=.075,num=14)
        elif id=='A6':
            tube('03 • Opera sleeve',[(1.12,46,50),(1.16,51,54),(1.32,51,52),(1.59,42,45),(1.86,32,36),(2,32,40)],lambda i,j:GOLD if i==0 else '311836')
            for t in (1.75,1.85):
                tube('03 • Bracelet',[(t,43,46),(t+.04,43,46)],GOLD,shift=.03)
        if not sleeved:
            tube('03 • Wrist binding',[(1.87,37,43),(1.91,38,44),(1.98,38,43),(2.02,37,42)],lambda i,j:COLORS[id] if i==0 else INK)
    if sleeved:
        c={'A1':BLUE,'A4':RED,'A8':SILK}[id]
        p=[(-.22,54,66),(-.12,84,93),(.055,112,109),(.23,110,118),(.44,119,116),(.56,105,111),(.73,128,129),(.85,119,124),(.95,111,121),(1.08,131,129),(1.24,112,115)]
        if id=='A4':
            p=[(t,r*.83,d*.83) for t,r,d in p]+[(1.33,67,74),(1.36,55,58)]
        else:
            p.extend([(1.39,124,122),(1.54,99,108),(1.64,104,115),(1.76,86,83),(1.81,50,52)])
        if id=='A8':p=[(t,r*.83,d*.82) for t,r,d in p]
        def sleeve_col(i,j):
            if j in (11,12,13):return {'A1':COBALT,'A4':BLOOD,'A8':'b0b4d4'}[id]
            return c
        tube('03 • Wind shell',p,sleeve_col,.85,True,num=36)
        t=1.32 if id=='A4' else 1.80;r=55 if id=='A4' else 45
        tube('03 • Knit cuff',[(t,r+2,r+4),(t+.06,r+3,r+5),(t+.14,r,r+1),(t+.16,r,r+1)],lambda i,j:COLORS[id] if i==2 else INK)
        if id=='A4':tube('03 • Driver cuff',[(1.85,35,40),(1.94,36,43),(2.01,36,42)],INK)
        # The graphics follow the actual uneven cloth surface, including folds.
        shell=next(o for o in bpy.context.collection.objects if o.name=='03 • Wind shell '+n)
        def printpt(t,a):
            k=max(0,min(len(p)-2,next((j for j in range(len(p)-1) if p[j+1][0]>t),len(p)-2)))
            u=sat((t-p[k][0])/(p[k+1][0]-p[k][0]));x=a*36/(2*pi);j=math.floor(x)
            def pt(i):
                va=lambda h:shell.data.vertices[36*i+(h%36)].co*1000
                return va(j).lerp(va(j+1),x-j)
            v=pt(k).lerp(pt(k+1),u)
            return v+(v-cen(t)).normalized()*5.3
        def printline(seq,c):
            path=[];weights=[]
            for (t,a,r),(tt,aa,rr) in zip(seq,seq[1:]):
                steps=max(2,int(abs(tt-t)*26+abs(a-aa)*7))
                for j in range(steps):
                    u=j/steps;T=t+(tt-t)*u;A=a+(aa-a)*u;R=r+(rr-r)*u
                    path.append([printpt(T,A+b*R) for b in (-1,1)])
                    weights.extend([aw(T)]*2)
            band('03 • Silk screen',path,c,weights,.6,True)
        if id=='A1':
            for off in (0,1.88):
                printline([(.02,1.25+off,.018),(.34,-.12+off,.21),(.47,1.15+off,.22),(.80,-.12+off,.21),(.93,1.24+off,.16),(1.5,.20+off,.012)],IVORY)
        elif id=='A4':
            for k in range(3):
                printline([(.09+.14*k,2.48,.08),(.21+.15*k,.99,.27),(.51+.17*k,.42,.025)],ONYX)
        elif s<0:
            for j in range(3):
                printline([(.51+j*.08,.22,.01),(.51+j*.08,.8,.09),(.28+j*.09,.99,.12),(.26+j*.1,.35,.12),(.48+j*.1,-.20,.1),(.90+j*.11,.48,.19),(1.11+j*.14,1.3,.20),(1.04+j*.2,2.69,.01)],CHINA if j!=1 else '4b7ed8')


def jackets():
    # Open fronts are split at the centre; collars & piping use the same edges.
    azure=id=='A1'
    c=BLUE if azure else RED
    dark=COBALT if azure else BLOOD
    inner=IVORY if azure else '671b2a'
    z=1270 if azure else 1342
    prof=[(z,167,128,55,.36),(z+33,175,135,55,.385),(z+61,190,141,55,.38),
          (1452,201,154,48,.44),(1530,227,155,55,.43),(1591,236,132,62,.45),(1628,199,107,64,.53),(1652,146,97,59,.55)]
    if not azure:prof=[(h,x*.91,y*.96,b,a+.08) for h,x,y,b,a in prof]
    n=54
    def jpt(i,j):
        h,x,y,b,a=prof[i];end=2*pi-a
        if azure:end=2*pi-a;a=1.84 if i<=5 else 1.68
        t=a+(end-a)*j/n
        return oval(h+(12 if azure else 8)*sin(t*2+.45*i)-16*cos(t),x,y,b,angle=t)
    rows=[[jpt(i,j) for j in range(n+1)] for i in range(len(prof))]
    band('04 • Cropped shell',rows,lambda i,j:dark if i==0 or j==0 or j==n-1 else c,spine,6,True)
    thread('04 • Hem piping',rows[0],3,dark,spine)
    for j in (0,n):
        path=[row[j]+V((0,-3,0)) for row in rows]
        thread('04 • Zip',path,3.3,STEEL if azure else GOLD,spine)
        block('04 • Zip pull',path[3]+V((0,-4,-11)),(9,6,32),GOLD if azure else STEEL,spine,12)
        for k in range(len(path)-1):
            pts=round((path[k]-path[k+1]).length/8)
            for t in range(pts):
                block('04 • Zip teeth',path[k].lerp(path[k+1],t/pts)+V((0,-2,0)),(8,5,3.1),STEEL if azure else BRASS,spine,0,.45)
    # Tall swept open collar, contrasting lining.
    limit=.57 if not azure else .49
    rows=[]
    for i,(zz,x,y,cy) in enumerate([(1606,166,132,57),(1633,144,113,58),(1652,131,100,59),(1688,137,106,61),(1704,145,112,64),(1747,170,142,67),(1749,173,146,67)]):
        row=[]
        for j in range(61):
            a=limit+(2*pi-2*limit)*j/60
            p=oval(zz,x,y,cy,angle=a);p.z-=38*cos(a)+16*abs(sin(a))
            if i>=2:p.x+=sin(a)*(.6*i+13)
            p.z+=11*abs(sin(a*1.7))*i/6
            row.append(p)
        rows.append(row)
    band('04 • Storm collar',rows,c,'spine_3',6,True)
    band('04 • Collar facing',[[V((p.x*.963,62+(p.y-62)*.946,p.z+2)) for p in r] for r in rows[1:]],inner,'spine_3',3,True)
    thread('04 • Upper binding',rows[-1],4.3,INK if azure else BLOOD,'spine_3')
    for j in (0,-1):thread('04 • Collar trim',[r[j] for r in rows],4.7,inner,'spine_3')
    if azure:
        band('04 • Storm flap',[[(72,-63,1577),(112,-46,1572)],[(75,-57,1611),(139,-31,1599)],[(89,-30,1644),(167,20,1619)],[(80,48,1652),(178,85,1621)],[(74,135,1636),(161,166,1599)]],BLUE,'spine_3',5,True)
    # Deliberately asymmetric logo and wraparound back motif
    for k in (-1,1):
        path=[]
        for i in range(9):
            t=i/8
            z=1520+34*t
            x,y,cy,_=profile(z,prof)
            path.append([oval(z,x+4,y+6,cy,angle=-.78+.13*t+.052*k+u) for u in (-.037,.037)])
        band('04 • Team slash',path,IVORY,spine,1)
    logo('04 • Back mark',(0,215 if azure else 210,1522),IVORY,'spine_3',1,True)
    for k in range(2):
        path=[]
        for j in range(19):
            t=j/18
            a=pi+.23+(1.27*t)
            height=1502-k*88-40*t+30*sin(5*t)
            row=[]
            for zz in [height,height+58*(1-t)+6]:
                x,y,cy,_=profile(zz,prof)
                row.append(oval(zz,x+6,y+6,cy,angle=a))
            path.append(row)
        band('04 • Wake' if azure else '04 • Quills',path,IVORY if azure else ONYX,spine,2)
    if azure:
        logo('01 • Jersey mark',(35,-91,1500),WHITE,'spine_3',.65)

def belt():
    if id not in ('A1','A4','A6'):return
    z={'A1':1155,'A4':1168,'A6':1230}[id]
    h=20 if id=='A6' else 31
    rad=23 if id=='A6' else 14
    def bp(a,b,d=0):
        zz=z+b+(-25 if id=='A6' else 16)*sin(a)
        return chestpoint(zz,a,rad+d)
    for off,r,clr in [(-h,h*2,GOLD if id=='A6' else ONYX),(-h,3,BRASS if id=='A6' else GREY),(h-3,3,BRASS if id=='A6' else GREY)]:
        band('05 • Belt',[[bp(j*pi/20,k,2 if r==3 else 0) for j in range(41)] for k in (off,off+r)],clr,spine,4,True)
    if id=='A6':
        block('05 • Gilt edge',(0,-71,1233),(65,20,34),GOLD,'spine_1',12,4)
        block('05 • Belt stone',(0,-85,1233),(18,8,18),PINK,'spine_1',45,3)
        return
    block('05 • Tongue',(0,-65,z),(124,15,61),ONYX,spine,-4)
    for x in (-46,46):block('05 • Buckle',(x,-76,z),(11,16,65),STEEL,spine,-4)
    for k in (-30,30):block('05 • Buckle',(0,-76,z+k),(94,16,10),STEEL,spine,-4)
    block('05 • Buckle pin',(11,-83,z),(10,9,55),STEEL,spine)
    for k in (-1,1):
        for j in range(3):
            p=bp(k*(1.06+j*.14),0,4)
            rivet('05 • Eyelet',p,5,4,STEEL,spine,(k*.86,-.55,0))
        block('05 • Keeper',(k*105,-49,z+8*k),(22,18,68),NAVY,'pelvis',8*k)
    for s in (-1,1):
        # Follow the back curvature of the waist and add a shaped belt keeper.
        band('05 • Back loop',[[bp(pi+s*.51+t,u,6) for t in (-.08,0,.08)] for u in (-38,0,38)],NAVY,spine,5,True)
    if id=='A1':
        for s in (-1,1):
            band('05 • Sail tape',[
              [(49*s,-85,1168),(85*s,-77,1163)],[(70*s,-99,1084),(104*s,-89,1085)],
              [(114*s,-110,1010),(148*s,-105,1022)],[(156*s,-104,923),(192*s,-96,941)],
              [(171*s,-90,834+68*s),(204*s,-89,862+68*s)]],WHITE if s<0 else BLUE,lambda p:legw(p,s),4)
def ribbon():
    def sling(back):
        rows=[]
        for i in range(25):
            u=i/24
            row=[]
            for d in (-1,0,.8,1):
                zz=1610-u*417+d*50
                a=-1.12+2.65*u+d*.32
                p=chestpoint(zz,pi-a if back else a,13 if d else 29)
                row.append(p)
            rows.append(row)
        band('04 • Prismatic sling',rows,lambda i,j:[TEAL,MINT,LIME if i>13 else 'b7fff0'][j],spine,5)
    sling(False);sling(True)
    for i in range(2):
        band('04 • Tension fold',[[chestpoint(1230+94*i+j*5+d,-1.5+j*.10,6) for d in (0,13+5*i)] for j in range(26)],SLATE if i==0 else ONYX,spine,2,True)
    band('04 • Epaulet',[[(-198,-13,1598),(-93,-48,1622)],[(-211,56,1649),(-106,55,1661)],[(-207,135,1619),(-92,161,1630)]],MINT,'spine_3',9)
    block('04 • Clasp',(-141,-53,1615),(72,20,62),STEEL,'spine_3',22,6)
    block('04 • Jade',(-141,-66,1615),(51,12,41),TEAL,'spine_3',22,5)
    logo('01 • Rank',(85,-72,1540),WHITE,'spine_3',.83)
    for k in (-1,1):
        front=k==1
        path=[]
        for i,(x,y,z,w) in enumerate([(165,5,1240,62),(179,-30,1120,68),(219,-36,964,84),(248,15,850,71),(285,145,730,60),(280,204,589,41),(320,243,452,5)]):
            if not front:
                x=-x+23;y=140+y;z-=i*28
            path.append([V((x+w*d,y+(20 if j==1 else 0)+d*12,z-37*d)) for j,d in enumerate((-1,-.72,.3,1))])
        if not front:
            path[0]=[V((v.x+81,v.y+3,v.z-131)) for v in path[0]]
            path[1]=[V((v.x+30,v.y+4,v.z-85)) for v in path[1]]
        band('06 • Prism tail',path,lambda i,j:LIME if j==0 or i==5 else ('4ca7a4' if j==1 else MINT),lambda p:tw('pelvis','leg_upper_'+side(k),.40*sat((1060-p.z)/450)),4,True)
    torso('05 • Wrap belt',[(1090,180,127,58),(1120,175,119,55),(1162,160,113,50),(1180,158,111,49)],lambda i,j:SLATE if i==1 else ONYX,lift=-15)
    band('06 • Cross tie',[[chestpoint(953+j*12+q, -1.36+j*.127,28) for q in (0,10)] for j in range(22)],LIME,'pelvis',3)

def night():
    # Split godets with asymmetrical hems and integral hot-pink piping.
    for s in (-1,1):
        rows=[]
        for i,(z,x,y,cy,a0,a1) in enumerate([(1224,130,99,52,.04,pi),(1140,171,121,54,.03,pi),(1025,213,157,61,.1,pi),(933,250,194,66,.25,pi-.02),(803,288,211,72,.53,pi-.09),(645,317,214,99,.86,pi-.25),(482,348,238,139,1.14,pi-.45),(359,372,252,169,1.28,pi-.86)]):
            row=[]
            for j,u in enumerate([0,.046,.17,.29,.38,.50,.67,.82,.93,1]):
                a=a0+(a1-a0)*u
                p=oval(z,x,y,cy,angle=a*s)
                p.z+=max(i-2,0)*(19*sin(u*2*pi-.9)+12*s)
                p.x+=s*(14 if j%2==0 else -9)*sat((i-2)/3)
                if i>=6:p.z+=(i-5)*(51*cos(u*pi*2)+18)
                row.append(p)
            rows.append(row)
        def col(i,j):
            return PINK if j==0 else ('b51c66' if j==1 and i>2 else ('6c1d58' if j in (5,7) else PURPLE if j in (2,3,6) else '321a46'))
        def tailweight(p):
            thigh=(.38+.60*sat((247-p.y)/297))*sat((1080-p.z)/195)
            if p.z<850:thigh=thigh*(1-sat((850-p.z)/330))+.55*sat((850-p.z)/330)
            return tw('pelvis','leg_upper_'+side(s),thigh) if p.z<1120 else spine(p)
        band('06 • Petal train',rows,col,tailweight,6,True)
        thread('06 • Edge stitch',[r[0] for r in rows],2.5,'ff699b',tailweight)
        thread('06 • Hem braid',rows[-1],3.5,PINK,tailweight)
    for k in (0,1):
        p=V((-173+k*55,-59-k*27,1081-20*k))
        d=V((.24,0,.98))
        for z,rad,c in [(-58,24,BRASS),(-48,26,GOLD),(-39,24,INK),(-29,23,PINK),(31,23,PINK),(40,26,GOLD),(50,24,ONYX),(60,23,BRASS)]:
            if z==-29:rivet('05 • Fiber reel',p,23,72,'ab1e69','pelvis',d,18)
            rivet('05 • Reel cap',p+d*z,rad,11,c,'pelvis',d,18)
        thread('05 • Filament',[p+V((0,-23,0))+d*j for j in (-28,24)],2.3,'fda6df','pelvis')
    for s in (-1,1):
        path=[]
        for i in range(19):
            z=1230+i*19
            path.append([chestpoint(z,s*(.25+i*.038+u),5) for u in (0,.05)])
        band('04 • Darts',path,'9d4581',spine,2)
    logo('04 • Rank',(-42,-91,1513),IVORY,'spine_3',.74)
def porcelain():
    prof=[(1230,144,102,53),(1322,155,112,53),(1390,166,135,46),(1478,184,144,41),(1552,193,126,56),(1605,190,96,59),(1641,109,79,61),(1714,108,83,47)]
    def change(p,i,a,j):
        if i==0:p.z+=80*abs(sin(a+.44))+10*cos(a)
        if i==7:p.z-=21*cos(a)
        return p
    torso('04 • Porcelain bolero',prof,SILK,delta=change,n=56,smooth=True,open_top=True)
    for k in range(3):
        waves=[]
        for j in range(32):
            u=j/31;t=2.04+u*2.51
            z=1425+57*k+64*sin(5.6*u+1.4+.3*k)
            row=[]
            for d in (-1,1):
                h=z+d*(3+12*sin(u*pi))
                x,y,cy=profile(h,prof)
                row.append(oval(h,x+6,y+7,cy,angle=t))
            waves.append(row)
        band('04 • Tide engraving',waves,CHINA if k!=1 else TEAL,spine,1.5,True)
    for i in (0,7):
        row=[change(oval(*prof[i],angle=j*pi/16),i,j*pi/16,j) for j in range(33)]
        thread('04 • Jade seam',row,6,COLORS[id],spine)
    def cf(z,x):
        rx,ry,cy=profile(z,prof)
        return V((x,cy-ry*max(.01,(1-(x/rx)**2))**.5-6,z))
    thread('04 • Lapel',[cf(z,(1570-z)*.20) for z in range(1242,1684,16)],5,TEAL,spine)
    for i in range(4):
        z=1370+i*78;x=(1570-z)*.20
        thread('04 • Frog fastener',[cf(z,x+j)+V((0,-7,0)) for j in range(-42,45,7)],7,'159ea8',spine)
        for j in (-40,40):
            rivet('04 • Frog fastener',cf(z,x+j)+V((0,-6,0)),11,14,AQUA,spine)
    for s in (-1,1):
        rows=[]
        for i,(z,rx,ry) in enumerate([(1190,154,109),(1150,164,119),(1090,193,146),(979,227,168),(885,254,199)]):
            row=[]
            for j in range(17):
                a=(-.44+i*.18 if s==1 else .15+i*.24)+(pi-(.14*i))*(j/16)
                p=oval(z,rx,ry,58,angle=a*s);p.z+=21*sin(a)+((90 if s<0 else 44)*cos(a) if i==4 else 0)
                row.append(p)
            rows.append(row)
        def hemw(p):
            if p.z>1090:return spine(p)
            return tw('pelvis','leg_upper_'+side(s),sat((1090-p.z)/174)*(.24+.76*sat((180-p.y)/145)))
        band('06 • Wrap',rows,WHITE if s==1 else 'd9d5e3',hemw,5,True)
        thread('06 • Contrast hem',rows[-1],5,AQUA,hemw)
        thread('06 • Contrast hem',[r[0] for r in rows],5,TEAL,hemw)
    torso('05 • Sash',[(1159,178,133,50),(1198,162,121,50),(1207,158,118,50)],lambda i,j:'1b3476' if i==0 else TEAL,lift=-10)
    block('05 • Ceramic catch',(44,-78,1185),(57,14,39),TEAL,spine,10,5)
    block('05 • Jade inset',(44,-88,1185),(22,8,22),WHITE,spine,55,4)
    block('05 • Kit',(172,-56,1034),(116,93,109),INK,'pelvis',10,13)
    block('05 • Kit face',(172,-96,1034),(105,40,92),WHITE,'pelvis',10,9)
    for size in [(19,8,63),(58,8,19)]:block('05 • Aid',(172,-118,1034),size,TEAL,'pelvis',10,1)
    logo('04 • Badge',(-89,-89,1488),TEAL,'spine_3',.76)
def build(agent):
    global id,female,skin
    id=agent;female=id in ('A4','A6','A8');skin=SKINS[id]
    core()
    for s in (-1,1):legs(s);arm(s)
    belt()
    {'A1':jackets,'A2':ribbon,'A4':jackets,'A6':night,'A8':porcelain}[id]()

