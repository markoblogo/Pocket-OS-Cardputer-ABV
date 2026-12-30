# Third-party notices and release boundary

- M5Unified: keep `components/M5Unified/LICENSE` with source distributions.
- M5GFX: keep `components/M5GFX/LICENSE` with source distributions.
- minimp3 public domain dedication in `components/minimp3/minimp3.h`.
- Adafruit TCA8418 port under BSD terms in `main/lib/adafruit_tca8418/license.txt`.
- Flite and CMUdict pronunciation data in `main/speech/NOTICE`. The factory
  firmware includes these data. Keep FIRMWARE-NOTICES.txt with binaries.
- USTM-1 engine and weights are in the source checkout under
  `main/ustm/vendor/LICENSE` (Apache-2.0). Only opt-in builds include them.
  Neither the factory firmware nor Companion source kit contains the weights.
- Optional parakeet-mlx and NVIDIA/MLX-community model weights are installed
  separately. Their own licenses/model cards apply; weights are not bundled.

The root MIT license applies only to project-owned code. It does not replace or
relicense bundled third-party components. See `DEPENDENCIES.md` for versions and
source locations. M5Burner stable publication still requires the hardware gate.

## Optional emulator

- M5Stack ADV CAD, commit `99e69e112c7a01adad03a2b63edadb4ef439b10d`: MIT;
  the asset kit retains `M5STACK-LICENSE.txt`.
- Three.js 0.181.2: MIT; its LICENSE accompanies the browser files.
- DejaVu Sans Bold: Bitstream Vera/DejaVu/Arev terms in
  `tools/emulator/fonts/LICENSE_DEJAVU`, copied into the asset kit.
- QEMU source modifications and `tools/emulator/cardputer_host.h` are
  GPL-2.0-or-later, not covered by the project's general MIT notice. The full
  engine/ROM are acquired and built separately; the public asset kit excludes
  those executables and original owner photographs.

Third-party product marks identify the device being emulated. They do not imply
M5Stack endorsement. Module-label artwork is a device-reference crop, not a new
Pocket OS identity.

## Unreleased PLAUD presentation

PLAUD device branding/wordmark is third-party product identification, not covered
by the project MIT license. Source and limits: `tools/plaud_ui/BRANDING.md`. The
geometry is reconstructed from manufacturer views and awaits physical comparison.
No PLAUD firmware, account materials or original owner photographs are bundled.

## Optional FAT image preparation

PyFatFS 1.1.0: https://github.com/nathanhi/pyfatfs, MIT, copyright its contributors.
Used only by the optional local image builder; not vendored into firmware or the
Companion app. PyFilesystem2 and the pinned helper runtime retain their upstream
licenses. See tools/emulator/requirements-media.txt and installed distribution notices.
