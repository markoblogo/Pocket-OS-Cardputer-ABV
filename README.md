<p align="center"><img src="docs/media/abvx-icon.png" width="96" alt="ABVx terminal icon"></p>

# Pocket OS / ABVx for Cardputer ADV

[![Checks](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/actions/workflows/checks.yml/badge.svg)](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/actions/workflows/checks.yml)
[![Release](https://img.shields.io/github/v/release/markoblogo/Pocket-OS-Cardputer-ABV?include_prereleases&label=release)](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**A video and music player, book reader, short voice recorder and three keyboard games on one pocket computer.**

Built for the **M5Stack Cardputer ADV**, its 240x135 display and 8 MB flash,
without PSRAM. Media stays on your SD; the Mac Companion prepares files and
exports internal recordings. Everyday use works without an AI service.

[Download RC7](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/tag/v0.3.0-rc7) ·
[Install / upgrade](docs/INSTALL.md) · [Mac Companion](docs/COMPANION_DESKTOP.md) ·
[Games controls](docs/GAMES.md)

## RC7 · Which version should I use?

| Your setup | What to use |
| --- | --- |
| Factory layout, one 4 MiB app | [USB installation](docs/INSTALL.md). Includes offline English speech in books and notes, plus temporary Transfer Wi-Fi. |
| Already migrated to OTA1 | [Wi-Fi update](docs/WIRELESS_ADV.md). Includes one saved HOME network, pairing, DIRECT, and optional offline Pocket AI. **Do not flash the factory binaries.** |
| Mac | [Companion](docs/COMPANION_DESKTOP.md) for libraries, reviewed TXT exchange, Voice backup and clock sync. The optional local emulator uses a separate runtime. |

[RC7 release notes](docs/RELEASE_0.3.0-rc7.md) · [Hardware checks](docs/HARDWARE_ACCEPTANCE.md) · [Roadmap](docs/ROADMAP.md)

## Send a book without removing the card

Put an EPUB, FB2, HTML or TXT in `~/Downloads/Cardputer Local/Books Source`.
Keep the microSD in the ADV and open **Transfer**. In Companion select
**Wi-Fi → HOME or DIRECT → Books → Preview**. Pick titles and press **Sync selected**.
**Title only** repairs an existing entry without sending the text again.
Open **Read** after completion. **1** starts speed reading and **V** speaks English.

[Book sync and recovery](docs/COMPANION_DESKTOP.md#wireless-books)

## Video on the ADV

Put a clip in `~/Downloads/Cardputer Local/Video Source`. In Companion, choose
**Video → ⇄ SD** (rc6 **Convert and sync videos**) with your FAT32 card in the Mac reader. Open **VIDEO**
on the ADV. **Enter** plays or pauses, **Go** returns, **D** shows playback stats.
Name a clip **BOOT.mp4** (up to 10 seconds) for a skippable startup video.

[Video setup and controls](docs/VIDEO.md) · [Device retest](docs/HARDWARE_ACCEPTANCE.md#buffered-video-pilot--2026-12-13)

## Earlier field check — 7 December 2026

ADV installation and unchanged Voice/settings digests are verified. Two real
PLAUD transcript exports passed manual Companion import, display, deduplication
and export checks. **Summary was not requested.**
[Evidence and limits](docs/FIELD_STATUS_2026-12-07.md).

> **0.3.0-rc7 is a release candidate.** Software checks and hardware observations
> are tracked separately. GPS development is paused: the tested CAP responds on
> I2C but supplies no GNSS UART data. Music, Reader and Games do not require GPS.

## On the device

| App | What it does |
| --- | --- |
| Video | Local clips with sound, folder playlists and a skippable intro |
| Music | MP3 playback, shuffle, volume, readable titles and library navigation |
| Reader | TXT reading, speed reading and bookmarks; Companion converts EPUB/FB2/HTML. Shows indexed titles/authors, scrolls the selected long title and keeps the screen on during active speed reading |
| Voice | Short internal recordings and size/SHA-256-verified Wi-Fi export |
| Games | Portrait Tetris, draw-one Klondike with sequence moves, colour DOOM LITE |
| Notes / Inbox | Keyboard capture, local history and recovery-aware persistence |
| Time / Routines / Files | Timers, habits and access to SD content |
| Transfer | Temporary Wi-Fi AP for internal Voice, clock sync and staged uploads |
| TONFELD remote | Optional token-protected LAN controls; [TONFELD setup guide](docs/TONFELD.md) |
| Journey | Experimental GNSS tracking; hardware work is paused |

## Games that fit the screen

Turn the device clockwise for **Tetris**: the complete 10x20 field uses 10-pixel
cells. **Klondike** supports alternating-colour runs, stock recycling and scrolling
through long columns. **DOOM LITE** is an original small raycaster with coloured
walls, enemies, hit detection and an exit. It is an adaptation, not the original
DOOM engine; it needs no WAD, extra firmware or SD assets.

<p>
<img src="docs/media/games-tetris.png" height="240" alt="Portrait Tetris software render">
<img src="docs/media/games-klondike.png" width="320" alt="Klondike software render">
<img src="docs/media/games-doom-lite.png" width="320" alt="Colour DOOM LITE software render">
</p>

These are software-rendered fixtures from the game drawing code, with approximate
host font metrics. They are **not device photographs**. Controls and hardware
checks are in [Games](docs/GAMES.md).

## Get started

1. Read [backup and installation](docs/INSTALL.md). Upgrade without `erase_flash`.
2. For the factory layout only, verify the release checksums and use the three USB binaries.
   This build targets **ADV only**, not the original Cardputer.
3. Prepare a **FAT32** SD using the local pipeline or Mac Companion.
4. Follow the [smoke checklist](docs/SMOKE_TEST.md) before relying on a new build.

For a source build, use **ESP-IDF 5.4.4**:

```sh
. "$HOME/esp/esp-idf-v5.4.4/export.sh"
idf.py build
sh tools/check_host.sh
```

## Mac Companion

```sh
zsh tools/install_companion_app.zsh
```

Open **Applications > ABVx Companion**. Choose a task after connecting the relevant
transport. The native window uses a compact, high-contrast terminal interface.
It requires Python 3 and Apple's command-line tools (`xcrun`/`swiftc`) for the
local app build; firmware builds also require ESP-IDF and the
checkout. The app is locally signed, not Apple-notarized. Existing installations
are preserved; the installer accepts a different destination.

| Connection | Purpose |
| --- | --- |
| USB | Firmware programming; the SD does not appear as a USB drive |
| SD card reader | Video, music, books and external note backup |
| Transfer Wi-Fi | Selected books, Voice backup and clock, plus [reviewed TXT transfers](docs/COMPANION_DESKTOP.md#transfer-wi-fi-post-rc6) in RC7 Companion |

Open Transfer on Cardputer and join the Wi-Fi network using the displayed
password. Bluetooth file transfer is not implemented. [Companion instructions](docs/COMPANION_DESKTOP.md).

## A live Cardputer on your Mac

The optional [Pocket AI experiment](docs/USTM_POC.md) runs USTM-1 locally
for short English conversations. It requires a separate build.

The [private ADV preview](docs/WIRELESS_ADV.md) includes HOME and DIRECT,
local discovery, optional remembered pairing, Wi-Fi firmware updates
and offline English speech. Test the matching emulator
image in **Device → Firmware** first. After migration, use the OTA1 workflow.
The legacy USB flash instructions use a different partition layout.

The optional **3D emulator** runs the actual ADV firmware in a locally patched
QEMU. Its display receives the firmware's SPI pixels; clickable keys feed the
TCA8418 keyboard model. The official M5Stack enclosure, labelled keys and Go/Reset
form one controllable device, with whole-device video capture for Framewright.

[Emulator setup and controls](docs/EMULATOR.md) ·
[Framewright capture contract](docs/FRAMEWRIGHT.md)

![Cardputer ADV running real firmware in the experimental Mac emulator](docs/media/emulator-adv.png)

Emulated firmware display and reconstructed ADV presentation; not a device photograph.

This is an experimental Mac arm64 tool, not a substitute for hardware acceptance.
SD, Wi-Fi/GNSS, accurate battery behaviour and firmware audio are not qualified.
The Mac audio-output indicator and headphone-cable visual do not create an audio
stream. QEMU/ROM and model weights are not bundled in the source kit.

### Video preparation

[VIDEO](docs/VIDEO.md) adds an optional startup clip and a local video player.
Install FFmpeg and ffprobe on the Mac. Companion converts clips to 240 × 135
at 12 fps with 24 kHz mono sound. **Lists** (rc6 **Manage playlists on this Mac**) moves
source files between folders. Changes reach the card on the next video sync.
Existing PAV1 clips still work without conversion.

### Large libraries

Use **N / P** for next / previous groups of 256 in READ and the stopped music
list. Companion verifies file contents and skips unchanged payloads. A book
with unchanged text keeps its bookmark across filename changes once indexed
and opened with rc5. Back up the SD before migration.

### PLAUD Link

Companion includes an optional black Note Pro functional simulator,
standalone/joint 3D scenes, local Companion sessions and screencast capture.
The PLAUD Launcher mode captures notes/time markers for import into Companion.
Two real transcript exports were imported manually. Direct control and cloud sync remain unverified. [Preparation and limits](docs/PLAUD_LINK.md).

![PLAUD Studio with the Cardputer PLAUD mode](docs/media/plaud-studio.png)

QEMU firmware display beside a functional Note Pro simulation. This is a rendered
demo, not a physical-device photograph or a confirmed cloud connection.

## Your files

- MP3 duplicates are identified by content; titles have readable ASCII fallbacks.
- Payloads are verified before publishing the new index; previous payloads remain
  hidden for recovery. Sync does not automatically prune that recovery folder.
- Invalid music sources stop a normal sync before replacing a good library.
- Voice export checks size and SHA-256 and retains device originals.
- A mount failure does not automatically format non-empty Voice storage.

Keep backups: SD electrical faults, card removal and power loss still need
physical testing. [Data safety](docs/DATA_SAFETY.md).

## Optional AI

Local transcription and experimental intent routing run on the Mac. Model
weights are installed separately. There is no autonomous on-device LLM in this
release. [Voice to text](docs/VOICE_TO_TEXT.md).

## Project and contributions

[Status](docs/PROJECT_STATUS.md) · [Roadmap](docs/ROADMAP.md) ·
[Release audit](docs/AUDIT_2026-12-04.md) · [Hardware evidence](docs/HARDWARE_ACCEPTANCE.md) ·
[Changelog](CHANGELOG.md) · [Module boundaries](docs/FIRMWARE_MODULES.md) ·
[Contributing](CONTRIBUTING.md) · [Documentation index](docs/README.md)

If you use Pocket OS, a star helps other Cardputer owners find it. Reports with
board revision, version and reproduction steps help more than a vague failure.
Do not publish private recordings, books, location tracks or Transfer passwords.

Project-owned code uses the **MIT License**. Vendored components retain their own
licenses; see [third-party notices](docs/THIRD_PARTY_NOTICES.md).

<!-- ABVX:ECOSYSTEM:BEGIN -->
## ABVX ecosystem

- [TONFELD](https://github.com/markoblogo/TONFELD/releases/latest) — Controls TONFELD through the versioned, token-protected cast API and checks the shared contract in CI. Current release: `v0.48.8`.
- [AGENTS.md_generator](https://agentsmd.abvx.xyz/) — Keeps repository guidance and machine-readable context current. Current release: `v0.5.1`.
- [abvx-agent-skills](https://abvx.xyz/work/abvx-agent-skills) — Uses shared, reviewable agent capabilities during maintenance. Current release: `v0.16.1`.

_This block is generated from the reviewed ABVX ecosystem registry._
<!-- ABVX:ECOSYSTEM:END -->

### Desktop review media (source development)

Companion and Studio controls are English. The optional [local media adapter](docs/EMULATOR_MEDIA.md)
uses the same Music, Books and Video source folders as physical sync.
In the private RC7 Mac media profile, stop the emulator, select **Virtual SD** and reopen **Emulator**. The guest runs Reader and both players.
The Mac handles audio output. Physical SD/I2S, GNSS and RF checks remain separate.
