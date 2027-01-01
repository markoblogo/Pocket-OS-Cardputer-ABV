# Pocket AI · USTM-1 experiment

This opt-in firmware adds **Pocket AI** at the end of the launcher. Default
builds exclude the engine and weights. The published rc6 is unchanged.
The private [OTA1 build](WIRELESS_ADV.md) includes Pocket AI and speech.
Do not flash the older USB layout onto a migrated device.

[USTM-1](https://github.com/Mingaycat/USTM-1) is a small English character
model. Expect teasing, sometimes rude or repetitive replies. Its
[training goals](https://github.com/Mingaycat/USTM-1/blob/main/docs/POSTTRAINING_TSUNDERE_PLAN.md)
explicitly discourage technical answers. Use it for offline conversation only.
There is no command execution, network access or file I/O in the chat module.

## Try it

1. From LISTEN press Up, then Enter. Stop audio, Journey and Transfer first.
2. Type `hi` or `How are you doing today?`. DEL edits and Enter sends.
3. Enter during generation stops the reply. GO exits and frees the buffers.
   Each prompt starts fresh. Tab toggles speech and saves only the preference.

In RC9 the question and reply share four large
rows. Generation follows the latest text. When it ends, the view returns
to the beginning. Hold Fn and use Up / Down to read the rest one row at
a time. Plain semicolon and period still type punctuation.

The model uses greedy decoding, up to 32 ASCII input characters and 32 output
tokens per turn. Its 64-token attention window uses 16 KiB for the KV cache,
24 KiB for recurrent state and about 7.5 KiB for the core. Allow extra space
for the UI, buffers and stack. One forward pass runs per main-loop iteration.
The 4-bit weights and tokenizer are compiled from the upstream C arrays.
See the [model card](https://huggingface.co/Mingay/USTM-1) and
[dependency inventory](DEPENDENCIES.md).

## Verification

The host test checks a reference answer, editing, cancellation, input limits
and fresh turns. Both ESP-IDF 5.4.2 builds compiled. The patched QEMU run
showed the launcher, DEL correction, a generated answer to `hi`, interruption
with Enter and three clean reopens after GO. The owner confirmed a short reply and speech on ADV. Longer sessions remain unverified.

## Reproduce with ESP-IDF 5.4.x

From the repository root with the usual ADV sdkconfig, use separate build
directories and configuration files. Copy the configuration once per profile.

```sh
mkdir -p build/ustm-empty
python3 tools/emulator/fat_image_build.py \
  --runtime build/emulator-probe/fat-image-runtime --source build/ustm-empty \
  --output build/ustm-empty.img --size 33554432
cp sdkconfig build/ustm-emu.config
idf.py -B build/ustm-emu -DSDKCONFIG="$PWD/build/ustm-emu.config" \
  -DPOCKET_USTM=ON -DPOCKET_EMULATOR_MEDIA=ON build
python3 tools/emulator/run.py --build build/ustm-emu \
  --qemu build/emulator-probe/velxio/qemu-pocket-review-console \
  --rom-dir build/emulator-probe/velxio --sd-image build/ustm-empty.img
```

Prepare the [media runtime](EMULATOR_MEDIA.md) first. Create the empty FAT
image once. This QEMU profile needs it to initialize the SD interface at boot
even though the model never reads the card. Voice is synthetic and empty.
Check the prompt and full reply on the display,
interrupt a second reply and reopen the app after GO.

Only after testing the emulator, prepare the physical image separately.

```sh
cp sdkconfig build/ustm-adv.config
idf.py -B build/ustm-adv -DSDKCONFIG="$PWD/build/ustm-adv.config" \
  -DPOCKET_USTM=ON -DPOCKET_EMULATOR_MEDIA=OFF build
```

Never flash the emulator image. Follow [data safety](DATA_SAFETY.md) before
any USB update. Verify the device and partition layout and preserve Voice.
On hardware, check response time, cancellation, repeated open/exit cycles
and playback after exit. Record device results in
[hardware acceptance](HARDWARE_ACCEPTANCE.md). Emulator timing does not
predict hardware speed.
