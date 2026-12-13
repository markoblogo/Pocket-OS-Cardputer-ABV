# Whole-device demos for Framewright

The canonical implementation stays in this Pocket OS repository. Framewright
can control the live 3D ADV, select views and record its full canvas. It need
not reproduce firmware screens, keep a second firmware checkout or create fake
button reactions. The ready MP4 is an editing input, not a recording of hardware.

## Browser and API contract

Start the [emulator](EMULATOR.md). The root page exposes:

```js
window.PocketEmulator.state()           // ready, frames, key_seq, recording, view
await window.PocketEmulator.press('enter')
await window.PocketEmulator.press('shift', 'down')
await window.PocketEmulator.press('shift', 'up')
window.PocketEmulator.view('portrait')  // angle, front, portrait
window.PocketEmulator.keyPoint('tab')  // canvas click coordinates for a CAD key
await window.PocketEmulator.record(18, actions)
```

HTTP is loopback-only: `GET /state`, `GET /frame.png`, `POST /input`, and
`POST /reset`. Input accepts `{key, action}`; action defaults to `tap`, with
`down`/`up` for holding raw physical keys. The response ticket is acknowledged by
observed guest FIFO/GPIO events. Arbitrary host commands are not exposed.
The recording endpoint stores only locally generated WebM plus a bounded report
in the current run directory. It does not upload to a service.

The existing generic Framewright engine adapter expects pause and seek. This
live firmware does not offer them; no fake implementation is supplied. Use the
narrow capture adapter or import its finished MP4. A new clean emulator run is
the reproducible starting point for the supplied Games timeline.

## Record

The browser button records 12 seconds while you interact. `Демо Games` runs the
saved timeline from a **Launcher with LISTEN selected**. The device rotates for
Tetris, returns to landscape and opens DOOM LITE before returning to Launcher.
The default source is silent: real firmware audio is not implemented.

For automation, use an existing Puppeteer installation and clean Chrome:

```sh
node tools/emulator/capture_device.cjs \
  --puppeteer /path/to/puppeteer-core \
  --browser '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
  --output /path/to/new-take \
  --run-directory /tmp/pocket-os-emulator-EXAMPLE \
  --actions tools/emulator/demo-games.json --execute
```

Without `--execute`, it checks readiness, clicks Tab to verify its hardware
position and saves a whole-device frame without running the demo. The adapter
opens an isolated browser; requests outside
the chosen loopback origin are blocked. No user browser profile or downloads are
used. Existing take directories are rejected instead of overwritten.

Outputs: `source.webm`, source receipt, before/after device PNGs and a browser
report. The source receipt binds the firmware inputs, 3D model hash, scheduled
and acknowledged commands, observed key events and actual duration. Key highlights
have a 450 ms minimum for legibility; physical travel/timing is illustrative.
Convert the source for editing with your existing FFmpeg:

```sh
ffmpeg -i source.webm -an -vf fps=30 -c:v libx264 -crf 18 \
  -pix_fmt yuv420p -movflags +faststart device-demo.mp4
```

The editable `.blend` and portable `.glb` are geometry assets. Live LCD and key
animation are supplied by the emulator viewer; they are not baked into the static
Blender file. To film another angle, select it in the viewer and capture again.

## Handoff scope

The owner has authorized the private 5 December review-source packet
`cardputer-plaud-capture-20261205`. This supersedes earlier transfer deferrals only
for that packet. Pocket OS retains source/runtime ownership; Framewright reviews
actual clips before acceptance and performs later narration/editing. No public
publication, release or account activation is authorized by source transfer.

## Acceptance

Check the decoded movie, not only a saved frame or HTTP acknowledgement:

1. Whole body, keyboard and screen stay in frame; primary/secondary legends read.
2. Named actions have matching observed down/up events; no held key is stranded.
3. Games visibly change in the intended order, and Go returns normally.
4. Label the footage **live firmware emulation**; it proves no physical SD,
   GPS, battery, charging, speaker or headphone behavior.

Keep the accepted clip, receipt, source assets and recipe in one Framewright
production directory. Private device recordings/books/tracks and original owner
photos are not part of this package.

## rc4 capture evidence, 2026-12-04

The accepted Games take uses firmware SHA-256
`e8c4b28c5682daa5097d0bcef33c1d8c96578d98a35100975e85b46088972d6a`.
It contains 18 timeline actions (16 key taps and two view changes), 32 observed
down/up events, three GPIO-sampled Go clicks and no stranded keys. Before the
timeline, a raycast click on the second-row leftmost key is checked against
TCA8418 row 1 / column 0 (Tab). The decoded H.264 editing copy is 1600x1000,
30 fps, approximately 18 seconds, silent. Portrait Tetris, DOOM LITE and final
Launcher were inspected in decoded frames. This is emulator evidence only.

## Unreleased PLAUD Studio

[PLAUD Link](PLAUD_LINK.md) adds separate/joint scenes and `window.PocketStudio`.
Its capture burns provenance labels into the 1080p movie; PLAUD is functional
simulation while the ADV screen remains actual emulated firmware. Local video
preparation does not authorize transfer into Framewright or mutation of a running
production. The bounded 5 December review-source handoff is now owner-authorized; public release remains separate.

## Owner-authorized full review packet — 2026-12-05

The owner has now authorized the bounded private transfer
`cardputer-plaud-capture-20261205`: all principal Cardputer/PLAUD/Companion surfaces,
real button reactions and synthetic workflow results. Earlier handoff deferrals
remain historical. The receiving project reviews actual files and decides
acceptance; source delivery is not M6/REL-D acceptance or publication.

Use English controls and retain Cyrillic only inside demonstrated content.
[Media adapter and capture assertions](EMULATOR_MEDIA.md) distinguish guest
execution, host audio output, synthetic PLAUD capture and unqualified hardware.
