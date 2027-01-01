"""Synthetic ADV and Virtual SD. Exercise the real preview, chunk and publish code."""
import contextlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import wifi_visual as v
from wifi_sync import sha


class Device:
    media_batch = contextlib.nullcontext
    free = 50000000
    identity = '012345abcdef'
    support = '1'
    cut = True

    def __init__(self):
        self.files = {}
        self.starts = []

    def status(self, _):
        return dict(upload='IDLE', device_id=self.identity, sha256='1', free=str(self.free),
                    resume='1', video=self.support, gallery=self.support)

    def call(self, cmd, data=None, *, path, **args):
        tmp = path.rpartition('/')[0]+'/ABVXUP.TMP'
        if cmd == 'list':
            rows = ''.join(f'F {len(b)} {k.split("/")[-1]}\n' for k,b in self.files.items() if k.startswith(path+'/'))
            return f'OK LIST {path}\n{rows}END\n'.encode()
        if cmd == 'download':
            return sha(self.files[path]).encode() if args.get('digest') else self.files[path]
        if cmd == 'upload-begin':
            assert 'music' not in args
            if path in self.files:
                assert path.endswith('/INDEX.TXT') and args['base']==sha(self.files[path])
            start = args.get('offset',0)
            self.starts.append((path,start))
            if not start:
                self.files[tmp] = b''
            assert len(self.files[tmp])==start
            return f'OK BEGIN\nstored={path}\ndone={start}\n'.encode()
        if cmd == 'upload-chunk':
            assert len(self.files[tmp])==args['offset'] and len(data)<=32768
            self.files[tmp]+=data
            if self.cut:
                self.cut=False
                raise ConnectionError
            return f'OK CHUNK\ndone={len(self.files[tmp])}\n'.encode()
        assert cmd=='upload-verified' and args['sha256']==sha(self.files[tmp])
        self.files[path]=self.files.pop(tmp)
        return b'OK FINISH'


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Expected rejection')


for section, ext in v.EXT.items():
    with tempfile.TemporaryDirectory() as tmp, patch.object(v.virtual_library,'HOME',Path(tmp)):
        folder = Path(tmp)/'card-12345678'
        root = folder/'sd'/section
        root.mkdir(parents=True)
        (folder/'sd.img').write_bytes(b'x')
        (Path(tmp)/'current').write_text(folder.name)
        data = b'fixture'*10000
        digest = sha(data)
        key = digest[:8].upper()
        name = key+ext
        asset = '/'+section+'/'+name
        index = '/'+section+'/INDEX.TXT'
        (root/name).write_bytes(data)
        if section=='video':
            row = f'V|{key}|Test\n'
            before = 'B|00112233|Intro\nV|12345678|Keep\n'
            header = 'F|00000001|New\n'
        else:
            row = f'{key}|960x540|Test\n'
            before = '12345678|100x100|Keep\n'
            header = '@ALBUM@@|New\n'
        (root/v.INDEX).write_text(header+row)
        manifest = dict(size=1,kind='virtual_sd_from_local_sources',
                        files=[dict(path=section+'/'+p.name,sha256=sha(p.read_bytes())) for p in root.iterdir()])
        (folder/'media.json').write_text(json.dumps(manifest))
        d = Device()
        d.files[index] = before.encode()
        d.support='0'
        reject(lambda:v.preview(d,section))
        d.support='1'
        with patch.object(v.media,'MAX_TRACK',1024):
            assert v.preview(d,section)['skipped']
        plan = v.preview(d,section)
        def run():
            v.apply(d,plan,[digest],lambda _:None)
        d.identity='123456abcdee'
        reject(run)
        d.identity='012345abcdef'
        d.free=1
        reject(run)
        d.free=50000000
        (root/name).write_bytes(b'z'*len(data))
        reject(run)
        (root/name).write_bytes(data)
        d.files[index]=b''
        reject(run)
        d.files[index]=before.encode()
        assert not d.starts
        try:
            run()
        except ConnectionError:
            pass
        assert d.files[index]==before.encode() and asset not in d.files
        plan=v.preview(d,section)
        run()
        assert d.starts==[(asset,0),(asset,32768),(index,0)]
        assert d.files[index]==(before+header+row).encode()
        assert d.files[asset]==data
        d.files[index]=(before+row).encode()
        plan=v.preview(d,section)
        d.files[asset]=b'z'*len(data)
        reject(run)
        d.files[asset]=data
        run()
        assert d.files[index]==(before+header+row).encode() and len(d.starts)==4
        plan=v.preview(d,section)
        run()
        assert len(d.starts)==4
        reject(lambda:v.parse(section,b'../broken\n'))
        reject(lambda:v.parse(section,(header+header).encode()))
print('Visual media resume, catalog moves and conflicts OK')

original = b'V|00000001|One\nV|00000002|Two\nV|00000003|Three\n'
remote = v.parse('video', original)
local = v.parse('video', b'V|00000003|Three\nV|00000001|First\n')
assert v.merge('video', remote, local, {'00000001'}) == original.replace(b'One', b'First')
assert v.merge('video', remote, local, {'00000001','00000003'}) == (
    b'V|00000003|Three\nV|00000002|Two\nV|00000001|First\n')
