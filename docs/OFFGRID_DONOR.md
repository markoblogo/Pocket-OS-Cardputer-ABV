# Off-Grid OS · priority design reference

Start the [wireless sync work](ROADMAP.md) after the physical
[USTM-1 test](USTM_POC.md). [Off-Grid OS](https://github.com/marcho78/offgrid-os/tree/4b44e12b24c0c4ff04d1fcc6f9d20f5481cf40db)
is a GPL-3.0 project for T-Deck Plus and Heltec V3. Use its behavior as a
reference for an independent ESP-IDF implementation in Pocket OS. No upstream
code, firmware or library has been added.

## First use in Transfer

Study the [Wi-Fi service](https://github.com/marcho78/offgrid-os/blob/4b44e12b24c0c4ff04d1fcc6f9d20f5481cf40db/lib/connectivity/src/wifi_service.cpp)
for station and access point lifecycles, disconnect reasons and reconnect
timing. Start with two user-selected modes and the same Companion workflow.

| Mode | Connection | Physical check |
| --- | --- | --- |
| HOME | ADV joins the existing Wi-Fi. Companion contacts its LAN address. | Preview works while the Mac retains internet access. Other LAN clients cannot read or modify private files without authorization. |
| DIRECT | Mac joins the ADV access point using the displayed session password. | Preview and a test TXT transfer work without a router or internet. |

Keep Transfer explicit. In HOME, require authenticated pairing before
exposing private data. Never switch the Mac's network automatically.
In both modes, distinguish Wi-Fi association, IP acquisition and a verified
Transfer response. Interrupt a synthetic transfer, reconnect, refresh
Preview and retry. Check for duplicate files and partial writes.

## Later research

The [Heltec V3 profile](https://github.com/marcho78/offgrid-os/blob/4b44e12b24c0c4ff04d1fcc6f9d20f5481cf40db/boards/heltec-v3/README.md)
is relevant to memory budgeting without PSRAM. Confirm the Heltec model and
test the CAP SX1262 independently of GNSS before planning a radio link.
The [agent service](https://github.com/marcho78/offgrid-os/blob/4b44e12b24c0c4ff04d1fcc6f9d20f5481cf40db/lib/connectivity/src/agent_service.cpp)
offers examples of reply splitting, rate limits and offline messages.
Remote actions, mesh protocols and OTA are outside the first Wi-Fi milestone.
