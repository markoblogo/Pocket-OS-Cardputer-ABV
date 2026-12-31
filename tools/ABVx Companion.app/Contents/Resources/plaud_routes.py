"""PLAUD Link HTTP extension for the existing Companion; no second web service."""
import virtual_library
import firmware_versions as firmware
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from plaud_link import LinkError, PlaudLink, atomic
from plaud_microphone import MacMicrophone
from plaud_cloud import PlaudMCPClient, PACKAGE
from virtual_card import notes_from_image


class PlaudRoutes:
    def __init__(self, project, backup):
        self.project, self.backup = Path(project), Path(backup)
        default = (Path(__file__).parent.parent / 'MacOS/PlaudMic'
                   if Path(__file__).parent.name == 'Resources' else self.project / 'build/mac/PlaudMic')
        self._link = None
        self.microphone = MacMicrophone(os.environ.get('ABVX_PLAUD_MIC_HELPER', str(default)))
        self.cloud = PlaudMCPClient()  # No process, login or account access.
        local = Path(__file__).resolve().parent / 'virtual-board'
        self.embedded = (local / 'snapshot.json').is_file()
        self.runtime = local if self.embedded else self.project
        self.library = None
        self.refreshing = lambda: False
        if self.embedded and not any(k in os.environ for k in (
                'ABVX_EMULATOR_BUILD','ABVX_EMULATOR_SD_IMAGE','ABVX_EMULATOR_MEDIA_ROOT')):
            if json.loads((local/'snapshot.json').read_text()).get('virtualSD'):
                self.library = virtual_library.HOME
        self.candidate = None
        self.process = None
        self.board_directory = None
        self.films = {}
        self.process_lock = threading.Lock()
        self.link_lock = threading.Lock()

    @property
    def link(self):
        with self.link_lock:
            if self._link is None:
                self._link = PlaudLink(self.backup / 'PlaudLink', self.microphone,
                    demo_audio=os.environ.get('ABVX_PLAUD_DEMO_WAV'))
        return self._link

    def busy(self):
        capture = self._link.snapshot().get('capture') if self._link else None
        return bool(capture and capture['state'] == 'recording') or any(j.get('encoding') or time.time()-j['updated']<15 for j in list(self.films.values()))

    @staticmethod
    def send(h, data, kind='application/json', status=200, name=None):
        h.send_response(status); h._headers(kind)
        h.send_header('Content-Length', str(len(data)))
        if name:
            h.send_header('Content-Disposition', 'attachment; filename="' + name + '"')
        h.end_headers(); h.wfile.write(data)

    def get(self, h, path, token):
        ui = Path(__file__).parent / 'plaud_ui'
        studio = {'/deck.css':(ui.parent/'companion_ui/deck.css','text/css; charset=utf-8'),
                  '/emulator/':(ui.parent/'companion_ui/emulator.html','text/html; charset=utf-8'),
                  '/studio/':(ui/'index.html','text/html; charset=utf-8'),
                  '/studio/plaud_scene.js':(ui/'plaud_scene.js','text/javascript'),
                  '/studio/plaud-wordmark.png':(ui/'plaud-wordmark.png','image/png'),
                  '/studio/device.js':(self.runtime/'tools/emulator/device.js','text/javascript'),
                  '/studio/assets/plaud.glb':(self.project/'build/emulator-probe/plaud/plaud-note-pro.glb','model/gltf-binary'),
                  '/assets/cardputer-adv.glb':(self.runtime/'build/emulator-probe/device/cardputer-adv.glb','model/gltf-binary')}
        allowed_vendor={'build/three.module.js','build/three.core.js','examples/jsm/loaders/GLTFLoader.js',
                        'examples/jsm/controls/OrbitControls.js','examples/jsm/utils/BufferGeometryUtils.js'}
        if path.startswith('/vendor/three/') and path[len('/vendor/three/'):] in allowed_vendor:
            studio[path]=(self.runtime/'build/emulator-probe/three'/path[len('/vendor/three/'):],'text/javascript')
        if path in studio:
            file,kind=studio[path]
            if not file.is_file():
                h._error(503,'Studio assets unavailable; run tools/setup_plaud_studio.py in the project checkout')
            else:
                data=file.read_bytes()
                if path in ('/studio/','/emulator/'):data=data.replace(b'__ABVX_TOKEN__',token.encode())
                self.send(h,data,kind)
            return True
        if not path.startswith('/api/plaud/'):
            return False
        if not secrets.compare_digest(h.headers.get('X-ABVX-Token',''),token):
            h._error(403,'forbidden');return True
        try:
            if path=='/api/plaud/cardputer/info':
                h._json(200,{'ok':True,**self.board_info()})
            elif path=='/api/plaud/state':h._json(200,{'ok':True,**self.link.snapshot()})
            elif path=='/api/plaud/cloud':
                h._json(200,{'ok':True,'state':'NOT_CONNECTED','client':PACKAGE,'capabilities':[],
                    'message':'Official client authorization deferred until physical tests; no account or device accessed'})
            elif path=='/api/plaud/artifact':
                aid=urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query).get('id',[''])[0]
                data,kind=self.link.read_artifact(aid)
                self.send(h,data,kind)
            elif path.startswith('/api/plaud/cardputer/media/'):
                data,kind=self.proxy('media/'+path.rsplit('/',1)[1]);self.send(h,data,kind)
            elif path in ('/api/plaud/cardputer/state','/api/plaud/cardputer/frame.png'):
                data,kind=self.proxy(path.rsplit('/',1)[1]);self.send(h,data,kind)
            elif path=='/api/plaud/export':
                sid=urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query).get('id',[''])[0]
                markdown=self.link.export(sid);out=io.BytesIO()
                with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
                    z.writestr('session.md',markdown)
                    for aid in self.link.snapshot()['sessions'][sid]['artifacts']:
                        a=self.link.snapshot()['artifacts'][aid]
                        data=(self.link.root/a['file']).read_bytes()
                        if hashlib.sha256(data).hexdigest()!=a['sha256']:
                            raise LinkError('RECOVERY_REQUIRED','Artifact verification failed; export not published')
                        z.writestr(a['file'],data)
                self.send(h,out.getvalue(),'application/zip',name='pocket-session-'+sid+'.zip')
            else:h._error(404,'not found')
        except LinkError as exc:h._json(400,{'ok':False,'code':exc.code,'error':str(exc)})
        return True

    @staticmethod
    def proxy(route, payload=None):
        if route not in ('state','frame.png','input','reset') and not re.fullmatch(r'media/(?:[A-Za-z0-9._-]{1,63}\.mp3|[A-F0-9]{8}\.PAV\.[0-9]{1,3}\.wav)',route,re.I):
            raise LinkError('CAPABILITY_UNAVAILABLE','Unsupported Cardputer route')
        data=json.dumps(payload).encode() if payload is not None else None
        req=urllib.request.Request('http://127.0.0.1:17865/'+route,data=data,headers={'Content-Type':'application/json'})
        # Never route a fixed local target through an inherited HTTP proxy.
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req,timeout=4) as response:
                limit = (128 if route.lower().endswith('.mp3') else 1) * 1024**2
                body = response.read(limit+1)
                if len(body)>limit:
                    raise LinkError('CAPABILITY_UNAVAILABLE','Virtual board response exceeds media limit')
                return body,response.headers.get('Content-Type','application/json')
        except (OSError,urllib.error.URLError) as exc:
            raise LinkError('CARDPUTER_OFFLINE','Cardputer emulator is stopped; start it explicitly') from exc

    def board_config(self):
        probe=self.runtime/'build/emulator-probe'
        engine=self.runtime.parent.parent/'MacOS/qemu-pocket' if self.embedded else probe/'velxio/qemu-pocket'
        return (Path(os.environ.get('ABVX_QEMU',engine)),
                Path(os.environ.get('ABVX_QEMU_ROM_DIR',probe/'velxio')),
                Path(os.environ.get('ABVX_EMULATOR_BUILD',self.runtime/'build')).resolve())

    def board_info(self):
        engine,rom,build=self.board_config()
        required=(engine,rom/'esp32s3_rev0_rom.bin',self.runtime/'tools/emulator/run.py',
                  self.runtime/'build/emulator-probe/device/cardputer-adv.glb',
                  self.runtime/'build/emulator-probe/three/build/three.module.js',
                  build/'flasher_args.json',build/'cardputer-abvx-minimal.bin',
                  build/'bootloader/bootloader.bin',build/'partition_table/partition-table.bin')
        ready=all(f.is_file() for f in required) and os.access(engine,os.X_OK)
        metadata=self.runtime/'snapshot.json' if self.embedded and 'ABVX_EMULATOR_BUILD' not in os.environ else build/'project_description.json'
        try:
            description=json.loads(metadata.read_text())
        except (OSError,ValueError):
            description={}
        with self.process_lock:
            owned=self.process is not None and self.process.poll() is None
            failed=self.process is not None and not owned
            live=bool(owned and self.board_directory and (self.board_directory/'frame.ppm').is_file())
            candidate = self.candidate if owned else None
            if candidate:
                meta = firmware.pair(candidate, verify=False)
                description = dict(version=meta['version'],sha256=meta['media'][firmware.APP])
        return dict(candidate=candidate, available=ready, ready=live, owned=owned, failed=failed, embedded=self.embedded,
                    version=description.get('version') or description.get('project_version',''),
                    digest=description.get('sha256',''), virtualSD=self.library is not None,
                    media=bool(os.environ.get('ABVX_EMULATOR_SD_IMAGE') or
                               (self.library and virtual_library.current(self.library))))

    def accept_candidate(self, key):
        with self.process_lock:
            if (not key or self.candidate != key or not self.process
                    or self.process.poll() is not None):
                raise ValueError('Start this version in Emulator first')
            firmware.accept(key,self.board_directory)

    def start_cardputer(self, candidate=None):
        with self.process_lock:
            if self.process and self.process.poll() is None:
                if candidate and candidate!=self.candidate:
                    raise ValueError('Stop the current emulator before testing a different build')
                return {'state':'starting_or_running'}
            if self.refreshing():
                raise LinkError('BUSY','Wait for the virtual SD update')
            qemu,rom,build=self.board_config()
            if candidate is not None:
                if not self.library:
                    raise ValueError('Install the local media profile first')
                firmware.pair(candidate)
                build = firmware.HOME/candidate/'media'
            if not qemu.is_file() or not (rom/'esp32s3_rev0_rom.bin').is_file() or not (build/'flasher_args.json').is_file():
                raise LinkError('CAPABILITY_UNAVAILABLE','Local emulator setup required. See docs/EMULATOR.md.')
            try:
                self.proxy('state')
                if candidate:
                    raise ValueError('Another emulator is running')
                return {'state':'already_running','owned':False}
            except LinkError:pass
            work=Path(tempfile.mkdtemp(prefix='pocket-studio-',dir='/tmp'))
            self.board_directory=work/'board'
            arguments=[sys.executable,str(self.runtime/'tools/emulator/run.py'),
                '--qemu',str(qemu),'--rom-dir',str(rom),'--build',str(build),
                '--output',str(work/'board')]
            if self.embedded and 'ABVX_EMULATOR_BUILD' not in os.environ:
                arguments+=['--voice-image',str(self.runtime/'blank.bin')]
            card = self.library and virtual_library.current(self.library)
            if card:
                arguments+=['--sd-image',str(card/'sd.img'),'--media-root',str(card/'sd')]
            if os.environ.get('ABVX_EMULATOR_SD_IMAGE'):
                arguments+=['--sd-image',os.environ['ABVX_EMULATOR_SD_IMAGE']]
            if os.environ.get('ABVX_EMULATOR_MEDIA_ROOT'):
                arguments+=['--media-root',os.environ['ABVX_EMULATOR_MEDIA_ROOT']]
            with (work/'launcher.log').open('wb') as log:
                self.process=subprocess.Popen(arguments,stdout=log,stderr=log)
            self.candidate = candidate
            return {'state':'starting','owned':True}

    def stop_cardputer(self):
        with self.process_lock:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                try:self.process.wait(timeout=8)
                except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
            if self.library and self.board_directory:
                (self.board_directory/'sd.img').unlink(missing_ok=True)
            self.process=None
            self.candidate=None
            return {'state':'stopped_owned_process','external_process_untouched':True}

    def import_virtual_notes(self, sid):
        # Only this Companion's owned, disposable virtual image is eligible.
        with self.process_lock:
            if not self.process or self.process.poll() is not None or not self.board_directory or not (self.board_directory/'sd.img').is_file():
                raise LinkError('CAPABILITY_UNAVAILABLE','Start an owned virtual Cardputer with a media image first')
            if sid not in self.link.snapshot()['sessions']:
                raise LinkError('SESSION_REQUIRED','Select a Mac session first')
            with tempfile.TemporaryDirectory(prefix='pocket-note-snapshot-') as work:
                with socket.socket(socket.AF_UNIX) as channel:
                    channel.settimeout(8);channel.connect(str(self.board_directory/'qmp.sock'))
                    with channel.makefile('rwb',buffering=0) as stream:
                        json.loads(stream.readline())
                        def command(name):
                            stream.write((json.dumps({'execute':name})+'\n').encode())
                            while True:
                                reply=json.loads(stream.readline())
                                if 'error' in reply:raise LinkError('CARDPUTER_OFFLINE','Virtual board could not be paused')
                                if 'return' in reply:return
                        command('qmp_capabilities');command('stop')
                        try:shutil.copyfile(self.board_directory/'sd.img',Path(work)/'sd.img')
                        finally:command('cont')
                notes=notes_from_image(Path(work)/'sd.img')
        for name,text in notes.items():
            request=hashlib.sha256((sid+text).encode()).hexdigest()
            self.link.dispatch('cardputer_import',{'requestId':'virtual-'+request,'sessionId':sid,'text':text})
        return {'count':len(notes),'files':sorted(notes),'source':'owned_virtual_sd','physical':False}

    def close(self):
        self.stop_cardputer()
        self.cloud.close()

    def film(self,h,path):
        import shutil
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query)
        size=int(h.headers.get('Content-Length','0'))
        if path=='/api/plaud/film/start':
            if not self.link.snapshot()['enabled']:raise LinkError('DISABLED','Enable PLAUD Link first')
            if not shutil.which('ffmpeg'):raise LinkError('CAPABILITY_UNAVAILABLE','FFmpeg is required for reliable capture')
            if size>4096:raise LinkError('INVALID_ARGUMENT','Request too large')
            p=json.loads(h.rfile.read(size) or b'{}');mode=p.get('mode')
            if mode not in ('plaud','combined','cardputer'):raise LinkError('INVALID_ARGUMENT','Invalid scene mode')
            job=secrets.token_hex(12);folder=self.link.root/'videos'/('frames-'+job);folder.mkdir(parents=True,mode=0o700)
            self.films[job]={'folder':folder,'mode':mode,'frames':[],'bytes':0,'updated':time.time()}
            h._json(201,{'ok':True,'jobId':job});return
        job=query.get('id',[''])[0]
        if job not in self.films:raise LinkError('INVALID_ARGUMENT','Unknown film job')
        state=self.films[job];state['updated']=time.time()
        if path=='/api/plaud/film/frame':
            if not 0<size<=8*1024*1024 or state['bytes']+size>128*1024*1024 or len(state['frames'])>=800:raise LinkError('CAPTURE_LIMIT','Frame limit reached; pending frames retained')
            at=float(query.get('at',['-1'])[0])
            if not 0<=at<=90000 or (state['frames'] and at<=state['frames'][-1][1]):raise LinkError('INVALID_ARGUMENT','Frame timestamps must increase')
            data=h.rfile.read(size)
            if len(data)!=size or data[:8]!=b'\x89PNG\r\n\x1a\n' or data[16:24]!=bytes.fromhex('0000078000000438'):raise LinkError('INVALID_ARGUMENT','1920x1080 PNG required')
            name='frame%05d.png'%len(state['frames']);atomic(state['folder']/name,data)
            state['frames'].append((name,at,hashlib.sha256(data).hexdigest()));state['bytes']+=size
            h._json(201,{'ok':True,'frames':len(state['frames'])});return
        if path!='/api/plaud/film/finish':raise LinkError('INVALID_ARGUMENT','Unknown film operation')
        if size>32000:raise LinkError('INVALID_ARGUMENT','Report too large')
        p=json.loads(h.rfile.read(size) or b'{}');seconds=float(p.get('seconds',0))
        frames=state['frames']
        if len(frames)<2 or not 0<seconds<=90 or frames[-1][1]>seconds*1000:raise LinkError('INVALID_ARGUMENT','Invalid frame timing')
        lines=['ffconcat version 1.0']
        for n,(name,at,_) in enumerate(frames):
            next_at=frames[n+1][1] if n+1<len(frames) else seconds*1000
            lines+=['file '+name,'duration %.6f'%max(.001,(next_at-at)/1000)]
        lines+=['file '+frames[-1][0]]
        (state['folder']/'frames.ffconcat').write_text('\n'.join(lines)+'\n')
        name='studio-'+job;output=self.link.root/'videos'/(name+'.mp4')
        state['encoding']=True
        try:
            subprocess.run([shutil.which('ffmpeg'),'-v','error','-y','-safe','1','-i',str(state['folder']/'frames.ffconcat'),'-an','-vf','fps=30','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180,check=True)
            report={k:p.get(k) for k in ('events','actions','source','canvas','firmware_inputs')}
            report.update({'mode':state['mode'],'seconds':seconds,'capture':'timestamped PNG frames, real-time durations','frames':frames,'sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
            report['models']={}
            for model in ('device/cardputer-adv.glb','plaud/plaud-note-pro.glb'):
                f=self.project/'build/emulator-probe'/model
                if f.is_file():report['models'][model]=hashlib.sha256(f.read_bytes()).hexdigest()
            report['implementation']={source:hashlib.sha256((self.project/source).read_bytes()).hexdigest() for source in ('tools/emulator/device.js','tools/plaud_ui/plaud_scene.js','tools/plaud_routes.py')}
            atomic(output.with_suffix('.json'),json.dumps(report,indent=2).encode())
            h._json(201,{'ok':True,'file':output.name,'receipt':output.with_suffix('.json').name,'frames':len(frames)})
        finally:self.films.pop(job,None)

    def post(self,h,path):
        if not path.startswith('/api/plaud/'):return False
        if h.headers.get('Origin') not in (None, 'http://' + h.headers.get('Host','')):
            h._error(403,'invalid origin');return True
        try:
            if path.startswith('/api/plaud/film/'):
                self.film(h,path);return True
            if path=='/api/plaud/video':
                size=int(h.headers.get('Content-Length','0'))
                if not 0<size<=96*1024*1024:raise LinkError('INVALID_ARGUMENT','Recording too large or empty')
                report=json.loads(h.headers.get('X-Capture-Report','{}'))
                if len(json.dumps(report))>16000:raise LinkError('INVALID_ARGUMENT','Report too large')
                h.connection.settimeout(20);data=h.rfile.read(size)
                is_webm=data.startswith(b'\x1aE\xdf\xa3')
                is_mp4=len(data)>12 and data[4:8]==b'ftyp'
                if len(data)!=size or not (is_webm or is_mp4):
                    raise LinkError('INVALID_ARGUMENT','Complete WebM or MP4 required')
                name='studio-'+str(time.time_ns())
                extension='.webm' if is_webm else '.mp4'
                dest=self.link.root/'videos';atomic(dest/(name+extension),data)
                # Store only bounded presentation evidence, never session content or tokens.
                receipt={k:report.get(k) for k in ('mode','seconds','events','actions','source','canvas')}
                receipt['sha256']=hashlib.sha256(data).hexdigest()
                receipt['models']={}
                for model in ('device/cardputer-adv.glb','plaud/plaud-note-pro.glb'):
                    f=self.project/'build/emulator-probe'/model
                    if f.is_file():receipt['models'][model]=hashlib.sha256(f.read_bytes()).hexdigest()
                receipt['implementation']={}
                for source in ('tools/emulator/device.js','tools/plaud_ui/plaud_scene.js','tools/plaud_link.py'):
                    f=self.project/source
                    receipt['implementation'][source]=hashlib.sha256(f.read_bytes()).hexdigest()
                atomic(dest/(name+'.json'),json.dumps(receipt,indent=2).encode())
                h._json(201,{'ok':True,'file':name+extension,'receipt':name+'.json'});return True
            size=int(h.headers.get('Content-Length','0'))
            if not 0<=size<=5*1024*1024:raise LinkError('INVALID_ARGUMENT','Request too large')
            payload=json.loads(h.rfile.read(size) or b'{}')
            if not isinstance(payload,dict):raise LinkError('INVALID_ARGUMENT','Object required')
            if path in ('/api/plaud/cardputer/input','/api/plaud/cardputer/reset'):
                data,kind=self.proxy(path.rsplit('/',1)[1],payload);self.send(h,data,kind)
            elif path=='/api/plaud/cardputer/start':h._json(202,{'ok':True,**self.start_cardputer()})
            elif path=='/api/plaud/cardputer/import-notes':h._json(200,{'ok':True,**self.import_virtual_notes(payload.get('sessionId'))})
            elif path=='/api/plaud/cardputer/stop':h._json(200,{'ok':True,**self.stop_cardputer()})
            else:
                operation=path.rsplit('/',1)[1]
                result=self.link.dispatch(operation,payload)
                h._json(200,{'ok':True,'result':result})
        except LinkError as exc:h._json(400,{'ok':False,'code':exc.code,'error':str(exc)})
        except (OSError,ValueError,TypeError) as exc:h._json(400,{'ok':False,'code':'INVALID_ARGUMENT','error':str(exc)})
        return True
