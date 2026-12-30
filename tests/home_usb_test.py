import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import unittest
from unittest.mock import patch
from home_usb import frame, keychain


class HomeUsbTest(unittest.TestCase):
    def test_frame(self):
        for name, password in [(b'Home Wi-Fi', b' $:% ^! '), (b'X'*32, b'#'*63)]:
            data = frame(b'0123abcd', name, password)
            token, network, key = data.rstrip().split(b':')
            self.assertEqual(token, b'0123abcd')
            self.assertEqual(bytes.fromhex(network.decode()), name)
            self.assertEqual(bytes.fromhex(key.decode()), password)
            self.assertLess(len(data), 208)

    def test_invalid(self):
        for name, password in [(b'', b'x'*8), (b'x'*33, b'x'*8),
                               (b'X', b'x'*7), (b'X', b'x'*64), (b'X', b'a\nbcdefg')]:
            with self.assertRaises(ValueError):
                frame(b'12345678', name, password)

    @patch('home_usb.subprocess.run')
    def test_keychain(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = b'  abc123  \n'
        self.assertEqual(keychain('My Wi-Fi'), b'  abc123  ')
        self.assertIn('My Wi-Fi', run.call_args.args[0])
        run.return_value.returncode = 1
        with self.assertRaises(RuntimeError):
            keychain('My Wi-Fi')


if __name__ == '__main__':
    unittest.main()
