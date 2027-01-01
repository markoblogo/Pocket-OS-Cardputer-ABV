# Pocket OS roadmap

[RC8](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/tag/v0.3.0-rc8)
adds [wireless music and Flashlight](RELEASE_0.3.0-rc8.md) to the book sync,
English speech and optional OTA1 builds introduced in RC7.
See [project status](PROJECT_STATUS.md) and [hardware acceptance](HARDWARE_ACCEPTANCE.md).

## [RC9](RELEASE_0.3.0-rc9.md) · wireless transfer

1. **RC9 — resume and throughput.** [Protocol and measurements](WIRELESS_ADV.md#resumable-media).
   The RC9 pair resumes selected MP3s and converted books after a fresh
   Preview and Sync. It groups eight writes per request. [HOME payload and resume](HARDWARE_ACCEPTANCE.md#home-resume-and-speed--2026-12-31)
   passed on ADV with a synthetic music payload. Finish the [interruption test](SMOKE_TEST.md#resumable-media)
   for DIRECT and converted books. Measure end-to-end time,
   verification time, bytes resent and minimum free heap on the same SD.
2. **RC9 — wireless video and playlists.** [Preview prepared
   clips](COMPANION_DESKTOP.md#wireless-video-and-gallery) from Virtual SD.
   [HOME resume, publication and playback with audio](HARDWARE_ACCEPTANCE.md#home-video-and-gallery--2027-01-01)
   passed after a controlled client interruption. Check folder moves on ADV,
   a network outage and DIRECT.
3. **Next — large video.** Measure real transfer and verification times at
   the 32 MiB boundary before extending it. Keep boot changes on the reader.
4. **Recovery.** Back up and restore settings, notes and Reader positions with
   conflict review. Preserve the card reader workflow for bulk libraries.

### Gallery · RC9

- HOME transfer, portrait rotation, square and landscape viewing, 2× and
  4× zoom and panning passed on ADV. Remaining [device checks](SMOKE_TEST.md#wireless-video-and-gallery)
  include phone rotation metadata, large albums, album moves and DIRECT.

## Everyday controls · proposed before stable

- **Readability** uses Music-sized primary labels. Run the
  [display walkthrough](SMOKE_TEST.md#display-readability) before OTA.
  Check contrast and long titles at normal reading distance on ADV.
- **RC9 — Sleep Timer** covers Music and English read-aloud.
  Set 15, 30, 45 or 60 minutes from Quick Settings, show remaining time and
  allow cancellation. On expiry stop playback without advancing to another
  track or losing the reading position. Repeat with a full 15-minute preset and a spoken note.
- **Quick Settings** passed brightness, volume and Flashlight restore checks
  on ADV. Check settings after reboot and wake, and opening Transfer from Q.
- **Now Playing** for background audio in Launcher, Reader and Notes. Define
  what happens when Voice, speech, Video, Transfer or Flashlight needs resources.
- **RC9 — System Monitor** shows memory, SD space, battery and firmware.
  Defer temperature until a reliable reading is available. Add a configurable **Pocket Dashboard** with recent items.

## RC8 · remaining hardware checks

1. **Memory and Wi-Fi.** [Audit and measurement procedure](WIRELESS_ADV.md#transfer-budget).
   RC8 packs the splash, reuses the upload buffer, limits redraws
   and reuses a single connection per media batch when the peer permits it.
2. **[Wireless Music](COMPANION_DESKTOP.md#wireless-music).** Selected MP3s,
   content matching and catalog repair are available in RC8. [Three HOME transfers and playback](HARDWARE_ACCEPTANCE.md) passed without reboot. Test files above 5 MB,
   SD speed fallback and DIRECT without a router.
   Repeat Preview, rename a source and interrupt a transfer. Verify playback,
   unrelated files, heap headroom and return to the slow SD clock.
3. **Flashlight.** Modes and Go passed on ADV. Check entry with background music, dark-phase exit, brightness restoration and sleep
   on hardware. Keep [Books and connection checks](SMOKE_TEST.md#rc7-wireless-books)
   in the same hardware pass. Check HOME after an IP change and pairing revocation.

## 0.3.0 stable · release criteria

Review memory, energy use and performance. Extract hardware-sensitive code from
`main.cpp` in small, tested modules. Complete the [hardware checklist](HARDWARE_ACCEPTANCE.md), interrupted-write and
OTA rollback tests. Recheck installation on a clean Mac, refresh documentation
and review M5Burner packaging separately. Keep the two firmware layouts distinct.

### Companion and emulator


- Start the virtual ADV from Companion, show live firmware pixels and keypresses
  inside the same window and return to the dashboard. Share the existing engine
  with PLAUD Studio. Never stop an externally owned board.
- Support a private local installation with the ADV model, a known firmware
  snapshot and a disposable virtual board. Keep the emulator usable without the
  project drive. Do not publish local engines, ROMs, SD images or personal media.
- Local [paired firmware workflow](COMPANION_DESKTOP.md#firmware-versions-private-media-profile)
  supports selection, emulated tests and confirmed app-only ADV updates.
  Physical USB update acceptance remains outstanding.
- Implemented locally — [virtual SD](EMULATOR_MEDIA.md) with music, books,
  video playlists and boot media. Future work includes selective sync for
  libraries above 1 GiB and opt-in persistence for virtual notes.
- A local display walkthrough captures launcher screens. Bring repeatable
  input, screenshot and recording scenarios into Companion
  for regression checks and Framewright. Keep raw capture separate from edits.

Exit criteria for the first slice: launch from Applications without a terminal,
reach Launcher, navigate by keyboard or mouse, reset the virtual device, stop
and relaunch it, and quit without leaving owned processes behind.

### Pocket AI and Pocket Voice checks

- The owner received a [USTM-1](USTM_POC.md) reply on ADV. Check repeated
  turns and the saved Tab setting. Larger input and speech were confirmed on ADV.
- V worked in English notes and books. Check word timing, page turns and return
  to music. Compare intelligibility with [Small-TTS](SMALL_TTS_DONOR.md).

### Wireless sync and firmware checks

- Verify HOME keeps Mac internet access and DIRECT works offline.
  Check pairing, TXT, Voice, clock, disconnects and retries in both modes.
- Test the [OTA1 procedure](WIRELESS_ADV.md) including Voice backup,
  digest matching, cancellation, confirmation and rollback on ADV.
- Retest wireless Books on ADV. Compare upload time, verify a title-only repair,
  retry after interruption and confirm saved reading positions. Keep the SD reader for large libraries.
  [Off-Grid OS](OFFGRID_DONOR.md) remains a reference.

## Continuing release checks

A stable release still needs the checks in [the hardware log](HARDWARE_ACCEPTANCE.md).
Exercise Reader, backup and recovery, transfer interruptions, endurance and
power on a real ADV. Track host tests, emulator checks and hardware results
separately. Keep storage mutations on the main loop, protect the firmware
size budget and extract modules when changing behavior. Define a retention
policy before pruning any backups.

## 0.4.0 · proposed reading and listening tools

- Pocket Voice for English practice. Validate synchronized word highlighting,
  sentence replay, speed controls, a vocabulary review list and a local English–Russian dictionary.
- Try screen-off audiobook playback with saved positions, RSS and podcasts prepared on the Mac.
  Compare Small-TTS with the existing offline voice before changing engines.

## 0.5.0 · proposed capture and Companion tools

- Explore a Pocket Agent routed through the Mac with explicit confirmation.
- Longer SD voice recording and a shared timeline for Cardputer markers and
  manually imported PLAUD transcripts. Validate local transcription separately.
- Repeatable demo capture and optional Companion automation.

## Research backlog

- **Radio Lab** · Revisit [NoModem](NOMODEM_DONOR.md) once Transfer Wi-Fi
  passes connection, reconnect and retry checks on the physical ADV. First
  evaluate receive-only LTE scanning with the built-in antenna in a separate
  experimental build.
- Prepared offline Browser, LoRa experiments and visual art remain optional.

## Someday · no committed milestone

GPS and Journey are outside the active plan. The tested CAP expander responded
at 0x43 but GNSS sent no UART bytes. Keep existing code available. Revisit only
if new hardware evidence warrants it, starting with raw NMEA. GPS is not a
dependency of Companion, wireless sync or the stable core release. Meshtastic
is not planned.
