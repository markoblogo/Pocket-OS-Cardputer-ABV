"""Loopback HTTPS book transfer with real pinning, staging and Companion jobs."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qsl

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import abvx_companion_app as app
import wifi_books as books
import wifi_sync as ws


assert books.verify_timeout(1024**2) > 90
assert books.verify_timeout(books.MAX_TEXT) > books.MAX_TEXT / 50000


class Device(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def do_GET(self):
        if isinstance(self.connection,ssl.SSLSocket):
            assert self.headers['X-Pocket-Pin']=='12345678'
        else:
            assert not self.headers.get('X-Pocket-Pin')
            self.server.clients.add(self.client_address)
        route = urlsplit(self.path)
        q = dict(parse_qsl(route.query))
        path = q.get('path','')
        data = self.rfile.read(int(self.headers.get('Content-Length',0)))
        d = self.server
        tmp=path.rpartition('/')[0]+'/ABVXUP.TMP'
        if route.path=='/api/status':
            body=f'OK STATUS\nap=ON\nhttp=ON\nmusic={d.enabled}\nbooks={d.enabled}\nsha256=1\nupload=IDLE\ndevice_id={getattr(d,"identity","123456abcdef")}\nresume={getattr(d,"resume",0)}\nfree={d.free}\n'
        elif route.path=='/api/list':
            body=f'OK LIST {path}\n'+''.join(f'F {len(v)} {k[7:]}\n' for k,v in d.files.items() if k.startswith(path+"/"))+'END\n'
        elif route.path=='/api/download':
            body=ws.sha(d.files[path]) if 'digest' in q else d.files[path]
        elif route.path=='/api/upload-begin':
            if path in d.files:
                assert path in ('/books/BOOKS.IDX','/music/INDEX.TXT') and q['base']==ws.sha(d.files[path])
            d.resuming = q.get('resume')=='1'
            start = int(q.get('offset',0))
            if d.resuming:
                assert d.resume and path.endswith(('.TXT','.MP3')) and not path.endswith('INDEX.TXT')
                if start:
                    assert start==len(d.files[tmp])
            d.staged=d.files[tmp] if start else b''
            d.started.append(path)
            body='OK BEGIN\nstored='+path+'\n'
            if d.resuming:
                body+=f'done={start}\n'
        elif route.path=='/api/upload-chunk':
            assert len(d.staged)==int(q['offset']) and 0<len(data)<=(32768 if d.resuming else 4096)
            if d.resuming:
                d.requests.append((len(d.staged),len(data)))
                if getattr(d,'cut',False):
                    d.cut=False
                    d.files[tmp]=d.staged+data[:8192]
                    self.close_connection=True
                    return
            d.staged+=data
            body=f'OK CHUNK\ndone={len(d.staged)}\n'
        elif route.path=='/api/upload-verified':
            assert ws.sha(d.staged)==q['sha256'] and len(d.staged)==int(q['size'])
            if d.interrupt and path.endswith(('.IDX','INDEX.TXT')):
                self.send_error(500)
                return
            if d.resuming:
                d.files.pop(tmp,None)
            d.files[path]=d.staged
            body='OK FINISH'
        else:
            raise AssertionError(route.path)
        if isinstance(body,str):
            body=body.encode()
        self.send_response(200)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_POST=do_GET


def reject(fn):
    try:
        fn()
    except (ValueError,RuntimeError,OSError):
        return
    raise AssertionError('Expected rejection')


def exercise_resume(d,link,root,music):
    d.resume,d.requests,d.cut = 1,[],True
    section = 'music' if music else 'books'
    source = (ws.core.default_music_source if music else ws.core.default_books_source)(root)
    source.mkdir(exist_ok=True)
    file = source / ('Resume.mp3' if music else 'Resume.txt')
    payload = (bytes([255,251]) if music else b'AB') + b'z'*131071
    file.write_bytes(payload)
    tmp = '/'+section+'/ABVXUP.TMP'
    index = '/'+section+('/INDEX.TXT' if music else '/BOOKS.IDX')
    def preview():
        with books.batch(link):
            if music:
                return books.preview_music(link,root,[ws.sha(file.name.encode())])
            return books.preview(link,root)
    plan = preview()
    item = next(i for i in plan[section] if i['source']==file.name)
    msgs=[]
    def sync():
        books.apply(link,root,plan,[item['id']],msgs.append)
    old = d.files.get(index)
    reject(sync)
    assert d.files[tmp]==payload[:8192] and d.files.get(index)==old
    plan=preview()
    d.identity='bbbbbbbbbbbb'
    reject(sync)
    d.identity='123456abcdef'
    d.free=42
    reject(sync)
    d.free=8000000
    file.write_bytes(payload[:-1]+b'y')
    reject(sync)
    file.write_bytes(payload)
    assert len(d.requests)==1
    d.requests.clear()
    if not music:
        d.files[tmp]=b'!'*8192
    else:
        # A full retry would not fit. Only a verified checkpoint earns credit.
        d.free=len(payload)+65535
    sync()
    d.free=8000000
    start=8192 if music else 0
    assert d.requests[0][0]==start and max(n for _,n in d.requests)==32768
    assert sum(n for _,n in d.requests)==len(payload)-start
    assert d.files['/'+section+'/'+item['name']]==payload and tmp not in d.files
    assert any('Resuming at' in m for m in msgs)==music
    # Loss of the final acknowledgement can leave a complete but unpublished stage.
    file.write_bytes(payload+b'1')
    d.files[tmp]=file.read_bytes()
    plan=preview()
    item=next(i for i in plan[section] if i['source']==file.name)
    d.requests.clear()
    sync()
    assert not d.requests and d.files['/'+section+'/'+item['name']]==file.read_bytes()
    file.unlink()
    print(section,'interruption, device, low space, source, prefix, final ACK PASS')


with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    folder=ws.core.default_books_source(root)
    folder.mkdir()
    key, cert=root/'key',root/'cert'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                    '-subj','/CN=fixture','-keyout',key,'-out',cert],check=True,stderr=subprocess.PIPE)
    tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert,key)
    fingerprint=ws.sha(ssl.PEM_cert_to_DER_cert(cert.read_text()))
    cfg=dict(mode='home',ip='192.168.1.3',cert=fingerprint[:12],pin='12345678')
    original=socket.create_connection
    calls=[]
    def connect(addr,*a,**kw):
        assert addr==(cfg['ip'],443)
        calls.append(addr)
        return original(d.server_address,*a,**kw)
    with ThreadingHTTPServer(('127.0.0.1',0),Device) as d, patch.object(socket,'create_connection',connect), \
         patch.object(ws.core,'DEFAULT_LOCAL_ROOT',root):
        d.socket=tls.wrap_socket(d.socket,server_side=True)
        d.enabled=1
        d.free=8000000
        d.interrupt=False
        d.started=[]
        index='/books/BOOKS.IDX'
        old=b'OTHER.TXT|Other|txt|Author\n'
        d.files={index:old,'/books/3MENBOAT.TXT':b'already here','/books/OTHER.TXT':b'other'}
        threading.Thread(target=d.serve_forever,daemon=True).start()
        (folder/'Boat.txt').write_bytes(b'already here')
        (folder/'Copy.txt').write_bytes(b'already here')
        (folder/'New.txt').write_bytes(b'x'*392735)
        (folder/'Invalid.txt').touch()
        def preview():
            return app.STATE.preview_wifi(dict(cfg,section='books'))
        def apply(plan,ids):
            app.STATE.start_wifi(dict(id=plan['id'],confirm=True,actions=ids),False)
        def wait(state):
            for _ in range(500):
                job=app.STATE.snapshot()
                if job['state']!='RUNNING':
                    assert job['state']==state,job['output']
                    return
                time.sleep(.02)
            raise AssertionError('Job timeout')
        plan=preview()
        assert len(calls)==1 and not d.started and plan['duplicates']==1 and len(plan['skipped'])==1
        boat,new=plan['books']
        assert boat['size']==0 and new['size']==392735
        reject(lambda:apply(plan,['wrong']))
        apply(plan,[boat['id']])
        wait('DONE')
        assert d.started==[index] and d.files[index].startswith(old+b'3MENBOAT.TXT|Boat|')
        reject(lambda:apply(plan,[boat['id']]))
        plan=preview()
        assert plan['same']==1
        d.free=1
        apply(plan,[new['id']])
        wait('FAILED')
        assert d.started==[index]
        d.free=8000000
        d.files[index]+=b'FOO.TXT|Foo|txt|\n'
        plan=preview()
        d.files[index]+=b'BAR.TXT|Bar|txt|\n'
        apply(plan,[new['id']])
        wait('FAILED')
        saved=d.files[index]
        d.interrupt=True
        plan=preview()
        count=len(calls)
        apply(plan,[new['id']])
        wait('FAILED')
        assert len(calls)-count<=2 and saved==d.files[index]
        d.interrupt=False
        plan=preview()
        assert plan['books'][0]['size']==0
        apply(plan,[new['id']])
        wait('DONE')
        assert d.started.count('/books/B0001.TXT')==1 and not preview()['books']
        d.enabled=0
        reject(preview)
        music=ws.core.default_music_source(root)
        music.mkdir()
        # Synthetic frame markers, no personal tracks.
        a,b=(bytes([255,251])+bytes([v])*12001 for v in (1,2))
        (music/'A.mp3').write_bytes(a)
        (music/'Copy.MP3').write_bytes(a)
        (music/'Песня.mp3').write_bytes(b)
        (music/'Invalid.mp3').write_bytes(b'invalid')
        (music/'Link.mp3').symlink_to(music/'A.mp3')
        ids=[t['id'] for t in books.music_list(root)]
        assert len(ids)==4
        def music_preview():
            return app.STATE.preview_wifi(dict(cfg,section='music',tracks=ids))
        reject(music_preview)
        d.enabled=1
        reject(lambda:app.STATE.preview_wifi(dict(cfg,section='music',tracks=['../A.mp3'])))
        for size in (8191, 8192):
            short = music/'Short.mp3'
            short.write_bytes(a[:size])
            sid = next(t['id'] for t in books.music_list(root) if t['id'] not in ids)
            check = app.STATE.preview_wifi(dict(cfg,section='music',tracks=[sid]))
            assert check['skipped'] == (['Short.mp3'] if size < 8192 else [])
            assert len(check['music']) == int(size == 8192)
            short.unlink()
        index='/music/INDEX.TXT'
        old=b'M0001.MP3|Old title\nKEEP.MP3|Keep\n'
        d.files.update({index:old,'/music/M0001.MP3':a,'/music/KEEP.MP3':b'keep'})
        d.started.clear()
        plan=music_preview()
        one,two=plan['music']
        assert one['size']==0 and two['size']==len(b) and plan['duplicates']==1
        assert plan['skipped']==['Invalid.mp3'] and not d.started
        reject(lambda:apply(plan,['fake']))
        apply(plan,[one['id']])
        wait('DONE')
        assert d.started==[index] and b'M0001.MP3|A\n' in d.files[index]
        saved=d.files[index]
        plan=music_preview()
        (music/'Песня.mp3').write_bytes(a)
        apply(plan,[two['id']])
        wait('FAILED')
        assert d.started==[index]
        (music/'Песня.mp3').write_bytes(b)
        plan=music_preview()
        d.free=1
        apply(plan,[two['id']])
        wait('FAILED')
        assert d.started==[index]
        d.free=8000000
        d.interrupt=True
        plan=music_preview()
        apply(plan,[two['id']])
        wait('FAILED')
        assert d.files[index]==saved and d.files['/music/M0002.MP3']==b
        d.interrupt=False
        plan=music_preview()
        assert plan['music'][0]['size']==0
        apply(plan,[two['id']])
        wait('DONE')
        assert d.started.count('/music/M0002.MP3')==1 and not music_preview()['music']
        assert two['line'].isascii() and two['line'].encode() in d.files[index] and b'KEEP.MP3|Keep' in d.files[index]
        print('Music over HOME: selection, same-size collision, dedup, stale plan, low space, recovery PASS')
        exercise_resume(d,ws.connection(cfg),root,True)
        d.shutdown()
    print('Books over HOME: reviewed selection, TLS reuse, duplicates, interruption and recovery PASS')

    with ThreadingHTTPServer(('127.0.0.1',0), Device) as d:
        d.enabled, d.free, d.interrupt = 1, 8000000, False
        d.files, d.started, d.clients = {}, [], set()
        threading.Thread(target=d.serve_forever,daemon=True).start()
        link=ws.Transfer('http://127.0.0.1:'+str(d.server_port))
        with books.batch(link):
            plan=books.preview_music(link,root,ids)
        assert not d.files and len(d.clients)==1
        books.apply(link,root,plan,[plan['music'][0]['id']],lambda _:None)
        assert len(d.clients)==2 and d.files['/music/M0001.MP3']==a
        assert d.files['/music/INDEX.TXT']==b'M0001.MP3|A\n'
        exercise_resume(d,link,root,False)
        d.shutdown()
print('Music over DIRECT loopback: empty card, one socket per batch PASS')
