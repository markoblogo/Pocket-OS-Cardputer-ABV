# Pocket Voice · shared offline English speech

Research reference. The [OTA1 preview](WIRELESS_ADV.md) uses a local
formant synthesizer with Flite and CMUdict pronunciation data.

[Small-TTS](https://github.com/rockyfellr/small-tts) is the priority donor
for offline English speech synthesis. Revisit it after the physical
[USTM-1 test](USTM_POC.md) and [Wi-Fi HOME and DIRECT checks](ROADMAP.md).
Pocket Voice is separate from the existing Voice recorder and its storage.

## Current and proposed behavior

The local formant engine already speaks replies by default (Tab toggles
speech) and reads English notes or books on V. Reader implements word
underlining and page advance. Verify timing and listening position on ADV.
Small-TTS remains a comparison candidate. The original targets follow.

One on-device engine will handle English text, playback, pause, resume and
cancellation for three apps. No cloud service or pre-rendered audio is required
by the design.

| App | Planned behavior |
| --- | --- |
| Pocket AI | Speak the completed reply from the local USTM-1 model. Let the user enable automatic playback or request it for a single reply. |
| Notes | Read the open note aloud on request. Leave the text unchanged. |
| Reader | Add Voice alongside Classic and Speed. Start at the current reading position, advance the page with playback and save the last spoken position for resume. |

## Reader · follow along in English

Offer optional highlighting of the word currently being spoken. Keep each
word's location in the original book text and its audio start and end times.
Drive the highlight from audio playback progress so buffering and synthesis
ahead of playback do not move the cursor early.

Check a passage with repeated words, punctuation and a page break. Verify that
the correct occurrence lights up as it is heard, the highlight freezes on
pause and follows playback after resume or a sentence jump. Check that
reopening the book resumes where the listener stopped. If reliable word timing
is unavailable, keep highlighting disabled until it can be verified.

## Evidence so far

The upstream Python engine synthesized the Pocket AI reply “I am fine.
Why do you care?” on Mac. The sample contains 2.28 seconds of signed
16-bit mono PCM at 16 kHz. The local preview is a test artifact.
The roughly 26 KiB Python source includes the voice weights. Firmware size,
working memory, speech quality and speed on Cardputer ADV remain unknown.
No engine or weights have been integrated into Pocket OS.

## First experiment

1. Pin an upstream revision and check code reuse terms separately from
   [voice attribution](https://github.com/rockyfellr/small-tts/blob/main/HTS-COPYING.txt).
2. Prototype a C++ port with bounded PCM buffers feeding the existing
   speaker API. Use the same short reply as the Mac reference.
3. Measure peak RAM, time to first sound and sustained playback on hardware.
   Check for gaps, immediate cancellation and clean return to the launcher.
   If memory is tight, release the USTM-1 session before synthesis.

Extend to Notes and longer Reader passages once short replies are intelligible
and playback remains stable across repeated runs.
