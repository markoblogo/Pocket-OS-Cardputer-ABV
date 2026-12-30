"""Generate the two OTA selection sectors for migration, without device access."""
import binascii
import struct

SECTOR = 4096
SLOT_BYTES = 0x200000
SLOT_0 = 0x10000
SLOT_1 = SLOT_0 + SLOT_BYTES
VOICE = SLOT_1 + SLOT_BYTES


def selection():
    # ESP-IDF bootloader_support/esp_flash_partitions.h and app_update/otatool.py
    # Slot 0 already worked on the device. Slot 1 gets one trial boot.
    def record(seq, state):
        crc = binascii.crc32(struct.pack('<I', seq), 0xffffffff)
        head = struct.pack('<I20sII', seq, b'\xff' * 20, state, crc)
        return head.ljust(SECTOR, b'\xff')
    return record(1, 2) + record(2, 0)
