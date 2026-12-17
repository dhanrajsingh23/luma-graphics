# Luma Graphics

Draw images and render a small 3D scene with Python. Luma works on the CPU by
default. You can install its optional GPU renderer for faster path tracing.

## 1. Install

For the basic library:

```bash
python -m pip install luma-graphics
```

For GPU rendering, install the GPU extra instead:

```bash
python -m pip install "luma-graphics[gpu]"
```

GPU rendering needs a graphics card and an installed driver that supports
OpenGL 4.3 or newer. If that is unavailable, use `backend="cpu"`.

## 2. Render a picture

Save this as `hello_luma.py` and run `python hello_luma.py`:

```python
from luma import Device

with Device(320, 200) as image:
    image.raytrace(samples=8, bounces=3, backend="gpu")
    image.save("room.png")

print("Saved room.png")
```

Change `backend="gpu"` to `backend="cpu"` to use the CPU renderer. The GPU
option is for path tracing; drawing pixels and saving images works the same
either way. Higher `samples` means less noise, and higher `bounces` adds more
indirect light and reflections. Both make rendering take longer.

## Draw pixels

```python
from luma import Device, rgb

with Device(160, 100) as image:
    with image.frame():
        image.clear(rgb(25, 35, 55))
        image.pixel(80, 50, rgb(255, 220, 80))
    image.save("pixel.png")
```

Coordinates start at `(0, 0)` in the top-left corner. Put drawing commands
inside `image.frame()`. Save as `.png` or `.ppm`.

## Quick reference

- `Device(width, height)` creates an image buffer.
- `image.frame()` opens and closes a drawing frame safely.
- `image.clear(color)` fills the image; `image.pixel(x, y, color)` sets one pixel.
- `image.raytrace(samples=4, bounces=2, seed=1, backend="cpu")` renders the demo room.
- `image.save("picture.png")` writes the image to disk.
- `rgb(r, g, b)` and `rgba(r, g, b, a)` make colors. Channel values range from 0 to 255.

## If something goes wrong

- **`No module named 'luma'`**: install with `python -m pip install luma-graphics`.
- **GPU support or OpenGL error**: install `python -m pip install "luma-graphics[gpu]"`, update your graphics driver, or switch to `backend="cpu"`.
- **Drawing state error**: put `clear()` and `pixel()` inside `with image.frame():`.
- **Noisy render**: increase `samples`, or render a smaller image first.

Luma needs Python 3.10 or newer. GPU support uses an OpenGL compute shader and
ModernGL; the CPU renderer has no third-party runtime dependencies. The included
x86 assembly/C files are learning prototypes and are not loaded by this Python
package. Luma is MIT licensed; see [`LICENSE`](LICENSE).
