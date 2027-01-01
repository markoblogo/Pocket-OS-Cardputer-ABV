# Project status · [RC9 release candidate](RELEASE_0.3.0-rc9.md)

Quick Settings now includes a playback timer and memory, firmware and SD status.
See [RC9 device checks](HARDWARE_ACCEPTANCE.md#rc9-home-update--2027-01-01).
The media emulator completed the 34-frame display walkthrough and one-minute
expiry checks for Music, an English book and an English note.

RC9 includes [resumable media](WIRELESS_ADV.md#resumable-media).
[HOME payload and interrupted-stream checks](HARDWARE_ACCEPTANCE.md#home-resume-and-speed--2026-12-31) passed on ADV. [HOME video resume through publication and Gallery transfer](HARDWARE_ACCEPTANCE.md#home-video-and-gallery--2027-01-01) passed on ADV using the installed backend. The owner confirmed Quick Settings, video with sound, Gallery rotation and zoom, and Music without a reboot. DIRECT remains open.

[RC8](RELEASE_0.3.0-rc8.md) adds Flashlight and [wireless music](COMPANION_DESKTOP.md#wireless-music).
The owner confirmed [RC8 HOME installation, all three light modes and Go](HARDWARE_ACCEPTANCE.md).
[Memory and transfer measurements](WIRELESS_ADV.md#transfer-budget) cover the
build and Mac loopback. [Three full tracks](HARDWARE_ACCEPTANCE.md) transferred and played without a reset on a development ADV. Physical DIRECT and endurance remain open.

[RC7](RELEASE_0.3.0-rc7.md) adds selective wireless book sync. The new book catalog protocol still needs a physical retest. The release USB build uses the factory layout. The private
dual-slot profile has separate [update instructions](WIRELESS_ADV.md).
See [field evidence](HARDWARE_ACCEPTANCE.md) for the distinction between
tested development builds and these new binaries.

## VIDEO release candidate — 2026-12-13

The firmware includes a skippable startup clip, VIDEO folder navigation,
buffered audio and on-demand diagnostics. Companion prepares compatible media
on the Mac. See [VIDEO](VIDEO.md) and [device evidence](HARDWARE_ACCEPTANCE.md).
The owner retest used the pre-tag pilot. The versioned rc6 image is a new build.
Physical acceptance for the full OS remains open.

## rc5 stabilization — 2026-12-13

See [device evidence](HARDWARE_ACCEPTANCE.md) and [storage contract](DATA_SAFETY.md).
The candidate includes separate note and bookmark storage modules, paged
libraries, verified incremental sync and per-session Studio drafts.

## Previous field check — 2026-12-07

The current local ADV hardware build was flashed and write-verified; internal
Voice and NVS matched their pre-update backups. Physical screen/input acceptance
after this installation is still pending. The owner paired PLAUD with the phone;
two real transcript exports passed manual Companion import/display, repeat
deduplication and portable-export checks. **Summary was intentionally not requested.**
See [field evidence and boundaries](FIELD_STATUS_2026-12-07.md). Published rc4
release assets remain unchanged. Earlier preparation statements below describe
their dated source/emulator phase, not this new field check.

Reader now displays indexed titles/authors, transliterates Cyrillic metadata,
scrolls the selected long row and keeps the display awake during active speed
reading. Pausing/exiting restores the normal power policy. Legacy filename marks migrate on indexed pages. Device verification of this Reader
update is still pending; earlier owner reports are recorded in
[HARDWARE_ACCEPTANCE.md](HARDWARE_ACCEPTANCE.md).

The experimental Mac arm64 emulator runs the actual firmware through Launcher,
Reader and Games with real SPI display pixels and TCA8418 input. The 3D ADV uses
M5Stack's official geometry, photo-matched markings and 56 independent keycaps.
Go is a GPIO input; Reset targets only the virtual board. Whole-device capture
produces video plus a firmware/model/input receipt for Framewright. Setup and
limits: [EMULATOR.md](EMULATOR.md), [FRAMEWRIGHT.md](FRAMEWRIGHT.md).

The original Espressif and unpatched Velxio probes remain historical evidence in
[the archive](archive/EMULATOR_PROBE_2026-12-04.md). They no longer describe the
patched emulator. A synthetic empty Voice filesystem is created only inside a
new virtual flash image; physical flash and user recordings are never read.

Current apps remain Music, Reader, internal Voice, Notes, Inbox, Time, Routines,
Files, Transfer, Games and optional TONFELD control. DOOM LITE is the integrated
original raycaster, not the original Doom engine. Media stays local; AI services
are optional host tools. [Roadmap](ROADMAP.md).

GPS is outside the active release gates and remains paused after zero UART bytes on the tested CAP despite an I2C
expander response. No outdoor fix or sports accuracy is claimed. PyBot and
ESP32-AI remain research donors after Reader device verification; neither is an
adopted on-device AI runtime. See [PyBot](PYBOT_DONOR.md) and
[ESP32-AI](ESP32_AI_DONOR.md).

The owner tested a short [USTM-1](USTM_POC.md) exchange on ADV. The
[private OTA1 build](WIRELESS_ADV.md) adds HOME and DIRECT, Wi-Fi updates,
automatic discovery, larger input and shared offline speech. The owner
confirmed speech in Pocket AI, Notes and Reader. Manual HOME sync completed
for notes, Voice and clock. Discovery and PIN-free Preview passed on the saved ADV after restart
and after leaving and rejoining HOME. The owner also confirmed larger Wi-Fi
labels and PIN-free reconnection on hardware. Two earlier handshake resets remain
unexplained. OTA staging was confirmed separately. The default release build remains separate.

[NoModem](NOMODEM_DONOR.md) is a research donor for Radio Lab after Transfer
Wi-Fi stabilizes. LTE reception on Cardputer ADV remains untested.

Host checks, firmware compilation, emulator behaviour, owner observations and
public CI/assets are separate evidence. RC7 remains a **pre-release**. Voice
Wi-Fi/ASR quality, power-cut recovery, endurance and the new Reader paths still
need their physical checks. M5Burner/stable publication is a separate gate.

Post-rc6 local development combines Companion, Emulator and PLAUD Studio
in one Mac window. The private media profile supports virtual SD updates
from all three local source folders. Local firmware pairs support emulator testing before a separate ADV update.
The physical update still needs hardware acceptance. Wireless TXT, Voice and time sync passed synthetic loopback tests. Physical AP checks are pending.
Reader device acceptance and real-device filming remain separate. Emulator footage is labelled as emulation; it cannot prove SD,
GNSS, speaker quality, charging or electrical behaviour.

## PLAUD Link

An optional Note Pro functional simulator and joint ADV scene extend the existing
Companion. Sessions, synthetic capture, manual content import/export and filming
are implemented and software-tested. The separate PLAUD firmware mode captures
relative-time notes/markers into SD Notes with a RAM-only fallback and imports through Studio. The official
MCP transport is fixture-tested only; live import mapping and microphone hardware
acceptance remain pending. The bounded 5 December review handoff is described below. See [PLAUD Link](PLAUD_LINK.md). Published rc4
binaries are unchanged.

## Review/emulator source work — 2026-12-05

English Companion/Studio/native controls, a source-folder-backed virtual FAT16
media adapter, host MP3 output and native WebKit capture extend the existing
Companion. The guest Reader renders pages, Cyrillic content and speed reading;
these desktop observations do not qualify physical SPI/I2S, GNSS or RF. Optional
image preparation uses pinned PyFatFS rather than changing the installed SDK.

A real FAT replay exposed PLAUD session updates relying on replacement rename.
They now reuse the existing .BAK staged-commit helper and retain the prior
generation through the rename gap. Review capture also caught ASCII Reader/Notes
text ignoring its row cursor; each smart text line now sets its position before
printing. Corrected Reader chapters replace those early takes. Physical power-cut/device checks remain
separate. Framewright review-source delivery is authorized only for the private
`cardputer-plaud-capture-20261205` packet; it does not authorize publication.
