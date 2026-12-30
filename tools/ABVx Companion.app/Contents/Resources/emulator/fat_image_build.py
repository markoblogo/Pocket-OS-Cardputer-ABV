#!/usr/bin/env python3
"""Build/verify a disposable FAT16 image with pinned PyFatFS; never mount a disk."""
import argparse
from pathlib import Path
import sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--runtime',type=Path,required=True);p.add_argument('--source',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);p.add_argument('--size',type=int,required=True)
a=p.parse_args()
if a.output.exists():p.error('Refusing to overwrite an existing image')
sys.path.insert(0,str(a.runtime.resolve()))
from pyfatfs.PyFat import PyFat
from pyfatfs.PyFatFS import PyFatFS
with a.output.open('xb') as image:image.truncate(a.size)
fat=PyFat();fat.mkfs(str(a.output),fat_type=16,size=a.size,sector_size=512,label='POCKETDEMO',volume_id=0x504f434b);fat.close()
with PyFatFS(str(a.output),preserve_case=True,utc=True) as image:
    for source in sorted(a.source.rglob('*')):
        relative=source.relative_to(a.source)
        if any(part.startswith('.') for part in relative.parts):continue
        if source.is_symlink():raise ValueError('Symlink in prepared mirror')
        name=relative.as_posix()
        if source.is_dir():image.makedirs(name,recreate=True)
        elif source.is_file():
            data=source.read_bytes();image.writebytes(name,data)
            if image.readbytes(name)!=data:raise ValueError('FAT read-back verification failed')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from virtual_card import notes_from_image
notes_from_image(a.output)
