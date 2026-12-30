#!/usr/bin/env python3
"""Create the small, checksummed firmware asset set used by releases."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


FACTORY_SHA256 = "d56e2fcec1247c675ae3b24ffaef0717297f3b4c411657ca111ee0fa25b3327c"
ASSETS = {
    "cardputer-abvx-minimal.bin": Path("cardputer-abvx-minimal.bin"),
    "bootloader.bin": Path("bootloader/bootloader.bin"),
    "partition-table.bin": Path("partition_table/partition-table.bin"),
}


def package(build_dir: Path, output_dir: Path) -> list[str]:
    # The public USB set is for the original 4 MiB factory slot only.
    # An OTA build would otherwise silently lose its fourth flash input.
    desc = json.loads((build_dir / "project_description.json").read_text())
    args = json.loads((build_dir / "flasher_args.json").read_text())
    version = desc.get("project_version", "")
    app = (build_dir / ASSETS["cardputer-abvx-minimal.bin"]).read_bytes()
    table = (build_dir / ASSETS["partition-table.bin"]).read_bytes()
    cache = (build_dir / "CMakeCache.txt").read_text()
    if (desc.get("target") != "esp32s3" or desc.get("project_name") != "cardputer-abvx-minimal"
            or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+(?:-rc[0-9]+)?", version)
            or app[48:80].split(b"\0")[0] != version.encode()
            or args.get("flash_files") != {"0x0":"bootloader/bootloader.bin",
                  "0x8000":"partition_table/partition-table.bin","0x10000":"cardputer-abvx-minimal.bin"}
            or args.get("flash_settings", {}).get("flash_size") != "8MB"
            or re.search(r"^POCKET_(?:EMULATOR_MEDIA|WIRELESS|USTM):[^=]*=(?!OFF$|0$|FALSE$).+", cache, re.M | re.I)
            or hashlib.sha256(table).hexdigest() != FACTORY_SHA256):
        raise ValueError("Expected a factory ADV release, refusing mixed or experimental firmware")
    output_dir.mkdir(parents=True, exist_ok=True)
    lines = []
    for output_name, relative_source in ASSETS.items():
        source = build_dir / relative_source
        if not source.is_file():
            raise FileNotFoundError(source)
        destination = output_dir / output_name
        shutil.copyfile(source, destination)
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        lines.append(f"{digest}  {output_name}")
    root = Path(__file__).resolve().parents[1]
    notices = output_dir / "FIRMWARE-NOTICES.txt"
    sources = ("LICENSE", "components/M5Unified/LICENSE", "components/M5GFX/LICENSE",
               "main/lib/adafruit_tca8418/license.txt", "main/speech/NOTICE")
    text = "\n\n".join(f"{name}\n{(root / name).read_text(encoding='utf-8')}" for name in sources)
    header = (root / "components/minimp3/minimp3.h").read_text(encoding="utf-8")
    text += "\n\nminimp3\n" + header.split("/*", 1)[1].split("*/", 1)[0]
    notices.write_text(text, encoding="utf-8")
    lines.append(f"{hashlib.sha256(notices.read_bytes()).hexdigest()}  {notices.name}")
    (output_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-dir", type=Path, default=Path("build"))
    parser.add_argument("--output-dir", type=Path, default=Path("build/release"))
    args = parser.parse_args()
    try:
        lines = package(args.build_dir, args.output_dir)
    except (OSError, ValueError) as error:
        raise SystemExit(f"ERROR: {error}") from error
    print(f"release assets: {len(lines)} files + SHA256SUMS.txt")


if __name__ == "__main__":
    main()
