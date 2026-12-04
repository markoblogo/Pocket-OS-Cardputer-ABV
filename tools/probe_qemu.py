#!/usr/bin/env python3
"""Bounded ESP32-S3 binary probe; independent virtual flash, no USB access."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time


def monitor(path, command):
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(3)
        channel.connect(str(path))
        channel.recv(4096)
        channel.sendall(command.encode() + b"\n")
        if command != "quit":
            channel.recv(4096)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qemu", required=True, type=Path)
    parser.add_argument("--gdb", required=True, type=Path)
    parser.add_argument("--build", type=Path, default=Path("build"))
    parser.add_argument("--output", type=Path, default=Path("build/emulator-probe/repro"))
    parser.add_argument("--seconds", type=int, default=5, choices=range(1, 31))
    args = parser.parse_args()
    build = args.build.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    config = json.loads((build / "flasher_args.json").read_text())
    if config["flash_settings"]["flash_size"] != "8MB":
        raise RuntimeError("This probe expects the project's 8 MB flash layout")
    image = bytearray(b"\xff" * (8 * 1024 * 1024))
    regions = []
    inputs = {}
    for offset, filename in config["flash_files"].items():
        payload = (build / filename).read_bytes()
        start = int(offset, 0)
        end = start + len(payload)
        if start < 0 or end > len(image) or any(start < b and end > a for a, b in regions):
            raise RuntimeError("Invalid or overlapping flash layout")
        image[start:end] = payload
        regions.append((start, end))
        inputs[filename] = {"offset": start, "bytes": len(payload),
                            "sha256": hashlib.sha256(payload).hexdigest()}
    flash = output / "flash.bin"
    flash.write_bytes(image)
    socket_path = output / "monitor.sock"
    if socket_path.exists():
        raise RuntimeError("Monitor socket already exists; choose a fresh output directory")
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    env = os.environ.copy()
    # Espressif's current binary links sdl2-compat; the installed SDL2 library
    # provides the compatible library name without changing Homebrew packages.
    sdl = Path("/opt/homebrew/opt/sdl2/lib")
    if sdl.is_dir():
        env["DYLD_LIBRARY_PATH"] = str(sdl) + (":" + env["DYLD_LIBRARY_PATH"] if env.get("DYLD_LIBRARY_PATH") else "")
    command = [str(args.qemu.resolve()), "-machine", "esp32s3", "-snapshot",
               "-drive", f"file={flash},if=mtd,format=raw", "-display", "none",
               "-serial", f"file:{output / 'serial.log'}", "-monitor",
               f"unix:{socket_path},server,nowait", "-gdb", f"tcp:127.0.0.1:{port}"]
    report = {"inputs": inputs, "qemu_command": command,
              "launcher_image": "NOT_OBSERVED", "keyboard": "NOT_TESTED"}
    with (output / "qemu.log").open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            deadline = time.monotonic() + 10
            while not socket_path.exists():
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("QEMU did not start; inspect qemu.log")
                time.sleep(0.1)
            time.sleep(args.seconds)
            monitor(socket_path, "stop")
            gdb = [str(args.gdb.resolve()), "-q", "-nx", "-batch",
                   str(build / "cardputer-abvx-minimal.elf")]
            for instruction in ["set pagination off", f"target remote 127.0.0.1:{port}",
                                "thread apply all bt", "detach"]:
                gdb += ["-ex", instruction]
            result = subprocess.run(gdb, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=20)
            stack = result.stdout.decode(errors="replace")
            (output / "gdb.log").write_text(stack)
            report["gdb_exit"] = result.returncode
            report["observation"] = ("ADC_CALIBRATION_WAIT" if "read_cal_channel" in stack
                                     else "INSPECT_GDB_LOG")
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            socket_path.unlink(missing_ok=True)
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
