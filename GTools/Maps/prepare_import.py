"""Stage Dust II and preserve source texture resolution for Unity import."""
import argparse
import re
import json
import shutil
from pathlib import Path
from urllib.parse import unquote
from PIL import Image, ImageOps

project = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--map', default='Inferno')
args = parser.parse_args()
source = project / 'ArtSource/CS2Imports' / args.map
stage = project / '.build-check' / (args.map.lower() + '-import')
art = stage / 'Assets/Art/Maps' / args.map
for folder in ['Models','Textures','Materials','Prefabs','Shaders']:
    (art / folder).mkdir(parents=True, exist_ok=True)
(stage/'Assets/Editor').mkdir(parents=True, exist_ok=True)
(stage/'Assets/Scenes').mkdir(parents=True, exist_ok=True)
shutil.copytree(project/'ProjectSettings', stage/'ProjectSettings', dirs_exist_ok=True)
shutil.copytree(project/'Assets/Settings', stage/'Assets/Settings', dirs_exist_ok=True)
for p in (project/'Assets').glob('*GlobalSettings*'): shutil.copy2(p,stage/'Assets'/p.name)
(stage/'Packages').mkdir(exist_ok=True)
(stage/'Packages/manifest.json').write_text(json.dumps({'dependencies': {
    'com.unity.render-pipelines.universal': '14.0.11',
    'com.unity.modules.physics':'1.0.0',
    'com.unity.modules.audio':'1.0.0',
    'com.unity.modules.imgui':'1.0.0',
    'com.unity.modules.imageconversion':'1.0.0',
    'com.unity.modules.jsonserialize':'1.0.0'
}},indent=2))
manifest = json.loads((source/'UnityExport/source_manifest.json').read_text(encoding='utf-8'))
result = {k:manifest[k] for k in ['meshCount','triangleCount','hiddenToolMeshes','chunks','boundsBlender','nonCollidableMeshes']}
result['materials'], result['textures'], result['disabledInstances'] = [], [], []
# The world export includes inactive 2v2 props; standard 5v5 must retain the source disabled state.
entities = source / 'entities.txt'
if entities.exists():
    for block in re.split(r'====\d+====', entities.read_text(encoding='utf-8')):
        def value(key):
            match = re.search(r'^'+key+r'\s+(.+)', block, re.M)
            return match[1] if match else ''
        if value('startdisabled') != 'true' or value('classname') != '"prop_dynamic"':
            continue
        model = re.search(r'"([^"]+)"', value('model'))
        if not model: continue
        xyz = json.loads(value('origin'))
        result['disabledInstances'].append({'prefix':Path(model[1]).stem + '.',
            'position':dict(zip(('x','y','z'),(-xyz[1]*.0254,xyz[2]*.0254,xyz[0]*.0254))),
            'reason':value('targetname')})

texture_roles = {}
def texture(info, role):
    if not info: return ''
    name = unquote(manifest['images'][manifest['textures'][info['index']]['source']]['uri'])
    texture_roles[name] = role
    return name
def packed(info):
    orm = texture(info, 'linear')
    if not orm: return ''
    destination = 'MS_' + orm
    if not (art/'Textures'/destination).exists():
        with Image.open(source/orm) as raw:
            r,g,b,a = raw.convert('RGBA').split()
            Image.merge('RGBA', (b,r,Image.new('L',raw.size),ImageOps.invert(g))).save(art/'Textures'/destination)
    texture_roles[destination] = 'linear'
    return destination
for m in manifest['materials']:
    if '/tools/' in m.get('extras',{}).get('vmat',{}).get('Name',''): continue
    pbr = m.get('pbrMetallicRoughness',{})
    vmat = m.get('extras',{}).get('vmat',{})
    flags = vmat.get('IntParams',{})
    shader = vmat.get('ShaderName','')
    overlay = shader == 'csgo_static_overlay.vfx'
    blend = flags.get('F_BLEND_MODE', 0) if overlay else 0
    alpha = 'MASK' if blend == 2 else 'BLEND' if blend > 0 else m.get('alphaMode','OPAQUE')
    factor = pbr.get('baseColorFactor',[1,1,1,1])[:]
    if shader == 'csgo_black_unlit.vfx': factor = [0,0,0,1]
    if shader in ('csgo_glass.vfx','csgo_water_fancy.vfx') and not pbr.get('baseColorTexture'):
        factor[3] = .18; alpha = 'BLEND'

    result['materials'].append({
        'name':m['name'], 'color':texture(pbr.get('baseColorTexture'),'color'),
        'normal':texture(m.get('normalTexture'),'normal'),
        'metalSmoothness':packed(pbr.get('metallicRoughnessTexture')),
        'emission':texture(m.get('emissiveTexture'),'color'),
        'factor':factor, 'shader':shader, 'blendMode':blend,
        'vertexTint':flags.get('F_PAINT_VERTEX_COLORS',0) == 1,
        'noShadows':overlay or flags.get('F_DO_NOT_CAST_SHADOWS',0) == 1,
        'lit':flags.get('F_LIT',0) == 1,
        'metallic':pbr.get('metallicFactor',1), 'roughness':pbr.get('roughnessFactor',1),
        'normalScale':m.get('normalTexture',{}).get('scale',1),
        'alphaMode':alpha, 'cutoff':m.get('alphaCutoff',0.5),
        'doubleSided':m.get('doubleSided',False),
        'sourceMaterial':m.get('extras',{}).get('vmat',{}).get('Name','')})
for name, role in texture_roles.items():
    if (source/name).exists(): shutil.copy2(source/name,art/'Textures'/name)
    with Image.open(art/'Textures'/name) as im:
        width,height=im.size
        if any(m['color'] == name and m['alphaMode'] in ('MASK', 'BLEND') for m in result['materials']) and 'A' not in im.getbands():
            raise ValueError(f'Missing source alpha channel: {name}; run GTools/DustII/restore_alpha.py before importing.')
    result['textures'].append({'name':name,'role':role,'width':width,'height':height})
for chunk in manifest['chunks']: shutil.copy2(source/'UnityExport'/chunk['file'],art/'Models'/chunk['file'])
(art/'import_manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

shutil.copy2(project/'GTools/Maps/BuildImportedMap.cs',stage/'Assets/Editor/BuildImportedMap.cs')
print(json.dumps({'stage':str(stage),'meshes':result['meshCount'],'materials':len(result['materials']),'textures':len(result['textures'])}))

shutil.copy2(project/'GTools/Maps/Source2Overlay.shader',art/'Shaders/Source2Overlay.shader')
