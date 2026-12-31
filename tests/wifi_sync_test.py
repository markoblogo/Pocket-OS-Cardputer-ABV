"""Loopback Transfer AP, backed only by synthetic data."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import tempfile
import socket
import ssl
import subprocess
import time
from unittest.mock import patch, MagicMock
import threading
import sys
import json
import urllib.parse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import wifi_sync as ws


class Device(BaseHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except ConnectionResetError:
            # Expected when a mismatched TLS peer is closed before HTTP.
            if hasattr(self, 'command'):
                raise

    def log_message(self,*args):
        pass

    def do_GET(self):
        d=self.server
        parts=urllib.parse.urlsplit(self.path)
        q=dict(urllib.parse.parse_qsl(parts.query))
        route=parts.path[5:]
        path=q.get('path','')
        name=path.split('/')[-1]
        data=self.rfile.read(int(self.headers.get('Content-Length',0)))
        d.requests.append((self.command,route,self.headers.get('X-Pocket-Pin')))
        if (isinstance(self.connection,ssl.SSLSocket) and self.headers.get('X-Pocket-Pin')!='01230987'
                and self.headers.get('X-Pocket-Link')!='f'*64):
            self.send_error(403)
            return
        if route==getattr(d,'missing',None):
            self.send_error(404)
            return
        if route=='pair':
            assert self.command=='POST' and self.headers.get('X-Pocket-Pin')=='01230987'
            text='f'*64
        elif route=='ota':
            assert self.headers['Content-Type']=='application/octet-stream'
            assert self.command=='POST' and q=={'sha256':ws.sha(data)}
            d.images.append(data)
            if d.reply is None:
                self.send_error(404)
                return
            text=d.reply
        elif route=='redirect':
            self.send_response(307)
            self.send_header('Location','/api/ping')
            self.end_headers()
            return
        elif route=='ping':
            text='OK PING\n'
        elif route=='status':
            mode='OPEN' if d.path else 'IDLE'
            text=f'OK STATUS\nap=ON\nhttp=ON\nupload={mode}\npath={d.path}\ndone={len(d.partial)}\ntotal={d.total}\ntime=APPLIED\nepoch={d.epoch}\n'
            if not d.legacy and 'storage' in q:
                text+=f'free={d.free}\ndevice_id={d.device}\nsha256=1\n'
        elif route=='voice/list':
            text=json.dumps(dict(version=1,device_id=d.device,files=[dict(
                name='REC00001.WAV',size=len(d.wav),sha256=ws.sha(d.wav))]))
        elif route=='voice/download':
            text=b'bad' if d.corrupt else d.wav
        elif route=='list':
            text='OK LIST /notes\n'+''.join(f'F {len(v)} {n}\n' for n,v in d.notes.items())+'END\n'
        elif route=='download':
            text=d.notes[name]
        elif route=='upload-begin':
            assert not d.path and name not in d.notes
            d.path=path
            d.partial=b''
            d.total=int(q['size'])
            text=f'OK BEGIN\nstored={path}\n'
        elif route=='upload-chunk':
            assert path==d.path and int(q['offset'])==len(d.partial) and 0<len(data)<=2048
            if d.drop:
                self.send_error(503)
                return
            d.partial+=data
            text=f'OK CHUNK\ndone={len(d.partial)}\n'
        elif route in ('upload-verified','upload-finish'):
            assert (route=='upload-finish')==d.legacy
            assert d.legacy or ws.sha(d.partial)==q['sha256']
            assert len(d.partial)==d.total and path==d.path
            d.notes[name]=d.partial
            d.path=''
            text='OK FINISH\n'
        elif route=='upload-abort':
            d.path=''
            text='OK ABORT'
        elif route=='time-sync':
            d.epoch=q['epoch']
            text='OK TIME QUEUED\n'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(text if isinstance(text,bytes) else text.encode())

    do_POST=do_GET


def fixture(context=None):
    d=HTTPServer(('127.0.0.1',0),Device)
    if context:
        d.socket=context.wrap_socket(d.socket,server_side=True)
    d.requests=[]
    d.images=[]
    d.corrupt=False
    d.reply=b'OK STAGED\n'
    d.notes={'NOTE0001.TXT':b'original'}
    d.wav=b'RIFF'+bytes(4)+b'WAVE'+bytes(48)
    d.device='012345abcdef'
    d.path=d.epoch=''
    d.total=0
    d.partial=b''
    d.legacy=d.drop=False
    d.free=8388608
    threading.Thread(target=d.serve_forever,daemon=True).start()
    return d


def reject(fn):
    try:
        fn()
    except (ValueError,OSError,RuntimeError):
        return
    raise AssertionError('unsafe operation accepted')


def secure_fixture(root):
    key, cert = root/'key.pem', root/'cert.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                    '-subj','/CN=fixture','-keyout',key,'-out',cert],check=True,stderr=subprocess.PIPE)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert,key)
    digest = ws.sha(ssl.PEM_cert_to_DER_cert(cert.read_text()))
    return fixture(context),digest


def wait_job(app, expected):
    for _ in range(500):
        job = app.STATE.snapshot()
        if job['state'] != 'RUNNING':
            assert job['state']==expected, job['output']
            return job['output']
        time.sleep(.02)
    raise AssertionError('Worker timed out')


def handshake_tests():
    home = ws.Home('192.168.1.3', 'a'*12, '12345678')
    first, second = MagicMock(), MagicMock()
    first.connect.side_effect = ConnectionResetError()
    second.sock.getpeercert.return_value = b'fixture'
    home.cert = ws.sha(b'fixture')
    second.request.side_effect = ConnectionResetError()
    with patch.object(ws.http.client, 'HTTPSConnection', side_effect=[first,second]) as factory, \
            patch.object(ws.time, 'sleep'):
        reject(lambda:home.request('/api/ota',64,b'fixture',8))
        assert factory.call_count == 2
        first.request.assert_not_called()
        first.close.assert_called_once()
        second.request.assert_called_once()
        second.close.assert_called_once()
    with patch.object(ws.http.client, 'HTTPSConnection', return_value=first) as factory, \
            patch.object(ws.time, 'sleep'):
        reject(lambda:home.request('/api/status',64,None,8))
        assert factory.call_count == 2
        first.request.assert_not_called()


def home_tests(root):
    import abvx_companion_app as app
    d,digest = secure_fixture(root)
    config = dict(mode='home',ip='172.31.0.7',cert=digest[:12].upper(),pin='01230987')
    real_connect = socket.create_connection
    timeouts = []
    def connect(address,timeout,*args,**kwargs):
        assert address==(config['ip'],443)
        timeouts.append(timeout)
        return real_connect(d.server_address,timeout,*args,**kwargs)

    for ip in ('172.15.0.1','172.32.0.1','0.0.0.0','127.0.0.1','localhost','10.1.1.1:443',
               '10.0.0.01','192.169.0.1','169.254.1.1','100.64.0.1','::1','8.8.8.8'):
        reject(lambda:ws.connection(dict(config,ip=ip)))
    for field in (dict(cert='A'*11),dict(cert='g'*12),dict(pin=12345678),dict(pin='８'*8),
                  dict(pin='1234567'),dict(mode='direct'),dict(port=80)):
        reject(lambda:ws.connection(dict(config,**field)))

    backup=root/'backup'
    key='a'*64
    image=b'ADV'+bytes(range(256))*100
    binary=root/key/'adv'/ws.versions.APP
    binary.parent.mkdir(parents=True)
    binary.write_bytes(image)
    meta={'adv':{ws.versions.APP:ws.sha(image)},'ota':True}
    with d, patch.object(socket,'create_connection',connect), patch.object(app,'BACKUP_ROOT',backup), \
            patch.object(ws.core,'local_root',return_value=root), patch.object(ws.versions,'HOME',root), \
            patch.object(ws.versions,'require_tested',return_value=meta) as tested, \
            patch.object(app.PLAUD,'busy',return_value=False):
        wrong = dict(config,cert='0'*12 if digest[:12]!='0'*12 else '1'*12)
        reject(lambda:app.STATE.preview_wifi(wrong))
        assert not d.requests
        link=ws.connection(config)
        assert link.probe()=='online' and link.home.cert==digest
        with patch.object(ws,'sha',return_value=digest[:12]+('1' if digest[12]=='0' else '0')*52):
            reject(lambda:link.call('ping'))
        assert len(d.requests)==1
        reject(lambda:link.call('redirect'))
        assert len(d.requests)==2
        reject(lambda:app.STATE.preview_wifi(dict(config,pin='12345678')))
        assert d.requests.pop()[2]=='12345678'
        plan=app.STATE.preview_wifi(config)
        action=dict(id=plan['id'],confirm=True,actions=list(ws.ACTIONS))
        app.STATE.forget_wifi(plan['id'])
        reject(lambda:app.STATE.start_wifi(action,False))
        source=root/'Notes Export'
        source.mkdir()
        (source/'HOME.TXT').write_bytes(b'local'*512)
        plan=app.STATE.preview_wifi(config)
        reject(lambda:app.STATE.start_wifi(action,False))
        action['id']=plan['id']
        app.STATE.start_wifi(action,False)
        wait_job(app,'DONE')
        assert d.epoch and d.notes['HOME.TXT']==b'local'*512
        reject(lambda:app.STATE.start_wifi(action,False))
        plan=app.STATE.preview_wifi(config)
        ota=dict(id=plan['id'],version=key,sha256=ws.sha(image),confirm=True)
        reject(lambda:app.STATE.start_wifi(dict(ota,confirm=False),True))
        reject(lambda:app.STATE.start_wifi(dict(ota,sha256='0'*64),True))
        reject(lambda:app.STATE.start_wifi(dict(ota,ip='10.1.1.1'),True))
        tested.side_effect=ValueError('untested')
        reject(lambda:app.STATE.start_wifi(ota,True))
        tested.side_effect=None
        meta['ota']=False
        reject(lambda:app.STATE.start_wifi(ota,True))
        meta['ota']=True
        for bad in (b'',bytes(2097153)):
            binary.write_bytes(bad)
            meta['adv'][ws.versions.APP]=ws.sha(bad)
            reject(lambda:app.STATE.start_wifi(dict(ota,sha256=ws.sha(bad)),True))
        meta['adv'][ws.versions.APP]=ws.sha(image)
        binary.write_bytes(b'changed')
        reject(lambda:app.STATE.start_wifi(ota,True))
        binary.write_bytes(image)
        original=d.device
        d.device='f'*12
        app.STATE.start_wifi(ota,True)
        wait_job(app,'FAILED')
        d.device=original
        d.wav+=bytes(12)
        d.corrupt=True
        ota['id']=app.STATE.preview_wifi(config)['id']
        app.STATE.start_wifi(ota,True)
        wait_job(app,'FAILED')
        assert not d.images
        d.corrupt=False
        for reply in (None,b'OK STAGED',b'OK STAGED\nextra',b'OK STAGED\n'):
            d.reply=reply
            ota['id']=app.STATE.preview_wifi(config)['id']
            app.STATE.start_wifi(ota,True)
            output=wait_job(app,'DONE' if reply==b'OK STAGED\n' else 'FAILED')
            assert timeouts[-1]==180 and d.images[-1]==image
            assert config['pin'] not in output and config['cert'] not in output
            assert (backup/'Voice'/d.device/(ws.sha(d.wav)+'.wav')).read_bytes()==d.wav
        assert 'Staged' in output and ws.sha(image)[:12] in output and 'Enter' in output
        assert all(pin==config['pin'] for _,_,pin in d.requests)
        assert tested.call_args.args==(key,)
        with patch.object(ws,'PAIR_FILE',root/'device.json'):
            assert ws.saved_pair() is None
            reject(lambda:ws.connection(dict(mode='paired',ip=config['ip'])))
            d.missing='status'
            try:
                app.STATE.preview_wifi(dict(config,mode='remember'))
                raise AssertionError('missing inventory must block Preview')
            except RuntimeError as err:
                assert 'Device status unavailable (404)' in str(err)
            d.missing='pair'
            once=app.STATE.preview_wifi(dict(config,mode='remember'))
            assert once['pairingUnavailable'] and not ws.PAIR_FILE.exists()
            ota['id']=once['id']
            app.STATE.start_wifi(ota,True)
            assert 'Staged' in wait_job(app,'DONE')
            assert d.requests[-1][1:] == ('ota',config['pin'])
            d.missing=None
            plan=app.STATE.preview_wifi(dict(config,mode='remember'))
            assert not plan.get('pairingUnavailable')
            assert ws.saved_pair()==dict(cert=digest, token='f'*64, ip=config['ip'])
            assert ws.PAIR_FILE.stat().st_mode & 0o077 == 0
            assert 'f'*64 not in str(plan)
            paired=dict(mode='paired',ip=config['ip'])
            link=ws.connection(paired)
            assert link.probe()=='online' and d.requests[-1][2] is None
            count=len(d.requests)
            with patch.object(ws,'sha',return_value=digest[:12]+'x'*52):
                reject(lambda:link.call('ping'))
            assert len(d.requests)==count
            ws.PAIR_FILE.chmod(0o644)
            reject(lambda:ws.connection(paired))
        d.shutdown()
    print('HOME TLS, full pin, redirects, Voice backup, tested OTA and exact staging PASS')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        handshake_tests()
        home_tests(Path(work))
    with fixture() as d,tempfile.TemporaryDirectory() as work:
        root=Path(work)
        source=root/'Notes Export'
        source.mkdir()
        (source/'NOTE0001.TXT').write_bytes(b'conflict')
        (source/'TEST.TXT').write_bytes(b'abc'*2000)
        link=ws.Transfer('http://127.0.0.1:'+str(d.server_port))
        assert link.probe()=='online'
        with patch.object(ws.socket,'socket') as sock, patch.object(ws.voice,'fetch') as fetch:
            mac=sock.return_value.__enter__.return_value
            mac.getsockname.return_value=('192.168.1.23',123)
            ap=ws.Transfer('http://192.168.4.1')
            assert ap.probe()=='no_address'
            fetch.assert_not_called()
            mac.getsockname.return_value=('192.168.4.2',123)
            fetch.return_value=b'other service'
            assert ap.probe()=='other'
            fetch.side_effect=TimeoutError()
            assert ap.probe()=='no_reply'
        args=link,root,root/'backup'
        preview=lambda:ws.inspect(*args)[0]
        plan=preview()
        assert plan['conflicts']==['NOTE0001.TXT'] and plan['push']==['TEST.TXT']
        sync=lambda:ws.apply(*args,plan['id'],ws.ACTIONS)
        d.device='111111111111'
        reject(sync)
        d.device=plan['device']
        d.free=1
        reject(sync)
        d.free=8388608
        d.drop=True
        reject(sync)
        assert not d.path and 'TEST.TXT' not in d.notes
        d.drop=False
        plan=preview()
        sync()
        assert d.notes['NOTE0001.TXT']==b'original' and d.notes['TEST.TXT']==b'abc'*2000 and d.epoch
        assert (root/'backup/Notes'/d.device/'NOTE0001.TXT').read_bytes()==b'original'
        assert not any(preview()[k] for k in ('pull','push','voice'))
        d.free=-1
        assert not preview()['sd'] and not preview()['push']
        d.free=8388608
        (source/'TOO-LONG-NAME.TXT').write_bytes(b'ignored')
        assert preview()['skipped']==1
        reject(lambda:link.call('redirect'))
        ws.stage(link,root/'backup',d.device,b'ADV'*1024)
        assert d.images==[b'ADV'*1024] and all(pin is None for _,_,pin in d.requests)
        d.notes.clear()
        plan=preview()
        assert plan['sd'] and 'TEST.TXT' in plan['push'] and not plan['pull']
        sync()
        assert d.notes['TEST.TXT']==b'abc'*2000
        d.legacy=True
        (source/'SECOND.TXT').write_bytes(b'legacy')
        plan=preview()
        assert plan['free'] is None and not plan['verified']
        sync()
        assert d.notes['SECOND.TXT']==b'legacy'
        d.shutdown()
    print('Wi-Fi preview, conflicts, interruption, retries, identity, Voice, time and legacy PASS')
