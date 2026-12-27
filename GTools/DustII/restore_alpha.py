"""Restore the VTEX alpha channel lost by the Source 2 glTF texture adaptation.

Keep exported RGB pixels, UVs and texture dimensions unchanged. Run before
prepare_import.py when rebuilding the map from the original local game files.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import unquote

from PIL import Image


def main():
    project = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=project / 'ArtSource/CS2Imports/DustII')
    parser.add_argument('--archive', type=Path, required=True, help='CS2 csgo/pak01_dir.vpk containing the map textures')
    parser.add_argument('--exporter', type=Path, required=True, help='Source2Viewer-CLI.exe')
    parser.add_argument('--output', type=Path, default=project / '.build-check/dustii-alpha')
    parser.add_argument('--gltf', default='de_dust2.gltf')
    parser.add_argument('--publish', action='store_true', help='Also update existing Unity texture pixels, preserving .meta files')
    args = parser.parse_args()
    source = json.loads((args.source / args.gltf).read_text(encoding='utf-8'))
    textures = {}
    for material in source['materials']:
        vmat = material.get('extras', {}).get('vmat', {})
        overlay_alpha = vmat.get('ShaderName') == 'csgo_static_overlay.vfx' and vmat.get('IntParams', {}).get('F_BLEND_MODE', 0) in (1, 2)
        if material.get('alphaMode') not in ('MASK', 'BLEND') and not overlay_alpha:
            continue
        vmat = material.get('extras', {}).get('vmat', {})
        info = material.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if not info:  # Glass tint can be a constant rather than an albedo texture.
            continue
        filename = unquote(source['images'][source['textures'][info['index']]['source']]['uri'])
        inputs = vmat.get('TextureParams', {})
        texture = next((value for value in inputs.values() if Path(value).stem == Path(filename).stem), None)
        texture = texture or inputs.get('g_tColor') or inputs.get('g_tColor1')
        if not texture:
            raise ValueError(f"Missing source color texture: {material['name']}")
        textures[filename] = texture + '_c'

    args.output.mkdir(parents=True, exist_ok=True)
    # A missing resource must not silently reuse an older successful decode.
    raw = Path(tempfile.mkdtemp(prefix='decoded-', dir=args.output))
    with (args.output / 'decode.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(args.exporter), '-i', str(args.archive), '-f', ','.join(sorted(set(textures.values()))),
                        '-o', str(raw), '-d', '--texture_decode_flags', 'none', '--threads', '4'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)

    prepared = []
    for filename, resource in sorted(textures.items()):
        decoded = raw / (resource.removesuffix('.vtex_c') + '.png')
        if args.publish and not (project / 'Assets/Art/Maps' / args.source.name / 'Textures' / filename).is_file():
            raise FileNotFoundError(filename)
        with Image.open(decoded) as original, Image.open(args.source / filename) as exported:
            if original.size != exported.size or original.mode != 'RGBA':
                raise ValueError(f'Source alpha or dimensions mismatch: {filename}')
            alpha = original.getchannel('A')
            image = exported.convert('RGB').convert('RGBA')
            image.putalpha(alpha)
            prepared.append((filename, image, alpha.getextrema()))

    # Validate every input before publishing any pixels.
    report = []
    for filename, image, limits in prepared:
        image.save(args.source / filename)
        if args.publish:
            target = project / 'Assets/Art/Maps' / args.source.name / 'Textures' / filename
            image.save(target)
        report.append({'texture': filename, 'size': image.size, 'alphaRange': limits})
    (args.output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'MAP_ALPHA_RESTORE_PASS textures={len(report)}')


if __name__ == '__main__':
    main()
