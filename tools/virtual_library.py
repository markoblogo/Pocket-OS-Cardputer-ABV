"""Private Companion media generations. Never accepts a device or destination from HTTP."""
from pathlib import Path
import json
import os
import re
import shutil
import tempfile

HOME = Path.home() / 'Library/Application Support/ABVx Companion/VirtualSD'


def current(base):
    try:
        name = (base / 'current').read_text().strip()
    except (OSError, ValueError):
        return None
    return validated(base, name)


def validated(base, name):
    try:
        if not re.fullmatch(r'card-[a-z0-9_]{8}', name):
            return None
        folder = base / name
        image = folder / 'sd.img'
        mirror = folder / 'sd'
        if any(p.is_symlink() for p in (folder, image, mirror, folder/'media.json')):
            return None
        meta = json.loads((folder/'media.json').read_text())
        if (image.is_file() and mirror.is_dir() and meta.get('kind') == 'virtual_sd_from_local_sources'
                and image.stat().st_size == meta.get('size') and 0 < meta['size'] <= 1024**3):
            return folder
    except (OSError, ValueError, AttributeError):
        pass
    return None


def refresh(base, prepare):
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    old = current(base)
    folder = Path(tempfile.mkdtemp(prefix='card-', dir=base))
    try:
        prepare(folder, old)
        if not validated(base, folder.name):
            raise ValueError('Incomplete virtual card. Previous card retained.')
        marker = folder / 'publish'
        marker.write_text(folder.name)
        os.replace(marker, base / 'current')
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    if old:
        shutil.rmtree(old, ignore_errors=True)
