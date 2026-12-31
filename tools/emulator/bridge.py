#!/usr/bin/env python3
"""Loopback-only frame/button bridge for the patched Cardputer QEMU.

Framewright may GET /state, GET /frame.png and POST /input {"key":"enter"}.
Frames are decoded from emulated ST7789 traffic; input uses the TCA8418 FIFO.
"""
import argparse
import hashlib
import os
import re
import time
import subprocess
import platform
import socket
from urllib.parse import urlsplit
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import struct
import threading
import zlib

ROWS = [
    ["esc", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "=", "del"],
    ["tab", "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "[", "]", "\\"],
    ["fn", "shift", "a", "s", "d", "f", "g", "h", "j", "k", "l", ";", "'", "enter"],
    ["ctrl", "opt", "alt", "z", "x", "c", "v", "b", "n", "m", ",", ".", "/", "space"],
]
CELLS = {key: (r, c) for r, row in enumerate(ROWS) for c, key in enumerate(row)}
CELLS["go"] = (4, 0)
CELLS["back"] = (2, 12)
ARROWS = {"up": ";", "down": ".", "left": ",", "right": "/"}


def key_events(key, action="tap"):
    if action not in ("tap", "down", "up"):
        raise ValueError("Invalid key action")
    if action != "tap":
        if key not in CELLS:
            raise ValueError("Raw key name required")
        return [(*CELLS[key], int(action == "down"))]
    modifiers = ["fn"] if key == "esc" else []
    key = ARROWS.get(key, key)
    if key not in CELLS:
        raise ValueError("Unknown key")
    keys = modifiers + [key]
    return [(*CELLS[k], 1) for k in keys] + [(*CELLS[k], 0) for k in reversed(keys)]


def audio_route_from_profiler(data):
    report = {"route":"unknown","method":"system_profiler","emulated_audio":False}
    for group in data.get("SPAudioDataType", []):
        for device in group.get("_items", []):
            if device.get("coreaudio_default_audio_output_device") != "spaudio_yes":
                continue
            name = (str(device.get("_name", "")) + " " + str(device.get("coreaudio_output_source", ""))).lower()
            if any(word in name for word in ("headphone", "airpods", "науш", "casque")):
                report["route"] = "headphones"
            elif any(word in name for word in ("speaker", "динамик", "haut-parleur")):
                report["route"] = "speakers"
            return report
    return report


def adv_panel_ppm(data):
    """Match the ADV's BGR panel wiring after the host's ST7789 MADCTL step."""
    header = b"P6\n240 135\n255\n"
    if not data.startswith(header) or len(data) != len(header) + 240 * 135 * 3:
        raise ValueError("Incomplete emulator frame")
    pixels = bytearray(data[len(header):])
    pixels[0::3], pixels[2::3] = pixels[2::3], pixels[0::3]
    return header + pixels


def png_from_ppm(data):
    header = b"P6\n240 135\n255\n"
    if not data.startswith(header) or len(data) != len(header) + 240 * 135 * 3:
        raise ValueError("Incomplete emulator frame")
    pixels = data[len(header):]
    rows = b"".join(b"\0" + pixels[y * 720:(y + 1) * 720] for y in range(135))

    def chunk(name, payload):
        return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 240, 135, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def video_audio(path, segment):
    """Serve at most 15 s per request from the prepared clip, without invoking codecs."""
    import io
    import struct
    import wave
    with path.open('rb') as f:
        magic, count = struct.unpack('<4sI', f.read(8))
        first = segment * 180
        if magic != b'PAV1' or not 0 <= first < count <= 43200:
            raise ValueError('Invalid video segment')
        data = io.BytesIO()
        with wave.open(data, 'wb') as wav:
            wav.setparams((1, 2, 24000, 0, 'NONE', ''))
            for i in range(min(count, first + 180)):
                size, = struct.unpack('<I', f.read(4))
                if not 4 <= size <= 16384:
                    raise ValueError('Invalid video data')
                if i < first:
                    f.seek(4000+size, 1)
                    continue
                audio = f.read(4000)
                if len(audio) != 4000:
                    raise ValueError('Truncated audio')
                wav.writeframesraw(audio)
                f.seek(size, 1)
        return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--port", type=int, default=17865)
    parser.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parents[2] / "build/emulator-probe/device")
    parser.add_argument("--vendor-dir", type=Path, default=Path(__file__).resolve().parents[2] / "build/emulator-probe/three")
    args = parser.parse_args()
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    enqueued = [len((directory / "input.txt").read_text().splitlines()) if (directory / "input.txt").exists() else 0]
    model_dir, vendor_dir = args.model_dir.resolve(), args.vendor_dir.resolve()

    audio_state = {"route":"unknown","method":"unavailable","emulated_audio":False}
    def monitor_audio():
        while True:
            try:
                if platform.system() != "Darwin":
                    raise OSError("macOS route probe unavailable")
                result = subprocess.run(["/usr/sbin/system_profiler", "SPAudioDataType", "-json"], capture_output=True, timeout=8, check=True)
                report = audio_route_from_profiler(json.loads(result.stdout))
                with lock:
                    audio_state.update(report)
            except (OSError, ValueError, subprocess.SubprocessError):
                with lock:
                    audio_state.update({"route":"unknown","method":"unavailable","emulated_audio":False})
            time.sleep(5)
    threading.Thread(target=monitor_audio, daemon=True).start()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, payload, kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{args.port}":
                self.reply(403, b'{"error":"Invalid host"}')
                return
            try:
                if self.path == "/":
                    self.reply(200, Path(__file__).with_name("viewer.html").read_bytes(), "text/html; charset=utf-8")
                elif self.path == "/screen":
                    self.reply(200, Path(__file__).with_name("viewer-screen.html").read_bytes(), "text/html; charset=utf-8")
                elif self.path == "/demo-games.json":
                    self.reply(200, Path(__file__).with_name("demo-games.json").read_bytes())
                elif self.path == "/device.js":
                    self.reply(200, Path(__file__).with_name("device.js").read_bytes(), "text/javascript")
                elif self.path in ("/assets/cardputer-adv.glb", "/assets/model.json"):
                    file = model_dir / self.path.rsplit("/", 1)[1]
                    self.reply(200, file.read_bytes(), "model/gltf-binary" if file.suffix == ".glb" else "application/json")
                elif self.path.startswith("/vendor/three/"):
                    relative = self.path[len("/vendor/three/"):]
                    allowed = {"build/three.module.js", "build/three.core.js", "examples/jsm/loaders/GLTFLoader.js", "examples/jsm/controls/OrbitControls.js", "examples/jsm/utils/BufferGeometryUtils.js"}
                    if relative not in allowed:
                        self.reply(404, b'{"error":"Not found"}')
                        return
                    self.reply(200, (vendor_dir / relative).read_bytes(), "text/javascript")
                elif self.path.startswith("/media/"):
                    name=self.path[len("/media/"):]
                    clip = re.fullmatch(r'([A-F0-9]{8}\.PAV)\.([0-9]{1,3})\.wav', name)
                    if clip and 'POCKET_MEDIA_ROOT' in os.environ:
                        folder = Path(os.environ['POCKET_MEDIA_ROOT']).resolve() / 'video'
                        path = folder / clip[1]
                        if folder.is_symlink() or path.is_symlink() or not path.is_file():
                            self.reply(404, b'{}'); return
                        self.reply(200, video_audio(path, int(clip[2])), 'audio/wav')
                        return
                    root=Path(os.environ.get("POCKET_MEDIA_ROOT",str(directory/'unavailable-media'))).resolve()/'music'
                    file=(root/name).resolve()
                    if not re.fullmatch(r'[A-Za-z0-9._-]{1,63}\.mp3',name,re.I) or not file.is_relative_to(root) or not file.is_file() or file.stat().st_size>128*1024*1024:
                        self.reply(404,b'{"error":"Media unavailable"}');return
                    self.reply(200,file.read_bytes(),"audio/mpeg")
                elif self.path == "/state":
                    state = json.loads((directory / "state.json").read_text())
                    state.update({"source": "emulated-st7789", "width": 240, "height": 135})
                    manifest = directory / "manifest.json"
                    if manifest.is_file():
                        state["firmware_inputs"] = json.loads(manifest.read_text()).get("firmware_inputs", {})
                    with lock:
                        state["host_audio"] = dict(audio_state)
                    self.reply(200, json.dumps(state).encode())
                elif self.path == "/frame.png":
                    self.reply(200, png_from_ppm(adv_panel_ppm((directory / "frame.ppm").read_bytes())), "image/png")
                else:
                    self.reply(404, b'{"error":"Not found"}')
            except (OSError, ValueError):
                self.reply(503, b'{"error":"Emulator frame/state not ready"}')

        def do_POST(self):
            # Local automation only: disallow browser-originated cross-site writes.
            if self.headers.get("Host") != f"127.0.0.1:{args.port}" or self.headers.get("Origin") not in (None, f"http://127.0.0.1:{args.port}") or self.headers.get("Sec-Fetch-Site") == "cross-site":
                self.reply(403, b'{"error":"Use a local automation client"}')
                return
            if self.path == "/reset":
                try:
                    with socket.socket(socket.AF_UNIX) as channel:
                        channel.settimeout(4)
                        channel.connect(str(directory / "qmp.sock"))
                        with channel.makefile("rwb", buffering=0) as stream:
                            json.loads(stream.readline())
                            for command in ("qmp_capabilities", "system_reset"):
                                stream.write((json.dumps({"execute":command}) + "\n").encode())
                                while True:
                                    message = json.loads(stream.readline())
                                    if "error" in message: raise ValueError("Reset failed")
                                    if "return" in message: break
                    self.reply(202, b'{"reset":true}')
                except (OSError, ValueError):
                    self.reply(503, b'{"error":"Virtual reset unavailable"}')
                return
            if self.path == "/recording":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    header = self.headers.get("X-Capture-Report", "")
                    if not 0 < size <= 96 * 1024 * 1024 or len(header) > 16000:
                        raise ValueError("Invalid recording size")
                    report = json.loads(header)
                    if not isinstance(report, dict) or report.get("kind") != "cardputer-adv-whole-device":
                        raise ValueError("Invalid recording report")
                    self.connection.settimeout(15)
                    payload = self.rfile.read(size)
                    if len(payload) != size or not payload.startswith(b"\x1a\x45\xdf\xa3"):
                        raise ValueError("Invalid WebM")
                    stem = f"device-demo-{time.time_ns()}"
                    path = directory / (stem + ".webm")
                    with path.open("xb") as out:
                        out.write(payload)
                    report["webm_sha256"] = hashlib.sha256(payload).hexdigest()
                    report["model_sha256"] = hashlib.sha256((model_dir / "cardputer-adv.glb").read_bytes()).hexdigest()
                    manifest = directory / "manifest.json"
                    if manifest.is_file():
                        report["run_manifest"] = json.loads(manifest.read_text())
                    path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
                    self.reply(201, json.dumps({"file":path.name,"report":path.with_suffix(".json").name}).encode())
                except (ValueError, OSError):
                    self.reply(400, b'{"error":"Invalid recording"}')
                return
            if self.path != "/input":
                self.reply(404, b'{"error":"Not found"}')
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 512:
                    raise ValueError("Invalid request size")
                request = json.loads(self.rfile.read(size))
                events = key_events(request["key"], request.get("action", "tap"))
                with lock, (directory / "input.txt").open("a") as out:
                    out.writelines(f"{r} {c} {down}\n" for r, c, down in events)
                    enqueued[0] += len(events)
                    ticket = enqueued[0]
                self.reply(202, json.dumps({"queued":True,"ticket":ticket}).encode())
            except (ValueError, KeyError, TypeError):
                self.reply(400, b'{"error":"Invalid key request"}')

        def log_message(self, fmt, *args):
            pass

    print(f"Frame/button bridge: http://127.0.0.1:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
