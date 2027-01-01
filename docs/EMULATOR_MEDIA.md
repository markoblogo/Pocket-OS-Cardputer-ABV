# Local media and review capture

Available in rc6. See [VIDEO](VIDEO.md) for --video and --video-only. No device is flashed by these commands. The normal
ADV build uses its physical SPI card. **Never flash an emulator-media binary.**

RC9 also includes [Gallery Source](COMPANION_DESKTOP.md#gallery)
on Virtual SD. A gallery-only source works without books or music.
The video-only option still excludes other media.

## Local Mac app after rc6

Prepare the assets in [Emulator](EMULATOR.md), install the pinned FAT helper
and build the separate media firmware as described below. Install FFmpeg and
ffprobe for video. Use an unused app destination.

```sh
ABVX_LOCAL_EMULATOR=media zsh tools/install_companion_app.zsh "$HOME/Applications/ABVx Companion.app"
```

1. Add files to `~/Downloads/Cardputer Local` under `Music Source`, `Books Source`
   or `Video Source`. Video uses one level of playlists and optional top-level BOOT.
2. Stop the emulator. Choose **Virtual SD**.
   This builds a complete replacement from the current folders. Empty categories
   disappear. An entirely empty library or failed build retains the previous card.
   Unchanged video sources reuse the verified local PAV cache.
3. Wait for **Virtual SD ready**. Open **Emulator** and check LISTEN, READ and
   VIDEO. Stop discards the session copy, including new notes and bookmarks.
   Export virtual PLAUD notes first if needed.

The Mac stores the private image and prepared files under
`~/Library/Application Support/ABVx Companion/VirtualSD`. FAT16 capacity is
32–1024 MiB including overhead. Allow extra disk space for the prepared files,
the new generation during updates, temporary conversion and the live copy.
No automatic updates, real SD access or firmware flashing occur in this workflow.
The public rc6 kit does not contain this profile.

## Shared source folders, separate writable media

`prepare_media.py` uses the existing Companion music/book preparation pipeline,
including content deduplication, EPUB conversion and ASCII title indices. The optional
PyFatFS 1.1.0 helper writes and reads back the FAT image without mounting a disk. Its
input defaults to `~/Downloads/Cardputer Local/{Music Source,Books Source}`.
Only a new output directory is accepted; source folders are not modified.

```sh
. ~/esp/esp-idf-v5.4.2/export.sh
python3 -m pip install --target build/emulator-probe/fat-image-runtime \
  -r tools/emulator/requirements-media.txt
python3 tools/emulator/prepare_media.py \
  --root '/path/to/Cardputer Local' --output build/my-virtual-media \
  --size-mib 128
idf.py -B build/emulator-media -DPOCKET_EMULATOR_MEDIA=ON \
  -DSDKCONFIG="$PWD/build/emulator-media-sdkconfig" build
python3 tools/emulator/run.py --build build/emulator-media \
  --qemu /path/to/updated-local-qemu --rom-dir /path/to/roms \
  --sd-image build/my-virtual-media/sd.img \
  --media-root build/my-virtual-media/sd
```

Use the updated `cardputer_host.h` and patches when building local QEMU.
A separate sector mailbox at `0x600f0000` transports a FAT image. FatFs, book
catalogue, page layout and speed reading execute in the guest. This is a desktop
adapter, **not an electrical model of ADV SPI SD**. QEMU's native SDMMC probe did
not qualify; it is not the selected path.

Each run copies the supplied image into its new private run directory. Only that
copy can be written by guest Notes, bookmarks, routines and PLAUD sessions.
Sector access is bounded; the guest cannot select host filenames. There is no
host disk mount, card format or device-node access. The prepared source-image
hash is in the run manifest. Notes imported from the virtual card are read from
a paused, coherent copy; the guest resumes before parsing. The parser accepts
bounded FAT16 8.3 PLAUD session files, not arbitrary archive paths.

The optional media build validates the selected MP3 with the guest decoder,
then routes playback/track/volume state through the mailbox to the browser's
local audio player. It reads only MP3 basenames under the explicit prepared
mirror. The Mac owns the sample clock/output; this **does not emulate the I2S
speaker or prove hardware audio quality**. Browser playback needs a user gesture
or an explicit capture-browser autoplay policy. Film audio stays separate.

## Companion configuration

The existing Studio can start this board using explicit process configuration:

- `ABVX_QEMU`, `ABVX_QEMU_ROM_DIR`: existing local engine/ROM.
- `ABVX_EMULATOR_BUILD`: separate media build directory.
- `ABVX_EMULATOR_SD_IMAGE`: prepared FAT source image.
- `ABVX_EMULATOR_MEDIA_ROOT`: prepared mirror containing `music/`.
- `ABVX_BACKUP_ROOT`: separate local demo/session destination.
- `ABVX_SD_ROOT`: optional explicit SD/directory root for native Companion demos;
  it does not make that directory a physical card.

**Import virtual Cardputer notes** is limited to the virtual board owned by this
Companion process. It snapshots that board's writable image and passes its real
session TXT through the existing deduplicating importer. It cannot read a
physical device, another process's image or an arbitrary browser-supplied path.
Cloud/physical PLAUD control remains unavailable.

## Capture and provenance

Controls in Companion, Studio, emulator and native dialogs are English. UTF-8
book/transcript/note contents keep their original language. A Russian sample is
content, not a Russian interface.

The media build publishes its current screen/Launcher index and display-off bit
for capture assertions. Guest screen state is separate from delivered key events:
a consumed FIFO event alone does not prove a transition. Wait for the intended
screen and image before recording the result. An unsaved PLAUD session correctly
requires a retry or explicit discard; extra Go presses do not bypass that guard.
The 450 ms minimum key highlight is presentation timing, not an electrical pulse.
Portrait framing fits the entire device.

A local synthetic spoken fixture may be explicitly selected with
`ABVX_PLAUD_DEMO_WAV`: mono PCM16, 16 kHz, at most 90 seconds/10 MiB. It is labelled
prerecorded synthetic speech, clipped to capture elapsed time, and never uses a
microphone. Imported fixture transcripts/summaries are not ASR/cloud results.
Saved audio/text can be inspected through token-protected, hash-verified artifact
reads. Source, personal note and provider text stay separate.

Use a new immutable filename when installing a rebuilt local QEMU. Do not copy
over a running executable; macOS can terminate a replaced code image. Preserve
old takes and reject failed/cropped/navigation-mismatched ones explicitly.

The 5 December review packet is private source material for Framewright's review,
not a public release or physical acceptance. No account, premium subscription,
real microphone or hardware flash is exercised. Captured PNG timestamps define
real time; a 30 fps editing file may repeat lower-rate captured frames. Native
raster dimensions and actual sample rate must both be reported.

The selected image donor is [PyFatFS 1.1.0](https://github.com/nathanhi/pyfatfs),
MIT, installed only into the explicit local helper directory with pinned
requirements. It writes 512-byte-sector FAT16 and verifies copied file contents.
The SDK image-writer probes were rejected: its default 4096-byte sectors and
multi-sector cluster limitations did not reproduce the required medium correctly.
They are not the current preparation path. The installed SDK was never patched.

For an explicitly requested native window recording, launch a separate local app
with `ABVX_CAPTURE_ROOT` pointing to a **new** directory and, if necessary,
`ABVX_COMPANION_PORT` to a free localhost port. Its 12-second WebKit snapshot take
refreshes status, opens Additional actions and returns to the top. It captures
only that app's own live UI; it records no desktop, other windows or microphone.
Snapshots retain timestamps and actual native pixel dimensions. Normal launches
have no automated capture/actions and keep the standard window size/port.

Review recording also caught two guest-side issues: ASCII Reader/Notes lines did
not position the cursor before printing, and repeated PLAUD publication relied on
replacement rename unsupported by FAT. The cursor is now set for each smart text
line. PLAUD uses the shared staged `.BAK` publication helper, with matching-backup
retry recovery. Host tests and both build variants are separate from physical
acceptance; final Reader material must use the corrected build.
