#include "luma.h"
#include <stdio.h>

static int save_ppm(const char *path, const LG_Device *d) {
    FILE *f=fopen(path,"wb");
    if(!f)return 0;
    int w=lg_width(d),h=lg_height(d);
    fprintf(f,"P6\n%d %d\n255\n",w,h);
    const LG_Color *pixels=lg_pixels(d);
    for(int i=0;i<w*h;++i) {
        unsigned char rgb[3]={(unsigned char)pixels[i],(unsigned char)(pixels[i]>>8),(unsigned char)(pixels[i]>>16)};
        fwrite(rgb,1,3,f);
    }
    fclose(f);
    return 1;
}

int main(void) {
    LG_Device *device=lg_device_create(480,300);
    if(!device) { fputs("Could not allocate Luma framebuffer.\n",stderr); return 1; }
    puts("Path tracing a lit room (480x300, 256 samples per pixel, 2 bounces)...");
    if(lg_raytrace(device,256,2,0x4c554d41u)!=0) {
        lg_device_destroy(device); fputs("Ray tracing failed.\n",stderr); return 2;
    }
    if(!save_ppm("luma-raytrace.ppm",device)) {
        lg_device_destroy(device); fputs("Could not save image.\n",stderr); return 3;
    }
    lg_device_destroy(device);
    puts("Wrote luma-raytrace.ppm");
    return 0;
}
