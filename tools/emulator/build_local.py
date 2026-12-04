#!/usr/bin/env python3
"""Apply pinned source patches and build the local headless QEMU (no downloads).

Requires the owner's verified source archive and existing Meson/pkgconf/Ninja,
GLib and libgcrypt. No global installation or macOS security change is made.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

SHA = '2ed11c89094bed93059c48981fd23e6a158274fc514e261a980004387d4140e8'
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--archive', required=True, type=Path)
p.add_argument('--environment', required=True, type=Path, help='Existing Python environment containing Meson and pkgconf')
p.add_argument('--output', type=Path, default=Path('build/emulator-probe/qemu-local'))
p.add_argument('--jobs', type=int, default=4)
args = p.parse_args()
if hashlib.sha256(args.archive.read_bytes()).hexdigest() != SHA:
    p.error('Source archive does not match the pinned revision')
if not 1 <= args.jobs <= 16:
    p.error('Use 1–16 build jobs')
output = args.output.resolve()
output.mkdir(parents=True, exist_ok=True)
source = output / 'velxio-qemu-98580369'
if not source.exists():
    with tarfile.open(args.archive) as archive:
        members = archive.getmembers()
        if not hasattr(tarfile, 'data_filter'):
            p.error('Use Python 3.12+ for safe extraction of source symlinks')
        archive.extractall(output, filter='data')
local = Path(__file__).resolve().parent
for patch in sorted((local / 'patches').glob('*.patch')):
    content = patch.read_bytes()
    dry = subprocess.run(['patch', '-p1', '--forward', '--dry-run'], cwd=source, input=content, capture_output=True)
    if dry.returncode == 0:
        subprocess.run(['patch', '-p1', '--forward'], cwd=source, input=content, check=True)
    else:
        applied = subprocess.run(['patch', '-p1', '--reverse', '--dry-run'], cwd=source, input=content, capture_output=True)
        if applied.returncode:
            raise SystemExit(f'Patch is neither clean nor already applied: {patch.name}')
shutil.copyfile(local / 'cardputer_host.h', source / 'system/cardputer_host.h')
env = os.environ.copy()
env['PATH'] = str(args.environment.resolve() / 'bin') + ':/opt/homebrew/bin:/usr/bin:/bin'
env['PKG_CONFIG_PATH'] = '/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig'
if not (source / 'build/build.ninja').exists():
    subprocess.run(['./configure', '--target-list=xtensa-softmmu',
        f'--python={args.environment.resolve()}/bin/python',
        '--extra-cflags=-fPIC -DESP32_PICSIMLAB_SOFT_CACHE=1',
        '--without-default-features', '--enable-tcg', '--enable-system', '--enable-gcrypt',
        '--disable-slirp', '--disable-werror', '--disable-docs', '--disable-user', '--disable-cocoa'], cwd=source, env=env, check=True)
subprocess.run(['ninja', '-C', 'build', f'-j{args.jobs}', 'qemu-system-xtensa'], cwd=source, env=env, check=True)
print(source / 'build/qemu-system-xtensa')
