# Pocket OS 0.3.0-rc4 — Reader and live ADV emulator

Pre-release for **M5Stack Cardputer ADV**, 8 MB flash, without PSRAM.

- Reader lists indexed book titles and authors, uses ASCII/transliterated labels
  and scrolls the selected long title. Existing files/bookmarks retain identity.
- Active speed reading keeps the display awake; pause/exit restores the normal
  power policy. Companion writes transliterated author metadata for new indexes.
- Experimental Mac arm64 emulator runs the actual firmware binary with SPI LCD,
  56-key matrix, Go and virtual Reset. The 3D ADV has official enclosure geometry,
  photo-matched labels, clickable animated keys and whole-device capture.
- Portrait Tetris addressing and slow-frame Go sampling are tested in the host
  peripheral model. Framewright receives a silent, approximately 18-second demo.
- Documentation distinguishes software, emulation, older device evidence and
  pending physical checks. Research donors remain optional future work.
- Player documentation and CI now target TONFELD (formerly YTMamp); its existing
  v1 protocol headers and configuration remain compatible.

## Assets and installation

Download the three firmware binaries plus `SHA256SUMS.txt`; verify checksums and
follow [INSTALL.md](INSTALL.md). Back up internal recordings/settings. Do not
erase flash for an ordinary upgrade. No Voice or merged whole-flash image ships.

The Companion source ZIP contains tools and the local Mac installer, not Python
or a notarized standalone runtime. The optional emulator asset ZIP contains
editable Blender/GLB geometry, browser modules and their licenses. QEMU and the
ESP32-S3 ROM must be obtained separately; credentials and original owner photos
are excluded. See [EMULATOR.md](EMULATOR.md) and [FRAMEWRIGHT.md](FRAMEWRIGHT.md).

The attached firmware was compiled locally with ESP-IDF **5.4.2**. The associated
GitHub Checks build uses **5.4.4**; its separate artifacts need not be byte-equal.

## Evidence and limits

Host checks, firmware build, native peripheral assertions, browser Tab-click
verification and Games capture passed locally. The complete H.264 demo was decoded
and visually inspected. See the [scoped audit](AUDIT_2026-12-04.md).

No device was flashed in this block. Reader hardware verification is pending.
Emulation does not prove SD/RF, charging/battery or audio behavior. The virtual
headphone plug follows the Mac output-route indicator; firmware sound is not
implemented. GPS remains paused. This is a **pre-release**, not hardware-certified
stable firmware or an M5Burner publication.
