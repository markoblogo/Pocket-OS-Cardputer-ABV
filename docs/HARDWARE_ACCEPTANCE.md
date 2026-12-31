# Hardware acceptance: current candidate and history

## RC8 · OTA1 and Flashlight · 2026-12-31

Companion verified ten existing Voice backups before staging the private ADV
image over HOME (pair `71b70220`, SHA-256 prefix `3217f1eb0f06`). Originals
remained on the device. The owner confirmed installation, launcher F, blinking
white (2), blinking red (3), steady white (1) and Go back to the launcher.

The published source adds a background playback stop on Flashlight entry after this test.
Brightness restoration, sleep timing, DIRECT and factory USB remain unverified
on this build. The three-track run below used the preceding development build.

## Three stereo MP3s over HOME · 2026-12-31

On the paired ADV after the Music memory fix, Companion's backend sent three
44.1 kHz, 192 kb/s tracks sequentially, with separate catalog commits.
No firmware change was made during this test.

| Bytes | Payload KiB/s | SD verification (s) |
| ---: | ---: | ---: |
| 2,663,280 | 85.9 | 12.8 |
| 2,881,455 | 88.9 | 13.7 |
| 4,485,791 | 92.6 | 20.5 |

All three verified. A combined repeat preview found three matches and no
changes or skips. The device returned IDLE with 165 MP3s. The run took 249 s
including repeat preview. Last status showed 20,692 free heap bytes, a largest
block of 7,680 bytes and a 4,888-byte low-water mark. The owner confirmed playback of all three tracks after leaving HOME
without rebooting. This used the development firmware before RC8 was numbered.
Check memory headroom under repeated loads. Individual files above 5 MB
and physical DIRECT remain separate checks.

## Music memory retest · 2026-12-31

OTA1 development pair `51da0692`, ADV digest prefix `92ebe2eb740e`.
The owner confirmed the HOME update and returned to Transfer. A read-only
Music preview took 3.11 s, found one match and proposed no changes. All
40,853 bytes read back identically. After readback the active HOME session
reported 25,092 free heap bytes, a 9,728-byte largest block and a 15,480-byte
low-water mark. These values describe Transfer, not the player after exit.

The owner confirmed playback after leaving Transfer without a reset, then
reopened HOME from Music. Paired HTTPS preview (3.12 s) and a second exact
download passed. The second session reported 20,184 free bytes, a largest
block of 7,680 bytes and a low-water mark of 8,088 bytes. One round trip
passed. Check repeated cycles and a fresh large upload before release.
The original file was uploaded on the previous build.

## Wireless Music over HOME · 2026-12-31

Private OTA1 development pair `9d5aef56`, ADV digest prefix `75497b2ddae2`.
Companion verified all ten existing Voice backups before staging. After the
owner returned to HOME, the paired ADV advertised music=1 for the first time.
The Companion backend sent one 40,853-byte, five-second mono MP3. The first
preview took 2.37 s. Apply took 15.05 s including inventory and catalog work.
The payload phase reported 30.8 KiB/s and verification took 1.5 s. The MP3
bus probe selected 5 MHz. A later HOME status sample showed 20,640 free heap
bytes, an 8,192-byte largest block and a 10,848-byte low-water mark.

The updated catalog contained 162 tracks. Repeating Preview offered no change
and a full download matched the source byte for byte. DIRECT, large files, interrupted writes and repeated-session endurance remain open.
This used the Companion backend directly, without clicking the desktop UI.

**Playback regression on 9d5aef56.** Immediately after leaving HOME, Music
reported BAD MP3 with low heap on the verified file. The reported 31,744 bytes
were the largest available block. The total free value was clipped on screen.
The owner confirmed the same track played after reset without another transfer.

## Single book over HOME · 2026-12-31

The existing paired ADV was discovered without PIN. A diagnostic client used
the Companion converter and paired transport to upload Project Gutenberg
#308 as /books/3MENBOAT.TXT. Verified finish took 100.1 s including upload
(392,735 bytes in 192 chunks). Download matched the prepared text byte for
byte. BOOKS.IDX was identical before and after. The Reader fallback label is
3MENBOAT. The owner confirmed opening the title, English speech and speed reading.

This exercised the existing firmware, not the RC7 binaries, DIRECT or an
indexed Books button in Companion. Do not extrapolate to bulk media sync.

## Private ADV OTA1 trial · 2026-12-30

- The owner reported a prompt reply to Hi on the prior USTM-1 build.
- USB migration verified the 8 MiB backup, fallback, new image
  (`69c0d4909781`), bootloader and table. The unconfirmed trial rolled
  back after reset. Slot selection was retried without rewriting the app.
- The owner pressed OK on UPDATE CHECK and reported the main menu.
  The next USB backup confirmed slot 1 as valid.
- Open checks include DIRECT transfers, OTA over Wi-Fi,
  Tab persistence and Reader word timing.
- Owner confirmed larger Pocket AI input and speech in AI, Reader and Notes.

Status: **OPEN**. Host tests and compilation do not close this gate.

## Private ADV HOME setup · 2026-12-30

- Verified another full-flash backup. Installed the scan build
  (`0a2b41dd33e4`) in slot 0. Readback checks covered slot 1, Voice,
  bootloader, partition table, NVS and both OTA selection records.
- Owner confirmed the trial. The device acknowledged the USB setup frame
  and entered profile review. Owner subsequently observed HOME / Saved.
- Manual HOME sync completed. Companion reported three notes transferred
  to Mac, ten Voice recordings copied and verified, clock confirmed and
  originals retained. This was a sync job, separate from firmware staging.
- Companion staged ADV `6c1939acc097` over HOME after verifying all ten
  recordings. Subsequent discovery and remembered pairing worked on ADV.

## Remembered HOME · 2026-12-31

- The Mac discovered the saved device after re-entry. Two initial HTTPS
  handshakes reset before authentication. The cause remains unconfirmed.
- After BtnRst the saved link completed two read-only previews without PIN.
  After GO, Transfer, H and rejoining without reset, two more passed.
  The restarted Companion with the retry patch also completed Preview.
- No new uploads or firmware writes were part of the reconnect checks.
  Repeat across longer sessions and DHCP address changes.
- After the large-label update, the owner confirmed both the larger
  network names and PIN-free reconnection on the physical ADV.
  Companion pair `fa070a51` (ADV digest prefix `73d857ffab9a`) was
  prepared for this check. The running image was not read back.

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
| Endurance | Core media/capture session | Pending |
| Power | Settled battery observations with USB disconnected, with and without Music load | Pending |

GNSS/Journey is deferred outside these gates. Optional checks remain in [Smoke test](SMOKE_TEST.md).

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

## Pocket AI · physical ADV installation (25edf70e896b)

The opt-in USTM-1 ADV image (application SHA-256 prefix `25edf70e896b`,
ELF prefix `9be36d1c5`, version string `0.3.0-rc6`) was written over USB at
`0x10000` after verification of a private full 8 MiB backup. Application
readback passed. The first 64 KiB and the region from `0x410000` through
the end of flash matched the backup, including NVS and Voice. Serial output
confirmed the expected ELF prefix, entry into app_main and ADV detection.
This verifies installation and startup only.
