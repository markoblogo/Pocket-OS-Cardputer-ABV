#!/usr/bin/env python3
"""Record real emulated pixels and timed key actions for Framewright import.

No audio, rewind or firmware-state substitution. Uses installed FFmpeg only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from urllib.request import Request, urlopen

from bridge import adv_panel_ppm, key_events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--actions", type=Path, help='JSON array of {"at": seconds, "key": "enter"}')
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--port", type=int, default=17865)
    parser.add_argument("--ffmpeg", help="Path to an existing FFmpeg executable")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 120 or not 1 <= args.fps <= 30:
        parser.error("Use 1–120 seconds and 1–30 fps")
    ffmpeg = args.ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("Install/provide FFmpeg before recording")
    actions = json.loads(args.actions.read_text()) if args.actions else []
    last = -1
    for action in actions:
        at = action["at"]
        if not isinstance(at, (int, float)) or not 0 <= at < args.seconds or at < last:
            parser.error("Actions must have ordered times within the recording")
        key_events(action["key"])
        last = at
    report_path = args.output.with_suffix(".json")
    if args.output.exists() or report_path.exists():
        parser.error("Choose a new output path")
    directory = args.directory.resolve()
    header = b"P6\n240 135\n255\n"

    def frame():
        data = (directory / "frame.ppm").read_bytes()
        if not data.startswith(header) or len(data) != len(header) + 240 * 135 * 3:
            raise RuntimeError("No complete emulated frame")
        return adv_panel_ppm(data)[len(header):]

    frame()  # Readiness before opening an encoder/output.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "240x135", "-r", str(args.fps), "-i", "pipe:0", "-an",
           "-vf", "scale=960:540:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           str(args.output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    start = time.monotonic()
    cursor = 0
    receipts = []
    hashes = set()
    count = round(args.seconds * args.fps)
    try:
        for index in range(count):
            target = index / args.fps
            time.sleep(max(0, start + target - time.monotonic()))
            while cursor < len(actions) and actions[cursor]["at"] <= target:
                action = actions[cursor]
                request = Request(f"http://127.0.0.1:{args.port}/input",
                                  data=json.dumps({"key": action["key"]}).encode(),
                                  headers={"Content-Type": "application/json"})
                with urlopen(request, timeout=3) as response:
                    if response.status != 202:
                        raise RuntimeError("Input was not queued")
                receipts.append({**action, "sent_at": time.monotonic() - start})
                cursor += 1
            pixels = frame()
            hashes.add(hashlib.sha256(pixels).hexdigest())
            proc.stdin.write(pixels)
        proc.stdin.close()
        if proc.wait(timeout=20):
            raise RuntimeError("Encoder failed")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
    report = {"source": "emulated-st7789", "audio": "NOT_CAPTURED", "frames": count,
              "fps": args.fps, "unique_frames": len(hashes), "actions": receipts,
              "note": "Actions acknowledged as queued; verify their effect in footage.",
              "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()}
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
