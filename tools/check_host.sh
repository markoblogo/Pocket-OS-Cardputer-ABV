#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for test in tests/*_test.py; do python3 "$test"; done
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/reader_catalog_test.cpp -o "$work/reader_catalog"
"$work/reader_catalog"
for test in persistence inbox_recovery; do
  c++ -std=c++17 -Wall -Wextra -Werror -I main "tests/${test}_test.cpp" main/persistence.cpp -o "$work/$test"
  "$work/$test"
done
c++ -std=c++17 -Wall -Wextra -Werror -DABVX_HOST_TEST -I main tests/gnss_test.cpp main/gnss_service.cpp -o "$work/gnss"
"$work/gnss"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/journey_test.cpp main/journey_service.cpp -o "$work/journey"
"$work/journey"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/transfer_security_test.cpp main/transfer_security.cpp -o "$work/transfer_security"
"$work/transfer_security"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/games_test.cpp main/games_core.cpp -o "$work/games"
"$work/games"
c++ -std=c++17 -Wall -Wextra -Werror -I tests/render_stub -I main tests/games_render_test.cpp main/games_app.cpp main/games_core.cpp -o "$work/games_render"
"$work/games_render" "$work"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/plaud_session_test.cpp main/plaud_session.cpp main/persistence.cpp -o "$work/plaud_session"
"$work/plaud_session"
c++ -std=c++17 -Wall -Wextra -Werror -I tests/render_stub -I main tests/plaud_app_test.cpp main/plaud_app.cpp main/plaud_session.cpp main/persistence.cpp -o "$work/plaud_app"
"$work/plaud_app"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/storage_rc5_test.cpp main/note_store.cpp main/reader_state.cpp main/persistence.cpp -o "$work/storage"
"$work/storage" "$work"

c++ -std=c++17 -Wall -Wextra -Werror -I tests/video_stub -I main tests/video_playback_test.cpp main/video_player.cpp -o "$work/video_playback"
"$work/video_playback" "$work"
cc -O2 -c main/ustm/vendor/calcseek_engine.c -o "$work/engine.o"
cc -O2 -c main/ustm/vendor/calcseek_weights.c -o "$work/weights.o"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/ustm_test.cpp "$work/engine.o" "$work/weights.o" -o "$work/ustm"
"$work/ustm"
c++ -std=c++17 -O2 -Wall -Wextra -Werror tests/speech_core_test.cpp main/speech/synth.cpp -o "$work/speech"
"$work/speech"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/book_publish_test.cpp -o "$work/book_publish"
"$work/book_publish" "$work"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/splash_test.cpp -o "$work/splash"
"$work/splash"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/music_memory_test.cpp -o "$work/music_memory"
"$work/music_memory"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/flashlight_test.cpp -o "$work/flashlight"
"$work/flashlight"
c++ -std=c++17 -Wall -Wextra -Werror -I main tests/upload_stream_test.cpp -o "$work/upload_stream"
"$work/upload_stream" "$work"

c++ -std=c++17 -Wall -Wextra -Werror -I main tests/sleep_timer_test.cpp -o "$work/sleep_timer"
"$work/sleep_timer"
