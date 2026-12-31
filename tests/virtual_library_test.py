"""Atomic, device-free virtual library publication and large media response."""
from pathlib import Path
from unittest.mock import patch
import io
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import virtual_library as v
from plaud_routes import PlaudRoutes


def prepare(folder, old):
    (folder/'sd').mkdir()
    (folder/'sd.img').write_bytes(bytes(512))
    (folder/'media.json').write_text(json.dumps({'kind':'virtual_sd_from_local_sources','size':512}))


with tempfile.TemporaryDirectory() as work:
    base = Path(work)
    v.refresh(base,prepare)
    first = v.current(base)
    assert first
    try:
        v.refresh(base,lambda folder,old: None)
    except ValueError:
        pass
    else:
        raise AssertionError('Incomplete card published')
    assert v.current(base)==first
    v.refresh(base,prepare)
    assert v.current(base)!=first and not first.exists()
    (base/'current').write_text('../music')
    assert v.current(base) is None

data = bytes(2*1024**2)
with patch('urllib.request.build_opener') as opener:
    stream = io.BytesIO(data)
    stream.headers = {'Content-Type':'audio/mpeg'}
    opener.return_value.open.return_value = stream
    assert PlaudRoutes.proxy('media/T0001.MP3')[0] == data
print('Virtual SD publication, rollback and media proxy PASS')
