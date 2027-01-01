# Documentation index

| Document | Status | Use |
| --- | --- | --- |
| [RC9](RELEASE_0.3.0-rc9.md) | Current pre-release | Gallery, wireless video, resume, Quick Settings and Sleep Timer |
| [RC8](RELEASE_0.3.0-rc8.md) | Earlier pre-release | Wireless music, flashlight and memory checks |
| [RC7](RELEASE_0.3.0-rc7.md) | Previous release | Profiles, checksums and known limits |
| [Wireless ADV](WIRELESS_ADV.md) | OTA1 | Pairing, updates and rollback |
| [Pocket AI](USTM_POC.md) | Optional | Local English replies and voice |
| [Companion](COMPANION_DESKTOP.md) | Mac | Installation, libraries, sync and emulator |
| `INSTALL.md` | Current | Backup, flash and first boot |
| `SMOKE_TEST.md` | Current acceptance contract | Host and physical-device checks |
| `HARDWARE_ACCEPTANCE.md` | Open release gate | Evidence required before stable release |
| `DATA_SAFETY.md` | Current | Storage guarantees and limits |
| `PROJECT_STATUS.md` | Current | Implemented behavior and open evidence |
| `DEPENDENCIES.md` | Current | Version, source and license provenance |
| `ROADMAP.md` | Current direction | Work after the release candidate |
| [VIDEO.md](VIDEO.md) | rc6 pilot | Video conversion, playlists, startup clip and diagnostics |
| `GAMES.md` | Current | Rules, controls, orientation and Games checks |
| `FIRMWARE_MODULES.md` | Current | Ownership of rules, rendering and hardware |
| `AUDIT_2026-12-04.md` | Scoped rc4 review | Findings, fixes and remaining evidence |
| `EMULATOR.md` | Experimental, exercised | Real firmware, 3D viewer, controls and reproducible setup |
| `PLAUD_LINK.md` | Local integration | Note Pro simulation, Companion sessions and filming; no cloud login |
| `FRAMEWRIGHT.md` | Capture contract | Whole-device recordings, receipts and editing handoff |
| `TONFELD.md` | Current | Optional LAN player controls; old YTMamp links redirect here |
| `DEMO_PLAN.md` | Physical filming plan | Actual-device demo after the relevant smoke checks |
| `ARCHITECTURE_DECISIONS.md` | Mixed history/current | Accepted decisions and hardware-gated proposals |
| Other architecture documents | Reference or proposal | Read their status statement before implementation |

Published release status belongs in `PROJECT_STATUS.md`; physical-device evidence
belongs in `HARDWARE_ACCEPTANCE.md`. `SMOKE_TEST.md` defines the procedure and
links to the acceptance record. A proposal or simulator result does not establish
physical Cardputer behavior.

Dated release reviews and `archive/` are historical evidence, not the current
feature matrix. Research-donor documents are proposals, not adopted runtimes.

- [Emulator media and review capture](EMULATOR_MEDIA.md): shared source folders, disposable FAT, English UI and native capture.
