#!/usr/bin/env python3
"""Prepare a virtual FAT card from the same local sources as physical SD sync.

Only new output directories are accepted. Source files are read, never deleted.
No device node, real card or filesystem mount is used.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import abvx_companion as core

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--video',action='store_true',help='Include Video Source')
 p.add_argument('--video-only',action='store_true',help='Isolate Video Source from books/music')
 p.add_argument('--root',type=Path,default=core.DEFAULT_LOCAL_ROOT)
 p.add_argument('--output',type=Path,required=True)
 p.add_argument('--fat-runtime',type=Path,default=Path(__file__).resolve().parents[2]/'build/emulator-probe/fat-image-runtime')
 p.add_argument('--python',default=sys.executable)
 p.add_argument('--size-mib',type=int,choices=(32,64,128,256,512,1024),default=128)
 a=p.parse_args();root=a.root.expanduser().resolve();out=a.output.resolve()
 if not root.is_dir():p.error('Source root is missing')
 if out.exists() or out==root or root.is_relative_to(out):p.error('Use a new, separate output directory')
 out.mkdir(parents=True);mirror=out/'sd'
 mirror.mkdir()
 if a.video or a.video_only:
  import prepare_video
  prepare_video.sync(root,mirror)
 if not a.video_only:
  core.sync_music_mirror(source_dir=str(core.default_music_source(root)),mirror_root=str(mirror))
  core.sync_books_mirror(source_dir=str(core.default_books_source(root)),mirror_root=str(mirror))
 for name in ('notes','recordings','journeys','CARDPTR'): (mirror/name).mkdir(exist_ok=True)
 image=out/'sd.img'
 subprocess.run([a.python,str(Path(__file__).with_name('fat_image_build.py')),'--runtime',str(a.fat_runtime),'--source',str(mirror),'--output',str(image),'--size',str(a.size_mib*1024*1024)],check=True)
 manifest={'kind':'virtual_sd_from_local_sources','sourceRoot':str(root),'sourceMutation':False,'image':str(image),'sha256':core.file_sha256(image).hex(),'size':image.stat().st_size,'files':[{'path':str(f.relative_to(mirror)),'sha256':core.file_sha256(f).hex()} for f in sorted(mirror.rglob('*')) if f.is_file()]}
 (out/'media.json').write_text(json.dumps(manifest,indent=2)+'\n');print(image)
if __name__=='__main__':main()
