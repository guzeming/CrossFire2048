"""Build the five Reef operators in Blender. Run from any directory with blender -b -P build.py."""
from pathlib import Path
import bpy, bmesh, sys, math, json
from mathutils import Vector as V, Matrix
import numpy as np
from math import radians as rad
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import outfits, footwear, men_heads, women_heads
ROOT=HERE.parents[1]
SRC=ROOT/'ArtSource/CS2Imports'
OUT=ROOT/'ArtSource/Reef/Operators'
TMP=ROOT/'.build-check/agents'
OUT.mkdir(parents=True,exist_ok=True)
TMP.mkdir(parents=True,exist_ok=True)
C=bpy.context
agents=['A1','A2','A4','A6','A8']
names=['Breaker','Refraction','Kestrel','Night String','Porcelain']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def link(ob,coll):
    for other in list(ob.users_collection):other.objects.unlink(ob)
    coll.objects.link(ob)
def collection(name,parent):
    coll=bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll

def gear(a):
    source=SRC/'CT_SAS/ctm_sas_animated.blend'
    with bpy.data.libraries.load(str(source),link=False) as (orig,dst):
        dst.objects=['CT_SAS_Rig',next(x for x in orig.objects if x.endswith('thirdperson_default_gloves'))]
    rig,gloves=dst.objects
    C.scene.collection.objects.link(rig);C.scene.collection.objects.link(gloves)
    rig.name='LobbyRig'
    rig.animation_data_clear()
    rig.matrix_world=Matrix.Identity(4)
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION'
        b.matrix_basis=Matrix.Identity(4)
        b.custom_shape=None
    rig.data.pose_position='POSE'
    rig.data.display_type='OCTAHEDRAL'
    rig.show_in_front=False
    gloves.parent=None;gloves.matrix_world=Matrix.Identity(4)
    gloves.name='03 • Articulated gloves'
    gloves.modifiers.clear()
    me=gloves.data
    me.materials.clear()
    for col in (outfits.ONYX,outfits.SKINS[a],outfits.COLORS[a],outfits.NAVY,outfits.GOLD):
        me.materials.append(outfits.paint(col))
    for p in me.polygons:
        x,y,z=p.center;x=abs(x)
        p.material_index=0
        if z<1.005 and a in ('A1','A4','A8'):p.material_index=1
        if z<.974 and a=='A6':p.material_index=4
        if x>.587 and z>=1.025:p.material_index=3
        if x>.589 and 1.043<z<1.062:p.material_index=2
        if a=='A8':p.material_index=1
    for v in me.vertices:
        gs=sorted([(g.weight,g.group) for g in v.groups if g.weight>=.001],reverse=True)[:4]
        for g in list(v.groups):
            if not any(gi==g.group for _,gi in gs):gloves.vertex_groups[g.group].remove([v.index])
        for w,gi in gs:gloves.vertex_groups[gi].add([v.index],w/sum(t for t,_ in gs),'REPLACE')
    return rig

def make(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.scene.render.fps=30
    C.scene.unit_settings.system='METRIC'
    C.preferences.filepaths.save_version=0
    root=bpy.data.objects.new('LoadoutModel',None)
    C.scene.collection.objects.link(root)
    rig=gear(a)
    rig.parent=root
    outfits.build(a)
    footwear.build(a)
    if a in ('A1','A2'):men_heads.build(a)
    else:women_heads.build(a)
    C.view_layer.update()
    meshes=[ob for ob in C.scene.objects if ob.type=='MESH']
    work=collection(a+'   /   '+names[agents.index(a)],C.scene.collection)
    link(root,work);link(rig,work)
    groups={}
    for ob in meshes:
        key=ob.name.split(' •')[0]
        if ' •' not in ob.name:key='07' if 'head_0' in ob.vertex_groups else '08'
        if key not in groups:groups[key]=collection(a+' • '+{'01':'Body','02':'Legwear','03':'Arms & gloves','04':'Tailoring','05':'Utility','06':'Drapery','07':'Portrait','08':'Footwear'}.get(key,'Parts'),work)
        link(ob,groups[key])
        ob.parent=root
        assert all(g.name in rig.data.bones for g in ob.vertex_groups),(ob.name,[g.name for g in ob.vertex_groups if g.name not in rig.data.bones])
        for v in ob.data.vertices:
            assert abs(sum(g.weight for g in v.groups)-1)<.001,(ob.name,v.index,[(g.group,g.weight) for g in v.groups])
        md=ob.modifiers.new('Loadout deform','ARMATURE')
        md.object=rig
        md.use_deform_preserve_volume=False
    C.view_layer.update()
    return root,rig,meshes,work

def light(p,target,power,size,tint):
    lamp=bpy.data.lights.new('Softbox','AREA')
    lamp.shape='DISK';lamp.size=size;lamp.energy=power;lamp.color=tint
    ob=bpy.data.objects.new('Softbox',lamp);studio.objects.link(ob)
    ob.location=p;ob.rotation_euler=(V(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
def setcam(p,t,sz,w,h):
    s=C.scene
    cam=s.camera;cam.location=p;cam.rotation_euler=(V(t)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=sz
    s.render.resolution_x=w;s.render.resolution_y=h
def setup(count=1,quick=False):
    global studio
    s=C.scene;studio=collection('Studio | render only',s.collection)
    s.render.engine='CYCLES'
    s.cycles.samples=4 if quick else 20
    s.cycles.use_denoising=True
    s.cycles.max_bounces=3
    s.cycles.use_adaptive_sampling=True
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    pref=C.preferences.addons['cycles'].preferences
    for typ in ('OPTIX','CUDA','HIP','METAL'):
        try:
            devices=pref.get_devices_for_type(typ)
            if any(d.type==typ for d in devices):
                pref.compute_device_type=typ
                for d in devices:d.use=(d.type==typ)
                s.cycles.device='GPU'
                break
        except (ValueError,TypeError):pass
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.46
    s.world=bpy.data.worlds.new('Reef daylight')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.64,.73,.93,1);bg.inputs[1].default_value=.73
    g=bpy.data.meshes.new('Ground')
    g.from_pydata([(-35,-80,-.004),(35,-80,-.004),(35,80,-.004),(-35,80,-.004)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('Ground',g);studio.objects.link(floor)
    m=outfits.paint('d2ccca')
    g.materials.append(m)
    light((-3.4,-4.8,6.1),(0,0,1.13),850,4,(1,.87,.78))
    light((3.4,-2.4,3.1),(0,0,1.3),280,3,(.60,.77,1))
    light((1.2,2,4.6),(0,0,1.1),780,3.2,(1,.91,.85))
    cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Ortho'));studio.objects.link(cam)
    s.camera=cam;cam.data.type='ORTHO'
    setcam((.85,-8,1.58),(0,0,1.04),2.32,880,1400)
    for ob in studio.objects:ob.hide_set(True)
def render(path):
    C.scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
def rotate(rig,bone,angle,axis):
    b=rig.pose.bones[bone]
    b.matrix=Matrix.Translation(b.head)@Matrix.Rotation(rad(angle),4,axis)@Matrix.Translation(-b.head)@b.matrix
    C.view_layer.update()
def relaxed(rig,a):
    for side,sign in [('L',1),('R',-1)]:
        rotate(rig,'arm_upper_'+side,sign*(23 if a not in ('A2','A6') else 21),'Y')
        rotate(rig,'arm_lower_'+side,-6 if side=='L' else -1,'X')
        rotate(rig,'leg_upper_'+side,-sign*(5 if side=='L' else 2),'Y')
        rotate(rig,'hand_'+side,-sign*14,'Y')
    rotate(rig,'head_0',(-7,6,-3,5,-5)[agents.index(a)],'Z')
    rotate(rig,'head_0',(-4,0,4,-5,6)[agents.index(a)],'Y')
    rotate(rig,'arm_lower_L',(-12,-19,-26,-14,-21)[agents.index(a)],'X')
    rotate(rig,'arm_lower_R',(-21,-5,-4,-15,-6)[agents.index(a)],'X')
    for k in ('L','R'):
        for digit in ('middle','index','ring','pinky'):
            for joint in (0,1):
                rotate(rig,'finger_'+digit+'_'+str(joint)+'_'+k,12 if k=='L' else -12,'Y')
def viewport():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            view=area.spaces.active
            view.shading.type='SOLID';view.shading.light='STUDIO'
            view.shading.color_type='MATERIAL';view.shading.show_cavity=True
            view.shading.cavity_type='WORLD'
            view.overlay.show_overlays=False
            view.region_3d.view_perspective='ORTHO'
            view.region_3d.view_distance=4.95 if len([o for o in C.scene.objects if o.type=='ARMATURE'])>1 else 2.3
            view.region_3d.view_location=(0,0,1.06)
            view.region_3d.view_rotation=V((0,-10,.7)).to_track_quat('Z','Y')
def preview(a):
    root,rig,meshes,work=make(a)
    relaxed(rig,a)
    setup(quick=True)
    setcam((.8,-8,1.56),(0,0,1.05),2.33,600,960)
    render(TMP/(a+'.png'))
if '--quick' in args:
    for a in agents:
        if a in args or not any(i in args for i in agents):preview(a)


def optimize(a,root,rig,meshes):
    """One skin & one sRGB swatch sheet. Preserve all influences and original local axes."""
    dg=C.evaluated_depsgraph_get()
    verts=[];faces=[];weights=[];colors=[];smooth=[];hard=[]
    for ob in meshes:
        obj=ob.evaluated_get(dg)
        me=obj.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
        mat=obj.matrix_world
        start=len(verts)
        for v in me.vertices:
            verts.append(mat@v.co)
            inf=[(g.weight,ob.vertex_groups[g.group].name) for g in v.groups if g.weight>=.001]
            inf=sorted(inf,reverse=True)[:4]
            assert inf,(a,ob.name,v.index)
            weights.append({n:x/sum(t for t,_ in inf) for x,n in inf})
        me.calc_loop_triangles()
        for tri in me.loop_triangles:
            if tri.area<=1e-12:continue
            faces.append(tuple(i+start for i in tri.vertices))
            col=me.materials[tri.material_index].diffuse_color
            colors.append(tuple(round(x,5) for x in col[:3]))
            smooth.append(tri.use_smooth)
        for e in me.edges:
            if e.use_edge_sharp:hard.append(tuple(sorted(start+i for i in e.vertices)))
        obj.to_mesh_clear()
    dl=bpy.data.meshes.new(a+'_Body')
    dl.from_pydata(verts,[],faces)
    skin=bpy.data.objects.new(a+'_Body',dl)
    C.scene.collection.objects.link(skin)
    skin.parent=root
    md=skin.modifiers.new('Skin','ARMATURE');md.object=rig
    groups={}
    for i,d in enumerate(weights):
        for key,t in d.items():
            if key not in groups:groups[key]=skin.vertex_groups.new(name=key)
            groups[key].add([i],t,'REPLACE')
    lut=list(dict.fromkeys(colors));tiles=16
    assert len(lut)<=tiles*tiles
    atlas=np.zeros((tiles,tiles,4),dtype=np.float32);atlas[:,:,3]=1
    for k,col in enumerate(lut):atlas[k//tiles,k%tiles,:3]=col
    tex=bpy.data.images.new(a+'_Palette',width=512,height=512,alpha=False,float_buffer=True)
    tex.colorspace_settings.name='Linear Rec.709'
    tex.pixels.foreach_set(np.repeat(np.repeat(atlas,32,0),32,1).ravel())
    tex.update()
    tex.file_format='PNG'
    tex.filepath_raw=str(OUT/(a+'_Palette.png'))
    # Explicit Standard transfer keeps palette values independent of studio view transform.
    C.scene.view_settings.view_transform='Standard'
    tex.save_render(filepath=tex.filepath_raw,scene=C.scene)
    img=bpy.data.images.load(tex.filepath_raw)
    mat=bpy.data.materials.new(a+'_Palette');mat.use_nodes=True
    b=mat.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.62
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=img
    mat.node_tree.links.new(node.outputs['Color'],b.inputs['Base Color'])
    dl.materials.append(mat)
    uv=dl.uv_layers.new(name='Swatches')
    lookup={c:i for i,c in enumerate(lut)}
    # Keep each vertex at the same UV across adjacent triangles of one swatch.
    # A small graph colouring gives every triangle three distinct, non-collinear UVs.
    adj=[set() for _ in verts]
    for edge in dl.edges:
        i,j=edge.vertices
        adj[i].add(j);adj[j].add(i)
    marks={}
    for i in sorted(range(len(adj)),key=lambda i:-len(adj[i])):
        taken={marks.get(j) for j in adj[i]}
        marks[i]=next(c for c in range(len(taken)+1) if c not in taken)
    points=[(.5+.17*math.cos(2.4*n),.5+.17*math.sin(2.4*n)) for n in range(max(marks.values())+1)]
    for p,col,sm in zip(dl.polygons,colors,smooth):
        k=lookup[col];p.use_smooth=sm
        for j,i in zip(p.loop_indices,p.vertices):
            u,v=points[marks[i]]
            uv.data[j].uv=((k%tiles+u)/tiles,(k//tiles+v)/tiles)
    hard=set(hard)
    for e in dl.edges:
        if e.key in hard:e.use_edge_sharp=True
    bm=bmesh.new();bm.from_mesh(dl)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(dl);bm.free();dl.update()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in (root,rig,skin):ob.hide_set(False);ob.select_set(True)
    C.view_layer.objects.active=root
    bpy.ops.export_scene.fbx(filepath=str(OUT/(a+'.fbx')),use_selection=True,
        object_types={'ARMATURE','MESH','EMPTY'},add_leaf_bones=False,use_armature_deform_only=False,
        bake_anim=False,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_simplify_factor=0.0,path_mode='STRIP',axis_forward='-Z',axis_up='Y')
    stats=dict(vertices=len(dl.vertices),triangles=len(dl.polygons),bones=len(rig.data.bones),swatches=len(lut),parts=len(meshes))
    print('EXPORT',a,stats,flush=True)
    bpy.data.objects.remove(skin,do_unlink=True)
    return stats

def companions(a,root,work):
    import companions as kit
    pieces=kit.build(a)
    if not pieces:return
    coll=collection(a+' • Companion | display only',work)
    for obj in pieces:obj.parent=root;link(obj,coll)
def save(path):
    bpy.ops.object.select_all(action='DESELECT')
    viewport()
    C.view_layer.update()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
def single(a):
    root,rig,meshes,work=make(a)
    stats=optimize(a,root,rig,meshes)
    if '--fbx' in args:return stats
    companions(a,root,work)
    relaxed(rig,a)
    setup()
    rig.hide_set(True)
    root.hide_set(True)
    save(OUT/(a+'.blend'))
    return stats
def gallery(quick):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.preferences.filepaths.save_version=0
    rigs=[]
    for i,a in enumerate(agents):
        with bpy.data.libraries.load(str(OUT/(a+'.blend')),link=False) as (src,dst):
            dst.collections=[next(n for n in src.collections if n.startswith(a+'   /'))]
        col=dst.collections[0];C.scene.collection.children.link(col)
        root=next(o for o in col.objects if o.type=='EMPTY')
        rig=next(o for o in col.objects if o.type=='ARMATURE')
        rigs.append(rig)
        root.location.x=(i-2)*1.18
        root.rotation_euler.z=rad([18,-18,22,-22,12][i])
        rig.hide_set(True);root.hide_set(True)
    setup(5,quick=quick)
    setcam((0,-13,1.86),(0,0,1.04),5.98,2400,960)
    if not quick:save(OUT/'Reef.blend')
    if '--norender' in args:return
    render((TMP if quick else OUT)/'Lineup.png')
    setcam((0,12,4.1),(0,0,1.015),5.98,2350,965)
    render((TMP if quick else OUT)/'Back.png')
    for i,rig in enumerate(rigs):
        rig.parent.location.x=(i-2)*.61
        rig.parent.rotation_euler.z=rad(0)
        rig.pose.bones['head_0'].matrix_basis=Matrix.Identity(4)
    for col in bpy.data.collections:
        if 'Companion' in col.name:col.hide_render=True
    setcam((0,-10,1.92),(0,0,1.795),3.08,2900,652)
    render((TMP if quick else OUT)/'Portraits.png')
    for i,rig in enumerate(rigs):
        rig.parent.rotation_euler.z=rad([23,-26,24,-26,14][i])
        rotate(rig,'head_0',[-5,1,7,-4,6][i],'Y')
    setcam((0,-10,1.55),(0,0,1.815),3.08,3100,669)
    render((TMP if quick else OUT)/'Faces.png')
    if not quick:
        for i,rig in enumerate(rigs):
            for j,other in enumerate(rigs):other.parent.location.x=(j-i)*2.0
            x=-.105 if agents[i]=='A4' else 0
            setcam((x,-10,1.64),(x,0,1.807),.785 if agents[i]=='A4' else .666,980,980)
            render(OUT/(agents[i]+'-Portrait.png'))
if __name__=='__main__' and '--quick' not in args and '--library' not in args:
    if '--gallery' not in args:
        stats={a:single(a) for a in agents if a in args or not set(agents)&set(args)}
        if len(stats)==5:(OUT/'Geometry.json').write_text(json.dumps(stats,indent=2))
    if '--fbx' not in args and not set(agents)&set(args):gallery('--draft' in args)

