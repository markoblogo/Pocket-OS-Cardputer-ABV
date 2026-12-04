#!/usr/bin/env python3
"""Run the current build in a fresh virtual board, plus local frame/key viewer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import tempfile
import signal

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--qemu', required=True, type=Path)
p.add_argument('--rom-dir', required=True, type=Path)
p.add_argument('--build', type=Path, default=Path('build'))
p.add_argument('--output', type=Path)
p.add_argument('--voice-image', type=Path, help='Synthetic empty SPIFFS image, exactly 2 MiB')
p.add_argument('--gdb-port', type=int, default=0)
p.add_argument('--port', type=int, default=17865)
args = p.parse_args()
build = args.build.resolve()
if args.output:
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
else:
    output = Path(tempfile.mkdtemp(prefix='pocket-os-emulator-', dir='/tmp'))
config = json.loads((build / 'flasher_args.json').read_text())
if config['flash_settings']['flash_size'] != '8MB':
    p.error('This board profile requires an 8 MB build')
image = bytearray(b'\xff' * (8 * 1024 * 1024))
regions = []
inputs = {}
for offset, filename in config['flash_files'].items():
    payload = (build / filename).read_bytes()
    start = int(offset, 0)
    end = start + len(payload)
    if start < 0 or end > len(image) or any(start < b and end > a for a, b in regions):
        p.error('Overlapping or invalid flash layout')
    image[start:end] = payload
    inputs[filename] = hashlib.sha256(payload).hexdigest()
    regions.append((start, end))
partition_bytes = (build / 'partition_table/partition-table.bin').read_bytes()
voice_layout = None
for at in range(0, len(partition_bytes) - 31, 32):
    if partition_bytes[at:at+2] != b'\xaa\x50':
        continue
    _, kind, subtype, offset, length, label, _ = struct.unpack_from('<HBBII16sI', partition_bytes, at)
    if label.rstrip(b'\0') == b'voice':
        voice_layout = (kind, subtype, offset, length)
if voice_layout != (1, 0x82, 0x410000, 0x200000):
    p.error('Unexpected Voice partition layout; refusing synthetic initialization')
if args.voice_image is None:
    description = json.loads((build / 'project_description.json').read_text())
    generator = Path(description['idf_path']) / 'components/spiffs/spiffsgen.py'
    if not generator.is_file():
        p.error('Provide --voice-image, or restore the ESP-IDF used by this build')
    settings = json.loads((build / 'config/sdkconfig.json').read_text())
    empty = output / 'empty-voice'
    empty.mkdir()
    args.voice_image = output / 'voice-empty.bin'
    spiffs = [sys.executable, str(generator), '0x200000', str(empty), str(args.voice_image),
              '--page-size', str(settings['SPIFFS_PAGE_SIZE']),
              '--obj-name-len', str(settings['SPIFFS_OBJ_NAME_LEN']),
              '--meta-len', str(settings['SPIFFS_META_LENGTH'])]
    if settings.get('SPIFFS_USE_MAGIC'): spiffs.append('--use-magic')
    if settings.get('SPIFFS_USE_MAGIC_LENGTH'): spiffs.append('--use-magic-len')
    subprocess.run(spiffs, check=True)
if args.voice_image:
    payload = args.voice_image.read_bytes()
    if len(payload) != 0x200000:
        p.error('Synthetic Voice image must be exactly 2 MiB')
    image[0x410000:0x610000] = payload
    inputs['synthetic-empty-voice'] = hashlib.sha256(payload).hexdigest()
flash = output / 'flash.bin'
flash.write_bytes(image)
(output / 'manifest.json').write_text(json.dumps({'firmware_inputs': inputs, 'source': 'emulated-st7789', 'audio': 'NOT_CAPTURED', 'sd': 'NOT_EMULATED'}, indent=2) + '\n')
env = os.environ.copy()
env.pop('POCKET_SPI_SELFTEST', None)
env.pop('POCKET_INPUT_SELFTEST', None)
env['POCKET_EMULATOR_DIR'] = str(output)
command = [str(args.qemu.resolve()), '-L', str(args.rom_dir.resolve()), '-machine', 'esp32s3-picsimlab', '-accel', 'tcg,thread=multi',
           '-drive', f'file={flash},if=mtd,format=raw', '-snapshot', '-display', 'none',
           '-serial', f'file:{output}/serial.log', '-monitor', 'none',
           '-qmp', f'unix:{output}/qmp.sock,server=on,wait=off']
if args.gdb_port:
    command += ['-gdb', f'tcp:127.0.0.1:{args.gdb_port}']
children = []
def stop_owned_children(signum, frame):
    raise KeyboardInterrupt
signal.signal(signal.SIGTERM, stop_owned_children)
try:
    with (output / 'qemu.log').open('w') as log:
        children.append(subprocess.Popen(command, env=env, stdout=log, stderr=log))
        children.append(subprocess.Popen([sys.executable, str(Path(__file__).with_name('bridge.py')), '--directory', str(output), '--port', str(args.port)]))
        print(f'Viewer: http://127.0.0.1:{args.port}/\nRun directory: {output}\nCtrl-C stops this virtual board.', flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(.25)
        raise SystemExit('Emulator or bridge stopped: ' + str([child.poll() for child in children]) + '; inspect qemu.log')
except KeyboardInterrupt:
    pass
finally:
    for child in children:
        if child.poll() is None:
            child.terminate()
    for child in children:
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
