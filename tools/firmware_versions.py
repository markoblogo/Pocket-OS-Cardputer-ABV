"""Private, content-addressed pairs for the Cardputer ADV."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

APP = 'cardputer-abvx-minimal.bin'
TABLE = 'partition_table/partition-table.bin'
LAYOUT = 'd56e2fcec1247c675ae3b24ffaef0717297f3b4c411657ca111ee0fa25b3327c'
OTA_LAYOUT = '3aecf36134dfd4d73db31803b1bea38e13584ce4c60d7b2bee877d7a218a9658'
FILES = {'0x0':'bootloader/bootloader.bin', '0x8000':TABLE, '0x10000':APP}
OTA_FILES = {**FILES, '0xe000':'ota_data_initial.bin'}
HOME = Path.home() / 'Library/Application Support/ABVx Companion/Firmware'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(build, dest, media):
    profile = 'ON' if media else 'OFF'
    cache = (build/'CMakeCache.txt').read_text()
    desc = json.loads((build/'project_description.json').read_text())
    config = json.loads((build/'flasher_args.json').read_text())
    version = desc['project_version']
    expected = 'EMU-OTA1-' if media else 'ADV-OTA1-'
    if (not version.startswith(expected) or not re.search(r'^POCKET_EMULATOR_MEDIA:[^=]+='+profile+'$', cache, re.M)
            or desc['target'] != 'esp32s3' or config['flash_files'] != OTA_FILES
            or digest(build/TABLE) != OTA_LAYOUT or not 0 < (build/APP).stat().st_size <= 0x200000
            or (build/APP).read_bytes()[48:80].split(b'\0')[0] != version.encode()
            or (build/'ota_data_initial.bin').read_bytes() != b'\xff'*8192):
        raise ValueError('Unexpected ADV firmware profile or partition layout')
    files = {}
    for name in [*OTA_FILES.values(), 'flasher_args.json']:
        (dest/name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(build/name, dest/name)
        files[name] = digest(dest/name)
    return version[4:], files


def prepare_ota_config(src):
    # Only change the isolated build copy. Preserve the legacy USB profile.
    cfg = src/'sdkconfig'
    settings = {'PARTITION_TABLE_CUSTOM_FILENAME':'"partitions_ota.csv"',
                'BOOTLOADER_APP_ROLLBACK_ENABLE':'y','ESP_HTTPS_SERVER_ENABLE':'y'}
    lines = (cfg if cfg.exists() else src/'sdkconfig.defaults').read_text().splitlines()
    lines = [line for line in lines if not any(
        line.startswith('CONFIG_'+k+'=') or line == '# CONFIG_'+k+' is not set'
        for k in settings)]
    lines.extend('CONFIG_'+k+'='+v for k,v in settings.items())
    cfg.write_text('\n'.join(lines)+'\n')


def build_pair(root, home):
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(prefix='pocket-build-',dir='/tmp') as tmp, \
         tempfile.TemporaryDirectory(dir=home) as staging:
        src, stage = Path(tmp), Path(staging)
        for folder in ('components','main'):
            shutil.copytree(root/folder, src/folder, ignore=shutil.ignore_patterns('.git','__pycache__','.DS_Store'))
        for name in ('CMakeLists.txt','partitions.csv','partitions_ota.csv','sdkconfig.defaults','sdkconfig'):
            if (root/name).is_file():
                shutil.copyfile(root/name, src/name)
        prepare_ota_config(src)
        source = hashlib.sha256()
        for f in sorted(src.rglob('*')):
            if f.is_file():
                source.update(str(f.relative_to(src)).encode()+b'\0'+digest(f).encode())
        meta = {'ota':True, 'source':source.hexdigest(), 'created':int(time.time())}
        for target in ('adv','media'):
            print('Building', target, flush=True)
            out = src/target
            subprocess.run(['idf.py','-B',str(out),'-DPOCKET_WIRELESS=ON','-DPOCKET_USTM=ON','-DPOCKET_EMULATOR_MEDIA='+('ON' if target=='media' else 'OFF'),'build'],cwd=src,check=True)
            version, meta[target] = capture(out,stage/target,target=='media')
            if version != meta.setdefault('version',version):
                raise ValueError('Version mismatch')
        if meta['adv'][APP] == meta['media'][APP]:
            raise ValueError('Missing emulator adapter')
        manifest = stage/'pair.json'
        manifest.write_text(json.dumps(meta,sort_keys=True))
        key = digest(manifest)
        stage.rename(home/key)
        print('Ready to test:',version,key[:10],flush=True)


def pair(key, verify=True):
    if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key):
        raise ValueError('Select a local firmware pair')
    folder = HOME/key
    manifest = folder/'pair.json'
    if folder.is_symlink() or not manifest.is_file() or digest(manifest)!=key:
        raise ValueError('Firmware record missing or changed')
    meta = json.loads(manifest.read_text())
    if meta['adv'][APP] == meta['media'][APP]:
        raise ValueError('Invalid firmware pair')
    if verify:
        ota = meta.get('ota') is True
        files = OTA_FILES if ota else FILES
        for target in ('adv','media'):
            for name in [*files.values(),'flasher_args.json']:
                file = folder/target/name
                if (not file.is_file() or file.resolve()!=folder.resolve()/target/name or digest(file)!=meta[target][name]
                        or (name==TABLE and digest(file)!=(OTA_LAYOUT if ota else LAYOUT))):
                    raise ValueError('Firmware changed. Build a fresh pair.')
            if ota:
                image = (folder/target/APP).read_bytes()
                prefix = b'ADV-OTA1-' if target == 'adv' else b'EMU-OTA1-'
                if len(image)>0x200000 or not image[48:80].startswith(prefix):
                    raise ValueError('Wrong OTA target or image too large')
    return meta


def tested(key):
    receipt = HOME/key/'tested'
    return receipt.is_file() and receipt.read_text()==key


def versions():
    rows = []
    for path in HOME.iterdir() if HOME.is_dir() else []:
        try:
            meta = pair(path.name,verify=False)
            rows.append(dict(id=path.name, ota=meta.get('ota') is True, version=meta['version'], created=meta['created'],
                             adv=meta['adv'][APP], media=meta['media'][APP], tested=tested(path.name)))
        except (OSError,ValueError,TypeError,KeyError):
            continue
    return sorted(rows, key=lambda x:x['created'],reverse=True)


def accept(key, directory):
    meta = pair(key)
    manifest = json.loads((directory/'manifest.json').read_text())
    state = json.loads((directory/'state.json').read_text())
    if (manifest['firmware_inputs'].get(APP)!=meta['media'][APP] or state.get('frames',0)<2
            or not state.get('key_events') or not (directory/'frame.ppm').is_file()):
        raise ValueError('Run the selected build and try a key before accepting')
    (HOME/key/'tested').write_text(key)


def require_tested(key):
    meta = pair(key)
    if not tested(key):
        raise ValueError('Test this version in Emulator first')
    return meta


def flash(key, port):
    import abvx_companion as core
    import voice_companion
    import esptool
    with core.storage_lock():
        update(key, port, esptool, voice_companion.offload)


def update(key, port, tool, offload):
    meta = require_tested(key)
    if meta.get('ota'):
        raise ValueError('Use Wi-Fi Update after the one-time USB partition migration')
    if not re.fullmatch(r'/dev/cu\.usb(?:modem|serial)[A-Za-z0-9_.-]*',port):
        raise ValueError('Invalid USB port')
    backup = Path(os.environ.get('ABVX_BACKUP_ROOT',Path.home()/'ABVxCompanionBackup')).expanduser()
    common = ['--chip','esp32s3','--port',port]
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work)/APP
        shutil.copyfile(HOME/key/'adv'/APP,binary)
        if digest(binary)!=meta['adv'][APP] or not 0<binary.stat().st_size<=4194304:
            raise ValueError('Invalid ADV image')
        table = Path(work)/'layout.bin'
        print('Checking Voice backup via Transfer Wi-Fi…',flush=True)
        device_id = offload(backup/'Voice')['device_id']
        # Keep the same serial connection for identity, layout and write.
        esp = tool.detect_chip(port)
        try:
            if esp.CHIP_NAME!='ESP32-S3' or bytes(esp.read_mac()).hex()!=device_id:
                raise ValueError('USB and Transfer device mismatch. Nothing written. Reset Cardputer.')
            tool.main(common+['--no-stub','--after','no_reset','read_flash',
                              '0x8000','0xc00',str(table)],esp=esp)
            if digest(table)!=LAYOUT:
                raise ValueError('Partition layout mismatch. Nothing written. Reset Cardputer.')
            print('Updating ADV app only',meta['version'],key[:10],flush=True)
            tool.main(common+['--baud','460800','write_flash','0x10000',str(binary)],esp=esp)
        finally:
            esp._port.close()


if __name__ == '__main__':
    if len(sys.argv)==1:
        build_pair(Path.cwd(), HOME)
    elif len(sys.argv)==4 and sys.argv[1]=='flash':
        flash(sys.argv[2],sys.argv[3])
    else:
        raise SystemExit('Invalid firmware operation')
