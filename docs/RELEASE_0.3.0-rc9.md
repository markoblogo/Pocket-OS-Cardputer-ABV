# Pocket OS 0.3.0-rc9 · Media and everyday controls

Release candidate for Cardputer ADV and Mac Companion.

- Open Quick Settings with Q. Adjust brightness or volume, open Transfer or
  Flashlight, set Sleep Timer or inspect System Monitor.
- Stop Music or English read-aloud on a timer. Reader saves the current page.
  Books over 1 KiB now use the streaming reader to bound memory while wrapping
  text. A position saved by the old inline reader may need manual navigation
  the first time a book switches to streaming.
- View landscape, square and rotated portrait photos in Gallery. Zoom and pan.
  Video and Gallery use larger titles. Primary labels across apps now match Music.
- Preview and sync prepared playlists and albums from Virtual SD. Repeat Preview
  and Sync after a disconnect to resume eligible files. Use the card reader for
  the startup clip and bulk imports.

## Installation

The public kit targets the factory USB partition layout. Follow docs/INSTALL.md
from the same checkout. Back up internal Voice recordings first. Existing OTA1
users must use their matching ADV OTA1 build in Companion. Never flash the
factory bundle over OTA1. Verify the update ID and confirm UPDATE CHECK on boot.
Emulator assets require a separate runtime. No personal media is included.

See docs/HARDWARE_ACCEPTANCE.md for physical results and docs/SMOKE_TEST.md
for remaining checks including DIRECT, long sessions and longer timer presets.
