# Offline English speech

Add only `speech/synth.cpp` to the `main` component's SRCS. Include
`speech/synth.h`. The usual C/C++ runtime and single-precision math functions
are required. The voice uses no heap, filesystem, network or PSRAM.

Call `speech::synthesize(text, emit, ctx)` from a single task. Consume or copy
each borrowed buffer before returning. The count is in samples, not bytes.
Return false for immediate cancellation. Do not call concurrently. Budget
the caller's audio transport, callback and RTOS stack separately.

English spellings use a small exception dictionary followed by a letter-to-sound
decision graph. The synthesizer interpolates vocal tract resonances, adds stop
bursts, frication and aspiration, and varies pitch and duration with stress and
punctuation. The voice is synthetic. Names, heteronyms and unfamiliar spellings
may be mispronounced. Input uses English ASCII letters and straight or curly
apostrophes. Long tokens are processed in 64-character pieces. Integers up to
12 digits use cardinal numbers. Leading zeroes, longer strings of digits and
fractional parts are spoken digit by digit.

## Host check

From the checkout root with a build directory present, run

```sh
c++ -std=c++17 -O2 tests/speech_core_test.cpp main/speech/synth.cpp -o build/speech-core
build/speech-core build/speech-demo.wav
```

Append a quoted sentence to the second command to render different text.

## Data

`english.inc` is compiled into read-only storage. It contains modified Flite
CMU letter-to-sound data and selected CMUdict pronunciations. Retain
[NOTICE](NOTICE) in source and include it with binary distributions.
[make_tables.py](make_tables.py) lists the upstream URLs, local input names
and SHA-256 checksums. To regenerate, run that script with the input directory
as the working directory. It writes the table next to the script. It is not a
firmware build step.
