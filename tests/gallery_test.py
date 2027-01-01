"""Gallery publication safety and orientation on synthetic color charts."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import prepare_gallery as gallery


class GalleryTest(unittest.TestCase):
    def test_album_retry_and_reject(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            sd=root/'sd'
            sd.mkdir()
            album=root/gallery.SOURCE/'Places'
            album.mkdir(parents=True)
            gallery.sync(root,sd,optional=True)
            self.assertFalse((sd/'gallery').exists())
            for name in ['One.png','Two.jpg']:
                (album/name).write_bytes(b'photo')
            with patch.object(gallery,'convert',return_value=(b'abc',960,540)):
                gallery.sync(root,sd)
                gallery.sync(root,sd)
            index=sd/'gallery/INDEX.TXT'
            initial=index.read_bytes()
            self.assertEqual(initial,b'@ALBUM@@|Places\nBA7816BF|960x540|One\n')
            with patch.object(gallery,'convert',side_effect=ValueError('bad input')):
                with self.assertRaises(ValueError):
                    gallery.sync(root,sd)
            self.assertEqual(index.read_bytes(),initial)
            self.assertEqual(len(list(index.parent.glob('*.JPG'))),1)
            index.write_bytes(b'personal file')
            with self.assertRaises(ValueError):
                gallery.sync(root,sd)
            self.assertEqual(index.read_bytes(),b'personal file')

    def test_orientation(self):
        try:
            ff=gallery.binary('ffmpeg')
        except RuntimeError:
            self.skipTest('No FFmpeg')
        with tempfile.TemporaryDirectory() as work:
            for size,expected in [('320x180',(960,540)),('180x320',(960,540)),('180x180',(540,540))]:
                p=Path(work)/(size+'.png')
                subprocess.run([ff,'-v','error','-f','lavfi','-i',
                    'color=blue:s='+size+',drawbox=x=0:y=0:w=iw/2:h=ih:color=red:t=fill',
                    '-frames:v','1','-threads','1',str(p)],check=True)
                payload,w,h=gallery.convert(p)
                self.assertEqual((w,h),expected)
                pixels=subprocess.check_output([ff,'-v','error','-i','pipe:0','-vf','scale=8:8',
                    '-pix_fmt','rgb24','-f','rawvideo','pipe:1'],input=payload)
                # Source left is red. After CCW rotation it occupies the bottom.
                for x,y in [(1,1),(6,6),(1,6),(6,1)]:
                    pos=(y*8+x)*3
                    self.assertEqual(pixels[pos]>pixels[pos+2],y>3 if size=='180x320' else x<4)


if __name__=='__main__':
    unittest.main()
