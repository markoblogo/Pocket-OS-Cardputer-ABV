#!/usr/bin/env python3
"""Run the patched QEMU's physical peripheral self-tests."""
import argparse
import os
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--suite', choices=['spi','input'], default='spi')
p.add_argument('--qemu', required=True)
p.add_argument('--rom-dir', required=True)
p.add_argument('--flash', required=True, help='Disposable virtual flash image, never a device')
args = p.parse_args()
if args.flash.startswith('/dev/'):
    p.error('Only virtual image files are accepted')
env = os.environ.copy()
env.pop('POCKET_EMULATOR_DIR', None)
env.pop('POCKET_SPI_SELFTEST', None)
env.pop('POCKET_INPUT_SELFTEST', None)
env['POCKET_SPI_SELFTEST' if args.suite == 'spi' else 'POCKET_INPUT_SELFTEST'] = '1'
cmd = [args.qemu, '-L', args.rom_dir, '-machine', 'esp32s3-picsimlab',
       '-drive', f'file={args.flash},if=mtd,format=raw', '-snapshot',
       '-display', 'none', '-serial', 'null', '-monitor', 'none', '-S']
r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
output = r.stdout.decode(errors='replace')
expected = 'SPI2_SPI3_COMPLETION_MASK_W1C_PASS' if args.suite == 'spi' else 'KEYBOARD_56_GPIO_GO_PASS'
if r.returncode or expected not in output:
    raise SystemExit(output)
print(expected)
