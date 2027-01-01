<p align="center"><img src="docs/media/abvx-icon.png" width="96" alt="ABVx terminal icon"></p>

# Pocket OS for M5Stack Cardputer ADV

[![Checks](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/actions/workflows/checks.yml/badge.svg)](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/actions/workflows/checks.yml)
[![Release](https://img.shields.io/github/v/release/markoblogo/Pocket-OS-Cardputer-ABV?include_prereleases&label=release)](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**An offline music player, e-reader and voice recorder for the Cardputer ADV.**
Read along as Pocket Voice speaks English, watch video from microSD or try
the optional talking Pocket AI. The firmware runs on an ESP32-S3 with 8 MB
of flash and no PSRAM.

[**Download 0.3.0-rc9**](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/tag/v0.3.0-rc9) ·
[Choose your firmware](#install-or-update) · [Mac Companion](#mac-companion) ·
[Release notes](docs/RELEASE_0.3.0-rc9.md)

**New in RC9** · [Send videos and photos over Wi-Fi](#gallery), resume interrupted transfers and set a [Sleep Timer](#quick-settings) for music or English read-aloud. System Monitor shows available RAM and SD space.

[Send MP3s over Wi-Fi](#send-music-over-wi-fi) without removing
the card. Transfer and Music now release memory when you switch between them.
Press **F** in Launcher for [steady white or blinking white and red](#flashlight).

![Pocket OS running in the 3D Cardputer ADV emulator on Mac](docs/media/emulator-adv.png)

*Mac emulator showing the firmware display inside a 3D model of the ADV.*

## Pocket AI speaks on the device

Type `Hi` and press **Enter**. In a test on a physical ADV, the reply was
*“Don't just say things like that!”* The device can read the reply aloud
without a phone, Mac or cloud connection.

- **[Pocket AI](docs/USTM_POC.md)** uses the 4-bit [USTM-1](https://github.com/Mingaycat/USTM-1)
  character model for short, playful English replies. Each prompt starts fresh.
  Input is limited to 32 ASCII characters. Stop audio, Journey and Transfer
  before opening Pocket AI from the launcher.
  RC9 keeps long replies at 2×. Use **Fn + Up / Down**
  to scroll after generation.
- **[Pocket Voice](main/speech/README.md)** turns text into speech locally using
  a formant synthesizer with Flite and CMUdict pronunciation data. Replies
  speak by default. **Tab** toggles speech and remembers your preference.
- In **Reader** and **Notes**, press **V** to start or stop English speech.
  Reader underlines the current word and advances the page as you listen.

**Which build?** The public USB release includes English speech for books and
notes. Pocket AI requires a separate build with `POCKET_USTM=ON`, included
in the [Companion OTA1 build pair](docs/WIRELESS_ADV.md#build-boundaries).

## Install or update

**RC9 is a release candidate for Cardputer ADV only.** Check the flash
layout and [back up internal Voice recordings](docs/INSTALL.md#preserve-existing-data-first)
before updating. Keep a separate backup of your microSD.

| Your ADV | Update path | Wi-Fi |
| --- | --- | --- |
| Factory layout, one 4 MiB app slot | Verify the release checksums and follow the [USB guide](docs/INSTALL.md). | DIRECT |
| Already migrated to OTA1, two app slots | Test the matching emulator build, then follow the [Companion update guide](docs/WIRELESS_ADV.md#wi-fi-update). | HOME and DIRECT |

> [!WARNING]
> If your ADV already has HOME or OTA1, **do not flash the factory USB files**.
> They replace the partition table. The release kit has no automatic OTA1 migration tool.

## Mac Companion

Download the [Companion source kit](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/download/v0.3.0-rc9/ABVx-Companion-0.3.0-rc9-source.zip)
and extract it, or use the RC9 checkout. With Python 3 and Apple’s Command Line Tools installed,
run this from the extracted `ABVx-Companion` folder or the repository root.

```sh
zsh tools/install_companion_app.zsh
```

Open **Applications → ABVx Companion**. The installer leaves existing apps
in place. To upgrade, quit Companion and move the old app aside first.
Keep the Python installation available. Building firmware also requires
the full checkout and ESP-IDF 5.4.x.

| Connection | What to use it for |
| --- | --- |
| **HOME** | Keep the Mac on your usual network. In **Transfer**, press **H** and join a 2.4 GHz network. Pair once to let Companion find the ADV again. |
| **DIRECT** | In **Transfer**, press **Enter**. Join the network and enter the password shown on the ADV. The Mac may lose internet access while connected. |
| **FAT32 microSD in a Mac reader** | Sync music, video and full book libraries. The SD card stays separate from the USB programming connection. |

Both modes support selected MP3s and books, TXT notes, Voice backup and clock sync.
[Connection and pairing instructions](docs/COMPANION_DESKTOP.md#transfer-wi-fi-post-rc6)

## Send music over Wi-Fi

1. Update both Companion and the ADV to RC9. Put MP3s in
   `~/Downloads/Cardputer Local/Music Source`.
2. Leave the microSD in the ADV. Open **Transfer** and connect via HOME or DIRECT.
3. In Companion, open **Wi-Fi → Music**. Select up to 48 tracks, each from
   8 KiB to 32 MiB, then click **Preview**. Review additions and **Title only** repairs.
4. Click **Sync selected**. Wait for completion, press **Go** and open **Music**.

Companion compares file contents, skips duplicates and leaves unrelated tracks
in place. If interrupted, preview again. Completed tracks can be reused.
The [RC9 transfer protocol](docs/COMPANION_DESKTOP.md#resume-after-a-disconnect)
can resume MP3s and books from a verified offset after a new preview.
Use a card reader for large libraries.

[Wireless Music guide](docs/COMPANION_DESKTOP.md#wireless-music) ·
[Hardware results](docs/HARDWARE_ACCEPTANCE.md) — three tracks played after
HOME transfer without a reset on a development build. Physical DIRECT and
tracks over 5 MB still need testing.

## Send a book over Wi-Fi

1. Put an EPUB, FB2, HTML or TXT file in `~/Downloads/Cardputer Local/Books Source`.
2. Leave the microSD in the ADV. Open **Transfer** and connect using HOME or DIRECT.
3. In Companion, choose **Wi-Fi → HOME or DIRECT → Books → Preview**.
   Select titles and click **Sync selected**. Wait for completion before pressing **Go**.
4. Open **READ** on the ADV. Press **1** to enter speed reading, then **Enter**
   to start or pause. **↑ / ↓** change the speed. The screen stays awake during playback.

Companion compares converted text by content. **Title only** updates the title
and author without sending a second copy. If the connection drops, preview
again to reuse completed files. Wi-Fi leaves other books on the card.
[Book sync and recovery](docs/COMPANION_DESKTOP.md#wireless-books)

## Quick Settings

Press **Q** in Launcher. Use **Up / Down** to select a row and **Left / Right**
to adjust brightness (10–100%) or volume (Off through Max). **Enter** cycles
a value or opens Transfer or Flashlight. **Go** returns to Launcher.
Changes save to microSD when leaving the panel. Without a writable card they
last for the session. Changing volume clears the power-saving preset and
resets the player override. Wi-Fi still requires choosing HOME or DIRECT.

**Sleep Timer** · Select SLEEP and use Left / Right for 15, 30, 45 or 60 minutes.
Press **1** for a one-minute test or **Enter** to cancel. **T** cycles presets
during Music playback or while viewing a book or note. The timer stops Music
and English read-aloud even with the screen off. It resets on reboot.

**System Monitor** · Select SYSTEM and press Enter. Check firmware, battery,
free RAM, largest free block, minimum free RAM since boot and available SD space.
Enter refreshes SD space. Go returns to Quick Settings.

## Flashlight

Press **F** in Launcher for maximum brightness. Opening the light stops background music. **1** gives steady white, **2** blinks white and
**3** blinks red. **Left / Right** cycle modes. Both blink once per second.
**Go**, **Enter** or **F** restores the previous brightness and sleep timer.
The next launch always starts on steady white.

## Music, video and notes

- **Music** plays MP3s with shuffle and volume controls. Companion skips duplicate
  tracks by content. Use **N / P** to page through large libraries in READ or
  the stopped music list.
- **[Video](docs/VIDEO.md)** plays local clips with sound. Install FFmpeg and
  ffprobe, put clips in `~/Downloads/Cardputer Local/Video Source`, organize
  folders with **Lists**, then choose **Video → ⇄ SD**. Companion converts
  clips to 240 × 135 at 12 fps. A root-level `BOOT.mp4` of up to 10 seconds
  becomes a skippable startup clip.
- **Notes and Inbox** keep typed ideas and capture history on the device.
  The launcher also includes timers, routines and a file browser.
- **Voice** records short clips in internal flash. Companion verifies the size
  and SHA-256 of each backup and keeps the original on the ADV.
  [Local transcription](docs/VOICE_TO_TEXT.md) runs on the Mac.
- **[TONFELD setup guide](docs/TONFELD.md)** covers using the ADV as a remote
  for the Mac player over your local network.

## Gallery

Open **Gallery → Folder** in Companion to add JPEG, PNG or WebP images.
Each top-level subfolder becomes an album. Sync to a physical or virtual SD.
With RC9 on both devices, refresh **Virtual SD** and use **WI-FI** to
[send selected photos or videos with their folders](docs/COMPANION_DESKTOP.md#wireless-video-and-gallery).
The limit is 32 MiB per prepared file. [HOME transfer checks](docs/HARDWARE_ACCEPTANCE.md#home-video-and-gallery--2027-01-01) passed on ADV.
Open **GALLERY** on the ADV and press **Enter** to view, then cycle 2×, 4×
and fit. For vertical photos, turn the device clockwise. Square and landscape
images stay upright in the normal position.
[Gallery controls and limits](docs/COMPANION_DESKTOP.md#gallery)

## Games

Turn the ADV clockwise for **Tetris**, play draw-one **Klondike**, or explore
**DOOM LITE**, a small original raycaster that needs no WAD files.
[Keyboard controls](docs/GAMES.md)

<p>
<img src="docs/media/games-tetris.png" height="240" alt="Portrait Tetris software render">
<img src="docs/media/games-klondike.png" width="320" alt="Klondike software render">
<img src="docs/media/games-doom-lite.png" width="320" alt="Colour DOOM LITE software render">
</p>

*Software renders from the game drawing code.*

## Emulator and PLAUD Studio

[Download the RC9 visual assets](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/download/v0.3.0-rc9/Pocket-OS-Emulator-0.3.0-rc9-assets.zip).
The optional [Apple silicon emulator](docs/EMULATOR.md) runs ADV firmware in
a patched QEMU. Click the labelled keys or use your Mac keyboard. The local
[Virtual SD](docs/EMULATOR_MEDIA.md) profile uses the same media folders as
Companion, with audio output handled by the Mac. QEMU and ROMs require separate
setup. Test physical storage, radios, battery and speaker behaviour on hardware.

[PLAUD Link](docs/PLAUD_LINK.md) captures notes and time markers on the ADV.
Companion can import exported transcripts manually. PLAUD Studio simulates a
Note Pro for demos. Direct recorder control and cloud sync remain unverified.

<details>
<summary>View the PLAUD Studio simulation</summary>

![Simulated Note Pro beside the Cardputer emulator](docs/media/plaud-studio.png)

</details>

## Development and support

Build from the repository root with ESP-IDF 5.4.x activated. CI uses 5.4.4.

```sh
idf.py build
sh tools/check_host.sh
```

[Hardware checks](docs/HARDWARE_ACCEPTANCE.md) · [Data safety](docs/DATA_SAFETY.md) ·
[Smoke tests](docs/SMOKE_TEST.md) · [Roadmap](docs/ROADMAP.md) ·
[Changelog](CHANGELOG.md) · [Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md)

GNSS tracking remains experimental. Development is paused pending a working
receiver setup. When reporting an issue, include the board revision, firmware
build and steps to reproduce it. Keep credentials and personal files private.

Pocket OS code uses the **MIT License**. See [third-party notices](docs/THIRD_PARTY_NOTICES.md)
for bundled components.

<!-- ABVX:ECOSYSTEM:BEGIN -->
## ABVX ecosystem

- [TONFELD](https://github.com/markoblogo/TONFELD/releases/latest) — Controls TONFELD through the versioned, token-protected cast API and checks the shared contract in CI. Current release: `v0.48.8`.
- [AGENTS.md_generator](https://agentsmd.abvx.xyz/) — Keeps repository guidance and machine-readable context current. Current release: `v0.5.1`.
- [abvx-agent-skills](https://abvx.xyz/work/abvx-agent-skills) — Uses shared, reviewable agent capabilities during maintenance. Current release: `v0.16.1`.

_This block is generated from the reviewed ABVX ecosystem registry._
<!-- ABVX:ECOSYSTEM:END -->
