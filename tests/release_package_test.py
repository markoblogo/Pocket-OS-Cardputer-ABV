#!/usr/bin/env python3

import hashlib
import json
import importlib.util
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_release", ROOT / "tools/package_release.py")
module = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    build = root / "build"
    (build / "bootloader").mkdir(parents=True)
    (build / "partition_table").mkdir()
    fixtures = {
        build / "cardputer-abvx-minimal.bin": bytes(48) + b"0.3.0-rc7\0",
        build / "bootloader/bootloader.bin": b"bootloader",
        build / "partition_table/partition-table.bin": b"partitions",
    }
    for path, content in fixtures.items():
        path.write_bytes(content)
    (build / "project_description.json").write_text(json.dumps(dict(
        target="esp32s3",project_name="cardputer-abvx-minimal",project_version="0.3.0-rc7")))
    args = dict(flash_settings={"flash_size":"8MB"},flash_files={
        "0x0":"bootloader/bootloader.bin","0x8000":"partition_table/partition-table.bin",
        "0x10000":"cardputer-abvx-minimal.bin"})
    (build / "flasher_args.json").write_text(json.dumps(args))
    cache = build / "CMakeCache.txt"
    cache.write_text("")
    output = root / "release"
    def reject():
        try:
            module.package(build, output)
        except ValueError:
            assert not output.exists()
            return
        raise AssertionError("unsafe firmware package")
    reject()
    module.FACTORY_SHA256=hashlib.sha256(b"partitions").hexdigest()
    for flag in ("WIRELESS","EMULATOR_MEDIA","USTM"):
        cache.write_text(f"POCKET_{flag}:BOOL=ON\n")
        reject()
    cache.write_text("")
    args["flash_files"]["0xe000"]="ota_data_initial.bin"
    (build / "flasher_args.json").write_text(json.dumps(args))
    reject()
    del args["flash_files"]["0xe000"]
    (build / "flasher_args.json").write_text(json.dumps(args))
    lines = module.package(build, output)
    assert len(lines) == 4
    notices = (output / "FIRMWARE-NOTICES.txt").read_text()
    assert all(term in notices for term in ("Adafruit Industries", "M5Stack", "Carnegie Mellon", "minimp3"))
    checksums = (output / "SHA256SUMS.txt").read_text(encoding="ascii")
    for path, content in fixtures.items():
        output_name = path.name if path.name != "partition-table.bin" else "partition-table.bin"
        assert f"{hashlib.sha256(content).hexdigest()}  {output_name}" in checksums

print("release package test: ok")
