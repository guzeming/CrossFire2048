"""Build alternative uniform palettes and team portraits in Blender.

Run after build.py, using blender -b --factory-startup -P GTools/Agents/team_art.py.
The source palettes and .blend files are read-only inputs.
"""
from pathlib import Path
from math import radians
import sys
import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'ArtSource/Reef/Operators'
OUT = ROOT / 'Teams'
NATIVE = {'A1': 'CT', 'A2': 'CT', 'A4': 'T', 'A6': 'T', 'A8': 'CT'}

# Explicit clothing, footwear and accessory swatches. Do not hue-shift the entire
# texture because the same sheet includes skin, makeup, eyes and hair.
UNIFORMS = {
    'A1': {
        '2850e6':'e92a36', '2044cd':'d52430', '112582':'72152d',
        '41dae8':'ff973c', '077694':'bf3614', '008ab3':'e55319',
        '17b7d3':'fa6723', '62dfea':'ffae56', 'bafffc':'ffe2a7',
        '4eb5ce':'f08046', '2852d0':'d92333', '6c99f6':'fd815c',
        '192346':'4a1927', '375bbd':'b1323a', 'b6d7fa':'fcd2bc',
    },
    'A2': {
        '6fe6ce':'ff593f', 'd2f448':'ffbe39', '077694':'ac1727',
        '7edacb':'fa4834', 'b7fff0':'ffd493', '4ca7a4':'de3329',
        'c3f334':'fbaa26', '8ee9d5':'ff7442', '0099fc':'ff4627',
        '66ffff':'ffbf43', '383767':'632539', '4a497e':'953546',
    },
    'A4': {
        'ed2539':'176cea', '980f28':'162c7c', 'df182d':'1452cb',
        '671b2a':'082a63', '211421':'111637', 'da203d':'1d78fc',
        '6e1222':'10408d', 'f9b557':'66e4fe', '986334':'288eb5',
    },
    'A6': {
        'ea3687':'18cdf0', '211730':'101e3c', '361d4d':'16347e',
        '281437':'0f285d', '241431':'0c214c', '2e2043':'153371',
        '855383':'3e8bdb', '311836':'0e204f', 'f82989':'00d1ea',
        '321a46':'142d69', '422453':'1e4b99', '6c1d58':'1468be',
        'b51c66':'019ad0', 'ff699b':'5ce9f8', 'ab1e69':'067fbf',
        'fda6df':'bbf6ff', '9d4581':'206dae', '181222':'0a1527',
        '514564':'336c9b', '1e182f':'102754', '32263e':'1a3151',
        '71386a':'1868b2',
    },
    'A8': {
        '282749':'452034', '243473':'892137', '1f203b':'39162c',
        '077694':'c62d26', 'ece5eb':'ffded0', 'b0b4d4':'d78073',
        '19cfc7':'f44a1a', '1b43b2':'cc172f', '4b7ed8':'f85235',
        '3b4275':'862734', '159ea8':'df361a', '41dae8':'ff8829',
        'd9d5e3':'e9aa97', '1b3476':'a31327', 'c8c3d6':'eb998b',
        '12b5bb':'ff4a27', '79f1eb':'ffa445', 'f1eff7':'fff0de',
        'bcbccd':'dfa78d', '273966':'741830', 'edefff':'ffeade',
        '2a69bc':'e4432e', '00e3e4':'ff8224', '124156':'791f2a',
    },
}


def palette(agent):
    source = bpy.data.images.load(str(ROOT / (agent + '_Palette.png')))
    source.colorspace_settings.name = 'Non-Color'
    w, h = source.size
    assert w == h == 512
    samples = np.empty(w*h*4, dtype=np.float32)
    source.pixels.foreach_get(samples)
    source_rgb = np.rint(samples.reshape(h,w,4)[16::32,16::32,:3] * 255).astype(np.uint8)
    rgb = source_rgb.copy()
    for original, alt in UNIFORMS[agent].items():
        match = (source_rgb == list(bytes.fromhex(original))).all(axis=2)
        assert match.any(), (agent, original)
        rgb[match] = list(bytes.fromhex(alt))
    target = bpy.data.images.new(agent+'_Alt', w, h, alpha=False, float_buffer=True)
    target.colorspace_settings.name = 'Linear Rec.709'
    linear = rgb.astype(np.float32) / 255
    linear = np.where(linear <= .04045, linear/12.92, ((linear+.055)/1.055)**2.4)
    pixels = np.ones((h,w,4), dtype=np.float32)
    pixels[:,:,:3] = np.repeat(np.repeat(linear,32,0),32,1)
    target.pixels.foreach_set(pixels.reshape(-1))
    target.update()
    path = OUT / (agent + '_Alt.png')
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.dither_intensity = 0
    target.save_render(filepath=str(path), scene=scene)
    check = bpy.data.images.load(str(path))
    check.colorspace_settings.name = 'Non-Color'
    check.pixels.foreach_get(samples)
    readback = np.rint(samples.reshape(h,w,4)[16::32,16::32,:3] * 255).astype(np.uint8)
    assert np.array_equal(readback,rgb), agent
    print(f'{agent} verified {len(UNIFORMS[agent])} team swatches')


def linear(value):
    rgb = np.asarray(list(bytes.fromhex(value)), dtype=np.float32)/255
    return tuple(np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)) + (1.,)


def recolor(agent):
    count = 0
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        values = np.array(m.diffuse_color[:3])
        rgb = np.where(values <= .0031308, values*12.92, values**(1/2.4)*1.055-.055)
        key = bytes(np.rint(rgb*255).astype(np.uint8)).hex()
        if key not in UNIFORMS[agent]:
            continue
        color = linear(UNIFORMS[agent][key])
        m.diffuse_color = color
        shader = m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = color
        if shader.inputs['Emission Strength'].default_value > 0:
            shader.inputs['Emission Color'].default_value = color
        count += 1
    assert count, agent


def portraits(agent):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/(agent+'.blend')),load_ui=False)
    scene = bpy.context.scene
    for collection in bpy.data.collections:
        if 'Companion' in collection.name:
            collection.hide_render = True
    for obj in scene.objects:
        if obj.name == 'Ground':
            obj.hide_render = True
    scene.render.resolution_x = scene.render.resolution_y = 384
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.samples = 14
    rig = next(o for o in scene.objects if o.type == 'ARMATURE')
    yaw, shift, z, extent = {
        'A1': (26, .005, 1.782, .536),
        'A2': (-23, 0, 1.792, .513),
        'A4': (24, -.042, 1.785, .596),
        'A6': (-24, -.009, 1.769, .505),
        'A8': (15, .002, 1.764, .490),
    }[agent]
    rig.parent.rotation_euler.z = radians(yaw)
    cam = scene.camera
    cam.data.ortho_scale = extent
    cam.location = (shift,-8,z+.16)
    cam.rotation_euler = (Vector((shift,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()

    # Keep environmental lighting on the model while replacing the camera background.
    tree = scene.world.node_tree
    base = tree.nodes.get('Background')
    output = tree.nodes.get('World Output')
    camera_bg = tree.nodes.new('ShaderNodeBackground')
    rays = tree.nodes.new('ShaderNodeLightPath')
    blend = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(rays.outputs['Is Camera Ray'],blend.inputs[0])
    tree.links.new(base.outputs[0],blend.inputs[1])
    tree.links.new(camera_bg.outputs[0],blend.inputs[2])
    tree.links.new(blend.outputs[0],output.inputs['Surface'])
    for team in [NATIVE[agent], 'T' if NATIVE[agent]=='CT' else 'CT']:
        if team != NATIVE[agent]:
            recolor(agent)
        camera_bg.inputs['Color'].default_value = linear('192d42' if team=='CT' else '42202a')
        scene.render.filepath = str(OUT/(agent+'_'+team+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if '--portraits-only' not in sys.argv:
        for agent in NATIVE:
            palette(agent)
    if '--palette-only' not in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for typ in ('OPTIX','CUDA','HIP','METAL'):
            try:
                devices = prefs.get_devices_for_type(typ)
                if any(d.type == typ for d in devices):
                    prefs.compute_device_type = typ
                    for d in devices:
                        d.use = (d.type == typ)
                    break
            except (ValueError,TypeError):
                pass
        for agent in NATIVE:
            portraits(agent)

