"""Check an isolated emulator-media run with a synthetic SD containing a book."""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path


def smoke(build, port):
    url = f'http://127.0.0.1:{port}'
    app = build / 'cardputer-abvx-minimal.bin'
    digest = hashlib.sha256(app.read_bytes()).hexdigest()

    def request(endpoint, data=None):
        with urllib.request.urlopen(url + endpoint, data, timeout=4) as r:
            return r.read()

    def wait(screen, index=None, previous=-1):
        deadline = time.monotonic() + 30
        while True:
            state = json.loads(request('/state'))
            if state['firmware_inputs'].get(app.name) != digest:
                raise RuntimeError('Unexpected firmware')
            if (state['ui_screen'] == screen and state['frames'] > previous
                    and (index is None or state['ui_launcher_index'] == index)):
                return state
            if time.monotonic() > deadline:
                raise RuntimeError((screen, index, state['ui_screen'], state['ui_launcher_index']))
            time.sleep(.15)

    state = json.loads(request('/state'))
    if state['ui_screen'] == 65536:
        wait(65536, 0)
        request('/input', b'{"key":"space"}')
    state = wait(0, 0, 2)
    for key, screen, index in [('down',0,1), ('enter',5,None), ('enter',6,None),
                               ('1',7,None), ('back',6,None), ('back',5,None), ('back',0,None)]:
        time.sleep(.65)
        request('/input', json.dumps({'key':key}).encode())
        before = state
        state = wait(screen, index, before['frames'])
        if state['key_events'] <= before['key_events']:
            raise RuntimeError('Missing keyboard input')
        frame = request('/frame.png')
        if not frame.startswith(b'\x89PNG\r\n\x1a\n'):
            raise RuntimeError('Invalid display frame')
        print(key, screen, state['frames'], hashlib.sha256(frame).hexdigest()[:12], flush=True)


if __name__ == '__main__':
    smoke(Path(sys.argv[1]), int(sys.argv[2]))
