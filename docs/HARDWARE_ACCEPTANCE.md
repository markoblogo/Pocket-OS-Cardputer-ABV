# Hardware acceptance: current candidate and history

Status: **OPEN**. Host tests and compilation do not close this gate.

## Buffered VIDEO pilot · 2026-12-13

App-only update at 0x10000 on the same ADV after a full 8 MiB backup and
partition layout check. The previous application matched the baseline below.
esptool verified the new 1,531,824-byte application (SHA-256
`0287ce745c068ebe836de15b02d3fdcb818f177f7802ba9bb77ed590ac6e3311`),
NVS and Voice before watchdog reset.

**Playback retest — PASS (owner report).** The owner reported that playback
was OK after the update. No clip names, duration, SPI clock, FPS, GAP or
DROP readings were supplied. This covers the reported playback issue only.

## VIDEO baseline · 2026-12-13

The owner reported jerky images and interrupted sound on the physical ADV
with the first VIDEO build (application SHA-256
`2c66c14456cccb75b2cfa96581115fa09e3e1ee438ab09430dc893814a7737de`).
That build used the conservative 400 kHz SPI setting. This is a failed
playback check. No measured device frame rate or underrun count was available.
See the buffered playback retest above and [diagnostic controls](VIDEO.md).

## rc5 flash check

2026-12-13 · Cardputer ADV · ESP-IDF 5.4.2 · rc5 application SHA-256
`f340592791e1c93d592daa9aefb7fdf35631f8994b3b8eda6f05c0c0e372caf6`.
Full 8 MiB backup and matching partition table verified before app-only update
at 0x10000. esptool verified the application and matched both Voice (2 MiB)
and NVS (16 KiB) against the backup before watchdog reset. This verifies
flash contents only. Screen, keyboard and SD checks remain open.

Use a backed-up M5Stack Cardputer ADV and disposable or fully backed-up storage.
Record the firmware commit, board revision, GNSS module, SD card, test date and
evidence for every row. Never publish private recordings, tracks or credentials.

| Gate | Acceptance evidence | Status |
| --- | --- | --- |
| Boot/input/display | Cold boot, launcher navigation, text entry and every primary screen | Pending |
| Games | Portrait Tetris input/hold/pause/exit, Klondike run move, Doom hit/exit; normal landscape and media after exit | Pending |
| Music/Reader/SD | Unicode library, playback, navigation, bookmark and SD reprobe | Pending |
| Voice | Three recordings, playback, verified Wi-Fi export, second export copies zero, originals retained | Pending |
| Transfer | New displayed password after restart; staged small/large uploads; interrupted upload recovery | Pending |
| Persistence | Inbox recovery across reboot and controlled power interruption without auto-format | Pending |
| GNSS/Journey | UART/NMEA/outdoor fix, stale-fix rejection, reconnect without bridged points | Paused by owner |
| Endurance | Core media/capture session; Journey plus Music separately after GNSS works | Pending |
| Power | Settled battery observations with USB disconnected, with and without Music/GNSS load | Pending |

For each completed row, attach sanitized logs or photos to the tracking issue and
link them here. Record failures as failures; do not convert partial evidence into
`Passed`. The detailed steps remain in `SMOKE_TEST.md`.

Stable `v0.3.0` and M5Burner publication require their release gates. A demo of
checked Music/Reader/Games paths can be filmed while experimental GPS is paused;
it must identify the candidate and avoid claims about untested features.

## 2026-10-22: rc3 installation and owner observations

- Published v0.3.0-rc3 firmware, commit
  `017ebcf3d985e2450a30a185e73f5e10055f3d27`, was flashed to the connected
  Cardputer ADV after a full 8 MB backup. Esptool verified the written image.
  No Voice/NVS erase or SD mutation was part of this update.
- Owner subsequently reported that the device works and the games are much
  better, then explicitly confirmed Music, books and normal return from Games
  to Launcher. This is owner-reported physical-device evidence, not a host render.
- No per-rule game session, bookmark/Unicode check, endurance run, Voice export
  or power-interruption test was recorded in this report. The detailed gates
  above remain open; these observations support filming the reported paths,
  not stable promotion or acceptance of every sub-check.
- GPS remains paused. The installed Mac Companion was not accepted by these
  device observations; its recording/transfer checks are separate.

## Earlier development build observations (not rc3 acceptance)

2026-10-21, owner reports and direct diagnostics, on a pre-rc3 development build:

- Launcher and Games menu opened after the module extraction.
- Replacement FAT32 SD passed filesystem checks, write/read probe and library
  hash verification; owner confirmed Music playback and Reader opening books.
- CAP's I2C expander acknowledged at 0x43. Isolated UART diagnostics received
  zero bytes at 115200/9600/38400/57600/230400/4800 baud and no version reply.
  This narrows investigation to the GNSS communication/power/contact path; it
  does not prove the whole CAP is defective. GPS work was paused on 2026-10-22.
- The previous card was physically broken while inserting it into a reader.
  No firmware-induced SD damage is inferred.

These observations do not validate new rc3 game graphics or upgraded vendor code.

## PLAUD Link pre-hardware block — 2026-12-04

Firmware mode compiled and exercised in QEMU only. Host session/render tests and
Mac Studio synthetic captures are software evidence. Physical ADV/SD acceptance,
PLAUD unboxing, account authorization, live content mapping and microphone/input
loss tests remain pending. No device was flashed; no account/premium activation
or Framewright handoff occurred. See PLAUD_LINK.md and SMOKE_TEST.md.

## 2026-12-07: local ADV installation, preserved-data verification

The normal hardware build (not emulator-media firmware) was flashed; three write
digests passed. A private full 8 MiB backup was saved, and Voice/NVS digests matched
after writing. An initial USB reset left ROM download mode; watchdog reset was
issued. This is installation/preservation evidence, not a passed Launcher, Reader,
PLAUD input, audio or endurance gate. Screen acceptance awaits an owner observation.
See [binary identity and PLAUD transcript-only check](FIELD_STATUS_2026-12-07.md).
