"""No device access. Exercise the same gate used by the local flash worker."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import firmware_versions as fw


def rejected(fn):
    try:
        fn()
    except (ValueError,RuntimeError):
        return
    raise AssertionError('unsafe operation allowed')


with tempfile.TemporaryDirectory() as work, patch.object(fw,'HOME',Path(work)):
    folder = fw.HOME/'staging'
    meta = dict(version='fixture',created=1)
    for target in ('adv','media'):
        meta[target] = {}
        for file in [*fw.FILES.values(),'flasher_args.json']:
            f = folder/target/file
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes((target if file==fw.APP else file).encode())
            meta[target][file]=fw.digest(f)
    fw.LAYOUT=meta['adv'][fw.TABLE]
    manifest=folder/'pair.json'
    manifest.write_text(json.dumps(meta))
    key=fw.digest(manifest)
    folder.rename(fw.HOME/key)
    rejected(lambda:fw.pair('../staging'))
    rejected(lambda:fw.require_tested(key))
    board=fw.HOME/'board'
    board.mkdir()
    (board/'frame.ppm').write_bytes(b'frame')
    (board/'state.json').write_text('{"frames":8,"key_events":0}')
    (board/'manifest.json').write_text(json.dumps({'firmware_inputs':meta['media']}))
    rejected(lambda:fw.accept(key,board))
    (board/'state.json').write_text('{"frames":8,"key_events":2}')
    (board/'manifest.json').write_text(json.dumps({'firmware_inputs':meta['adv']}))
    rejected(lambda:fw.accept(key,board))
    (board/'manifest.json').write_text(json.dumps({'firmware_inputs':meta['media']}))
    fw.accept(key,board)
    assert fw.versions()[0]['tested']
    tool=Mock()
    esp=tool.detect_chip.return_value
    esp.CHIP_NAME='ESP32-S3'
    esp.read_mac.return_value=bytes(6)
    port='/dev/cu.usbmodemTEST'
    backup=Mock(side_effect=RuntimeError('offline'))
    run=lambda:fw.update(key,port,tool,backup)
    rejected(run)
    tool.detect_chip.assert_not_called()
    backup.side_effect=None
    backup.return_value={'device_id':'11'*6}
    rejected(run)
    tool.main.assert_not_called()
    backup.return_value={'device_id':'00'*6}
    writes=[]
    layout=b'incompatible'
    def fake_main(args,esp):
        assert esp is tool.detect_chip.return_value
        if 'read_flash' in args:
            Path(args[-1]).write_bytes(layout)
        else:
            assert args[-3:-1]==['write_flash','0x10000']
            writes.append(Path(args[-1]).read_bytes())
    tool.main.side_effect=fake_main
    rejected(run)
    assert not writes
    layout=fw.TABLE.encode()
    run()
    assert writes==[b'adv']
    (fw.HOME/key/'adv'/fw.APP).write_bytes(b'media')
    rejected(run)
    assert writes==[b'adv']
print('Paired firmware, selection, Voice, identity, layout and ADV-only write guards PASS')
