# Pocket OS 0.3.0-rc8 · Wireless Music and Flashlight

Release candidate for M5Stack Cardputer ADV and Mac Companion.

## Choose the correct update

**Already using HOME or OTA1?** Use the matching ADV OTA1 image through
Companion. Never flash the factory USB files over an OTA1 installation.
Back up Voice first and confirm the matching update ID on the device.
After reboot, press Enter on UPDATE CHECK to keep the update.

The three public binaries target the factory USB layout only. Follow
docs/INSTALL.md in the matching checkout. HOME requires a separately
provisioned OTA1 build. The Companion ZIP contains source and an installer.
The optional emulator ZIP contains visual assets. Supply QEMU and ROM separately.
Verify downloads against SHA256SUMS.txt.

## Send music without removing the card

1. Put MP3s in `~/Downloads/Cardputer Local/Music Source`.
2. Open Transfer on ADV. Choose HOME or DIRECT, then Wi-Fi → Music in Companion.
3. Select up to 48 tracks, each from 8 KiB to 32 MiB. Preview, review the plan and Sync.
4. Wait for completion, exit Transfer and open Music.

Companion compares SHA-256 content hashes, repairs missing catalog titles
and preserves existing tracks. The device verifies staged files before
committing them with a recovery journal. Retry interrupted files from the
beginning. Use a card reader for bulk libraries and video.

## Flashlight

Press **F** in Launcher for maximum brightness. Opening the light stops background music. Use 1 for steady white, 2 for blinking white or 3 for
blinking red. Arrows cycle modes. Blinking alternates 500 ms on and 500 ms off.
Go, F or Enter closes the light. Each launch starts in steady white.

## Audit and verification

- Transfer releases idle Wi-Fi memory on exit. Stopped playback releases buffers
  before Transfer. Music adapts buffering to available memory and reports low
  memory separately from malformed audio. Uploads share a 4 KiB buffer.
- Host checks and ESP-IDF 5.4.2 builds passed for factory, ADV OTA1 and emulator.
  The factory packager rejected the OTA1 layout. The Companion source kit
  passed an isolated Mac installation and local signature check.
- Emulator preview and capture now display red and blue correctly. Emulator
  checks covered full-screen colors, blink timing phases and exit while dark.
- The owner confirmed HOME installation, all three light modes and Go on an
  RC8 build before the background playback fix. That fix still needs a device test.
  Three stereo MP3s played without a reset on the preceding development build.
  That run recorded a low memory watermark of 4,888 bytes. Repeat sustained
  transfers before claiming endurance. See docs/HARDWARE_ACCEPTANCE.md.
- Physical DIRECT, factory USB installation, brightness restoration and sleep
  timing remain open for RC8.
