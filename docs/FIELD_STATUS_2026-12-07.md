# Field status — 7 December 2026

This record separates physical flashing, owner observations, manual content import
and simulated review footage. It does not declare a stable release or full-device
acceptance. The published rc4 release assets have not been replaced by this check.

## Cardputer ADV

| Check | Evidence | Status |
| --- | --- | --- |
| Current local hardware build | ESP-IDF 5.4.2 normal target; emulator-media option OFF | Build passed |
| Installation | Bootloader, matching partition table and application written; all three write digests verified | Flashed |
| User-data preservation | Private full 8 MiB backup; Voice (2 MiB) and NVS digests matched their pre-update snapshots | Verified |
| Reset | USB reset initially retained ROM download mode; esptool watchdog reset sent | Reset issued; screen observation pending |
| Reader / PLAUD on the physical screen | No new owner screen/input observation after this installation | Pending physical acceptance |

Installed application SHA-256:
`50f0bffb46d424136f2ef9a649c3e2ad29d5b89adc309abfae40391d38996ce1`.
The installed image was built from base commit
`447f7512cf54bf7a2916ee8f45053afe00d5cd52` plus local development changes.
This identifies the tested local binary, not a downloadable replacement for rc4.
Raw flash, recordings, device identifiers and personal paths remain private.

## PLAUD Note Pro and Companion

The owner reports powering on the real PLAUD and pairing it through the phone
application. Two owner-supplied Markdown transcript exports were then processed
on the Mac. Pairing is owner-reported; it is not Companion device telemetry.

| Check | Result |
| --- | --- |
| Two Markdown exports | Imported into two separate local Companion sessions |
| Content preservation | Imported artifact bytes matched each supplied source file |
| Actual UI | Both sessions and their original transcript contents displayed; no browser script errors |
| Repeated import | Reused existing artifacts; no duplicate transcript objects |
| Portable export | ZIP + Markdown export contained the corresponding original transcript |
| Summary | **Not requested; outside this test's scope** |
| Original audio / ASR accuracy | Not supplied; recognition quality and timestamp accuracy not assessed against audio |
| Cardputer notes association | Not part of this transcript-only test; no matching physical session TXT imported |
| PLAUD cloud / remote recorder control | Not connected or tested through Companion |

**Transcript-only import and review: passed for these two exports.** A summary is
optional and is not a missing acceptance condition. This proves an actual manual
export/import workflow, not live microphone capture, host ASR, automatic cloud
synchronization or direct Cardputer-to-PLAUD recording control. Original provider
text, including possible recognition errors, was retained without editorial fixes.

## Review material

A private supplemental screencast/report for Framewright records the transcript-only
workflow and the installation evidence above. It supplements the 5 December
emulator packet; it does not turn its simulated device scenes into physical-device
footage. Exported transcript contents, archives and raw backups are not Git assets.
Framewright's edit and owner acceptance remain separate from this status record.

Next physical check: observe the updated ADV Launcher/Reader/PLAUD screens. A later
joint test can add an actual Cardputer session TXT to one selected transcript;
summary generation is required only if the owner chooses that separate scenario.
