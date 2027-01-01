# ABVx Smoke Test

Use this checklist after flashing a release checkpoint.

Record release-gate results in `HARDWARE_ACCEPTANCE.md`; this file defines the
test procedure rather than serving as a second evidence ledger.

## RC9 timer and monitor

1. Launcher → Q → Up → Enter. Check version and RAM. Refresh SD with Enter.
   Go returns to SYSTEM. Up selects SLEEP. Check all presets and Enter cancellation.
2. Select 1, Go, play a track longer than a minute and leave the display asleep.
   Expect silence after one minute from arming. Wake to the list without autoplay.
3. Repeat with an English book and V. Check that speech stops and the page survives
   reopening. Include a 16 KiB book and a full novel. Repeat with an English note.
4. Cycle T, cancel, check normal playback beyond a minute and confirm reboot clears
   a running timer. Repeat a 15-minute run. Check saved brightness and volume.

## Boot and Navigation

1. Boot shows the ABVx splash.
2. Launcher opens with large menu text.
3. Up/Down moves selection.
4. OK opens the selected module.
5. GO returns to launcher.

## Flashlight (RC8)

With background music still running after Journey, press F from Launcher.
Check that playback stops and the light stays active past the previous track end.

1. From Launcher press **F**. Check full white at maximum backlight with no overlay.
2. Wait past the configured display timeout. Confirm the light remains steady.
3. Press **2** for blinking white and **3** for blinking red. Check 500 ms
   on, 500 ms off. Use **1** to return to steady white. Check **Left/Right**
   cycle both ways. During a dark phase press **Go** and check that the same
   launcher row and previous brightness return.
4. Open **FLASHLIGHT** with **Enter**, verify steady white, then exit with **Enter** or **F**.
   Confirm normal display sleep resumes. Verify that **F** still types in Notes.

## Listen / Music

1. Open `LISTEN`.
2. MP3 list appears quickly.
3. OK plays a track with waveform.
4. Up/Down changes volume.
5. Left/Right changes track.
6. `1` or `S` toggles shuffle.
7. In shuffle mode, play/skip through the full library and confirm no track repeats before the cycle completes.
8. Cyrillic and Hebrew physical filenames open and play directly; `prepare_music.py` remains an optional ASCII-normalization tool.
9. macOS `._*.MP3` sidecars and their 4 KB FAT aliases do not appear in the Music list.
10. Cyrillic/Hebrew titles render as glyphs rather than squares in Music List, Track Info, and Listening; long titles marquee without broken UTF-8 characters.
11. A malformed FAT name shows `Unsupported filename`; Music remains responsive and shuffle continues with the next playable track.
12. In Music List, Up on the first track wraps to the last track and Down wraps back to the first.
13. In Launcher, Up on the first app wraps to the last app and Down wraps back to the first.
14. Optional (deferred). With Journey active, press `J` from Music List, Track Info, or Listening; Journey reopens without stopping playback.
15. Optional (deferred). Let the current track finish while Journey is visible; the next track starts without switching the screen back to Music.
16. `2` or `I` opens `TRACK INFO`.
17. `2` or `P` inside Track Info runs the safe probe.

## Read / Write / Voice

1. `READ` opens small and large TXT books.
2. Line/page navigation works.
3. Speed mode opens with `1`.
   On an SD with BOOKS.IDX, check title and author for English/French and
   Cyrillic metadata, selected long text scrolls from its beginning, other rows
   stay still, and the chosen book/bookmark still opens. With a missing or bad
   index, the filename remains usable.
   Start speed reading with OK and wait longer than the configured screen
   timeout: the display stays on and words advance. Pause with OK and verify
   normal timeout resumes; repeat after reaching end or leaving speed reading.
4. `WRITE` creates, wraps, saves, reopens, edits, and deletes LAT notes.
5. Cyrillic notes open view-only.
6. `VOICE` records about 20 seconds, saves, plays, and deletes.
7. After Voice save/play, `READ`, `WRITE`, and `LISTEN` still show their SD files.

## Inbox / Persistence

1. Open a book, play a track, save a note, and save a Voice recording.
2. Return to launcher, then open `INBOX`.
3. Timeline shows `READ`, `LISTEN`, `NOTE`, and `VOICE` events.
4. Reboot and reopen `INBOX`; events remain visible.
5. `1` refreshes the internal journal without changing SD availability.

## GNSS / Journey (optional, deferred)

1. Open `JOURNEY` and inspect `UART B/L`, `NMEA`, `BAD`, and `SAT`. If `UART B` remains zero after 30 seconds, stop: power off and reseat the Cap before any outdoor fix test.
2. If UART bytes and checksum-valid NMEA counts increase, move outdoors; GNSS Lab should move from `NO FIX` to `FIX` and show coordinates, speed, altitude, and satellites.
3. Press OK to start; confirm `/sdcard/journeys/J0001/TRACK.CSV` is created with the CSV header and a first valid point.
4. Leave the device on the Journey or Running screen for at least 30 seconds; confirm a later row is appended, not more than once per 30 seconds.
5. While Journey is active, GO/BACK keeps the session screen open and shows `STOP FIRST`.
6. Press `M`, start Music, then press `J`; confirm playback continues, automatic track changes remain on Journey, and point count increases across a logging interval.
7. Open Reader or Recorder while the session is active; confirm no Journey row is written until returning to an allowed Journey, Launcher, Dashboard, or Music screen.
8. Return to Journey and press OK STOP; confirm the track file closes and no further rows are appended.

## Running Mode (optional, deferred)

1. Start a Journey and press Right (`/`) to open `RUNNING`.
2. Confirm large distance, pace, and elapsed-time fields refresh while the session is active.
3. Press `M` to open Music without ending the Journey; GO/BACK from Running returns to Journey; OK STOP ends the session.

## Utilities

1. `TIME` stopwatch, timer preset, and alarm work.
2. `FILES` shows `TRANSFER`, known files open, unsupported files show `FILE INFO`.
3. `ROUTINES` toggles items, `1` advances day, stats/manage work.
4. `SETTINGS` shows SD/BAT, About, and SD reprobe.
5. `D` or `0` opens Dashboard; OK resumes, `1/2/3` shortcuts work.

## Battery / Charging

1. With USB disconnected for 30-60 seconds, record the displayed battery percentage.
2. Connect USB with the top power switch `ON`; do not interpret an immediate voltage rise as a measured state of charge.
3. Cardputer ADV cannot expose reliable charging status or battery current. Treat any `+`/animation as inferred only.
4. After a charging interval, disconnect USB for 30-60 seconds and confirm the settled percentage increased.
5. Repeat once without Music and Cap, then with each enabled separately, to identify a load that exceeds available charging headroom.

## Transfer

1. `TRANSFER` starts AP.
2. Check that the network matches the displayed `ABVX-Cardputer-XXXX` name
   (legacy rc6 uses `ABVX-Cardputer`). The 12-character password should be
   visible in three groups. Check OK toggles Cast without restarting the AP.
3. Join with the generated password displayed on Cardputer. Confirm it changes
   after stopping and starting Transfer again.
4. `http://192.168.4.1/api/ping` returns `OK PING`.
5. `/api/list?path=/music` lists files.
6. `/api/download?path=/notes/NOTE0001.TXT` downloads when the file exists.
7. Connections v3: upload TXT, 500-900 KB book, 5-10 MB MP3, then interrupt one upload; verify AP and SD remain available after every case.
8. Time sync: run `python3 tools/cardputer_time_sync.py sync`, confirm `OK TIME APPLIED`, then compare Time with the Mac clock.

## 0.3.0-rc1 acceptance (new checks; not yet hardware-proven)

1. Preserve a private flash backup before migration. Boot the candidate and check About.
2. Capture three Voice notes; open Transfer, join its displayed password from Mac,
   offload without mounted SD. Compare device inventory/hash with local backups.
   Repeat: copied=0. Do not delete the originals during acceptance.
3. Run optional local ASR; assess actual 4 kHz notes in RU/UK/EN and noise. A failed
   or empty transcription must leave WAV and allow retry. Record model/runtime/timing.
4. On disposable test media, interrupt a sync after additions but before index
   publication; previous indexed tracks must remain readable. Retry, check hashes,
   index references and absence of superseded visible tracks. Test full card too.
5. On disposable backed-up internal data, exercise power loss around Inbox
   publication. Recover committed log from BAK; never auto-format non-empty SPIFFS.

Stable publication and M5Burner require the core checks above.

### Deferred GPS tests outside release gates

1. GNSS: UART bytes -> valid NMEA -> outdoor fix. Disconnect GNSS after fix: no
   new stale-coordinate rows. Reconnect; resume fresh rows without bridging gap.
2. Walk/run 20-30 minutes with Music; M/J transitions, auto next track, STOP, CSV
   close, SD access. Record point count and distance against a known route.

# Games smoke check

1. Open `GAMES` from the Launcher and enter `TETRIS`.
2. Confirm left/right movement, up rotation, down acceleration and Enter drop.
3. Confirm completed rows disappear and the score/line counter changes.
4. Press Go/Back and confirm return to `GAMES`, then Go/Back again to Launcher.
5. Open Music and Reader after leaving Tetris; confirm no audio or SD
   behavior changed. Tetris must not write to SD.

# Games: Klondike and DOOM LITE

1. From `GAMES`, enter `KLONDIKE`; use left/right to move across the top row
   and up/down to reach the tableau. Enter selects and moves a legal card or
   open sequence; Go returns to `GAMES`.
2. Enter `DOOM LITE`; confirm the scene renders without SD, move with up/down,
   turn with left/right, fire with Enter, and leave with Go.
3. Reopen Music and Reader after both games. Confirm no reboot, audio stop,
   Reader error or unexpected SD write occurred.

## rc3 Games acceptance

Record release-gate results in `HARDWARE_ACCEPTANCE.md`, with the exact commit.

1. Open Games; start Tetris; turn clockwise. Hold each arrow, rotate near walls,
   hard-drop, clear a line, pause/resume, restart and leave via Go and Escape.
   Confirm a full 10x20 field, no clipped NEXT/footer, and restored landscape.
2. Klondike: draw/recycle the stock, cancel a selection, move a legal run, reject
   same-colour or wrong-rank placement, build a foundation, scroll a tall column
   and reveal a hidden card. R must deal again; Go must return to Games.
3. Doom Lite: move without crossing walls, fire away from enemies without earning
   kills, hit a target twice, confirm wall occlusion and nearby enemy damage,
   kill three targets and reach the marked exit. Restart and leave.
4. Reopen each game, return to Launcher, then open Music and Reader. Check theme,
   screen dimensions, SD availability and audio after orientation changes.
5. Film only passing paths for DEMO_PLAN.md. Host render fixtures are not physical
   display/input acceptance. GPS is paused and is not part of this Games check.

## Unreleased PLAUD mode

Record results in HARDWARE_ACCEPTANCE.md after the owner flashes the build.

1. Launcher PLAUD opens; ENTER starts a note session, not the physical recorder.
2. Type a note and ENTER; empty ENTER adds a relative marker. GO includes the
   current draft, ends the session and then returns on the next GO after save.
3. With SD, inspect notes/Pxxxxxx.TXT: closed state, retained notes/offsets and
   no overwriting of other files. Import it into Companion and repeat without duplicates.
4. Without SD, verify RAM ONLY/UNSAVED, retry behavior and explicit discard.
5. Music/Reader/Games remain accessible. Check interruption/power loss separately;
   an open saved session must never be reported as a successfully closed session.

## rc6 VIDEO

Use synthetic clips. Test one normal startup, Enter skip and Go skip.
Open VIDEO, enter a playlist, play, pause, resume, toggle D and exit via Go.
Record the displayed counters, audio gaps and SD behavior after returning
to Music and Reader. See [diagnostic definitions](VIDEO.md).

## rc5 storage and emulator regression

1. Use a disposable card. Edit a 512-byte ASCII line, then verify a 513-byte
   note and a PLAUD session cannot be overwritten. Pull two different same-name
   files and check both backups.
2. Repeat a mirror sync. Expect zero unchanged payload copies. Check P/N across
   entries 256/257 with music stopped. Open an indexed book, move down, exit,
   change its storage name and matching index name while preserving its digest,
   then reopen and verify the mark.
3. Start the [media emulator](EMULATOR_MEDIA.md) with a synthetic virtual SD
   containing a book and a fresh launcher at index zero. With the bridge running:
   `python3 tools/emulator/smoke.py build/emulator-media 17865`. The probe checks
   the guest binary hash, input events, frame advancement and Reader speed round trip.
   It does not exercise a physical SD or validate the displayed words.

## RC7 network checks

1. On a physical ADV, stop HOME. Choose Transfer → Enter. Join the shown
   temporary network from a Mac and keep that connection for 30 seconds
   without relying on internet access. Select DIRECT → Preview. Check
   identity, status and inventory. Exit with GO and restore the Mac network.
2. On OTA1 check HOME, reconnect without PIN, repeat after a DHCP change
   and verify revocation with H → P on a test profile. Check fallback when
   discovery is blocked. Do not publish IDs, network names or credentials.
3. On a backed-up OTA1 ADV follow [the trial boot procedure](WIRELESS_ADV.md).
   Record the running build separately from the staging receipt. Never use
   a factory USB package to switch slots.

## Companion Wi-Fi data checks

1. Use a backed-up card with a known note and a synthetic WAV in internal Voice.
   Join Transfer and check Preview for the correct device, note and WAV.
2. Add a unique 5 KiB TXT to Notes Export. Confirm the plan, sync both ways,
   verify exact bytes and clock, then repeat. No new files should be offered.
3. Change the local TXT under the same name. The device copy must remain intact.
4. Interrupt a fresh staged upload. Reconnect after session cleanup, preview and
   retry. Verify that only complete files are visible and older notes survive.
5. On updated firmware check SD free space and reject a wrong SHA-256 before
   rename. On legacy firmware expect unknown space and read-back verification.

## RC7 wireless books

On a test SD, use two identical copies of a TXT and an EPUB. Preview Books,
select only one title and check its author, Reader, V and speed mode. Compare
time for a fresh 392,735-byte transfer. A second preview should skip identical
content. Interrupt before catalog publication and verify that another preview
offers Title only. Check an existing bookmark and unrelated files. Repeat on
HOME and DIRECT. Record hardware outcomes separately.

## Wireless music

1. On a backed-up test SD, check HOME first, then DIRECT. Use a short playable
   MP3, a byte-identical copy, a different track and an unrelated existing file.
2. Check Music → Preview, send one track and record wall time, KiB/s, verification
   time, clock and free/largest/minimum heap in Log. Play it on ADV.
3. Repeat Preview, rename the source, apply Title only and check the new title.
   Confirm no extra MP3, no change to unrelated files and no loss of bookmarks.
4. Interrupt a payload and later a catalog transfer. Reopen Transfer and retry.
   Confirm recovery, slow clock restoration and music playback after each run.
5. Repeat three sessions with the same card. Check for falling free heap,
   stalled controls, resets or digest mismatches. Stop on any write error.

## Music memory after Transfer

1. From HOME, run Preview and leave with Go. Without resetting, play the
   transferred track and one older track. Check audio through the end.
2. Stop Music and reopen HOME without resetting. Verify paired Preview still
   works. Repeat both directions three times, then try DIRECT and scan-only exit.
3. Record any LOW MEMORY message including total free bytes and largest block.
   Test a real decode failure separately. Reboot-only success fails this check.

## Resumable media

1. On a backed-up test SD, send a synthetic MP3 above 5 MB and a long TXT.
   Compare RC8 and development builds with the same files, card and network.
   Record total time, payload rate, verification time and minimum free heap.
2. Disconnect Wi-Fi mid-file. Reconnect to the same ADV, reopen Transfer or
   wait 45 seconds, then Preview and Sync selected. Check the nonzero offset
   in Log, full file hash, a single catalog entry and playback or reading.
3. Repeat with a changed first byte, a different device, low space and an
   interrupted catalog. Reject stale plans. Verify unrelated items and bookmarks.
4. Repeat on HOME and DIRECT. Check the SD clock and Music after leaving
   Transfer. With RC8 on either side expect the original restart behavior.

## Display readability

Use the Music track rows as the baseline for primary labels, editable values,
selection text and errors on the 240 × 135 display. Use 2× text or larger.
Reserve 1× text for secondary hints and diagnostics. Check on the physical
screen at normal reading distance.

- Open Video and Gallery with at least three entries. Check the full-width
  selection, folder marker and three large rows. Wait on a long name.
  Only the selected row should scroll. Moving restarts the delay.
- Open a photo. Verify that no list refresh interrupts zoom or panning.
- Check Dashboard, track info and file info for clipping and overlap.
  In Launcher, press Q twice to open and close Quick Settings.

- Review the Time modes, Inbox details, routine totals, deletion prompts,
  Transfer confirmations, PLAUD status, Games menus and Journey status.
  In Pocket AI, scroll a long reply with Fn + Up / Down and check that
  typing punctuation still works. Check the last characters of a long
  PLAUD note as it is entered.

### Repeatable display walkthrough

Start a fresh local emulator with the OTA1 media profile (wireless and
Pocket AI enabled), a disposable synthetic SD, no boot video and the
launcher at its first item. Supply the matching build directory, local
bridge port and a new output directory. For example, run
`python3 tools/emulator/display_smoke.py build/media 17894 build/display-check`.

The script checks the firmware hash, key events, navigation and PNG dimensions.
It opens 17 launcher apps, skips Journey and captures System Monitor before
and after refresh, the 15-minute preset, one-minute test and cancellation.
Run the separate playback checks above to verify actual expiry.
Inspect the PNGs for clipping, contrast and content. This does not test the
physical display, radio, speaker or GNSS. Keep captures local.

## Quick Settings

1. In Launcher press Q. Adjust brightness with Left / Right. Verify 10%
   and 100% limits. Select a midrange value and check wake after sleep.
2. Select Volume. Check Off and Low with a short local track, then return
   to the desired level. A manual volume change clears the power-saving preset.
3. Choose Light and press Enter. Check steady white and both blink modes.
   Go should restore the selected brightness. Reboot with a writable microSD
   and check both saved settings.
4. Choose Wi-Fi and press Enter. Verify Transfer opens without starting
   a network. Continue with the wireless media check below.

## Wireless video and Gallery

The [single-clip HOME check](HARDWARE_ACCEPTANCE.md#home-video-and-gallery--2027-01-01) passed. For the extended test use the same development pair and synthetic
fixtures on a test card. Repeat on HOME and DIRECT.

1. Prepare two short clips with sound, a second playlist, and a photo album
   containing landscape, square and EXIF-rotated portrait images. Refresh Virtual SD.
2. Preview Video. Select both clips and interrupt Wi-Fi during the second.
   Confirm the old playlist remains playable. Reconnect and repeat the same
   selection. Check the resume offset, throughput and verification time in Log.
3. Play both clips with sound and exit with Go. Move a clip in Lists, refresh
   Virtual SD and sync again. Verify reuse without another payload, playlist
   order, unchanged startup video and unrelated entries.
4. Send Gallery. Check portrait orientation, fit, 2×, 4×, pan and Go.
   Repeat Preview and Sync to check reuse. Confirm a prepared clip over
   32 MiB is skipped. Open Music without rebooting and check playback.
