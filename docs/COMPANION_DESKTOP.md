# Companion desktop: connection-first UI

The RC9 Mac window switches between **Companion**, **Emulator** and
**PLAUD Studio**. Companion shows connection status and four rows for Music,
Video, Books and Voice. Expand **Device** for firmware, note backup and clock
sync. Open **Lists** to organize local video.

**Emulator** opens a virtual ADV in this window. Use the Mac keyboard or
click the model. Stop the virtual board when finished. See the
[local snapshot instructions](EMULATOR.md#local-companion-snapshot) for
installation and limits. The published rc6 kit retains the older interface.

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

Companion looks for `~/esp/esp-idf-v5.4.*/export.sh`. Set `ABVX_IDF_EXPORT`
to select a particular installation. The local pair workflow was exercised
with ESP-IDF 5.4.2 and uses the esptool 4.x Python API.

The release's `ABVx-Companion-*-source.zip` contains these tools and the local
installer, not a preconfigured app or Python runtime. Extract the kit, run its
installer, and use a full firmware checkout for build/flash. To isolate backups
or tests, `ABVX_BACKUP_ROOT` can select another backup directory; the default
remains `~/ABVxCompanionBackup`.

## Transfer Wi-Fi (post-rc6)

For [HOME and wireless firmware updates](WIRELESS_ADV.md), press H in
Transfer and keep the Mac on its usual network. With discovery firmware,
compare the ID and enter the PIN once with Remember enabled. Later sessions
need only Preview on the saved ADV. The steps below cover DIRECT.

1. Open **Wi-Fi** in Companion before switching networks. On Cardputer,
   open **Transfer** and press **OK**. Join the exact network on the screen.
   Updated firmware uses `ABVX-Cardputer-XXXX` with a fresh suffix per start.
   Legacy rc6 uses `ABVX-Cardputer`. Type all 12 password characters in
   lowercase without spaces. Keep Transfer open.
2. Wait for **Transfer online**, then click **Preview**. Check the last six digits of
   the device ID and expand the file counts. Preview reads the note contents
   for comparison and checks the Voice inventory. It writes no files.
3. Select the operations you want and click **Sync selected**. Wait for
   completion, then preview again. Press Go to stop the AP when finished.

| Operation | Source and destination |
| --- | --- |
| Notes → Mac | SD `/notes` to `~/ABVxCompanionBackup/Notes/<device-id>` |
| Notes Export → ADV | `~/Downloads/Cardputer Local/Notes Export` to SD `/notes` |
| Voice → Mac | Verified internal WAV backup to `~/ABVxCompanionBackup/Voice/<device-id>` |
| Set device clock | Mac time and local UTC offset, confirmed by the device |

Use flat TXT files with 1–8 ASCII letters, digits, hyphens or underscores
before the extension, e.g. `IDEA.TXT`. Maximum 256 KiB per note, 512 files
and 16 MiB per direction. Empty outbound files are skipped. Existing content
is never deleted. Conflicting device names are skipped on upload. Changed
downloads keep the previous backup. Matching notes do not travel back.
Voice and clock can work without a card when the Voice inventory is available.

The preview expires after five minutes. A new review is required after
a changed plan or interrupted job. Completed files are skipped on retry.
In DIRECT, the AP password controls access. Discovery and remembered
pairing apply to HOME only. The Wi-Fi update action is separate from sync.
Use the card reader for bulk libraries and video. See [data safety](DATA_SAFETY.md).

## Wireless music

Requires RC8 or newer firmware advertising `music=1` and an updated Companion.
RC7 alone cannot accept these transfers.

1. Copy MP3s into `~/Downloads/Cardputer Local/Music Source` on the Mac.
   Leave the microSD in the ADV. Open Transfer and connect via HOME or DIRECT.
2. Choose **Wi-Fi → Music**. Search and check up to 48 tracks, each from
   8 KiB to 32 MiB. **Preview** reads only the selected source audio and asks
   the device for fingerprints of same-size candidates.
3. Review additions and **Title only** changes. Uncheck unwanted rows,
   choose **Sync selected** and keep Transfer open until the job finishes.
   Open Music on ADV after leaving Transfer. Check **Log** for upload KiB/s,
   verification time, SD clock and heap samples.
4. After interruption, wait for cleanup or reopen Transfer and preview again.
   A completed MP3 can be indexed without sending its audio twice. For a partial file, see [Resume](#resume-after-a-disconnect). Wi-Fi keeps unrelated tracks. Full SD mirror sync
   has different retirement rules.

## Wireless books

1. Place books in `~/Downloads/Cardputer Local/Books Source` (top level).
   EPUB, FB2, TXT, HTML and HTM use the same conversion as the SD reader.
   **+ Book** and **⇄ SD** are still card-reader controls.
2. Keep the SD in the ADV. Open Transfer and connect using HOME (OTA1)
   or DIRECT. On the Mac choose **Wi-Fi**, set the second menu to **Books**
   and click **Preview**. Earlier firmware without the books capability
   needs an update first. Use the correct layout for your ADV.
3. Check one or more titles and choose **Sync selected**. Wait for success
   before pressing Go. **Title only** sends catalog metadata for matching
   text. A match is SHA-256 of converted UTF-8 bytes. Identical local copies
   use the first sorted source. Changed text is a new book. Existing copies
   on the SD are never retired by Wi-Fi. A later SD mirror has its own rules.
4. If interrupted, reopen Transfer if necessary and preview again. Verified
   text files are reused even after an interrupted catalog update. See [Resume](#resume-after-a-disconnect) for partial files. Do not remove the SD during an active transfer.

Limits are 64 MiB per source, 32 MiB per converted file and 1 MiB for
BOOKS.IDX. Hidden files, links and README.txt are excluded or skipped.
Check skipped names and available space. Review expires after five minutes.
HOME reuses a pinned TLS connection during each batch where supported.
RC8 sends 4 KiB book chunks. Actual speed depends on the network.

### Resume after a disconnect

Use RC9 on both devices. RC8 restarts
partial files from zero. Keep the same card in the same ADV.

1. Reconnect HOME or DIRECT. If the previous upload is still open, reopen Transfer
   or wait 45 seconds after the last write.
2. Choose **Preview**, select the interrupted MP3 or book again and choose
   **Sync selected**. The log shows the verified byte offset when resuming.
3. Wait for verification and catalog read-back. If the beginning differs,
   the file starts over. A matching prefix can also be reused after a rename.

Each folder holds one temporary file. Retry before sending other data to that
folder, including title-only edits. Notes, video, firmware and catalog updates
do not resume.

### Testing without internet

Companion runs locally. If joining the AP disconnects your internet, keep
Companion open, run Preview, return to your usual network and open **Wi-Fi →
Link log**. The last 16 status changes are stored locally without passwords,
device identifiers or filenames. Probes run while the dialog is open. They
check the route and `/api/ping` only. Preview and writes require user action.

- **No Transfer IP** — the Mac has no route via a 192.168.4.x address.
  For repeated joins on legacy rc6, forget only the saved Cardputer network
  and type the current password again. Disable Auto-Join for this temporary AP.
- **Local IP · No reply** — check the ADV shows HTTP ON. Check Companion's
  local network access in macOS and any VPN routing.
- **Transfer online** — the AP answered the ping. Preview tests file access.
- Updated firmware keeps the screen awake while hosting. OK switches between
  the large password and Cast details. Go stops the AP. A DROP number is a
  radio disconnect reason, not a file transfer result.

## Firmware versions (private media profile)

1. Expand **Device → Firmware**. Choose a local version or use **Build pair**
   to compile the current checkout, including local firmware edits. The ID
   after the version distinguishes builds with the same version string.
2. Stop any running emulator. Click **Test** to boot the selected EMU build.
   Check the launcher and try the relevant apps. After a key event, click
   **Test passed** to record your decision and return. **Stop** exits without
   recording a new pass. The regular Emulator tab uses its bundled snapshot
   when starting a fresh session.
3. For an **OTA1** pair, select Wi-Fi → Preview → Wi-Fi update. Follow the
   [staging and confirmation steps](WIRELESS_ADV.md#wi-fi-update) on an
   already migrated ADV. Check both the selected build and digest.
4. **Legacy USB pairs only.** For an existing pre-OTA Pocket OS ADV, connect a USB data cable, boot normally,
   open **Transfer** and join the displayed Wi-Fi from the Mac. Leave the app
   running on the device and close other serial monitors. Keep the checkout
   drive connected. Select the USB port, click **Update ADV…**, verify the
   pair ID, ADV digest and port, then confirm only if ready to write.
5. Wait for successful completion. Verify boot, Voice and SD on hardware.
   If a check fails after entering the bootloader, reset the device before retrying.
   An interrupted write can require USB recovery. See [installation](INSTALL.md).

Pairs are local to `~/Library/Application Support/ABVx Companion/Firmware`.
The two builds share a source snapshot and differ in the emulator adapter.
Companion checks their hashes and verifies the tested guest image. During
a legacy USB update it verifies Voice backup, matches the device ID over Transfer and USB,
and compares the partition table against the supported 8 MB layout. Only
the archived ADV application at 0x10000 is written. Selecting an older tested
pair uses the same checks. Legacy USB has no automatic rollback. OTA1 supports trial boot and rollback.
This panel does not provide GitHub downloads,
device version detection or first-time provisioning.
A user-confirmed emulator test does not qualify hardware.

## Virtual SD (private media profile)

Stop the virtual board. Choose **Virtual SD**
on the bottom bar. Wait for **Virtual SD ready**, then open **Emulator**.
The regular Music, Books, Video and Gallery sync buttons still target a physical card.
See [virtual library](EMULATOR_MEDIA.md) for sources, limits and installation.

## Gallery

Use RC9 on both sides. RC8 has no Gallery launcher item.

1. With FFmpeg installed, choose **Gallery → Folder** in Companion. Put
   JPEG, PNG or still WebP files in `~/Downloads/Cardputer Local/Gallery Source`.
   Use up to 128 photos and 32 albums. Only immediate subfolders become albums.
   Files must be at most 64 MiB each. Hidden entries and links are ignored.
2. Choose **Gallery → SD** for a mounted card or **Virtual SD** with the
   emulator stopped. Wait for completion. For Wi-Fi use the prepared library below.
3. On the ADV, open **GALLERY**. Use arrows to select and Enter to open.
   Turn the device clockwise for a tall image. Square and wide images need no turn.
   At fit, Right or Up advances and Left or Down goes back.
4. Press Enter to cycle fit → 2× → 4× → fit. Use arrows to pan while enlarged.
   Go first resets zoom, then returns to the list, album level and Launcher.

Companion prepares baseline JPEGs up to 960 × 540 and centers them without
cropping at fit. A square uses the central 135 × 135 pixels at fit.
The firmware streams one image at a time from SD. The Mac keeps originals.
The current selection replaces the gallery index after verification.
Old prepared images can remain on a physical card even when no longer listed.
Empty physical sync is refused. Never rely on removing an item from the
source folder to erase the SD copy.

## Video on rc6

Install FFmpeg with ffprobe separately. Use **Lists** (rc6 **Manage playlists on this Mac**)
to organize `~/Downloads/Cardputer Local/Video Source` without a card.
Moves affect the source files. **Video → ⇄ SD** (rc6 **Convert and sync videos**) starts conversion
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

**PLAUD Studio** (rc6 **Additional actions → PLAUD Link / 3D Studio**) opens `/studio/` in the same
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

## Wireless video and Gallery

Requires RC9 firmware and Companion together. The [HOME transfer and playback check](HARDWARE_ACCEPTANCE.md#home-video-and-gallery--2027-01-01) passed on ADV. DIRECT is pending.

1. Edit **Lists** or the folders in **Gallery Source**. Stop the emulator and
   refresh **Virtual SD** after changes. Preview reads that saved snapshot.
2. Open **Transfer** on ADV. In Companion choose **WI-FI → Video** or
   **Gallery → Preview**. Check the old and new folders and select files.
3. Choose **Sync**. Each selection adopts all its prepared folder memberships.
   Select all items in a playlist to apply its order. Unselected items retain
   their relative order. A matching file is verified and reused.
4. After interruption reopen Transfer and repeat Preview and Sync with the
   same selection. A verified partial file can resume. If only publication
   failed, completed files can be reused.

Only prepared PAV and JPEG files up to 32 MiB each are eligible. Use a reader
for larger clips, startup video or libraries beyond the 1 GiB Virtual SD limit.
Wireless sync does not prune unused files. Conflicting names and ambiguous
folders stop the operation. Only selected files are checked for integrity.
