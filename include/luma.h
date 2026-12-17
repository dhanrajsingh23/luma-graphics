#ifndef LUMA_H
#define LUMA_H
#include <stdint.h>

/* Luma Graphics API: tiny x86 assembly framebuffer API (MinGW cdecl ABI).
   Pixel values are packed little-endian RGBA: R in bits 0..7, A in 24..31. */
typedef struct LG_Device LG_Device;
typedef uint32_t LG_Color;
#define LG_RGBA(r,g,b,a) ((LG_Color)(uint8_t)(r) | ((LG_Color)(uint8_t)(g)<<8) | ((LG_Color)(uint8_t)(b)<<16) | ((LG_Color)(uint8_t)(a)<<24))
#define LG_RGB(r,g,b) LG_RGBA((r),(g),(b),255)

LG_Device *lg_device_create(int32_t width, int32_t height);
void lg_device_destroy(LG_Device *device);
int32_t lg_begin(LG_Device *device);
int32_t lg_end(LG_Device *device);
int32_t lg_clear(LG_Device *device, LG_Color color);
int32_t lg_pixel(LG_Device *device, int32_t x, int32_t y, LG_Color color);
int32_t lg_width(const LG_Device *device);
int32_t lg_height(const LG_Device *device);
const LG_Color *lg_pixels(const LG_Device *device); /* read-only width*height map */

/* Render the built-in physically based scene into an open Luma frame.
   samplesPerPixel: 1..256; bounceLimit: 1..12; seed: deterministic RNG seed. */
int32_t lg_raytrace(LG_Device *device, int32_t samplesPerPixel,
                    int32_t bounceLimit, uint32_t seed);

/* Presenting is deliberately host-controlled: the example exports PPM.
   A future GPU backend can implement this same API without changing callers. */
#endif
