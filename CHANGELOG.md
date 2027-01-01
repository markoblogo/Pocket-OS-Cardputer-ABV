# Changelog

## Unreleased

## 0.3.0-rc9 · pre-release

- Add a session sleep timer for music and read-aloud and a live system monitor.
- Stream books over 1 KiB to avoid exhausting RAM on word and line vectors.

- Enlarge primary text in Time, Inbox, Routines, Voice, Files, Settings,
  Transfer, Journey, PLAUD and Games. Keep Pocket AI replies at 2× with
  Fn + Up / Down scrolling. Add a local emulator screenshot walkthrough.
- Match Video and Gallery titles to Music at 2× with three visible rows.
  Scroll the selected long name. Enlarge Dashboard, track and file details,
  and allow Q to close Quick Settings.

- Open Quick Settings with Q in Launcher for brightness, volume, battery,
  Transfer and Flashlight. Restore the selected brightness after sleep.

- Send selected prepared videos and photos from Virtual SD over Wi-Fi.
  Verify existing files, resume interrupted transfers and publish playlist
  or album changes after verification. Keep startup video on the card reader.

- Add Gallery to Launcher and Companion with SD and virtual albums, automatic
  portrait rotation, 2× and 4× zoom and arrow-key panning.

- Resume selected MP3s and converted books from a verified SD prefix on retry.
  Batch up to 32 KiB per request with a 4 KiB device buffer. RC8 peers keep
  the original transfer path.

## 0.3.0-rc8 · pre-release

- Release idle Wi-Fi driver memory on exit and drop stopped player buffers
  before Transfer. Adapt MP3 buffering to available memory and distinguish
  low memory from invalid audio.

- Select MP3s in Companion over HOME or DIRECT. Compare content, repair
  missing titles and keep existing tracks. Verify staged files before publication.
- Correct red and blue in the ADV emulator preview and capture tool.
- Reduce OTA image size, reuse upload memory and DIRECT connections, and log
  Music transfer speed, verification time and device memory.

- Press **F** in Launcher or open **FLASHLIGHT** for a full white screen
  at maximum brightness. **1 / 2 / 3** select steady white, blinking white
  or blinking red. **Left / Right** cycle modes. Press **F**, **Enter**
  or **Go** to restore the previous brightness and normal sleep timer.

## 0.3.0-rc7 - 2026-12-31

- Review selected books over Wi-Fi, match converted text by SHA-256 and
  update titles without sending matching books again. Keep the previous
  catalog across the FAT rename window.

- Compact Companion, reviewed TXT sync, Voice backup, local firmware pairs
  and an optional integrated emulator with virtual media.
- Offline English speech in Reader and Notes. The OTA1 profile adds
  remembered HOME, DIRECT, paired Wi-Fi updates and spoken USTM-1 replies.
- Separate factory USB packaging from OTA1 and emulator builds. Include
  firmware notices and guard the release layout before copying files.

## 0.3.0-rc6 - 2026-12-13

- Pilot VIDEO with skippable boot playback, single-level folder playlists,
  Companion preparation, virtual SD and optional 3D viewer audio. Add SD clock fallback,
  audio buffering, mixer-paced video and playback diagnostics on D.
- Include the video converter and playlist manager in Companion. Preserve
  existing PAV1 clips. Add virtual SD video preparation and host audio playback.
- Cover queue starvation, late frames, SD clock fallback and conflicting file names in tests.

## 0.3.0-rc5 - 2026-12-13

- Protect structured, long and changed notes from accidental overwrite. Stage note, Reader and routine replacements.
- Retain conflicting backup versions. Verify recovery hashes before republishing a missing SD index.
- Page through libraries with P/N. Store content IDs in prepared book indexes and migrate filename bookmarks.
- Separate local PLAUD drafts by session. Include English Companion controls and optional virtual media for emulator review.

- Add a separate PLAUD Launcher mode for session notes/markers, safe SD snapshots, explicit RAM-only fallback and Companion TXT import; no remote physical-recorder control.

- Prepare optional PLAUD Link: black Note Pro 3D functional simulation, independent/joint scenes, local sessions, idempotent capture and verified manual import/export.
- Add a consent-gated native Mac microphone helper, read-only MCP transport contract and source-labelled screencast capture. Physical PLAUD/account acceptance is deferred.
- Preserve the canonical ADV firmware viewer/input path and stop only owned virtual-board processes.

## 0.3.0-rc4 - 2026-12-04

- Reader uses BOOKS.IDX titles and authors with ASCII/transliterated display,
  scrolling the selected long title while preserving file names and bookmarks.
- Keep the display awake during active speed reading; normal timeout resumes on pause or exit.
- Write transliterated author names to new Companion book indexes.

- Add the experimental Mac arm64 live firmware emulator: corrected S3 SPI
  completion registers, SPI3/DMA display and the ADV keyboard controllers.
- Add official-geometry 3D ADV presentation, labelled/clickable keys, Go/virtual
  Reset, orientation presets and receipt-backed whole-device video capture.
- Separate the Mac output-route/cable indicator from unimplemented firmware audio.
- Update player documentation and CI to TONFELD; retain compatible v1 wire headers.
- Refresh current documentation, archive the superseded negative emulator probe,
  retain physical acceptance boundaries and package the optional emulator assets.

## 0.3.0-rc3 - 2026-10-22

- Move Games out of main.cpp; isolate display-independent rules and host rendering checks.
- Turn Tetris into a portrait 10px-cell game with seven-piece bags, wall kicks, next/ghost, pause and held-arrow repeat.
- Correct Klondike suit colours, add sequence moves and scrolling column focus, retain stock recycling and suit foundations.
- Replace Doom Lite's wall spawn, unconditional kill counter and timer damage with a colour raycaster, enemies, checked shots, ammo and an exit.
- Preserve the current rc2 dependency/security/YTMamp baseline; retain the 4 MiB app and 2 MiB Voice layout.
- Reconcile README, installation, hardware evidence, roadmap and source-kit packaging; keep GPS paused and hardware acceptance explicit.
- Report synchronous imports/note backup as busy so the Mac window cannot quit or start a competing job during transfer.


## 0.3.0-rc2 - 2026-09-14

- Fixed the Pocket OS to YTMamp cast integration to use API v1 JSON commands, version negotiation, and token-protected LAN requests.
- Added a pinned machine-readable YTMamp contract and cross-repository CI drift check.
- Documented opt-in setup and kept physical-device acceptance explicitly pending.
- Corrected Transfer, staged-upload, release-status, and hardware-acceptance documentation.
- Added the MIT project license, security policy, dependency provenance, and contributor context.
- Strengthened CI maintenance and release checks for the next candidate.
- Extracted Transfer password generation into a bounded, host-tested module.

## 0.3.0-rc1 - 2026-09-07

- Protect non-empty Voice storage from mount-error formatting; recover Inbox generations.
- Validate sources first; hash/verify SD additions, publish indexes last, retain hidden recovery payloads.
- Import through the Mac source library; serialize storage jobs across processes.
- Export internal Voice over Transfer, verify host backups, add optional local Parakeet transcription.
- Generate AP password on device; guard Companion Flash with fresh Voice offload.
- Reject stale/invalid GNSS fixes, sample Journey every five seconds and check close errors.
- Add host failure-path tests, CI, install guide, candidate release assets and workflow overview.
- Hardware/real-speech gates remain open; this is not a stable hardware-certified release.

- Added the dependency-free Mac Companion Core for direct-SD status/layout, validated MP3 import, UTF-8 book preparation, and clock sync.
- Added EPUB spine and FB2 section conversion with title/author/chapter extraction into Reader-compatible UTF-8 TXT; PDF remains out of scope.
- Defined the Mac Companion UI architecture: local-only service first, packaged macOS app later, with Device, Firmware, Books, Music, Files, and Time workflows.
- Added Mac Companion UI v0.1 with automatic SD/USB status, drag/drop content import, time sync, firmware build, guarded flash, progress, and a local activity log.
- Hardware-verified Connections time sync from macOS: queued Unix epoch plus UTC offset is applied by the firmware main loop while AP/HTTP stay active.
- Added Connections v3 staged upload with bounded chunks, main-loop SD ownership, temporary-file verification, abort, timeout, and CLI recovery.
- Added non-repeating Music shuffle cycles and FAT-safe library preparation for Cyrillic, Hebrew, and other Unicode filenames.
- Enabled heap-backed FATFS long filenames and separated Music display names from playback paths: Cyrillic/Hebrew names are shown in full while decoding uses stable FAT short aliases.
- Filtered 4 KB macOS AppleDouble MP3 sidecars exposed as non-hidden FAT aliases, preventing false `BAD MP3 / no mpeg sync` entries.
- Added Unicode-safe Music marquee plus compact Cyrillic and Hebrew title glyphs with basic Hebrew RTL run handling.
- Added per-track FAT alias-to-LFN fallback resolution, fixing Unicode files whose short alias is rejected by POSIX `stat`.
- Removed POSIX `stat` as a playback gate; Probe and Playback now open alias/LFN candidates directly and determine size from the opened stream.
- Replaced Music's POSIX `FILE*` input stream with direct FatFS `FIL` open/read/seek/size operations to support aliases rejected by the VFS adapter.
- Replaced the technical FatFS `FR_INVALID_NAME` error with the user-facing `Unsupported filename`; malformed directory entries are skipped without destabilizing playback.
- Music list navigation now wraps from the first track to the last with Up, and from the last to the first with Down.
- Launcher navigation now wraps between its first and last entries in both directions.

- Persistence: introduced a tested POSIX event-log module with bounded 64-event history and temp-file replacement.
- Inbox/Timeline: moved persistence from RAM-only state to internal SPIFFS; queued events are committed only from the main loop on Launcher/Inbox screens.
- Voice: records and plays from internal SPIFFS and queues Timeline events without touching SD after microphone capture.
- SD: removable storage remains dedicated to user media, books, and external notes; Inbox/Voice writes no longer share its lifecycle.

## v0.2.2-test - Pocket OS Polish Checkpoint

- Listen: MAX volume label, shuffle fallback key, resilient restart after Settings, and heap preflight that reuses existing audio buffers.
- SD: manual reprobe now clears stale card state; Read/Write lists use read-only FatFS fallback like Listen, avoiding false empty Books/Notes after VFS instability.
- SD: Voice list and Files browser now also use read-only FatFS fallback; Voice list no longer creates recording dirs while browsing.
- Voice/Files: Files, Notes, and Voice lists prefer FatFS directory reads; Voice saves WAV via FatFS write path instead of POSIX `fopen/fwrite`.
- Files/Voice: Files root is now a virtual known-folder menu; Voice saves to an existing recording folder or `/CARDPTR` without attempting unsafe directory creation.
- Voice: if recording folders are unavailable, WAV files can fall back to existing `/notes` so capture still works without unsafe mkdir.
- Listen: selected-track marquee, `2`/`I` track info screen, original upload title display, cached file size/status, safe `2`/`P` MP3 sync probe, and zero-byte filtering in the FatFS fallback.
- Time: timer presets for 1/5/10/20 minutes.
- Dashboard: current time, Resume, routines progress, SD status, direct Listen/Read/Write shortcuts, and battery/low-voltage diagnostics.
- Routines: streaming history persistence without the former 256-line truncation, 7D/30D/365D stats, current streaks, larger list text, rename, confirmed disable, keyboard fallbacks for manage/stats, and restore-all for disabled habits.
- Files/Transfer: `/sdcard/CARDPTR` is shown as `TRANSFER`, unsupported files use `FILE INFO`, and Connections states list/download/small-upload limits on device and web root.
- Dashboard: shows current Resume target plus last music, book, note, and recording context with clearer shortcut footer.
- Settings/About: compact SD/BAT/Transfer password status and clearer build/About screen.
- Inbox/Timeline: safe RAM-only session event viewer with detail screen and explicit `1 REFRESH`; SD persistence is disabled after hardware SD instability.

## v0.2.0 - Release Baseline

Hardware-tested baseline for ABVx Pocket OS on Cardputer ADV.

### Stable

- Large monochrome launcher with one-button shortcuts.
- Listen: MP3 playback from SD with waveform, shuffle, volume, and smoother buffered playback.
- Voice: 20-second RAM-first WAV voice notes with save, playback, and delete.
- Read: small and large TXT books, English/Russian display, speed mode, and persistent bookmarks.
- Write: plain LAT notes with create, open, edit, and delete. Cyrillic notes are view-only.
- Time: manual clock, stopwatch, timer, and alarm.
- Files: SD browser, file info, known file opening, and delete confirmation.
- Routines: daily checklist and 7D/30D stats.
- Settings: theme, sound, timeout, power preset, SD reprobe, and About.
- Transfer: Wi-Fi AP list/download/small-file diagnostics.

### Important Limits

- Large Wi-Fi upload remains disabled; use SD reader/hub for MP3 libraries.
- Transfer writes still prefer 8.3-safe names; Music reads now support UTF-8 long filenames.
- Voice recording is intentionally limited to 20 seconds.
- Agent, Browser, AI, Mac Companion, Bluetooth, GPS, and LoRa are not part of this baseline.

## Earlier

- Minimal ESP-IDF Cardputer ADV firmware split from the M5 UserDemo/Mooncake app framework.
- ABVx splash, Pocket OS launcher, Music MVP, Reader, Notes, Record, Time, Files, Habits, Settings, and Connections were built iteratively from hardware tests.
# Unreleased

- Added `GAMES` Launcher section with keyboard-first Tetris and Klondike.
- Added `DOOM LITE`, a self-contained raycast game imitation with no WAD or SD
  dependency; full doomgeneric remains outside the release path.
- Added Games smoke checks and documented the donor/memory boundary.
