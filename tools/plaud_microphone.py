"""Optional native recording subprocess, started only by explicit UI consent."""
import json
from pathlib import Path
import queue
import subprocess
import threading
from plaud_link import LinkError


class MacMicrophone:
    def __init__(self, helper):
        self.helper = Path(helper) if helper else None
        self.process = None
        self.destination = None
        self.messages = None

    @property
    def available(self):
        return bool(self.helper and self.helper.is_file())

    def _message(self, timeout=30):
        try:
            value = self.messages.get(timeout=timeout)
        except queue.Empty as exc:
            raise LinkError('MIC_PERMISSION_DENIED', 'Microphone did not acknowledge; check macOS permission') from exc
        if value.get('state') == 'error':
            raise LinkError(value.get('code', 'MIC_FAILED'), 'Mac microphone could not record; check permission and input')
        return value

    def start(self, destination):
        self.destination = Path(destination)
        self.destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.messages = queue.Queue()
        self.process = subprocess.Popen([str(self.helper), str(self.destination)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        process = self.process
        def read():
            try:
                for line in process.stdout:
                    try:
                        self.messages.put(json.loads(line))
                    except ValueError:
                        continue
            finally:
                self.messages.put({'state': 'error', 'code': 'MIC_DISCONNECTED'})
        threading.Thread(target=read, daemon=True).start()
        try:
            message = self._message()
            if message.get('state') != 'recording':
                raise LinkError('MIC_FAILED', 'Recorder did not start')
            return message.get('input', 'Default Mac input')
        except Exception:
            self.process.terminate()
            self.process.wait(timeout=5)
            self.process.stdin.close();self.process.stdout.close()
            self.process = None
            raise

    def stop(self):
        if not self.process or self.process.poll() is not None:
            raise LinkError('MIC_DISCONNECTED', 'Recorder stopped unexpectedly; pending output retained')
        self.process.stdin.write('stop\n')
        self.process.stdin.flush()
        try:
            if self._message(10).get('state') != 'saved':
                raise LinkError('MIC_FAILED', 'Recorder did not finalize')
            self.process.wait(timeout=5)
            if self.process.returncode:
                raise LinkError('MIC_FAILED', 'Recorder failed to finalize')
            if self.destination.stat().st_size > 64 * 1024 * 1024:
                raise LinkError('MIC_FAILED', 'Recording exceeds the local import limit; pending output retained')
            data = self.destination.read_bytes()
            if len(data) < 44 or data[:4] != b'RIFF' or data[8:12] != b'WAVE':
                raise LinkError('MIC_FAILED', 'Invalid recorded WAV')
            return data
        finally:
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=5)
            self.process.stdin.close();self.process.stdout.close()
            self.process = None
