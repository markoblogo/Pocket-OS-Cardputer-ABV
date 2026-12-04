# ESP32-AI: research donor

Status: **research only, deferred until the Reader update is flashed and checked
on the physical Cardputer**. This note records a candidate for later review;
no runtime, model weights or code have been adopted.

## Source and initial assessment

[slvDev/esp32-ai](https://github.com/slvDev/esp32-ai), reviewed from its README
on 2026-11-27. The repository identifies its code license as MIT; check the
license and any separate model/data terms at the revision selected for reuse.

The author reports a 28.9M-parameter model using Per-Layer Embeddings and a
14.9 MB four-bit model file. Its reference board has an ESP32-S3 with 512 KB
SRAM, 8 MB PSRAM and 16 MB flash. Reported throughput is 9.88 tokens/second
on that setup; Pocket OS has not reproduced that measurement.

Our Cardputer ADV has 8 MB flash and no PSRAM. The reference implementation
places its embedding tables in flash and its dense core/output head in PSRAM.
An SD card can store files but does not establish a workable replacement for
that memory layout. Direct compatibility and acceptable performance remain
unproven.

The model is trained on TinyStories and generates simple stories. Its author
explicitly excludes question answering, instruction following and factual
knowledge. It is not evidence of a practical conversational assistant or
device-command router on Cardputer.

## Potential donor value

- Study tiered storage of parameters and bounded working buffers.
- Review quantization and the selective reading of embedding rows.
- Consider a small optional text-generation experiment only if it fits the
  actual ADV hardware and has a clear use beyond demonstrating inference.

Keep Companion routing research separate: [PyBot donor](PYBOT_DONOR.md).
The x86-64 bare-metal project that prompted this investigation is
[llm.asm](https://github.com/alesha-pro/llm.asm/tree/main/02-baremetal-os);
it is background reading, not a compatible Cardputer runtime.

## Follow-up gate

1. Flash the prepared Reader build and check catalog titles/authors, selected-row
   scrolling, retained bookmarks, active speed-reading wake and paused timeout.
   Record physical observations in HARDWARE_ACCEPTANCE.md.
2. If returning to this candidate, pin a source revision and inspect its actual
   memory allocations, model layout, license and model/data terms before adoption.
3. Establish a resource budget for our 8 MB/no-PSRAM ADV alongside the existing
   firmware, display, audio buffers and preserved internal Voice partition.
4. Only after feasibility is supported, propose a bounded experiment measuring
   peak RAM, storage, startup time, tokens/second, power and input/SD responsiveness.
   Any diagnostic flashing must preserve user data and provide a restoration path.

If useful operation requires additional PSRAM or a different board, record that
as a hardware requirement rather than claiming support for the current device.
Do not replace existing media features or change partitions based on this note.
