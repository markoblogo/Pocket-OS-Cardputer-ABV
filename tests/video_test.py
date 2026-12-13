import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import prepare_video as video
from emulator.bridge import video_audio


class VideoTest(unittest.TestCase):
    def test_folder_moves_and_conflicts(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ('Music','Films'):
                video.library(root,dict(action='create',name=name))
            source = root/'Video Source'
            for bad in ('..','/tmp','bad/name','.hidden'):
                with self.assertRaises(ValueError):
                    video.library(root,dict(action='create',name=bad))
            for name in ('BOOT.mp4','one.mp4','two.mp4'):
                (source/name).write_text(name)
            request = {'action':'move','from':'','to':'Films','files':['one.mp4','two.mp4']}
            (source/'Films/two.mp4').write_text('prior')
            with self.assertRaises(ValueError):
                video.library(root,request)
            self.assertTrue((source/'one.mp4').exists())
            self.assertEqual((source/'Films/two.mp4').read_text(),'prior')
            with self.assertRaises(ValueError):
                video.library(root,dict(request,files=['BOOT.mp4']))
            video.library(root,dict(request,to='Music'))
            self.assertEqual((source/'Music/one.mp4').read_text(),'one.mp4')
            self.assertFalse((source/'one.mp4').exists())

    def test_jpeg_boundaries(self):
        frame = b'\xff\xd8' + b'x'*107 + b'\xff\xd9'
        self.assertEqual(list(video.frames(io.BytesIO(frame*700))),[frame]*700)
        for data in (frame[:-1], b'x'*16385, b'not-jpeg\xff\xd9'):
            with self.assertRaises(ValueError):
                list(video.frames(io.BytesIO(data)))

    def test_playlist_and_audio(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            folder = root / 'Video Source'
            folder.mkdir()
            sd = root / 'sd'
            sd.mkdir()
            for name in ('BOOT.mp4','Short.mov','Second.mp4'):
                (folder/name).touch()

            def fake(path, out, boot):
                header = struct.pack('<4sI', b'PAV1', 181)
                packet = struct.pack('<I',4) + bytes([boot])*4000 + b'\xff\xd8\xff\xd9'
                out.write_bytes(header + packet*181)
                return 181

            with patch.object(video,'convert',side_effect=fake):
                video.sync(root,sd)
                with patch.object(video.core,'atomic_copy') as copy:
                    video.sync(root,sd)
                    copy.assert_not_called()
                video.library(root,dict(action='create', name='Films'))
                video.library(root,{'action':'move','from':'','to':'Films','files':['Short.mov','Second.mp4']})
                with patch.object(video.core,'atomic_copy') as copy:
                    video.sync(root,sd)
                    copy.assert_not_called()
            index = sd/'video/INDEX.TXT'
            previous = index.read_bytes()
            rows = previous.decode().splitlines()
            self.assertEqual([r[0] for r in rows],['B','F','V'])
            clip = sd/'video'/(rows[2].split('|')[1]+'.PAV')
            with wave.open(io.BytesIO(video_audio(clip,1))) as w:
                self.assertEqual((w.getframerate(), w.getnframes()),(24000,2000))
            with patch.object(video,'convert',side_effect=ValueError), self.assertRaises(ValueError):
                video.sync(root,sd)
            self.assertEqual(index.read_bytes(),previous)


if __name__ == '__main__':
    unittest.main()
