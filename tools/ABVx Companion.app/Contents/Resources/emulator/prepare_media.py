#!/usr/bin/env python3
"""Prepare a virtual FAT card from the same local sources as physical SD sync.

Only new output directories are accepted. Source files are read, never deleted.
No device node, real card or filesystem mount is used.
"""
import argparse
import json
import shutil

from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import abvx_companion as core
import virtual_library

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--video',action='store_true',help='Include Video Source')
 p.add_argument('--video-only',action='store_true',help='Isolate Video Source from books/music')
 p.add_argument('--root',type=Path,default=core.DEFAULT_LOCAL_ROOT)
 dest=p.add_mutually_exclusive_group(required=True)
 dest.add_argument('--output',type=Path)
 dest.add_argument('--refresh',action='store_true')
 p.add_argument('--fat-runtime',type=Path,default=Path(__file__).resolve().parents[2]/'build/emulator-probe/fat-image-runtime')
 p.add_argument('--python',default=sys.executable)
 p.add_argument('--size-mib',type=int,choices=(32,64,128,256,512,1024),default=128)
 a=p.parse_args();root=a.root.expanduser().resolve()
 if not root.is_dir():p.error('Source root is missing')
 if a.refresh:
  virtual_library.refresh(virtual_library.HOME, lambda out,old: prepare(a,root,out,old))
 else:
  out=a.output.resolve()
  if out.exists() or out==root or root.is_relative_to(out) or out.is_relative_to(root):
   p.error('Use a new, separate output directory')
  out.mkdir(parents=True)
  prepare(a,root,out)


def prepare(a,root,out,old=None):
 mirror=out/'sd'
 mirror.mkdir()
 video_sources={}
 if a.video or a.video_only or a.refresh:
  import prepare_video
  video=root/'Video Source'
  if a.refresh:
   for files in prepare_video._groups(video).values():
    for path in files:
     video_sources[str(path.relative_to(video))]=core.file_sha256(path).hex()
  if not a.refresh or video_sources:
   if old and json.loads((old/'media.json').read_text()).get('videos')==video_sources:
    print('Reusing unchanged video library')
    cached=old/'sd/video'
    expected={f['path']:f['sha256'] for f in json.loads((old/'media.json').read_text())['files'] if f['path'].startswith('video/')}
    if (cached.is_symlink() or any(f.is_symlink() for f in cached.iterdir()) or
        expected!={'video/'+f.name:core.file_sha256(f).hex() for f in cached.iterdir() if f.is_file()}):
     raise ValueError('Invalid video cache. Previous virtual SD retained.')
    shutil.copytree(cached,mirror/'video')
   else:
    prepare_video.sync(root,mirror)
 if not a.video_only or a.refresh:
  import prepare_gallery
  prepare_gallery.sync(root,mirror,optional=True)
  gallery_only_ok=a.refresh or (mirror/"gallery/INDEX.TXT").is_file()
  music=core.default_music_source(root)
  books=core.default_books_source(root)
  if not gallery_only_ok or (music.is_dir() and any(core.visible_files(music,'.mp3'))):
   core.sync_music_mirror(source_dir=str(music),mirror_root=str(mirror))
  if not gallery_only_ok or (books.is_dir() and any(f.name!='README.txt' and f.suffix.lower() in ('.txt','.epub','.fb2','.html','.htm') for f in core.visible_files(books))):
   core.sync_books_mirror(source_dir=str(books),mirror_root=str(mirror))
 if a.refresh:
  sizes=[f.stat().st_size for f in mirror.rglob('*') if f.is_file()]
  if not sizes:raise ValueError('No supported files in local source folders')
  needed=sum(sizes)+len(sizes)*16384+2*1024**2
  a.size_mib=next((m for m in (32,64,128,256,512,1024) if needed<=m*1024**2),None)
  if not a.size_mib:raise ValueError('Virtual SD exceeds 1 GiB. Previous card retained.')
  print('Verifying virtual SD',a.size_mib,'MiB')
 for name in ('notes','recordings','journeys','CARDPTR'): (mirror/name).mkdir(exist_ok=True)
 image=out/'sd.img'
 subprocess.run([a.python,str(Path(__file__).with_name('fat_image_build.py')),'--runtime',str(a.fat_runtime),'--source',str(mirror),'--output',str(image),'--size',str(a.size_mib*1024*1024)],check=True)
 manifest={'videos':video_sources,'kind':'virtual_sd_from_local_sources','sourceRoot':str(root),'sourceMutation':False,'image':str(image),'sha256':core.file_sha256(image).hex(),'size':image.stat().st_size,'files':[{'path':str(f.relative_to(mirror)),'sha256':core.file_sha256(f).hex()} for f in sorted(mirror.rglob('*')) if f.is_file()]}
 (out/'media.json').write_text(json.dumps(manifest,indent=2)+'\n');print(image)
if __name__=='__main__':main()
