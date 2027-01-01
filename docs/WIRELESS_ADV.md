# ADV wireless and speech preview

This local build uses the 8 MiB ADV OTA layout and Companion's private media
profile. The original rc6 image and the legacy partition table do not support
wireless firmware installation.

## Transfer

- **HOME** — Leave the Mac on its usual network. On ADV, choose Transfer,
  press H to scan for compatible 2.4 GHz networks. The large-label
  build shows three names per screen and scrolls the selected long name.
  The emulator shows a labelled read-only demo with synthetic names. Select with Up/Down,
  press Enter, type the password and press Enter to join. R rescans.
  M permits manual SSID entry for hidden networks. Use Shift for capitals
  and symbols. Use a WPA2-compatible network with an ASCII name (1–32 bytes)
  and passphrase (8–63 bytes). Devices must be able to reach each other.
- One local profile is saved after an IP is assigned. H lists it first
  with a star, even when out of range. Enter rejoins it. E changes the
  password. F then Enter forgets the profile. A failed join leaves the
  last working profile intact. Go stops a retry. DIRECT is independent.
- For a long password, use a trusted USB cable and a confirmed build.
  On macOS with pyserial, run
  `python3 tools/home_usb.py /dev/cu.usbmodem1101 "Your SSID"` with the
  actual port and network. Opening the port may reboot ADV. Once it
  boots, press U in Transfer within two minutes. Authorize the specific
  AirPort item if prompted, or use the helper's --prompt flag for hidden
  terminal input. Check the name on ADV before Enter. Go cancels.
  The USB frame is plaintext over the cable. Never capture the serial traffic.
- On the Mac choose Wi-Fi → HOME. Companion looks for open Transfer
  sessions on the local network. If needed, allow local network access
  and use ↻. Choose the matching device, compare all 12 ID digits with
  the physical screen, tick the match box, enter the current eight-digit
  PIN and leave **Remember** selected. Choose **Preview**. Only pair
  on a trusted network. After six PIN failures restart Transfer.
- Next time, open Transfer → H → Enter on the starred network. Open Wi-Fi
  in Companion and choose **Preview** for the saved ADV. Its address can
  change. Preview authenticates the device and reads inventory. No transfer
  or firmware installation starts automatically.
- If discovery is blocked, Preview can verify the last paired IP. If it
  has changed, select Manual and enter IPv4, ID and PIN.
  For firmware predating discovery, leave Remember unchecked and use
  the existing manual flow for the first OTA upgrade.
- Forget in Companion removes the local link. On ADV, Transfer → H →
  P → Enter revokes all paired Macs while keeping the network. F → Enter
  on the starred network forgets both Wi-Fi and pairing.
- **DIRECT** — On ADV choose Transfer → Enter. Manually join the displayed
  WPA2 network on Mac. Choose DIRECT → Preview. The access point is local
  only. Switching the Mac to it may interrupt internet access. This mode
  uses HTTP inside the temporary WPA2 network.
- Both modes use the same reviewed TXT, Voice backup and clock operations.
  Reconnect and preview again after an interruption. Go stops Transfer.
  Use [Books](COMPANION_DESKTOP.md#wireless-books) for selected titles. RC8 adds [selected MP3s](COMPANION_DESKTOP.md#wireless-music). RC9 adds selected videos and photos from Virtual SD.

If Discovery finds the saved device but TLS resets, Companion retries
opening the connection once before sending any HTTP request. This retry
never replays an upload. If both attempts fail, stop Transfer, restart
the ADV with BtnRst when idle and rejoin HOME. Keep the saved link.
Never reset during firmware staging or trial confirmation.

## Trust and storage

UDP 43821 broadcasts carry a random request ID. Replies echo it with the
public certificate fingerprint. Discovery results are untrusted hints.
The first HTTPS connection checks the displayed fingerprint prefix before
sending the PIN. Later connections check the full saved SHA-256 digest
before sending the link token. A fresh PIN is generated every session.
The token and private key never appear in discovery packets. Direct mode
does not offer pairing.

One Mac profile is stored in the user's Companion support directory as
`home-pair.json` (mode 0600). Pairing another device replaces that profile.
The ADV stores the network and TLS identity in unencrypted NVS.
Protect full-flash backups and Mac account access. Forgetting a profile
does not securely erase old flash pages or backups. Avoid screenshots of
pairing details.

## Wi-Fi update

1. Under Firmware choose Build pair or an existing OTA1 pair. Test its
   emulator image, try the relevant keys and select Test passed.
2. On the hardware start Transfer. In Companion select the matching mode,
   Preview, check the device and choose Wi-Fi update. Check the selected
   ADV digest. Keep power connected. Companion backs up internal Voice
   before sending the physical image.
3. Wait for staging to finish. Match the first 12 SHA-256 digits on ADV
   and Mac. Press Enter only on a match. Go cancels. An unaccepted staged
   image expires after 90 seconds. No boot change happens on upload alone.
4. After reboot, press Enter on UPDATE CHECK within 90 seconds to keep
   the new slot. Go, reset or timeout before confirmation triggers rollback.
   Avoid opening a serial monitor during trial boot because USB can reset
   the board. If the screen is unreadable, let the trial expire.

Images are local builds. Hash checks and manual approval do not establish
publisher signatures. Only install trusted builds on a trusted network.
The main loop writes the inactive slot. The running image, partition table,
bootloader and Voice are outside the OTA write range. A legacy USB updater
cannot safely select an OTA slot. Never use a generic flash command on a
migrated device. It can overwrite the layout and boot selection.

## English speech

- In Pocket AI, completed replies speak by default. Tab toggles speech and
  saves the preference. The input shows the tail in double-size type.
- In an open English book or note, press V to start or stop. Reader underlines
  the current word and advances pages. Global mute and active audio take
  precedence. Go leaves the view.
- The [on-device synthesizer](../main/speech/README.md) runs without network
  access. Expect a synthetic voice. QEMU simulates playback timing using
  generated PCM. Test audible playback on hardware.

## Build boundaries

Companion Build pair prepares an isolated SDK configuration with
`partitions_ota.csv`, bootloader rollback and the HTTPS server enabled.
Both profiles use POCKET_WIRELESS and POCKET_USTM. Only the emulator uses
POCKET_EMULATOR_MEDIA. The application version prefix distinguishes ADV-OTA1
from EMU-OTA1. Each app slot has 2 MiB. The two OTA metadata sectors start
at 0xe000. Voice stays at 0x410000. Initial migration requires a verified full
flash backup, a known working slot 0 image under 2 MiB, the rollback-capable
bootloader and preservation of NVS and Voice. This is separate from routine
Wi-Fi updates.

## Transfer budget

Local OTA1 development build `9d5aef56` before the Music memory fix, ESP-IDF 5.4.2, compared with the same profile
including Flashlight before wireless Music. Sizes are bytes, measured from
the app binary and the ELF section table with xtensa-esp32s3-elf-size -A.

| Metric | Before | After |
| --- | ---: | ---: |
| App, 2,097,152-byte slot | 1,862,896 | 1,781,280 |
| Slot free | 234,256 | 315,872 |
| Static DRAM (.dram0.data + .dram0.bss) | 67,660 | 67,732 |
| .iram0.text | 105,699 | 105,699 |
| .flash.rodata | 552,000 | 492,304 |

The compiler optimizes main.cpp for size. The original 64,800-byte logo packs
into 6,116 bytes at compile time. One 480-byte stack row is expanded at boot.
A host check compares all 32,400 pixels. Static DRAM grows by 72 bytes.
One checked 4 KiB receive allocation replaces two overlapping chunk buffers
and is freed when Transfer stops. Upload progress redraws at most five times
per second. The readback worker checks file size once and verifies EOF after hashing. HOME retains pinned HTTPS. DIRECT now reuses HTTP within a batch.

A Mac loopback comparison sent 256 synthetic 4 KiB POSTs to an HTTP/1.1
echo fixture with a two-byte acknowledgement. Median of three runs dropped
from 1,046 to 22 ms (256 connections to one). This measures client overhead
only. No radio, TLS, SD writes or digest checks were included.

At 400 kHz the SPI wire ceiling is 50,000 bytes/s before overhead. The
MP3 transfer path probes up to 5 MHz for MP3 streaming and digest reads,
compares two reads against a reference and falls back on probe mismatch.
Reads cannot establish write reliability. Verify each staged file from SD
before renaming. Restore the original clock before catalog publication and
on cleanup. See [first HOME measurements](HARDWARE_ACCEPTANCE.md) for a short MP3. Sustained throughput remains open.
Follow [the test sequence](SMOKE_TEST.md#wireless-music) before release.

## Resumable media

RC9 protocol for HOME and DIRECT. An idle storage status with
`resume=1` lets Companion opt in for managed MP3 and book payloads. Legacy
peers keep 4 KiB requests.
The RC9 pair also requires `video=1` or `gallery=1` for the
corresponding section. Payload names are the first eight uppercase SHA-256
digits followed by .PAV or .JPG. Companion checks full digests before reuse.
Only after selected files verify does it publish INDEX.TXT with a base digest
for existing catalogs and read back the result. The device uses the same
recovery journal as Books, scoped to each media directory. Nothing is replayed in the background.

1. Repeat Preview and Sync. Recheck device, source, catalog and capacity.
   Inspect the size and SHA-256 of the reserved `ABVXUP.TMP` in the folder.
   Match it to the beginning of a selected source, using converted bytes for
   books. Count only a verified match toward available space and send it first.
2. Begin with `resume=1` and the offset, including zero for new files. ADV
   requires the exact staged length for nonzero offsets. Companion checks
   the returned `done` before sending. A complete stage can go straight to
   verification. Each POST carries up to 32 KiB through one 4 KiB buffer.
   The main loop writes each block before the HTTP task reuses the buffer.
3. A broken body preserves complete writes. Session timeout or leaving Transfer
   also closes the file. The next attempt checks the actual SD bytes even if an
   acknowledgement was lost. Finish requires full SHA-256 read-back before
   rename. Catalog updates keep their existing journal.

Mac HTTP loopback with a synthetic 1 MiB payload, connection reuse, 5 ms
injected delay per request and a final in-memory hash, median of three runs:

| Payload per POST | Data requests | Elapsed including begin and finish |
| --- | ---: | ---: |
| 4 KiB | 256 | 1.812 s |
| 32 KiB | 32 | 0.239 s |

This isolates request overhead. Radio, TLS, SD and display costs require a
[separate physical test](SMOKE_TEST.md#resumable-media).
