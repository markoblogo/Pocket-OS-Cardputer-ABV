"""Capture the OTA1 layout on a fresh isolated media emulator with synthetic SD."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request

# Firmware Screen IDs in launcher order. Skip Journey until GNSS is available.
MENU = (
    ('music', 2), ('reader', 5), ('notes', 8), ('voice', 12),
    ('clock', 16), ('files', 17), ('decide', 20), ('routines', 21),
    ('settings', 26), ('transfer', 27), ('inbox', 28), ('journey', None),
    ('plaud', 32), ('games', 33), ('video', 35), ('light', 39),
    ('ai', 38), ('gallery', 40),
)


def capture(build, port, output):
    app = build / 'cardputer-abvx-minimal.bin'
    digest = hashlib.sha256(app.read_bytes()).hexdigest()

    def request(path, data=None):
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/{path}', data, timeout=5) as response:
            return response.read()

    def state():
        current = json.loads(request('state'))
        if current['firmware_inputs'].get(app.name) != digest:
            raise RuntimeError('Unexpected emulator build')
        return current

    def save(label):
        png = request('frame.png')
        if not png.startswith(b'\x89PNG\r\n\x1a\n') or png[16:24] != b'\0\0\0\xf0\0\0\0\x87':
            raise RuntimeError('Expected a 240 x 135 PNG')
        (output / (label + '.png')).write_bytes(png)
        print(label, flush=True)

    def step(key, screen, label='', index=None):
        before = state()
        if key:
            request('input', json.dumps({'key': key}).encode())
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            current = state()
            if (current['ui_screen'] == screen and current['frames'] > 2
                    and (index is None or current['ui_launcher_index'] == index)
                    and (not key or (current['key_events'] > before['key_events']
                                     and current['frames'] > before['frames']))):
                time.sleep(.5)
                if label:
                    save(label)
                return
            time.sleep(.1)
        save('failure')
        raise RuntimeError((key, screen, current['ui_screen'], current['ui_launcher_index']))

    output.mkdir(parents=True, exist_ok=False)
    step(None, 0, 'launcher', 0)
    for i, (name, screen) in enumerate(MENU):
        if i:
            step('down', 0, index=i)
        if screen is None:
            continue
        step('enter', screen, name)
        if name == 'clock':
            for mode in ('stopwatch', 'timer', 'alarm'):
                step('right', screen, mode)
        elif name == 'routines':
            step('right', 22, 'statistics')
            step('go', screen)
        elif name == 'settings':
            for _ in range(4):
                step('down', screen)
            step('enter', screen, 'host-editor')
            step('go', screen)
        elif name == 'ai':
            step('h', screen)
            step('i', screen, 'question')
            step('enter', screen)
            time.sleep(3)
            save('reply')
        step('go', 0)
    step('q', 41, 'quick')
    step('up', 41, 'system-row')
    step('enter', 42, 'system')
    step('enter', 42, 'system-refresh')
    step('go', 41)
    step('up', 41, 'sleep')
    step('right', 41, 'sleep-preset')
    step('1', 41, 'sleep-minute')
    step('enter', 41, 'sleep-off')
    step('q', 0, 'return')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('port', type=int)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    capture(args.build, args.port, args.output)
