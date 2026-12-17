# Luma Graphics API (assembly prototype)

## Python library

The repository also ships `luma-graphics`, a dependency-free Python package with the same framebuffer and frame lifecycle. The Python package is pure Python and works independently of the optional MinGW assembly demo.

```powershell
python -m pip install .
python examples/python_raytrace.py
```

```python
from luma import Device, rgb

with Device(640, 360) as gpu:
    with gpu.frame():
        gpu.clear(rgb(18, 24, 38))
        gpu.pixel(200, 120, rgb(64, 170, 255))
    gpu.save("frame.png")

    # The path tracer manages its own frame.
    gpu.raytrace(samples=8, bounces=3, seed=42)
    gpu.save("room.png")
```

`Device.frame()` closes the frame even if the drawing block exits with an exception. `Device.pixels` returns a read-only row-major view of packed 32-bit pixels. `Device.save()` writes PNG or PPM using only the Python standard library. The Python ray tracer uses the built-in area-lit room scene; start around 160×100 and 4–8 samples per pixel for responsive renders. Higher resolutions and sample counts take longer in pure Python.

Package metadata and sources are in `pyproject.toml` and `luma/`.

Luma is a small, easy-to-call graphics API implemented in x86 GNU assembly for the MinGW cdecl ABI. Its starter backend is a CPU framebuffer, so it builds with 32-bit MinGW GCC and needs no GPU SDK. Applications get an opaque device handle and a short frame lifecycle:

```c
LG_Device *device = lg_device_create(1280, 720);
lg_begin(device);
lg_clear(device, LG_RGB(20, 30, 50));
lg_pixel(device, 200, 120, LG_RGB(255, 80, 40));
lg_end(device);
/* consume lg_pixels(device), or add a backend-specific present/export call */
lg_device_destroy(device);
```

## Build and run

Install MinGW GCC for Windows, then from PowerShell:

```powershell
./build.ps1
./luma-demo.exe
./luma-raytrace.exe
```

The simple pixel sample writes `luma-demo.ppm`. The path tracer writes `luma-raytrace.ppm`. Open either with an image viewer that supports PPM, or convert with ImageMagick: `magick luma-raytrace.ppm luma-raytrace.png`.

## API calls

- `lg_device_create(width, height)` allocates an opaque device and RGBA framebuffer. Dimensions are limited to 1..8192.
- `lg_begin(device)` and `lg_end(device)` mark a frame. Nested begin calls and unmatched end calls return `-1`.
- `lg_clear(device, color)` fills the framebuffer quickly using SIMD stores.
- `lg_pixel(device, x, y, color)` writes one in-bounds pixel; bad state or coordinates return `-1`.
- `lg_width`, `lg_height`, and `lg_pixels` query the framebuffer. The pixel pointer is read-only to callers and remains valid until device destruction.
- `lg_raytrace(device, samplesPerPixel, bounceLimit, seed)` renders a built-in lit room into the framebuffer and closes the frame. It performs Monte Carlo path tracing with a sampled area light, soft shadows, diffuse indirect bounces, a rough metal reflection, tone mapping, and a small reconstruction filter. Seed makes the result repeatable. Limits: 1..256 samples and 1..12 bounces. The sample uses 256 samples per pixel and 2 bounces.
- `lg_device_destroy(device)` frees its resources.

Colors use `LG_RGB` / `LG_RGBA`. In memory, channels are byte ordered R, G, B, A. Return value `0` means success and `-1` means invalid state/arguments for frame operations.

## Scope

This is an assembly-first API prototype, not a Vulkan implementation and not a GPU driver. Device management, frame-state operations, clear, and pixel operations are implemented in x86 assembly. The path-tracing math is a separate C renderer that writes to Luma's framebuffer through its public API. The current backend runs on the CPU and saves images from the host program; a production graphics API would still need a window/presentation layer, general scene and material resources, synchronization, a GPU backend, and broader validation.

## Files

- `include/luma.h` — C ABI declarations and color helpers
- `src/luma.S` — x86 assembly implementation
- `src/raytrace.c` — Monte Carlo path-tracing renderer
- `examples/hello.c` — minimal drawing program and PPM export
- `examples/raytrace.c` — path-traced room sample and PPM export
- `build.ps1` — MinGW build command
