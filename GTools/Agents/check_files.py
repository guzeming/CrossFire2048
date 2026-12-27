"""Re-open all source files and check the preview attachments after a full motion check."""
import bpy,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[2]
p=root/'ArtSource/Reef/Operators'
stats=json.loads((p/'Geometry.json').read_text())
report=json.loads((root/'.build-check/agents/motion.json').read_text())
data={}
for name in ['A1','A2','A4','A6','A8','Reef','Motion']:
    bpy.ops.wm.open_mainfile(filepath=str(p/(name+'.blend')),load_ui=False)
    C=bpy.context
    s=C.scene
    rigs=[o for o in s.objects if o.type=='ARMATURE']
    geos=[o for o in s.objects if o.type=='MESH' and o.find_armature()]
    assert len(rigs)==(5 if name in ['Reef','Motion'] else 1)
    assert all(len(r.data.bones)==94 for r in rigs)
    assert all(o.visible_get() and not o.hide_render for o in geos)
    assert all(o.visible_get() for o in s.objects if o.type=='MESH' and 'Ground' not in o.name and name!='Motion')
    imgs=[i for i in bpy.data.images if i.source=='FILE']
    print(name,len(rigs),len(geos),len(imgs))
    if name in stats:
        entries=report[name]
        assert len(geos)==stats[name]['parts']
        assert entries['vertices']==stats[name]['vertices'],(name,entries['vertices'],stats[name]['vertices'])
        poses=[q for key,li in entries['poses'].items() for q in li]
        assert len(poses)==451 and len(entries['poses'])==16
        data[name]=dict(skeleton=94,bindError=entries['maxBindError'],frames=len(poses),maxInfluences=entries['maxInfluences'],worstEdgeLengthIncreaseMm=max(m['maxEdgeIncreaseMm'] for m in poses),maxBoneOffsetMm=max(m['maxBoneErrorMm'] for m in poses))
    if name=='Motion':
        assert len(imgs)==5
        assert all(i.packed_file and i.size[0]==512 for i in imgs)
        assert len(s.timeline_markers)==16 and s.frame_end==451
        for f in (1,24,56,93,125,243,264,265,291,303,334,445):
            s.frame_set(f)
            visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and 'Ground' not in o.name]
            expect=5 if 265<=f<=290 or f>=360 else 10
            assert len(visible)==expect,(f,len(visible))
            print('f',f, [o.name for o in visible if not o.find_armature()][:1])
        for r in rigs:assert r.animation_data.action
    for ob in geos:
        assert all(math.isfinite(c) for v in ob.data.vertices for c in v.co)
        assert all(abs(sum(g.weight for g in v.groups)-1)<.001 for v in ob.data.vertices)
(p/'Checks.json').write_text(json.dumps(data,indent=2))
print('VERIFIED',data)
