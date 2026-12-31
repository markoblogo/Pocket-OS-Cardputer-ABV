# Experimental Cardputer ADV emulator on Mac

The emulator executes the **real ESP32-S3 firmware binary**. Launcher, Reader
and Games pixels come from its SPI transactions, not a desktop reconstruction
of application screens. The 3D enclosure is presentation; keyboard events enter
the emulated TCA8418 and Go enters GPIO0. Reset targets the virtual board only.
This tool supplements, and does not replace, physical-device acceptance.

## Local Companion snapshot

From a prepared checkout, choose an unused destination on this Mac.

```sh
ABVX_LOCAL_EMULATOR=1 zsh tools/install_companion_app.zsh "$HOME/Applications/ABVx Companion.app"
```

This opt-in install needs a physical firmware build in `build/` with
`-DPOCKET_EMULATOR_MEDIA=OFF`, the matching ESP-IDF environment, the generated
ADV model, Three.js assets, local ESP32-S3 ROM and patched QEMU from the steps
below. The Mac still needs its Python and QEMU libraries (GLib and libgcrypt).
The installer bundles a fixed firmware snapshot and blank SPIFFS. Reinstall
to refresh the snapshot. Keep the resulting app private. Release kits exclude
these runtime files.

Open **Emulator**. Verify the Launcher appears, click a key, press Enter
on the Mac and use Go to return. Reset affects only the virtual board.
Studio and Emulator share a session. Quitting Companion stops its own board.
The base profile has no SD. Use the [media profile](EMULATOR_MEDIA.md)
to enable the virtual card in Companion. Generated PLAUD assets still need the checkout.

## What is and is not qualified

| Surface | Boundary |
| --- | --- |
| Native Mac arm64 runtime | Locally built, version-pinned Velxio QEMU source with repository patches |
| SPI2/SPI3 | Correct CLR/RAW addresses, latched TRANS_DONE, mask/W1C; SPI3 and GDMA display path |
| Display / input | ST7789 pixels, both I2C controllers, 56 key positions, modifiers, Go and virtual Reset |
| 3D view | Official ADV enclosure, production-photo Tab adjustment, readable primary/secondary legends, individual key travel |
| Capture | Whole-device canvas, live LCD, observed key events, model/firmware hashes; Framewright contract below |
| Voice fixture | Fresh synthetic empty SPIFFS in a new virtual flash image; no real recordings copied |
| Audio | Mac output-route indicator/cable only; firmware audio is **not implemented** |
| SD, audio desktop adapter | Optional [media build](EMULATOR_MEDIA.md); separate from physical SPI/I2S behaviour |
| Wi-Fi, Bluetooth, GNSS, power | Not qualified; no RF, charging or battery-accuracy claim |

A raw erased Voice partition causes an expensive first-use scan/format in the
emulator. The runner generates an empty filesystem using the build's own IDF
SPIFFS generator and settings. It validates the 4 MiB app / 2 MiB Voice layout
before seeding **only its new virtual image**. It never opens `/dev/*`, real SD
volumes or a physical Cardputer. Guest writes remain in a QEMU snapshot.

## Setup

Prerequisites: arm64 macOS, a successful ADV ESP-IDF build, Python, the local QEMU
source build dependencies (Meson 1.5, Ninja, pkgconf, GLib, libgcrypt), and Blender
4.5 for regenerating geometry. A ready asset ZIP avoids the Blender step.

QEMU source and ROM are obtained separately from Velxio. No personal key, vendor
binary, ROM or source download credentials are shipped here. The exact evaluated
source is `985803692859cf8f08a48e4f13bbf95e8a6e6798`:

```text
velxio-qemu-src-98580369.tar.gz
SHA256 2ed11c89094bed93059c48981fd23e6a158274fc514e261a980004387d4140e8
esp32s3_rev0_rom.bin
SHA256 b5c7090cc22efce51c1323cef31ca96fcd673a5b1d1b1017e219d393f2659913
```

The local build applies `tools/emulator/patches/` and copies the host peripheral
header. Use Python 3.12+ for safe extraction of source symlinks. Example with an
existing Python environment containing Meson/pkgconf:

```sh
python3 tools/emulator/build_local.py \
  --archive /path/to/velxio-qemu-src-98580369.tar.gz \
  --environment /path/to/build-environment
```

This produces `build/emulator-probe/qemu-local/velxio-qemu-98580369/build/qemu-system-xtensa`.
Put the verified S3 ROM in a separate directory passed as `--rom-dir`.

Get pinned MIT geometry and Three.js files (no installation scripts):

```sh
python3 tools/emulator/prepare_assets.py
/path/to/Blender --background --factory-startup \
  --python tools/emulator/build_device.py -- \
  --reference build/emulator-probe/hardware-reference \
  --output build/emulator-probe/device
```

Alternatively extract the release's `Pocket-OS-Emulator-*-assets.zip` into
`build/emulator-probe/`; it contains `device/` and `three/`. To reproduce the
photo-matched module label, pass `--stamp-texture` with its included PNG.
The original owner photos and their background/metadata are not distributed.

## Run and control

```sh
python3 tools/emulator/run.py \
  --qemu /path/to/qemu-system-xtensa --rom-dir /path/to/roms
```

Open <http://127.0.0.1:17865/>. The default working directory is on the internal
`/tmp` disk: frequent frame/input writes must not compete with external-volume
I/O. The runner prints its directory; Ctrl-C stops only its child processes.
`--build` selects a different firmware build. `--voice-image` may supply a
synthetic 2 MiB SPIFFS fixture when the original IDF generator is unavailable.

- Click black keys. Fn/Shift/Ctrl/Alt/Opt clicks toggle held modifier state.
- Mac Tab, arrows, Enter, Escape/Back and Home/Go use the same hardware input path.
- Go is also available on the rear edge and below the model. Reset is separate.
- Drag to orbit, scroll to zoom, or use top/3D/90-degree presets. Portrait mode
  rotates the device presentation; it does not change application state.
- The standalone input API returns a ticket. The viewer waits for the guest to
  consume its events before completing the operation. Capture actions serialize
  against acknowledgements; slow emulation can extend the requested duration.
  Go taps wait for a GPIO sample, with a bounded hold, so slow game frames do
  not swallow a short host pulse. ST7789 MADCTL transforms writes into physical
  display RAM, including the portrait Tetris rotation.

The Mac output probe uses read-only system audio information. Known headphones
show a virtual plug/cable; speakers hide it. Unrecognized DACs and unavailable
metadata remain `unknown`. It does not record a microphone, switch OS routing
or imply an I2S audio stream. Actual headphone hardware acceptance is separate.

## Tests and provenance

```sh
python3 tests/emulator_bridge_test.py
python3 tools/emulator/check_peripherals.py --qemu /path/to/patched-qemu \
  --rom-dir /path/to/roms --flash /path/to/disposable-virtual-flash.bin
```

The SPI test runs direct physical MMIO assertions after machine realization.
It checks both controllers' completion, masking and write-one-to-clear behavior.
It also checks portrait/landscape physical pixel addressing. Use `--suite input`
for all 56 matrix positions and GPIO Go sampling.
Build/host checks, emulator execution and device observations are separate.

M5Stack geometry: `M5_Hardware` commit
`99e69e112c7a01adad03a2b63edadb4ef439b10d`, MIT. Three.js 0.181.2 is pinned by
archive hash; DejaVu Sans Bold ships with its license. QEMU modifications and
`cardputer_host.h` retain GPL-2.0-or-later notices. See
[dependencies](DEPENDENCIES.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
The [earlier negative probes](archive/EMULATOR_PROBE_2026-12-04.md) are history,
not the status of the patched runtime. [Framewright capture](FRAMEWRIGHT.md).

Local media/source-folder adapter and review-capture boundaries: [EMULATOR_MEDIA.md](EMULATOR_MEDIA.md).

## ADV display colors

The local QEMU engine writes controller-order pixels to `frame.ppm`.
The frame bridge and capture tool map them to the ADV panel's BGR wiring.
Use `/frame.png` to check displayed colors. Flashlight **3** should alternate
solid red (#ff0000) with black, while **2** alternates white with black.
