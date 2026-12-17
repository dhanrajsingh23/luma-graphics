#include "luma.h"
#include <stdio.h>

/* Host-side export helper: the API core and draw calls live in assembly. */
static int save_ppm(const char *path, LG_Device *d, const LG_Color *pixels) {
    FILE *f = fopen(path, "wb");
    if (!f) return 0;
    fprintf(f, "P6\n%d %d\n255\n", lg_width(d), lg_height(d));
    for (int y = 0; y < lg_height(d); ++y) {
        for (int x = 0; x < lg_width(d); ++x) {
            LG_Color c = pixels[y * lg_width(d) + x];
            unsigned char rgb[3] = {(unsigned char)c, (unsigned char)(c >> 8), (unsigned char)(c >> 16)};
            fwrite(rgb, 1, 3, f);
        }
    }
    fclose(f);
    return 1;
}

int main(void) {
    LG_Device *gpu = lg_device_create(640, 360);
    if (!gpu) return 1;
    if (lg_begin(gpu) != 0 || lg_clear(gpu, LG_RGB(18, 24, 38)) != 0) {
        lg_device_destroy(gpu); return 2;
    }
    /* Color bars and a simple starburst, all written by the assembly pixel API. */
    for (int x = 80; x < 560; ++x) {
        lg_pixel(gpu, x, 90, LG_RGB(64, 170, 255));
        lg_pixel(gpu, x, 270, LG_RGB(255, 130, 70));
    }
    for (int y = 90; y <= 270; ++y) {
        lg_pixel(gpu, 80, y, LG_RGB(64, 170, 255));
        lg_pixel(gpu, 560, y, LG_RGB(255, 130, 70));
    }
    for (int i = 0; i < 160; ++i) {
        lg_pixel(gpu, 320 + i, 180 + i / 2, LG_RGB(120, 235, 170));
        lg_pixel(gpu, 320 - i, 180 + i / 2, LG_RGB(120, 235, 170));
        lg_pixel(gpu, 320 + i, 180 - i / 2, LG_RGB(120, 235, 170));
        lg_pixel(gpu, 320 - i, 180 - i / 2, LG_RGB(120, 235, 170));
    }
    if (lg_end(gpu) != 0 || !save_ppm("luma-demo.ppm", gpu, lg_pixels(gpu))) {
        lg_device_destroy(gpu); return 3;
    }
    lg_device_destroy(gpu);
    puts("Wrote luma-demo.ppm");
    return 0;
}
