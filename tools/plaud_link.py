"""Local PLAUD Link coordinator. No device discovery, account access or network I/O."""
import copy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import struct
import threading
import time
import uuid
import wave
from datetime import datetime, timezone


class LinkError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def utc():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp = path.with_name(path.name + '.pending')
    with temp.open('wb') as out:
        os.chmod(temp, 0o600)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, path)


def demo_wav(seconds):
    """Quiet synthetic tone; never samples a microphone or impersonates speech."""
    out = io.BytesIO()
    with wave.open(out, 'wb') as audio:
        audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        samples = min(16000 * 30, max(1600, int(seconds * 16000)))
        audio.writeframes(b''.join(struct.pack('<h', int(300 * math.sin(i * 2 * math.pi * 440 / 16000))) for i in range(samples)))
    return out.getvalue()


class PlaudLink:
    def __init__(self, root, microphone=None, demo_audio=None):
        self.root = Path(root)
        self.lock = threading.RLock()
        self.microphone = microphone
        self.demo_audio = None
        if demo_audio:
            path = Path(demo_audio)
            if not path.is_file() or path.stat().st_size > 10 * 1024 * 1024:
                raise LinkError('INVALID_ARGUMENT', 'Synthetic WAV fixture must be at most 10 MiB')
            payload = path.read_bytes()
            with wave.open(io.BytesIO(payload), 'rb') as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, 16000, 'NONE') or wav.getnframes() > 16000 * 90:
                    raise LinkError('INVALID_ARGUMENT', 'Synthetic WAV must be mono 16-bit 16 kHz, at most 90 seconds')
                self.demo_audio = wav.readframes(wav.getnframes())
        self.started = None
        self.data = {'version': 1, 'enabled': False, 'seq': 0, 'events': [], 'sessions': {},
                     'artifacts': {}, 'requests': {}, 'capture': None, 'selected_session': None}
        path = self.root / 'manifest.json'
        if path.exists():
            try:
                loaded = json.loads(path.read_text())
                if loaded.get('version') != 1 or any(not isinstance(loaded.get(k), dict) for k in ('sessions','artifacts','requests')) or not isinstance(loaded.get('events'),list):
                    raise ValueError('unsupported version')
                self.data = loaded
            except (ValueError, OSError, AttributeError) as exc:
                raise LinkError('RECOVERY_REQUIRED', 'PLAUD Link manifest needs recovery; originals retained') from exc
        if self.data.get('capture') and self.data['capture'].get('state') == 'recording':
            self.data['capture']['state'] = 'interrupted'
            self._event('capture.interrupted', 'Previous process ended; no successful recording assumed')
            self._save()

    def _save(self):
        atomic(self.root / 'manifest.json', json.dumps(self.data, ensure_ascii=False, indent=2).encode())

    def _event(self, kind, message):
        self.data['seq'] += 1
        self.data['events'].append({'seq': self.data['seq'], 'kind': kind, 'observedAt': utc(), 'message': message})
        self.data['events'] = self.data['events'][-120:]

    def snapshot(self):
        with self.lock:
            result = copy.deepcopy(self.data)
            result.pop('requests', None)
            result['fixtureKind'] = 'prerecorded_synthetic_speech' if self.demo_audio is not None else 'tone'
            capture = result.get('capture')
            if capture and capture['state'] == 'recording' and self.started is not None:
                capture['elapsed'] = round(time.monotonic() - self.started, 2)
            result['sources'] = [
                {'sourceId': 'plaud_fixture', 'kind': 'functional_simulation', 'capabilities': ['capture.startStop', 'capture.highlight'], 'label': 'Demo Fixture · synthetic audio'},
                {'sourceId': 'mac_microphone', 'kind': 'mac_microphone', 'capabilities': ['capture.startStop', 'capture.highlight'] if self.microphone and self.microphone.available else [], 'label': 'Mac Microphone · not PLAUD hardware'},
                {'sourceId': 'plaud_cloud', 'kind': 'cloud_import', 'connectionState': 'AUTH_REQUIRED', 'capabilities': [], 'label': 'Not connected · no device telemetry'},
                {'sourceId': 'cardputer_marker', 'kind': 'user_marker', 'capabilities': ['session.note'], 'label': 'User label · not guest file export'}]
            return result

    def _artifact(self, payload, kind, provider, source_id, namespace='local'):
        digest = hashlib.sha256(payload).hexdigest()
        identity = hashlib.sha256((provider + '\0' + namespace + '\0' + source_id + '\0' + kind + '\0' + digest).encode()).hexdigest()
        if identity not in self.data['artifacts']:
            ext = '.wav' if kind == 'audio' else '.md'
            name = 'objects/' + identity + ext
            atomic(self.root / name, payload)
            self.data['artifacts'][identity] = {'id': identity, 'kind': kind, 'provider': provider,
                'namespace': namespace, 'sourceId': source_id, 'sha256': digest, 'bytes': len(payload),
                'importedAt': utc(), 'file': name}
        else:
            path = self.root / self.data['artifacts'][identity]['file']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise LinkError('RECOVERY_REQUIRED', 'Existing object failed verification; no import success assumed')
        return identity

    def _attach(self, session_id, artifact_id):
        session = self.data['sessions'].get(session_id)
        if not session:
            raise LinkError('SESSION_REQUIRED', 'Create or select a session first')
        if artifact_id not in session['artifacts']:
            session['artifacts'].append(artifact_id)

    def dispatch(self, operation, payload):
        if not isinstance(payload, dict):
            raise LinkError('INVALID_ARGUMENT', 'Object required')
        with self.lock:
            if operation == 'enable':
                enabled = payload.get('enabled')
                if not isinstance(enabled, bool):
                    raise LinkError('INVALID_ARGUMENT', 'enabled must be boolean')
                if not enabled and self.data.get('capture') and self.data['capture']['state'] == 'recording':
                    raise LinkError('SOURCE_BUSY', 'Stop recording before disabling PLAUD Link')
                self.data['enabled'] = enabled
                self._save()
                return self.snapshot()
            if not self.data['enabled']:
                raise LinkError('DISABLED', 'Enable PLAUD Link first')
            request_id = payload.get('requestId')
            if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}', request_id):
                raise LinkError('INVALID_ARGUMENT', 'A stable requestId is required')
            fingerprint = hashlib.sha256((operation + json.dumps(payload, sort_keys=True)).encode()).hexdigest()
            previous = self.data['requests'].get(request_id)
            if previous:
                if previous['fingerprint'] != fingerprint:
                    raise LinkError('REQUEST_CONFLICT', 'requestId was already used for a different operation')
                return copy.deepcopy(previous['result'])
            result = self._perform(operation, payload)
            self.data['requests'][request_id] = {'fingerprint': fingerprint, 'result': result}
            while len(self.data['requests']) > 256:
                del self.data['requests'][next(iter(self.data['requests']))]
            self._save()
            return copy.deepcopy(result)

    def _perform(self, operation, p):
        if operation == 'session':
            title = p.get('title', '').strip() if isinstance(p.get('title'), str) else ''
            if not title or len(title) > 160:
                raise LinkError('INVALID_ARGUMENT', 'Use a session title of 1–160 characters')
            sid = uuid.uuid4().hex
            self.data['sessions'][sid] = {'id': sid, 'title': title, 'createdAt': utc(), 'artifacts': [], 'state': 'partial'}
            self.data['selected_session'] = sid
            self._event('session.created', 'Session created')
            return {'sessionId': sid}
        sid = p.get('sessionId') or self.data['selected_session']
        if sid not in self.data['sessions']:
            raise LinkError('SESSION_REQUIRED', 'Create a session first')
        if operation == 'note':
            text = p.get('text')
            provider = p.get('provider', 'mac_note')
            if provider not in ('mac_note', 'cardputer_marker') or not isinstance(text, str) or not text.strip() or len(text) > 16000:
                raise LinkError('INVALID_ARGUMENT', 'A nonempty bounded note and allowed provider are required')
            aid = self._artifact(text.encode(), 'note', provider, p['requestId'])
            self._attach(sid, aid)
            self._event('artifact.added', provider)
            return {'artifactId': aid}
        if operation == 'cardputer_import':
            text = p.get('text')
            if not isinstance(text, str) or len(text.encode()) > 16384 or not text.startswith('POCKET_PLAUD_SESSION_V1\n'):
                raise LinkError('INVALID_ARGUMENT', 'Select a PLAUD session TXT exported by Cardputer')
            header = text.split('\n\n', 1)[0]
            fields = dict(line.split('=', 1) for line in header.splitlines()[1:] if '=' in line)
            source = fields.get('SESSION_ID', '')
            source_state = fields.get('STATE')
            if not re.fullmatch(r'P[0-9]{6}-[0-9]+', source) or source_state not in ('open', 'closed') or fields.get('CLOCK') != 'relative_monotonic_ms':
                raise LinkError('INVALID_ARGUMENT', 'Unsupported Cardputer session header')
            aid = self._artifact(text.encode(), 'session_notes', 'cardputer_session_export', source)
            self._attach(sid, aid)
            self._event('cardputer.imported', 'Cardputer file imported; physical clock alignment is manual')
            return {'artifactId': aid, 'sourceState': source_state}
        if operation == 'import':
            parts, source = p.get('parts'), p.get('recordingId')
            namespace = p.get('namespace', 'manual')
            if not isinstance(source, str) or not source or len(source) > 160 or not isinstance(namespace, str) or not namespace or len(namespace) > 160:
                raise LinkError('INVALID_ARGUMENT', 'Recording ID and namespace required')
            if not isinstance(parts, dict) or not parts or set(parts) - {'transcript', 'summary'}:
                raise LinkError('INVALID_ARGUMENT', 'Select transcript and/or summary')
            if any(not isinstance(text, str) or not text.strip() or len(text.encode()) > 2 * 1024 * 1024 for text in parts.values()):
                raise LinkError('INVALID_ARGUMENT', 'Empty or oversized content')
            result = {}
            for kind, text in parts.items():
                aid = self._artifact(text.encode(), kind, 'plaud_manual_export', source, namespace)
                self._attach(sid, aid)
                result[kind] = aid
            self._event('import.completed', 'Manual export imported; cloud identity unverified')
            return {'parts': result, 'provenance': 'manual_export'}
        if operation != 'capture':
            raise LinkError('CAPABILITY_UNAVAILABLE', 'Unsupported operation')
        action, source = p.get('action'), p.get('sourceId', 'plaud_fixture')
        if source not in ('plaud_fixture', 'mac_microphone'):
            raise LinkError('CAPABILITY_UNAVAILABLE', 'Physical PLAUD recording cannot be controlled')
        capture = self.data.get('capture')
        if action == 'start':
            if capture and capture['state'] == 'recording':
                raise LinkError('SOURCE_BUSY', 'Stop the active capture first')
            cid = uuid.uuid4().hex
            input_name = None
            if source == 'mac_microphone':
                if p.get('consent') is not True:
                    raise LinkError('MIC_PERMISSION_DENIED', 'Explicit microphone consent required')
                if not self.microphone or not self.microphone.available:
                    raise LinkError('CAPABILITY_UNAVAILABLE', 'Native Mac microphone helper is not installed')
                input_name = self.microphone.start(self.root / 'pending' / (cid + '.wav'))
            self.started = time.monotonic()
            self.data['capture'] = {'id': cid, 'sessionId': sid, 'sourceId': source, 'state': 'recording', 'startedAt': utc(), 'elapsed': 0, 'highlights': []}
            if input_name:
                self.data['capture']['inputName'] = input_name
            self._event('capture.started', source)
            return {'captureId': cid, 'state': 'recording'}
        if not capture or capture['state'] != 'recording':
            raise LinkError('SOURCE_BUSY', 'No active recording')
        if source != capture['sourceId'] or sid != capture['sessionId']:
            raise LinkError('SOURCE_BUSY', 'The active source/session must be stopped before switching')
        elapsed = time.monotonic() - self.started
        if action == 'highlight':
            capture['highlights'].append({'offsetSeconds': round(elapsed, 3), 'observedAt': utc()})
            self._event('capture.highlight', source)
            return {'captureId': capture['id'], 'offsetSeconds': round(elapsed, 3)}
        if action != 'stop':
            raise LinkError('INVALID_ARGUMENT', 'Use start, stop or highlight')
        try:
            if source == 'mac_microphone':
                audio = self.microphone.stop()
            elif self.demo_audio is not None:
                out = io.BytesIO()
                with wave.open(out, 'wb') as wav:
                    wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
                    wanted=max(3200,min(16000*90*2,int(elapsed*16000)*2))
                    wav.writeframes(self.demo_audio[:wanted].ljust(wanted,b'\0'))
                audio = out.getvalue()
            else:
                audio = demo_wav(elapsed)
            aid = self._artifact(audio, 'audio', source, capture['id'])
            self._attach(capture['sessionId'], aid)
            metadata = json.dumps({'sourceId': source, 'durationSeconds': round(elapsed, 3), 'highlights': capture['highlights'], 'synthetic': source == 'plaud_fixture', 'fixtureKind': 'prerecorded_synthetic_speech' if source == 'plaud_fixture' and self.demo_audio is not None else 'tone' if source == 'plaud_fixture' else None}, indent=2)
            mid = self._artifact(metadata.encode(), 'capture_metadata', source, capture['id'])
            self._attach(capture['sessionId'], mid)
        except Exception:
            capture['state'] = 'failed'
            self._event('capture.failed', 'Output not marked saved; pending data retained')
            self._save()
            raise
        capture.update(state='saved', elapsed=round(elapsed, 3), artifactId=aid)
        self._event('capture.saved', source)
        return {'captureId': capture['id'], 'state': 'saved', 'artifactId': aid}

    def read_artifact(self, aid):
        with self.lock:
            a = self.data['artifacts'].get(aid)
            if not a:
                raise LinkError('INVALID_ARGUMENT', 'Unknown artifact')
            path = (self.root / a['file']).resolve()
            if not path.is_relative_to(self.root.resolve()):
                raise LinkError('RECOVERY_REQUIRED', 'Invalid artifact path')
            payload = path.read_bytes()
            if hashlib.sha256(payload).hexdigest() != a['sha256']:
                raise LinkError('RECOVERY_REQUIRED', 'Artifact verification failed')
            return payload, 'audio/wav' if a['kind'] == 'audio' else 'text/plain; charset=utf-8'

    def export(self, sid):
        with self.lock:
            session = self.data['sessions'].get(sid)
            if not session:
                raise LinkError('SESSION_REQUIRED', 'Unknown session')
            lines = ['# ' + session['title'].replace('\n', ' '), '', 'Session: ' + sid, '',
                     'Source materials are separate; device clocks and capture starts are not synchronized.', '']
            for aid in session['artifacts']:
                a = self.data['artifacts'][aid]
                lines += ['## ' + a['kind'], '', 'Source: ' + a['provider'], 'Source ID: ' + a['sourceId'],
                          'SHA-256: ' + a['sha256'], '']
                if a['kind'] != 'audio':
                    lines += [(self.root / a['file']).read_text(), '']
                else:
                    lines += ['[' + a['kind'] + '](' + a['file'] + ')', '']
            return '\n'.join(lines).encode()
