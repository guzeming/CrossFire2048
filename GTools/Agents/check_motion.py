"""Offline deformation checks for the Reef FBX exports.

Run Blender with --background --factory-startup --python-exit-code 1
--python GTools/Agents/check_motion.py. The optional arguments after --
are agent IDs, e.g. A2 A6, --full to visit every frame and --installed to
verify the files shipped in the two Unity loadouts instead of the exports.
No Unity runtime or asset edits are involved.
Full-pose source frames are sampled, without Animator layers, IK or collisions.
"""
from pathlib import Path
import json
import re
import sys
from contextlib import contextmanager
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'Assets/Art'
EXPORT = ROOT / 'ArtSource/Reef/Operators'
REFERENCE = ROOT / 'ArtSource/Reef/Reference/ctm_sas.fbx'
SAS = ROOT / 'ArtSource/CS2Imports/CT_SAS/ctm_sas_animated.blend'
REPORT = ROOT / '.build-check/agents/motion.json'
AGENTS = ('A1', 'A2', 'A4', 'A6', 'A8')
CLIPS = {
    'Training/RifleLocomotion': ('walk_n_rifle', 'run_n_rifle', 'run_e_rifle', 'jump_n_rifle', 'idle_rifle'),
    'Training/RifleWeaponActions': ('fire_m4a1s', 'reload_m4a1s'),
    'Throwables/Animations/ThrowableActions': ('prepare_grenade', 'throw_grenade'),
    'Training/SidearmWeaponActions': ('idle_knife', 'fire_knife', 'stab_knife'),
    'Demolition/Animations/DemolitionActions': ('defuse_crouch_enter', 'defuse_crouch_loop'),
}
CROUCH = ('crouch_n_rifle', 'idle_crouch_rifle')


def load_fbx(path):
    bpy.ops.import_scene.fbx(filepath=str(path), anim_offset=0, use_image_search=False)
    arm, = (o for o in bpy.context.selected_objects if o.type == 'ARMATURE')
    return arm, [o for o in bpy.context.selected_objects if o.type == 'MESH']


def set_pose(rig, matrices):
    """Match absolute matrices, not local key curves: standalone FBX actions
    may have a different bind pose than the FBX exported with a skinned mesh.
    """
    for p in rig.pose.bones:
        ref = p.bone
        opts = {}
        if ref.parent:
            opts = dict(parent_matrix=matrices[ref.parent.name],
                        parent_matrix_local=ref.parent.matrix_local)
        p.matrix_basis = ref.convert_local_to_pose(matrices[p.name], ref.matrix_local, invert=True, **opts)


def frame_subset(first, last):
    return sorted({round(first + (last - first) * i / 4) for i in range(5)})


@contextmanager
def motion_rig(path):
    """Remove only the temporary source rig and its FBX wrapper on exit."""
    rig, _ = load_fbx(path)
    wrapper = rig.parent
    try:
        yield rig
    finally:
        bpy.data.objects.remove(rig, do_unlink=True)
        if wrapper and wrapper.type == 'EMPTY' and not wrapper.children:
            bpy.data.objects.remove(wrapper, do_unlink=True)


def sample_poses(full=False):
    """Yield (clip, frame, armature-space matrices) at the source 30 fps."""
    def frames(first, last):
        return range(round(first), round(last) + 1) if full else frame_subset(first, last)

    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1
    for source, names in CLIPS.items():
        path = ART / (source + '.fbx')
        meta = Path(str(path) + '.meta').read_text()
        ranges = {n: (int(a), int(b)) for n, a, b in re.findall(
            r'(?m)^      name: (\S+)\s+takeName: [^\n]+\s+internalID: -?\d+\s+firstFrame: (\d+)\s+lastFrame: (\d+)', meta)}
        with motion_rig(path) as rig:
            lo, hi = map(round, rig.animation_data.action.frame_range)
            for name in names:
                first, last = ranges[name]
                assert lo <= first <= last <= hi
                for frame in frames(first, last):
                    scene.frame_set(frame)
                    yield name, frame, {p.name: p.matrix.copy() for p in rig.pose.bones}
    with bpy.data.libraries.load(str(SAS), link=False) as (_, data):
        data.objects = ['CT_SAS_Rig']
        data.actions = list(CROUCH)
    rig = data.objects[0]
    scene.collection.objects.link(rig)
    rig.data.pose_position = 'POSE'
    try:
        for name, action in zip(CROUCH, data.actions):
            anim = rig.animation_data_create()
            anim.action = action
            anim.action_slot = action.slots[0]
            for frame in frames(*action.frame_range):
                scene.frame_set(frame)
                yield name, frame, {p.name: p.matrix.copy() for p in rig.pose.bones}
    finally:
        bpy.data.objects.remove(rig, do_unlink=True)


def positions(obj):
    coords = np.empty(len(obj.data.vertices) * 3, np.float32)
    obj.data.vertices.foreach_get('co', coords)
    world = np.array(obj.matrix_world)
    return coords.reshape((-1, 3)) @ world[:3, :3].T + world[:3, 3]


def lengths(points, edges):
    return np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)


def installed_model(agent):
    manifest = json.loads((ART / 'Loadout/manifest.json').read_text(encoding='utf-8'))
    entries = [e for e in manifest['agents'] if e['materials'][0]['name'] == agent + '_Palette']
    assert sorted(e['team'] for e in entries) == [1, 2], agent
    models = [ART / 'Loadout/Characters' / (e['id'] + '.fbx') for e in entries]
    assert models[0].read_bytes() == models[1].read_bytes(), agent
    return models[0]


class Actor:
    def __init__(self, agent, path, reference=None):
        self.agent = agent
        self.rig, self.meshes = load_fbx(path)
        bones = self.rig.data.bones
        assert len(bones) == 94 and self.meshes
        hierarchy = {b.name: b.parent.name if b.parent else None for b in bones}
        self.hierarchy = hierarchy
        self.bind = {b.name: np.array(self.rig.matrix_world @ b.matrix_local) for b in bones}
        delta = 0.
        if reference:
            assert self.rig.parent.name.split('.')[0] == reference.rig.parent.name.split('.')[0]
            assert self.rig.name.split('.')[0] == reference.rig.name.split('.')[0]
            assert hierarchy == reference.hierarchy
            delta = float(max(np.max(np.abs(self.bind[k] - reference.bind[k])) for k in hierarchy))
            assert delta < 1e-4, (agent, 'bind delta', delta)
        edges = []
        n = influences = 0
        for obj in self.meshes:
            assert obj.find_armature() == self.rig, (agent, obj.name)
            for v in obj.data.vertices:
                weights = [g.weight for g in v.groups if g.weight > 0 and obj.vertex_groups[g.group].name in bones]
                assert weights and np.isfinite(weights).all() and abs(sum(weights) - 1) < .001, (agent, obj.name, v.index, weights)
                influences = max(influences, len(weights))
            local = np.empty(len(obj.data.edges) * 2, np.int32)
            obj.data.edges.foreach_get('vertices', local)
            edges.append(local.reshape(-1, 2) + n)
            n += len(obj.data.vertices)
        if reference:
            assert influences <= 4
        self.rest = np.vstack([positions(o) for o in self.meshes])
        assert np.isfinite(self.rest).all()
        self.edges = np.vstack(edges)
        self.initial = lengths(self.rest, self.edges)
        self.report = dict(bones=len(bones), maxBindError=delta, vertices=n,
                           maxInfluences=influences, poses={})

    def measure(self, clip, frame, matrices, graph):
        error = max((p.matrix.translation - matrices[p.name].translation).length for p in self.rig.pose.bones)
        assert error < .0002, (self.agent, clip, frame, error)
        xyz = np.vstack([positions(obj.evaluated_get(graph)) for obj in self.meshes])
        assert xyz.shape == self.rest.shape and np.isfinite(xyz).all()
        size = np.ptp(xyz, axis=0)
        assert np.max(size) < 3.5, (self.agent, clip, frame, size)
        stretched = lengths(xyz, self.edges)
        # Absolute change detects tearing without over-counting sub-mm ornaments.
        delta = stretched - self.initial
        idx = int(np.argmax(delta))
        a, b = self.edges[idx]
        entry = {
            'frame': int(frame),
            'maxBoneErrorMm': round(error * 1000, 5),
            'heightM': round(float(size[2]), 4),
            'p99EdgeIncreaseMm': round(float(np.percentile(delta, 99)) * 1000, 2),
            'maxEdgeIncreaseMm': round(float(delta[idx]) * 1000, 2),
            'restEdgeMm': np.round(self.rest[[a, b]].astype(float) * 1000, 1).tolist(),
        }
        self.report['poses'].setdefault(clip, []).append(entry)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    agents = [k for k in args if k not in ('--full', '--installed')] or AGENTS
    assert agents and all(k in AGENTS for k in agents)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = Actor('ctm_sas', REFERENCE)
    paths = {k: installed_model(k) if '--installed' in args else EXPORT / (k + '.fbx') for k in agents}
    actors = [base] + [Actor(k, paths[k], base) for k in agents]
    for clip, frame, pose in sample_poses(full='--full' in args):
        for actor in actors:
            set_pose(actor.rig, pose)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        for actor in actors:
            actor.measure(clip, frame, pose, graph)
    REPORT.parent.mkdir(exist_ok=True, parents=True)
    REPORT.write_text(json.dumps({a.agent: a.report for a in actors}, indent=2), encoding='utf-8')
    for actor in actors:
        groups = actor.report['poses']
        rows = [dict(clip=clip, **row) for clip, entries in groups.items() for row in entries]
        print(actor.agent, len(groups), 'clips', len(rows), 'poses. Largest stretch:',
              max(rows, key=lambda x: x['maxEdgeIncreaseMm']), flush=True)
    print('Offline motion check complete:', REPORT)


if __name__ == '__main__':
    main()

