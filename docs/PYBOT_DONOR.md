# PyBot: research donor

Status: **research only, deferred until the Reader update is flashed and checked
on the physical Cardputer**. No PyBot code or runtime is included in Pocket OS.

## Sources

- [PyBot repository](https://github.com/huggingface/pybot): Python rule-based
  chatbot, Apache-2.0; no model weights or third-party Python packages required.
- [Hugging Face Space](https://huggingface.co/spaces/HuggingFaceSwarms/PyBot).
- [SmolTalkBench](https://huggingface.co/datasets/HuggingFaceSwarms/SmolTalkBench).

During the initial review on 2026-11-17, the Space and benchmark pages could
not be opened with the available web tool. Their live behavior, dataset contents
and dataset license remain unverified. The repository reports about 640,000
lines of code and a 26% win rate on its LLM-judged benchmark; neither number
establishes device compatibility, multilingual quality or safe tool use.

## Possible use

1. Review specific rule-routing and fallback ideas for the existing Companion
   resolver. Keep existing validated actions and confirmation boundaries.
2. Consider a small, explicitly rule-based offline help system on Cardputer
   only if a bounded subset meets memory and usability constraints.
3. Optionally compare PyBot on the Mac with the existing resolver on a small,
   project-specific Russian, Ukrainian, English and mixed-language corpus.

Do not bundle the full project or introduce Python into firmware based on this
note. Its runtime footprint on the Mac and resource use on Cardputer have not
been measured. PyBot alone does not provide Telegram, email, computer control
or verified execution of device actions. Do not present template responses as
an LLM or as evidence that an operation succeeded.

## Follow-up gate

First flash the prepared Reader build and check real SD catalog titles,
selected-row scrolling, bookmarks and the screen timeout during active and
paused speed reading. Record physical evidence in HARDWARE_ACCEPTANCE.md.
Then, if still useful, compare 20–30 representative commands and unsupported
requests on the Mac. Record exact revision, languages, routing accuracy, false
actions, fallback behavior, latency, memory and startup time; retain the
existing resolver as baseline. A future adoption decision needs concrete
benefit and safe failure, not the generic benchmark score alone.

Before reusing code, review the relevant files and Apache-2.0 attribution and
notice obligations; independently verify any dataset's license before reuse.
