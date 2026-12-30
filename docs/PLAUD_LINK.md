# PLAUD Link — rc5

The owner paired a black Note Pro with the phone. Two real Markdown transcripts
passed manual import and export checks. Summary was outside this test.
See [field evidence](FIELD_STATUS_2026-12-07.md). Simulation and the local
marker workflow do not demonstrate direct recorder control or live account sync.
Draft fields are session-local and disappear when the page reloads.

## Run on Mac

PLAUD Link extends the existing Companion; it is not another host application or
firmware implementation. Open **PLAUD Studio** (rc6 **Additional actions → PLAUD Link / 3D Studio**).
The direct route is `/studio/` on the Companion's current localhost port.

Prepare from a full checkout with an existing Blender 4.5 installation:

```sh
python3 tools/setup_plaud_studio.py --blender /path/to/Blender
python3 tools/abvx_companion_app.py --no-open
```

If pinned M5Stack/Three.js assets are absent, opt into `--base-assets`. This only
fetches the same pinned base assets as the existing emulator. No PLAUD client,
account or weights are installed. The `.blend` and `.glb` are generated into
`build/emulator-probe/plaud/`; the optional microphone helper into `build/mac/`.
The normal Mac installer also builds the helper and includes its usage message.
Studio's large 3D assets remain in the full project checkout, referenced through
`ABVxProjectRoot`; the small Companion source kit alone has no generated models.

The local standalone preview is `build/ABVx PLAUD Preview.app`, when built. It
leaves `/Applications/ABVx Companion.app` unchanged. Close an older Companion
before launching the preview; both use the same local port.

## Independent scene modes

- **Cardputer:** canonical ADV geometry, real QEMU firmware and input path.
- **PLAUD:** functional simulation; no ADV model or QEMU requests are needed.
- **Together:** both models at the same millimetre scale, sharing one local session.

Starting QEMU requires an explicit button click. `ABVX_QEMU` and
`ABVX_QEMU_ROM_DIR` may point to an existing verified emulator and ROM. No engine
or ROM is downloaded by Studio. Stop/quit terminates only the QEMU runner owned
by that Companion; an already-running external emulator is left alone. Its
runner handles termination by stopping its own children. See [EMULATOR.md](EMULATOR.md).
The first black SPI frame is not Launcher readiness: wait for the full image and
keyboard response before filming a joint scenario.

## Simulation and capture

PLAUD Link is disabled by default. Enable it and create a named session. Choose:

- **Demo Fixture:** Start/Highlight/Stop creates a labelled synthetic-tone WAV and
  capture metadata. It is not speech captured by PLAUD. The fixture tone is
  bounded to 30 seconds; its simulation timer can be longer.
- **Mac Microphone:** requires the native helper, explicit confirmation and macOS
  permission. The recording is owned by Companion, so closing the viewer does
  not intentionally stop it. It is not an acoustic model of PLAUD microphones.
  Real microphone/input-loss acceptance remains pending; tests use synthetic peers.

A long 3D Record press starts/stops, a short press during recording highlights.
The provisional hold threshold is 600 ms, to be compared with the real device
later. R does this in PLAUD view; Alt+R in the joint view. Cancelled gestures or
loss of focus do not execute capture. Source changes are rejected while busy.
The displayed recording state follows backend acknowledgements. App shutdown is
blocked during capture. An interrupted previous process is marked interrupted,
never assumed saved. Pending native output is retained for review.

Cardputer notes entered in Studio are **user markers**, not exported guest files.
Current QEMU SD, Wi-Fi and firmware audio remain unqualified. Physical ADV
Notes/Voice still use their existing SD/Transfer pathways.

## Session data and manual import

Data lives under `ABVX_BACKUP_ROOT/PlaudLink` (normally the existing Companion
backup directory). Object files and the manifest use owner-only permissions;
movie output and source frames stay inside the private PLAUD Link directory. Object payloads are
content-hashed and written before the atomic manifest. Do not edit the manifest.

Manual TXT/Markdown import keeps transcript and summary separate. Identity
includes provider, manual namespace, recording ID, content kind and hash. Repeats
reuse verified objects; revisions retain earlier content. A failed hash check
requires recovery rather than reporting a successful import. Manual namespace is
not a verified cloud account identity. Local notes never overwrite provider text.

Export ZIP includes `session.md` plus the referenced local objects. Associations
are manual, source provenance stays visible, and source clocks/capture starts are
not synchronized. There is no automatic cloud library mirroring.

## Official cloud adapter — prepared, not connected

`tools/plaud_cloud.py` implements an optional stdio MCP transport with a read-only
allowlist and runtime schema discovery. `integrations/plaud-import-v1.json` pins
`@plaud-ai/mcp@0.3.16` and its registry integrity. It is tested against a synthetic
MCP peer, **not an authorized PLAUD account**. Constructing it starts nothing.
No installer or login endpoint is automatically invoked from Studio.

The current UI supports manual exports and reports cloud `NOT_CONNECTED` with
no claimed import/control capabilities. The live account-to-content mapping,
selected original-audio download, expiring URLs and actual account schemas are
still a physical-phase integration gate. Credentials stay with the official
client; signed URLs must never be passed to the viewer or capture receipts.
The official MCP tools differ between Plaud 3.0 and 4.0 accounts.

Sources: [MCP](https://docs.plaud.ai/plaud-mcp-cli/mcp),
[CLI](https://docs.plaud.ai/plaud-mcp-cli/cli),
[Embedded availability and binding limits](https://support.plaud.ai/hc/en-us/articles/60814066953753-What-is-Plaud-Embedded-and-is-it-what-I-need).
No physical Start/Stop, battery telemetry or direct ADV↔PLAUD link is claimed.

## Model and branding

The black Note Pro model uses nominal 54.1 × 85.6 × 2.99 mm dimensions, a
continuous surface with ten broad flutes, rounded lower corners, a glass strip,
a separate button/display and the official distinctive PLAUD wordmark. The lower
vertical brand mark is actual mesh geometry; the simulated idle display uses the
wordmark. Fine geometry, ports and display behaviour await unboxing comparison.
It is reconstructed presentation geometry, not vendor CAD or PLAUD firmware.

Official references: [product](https://www.plaud.ai/pages/plaud-note-pro),
[black front view](https://au.plaud.ai/cdn/shop/files/PlaudNotePro-front-black.webp?v=1780886436),
[wordmark](https://www.plaud.ai/cdn/shop/files/plaud_brand_b_fbaacf28-c97a-46b1-a5a1-f9ab42948d13.png?v=1765790148).
PLAUD branding is third-party identification, not an ABVx logo or an endorsement.
No original owner photographs are embedded in the model.

## Filming and tests

Top, 3D and portrait presets, material switching, and **Clean frame / F** support
screen capture. The recorder samples real 1920×1080 PNG frames with monotonic
timestamps and uses local FFmpeg to produce a silent MP4 with measured durations and
source labels burned into the footage. It stores a local receipt with model and
implementation hashes and acknowledged events; no note text or cloud tokens.
PNG sources are retained locally alongside the receipt. This avoids browser
MediaRecorder truncation under load; the encoded movie is verified separately.
Mac microphone audio is not mixed into the screencast. Demo timelines use only the synthetic fixture.

`window.PocketStudio` exposes `state`, `command`, `capture`, `video`, `demo`,
`view` and `buttonPoint`; the existing `window.PocketEmulator` remains canonical
for ADV input. `tools/emulator/capture_studio.cjs` runs a clean-browser local
capture and checks clicks on the rendered 3D button, cancellation and source-busy behavior.
Its dependency/browser/output paths are supplied explicitly.

Run `sh tools/check_host.sh` plus JavaScript syntax checks. The host suite covers
idempotency, interruption, object verification/deduplication, separate content,
consent/failure behavior, read-only MCP discovery, HTTP origin/token enforcement,
portable ZIP export and busy shutdown. Physical acceptance is separate.

Local visual/capture QA is complete. Further phases require a separate owner
command: flash/check ADV, film PLAUD unboxing/review, then authorize the official
client and verify one real import. Physical flashing remains deferred. The private
5 December review handoff below supersedes the earlier transfer deferral only for
its named packet; it does not authorize public publication.

## Cardputer firmware mode (unreleased build)

The Launcher includes **PLAUD**, implemented in separate `plaud_app` and
`plaud_session` modules. Enter starts a note session, not the physical recorder.
Type a note and Enter to save; an empty Enter adds a relative-time marker. Go
ends the session (including the current input), then Go returns to Launcher.
Back requires confirmation before discarding active/unsaved RAM state.

On SD, each change writes a new verified snapshot through a pending file into
`/sdcard/notes/P000001.TXT` (then increasing names). Original session snapshots
are not replaced when externally changed. A write failure retains RAM and pending
data; there is no formatting. Without SD, the screen explicitly says RAM ONLY;
it does not claim saved data. Closed/open state and relative monotonic offsets
are included in `POCKET_PLAUD_SESSION_V1`. Absolute clock alignment with PLAUD
is not inferred.

Import that TXT in Studio using the Cardputer session picker, directly from SD
or after the existing Notes backup. It attaches to the selected Mac session
with `cardputer_session_export` provenance and deduplicates by source/content.
An open session is visibly reported as unfinished. This is separate from the
manual `cardputer_marker` used by emulated combined demos; QEMU SD export remains
unqualified. The new firmware is compiled locally, not flashed in this block.

## Local verification — 2026-12-04

- Full host suite passed, including C++ session/storage-conflict handling and
  app navigation/text bounds, Python import/restart/consent tests, MCP peer and
  film frame/timing bounds. No real microphone or account was used.
- ESP-IDF 5.4.2 build: 1,513,744 / 1,835,008-byte budget.
- Firmware SHA-256: `10b6d462ef9d6c80db11d905136a7c06fa9fd22c613333e467867d4843d9a16f`.
- QEMU visibly opens PLAUD LINK, starts a RAM-only session, records a marker and
  reports UNSAVED after end without SD. Wake-up is separate from the first demo
  navigation key. A joint demo starts from a fresh Launcher with LISTEN selected.
- Browser checks: all three views, isolated PLAUD view without ADV requests,
  640px viewport, reduced motion, real 3D long/short gestures and cancellation.
- Both final H.264 movies fully decode: standalone 16.07 seconds, joint 20.07
  seconds, 1920x1080 / 30 fps. The joint take contains 195 source PNG frames and
  actual virtual-board firmware input hashes.
- Native Companion and optional microphone helper compile; preview app is locally
  signed. ZIP save/file selection use native panels. Actual mic and native save
  interaction remain acceptance steps; browser export and backend ZIP checks pass.

Public rc4 binaries remain unchanged. PLAUD is unreleased source work; committing
and pushing it does not flash a device, authorize an account, publish new release
assets or transfer prepared media into Framewright.

## Review capture development — 2026-12-05

Owner-authorized source capture/transfer is now scoped to the private
`cardputer-plaud-capture-20261205` Framewright packet. This supersedes the earlier
handoff deferral for that packet only. No release, physical flash, account access
or receiving-project acceptance follows from it.

Controls and native dialogs are English; document contents retain their language.
Optional prerecorded synthetic speech, saved audio playback and expandable text
inspection make local result review possible. Synthetic text imports remain
labelled fixtures, not a successful ASR/cloud run. Gesture duration uses event
timestamps so rendering delay does not inflate it.

The separate [emulator media adapter](EMULATOR_MEDIA.md) prepares the same source
folders into a disposable virtual FAT card. Studio can import actual session TXT
from its owned board through **Import virtual Cardputer notes**. This is a
file-based local relay, not direct Cardputer-to-PLAUD RF/recording control.

FAT session updates use the existing staged `.BAK` commit protocol. A failed
replacement keeps the prior generation and pending bytes; same-session retries
verify a backup before recovery. New session IDs never reuse an orphaned backup.
The imported file must be inspected for closed state and actual note content;
a delivered key event or an existing file alone is not proof of a saved session.

## Real transcript-only field check — 2026-12-07

Two owner-exported Markdown transcripts passed actual manual import, UI display,
byte preservation, repeated-import deduplication and ZIP export in the local
Companion. **Summary was not requested and is not an outstanding requirement for
this test.** The owner reports real PLAUD/phone pairing. No original audio was
supplied, so ASR accuracy was not assessed. Cloud/remote recorder control and
physical Cardputer-note association were not exercised.
[Full field status](FIELD_STATUS_2026-12-07.md). Earlier unboxing/flash deferrals in
this guide refer to the preparation phase; the dated field record supersedes
those statements for the checks it explicitly documents.
