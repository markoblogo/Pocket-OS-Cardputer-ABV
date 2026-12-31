import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

spec=importlib.util.spec_from_file_location('assets',Path(__file__).resolve().parents[1]/'tools/emulator/package_assets.py')
assets=importlib.util.module_from_spec(spec);spec.loader.exec_module(assets)

class AssetsTest(unittest.TestCase):
    def test_explicit_member_list_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);source=root/'source'
            for names, directory in [(assets.DEVICE,'device'),(assets.THREE,'three')]:
                for name in names:
                    p=source/directory/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture '+name)
            model = source/'device/cardputer-adv.blend'
            raw = b'BLENDER-v405\0/Users/tester\0/Volumes/Demo/hardware-reference/stamp-markings.png\0'
            model.write_bytes(raw)
            (source/'device/private-recording.wav').write_bytes(b'private fixture')
            path=assets.package(source,root/'out','test1');first=path.read_bytes()
            self.assertEqual(assets.package(source,root/'out','test1').read_bytes(),first)
            with zipfile.ZipFile(path) as z:
                public = z.read('device/cardputer-adv.blend')
                self.assertEqual(len(public), len(raw))
                self.assertEqual(model.read_bytes(), raw)
                self.assertNotIn(b'/Users/', public)
                self.assertNotIn(b'/Volumes/', public)
                self.assertIn(b'//stamp-markings.png', public)
                with self.assertRaises(ValueError):
                    assets.portable_blend(raw + b'/Users/tester/private.txt')
                self.assertIn('device/M5STACK-LICENSE.txt',z.namelist())
                self.assertIn('device/LICENSE_DEJAVU.txt',z.namelist())
                self.assertNotIn('device/private-recording.wav',z.namelist())
            (source/'device/M5STACK-LICENSE.txt').unlink()
            with self.assertRaises(ValueError):assets.package(source,root/'out','test2')

if __name__=='__main__':unittest.main()
