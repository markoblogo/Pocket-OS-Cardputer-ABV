"""Install an existing private ADV runtime into this Mac's staged app only."""
import hashlib
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from package_assets import THREE

root = Path(__file__).resolve().parents[2]
build = root / 'build'
probe = build / 'emulator-probe'
media = os.environ.get('ABVX_LOCAL_EMULATOR') == 'media'
if media:
    build = Path(os.environ.get('ABVX_MEDIA_BUILD', build / 'emulator-media'))
contents = Path(sys.argv[1]) / 'Contents'
dest = contents / 'Resources/virtual-board'
firmware = dest / 'build'
if not any(line.startswith('POCKET_EMULATOR_MEDIA:') and line.endswith('=ON' if media else '=OFF') for line in (build/'CMakeCache.txt').read_text().splitlines()):
    raise SystemExit('Incorrect POCKET_EMULATOR_MEDIA profile for this snapshot')


def copy(src, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)


for file in ('run.py','bridge.py','device.js','viewer.html','viewer-screen.html','demo-games.json'):
    copy(root/'tools/emulator'/file, dest/'tools/emulator'/file)
for file in ('cardputer-adv.glb','M5STACK-LICENSE.txt','LICENSE_DEJAVU.txt'):
    copy(probe/'device'/file, firmware/'emulator-probe/device'/file)
for file in THREE:
    copy(probe/'three'/file, firmware/'emulator-probe/three'/file)
copy(probe/'velxio/esp32s3_rev0_rom.bin',firmware/'emulator-probe/velxio/esp32s3_rev0_rom.bin')
engine = contents/'MacOS/qemu-pocket'
local_engine = probe/'velxio/qemu-pocket-review-console'
if media:
    if not local_engine.is_file():
        local_engine = probe/'velxio/qemu-pocket-media'
    fat = probe/'fat-image-runtime'
    if not (fat/'pyfatfs/PyFat.py').is_file():
        raise SystemExit('Install requirements-media.txt into fat-image-runtime first')
    shutil.copytree(fat, dest/'fat-runtime', ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
elif not local_engine.is_file():
    local_engine = probe/'velxio/qemu-pocket'
copy(local_engine,engine)
engine.chmod(0o755)
for file in ('flasher_args.json','bootloader/bootloader.bin','partition_table/partition-table.bin','cardputer-abvx-minimal.bin'):
    copy(build/file,firmware/file)
if '0xe000' in json.loads((build/'flasher_args.json').read_text())['flash_files']:
    copy(build/'ota_data_initial.bin',firmware/'ota_data_initial.bin')
description=json.loads((build/'project_description.json').read_text())
settings=json.loads((build/'config/sdkconfig.json').read_text())
generator=Path(description['idf_path'])/'components/spiffs/spiffsgen.py'
with tempfile.TemporaryDirectory() as empty:
    cmd=[sys.executable,str(generator),'0x200000',empty,str(dest/'blank.bin')]
    for option in ('PAGE_SIZE','OBJ_NAME_LEN','META_LENGTH'):
        flag='meta-len' if option=='META_LENGTH' else option.lower().replace('_','-')
        cmd.extend(['--'+flag, str(settings['SPIFFS_'+option])])
    for option in ('USE_MAGIC','USE_MAGIC_LENGTH'):
        if settings.get('SPIFFS_'+option):
            cmd.append('--use-magic-len' if option=='USE_MAGIC_LENGTH' else '--use-magic')
    subprocess.run(cmd,check=True)
digest=hashlib.sha256((firmware/'cardputer-abvx-minimal.bin').read_bytes()).hexdigest()
(dest/'snapshot.json').write_text(json.dumps({'virtualSD':media,'version':description['project_version'],'sha256':digest}))
