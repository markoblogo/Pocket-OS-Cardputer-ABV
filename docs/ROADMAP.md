# Pocket OS roadmap

[RC7](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV/releases/tag/v0.3.0-rc7)
adds [selective wireless books](RELEASE_0.3.0-rc7.md), English speech and optional OTA1 builds. See [project status](PROJECT_STATUS.md) for what ships and
[hardware acceptance](HARDWARE_ACCEPTANCE.md) for remaining device checks.
The owner confirmed larger network names and PIN-free HOME reconnection.
**Next on hardware** — [verify DIRECT offline](WIRELESS_ADV.md), then
check HOME after an IP change, pairing revocation and manual fallback.

## 1. One Mac application · in progress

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
- Bring repeatable input, screenshot and recording scenarios into Companion
  for regression checks and Framewright. Keep raw capture separate from edits.

Exit criteria for the first slice: launch from Applications without a terminal,
reach Launcher, navigate by keyboard or mouse, reset the virtual device, stop
and relaunch it, and quit without leaving owned processes behind.

## 2. Pocket AI and Pocket Voice · hardware checks

- The owner received a [USTM-1](USTM_POC.md) reply on ADV. Check repeated
  turns and the saved Tab setting. Larger input and speech were confirmed on ADV.
- V worked in English notes and books. Check word timing, page turns and return
  to music. Compare intelligibility with [Small-TTS](SMALL_TTS_DONOR.md).

## 3. Wireless sync and firmware · hardware checks

- Verify HOME keeps Mac internet access and DIRECT works offline.
  Check pairing, TXT, Voice, clock, disconnects and retries in both modes.
- Test the [OTA1 procedure](WIRELESS_ADV.md) including Voice backup,
  digest matching, cancellation, confirmation and rollback on ADV.
- Retest wireless Books on ADV. Compare upload time, verify a title-only repair,
  retry after interruption and confirm saved reading positions. Then evaluate
  individual tracks and video clips. Keep the SD reader
  for large libraries. [Off-Grid OS](OFFGRID_DONOR.md) remains a reference.

## Continuing release checks

A stable release still needs the checks in [the hardware log](HARDWARE_ACCEPTANCE.md).
Exercise Reader, backup and recovery, transfer interruptions, endurance and
power on a real ADV. Track host tests, emulator checks and hardware results
separately. Keep storage mutations on the main loop, protect the firmware
size budget and extract modules when changing behavior. Define a retention
policy before pruning any backups.

## Later

- **Radio Lab** · Revisit [NoModem](NOMODEM_DONOR.md) once Transfer Wi-Fi
  passes connection, reconnect and retry checks on the physical ADV. First
  evaluate receive-only LTE scanning with the built-in antenna in a separate
  experimental build.
- Longer SD voice recording and a shared timeline for Cardputer markers and
  manually imported PLAUD transcripts. Validate local transcription separately.
- Prepared offline Browser, Reader and Notes polish. Consider optional
  Mac-side routing only after the core transfers are reliable.
- Demo capture, M5Burner packaging and visual polish. Keep on-device model
  research and art experiments optional.

## Someday · no committed milestone

GPS and Journey are outside the active plan. The tested CAP expander responded
at 0x43 but GNSS sent no UART bytes. Keep existing code available. Revisit only
if new hardware evidence warrants it, starting with raw NMEA. GPS is not a
dependency of Companion, wireless sync or the stable core release. Meshtastic
is not planned.
