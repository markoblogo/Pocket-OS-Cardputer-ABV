"""Publish a small, read-only-on-device JPEG gallery to physical or virtual SD."""
from pathlib import Path
import argparse
import hashlib
import re
import subprocess
import abvx_companion as core
from prepare_video import binary

SOURCE = 'Gallery Source'
FORMATS = {'.png':'png', '.jpg':'mjpeg', '.jpeg':'mjpeg', '.webp':'webp'}
ROW = rb'(?:@ALBUM@@|[A-F0-9]{8})\|[ -~]{1,70}\n'


def groups(source):
    if source.is_symlink() or not source.is_dir():
        raise ValueError('Create Gallery Source and add photos first')
    folders = [source] + sorted(p for p in source.iterdir()
        if not p.name.startswith('.') and not p.is_symlink() and p.is_dir())
    result = []
    for folder in folders:
        files = sorted(p for p in core.visible_files(folder)
                       if not p.is_symlink() and p.suffix.lower() in FORMATS)
        if files:
            result.append(('' if folder==source else folder.name, files))
    if sum(bool(name) for name,_ in result)>32 or sum(len(items) for _,items in result)>128:
        raise ValueError('Use up to 128 photos and 32 albums')
    return result


def convert(path):
    if path.is_symlink() or not 0 < path.stat().st_size <= 64*1024**2:
        raise ValueError('Invalid photo or larger than 64 MiB')
    with path.open('rb') as src:
        data = subprocess.run([binary('ffmpeg'), '-v','error','-nostdin','-xerror',
            '-f','image2pipe','-c:v',FORMATS[path.suffix.lower()],'-i','pipe:0',
            '-frames:v','1','-map_metadata','-1','-vf',
            # Rotate only tall frames. A clockwise turn of the ADV restores them.
            'transpose=cclock:passthrough=landscape,'
            'scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,setsar=1,format=yuvj420p',
            '-c:v','mjpeg','-q:v','3','-f','mjpeg','pipe:1'],
            stdin=src,stdout=subprocess.PIPE,timeout=45,check=True).stdout
    sof = data.find(b'\xff\xc0')
    if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9') or sof<0:
        raise ValueError('Expected baseline JPEG')
    h,w = (int.from_bytes(data[sof+i:sof+i+2],'big') for i in (5,7))
    if not (0<w<=960 and 0<h<=540):
        raise ValueError('Invalid gallery dimensions')
    return data,w,h


def publish(dest, items):
    index=dest/'INDEX.TXT'
    if dest.is_symlink() or not items:
        raise ValueError('Empty gallery or unsafe destination')
    for f in (index,dest/'INDEX.BAK'):
        if f.is_symlink() or (f.exists() and (f.stat().st_size>16384 or
                not re.fullmatch(rb'(?:'+ROW+rb')+', f.read_bytes()))):
            raise ValueError('Unknown gallery index. Back it up first.')
    dest.mkdir(exist_ok=True)
    lines=[]
    copied=0
    def write(path,data):
        tmp=path.with_suffix(path.suffix+'.TMP')
        if tmp.exists() or tmp.is_symlink():
            raise ValueError('Gallery staging path in use')
        core.atomic_replace_bytes(path,data)
        if path.read_bytes()!=data:
            raise IOError('Gallery verification failed')
    for folder,files in items:
        if folder:
            lines.append('@ALBUM@@|'+(core.ascii_index_title(folder)[:48] or 'Album'))
        seen=set()
        for photo in files:
            data,w,h=convert(photo)
            key=hashlib.sha256(data).hexdigest()[:8].upper()
            target=dest/(key+'.JPG')
            if target.is_symlink() or (target.exists() and
                    (target.stat().st_size!=len(data) or target.read_bytes()!=data)):
                raise ValueError('Gallery filename conflict')
            if not target.exists():
                write(target,data)
                copied+=1
            if key not in seen:
                lines.append(f'{key}|{w}x{h}|'+(core.ascii_index_title(photo.stem)[:48] or key))
                seen.add(key)
    content=('\n'.join(lines)+'\n').encode('ascii')
    if index.exists():
        previous=index.read_bytes()
        if previous==content:
            return copied
        write(dest/'INDEX.BAK',previous)
    write(index,content)
    return copied


def sync(root,sd,optional=False):
    source=root/SOURCE
    if optional and not source.exists():
        return
    items=groups(source)
    if optional and not items:
        return
    if not sd.is_dir() or sd.is_symlink():
        raise ValueError('Invalid gallery destination')
    print('Gallery verified. New images:',publish(sd/'gallery',items))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sd',type=Path,required=True)
    with core.storage_lock():
        sync(core.local_root(),parser.parse_args().sd)
