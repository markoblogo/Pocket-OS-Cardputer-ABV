# VIDEO pilot · Cardputer ADV

Included in 0.3.0-rc6. Existing PAV1 media remains compatible.
See [device evidence](HARDWARE_ACCEPTANCE.md) for the pilot retest and its limits.

## Mac preparation

Use a current checkout with Python 3 and FFmpeg including ffprobe. Place trusted
MP4, MOV, M4V, AVI, MKV or WebM files in
`~/Downloads/Cardputer Local/Video Source`. Name the optional startup clip
`BOOT.mp4` (maximum 10 seconds). Up to 64 other clips, each up to 60 minutes,
are listed under VIDEO. Conversion uses the first video and optional first audio
stream. Silent sources remain silent. DRM, subtitles and multiple audio tracks
are outside this pilot.

Open **Lists** (rc6 **Manage playlists on this Mac**) even without a card. Type a name and
choose **Create folder**. Select a source folder, check one or more files,
choose the destination and click **Move files**. The move changes the actual
Mac files. Existing targets are never overwritten. BOOT stays in the root.
Use **Refresh** after adding files in Finder.

Up to 32 single-level folders are supported, including empty playlists.
The 64-clip limit is shared across the library. Names appear in transliterated
ASCII on the ADV. The SD stores folders in its playlist index, with a shared
pool of video files. Moving a clip between playlists requires a new index
but no additional SD copy of unchanged video bytes. The Mac still encodes
the input before checking for identical bytes.

Use **Video → ⇄ SD** (rc6 **Convert and sync videos**) in Companion with the backed-up card inserted in
the Mac reader. Wait for DONE before ejecting. This is separate from MP3 sync.
Alternatively use `python3 tools/prepare_video.py --sd /Volumes/YOUR_CARD`.
Every sync converts locally, skips copying identical encoded payloads, and
publishes the new playlist after verifying copies. Keep Mac scratch space for
the prepared set plus conversion intermediates. Removed clips leave unlisted
payloads on the card. To disable startup, remove BOOT from the source and sync
with at least one regular video. Empty sync is refused. Old INDEX.BAK is for
manual recovery. The pilot has no automatic cleanup.

## Playback

After the logo the startup clip plays once. Enter or Go skips it. Missing
startup media falls through to the launcher. From the first launcher row press
Up once for VIDEO. Enter opens the list, Up/Down selects, Enter opens a [+] folder or plays or
pauses/resumes. Go or Back steps out of the clip, then the folder, then VIDEO.
Stop music and Journey before watching. No seeking in this version.

## Emulator

Follow [the existing media setup](EMULATOR_MEDIA.md), including the media build
and PyFatFS runtime. Prepare a new virtual card and pass both paths to run.py:

```sh
python3 tools/emulator/prepare_media.py --video-only --output build/video-board --size-mib 64
python3 tools/emulator/run.py --build build/emulator-media \
  --qemu /path/to/updated-local-qemu --rom-dir /path/to/roms \
  --sd-image build/video-board/sd.img --media-root build/video-board/sd
```

Use --video instead of --video-only to include music and books. Choose a larger
image for larger libraries. The 3D viewer plays host audio in 15-second chunks.
Click inside the browser before resetting the virtual board for boot audio.
Browser autoplay limits and chunk boundaries can interrupt sound. Screen-only
mode is silent. Never flash the emulator-media binary.

## Format and checks

`video/INDEX.TXT` rows contain B (boot), F (folder) or V (library), eight uppercase hex
digits and a short ASCII title separated by pipes. Each F row starts a new group. Earlier clips are at the root. Each clip ID selects an 8.3
file named ID.PAV. IDs use a prefix of SHA-256, with full digest checks before
reuse. PAV1 has a four-byte ASCII magic and a little-endian uint32 frame count.
Each frame has a uint32 JPEG length, 2,000 mono signed 16-bit little-endian
samples at 24 kHz, then a baseline JPEG (maximum 16 KiB). Video is letterboxed
to 240 × 135 at 12 fps. The player reads one packet at a time.

The virtual ADV played the four-second intro, skipped it with Enter and Go on
separate boots, and returned to the list after frame 648 of a 54-second clip.
Check cold start, skip, pause, final audio, lip sync, speaker/headphones,
SD access after playback and boot without a card on the real ADV before release.

## Playback diagnostics · PAV1 performance pilot

Existing PAV1 clips and playlists work without re-encoding. Physical playback
keeps the normal SD mount at 400 kHz. After reading the clip header it tests
two direct reads of the same two sectors against a baseline. It tries 10 MHz,
then 5 MHz, then the original clock. A packet read failure retries the same
offset at a lower rate. A playback exit restores the original rate. Transfer
must be stopped before entering VIDEO. The probe does not test write stability.

Two JPEG slots and three PCM slots reserve 44,768 bytes of media buffers.
The first two packets are read before sound starts. The mixer can hold two
blocks of 2,000 samples at 24 kHz (about 167 ms). The picture follows the
oldest pending audio block. Late pictures can be skipped. Pause lets queued
samples drain before stopping. Timing tracks the mixer queue, not the analog
output. If sustained SD throughput is insufficient, audio can still break up.

Press **D** during playback to toggle the top two lines. Capture the values
after 30 seconds and again during a glitch.

- **fps** counts displayed video frames over the last update interval. Target 12.
- **Q** shows submitted PCM queue depth at draw time (maximum 2).
- **GAP** counts unexpected empty queue observations. **DROP** counts skipped
  frames. Both should stay at zero. GAP is a risk indicator, not an I2S measurement.
- **kHz** reports the active SPI clock. **F** counts fallback attempts.
- **kB/s** measures payload bytes divided by time spent in successful packet
  reads, including buffered reads. **R** and **J** are peak packet-read and
  JPEG draw times in milliseconds since opening this clip. A frame lasts 83 ms.
- **SIM** means virtual SD and host audio. Q, GAP and DROP do not measure real
  speaker behavior in this build.

For repeatable device checks, play the same short and long clips,
pause, resume, return with Go, then open Music and Reader. Report the two
lines and any audible gaps. A smooth emulator run does not close this check.
