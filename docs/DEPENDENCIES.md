# Dependency inventory

The [offline synthesizer](../main/speech/README.md) includes repacked
Flite and CMUdict data. See [licenses](../main/speech/NOTICE) and
[generator with pinned input hashes](../main/speech/make_tables.py).

Status: maintained reference for the current source tree.

| Dependency | Current version | Source | Distribution boundary |
| --- | --- | --- | --- |
| USTM-1 | [5ea206ad](https://github.com/Mingaycat/USTM-1/tree/5ea206ad0f45ee0e7c388cf046e7c05294b2fce6) | Upstream `c_engine/calcseek_engine.{c,h}` and `native/calcseek_weights.{c,h}` | Unmodified in `main/ustm/vendor` with Apache-2.0 LICENSE. Linked only with `POCKET_USTM=ON`. |
| ESP-IDF | 5.4.4 | https://github.com/espressif/esp-idf | Build toolchain; not vendored |
| M5Unified | 0.2.21 (`3eaaf828`) | https://github.com/m5stack/M5Unified | Vendored under `components/M5Unified`; preserve its license |
| M5GFX | 0.2.28 (`d91077b9`) | https://github.com/m5stack/M5GFX | Vendored under `components/M5GFX`; preserve its license |
| minimp3 | vendored snapshot | https://github.com/lieff/minimp3 | Vendored under `components/minimp3`; preserve notices |
| Adafruit TCA8418 | local ESP-IDF port | https://github.com/adafruit/Adafruit_TCA8418 | Source under `main/lib`. Upstream license.txt blob `799c8575a907c0925a89ace6eb928d88b23dee51` |
| parakeet-mlx/model weights | optional, user-installed | documented in `VOICE_TO_TEXT.md` | Never bundled in firmware or Companion |

Local vendor patch: the M5Unified 0.2.21 `idf_component.yml` registry dependency
on M5GFX is removed because the matching M5GFX 0.2.28 source is already vendored
as a local component. This prevents ESP-IDF from downloading and compiling a
second copy; library source is otherwise taken from upstream tag 0.2.21.

Additional M5Unified 0.2.21 corrections define and bound the public LED type
accessor, reject out-of-range LED writes, accept time-only PowerHub alarms, and
clear the PowerHub alarm-enable bit with the correct mask.

## Update procedure

1. Update one firmware dependency per pull request and record its exact upstream
   tag or commit here.
2. Preserve upstream license files and document local patches.
3. Run host checks and a clean ESP-IDF build.
4. Run the hardware checklist for display, keyboard, SD, audio, Transfer and any
   dependency-specific surface. A successful build is not hardware acceptance.

Moving vendored M5 libraries to ESP-IDF Component Manager is deferred until the
same versions pass the physical-device matrix.

Local M5GFX 0.2.28 corrections: extended named colors are encoded as RGB565;
CST226 touch reports are clamped to caller capacity and successful coordinate
reads send the controller synchronization acknowledgement. These paths are not
used by Cardputer ADV, but remain safe for consumers of the vendored library.

## Optional host emulator (rc4)

| Dependency | Pinned source | Boundary |
| --- | --- | --- |
| Velxio QEMU | 985803692859cf8f08a48e4f13bbf95e8a6e6798 | Separate source download/build; repository GPL patches and host models; engine/ROM not in asset ZIP |
| M5Stack ADV geometry | M5_Hardware 99e69e112c7a01adad03a2b63edadb4ef439b10d | MIT; assembled CAD only, local Tab production-face correction |
| Three.js | 0.181.2 | MIT, hash-pinned browser files downloaded by prepare_assets.py |
| DejaVu Sans Bold | Matplotlib v3.10.0 font distribution | Font-specific license in tools/emulator/fonts; no Matplotlib dependency |
| Blender | 4.5.15 LTS exercised | Optional local asset generation, not firmware or a bundled executable |

Firmware dependencies above are unchanged by this host feature. Original owner
photographs and EXIF are excluded. The optional module texture contains only a
rectified crop of the printed mass-produced label. Rendering/capture receipts
identify geometry and firmware hashes; see EMULATOR.md and FRAMEWRIGHT.md.

## Unreleased PLAUD Link

| Dependency | Pin / source | Boundary |
| --- | --- | --- |
| Official PLAUD MCP client | `@plaud-ai/mcp@0.3.16`; registry integrity in `integrations/plaud-import-v1.json` | Optional external install; no client or account started automatically; fixture-only transport tests |
| PLAUD wordmark | Manufacturer PNG, SHA-256 `1631f567099e326491c85f9afbeabd7077213c31601038148cb3b85b8465da53` | Product identification; third-party branding, outside project MIT; see `tools/plaud_ui/BRANDING.md` |
| FFmpeg | Existing host CLI, not bundled | Timestamped-PNG screencast encoding; no microphone opened by movie capture |
| AVFoundation / WebKit / AppKit | macOS SDK frameworks | Optional native microphone helper and file dialogs; build on Mac, physical interaction acceptance separate |

PLAUD geometry is reconstructed by `tools/emulator/build_plaud.py`; generated
Blender/GLB assets and local demo captures remain under ignored `build/`, not the
source commit. Existing M5Stack/Three.js/DejaVu provenance above still applies.

## Optional virtual-media image helper

[PyFatFS 1.1.0](https://github.com/nathanhi/pyfatfs) (MIT), with exact host-only pins in
`tools/emulator/requirements-media.txt`. Creates/verifies a disposable FAT16 image,
never mounts a Mac disk and is not included in firmware. SDK image-writer probes
were rejected for this media profile; the existing IDF Voice SPIFFS generator is unchanged.
