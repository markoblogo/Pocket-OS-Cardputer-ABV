# Companion desktop: connection-first UI

The default screen contains connection guidance, Music, Video, Books and Voice.
Firmware, note backup and time sync are under Additional actions. Experimental
AI and regex diagnostics are no longer exposed on the everyday screen. Existing
backend operations and confirmation handlers are retained, not reimplemented.

## Install on this Mac

Run `zsh tools/install_companion_app.zsh` once. It installs
`/Applications/ABVx Companion.app`. Open that app from Applications thereafter;
no Terminal or browser tab is needed. The native window hosts the local UI and
starts its private Python service on localhost port 18765. It refuses a normal
quit while a background job is running or its state cannot be determined.
The local installer compiles Swift and requires Apple's command-line tools
(`xcrun` and `swiftc`) as well as Python 3.

The installer bundles the Python source and UI, but records the current Python
interpreter and repository path. This is a local installation, not a portable,
notarized distribution. Moving/removing Python requires reinstalling. Firmware
build and flash still require the checkout and ESP-IDF. The installer refuses
to overwrite an existing app; move the old app aside or supply another path.

Firmware actions use `~/esp/esp-idf-v5.4.4/export.sh`. If ESP-IDF 5.4.4 is
installed elsewhere, start Companion with `ABVX_IDF_EXPORT` set to that
installation's `export.sh` path.

The release's `ABVx-Companion-*-source.zip` contains these tools and the local
installer, not a preconfigured app or Python runtime. Extract the kit, run its
installer, and use a full firmware checkout for build/flash. To isolate backups
or tests, `ABVX_BACKUP_ROOT` can select another backup directory; the default
remains `~/ABVxCompanionBackup`.

## Video on rc6

Install FFmpeg with ffprobe separately. Use **Manage playlists on this Mac**
to organize `~/Downloads/Cardputer Local/Video Source` without a card.
Moves affect the source files. **Convert and sync videos** starts conversion
and transfer directly. Wait for completion before ejecting. See [VIDEO](VIDEO.md).
Different edits of a clip are distinct files. Keep only the versions you want
in Video Source.

## What connecting means

- USB: firmware connection. It does not expose the SD as a Mac disk.
- SD reader: video, music, books and notes. Detection refreshes in the UI.
- Transfer Wi-Fi: internal Voice export and device time. Open Transfer on the
  device, then join its network on the Mac. Legacy firmware may lack Voice API.
- Transcription: optional separate local model setup; installation of the app
  does not install model weights or claim successful live transcription.

Operations never start solely because a device is plugged in. Music and book
folder synchronization asks for confirmation. Voice originals are retained.
Wait for completion and eject SD in Finder before removing it.

## Manual acceptance

1. Launch from Applications, without a pre-existing browser session.
2. With USB only, explain that SD is absent and disable music/book transfer.
3. Attach a prepared SD: counters and import controls become available.
4. Test a temporary music/book fixture, then confirm index and payload results.
5. Without Transfer Wi-Fi, Voice must produce an error, never a success claim.
6. During a running job, quitting must not interrupt file writes.
7. Reopen after a clean quit and confirm the server starts again.

Logs: `~/Library/Application Support/ABVx Companion/desktop.log`.

## Compact terminal presentation

The desktop screen now uses a compact monospaced, high-contrast palette, square
borders and ASCII-style section markers. Disabled controls remain readable;
error toasts have explicit foreground/background colors. Initial SD state is
unknown until a status response arrives, rather than inferred from CSS classes.
Voice request acknowledgement is not described as completed offload. Wi-Fi
errors provide connection guidance while preserving the detailed operation log.
These changes do not establish a working device connection or install AI models.

## PLAUD Link

**Additional actions → PLAUD Link / 3D Studio** opens `/studio/` in the same
Companion service. The option is disabled by default. Choose Cardputer, PLAUD or
the joint scene; create a local session and explicitly enable capture/import.

Generated 3D assets require the full checkout and an existing Blender installation.
The small source kit includes the UI, microphone-helper source, branding notice
and [PLAUD guide](PLAUD_LINK.md); it does not contain generated models or QEMU/ROM.

Manual transcript/summary and Cardputer session TXT import are implemented. The
read-only MCP transport is fixture-tested; live account mapping and real microphone
acceptance are pending. It does not remotely start the physical PLAUD. Physical
flashing and account activation require a separate owner command. The private
`cardputer-plaud-capture-20261205` handoff is authorized separately; see
[Framewright scope](FRAMEWRIGHT.md).

## English review interface

All application controls, statuses and native dialogs are English. Book, note and
transcript contents may retain Cyrillic. `ABVX_SD_ROOT` supports an explicitly
selected synthetic directory for native-app capture; it is not a connected-card
claim. See [local media and capture](EMULATOR_MEDIA.md).
