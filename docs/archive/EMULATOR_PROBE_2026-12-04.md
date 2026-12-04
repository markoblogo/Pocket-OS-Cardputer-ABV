> Historical probe, superseded by [the working emulator guide](../EMULATOR.md).
> The negative results below describe the unpatched runtimes, not rc4.

# Mac emulator feasibility probe: 2026-12-04

## Result

**Launcher with an image and keyboard was not reached.** This is an actual
binary execution probe on Apple Silicon, not a rendered mockup or a successful
hardware acceptance test. Production firmware sources were not changed for it.

| Target | Observed result |
| --- | --- |
| Espressif QEMU on arm64 macOS | Downloaded, checksum verified, executed |
| Original Reader development binary | ROM and bootloader load; application startup stalls in ADC calibration before app_main |
| Launcher display | Not observed |
| Keyboard input | Not tested: application initialization did not finish, Cardputer keyboard peripheral absent |
| Velxio arm64 library, follow-up | Unmodified binary reaches app_main; then stalls waiting for SPI transaction completion during SD initialization. Launcher image and keyboard still not demonstrated |

## Binary and environment

- Application: `0.3.0-rc3-reader-dev`, local ESP-IDF 5.4.2 build.
- App SHA-256: `a09312f39f2d1fb22722b635a9d13720c8f4cd6b9b4c8923d741212fcf9e3609`.
- Runtime: Espressif QEMU `esp-develop-9.2.2-20261109`, arm64 macOS.
- Official archive SHA-256:
  `35d0b68908c90697f997543e0c604d4462b46abff7c4bcb07ba513dcc300c792`.
- Existing target-specific GDB: `xtensa-esp32s3-elf-gdb`, 14.2_20240403.
- Fresh 8 MB virtual flash contains only the built bootloader, partition table
  and app. No physical device, real SD image, recordings or private NVS is used.
- `-snapshot` prevents guest flash writes from persisting in the input image.
- QEMU initially could not load its SDL2 dependency. Setting the process-local
  `DYLD_LIBRARY_PATH=/opt/homebrew/opt/sdl2/lib` used the existing compatible SDL2;
  no Homebrew packages were installed or system library links changed.

## Exact blocking point

GDB on the unmodified execution showed CPU0 in:

```text
adc_oneshot_ll_get_event
read_cal_channel
adc_hal_self_calibration
adc_calc_hw_calibration_code
adc_hw_calibration
do_global_ctors
start_cpu0_default
```

`adc_ll.h:1006` waits for `SENS.sar_meas1_ctrl2.meas1_done_sar`.
CPU1 remains in `call_start_cpu1`. A 25-second breakpoint attempt did not reach
`app_main`. A separate diagnostic GDB forced return from the calibration frame
did not establish a working bypass: the serial log recorded an RTC software
reset, and a later capture showed the same ADC wait. This modified execution
is not counted as evidence for normal binary compatibility.

The firmware uses USB Serial/JTAG console output. The emulator's UART log
therefore supplies ROM boot messages; the GDB stack provides the app-startup
evidence. The generic `gdb-no-python` executable initially mismatched the S3
register packet; the target-specific GDB connected successfully.

Even after ADC, the official supported-feature list lacks GP SPI, I2C and I2S,
needed by our display/SD, TCA8418 keyboard and audio. QEMU's synthetic RGB
framebuffer is not an emulation of the existing ST7789 SPI display driver.
Do not treat adding a desktop window as a solution to these missing devices.

## Velxio findings

Public tree inspected at `351d677288b7b810d3cb46319450d603ddd9c044`.
README restricts partner boards including Cardputer ADV to the hosted catalog.
No Cardputer-named implementation was found in the recursive public tree.

`docs/BUILD-QEMU.md` explicitly says upstream `lcgamboa/qemu` is not a drop-in
replacement. Velxio uses a modified `esp32s3-picsimlab` machine and its own
S3 GPSPI device. The corresponding source archive is distributed through a
download endpoint using a personal license key. The guide links free personal
registration. No account was created, key obtained, cloud firmware upload made,
or purchase performed in this probe. A generic Docker install would not prove
local Cardputer support; Docker was also absent from this Mac's PATH.

## Velxio key and local execution follow-up

The owner obtained a free personal key and accepted the vendor's terms. Through
the browser's authenticated download links, the following files were obtained
and checked against the download catalog's SHA-256 values:

| Asset | Version / revision | SHA-256 |
| --- | --- | --- |
| libqemu-xtensa-macos-arm64.dylib | 1.2.10, Mach-O arm64 | 0bfa0a0dd9fd842ac9820fee8e5890bf4aba484607321f385c0c2894e32a4fe5 |
| esp32s3_rev0_rom.bin | 1.0.0 | b5c7090cc22efce51c1323cef31ca96fcd673a5b1d1b1017e219d393f2659913 |
| velxio-qemu-src-98580369.tar.gz | 2026-10-31 | 2ed11c89094bed93059c48981fd23e6a158274fc514e261a980004387d4140e8 |
| velxio-qemu-src-31ac3334.tar.gz | 2026-11-28 | 3e539ff1101e4859220e5f684cb9b5be9eb48d6477f2ba0467d63e400043db56 |

The older archive's README.VELXIO-SOURCE.md explicitly matches the downloaded
Mac library version 1.2.10. The newer source archive advertises 1.2.11 builds,
but the actual downloadable Mac Xtensa asset was still 1.2.10. Do not equate
the newest source archive with the downloaded library's revision.

Original downloads remain in the owner's Downloads folder. Working copies and
logs are under build/emulator-probe/velxio. No key was saved in project files,
printed in tool output or included in the documented commands. The key unlocks
downloads; this local loader does not validate or check in with the vendor.
The vendor distinguishes personal evaluation from commercial/CI use; deployment
and redistribution require their own source and license review.

macOS initially rejected dlopen of the quarantined, ad-hoc/linker-signed library.
Codesign verification passed. After explicit owner approval, only the working
copy's com.apple.quarantine attribute was removed. Original downloads and global
macOS security settings were left intact. The library then loaded successfully
and listed esp32s3-picsimlab among its machines.

The minimal loader in tools/velxio_qemu_loader.c invokes the library's inspected
qemu_init / qemu_main_loop / qemu_cleanup interface. Its initial equivalent
was compiled with clang and used for the following actual run:

```sh
clang -Wall -Wextra -Werror tools/velxio_qemu_loader.c \
  -o build/emulator-probe/velxio/loader
build/emulator-probe/velxio/loader \
  build/emulator-probe/velxio/libqemu-xtensa.dylib \
  -L build/emulator-probe/velxio -machine esp32s3-picsimlab \
  -drive file=build/emulator-probe/flash-reader.bin,if=mtd,format=raw \
  -snapshot -display none \
  -serial file:build/emulator-probe/velxio/serial.log \
  -monitor unix:build/emulator-probe/velxio/monitor.sock,server,nowait \
  -gdb tcp:127.0.0.1:1239 -S
```

The guest image is the same Reader binary and hash recorded above. A GDB
breakpoint hit app_main without ADC bypasses or any guest patch:

```text
Thread 1 hit Temporary breakpoint 1, app_main () at main.cpp:8931
#1 main_task
#2 vPortTaskWrapper
```

After resuming, GDB showed the new blocker:

```text
spi_hal_usr_is_done -> spi_device_polling_end -> spi_device_polling_transmit
-> poll_busy -> sdspi_host_start_command -> sdmmc_io_reset
-> sdmmc_card_init -> esp_vfs_fat_sdspi_mount -> initSd
-> ensureConfigDir -> loadConfig -> app_main
```

ESP-IDF 5.4.2's spi_ll_usr_is_done polls dma_int_raw.trans_done. Velxio's
hw/ssi/esp32s3_gpspi.c returns zero for both DMA_INT_RAW and DMA_INT_ST.
This is the observed SPI2/SD initialization blocker; an earlier conversational
attribution of that SD stall to SPI3 was incorrect. The newest downloaded
source revision 31ac3334 retains that zero-return implementation too.
Separately, our M5GFX display selects SPI3 while this machine instantiates only
GPSPI2. External ST7789 and TCA8418 models are not supplied by this loader.

Logs: velxio/gdb-boot.log records the app_main hit; velxio/gdb-app-state.log
records the SPI wait. No working display, keypress, audio or SD library has
been observed. The diagnostic runtime was stopped after inspection.

The next step is emulator development: implement correct SPI completion/status
semantics, account for DMA/interrupts, supply SPI3 and attach the real-board
display/keyboard models. New source builds must retain GPL notices and exact
patch provenance; a firmware-side skip is not binary-compatibility evidence.

## Reproduce the unmodified-binary Espressif probe

Runtime files and raw evidence are local ignored artifacts under
`build/emulator-probe/`; retain them separately if cleaning the build folder.

```sh
python3 tools/probe_qemu.py \
  --qemu build/emulator-probe/qemu/qemu/bin/qemu-system-xtensa \
  --gdb "$HOME/.espressif/tools/xtensa-esp-elf-gdb/14.2_20240403/xtensa-esp-elf-gdb/bin/xtensa-esp32s3-elf-gdb" \
  --output build/emulator-probe/repro
```

The probe builds its own virtual flash from `flasher_args.json`, waits a bounded
interval, captures GDB stacks and stops its QEMU process. It never opens a USB
device. Inspect `result.json`, `serial.log`, `gdb.log`, and `qemu.log`.
Command completion means the probe ran; it does not mean Launcher passed.
The saved script was executed successfully on this Mac: `gdb_exit=0`,
`observation=ADC_CALIBRATION_WAIT`, `launcher_image=NOT_OBSERVED`, and
`keyboard=NOT_TESTED`. It reproduced the original blocking stack and terminated
its virtual machine. Both the earlier interactive probe and this run were stopped.

## Next decision

The exact-binary route needs an expanded emulator: obtain and audit Velxio's
corresponding source plus the actual Cardputer peripheral implementation, or
implement ADC, SPI/ST7789 and I2C/TCA8418 support in a local QEMU fork. Confirm
8 MB flash/no PSRAM settings rather than using the hosted board's advertised
larger memory profile. This is additional emulator development, not firmware
installation or a configuration-only fix.

A desktop build of shared application code remains a separate possible route;
it must be labelled as such and cannot validate the original ESP32 binary.
The next successful milestone must demonstrate an actual Launcher frame and
a key changing its selection, with hashes and any guest modifications recorded.

## Sources

- [Official QEMU release](https://github.com/espressif/qemu/releases/tag/esp-develop-9.2.2-20261109).
- [Espressif supported features](https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/README.md).
- [S3 flash and run instructions](https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/esp32s3/README.md).
- [Velxio README at inspected revision](https://github.com/davidmonterocrespo24/velxio/blob/351d677288b7b810d3cb46319450d603ddd9c044/README.md).
- [Velxio modified-QEMU build guide](https://github.com/davidmonterocrespo24/velxio/blob/351d677288b7b810d3cb46319450d603ddd9c044/docs/BUILD-QEMU.md).
