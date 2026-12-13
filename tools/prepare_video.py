"""Pocket video v1. Prepare locally before publishing the SD playlist."""
import argparse
import os
import re
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

import abvx_companion as core

FORMATS = {'.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v'}
FPS, CHUNK, MAX_JPEG = 12, 4000, 16384


def binary(name):
    for folder in ('/opt/homebrew/bin', '/usr/local/bin'):
        path = Path(folder) / name
        if path.is_file():
            return str(path)
    if shutil.which(name):
        return shutil.which(name)
    raise RuntimeError('Install FFmpeg with ffprobe on the Mac first')


def frames(stream):
    pending = bytearray()
    while data := stream.read(65536):
        pending.extend(data)
        while (end := pending.find(b'\xff\xd9')) >= 0:
            jpeg = bytes(pending[:end+2])
            del pending[:end+2]
            if not jpeg.startswith(b'\xff\xd8') or len(jpeg) > MAX_JPEG:
                raise ValueError('Invalid or oversized video frame')
            yield jpeg
        if len(pending) > MAX_JPEG:
            raise ValueError('Oversized video frame')
    if pending:
        raise ValueError('Truncated video frame')


def convert(source, output, boot=False):
    limit = 10 if boot else 3600
    audio = subprocess.check_output([binary('ffprobe'), '-v', 'error', '-select_streams', 'a:0',
                                     '-show_entries', 'stream=index', '-of', 'csv=p=0', str(source)])
    with tempfile.TemporaryDirectory() as work:
        mjpeg, pcm = Path(work)/'frames.mjpg', Path(work)/'sound.raw'
        vf = ('fps=12,scale=240:135:force_original_aspect_ratio=decrease:flags=lanczos,'
              'format=yuv444p,pad=240:135:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuvj420p')
        cmd = [binary('ffmpeg'), '-nostdin', '-v', 'error', '-xerror', '-i', str(source),
               '-map', '0:v:0', '-t', str(limit+1), '-vf', vf, '-c:v', 'mjpeg', '-q:v', '5',
               '-f', 'mjpeg', str(mjpeg)]
        if audio.strip():
            cmd += ['-map', '0:a:0', '-t', str(limit+1), '-ac', '1', '-ar', '24000',
                    '-af', 'aresample=async=1:first_pts=0', '-f', 's16le', str(pcm)]
        subprocess.run(cmd, check=True)
        pcm.touch()
        with output.open('xb') as out, mjpeg.open('rb') as video, pcm.open('rb') as sound:
            out.write(b'PAV1' + bytes(4))
            count = 0
            for count, jpeg in enumerate(frames(video), 1):
                if count > limit * FPS:
                    raise ValueError(f'{source.name}: maximum duration {limit}s')
                out.write(struct.pack('<I', len(jpeg)))
                out.write(sound.read(CHUNK).ljust(CHUNK, b'\0'))
                out.write(jpeg)
            if not count:
                raise ValueError('No video frames')
            out.seek(4)
            out.write(struct.pack('<I', count))
            out.flush()
            os.fsync(out.fileno())
        return count


def _folder(source, name):
    if not isinstance(name, str) or name.startswith('.') or name != name.strip() or any(
            c in '/\\:|' or ord(c) < 32 for c in name):
        raise ValueError('Invalid playlist name')
    path = source/name
    if source.is_symlink() or path.is_symlink():
        raise ValueError('Linked folders are not supported')
    return path


def _groups(source):
    _folder(source, '')
    if not source.exists():
        return {'': []}
    groups = {}
    folders = sorted((p for p in source.iterdir() if p.is_dir() and not p.is_symlink()
                      and not p.name.startswith('.')), key=lambda p:p.name.casefold())
    for directory in [source, *folders]:
        name = '' if directory == source else directory.name
        _folder(source,name)
        entries = sorted((p for p in directory.iterdir() if not p.is_symlink()
                          and not p.name.startswith('.')), key=lambda p:p.name.casefold())
        if name and any(p.is_dir() for p in entries):
            raise ValueError('Nested video folders are unsupported. Use one level of playlists.')
        groups[name] = [p for p in entries if p.is_file() and p.suffix.lower() in FORMATS]
    return groups


def library(root, request):
    source = root/'Video Source'
    groups = _groups(source)
    action = request.get('action')
    if action == 'create':
        name = request.get('name')
        target = _folder(source,name)
        if not name or len(name)>32 or len(groups)>32:
            raise ValueError('Use a name of 1–32 characters and at most 32 playlists')
        if any(core.ascii_index_title(n).casefold()==core.ascii_index_title(name).casefold()
               for n in groups if n):
            raise ValueError('This playlist name is already in use')
        target.mkdir(parents=True,exist_ok=False)
    elif action == 'move':
        origin, dest, files = request.get('from'), request.get('to'), request.get('files')
        for folder in (origin,dest):
            _folder(source,folder)
            if folder not in groups:
                raise ValueError('Unknown playlist')
        if origin == dest or not isinstance(files,list) or not 1<=len(files)<=64:
            raise ValueError('Select clips and a different playlist')
        allowed = {p.name:p for p in groups[origin] if p.stem.lower()!='boot'}
        moves = []
        for name in files:
            if not isinstance(name,str) or name not in allowed:
                raise ValueError('Unknown clip or protected startup file')
            target = source/dest/name
            if target.exists() or target.is_symlink():
                raise ValueError('A clip with this name exists in the destination')
            moves.append((allowed.pop(name),target))
        # Mac local library: link first so a conflict can never overwrite another clip.
        linked = []
        try:
            for path,target in moves:
                os.link(path,target,follow_symlinks=False)
                linked.append((path,target))
        except OSError:
            for path,target in linked:
                if target.samefile(path):
                    target.unlink()
            raise
        for path,target in linked:
            if path.samefile(target):
                path.unlink()
    elif action != 'list':
        raise ValueError('Unknown video library action')
    return [{'name':name,'files':[p.name for p in paths if p.stem.lower()!='boot']}
            for name,paths in _groups(source).items()]


def sync(root, sd):
    source = root / 'Video Source'
    if not source.is_dir():
        raise ValueError('Create Video Source in Cardputer Local and add video files')
    groups = _groups(source)
    items = [p for paths in groups.values() for p in paths]
    labels = [core.ascii_index_title(name)[:60].casefold() for name in groups if name]
    if len(labels)>32 or len(set(labels))!=len(labels):
        raise ValueError('Use up to 32 uniquely named playlists')
    boots = [p for p in items if p.stem.lower() == 'boot']
    if any(p.parent!=source for p in boots):
        raise ValueError('Keep BOOT at the top level')
    if not items or len(boots)>1 or len(items)-len(boots)>64:
        raise ValueError('Provide up to 64 videos and one optional BOOT clip. Empty sync refused.')
    dest = sd / 'video'
    if not sd.is_dir() or dest.is_symlink() or (dest/'INDEX.TXT').is_symlink():
        raise ValueError('Invalid video destination')
    index = dest/'INDEX.TXT'
    if any((dest/name).is_symlink() for name in ('INDEX.BAK','INDEX.TXT.TMP','INDEX.BAK.TMP')):
        raise ValueError('Unsafe video index path')
    for candidate in (index, dest/'INDEX.BAK'):
        if candidate.exists() and (candidate.stat().st_size > 8192 or not re.fullmatch(
                rb'(?:[BFV]\|[0-9A-F]{8}\|[ -~]{1,60}\r?\n)+', candidate.read_bytes())):
            raise ValueError('Unrecognized video playlist. Back it up before syncing.')
    with tempfile.TemporaryDirectory() as work:
        rows, payloads, seen = {name:[] for name in groups}, {}, set()
        for i, path in enumerate(items):
            boot = path in boots
            print('Converting', path.name, flush=True)
            out = Path(work) / f'{i}.pav'
            count = convert(path, out, boot)
            digest = core.file_sha256(out)
            key = digest.hex()[:8].upper()
            target = dest / (key+'.PAV')
            if target.with_suffix('.TMP').exists():
                raise ValueError('Video staging filename already in use')
            if target.is_symlink() or (target.exists() and core.file_sha256(target) != digest):
                raise ValueError('Existing video differs. Original retained.')
            if target in payloads and payloads[target][1] != digest:
                raise ValueError('Video filename collision')
            group = '' if path.parent == source else path.parent.name
            if (group, boot, key) in seen:
                continue
            seen.add((group,boot,key))
            title = core.ascii_index_title(path.stem).replace('|',' ')[:60]
            rows[group].append(f'{"B" if boot else "V"}|{key}|{title}\n')
            if not target.exists():
                payloads[target] = out, digest
            print(key, count, 'frames', out.stat().st_size, 'bytes')
        if shutil.disk_usage(sd).free < sum(f.stat().st_size for f,_ in payloads.values()) + 131072:
            raise ValueError('Not enough space on SD')
        dest.mkdir(exist_ok=True)
        for target, (out,digest) in payloads.items():
            core.atomic_copy(out,target)
            if core.file_sha256(target) != digest:
                raise IOError('Video copy failed verification')
        lines = list(rows[''])
        for number, folder in enumerate(list(groups)[1:],1):
            lines.append(f'F|{number:08X}|{core.ascii_index_title(folder)[:60]}\n')
            lines.extend(rows[folder])
        content = ''.join(lines).encode('ascii')
        if not index.exists() or index.read_bytes()!=content:
            if index.exists():
                core.atomic_replace_bytes(dest/'INDEX.BAK', index.read_bytes())
            core.atomic_replace_bytes(index,content)
        if index.read_bytes()!=content:
            raise IOError('Playlist verification failed')
        print(f'OK VIDEO indexed={len(seen)} playlists={len(labels)} copied={len(payloads)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=core.local_root())
    parser.add_argument('--sd', type=Path, required=True)
    args = parser.parse_args()
    sync(args.root.expanduser(), args.sd.expanduser())
