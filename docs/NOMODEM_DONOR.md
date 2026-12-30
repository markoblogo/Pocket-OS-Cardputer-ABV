# NoModem · Radio Lab research donor

**Deferred until [wireless sync](ROADMAP.md) is stable on the physical ADV.**
Pocket OS includes no NoModem code or dependencies.

[NoModem](https://github.com/jonathanmuller/NoModem) repurposes the ESP32-S3
Wi-Fi radio for software-defined LTE. Its authors report laboratory results
on a different board. The open question for Pocket OS is whether the stock
Cardputer ADV antenna can receive repeatable measurements.

## First experiment

1. Review the upstream AGPL-3.0 license, ESP-IDF requirements and memory
   budget before reusing code. Keep the experiment in a separate build.
2. Evaluate only the receive-only scanner. Compare repeated scans against
   a known signal and record band, frequency, relative signal and SNR.
3. Check that normal Wi-Fi Transfer still works after returning to Pocket OS.
   Consider a live graph and optional CSV export to Companion only if the
   measurements are repeatable. Omit cell identifiers from shared samples.

Keep transmission, SoftSIM and mobile internet outside this experiment.
Do not assume concurrent LTE scanning and Wi-Fi on the shared radio.
