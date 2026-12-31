#!/usr/bin/env python3
"""Package the 3D assets with licenses; exclude engines, ROMs and source photos."""
import argparse
import hashlib
import re
from pathlib import Path
import zipfile

DEVICE = ['cardputer-adv.blend', 'cardputer-adv.glb', 'model.json',
          'M5STACK-LICENSE.txt', 'LICENSE_DEJAVU.txt']
THREE = ['build/three.module.js', 'build/three.core.js', 'examples/jsm/loaders/GLTFLoader.js',
         'examples/jsm/controls/OrbitControls.js', 'examples/jsm/utils/BufferGeometryUtils.js',
         'LICENSE', 'source.json']

def portable_blend(data):
    # Rewrite only known NUL-terminated fields, preserving all block offsets.
    if not data.startswith(b'BLENDER'):
        raise ValueError('Expected an uncompressed Blender file')
    def substitute(match):
        value = b'//stamp-markings.png' if match[0].endswith(b'.png') else b'//'
        return value.ljust(len(match[0]), b'\0')
    data = re.sub(rb'/Volumes/[^\0]+/hardware-reference/stamp-markings\.png(?=\0)|/Users/[^/\0]+(?=\0)',
                  substitute, data)
    if b'/Users/' in data or b'/Volumes/' in data:
        raise ValueError('Review remaining local paths in Blender asset')
    return data

def package(source, output, version):
    if not version or any(c not in '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-' for c in version):
        raise ValueError('Invalid version')
    members = [(source/'device'/name, 'device/'+name) for name in DEVICE]
    members += [(source/'three'/name, 'three/'+name) for name in THREE]
    texture = source/'hardware-reference/stamp-markings.png'
    if texture.exists():
        members.append((texture, 'device/stamp-markings.png'))
    for path, _ in members:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Invalid asset member: {path.name}')
    output.mkdir(parents=True, exist_ok=True)
    archive = output/f'Pocket-OS-Emulator-{version}-assets.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        for path, name in sorted(members, key=lambda x:x[1]):
            info=zipfile.ZipInfo(name, date_time=(2026,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            data = path.read_bytes()
            bundle.writestr(info, portable_blend(data) if name.endswith(".blend") else data)
        info=zipfile.ZipInfo('START-HERE.txt', date_time=(2026,1,1,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
        bundle.writestr(info, 'Extract into build/emulator-probe/ in the matching Pocket OS checkout.\nRead docs/EMULATOR.md and docs/FRAMEWRIGHT.md.\nQEMU, its ROM and original owner photographs are not included.\nThe static Blender asset is geometry; live screen/key animation comes from the firmware viewer.\nM5Stack geometry and Three.js: MIT. Font: included LICENSE_DEJAVU.\n')
    return archive

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path('build/emulator-probe'))
    p.add_argument('--output', type=Path, default=Path('build/release-rc8'))
    p.add_argument('--version', default='0.3.0-rc8')
    args=p.parse_args();archive=package(args.source,args.output,args.version)
    print(archive, hashlib.sha256(archive.read_bytes()).hexdigest())
