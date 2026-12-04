#!/usr/bin/env python3
"""Prepare local Studio assets and optional microphone helper; never authorize PLAUD."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--blender',type=Path,required=True,help='Existing Blender 4.5 executable')
p.add_argument('--base-assets',action='store_true',help='Explicitly download pinned MIT base geometry/browser modules if missing')
p.add_argument('--rebuild',action='store_true')
a=p.parse_args();root=Path(__file__).resolve().parents[1]
if not a.blender.is_file():p.error('Blender executable not found')
base=root/'build/emulator-probe'
if a.base_assets:subprocess.run([sys.executable,str(root/'tools/emulator/prepare_assets.py')],cwd=root,check=True)
if not (base/'three/build/three.module.js').is_file():p.error('Run again with --base-assets to obtain pinned browser files')
if a.rebuild or not (base/'device/cardputer-adv.glb').is_file():
 command=[str(a.blender),'--background','--factory-startup','--python',str(root/'tools/emulator/build_device.py'),'--','--reference',str(base/'hardware-reference'),'--output',str(base/'device')]
 texture=base/'hardware-reference/stamp-markings.png'
 if texture.is_file():command+=['--stamp-texture',str(texture)]
 subprocess.run(command,cwd=root,check=True)
subprocess.run([str(a.blender),'--background','--factory-startup','--python',str(root/'tools/emulator/build_plaud.py'),'--','--output',str(base/'plaud')],cwd=root,check=True)
(root/'build/mac').mkdir(parents=True,exist_ok=True)
subprocess.run(['xcrun','swiftc','-O',str(root/'tools/mac/PlaudMic.swift'),'-o',str(root/'build/mac/PlaudMic'),'-framework','AVFoundation'],check=True)
print('Prepared. Start the existing Companion and open /studio/. No account, microphone input or physical device accessed.')
