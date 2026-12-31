"""One reviewed DIRECT or HOME session. Discovery never grants access."""
from contextlib import contextmanager
import hashlib
import hmac
import http.client
import ipaddress
import ssl
import json
import os
from pathlib import Path
import re
import socket
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.parse

import abvx_companion as core
import cardputer_time_sync as clock
from cardputer_upload import endpoint, parse_fields
import voice_companion as voice
import firmware_versions as versions

LIMIT = 256 * 1024
ACTIONS = ('pull', 'push', 'voice', 'clock')
BACKUP = Path(os.environ.get('ABVX_BACKUP_ROOT',Path.home()/'ABVxCompanionBackup')).expanduser()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def http_error(code):
    if code in (401, 403):
        return 'Check the session PIN on ADV'
    return f'Transfer returned HTTP {code}'


def valid_note(name):
    return re.fullmatch(r'[A-Za-z0-9_-]{1,8}\.[Tt][Xx][Tt]', name) is not None


PRIVATE_V4 = tuple(map(ipaddress.IPv4Network, ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))


PAIR_FILE = Path.home() / 'Library/Application Support/ABVx Companion/home-pair.json'
DISCOVERY_PORT = 43821


def saved_pair():
    try:
        if PAIR_FILE.is_symlink() or PAIR_FILE.stat().st_mode & 0o077:
            return None
        record = json.loads(PAIR_FILE.read_bytes())
        if isinstance(record, dict) and all(re.fullmatch('[a-f0-9]{64}', record[k])
                                            for k in ('cert', 'token')):
            return record
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def remember(link):
    # Exchange the session PIN for a persistent token only after a successful
    # inventory check. No local or network discovery result contains the token.
    token = link.call('pair', data=b'', limit=64)
    if not re.fullmatch(b'[0-9a-f]{64}', token) or len(link.home.cert) != 64:
        raise RuntimeError('Invalid pairing response')
    PAIR_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PAIR_FILE.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(json.dumps(dict(cert=link.home.cert, token=token.decode(), ip=link.home.ip)).encode())
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(name, PAIR_FILE)
        finally:
            name.unlink(missing_ok=True)


def discover():
    saved = saved_pair()
    query = b'POCKET-ADV ' + secrets.token_hex(8).encode()
    found = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(2):
            sock.sendto(query, ('255.255.255.255', DISCOVERY_PORT))
            until = time.monotonic() + 0.65
            while len(found) < 12:
                remaining = until - time.monotonic()
                if remaining <= 0:
                    break
                sock.settimeout(remaining)
                try:
                    reply, (ip, port) = sock.recvfrom(128)
                except socket.timeout:
                    break
                if port != DISCOVERY_PORT or not any(ipaddress.IPv4Address(ip) in net for net in PRIVATE_V4):
                    continue
                if not re.fullmatch(query + b' [a-f0-9]{64}', reply):
                    continue
                cert = reply[-64:].decode()
                found[ip] = dict(ip=ip, cert=cert[:12], known=bool(saved and saved['cert'] == cert))
    # A router may isolate broadcast traffic. Offer the last address only
    # as a hint. Preview still requires the pinned certificate on every call.
    if saved and not any(row['known'] for row in found.values()):
        try:
            last = ipaddress.IPv4Address(saved.get('ip', ''))
            if any(last in net for net in PRIVATE_V4) and str(last) not in found:
                found[str(last)] = dict(ip=str(last), cert=saved['cert'][:12], known=True, cached=True)
        except ValueError:
            pass
    return sorted(found.values(), key=lambda row: (not row['known'], row['ip']))


class Home:
    def __init__(self, ip, cert, pin):
        if not isinstance(ip, str) or not re.fullmatch(r'[0-9.]{7,15}', ip):
            raise ValueError('Enter the private IPv4 address shown on ADV')
        try:
            address = ipaddress.IPv4Address(ip)
        except ValueError:
            raise ValueError('Invalid HOME IPv4 address') from None
        if str(address) != ip or not any(address in net for net in PRIVATE_V4):
            raise ValueError('HOME requires a private IPv4 address')
        if not isinstance(cert, str) or not re.fullmatch('[a-fA-F0-9]{12}', cert):
            raise ValueError('Enter 12 certificate digits from ADV')
        if not isinstance(pin, str) or not re.fullmatch('[0-9]{8}', pin):
            raise ValueError('Enter the 8-digit session PIN')
        self.ip, self.cert, self.pin = ip, cert.lower(), pin
        self.token = None
        # The displayed fingerprint authenticates the self-signed leaf.
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.check_hostname = False
        self.context.verify_mode = ssl.CERT_NONE

    def _connect(self, timeout):
        # Only retry while opening TLS, before sending credentials or HTTP data.
        for attempt in range(2):
            conn = http.client.HTTPSConnection(self.ip, 443, timeout=timeout, context=self.context)
            conn.auto_open = False
            try:
                conn.connect()
                return conn
            except (ConnectionResetError, ConnectionAbortedError, ConnectionRefusedError,
                    ssl.SSLEOFError, TimeoutError) as error:
                conn.close()
                if attempt:
                    raise RuntimeError('HOME connection failed twice. Restart ADV and reopen Transfer > H. Keep pairing.') from error
                time.sleep(0.75)
            except OSError as error:
                conn.close()
                raise RuntimeError('Cannot open secure HOME connection. Check the network and reopen Transfer.') from error

    _persistent = False
    _idle = None

    @contextmanager
    def batch(self):
        # Scoped to one job. Never share credentials or sockets across previews.
        self._persistent = True
        try:
            yield
        finally:
            self._persistent = False
            if self._idle:
                self._idle.close()
                self._idle = None

    def request(self, path, limit, data, timeout):
        conn, self._idle = self._idle or self._connect(timeout), None
        keep = False
        try:
            digest = sha(conn.sock.getpeercert(binary_form=True))
            if not hmac.compare_digest(digest[:len(self.cert)], self.cert):
                raise ValueError('Certificate mismatch. Check ADV and preview again.')
            self.cert = digest
            headers = {'Connection': 'keep-alive' if self._persistent else 'close'}
            if self._persistent:
                conn.sock.settimeout(timeout)
            if self.token:
                headers['X-Pocket-Link'] = self.token
            else:
                headers['X-Pocket-Pin'] = self.pin
            if data is not None:
                headers['Content-Type'] = 'application/octet-stream'
            conn.request('GET' if data is None else 'POST', path, body=data, headers=headers)
            with conn.getresponse() as response:
                if response.status != 200:
                    raise urllib.error.HTTPError(path, response.status, 'Transfer rejected', {}, None)
                body = response.read(limit + 1)
                if len(body) > limit or response.length:
                    raise RuntimeError('Invalid Transfer response size')
                keep = self._persistent and not response.will_close and conn.sock is not None
                return body
        except (ssl.SSLError, http.client.HTTPException):
            raise RuntimeError('Secure connection interrupted. Check ADV.') from None
        finally:
            if keep:
                self._idle = conn
            else:
                conn.close()


def connection(payload):
    if payload == {} or payload == {'mode': 'direct'}:
        return Transfer()
    if payload.get('mode') == 'paired' and set(payload) == {'mode','ip'}:
        record = saved_pair()
        if not record:
            raise ValueError('Pair this Mac again.')
        home = Home(payload['ip'], record['cert'][:12], '00000000')
        home.cert, home.token, home.pin = record['cert'], record['token'], None
        return Transfer(home=home)
    if payload.get('mode') == 'home' and set(payload) == {'mode','ip','cert','pin'}:
        return Transfer(home=Home(payload['ip'], payload['cert'], payload['pin']))
    raise ValueError('Select DIRECT or enter the HOME details on ADV')


class Transfer:
    def __init__(self, base=voice.DEVICE_URL, *, home=None):
        self.home = home
        self.base = "" if home else voice.device_url(base)
        self._direct = None

    @contextmanager
    def media_batch(self):
        if self.home:
            with self.home.batch():
                yield
            return
        # The validated AP or loopback address is fixed for this job.
        target = urllib.parse.urlsplit(self.base)
        conn = http.client.HTTPConnection(target.hostname, target.port)
        self._direct = conn
        try:
            yield
        finally:
            self._direct = None
            conn.close()

    def probe(self):
        # UDP connect selects the local route without transmitting a datagram.
        if self.base.startswith('http://192.168.4.1'):
            try:
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                    sock.connect(('192.168.4.1',80))
                    if not sock.getsockname()[0].startswith('192.168.4.'):
                        return 'no_address'
            except OSError:
                return 'no_address'
        try:
            body=self.call('ping',limit=64,timeout=2)
            return 'online' if body.strip()==b'OK PING' else 'other'
        except urllib.error.HTTPError:
            return 'other'
        except (OSError,RuntimeError):
            return 'no_reply'

    def call(self, route, data=None, limit=8192, timeout=None, **query):
        if timeout is None:
            timeout = 20 if route.startswith('voice/') else 8
        url = endpoint(self.base, route, **query)
        if self.home:
            return self.home.request(url, limit, data, timeout)
        if self._direct:
            conn = self._direct
            conn.timeout = timeout
            if conn.sock:
                conn.sock.settimeout(timeout)
            try:
                # http.client never follows redirects or uses environment proxies.
                conn.request('GET' if data is None else 'POST', endpoint('', route, **query),
                             body=data, headers={'Content-Type':'application/octet-stream'})
                with conn.getresponse() as response:
                    if response.status != 200:
                        raise urllib.error.HTTPError(url, response.status, 'Transfer rejected', {}, None)
                    body = response.read(limit+1)
                    if len(body) > limit or response.length:
                        raise RuntimeError('Invalid Transfer response size')
                    return body
            except http.client.HTTPException:
                conn.close()
                raise RuntimeError('DIRECT interrupted. Preview again.') from None
        return voice.fetch(url, limit, data=data, timeout=timeout)

    def status(self, inspect=False):
        raw = self.call('status', **({'storage':1} if inspect else {})).decode()
        info = parse_fields(raw)
        if not raw.startswith('OK STATUS\n') or (not self.home and info.get('ap')!='ON') or info.get('http')!='ON':
            raise ValueError('Open Transfer on ADV')
        return info

    def download(self, name, size):
        data = self.call('download',path='/notes/'+name,limit=LIMIT)
        if len(data)!=size:
            raise ValueError('Incomplete note download')
        return data

    def notes(self):
        raw = self.call('list',path='/notes',limit=128*1024).decode().splitlines()
        if raw[:1]!=['OK LIST /notes'] or raw[-1:]!=['END']:
            raise ValueError('Incomplete notes list')
        files, skipped, total = {}, 0, 0
        for line in raw[1:-1]:
            kind, length, name = line.split(' ',2)
            if kind!='F' or not name.lower().endswith('.txt'):
                continue
            if not valid_note(name) or not 0<=int(length)<=LIMIT:
                skipped+=1
                continue
            total+=int(length)
            if total>16*1024**2 or len(files)>=512 or name.upper() in files:
                raise ValueError('Large or ambiguous library. Use the SD reader.')
            files[name.upper()] = self.download(name,int(length))
        return files, skipped

    def upload(self, name, data, verified):
        if not valid_note(name) or not 0<len(data)<=LIMIT:
            raise ValueError('Invalid note')
        path, size = '/notes/'+name, len(data)
        reply = self.call('upload-begin',b'',path=path,size=size).decode()
        if not reply.startswith('OK BEGIN\n') or parse_fields(reply).get('stored')!=path:
            raise ValueError('Upload rejected')
        try:
            for offset in range(0,size,2048):
                chunk = data[offset:offset+2048]
                expected = offset+len(chunk)
                try:
                    ack = self.call('upload-chunk',chunk,path=path,offset=offset,total=size).decode()
                    if not ack.startswith('OK CHUNK\n') or parse_fields(ack).get('done')!=str(expected):
                        raise ValueError('Invalid chunk acknowledgement')
                except OSError:
                    info = self.status()
                    if (info.get('upload'),info.get('path'),info.get('done'),info.get('total'))!=(
                            'OPEN',path,str(expected),str(size)):
                        raise
            route = 'upload-verified' if verified else 'upload-finish'
            reply = self.call(route,b'',path=path,size=size,timeout=45,**({'sha256':sha(data)} if verified else {}))
            if reply.strip()!=b'OK FINISH':
                raise ValueError('Device did not confirm upload')
        except Exception:
            try:
                if self.status().get('path')==path:
                    self.call('upload-abort',b'',path=path)
            except Exception:
                pass
            raise
        if self.download(name,size)!=data:
            raise ValueError('Read-back failed. Check the SD before retrying.')

    def set_clock(self):
        epoch=int(time.time())
        if not self.call('time-sync',b'',epoch=epoch,offset=clock.local_offset_minutes(epoch)).startswith(b'OK TIME QUEUED'):
            raise ValueError('Clock request rejected')
        for _ in range(10):
            time.sleep(.15)
            state=self.status()
            if state.get('time')=='APPLIED' and state.get('epoch')==str(epoch):
                return
        raise ValueError('Time not confirmed')


def inspect(link, root, backup):
    info=link.status(True)
    if info.get('upload')!='IDLE':
        raise ValueError('Transfer busy. Wait or restart Transfer.')
    inventory=voice.inventory(link.call)
    device=inventory['device_id']
    if info.get('device_id',device)!=device:
        raise ValueError('Device changed')
    free=int(info['free']) if 'free' in info else None
    remote, skipped, available = {}, 0, free!=-1
    if available:
        try:
            remote,skipped=link.notes()
        except urllib.error.HTTPError as error:
            if error.code!=500:
                raise
            available=False
    pull, push, conflicts = {}, {}, []
    target=backup/'Notes'/device
    for name,data in remote.items():
        paths=[target/name,target/(Path(name).stem+'-'+sha(data)+'.TXT')]
        if not any(p.is_file() and core.file_sha256(p).hex()==sha(data) for p in paths):
            pull[name]=data
    source=core.default_notes_source(root)
    seen=set()
    if available and source.is_dir() and not source.is_symlink():
        for path in sorted(source.iterdir()):
            if path.name.startswith('.') or path.suffix.lower()!='.txt':
                continue
            name=path.name.upper()
            if path.is_symlink() or not path.is_file() or not valid_note(path.name) or not 0<path.stat().st_size<=LIMIT:
                skipped+=1
                continue
            if name in seen:
                raise ValueError('Duplicate FAT name in Notes Export')
            seen.add(name)
            data=path.read_bytes()
            if name in remote:
                if data!=remote[name]:
                    conflicts.append(name)
                else:
                    pull.pop(name,None)
            else:
                if len(push)>=512 or sum(map(len,push.values()))+len(data)>16*1024**2:
                    raise ValueError('Ambiguous or oversized Notes Export folder')
                push[name]=data
    recordings=[]
    for item in inventory['files']:
        path=backup/'Voice'/device/(item['sha256']+'.wav')
        if not path.is_file() or core.file_sha256(path).hex()!=item['sha256']:
            recordings.append(item['name'])
    size=sum(map(len,push.values()))
    verified=info.get('sha256')=='1'
    identity=[device,verified,available,inventory['files'],recordings,conflicts,skipped,
              {k:sha(v) for k,v in push.items()},{k:sha(v) for k,v in pull.items()}]
    return dict(id=sha(json.dumps(identity,sort_keys=True).encode()),device=device,verified=verified,
                sd=available,free=free,pull=sorted(pull),push=sorted(push),voice=recordings,
                conflicts=conflicts,skipped=skipped,size=size),pull,push


def apply(link, root, backup, token, actions, report=print):
    plan,pull,push=inspect(link,root,backup)
    if plan['id']!=token or not actions or not set(actions)<=set(ACTIONS):
        raise ValueError('Device or files changed. Preview again.')
    if 'push' in actions and plan['free'] is not None and plan['size']>plan['free']:
        raise ValueError('Insufficient SD space')
    if 'pull' in actions and pull:
        dest=backup/'Notes'/plan['device']
        dest.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as work:
            for i,(name,data) in enumerate(pull.items(),1):
                file=Path(work)/name
                file.write_bytes(data)
                core.backup_version(file,dest)
                report(f'Notes → Mac {i}/{len(pull)}')
    if 'voice' in actions and plan['voice']:
        voice.offload(backup/'Voice',link.call,expected=plan['device'],report=report)
    if 'push' in actions:
        for i,(name,data) in enumerate(push.items(),1):
            status=link.status()
            if status.get('upload')!='IDLE' or voice.inventory(link.call)['device_id']!=plan['device']:
                raise ValueError('Device changed or busy')
            link.upload(name,data,plan['verified'])
            report(f'Notes → ADV {i}/{len(push)}')
    if 'clock' in actions:
        if voice.inventory(link.call)['device_id']!=plan['device']:
            raise ValueError('Device changed')
        link.set_clock()
        report('Clock confirmed')
    report('Wi-Fi sync complete. Originals retained.')


def ota_image(key, digest):
    meta = versions.require_tested(key)
    if meta.get('ota') is not True:
        raise ValueError('Select a tested OTA build in Firmware')
    path = versions.HOME/key/'adv'/versions.APP
    with path.open('rb') as binary:
        image = binary.read(2097152 + 1)
    if not 0 < len(image) <= 2097152 or digest != meta['adv'][versions.APP] or sha(image) != digest:
        raise ValueError('Invalid ADV image or SHA-256. Check Firmware.')
    return image


def stage(link, backup, device, image, report=print):
    def check_device():
        status = link.status(True)
        if status.get('device_id') != device or status.get('upload') != 'IDLE':
            raise ValueError('ADV changed or busy. Preview again.')

    check_device()
    report('Backing up Voice to Mac…')
    receipt = voice.offload(backup/'Voice', link.call, expected=device, report=report)
    inventory = voice.inventory(link.call)
    if inventory['device_id'] != device or inventory['files'] != receipt['files']:
        raise ValueError('Voice changed. Preview again.')
    check_device()
    digest = sha(image)
    report('Sending ADV ' + digest[:12] + ' · Keep connected')
    try:
        reply = link.call('ota', image, limit=64, timeout=180, sha256=digest)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError('Wi-Fi update unavailable on this ADV') from None
        raise
    if reply != b'OK STAGED\n':
        raise ValueError('Staging unconfirmed. Check ADV.')
    report('Staged · Compare ' + digest[:12] + ' on ADV before pressing Enter.')


if __name__=='__main__':
    try:
        with core.storage_lock():
            apply(Transfer(),core.local_root(),BACKUP,sys.argv[1],sys.argv[2:])
    except Exception as exc:
        raise SystemExit(f'Wi-Fi sync stopped: {exc}. Reconnect and preview again.') from None
