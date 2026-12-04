# Roadmap

## Current: rc4, Reader acceptance and a useful demo

Verify indexed Reader titles, selected-row scrolling and screen wake during
active speed reading on the ADV. Use the live 3D emulator for repeatable UI
checks and Framewright demonstrations, while keeping physical media, power,
audio and GNSS gates separate. Record the working device paths when available.

## Reliability

Complete verified internal Voice export and short-note transcription on the
owner's Mac. Exercise interrupted writes and storage recovery on backed-up
media. Recovery-folder pruning needs a measured retention policy; do not delete
older generations automatically just to reclaim space.

## Maintainability

Keep rules and renderers separate. Games is the first application module; move
another screen only when modifying its behavior. Preserve main-loop ownership
of audio, storage and network handoffs. Maintain the firmware size budget and
checksummed release packaging.

## GPS: paused

The CAP's expander answers at 0x43; direct GNSS UART tests received zero bytes.
Resume only after reseating/contact checks and, if needed, independent power or
USB-UART measurements. Raw NMEA comes before outdoor fix and Journey + Music.
Meshtastic is not planned.

## Later

Prepared-first Browser, more Reader/Notes polish, optional host routing and final
artwork. A real no-PSRAM ADV Doom donor exists, but its larger app partition,
engine/WAD licenses and memory lifecycle need separate qualification. It is not
a drop-in replacement for the integrated DOOM LITE game or the Voice layout.

## Emulator qualification

Keep input delivery acknowledged and working files on the internal temporary
disk. Extend one peripheral at a time: synthetic SD, then verified audio output
are proposed next slices. A cable indicator is not an implemented I2S stream.
Do not replace physical acceptance with simulator results.

## Unreleased PLAUD Link: preparation complete

The firmware session mode, Note Pro functional simulator and Companion local
sessions/import/capture have software checks. Keep hardware flashing and
Framewright handoff deferred until the owner explicitly resumes those phases.
After unboxing, verify the real Note Pro geometry/button behavior, authorize the
official client and implement/validate live account content mapping. Real microphone
recording, input loss and native save dialogs still require their acceptance checks.
