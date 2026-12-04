/* Local diagnostic loader for Velxio's version-pinned QEMU shared library.
 * No physical USB device or host license key is accessed by this program.
 * Usage: velxio-loader /path/to/libqemu-xtensa.dylib <QEMU arguments>
 */
#include <dlfcn.h>
#include <stdio.h>

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <QEMU library> [QEMU arguments]\n", argv[0]);
        return 2;
    }
    void *lib = dlopen(argv[1], RTLD_NOW | RTLD_GLOBAL);
    if (!lib) {
        fprintf(stderr, "%s\n", dlerror());
        return 3;
    }
    void (*init)(int, char **) = dlsym(lib, "qemu_init");
    int (*loop)(void) = dlsym(lib, "qemu_main_loop");
    void (*cleanup)(int) = dlsym(lib, "qemu_cleanup");
    if (!init || !loop || !cleanup) {
        fprintf(stderr, "Required QEMU entry points are missing\n");
        return 4;
    }
    init(argc - 1, argv + 1);
    int result = loop();
    cleanup(result);
    return result;
}
