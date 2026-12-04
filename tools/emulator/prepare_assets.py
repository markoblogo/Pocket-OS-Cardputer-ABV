#!/usr/bin/env python3
"""Download pinned MIT geometry and Three.js assets; never firmware or keys."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile
from urllib.request import Request, urlopen

REV = '99e69e112c7a01adad03a2b63edadb4ef439b10d'
MODEL = f'https://raw.githubusercontent.com/m5stack/M5_Hardware/{REV}/Products/K132-Adv_Cardputer-Adv/Structures/Cardputer-Adv.stl'
THREE = 'https://registry.npmjs.org/three/-/three-0.181.2.tgz'

def fetch(url, expected):
    with urlopen(Request(url, headers={'User-Agent':'PocketOS-local-emulator'}), timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'Checksum mismatch: {url}')
    return data

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', type=Path, default=Path('build/emulator-probe'))
args = p.parse_args()
reference = args.output / 'hardware-reference'
reference.mkdir(parents=True, exist_ok=True)
(reference / 'Cardputer-Adv.stl').write_bytes(fetch(MODEL, '50c2b2a72694dd7461125489d99a2f863630bb0c224f86f98f95dda15ae45c00'))
(reference / 'LICENSE').write_bytes(fetch(f'https://raw.githubusercontent.com/m5stack/M5_Hardware/{REV}/LICENSE', '44611d917bece311f5c8eeffce83d8bf9e9ca3f815d262f694ff4a7996af50ea'))
(reference / 'source.json').write_text(json.dumps({'repository':'https://github.com/m5stack/M5_Hardware','commit':REV,'stl_url':MODEL}, indent=2))
archive = fetch(THREE, '492c32ad1815b8ff261d398e0641e97df1f85fbc78cbc0a2d77bcf45de6e5cb0')
vendor = args.output / 'three'
with tarfile.open(fileobj=io.BytesIO(archive)) as files:
    for name in ['build/three.module.js','build/three.core.js','examples/jsm/loaders/GLTFLoader.js','examples/jsm/controls/OrbitControls.js','examples/jsm/utils/BufferGeometryUtils.js','LICENSE']:
        target = vendor / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(files.extractfile('package/' + name).read())
(vendor / 'source.json').write_text(json.dumps({'version':'0.181.2','url':THREE,'sha256':hashlib.sha256(archive).hexdigest()}, indent=2))
print('Pinned geometry and browser assets ready; no install scripts executed.')
