"""Owner contract: English controls; document contents retain their own language."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
files=('tools/companion_ui/index.html','tools/companion_ui/emulator.html','tools/plaud_ui/index.html','tools/plaud_ui/plaud_scene.js','tools/emulator/device.js','tools/mac/Companion.swift')
for file in files:
 assert not re.search('[А-Яа-яЁё]',(root/file).read_text()),file
print('Companion / Studio / emulator / native controls: English PASS')
