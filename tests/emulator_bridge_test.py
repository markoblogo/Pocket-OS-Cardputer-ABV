#!/usr/bin/env python3
"""Synthetic checks for the emulator's automation boundary."""
import importlib.util
from pathlib import Path
import struct
import unittest
import zlib

spec = importlib.util.spec_from_file_location("bridge", Path(__file__).resolve().parents[1] / "tools/emulator/bridge.py")
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class EmulatorBridgeTest(unittest.TestCase):
    def test_arrow_uses_firmware_navigation_position(self):
        self.assertEqual(bridge.key_events("down"), [(3, 11, 1), (3, 11, 0)])
        self.assertEqual(bridge.key_events("enter"), [(2, 13, 1), (2, 13, 0)])
        with self.assertRaises(ValueError):
            bridge.key_events("run-shell")

    def test_modifiers_and_go_have_real_press_release(self):
        self.assertEqual(bridge.key_events("shift", "down"), [(2, 1, 1)])
        self.assertEqual(bridge.key_events("shift", "up"), [(2, 1, 0)])
        self.assertEqual(bridge.key_events("go"), [(4, 0, 1), (4, 0, 0)])
        self.assertEqual(bridge.key_events("back"), [(2, 12, 1), (2, 12, 0)])
        with self.assertRaises(ValueError):
            bridge.key_events("enter", "shell")

    def test_audio_route_does_not_invent_headphones(self):
        self.assertEqual(bridge.audio_route_from_profiler({})['route'], 'unknown')
        for name, route in [('Динамики MacBook Air', 'speakers'), ('AirPods Pro', 'headphones'), ('USB Audio', 'unknown')]:
            data = {'SPAudioDataType':[{'_items':[{'_name':name,'coreaudio_default_audio_output_device':'spaudio_yes'}]}]}
            self.assertEqual(bridge.audio_route_from_profiler(data)['route'], route)

    def test_adv_panel_color_order(self):
        header = b"P6\n240 135\n255\n"
        host = bytes.fromhex("0000ff 00ff00 ff0000 ffffff 000000")
        panel = bytes.fromhex("ff0000 00ff00 0000ff ffffff 000000")
        self.assertEqual(bridge.adv_panel_ppm(header + host * 6480), header + panel * 6480)
        with self.assertRaises(ValueError):
            bridge.adv_panel_ppm(header)

    def test_png_preserves_guest_pixels(self):
        pixels = bytes([255, 0, 0]) * (240 * 135)
        png = bridge.png_from_ppm(b"P6\n240 135\n255\n" + pixels)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        cursor = 8
        compressed = b""
        while cursor < len(png):
            length = struct.unpack(">I", png[cursor:cursor + 4])[0]
            kind = png[cursor + 4:cursor + 8]
            payload = png[cursor + 8:cursor + 8 + length]
            crc = struct.unpack(">I", png[cursor + 8 + length:cursor + 12 + length])[0]
            self.assertEqual(zlib.crc32(kind + payload), crc)
            if kind == b"IDAT":
                compressed += payload
            cursor += 12 + length
        self.assertEqual(zlib.decompress(compressed), (b"\0" + bytes([255, 0, 0]) * 240) * 135)
        with self.assertRaises(ValueError):
            bridge.png_from_ppm(b"P6\n240 135\n255\n")


if __name__ == "__main__":
    unittest.main()
