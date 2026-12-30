# Firmware module boundaries

The firmware is being split incrementally. Keep application state, rules and
rendering together; keep hardware ownership and application switching explicit.
Do not introduce another runtime or rewrite working applications as part of a move.

## Current split

| File | Owns |
| --- | --- |
| main/home_setup.cpp, home_pair.cpp | HOME scanning, USB setup, saved profile, pairing identity and discovery |
| main/wireless.cpp | HTTPS session, request gate, OTA staging and boot confirmation |
| main/narration.cpp, speech/synth.cpp | Shared local English synthesis and playback |
| main/ustm/pocket_ai.cpp | Optional English conversation and speech preference |
| main/video_player.cpp, video_clock.h, video_sd.h | PAV1 playback, mixer queue timing, SD speed probing and recovery |
| main/main.cpp | Hardware setup, shared canvas/theme, keyboard, Launcher, audio/storage/network coordination, remaining application screens |
| main/games_app.h and main/games_app.cpp | Games menu, Tetris, Klondike and DOOM LITE state, rules, input handling, timed updates and rendering |
| main/games_core.h and main/games_core.cpp | Display-independent Tetris, Klondike and Doom rules, collision and state; host-tested |
| main/reader_catalog.h | Reader index parsing, ASCII display labels, selected-row scrolling and speed-reading wake policy |
| main/gnss_service.h and main/gnss_service.cpp | GNSS UART reception and NMEA/fix state |
| main/journey_service.h and main/journey_service.cpp | Journey CSV lifecycle, distance and elapsed time |
| main/persistence.h and main/persistence.cpp | Event-log recovery and staged `.BAK` publication shared with PLAUD sessions |
| main/emulator_media.h and main/emulator_media.cpp | Optional desktop-only FatFs sector mailbox, audio routing and observable UI state; disabled in hardware builds |

## Games contract

- Launcher calls games::enter(now_ms) and uses a single Games screen.
- Keyboard events are translated to games::Input. handleKey returns true only
  when Go/Back exits the Games menu; leaving a game returns to that menu first.
- update(now_ms) runs only while Games is foreground and requests a redraw when
  a timed update changes the game. The caller supplies the monotonic clock.
- draw receives the existing canvas and current palette. Games does not create
  another framebuffer or take ownership of SD, audio or GNSS.
- portrait() requests the explicit display boundary. The firmware releases and
  recreates its one 8-bit sprite at 135x240, or 240x135 when leaving Tetris.
- Rules live in games_core; Games views and rule instances stay in games_app.
  The caller supplies time; rules have no M5Unified or ESP-IDF dependency.

## Next small steps

1. Check portrait transitions and held-key repeat on the physical device.
2. Qualify a real ADV Doom donor separately before replacing the current adaptation.
3. Extract another application only when working on its behavior, using the same
   input/time/render boundary. Avoid a whole-firmware rewrite.

## Verification

Build with ESP-IDF 5.4.2 after moving module boundaries. On hardware, exercise
Launcher -> Games -> each game -> Games -> Launcher, reopen Games, switch theme,
and check that Music/Journey still behave as before. Compilation alone does not
establish keyboard or screen acceptance.

## Host emulator boundary

`tools/emulator/` owns the patched-QEMU bridge, 3D model preparation, capture
and local-only controls. It does not add firmware screens or a second app
runtime. Geometry/animation is presentation; all displayed app pixels come from
the real firmware SPI traffic. See [EMULATOR.md](EMULATOR.md).

Unreleased PLAUD mode: `plaud_session` owns bounded notes, relative times and
pending-file publication; `plaud_app` owns UI/navigation. Main-loop code alone
provides SD availability and key dispatch. No PLAUD radio protocol is added.
