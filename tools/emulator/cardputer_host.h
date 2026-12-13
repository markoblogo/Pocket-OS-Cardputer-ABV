/* Pocket OS diagnostic host peripherals, GPL-2.0-or-later.
 * Included by QEMU system/main.c only in the local patched build.
 * Models ST7789 and TCA8418; never substitutes firmware application logic.
 */
#include "qemu/timer.h"
#include "hw/i2c/i2c.h"
#include "exec/cpu-common.h"

extern void qemu_picsimlab_register_callbacks(void *);
extern void qemu_picsimlab_set_pin(int, int);

/* Emulator-only sector mailbox; the guest cannot choose host paths. */
#include "exec/address-spaces.h"
#include "exec/memory.h"
#include <fcntl.h>
#include <unistd.h>
static int pocket_sd_fd=-1;
static uint32_t pocket_sd_count,pocket_sd_sector,pocket_sd_error;
static uint8_t pocket_sd_buffer[512];
static char pocket_music_name[64];
static unsigned pocket_music_playing,pocket_music_volume=180;
static uint32_t pocket_ui_screen=0xffffffff,pocket_ui_launcher;
static MemoryRegion pocket_sd_region;
static uint64_t pocket_sd_read(void* opaque,hwaddr at,unsigned size){
 if(at==0)return pocket_sd_fd>=0?0x504f434b:0;
 if(at==4)return pocket_sd_count;if(at==8)return pocket_sd_sector;if(at==16)return pocket_sd_error;
 if(at>=0x100&&at+size<=0x300)return ldl_le_p(pocket_sd_buffer+at-0x100);
 return 0;
}
static void pocket_sd_write(void* opaque,hwaddr at,uint64_t value,unsigned size){
 if(at>=0x100&&at+size<=0x300){stl_le_p(pocket_sd_buffer+at-0x100,value);return;}
 if(at==20){pocket_ui_screen=value;return;}if(at==24){pocket_ui_launcher=value;return;}
 if(at==8){pocket_sd_sector=value;return;}if(at!=12)return;
 if(value==4){
  bool valid=false;
  for(unsigned i=0;i<64;i++){unsigned char c=pocket_sd_buffer[i];if(!c){valid=i>0;break;}if(!g_ascii_isalnum(c)&&c!='_'&&c!='-'&&c!='.')break;}
  if(valid){memcpy(pocket_music_name,pocket_sd_buffer,63);pocket_music_name[63]=0;pocket_music_playing=1;}return;
 }
 if(value==5){pocket_music_volume=MIN(pocket_sd_sector,255);return;}
 if(value==6){pocket_music_playing=0;return;}
 pocket_sd_error=1;if(pocket_sd_fd<0)return;
 if(value==3){pocket_sd_error=fsync(pocket_sd_fd)!=0;return;}
 if(pocket_sd_sector>=pocket_sd_count)return;
 off_t offset=(off_t)pocket_sd_sector*512;
 if(value==1)pocket_sd_error=pread(pocket_sd_fd,pocket_sd_buffer,512,offset)!=512;
 else if(value==2)pocket_sd_error=pwrite(pocket_sd_fd,pocket_sd_buffer,512,offset)!=512;
}
static const MemoryRegionOps pocket_sd_ops={.read=pocket_sd_read,.write=pocket_sd_write,.endianness=DEVICE_LITTLE_ENDIAN,.valid={.min_access_size=4,.max_access_size=4},.impl={.min_access_size=4,.max_access_size=4}};
static void pocket_media_prepare(void){
 const char* image=getenv("POCKET_SD_IMAGE");if(!image)return;
 pocket_sd_fd=open(image,O_RDWR|O_NOFOLLOW);if(pocket_sd_fd<0)return;
 off_t size=lseek(pocket_sd_fd,0,SEEK_END);
 if(size<1024*1024||size%512||size>1024LL*1024*1024){close(pocket_sd_fd);pocket_sd_fd=-1;return;}
 pocket_sd_count=size/512;
 memory_region_init_io(&pocket_sd_region,NULL,&pocket_sd_ops,NULL,"pocket.virtual-sd",0x1000);
 memory_region_add_subregion(get_system_memory(),0x600f0000,&pocket_sd_region);
}

static const char *pocket_dir;
static short pocket_pins[50];
static uint8_t pocket_gpio[49];
static uint16_t pocket_pixels[320][320];
static unsigned pocket_cmd, pocket_argc, pocket_args[4], pocket_madctl;
static unsigned pocket_x0, pocket_x1, pocket_y0, pocket_y1, pocket_x, pocket_y;
static int pocket_hi = -1;
static bool pocket_dirty;
static bool pocket_go_down;
static unsigned pocket_go_reads;
static int64_t pocket_go_began, pocket_go_seen, pocket_last_gpio_read;
static unsigned long pocket_go_sampled_clicks;
static unsigned long pocket_frames, pocket_spi_bytes, pocket_keys;
static uint8_t pocket_regs[256], pocket_reg, pocket_fifo[256];
static unsigned pocket_head, pocket_tail;
static bool pocket_reg_next;
static QEMUTimer *pocket_timer;
static long pocket_input_pos;
static struct { unsigned seq, row, col, down; int64_t at; } pocket_events[32];
static unsigned pocket_delivered;
static void pocket_key_observed(unsigned row, unsigned col, unsigned down)
{
    unsigned slot = pocket_delivered++ % 32;
    pocket_events[slot].seq = pocket_delivered;
    pocket_events[slot].row = row; pocket_events[slot].col = col;
    pocket_events[slot].down = down;
    pocket_events[slot].at = qemu_clock_get_ms(QEMU_CLOCK_REALTIME);
}


static void pocket_write_pin(int pin, int value)
{
    if (pin >= 1 && pin <= 49) pocket_gpio[pin - 1] = !!value;
}
static void pocket_dir_pin(int pin, int value)
{
    /* S3 GPIO_IN read synchronization, not a bypass of M5Unified's button logic. */
    if (pin == -1 && value == -1) {
        int64_t now = qemu_clock_get_ms(QEMU_CLOCK_REALTIME);
        if (pocket_go_down) {
            pocket_go_reads++;
            if (now - pocket_last_gpio_read > 50 ||
                (pocket_go_reads >= 2 && now - pocket_go_began >= 80)) pocket_go_seen = now;
        }
        pocket_last_gpio_read = now;
    }
}
static void pocket_uart(uint8_t id, uint8_t value) { }

/* ST7789 has 240x320 physical RAM. MADCTL changes the addressing of writes,
 * not the orientation of the physical glass or previously written pixels. */
static void pocket_store_pixel(unsigned x, unsigned y, uint16_t color)
{
    if (pocket_madctl & 0x20) { unsigned t = x; x = y; y = t; }
    if (x >= 240 || y >= 320) return;
    if (pocket_madctl & 0x40) x = 239 - x;
    if (pocket_madctl & 0x80) y = 319 - y;
    pocket_pixels[y][x] = color;
    pocket_dirty = true;
}

static uint8_t pocket_spi(uint8_t id, uint16_t event)
{
    uint8_t value = event >> 8;
    if ((event & 255) || pocket_gpio[37]) return 0xff;
    pocket_spi_bytes++;
    if (!pocket_gpio[34]) {
        pocket_cmd = value;
        pocket_argc = 0;
        pocket_hi = -1;
        if (value == 0x2c) { pocket_x = pocket_x0; pocket_y = pocket_y0; }
    } else if (pocket_cmd == 0x2a || pocket_cmd == 0x2b) {
        pocket_args[pocket_argc++ % 4] = value;
        if (pocket_argc == 4) {
            unsigned start = pocket_args[0] * 256 + pocket_args[1];
            unsigned end = pocket_args[2] * 256 + pocket_args[3];
            if (pocket_cmd == 0x2a) { pocket_x0 = start; pocket_x1 = end; }
            else { pocket_y0 = start; pocket_y1 = end; }
        }
    } else if (pocket_cmd == 0x36) {
        pocket_madctl = value;
    } else if (pocket_cmd == 0x2c) {
        if (pocket_hi < 0) pocket_hi = value;
        else {
            pocket_store_pixel(pocket_x, pocket_y, (pocket_hi << 8) | value);
            pocket_hi = -1;
            if (++pocket_x > pocket_x1) { pocket_x = pocket_x0; if (++pocket_y > pocket_y1) pocket_y = pocket_y0; }
        }
    }
    return pocket_cmd == 0x04 ? 0x85 : 0xff;
}

static int pocket_i2c(uint8_t id, uint8_t addr, uint16_t event)
{
    if (addr != 0x34) return 1;
    unsigned type = event & 255;
    if (type == I2C_START_SEND) pocket_reg_next = true;
    if (type == I2C_NACK + 1) {
        uint8_t value = event >> 8;
        if (pocket_reg_next) { pocket_reg = value; pocket_reg_next = false; }
        else { pocket_regs[pocket_reg++] = value; }
    }
    if (type == I2C_NACK + 2) {
        if (pocket_reg == 3) return (pocket_tail - pocket_head) & 15;
        if (pocket_reg == 4) {
            if (pocket_head == pocket_tail) return 0;
            uint8_t code = pocket_fifo[pocket_head++ % 256];
            unsigned raw = (code & 127) - 1;
            unsigned matrix_row = raw / 10, matrix_col = raw % 10;
            pocket_key_observed(matrix_col % 4, matrix_row * 2 + (matrix_col > 3), !!(code & 128));
            return code;
        }
        return pocket_regs[pocket_reg++];
    }
    return 0;
}

static void pocket_tick(void *opaque)
{
    char path[PATH_MAX], tmp[PATH_MAX];
    snprintf(path, sizeof(path), "%s/input.txt", pocket_dir);
    FILE *input = fopen(path, "r");
    if (input) {
        fseek(input, pocket_input_pos, SEEK_SET);
        unsigned row, col, pressed;
        long before_event = ftell(input);
        /* One physical event per 40ms so the guest can observe modifiers. */
        if (fscanf(input, "%u %u %u\n", &row, &col, &pressed) == 3) {
            if (row == 4 && col == 0 && pressed < 2) {
                int64_t now = qemu_clock_get_ms(QEMU_CLOCK_REALTIME);
                if (!pressed && pocket_go_down && !pocket_go_seen && now - pocket_go_began < 3000) {
                    /* A fixed 40ms host pulse can disappear between slow guest frames.
                     * Hold a tap until the firmware has sampled the real GPIO. */
                    fseek(input, before_event, SEEK_SET);
                } else {
                    if (pressed) {
                        pocket_go_began = now; pocket_go_seen = 0; pocket_go_reads = 0;
                    } else if (pocket_go_seen) pocket_go_sampled_clicks++;
                    pocket_go_down = pressed;
                    qemu_picsimlab_set_pin(1, !pressed);
                    pocket_key_observed(4, 0, pressed);
                    pocket_keys++;
                }
            } else if (row < 4 && col < 14 && pressed < 2 && pocket_tail - pocket_head < 10) {
                unsigned code = (col / 2) * 10 + row + (col % 2) * 4 + 1;
                pocket_fifo[pocket_tail++ % 256] = code | (pressed ? 128 : 0);
                pocket_keys++;
            }
        }
        pocket_input_pos = ftell(input);
        fclose(input);
    }
    if (pocket_dirty) {
        snprintf(path, sizeof(path), "%s/frame.ppm", pocket_dir);
        snprintf(tmp, sizeof(tmp), "%s/frame.tmp", pocket_dir);
        FILE *out = fopen(tmp, "wb");
        if (out) {
            fprintf(out, "P6\n240 135\n255\n");
            for (unsigned y = 0; y < 135; y++) {
                for (unsigned x = 0; x < 240; x++) {
                    unsigned px = 186 - y, py = x + 40;
                    uint16_t c = pocket_pixels[py][px];
                    uint8_t rgb[3] = { ((c >> 11) & 31) * 255 / 31,
                        ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31 };
                    if (pocket_madctl & 8) { uint8_t r = rgb[0]; rgb[0] = rgb[2]; rgb[2] = r; }
                    fwrite(rgb, 1, 3, out);
                }
            }
            fclose(out);
            rename(tmp, path);
            pocket_frames++;
            pocket_dirty = false;
        }
    }
    snprintf(path, sizeof(path), "%s/state.json", pocket_dir);
    snprintf(tmp, sizeof(tmp), "%s/state.tmp", pocket_dir);
    FILE *state = fopen(tmp, "w");
    if (state) {
        fprintf(state, "{\"ui_screen\":%u,\"ui_launcher_index\":%u,\"frames\":%lu,\"spi_bytes\":%lu,\"key_events\":%lu,\"go_sampled_clicks\":%lu,\"madctl\":%u,\"window\":[%u,%u,%u,%u],\"keys\":[",
            pocket_ui_screen,pocket_ui_launcher,pocket_frames, pocket_spi_bytes, pocket_keys, pocket_go_sampled_clicks, pocket_madctl,
            pocket_x0, pocket_y0, pocket_x1, pocket_y1);
        unsigned start = pocket_delivered > 32 ? pocket_delivered - 32 : 0;
        for (unsigned n = start; n < pocket_delivered; n++) {
            unsigned slot = n % 32;
            fprintf(state, "%s{\"seq\":%u,\"row\":%u,\"col\":%u,\"down\":%u,\"at\":%" PRId64 "}",
                n > start ? "," : "", pocket_events[slot].seq, pocket_events[slot].row,
                pocket_events[slot].col, pocket_events[slot].down, pocket_events[slot].at);
        }
        fprintf(state, "],\"music\":{\"playing\":%u,\"volume\":%u,\"file\":\"%s\",\"source\":\"host_media_output\"}}\n",pocket_music_playing,pocket_music_volume,pocket_music_name);
        fclose(state);
        rename(tmp, path);
    }
    timer_mod(pocket_timer, qemu_clock_get_ms(QEMU_CLOCK_REALTIME) + 40);
}

static void pocket_prepare(void)
{
    pocket_dir = getenv("POCKET_EMULATOR_DIR");
    if (!pocket_dir) return;
    pocket_pins[0] = 49;
    for (int i = 0; i < 49; i++) pocket_pins[i + 1] = i;
    pocket_gpio[37] = 1;
    struct {
        void (*write_pin)(int, int);
        void (*dir_pin)(int, int);
        int (*i2c)(uint8_t, uint8_t, uint16_t);
        uint8_t (*spi)(uint8_t, uint16_t);
        void (*uart)(uint8_t, uint8_t);
        const short *pins;
        void (*rmt)(uint8_t, uint32_t, uint32_t);
        void (*matrix)(int, int);
        void (*batch)(uint8_t, const uint8_t *, int);
    } callbacks = { pocket_write_pin, pocket_dir_pin, pocket_i2c, pocket_spi,
        pocket_uart, pocket_pins, NULL, NULL, NULL };
    qemu_picsimlab_register_callbacks(&callbacks);
}

static void pocket_start(void)
{
    pocket_media_prepare();
    if (!pocket_dir) return;
    qemu_picsimlab_set_pin(1, 1); /* BtnG0 released */
    qemu_picsimlab_set_pin(9, 1); /* ADV I2C pull-ups */
    qemu_picsimlab_set_pin(10, 1);
    pocket_timer = timer_new_ms(QEMU_CLOCK_REALTIME, pocket_tick, NULL);
    timer_mod(pocket_timer, qemu_clock_get_ms(QEMU_CLOCK_REALTIME) + 40);
}

/* Direct physical MMIO test, after the machine has finished realizing devices. */
static void pocket_spi_reg_write(hwaddr addr, uint32_t value)
{
    uint8_t bytes[4]; stl_le_p(bytes, value);
    cpu_physical_memory_write(addr, bytes, 4);
}
static uint32_t pocket_spi_reg_read(hwaddr addr)
{
    uint8_t bytes[4]; cpu_physical_memory_read(addr, bytes, 4);
    return ldl_le_p(bytes);
}
static void pocket_spi_selftest(void)
{
    for (unsigned bus = 0; bus < 2; bus++) {
        hwaddr base = bus ? 0x60025000 : 0x60024000;
        pocket_spi_reg_write(base + 0x38, 0xffffffff);
        pocket_spi_reg_write(base + 0x34, 0);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x3c), ==, 0);
        pocket_spi_reg_write(base + 0x10, 1U << 27);
        pocket_spi_reg_write(base + 0x1c, 7);
        pocket_spi_reg_write(base, 1U << 24);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x3c), ==, 1U << 12);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x40), ==, 0);
        pocket_spi_reg_write(base + 0x34, 1U << 12);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x40), ==, 1U << 12);
        pocket_spi_reg_write(base + 0x38, 1);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x3c), ==, 1U << 12);
        pocket_spi_reg_write(base + 0x38, 1U << 12);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x3c), ==, 0);
        g_assert_cmphex(pocket_spi_reg_read(base + 0x40), ==, 0);
    }
    puts("SPI2_SPI3_COMPLETION_MASK_W1C_PASS");
    pocket_madctl = 0x6c;
    pocket_store_pixel(40, 53, 0x1234);
    g_assert_cmphex(pocket_pixels[40][186], ==, 0x1234);
    pocket_store_pixel(279, 187, 0x5678);
    g_assert_cmphex(pocket_pixels[279][52], ==, 0x5678);
    pocket_madctl = 8;
    pocket_store_pixel(52, 40, 0xabcd);
    g_assert_cmphex(pocket_pixels[40][52], ==, 0xabcd);
    pocket_madctl = 0xdc;
    pocket_store_pixel(52, 40, 0xef01);
    g_assert_cmphex(pocket_pixels[279][187], ==, 0xef01);
    puts("ST7789_PHYSICAL_ROTATION_PASS");
}

static void pocket_input_selftest(void)
{
    for (unsigned row = 0; row < 4; row++) {
        for (unsigned col = 0; col < 14; col++) {
            uint8_t raw = (col / 2) * 10 + row + (col % 2) * 4 + 1;
            for (unsigned down = 0; down < 2; down++) {
                pocket_reg = 4; pocket_head = 0; pocket_tail = 1;
                pocket_fifo[0] = raw | (down ? 128 : 0);
                g_assert_cmpint(pocket_i2c(1, 0x34, I2C_NACK + 2), ==, pocket_fifo[0]);
                unsigned slot = (pocket_delivered - 1) % 32;
                g_assert_cmpuint(pocket_events[slot].row, ==, row);
                g_assert_cmpuint(pocket_events[slot].col, ==, col);
                g_assert_cmpuint(pocket_events[slot].down, ==, down);
            }
        }
    }
    pocket_go_down = true;
    int64_t now = qemu_clock_get_ms(QEMU_CLOCK_REALTIME);
    pocket_go_began = now - 100; pocket_last_gpio_read = now - 100;
    pocket_go_seen = 0; pocket_go_reads = 0;
    pocket_dir_pin(-1, -1);
    g_assert_cmpint(pocket_go_seen, >, 0);
    pocket_go_down = false;
    puts("KEYBOARD_56_GPIO_GO_PASS");
}

static void pocket_storage_selftest(void)
{
    pocket_media_prepare();
    g_assert_cmphex(pocket_sd_read(NULL,0,4),==,0x504f434b);
    uint8_t original[512];
    pocket_sd_write(NULL,8,0,4);pocket_sd_write(NULL,12,1,4);
    g_assert_cmpuint(pocket_sd_error,==,0);memcpy(original,pocket_sd_buffer,512);
    memset(pocket_sd_buffer,0x5a,512);pocket_sd_write(NULL,12,2,4);
    memset(pocket_sd_buffer,0,512);pocket_sd_write(NULL,12,1,4);
    g_assert_cmpuint(pocket_sd_buffer[0],==,0x5a);
    g_assert_cmpuint(pocket_sd_buffer[511],==,0x5a);
    pocket_sd_write(NULL,8,pocket_sd_count,4);pocket_sd_write(NULL,12,1,4);
    g_assert_cmpuint(pocket_sd_error,==,1);
    memcpy(pocket_sd_buffer,original,512);pocket_sd_write(NULL,8,0,4);pocket_sd_write(NULL,12,2,4);pocket_sd_write(NULL,12,3,4);
    puts("VIRTUAL_FAT_SECTOR_READ_WRITE_BOUNDS_PASS");
}
