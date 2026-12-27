"""Re-use the project's complete clip poses on the imported game skins.
Build a separate timeline file; do not bind any of these test keys to the exported assets.
"""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector as V, Matrix
import math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_motion as cm
import build as art
from build import OUT, TMP, C, agents, args, rad
import outfits
bpy.ops.wm.read_factory_settings(use_empty=True)
C.preferences.filepaths.save_version=0
sc=C.scene
sc.render.fps=30;sc.render.fps_base=1
sample=('--draft' in args)
clips={}
for name,frame,mats in cm.sample_poses(full=not sample):
    clips.setdefault(name,[]).append((frame,mats))
for o in list(sc.objects):bpy.data.objects.remove(o,do_unlink=True)
for act in list(bpy.data.actions):bpy.data.actions.remove(act)
for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.outliner.orphans_purge(do_recursive=True)
sc.render.fps=30;sc.render.fps_base=1
order=['idle_rifle','walk_n_rifle','run_n_rifle','run_e_rifle','jump_n_rifle','idle_crouch_rifle','crouch_n_rifle','fire_m4a1s','reload_m4a1s','prepare_grenade','throw_grenade','idle_knife','fire_knife','stab_knife','defuse_crouch_enter','defuse_crouch_loop']
weapons={}
for wt,model in [('carbine','weapon_rif_m4a1_silencer'),('knife','weapon_knife_default_ct'),('grenade','weapon_hegrenade')]:
    rig,meshes=cm.load_fbx(cm.ART/'Loadout'/'Weapons'/(model+'.fbx'))
    assert len(meshes)==1
    o=meshes[0]
    data=o.data.copy()
    data.materials.clear()
    data.materials.append(outfits.paint('252939' if wt=='carbine' else '687791' if wt=='knife' else '3c5545'))
    # Store in world bind space and reparent with the same rest matrix.
    data.transform(o.matrix_world)
    weapons[wt]=data
    for other in list(C.selected_objects):bpy.data.objects.remove(other,do_unlink=True)
def equip(n):
    if 'grenade' in n:return 'grenade'
    if 'knife' in n:return 'knife'
    if 'defuse' in n:return None
    return 'carbine'
def import_actor(a):
    rig,meshes=cm.load_fbx(OUT/(a+'.fbx'))
    assert len(meshes)==1
    ob=meshes[0]
    mat=ob.data.materials[0]
    nodes=mat.node_tree.nodes
    # FBX import can create a separate non-colour copy of the fully opaque palette.
    base=nodes.get('Principled BSDF').inputs['Base Color'].links[0].from_node
    assert base.image and base.image.size[0]==512,(a,'palette image missing')
    for nd in list(nodes):
        if nd.type=='TEX_IMAGE' and nd!=base:
            nodes.remove(nd)
    nodes.get('Principled BSDF').inputs['Alpha'].default_value=1
    nodes.active=base
    base.image.pack()
    root=rig.parent
    collection=art.collection(a+' / '+art.names[agents.index(a)],sc.collection)
    for o in [rig,root,ob]:art.link(o,collection)
    eq={}
    for wt,data in weapons.items():
        prop=bpy.data.objects.new(a+' • '+wt,data)
        collection.objects.link(prop)
        prop.parent=rig;prop.parent_type='BONE';prop.parent_bone='hand_R'
        C.view_layer.update()
        prop.matrix_world=Matrix.Identity(4)
        eq[wt]=prop
    return rig,root,ob,eq

def bake(rig):
    act=bpy.data.actions.new('Reef • 16 clips')
    slot=act.slots.new('OBJECT','LobbyRig')
    curves=act.layers.new('Project poses').strips.new(type='KEYFRAME').channelbag(slot,ensure=True)
    prev={}
    samples={}
    timeline=[]
    index=1
    for name in order:
        sc.timeline_markers.new(name,frame=index)
        timeline.append(dict(name=name,start=index,end=index+len(clips[name])-1))
        for frame,mats in clips[name]:
            cm.set_pose(rig,mats)
            for p in rig.pose.bones:
                q=p.rotation_quaternion
                if p.name in prev and q.dot(prev[p.name])<0:q.negate()
                prev[p.name]=q.copy()
                for ch,row in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
                    for j,v in enumerate(row):
                        samples.setdefault((p.name,ch,j),[]).extend((index,v))
            index+=1
    for (name,ch,j),vals in samples.items():
        curve=curves.fcurves.new(data_path='pose.bones["'+name+'"].'+ch,index=j)
        curve.keyframe_points.add(index-1)
        curve.keyframe_points.foreach_set('co',vals)
        for pt in curve.keyframe_points:pt.interpolation='LINEAR'
        curve.update()
    sc.frame_start=1;sc.frame_end=index-1
    return act,timeline
cast=[import_actor(a) for a in agents]
act,timeline=bake(cast[0][0])
for i,(rig,root,ob,eq) in enumerate(cast):
    anim=rig.animation_data_create()
    anim.action=act;anim.action_slot=act.slots[0]
    root.location.x=(i-2)*1.56
    root.rotation_euler.z=rad(40)
    for wt,prop in eq.items():
        for t in timeline:
            prop.hide_render=prop.hide_viewport=wt!=equip(t['name'])
            for ch in ('hide_render','hide_viewport'):prop.keyframe_insert(data_path=ch,frame=t['start'])
            if wt=='grenade' and t['name']=='throw_grenade':
                prop.hide_render=prop.hide_viewport=True
                for ch in ('hide_render','hide_viewport'):prop.keyframe_insert(data_path=ch,frame=t['start']+math.ceil((t['end']-t['start'])*.25))
    rig.hide_set(True);root.hide_set(True)
art.setup(5,quick=sample)
art.setcam((0,-12,2.6),(.14,0,1),7.81,3000,940)
sc.frame_set(1)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='TEXTURE'
if not sample:
    art.viewport()
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active
                v.shading.color_type='TEXTURE';v.region_3d.view_distance=6.6
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Motion.blend'),compress=True)
    (OUT/'Timeline.json').write_text(json.dumps(timeline,indent=2))
print(timeline)
# Compare the saved animation channels to the original poses, including each hand anchor.
for t in timeline:
    n=t['name']
    for j in [0,len(clips[n])//2,-1]:
        sc.frame_set(t['end'] if j<0 else t['start']+j)
        pose=clips[n][j][1]
        for rig,root,ob,eq in cast:
            delta=max((p.head-pose[p.name].translation).length for p in rig.pose.bones)
            assert delta<.0002,(n,sc.frame_current,delta)
if '--norender' not in args:
    for n,t in [('Walk',.37),('Run',.22),('Crouch',.78),('Shoot',.2),('Throw',.14),('Knife',.36)]:
        if '--throw-only' in args and n!='Throw':continue
        for rig,root,ob,eq in cast:root.rotation_euler.z=rad({'Throw':-8,'Walk':-21,'Knife':18,'Shoot':33}.get(n,40))
        cl={'Walk':'walk_n_rifle','Run':'run_n_rifle','Crouch':'crouch_n_rifle','Shoot':'fire_m4a1s','Throw':'throw_grenade','Knife':'fire_knife'}[n]
        part=next(k for k in timeline if k['name']==cl)
        sc.frame_set(part['start']+round((part['end']-part['start'])*t))
        if sample:art.setcam((0,-13,2.25),(.14,0,1),7.8,1950,598)
        art.render((TMP if sample else OUT)/('Pose-'+n+'.png'))

