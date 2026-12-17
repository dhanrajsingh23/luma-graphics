# Luma Graphics

**Draw pixels, make images, and explore ray tracing with a few lines of Python.**

Luma is a small CPU graphics library for learning and quick experiments. It needs Python 3.10 or newer and has no third-party runtime dependencies. You do not need a graphics card, a compiler, or a windowing toolkit.

> Luma currently renders into an image in memory. It is not a Vulkan wrapper and does not open a live window or use the GPU.

## Install

```console
python -m pip install luma-graphics
```

## Your first image

Create a file named `first_image.py`:

```python
from luma import Device, rgb

with Device(320, 200) as screen:
    with screen.frame():
        screen.clear(rgb(24, 32, 48))

        # Draw a blue frame around the image.
        blue = rgb(80, 180, 255)
        for x in range(20, 300):
            screen.pixel(x, 20, blue)
            screen.pixel(x, 179, blue)
        for y in range(20, 180):
            screen.pixel(20, y, blue)
            screen.pixel(299, y, blue)

    screen.save("first_image.png")

print("Saved first_image.png")
```

Run it:

```console
python first_image.py
```

Open `first_image.png` with your usual image viewer.

## Render a 3D scene

Luma includes a path-traced room with soft light, shadows, diffuse bounce light, and a reflective sphere:

```python
from luma import Device

with Device(160, 100) as screen:
    screen.raytrace(samples=8, bounces=2, seed=42)
    screen.save("room.png")
```

More samples reduce image noise; more bounces add indirect light and reflections. Both take longer, especially at larger image sizes. Start small (for example, 160×100 with 4–8 samples) and increase quality once the scene looks right. The `seed` makes a render repeatable.

## The frame idea

Drawing commands belong inside a frame. The `with` form closes the frame for you, including when Python raises an error:

```python
with screen.frame():
    screen.clear(rgb(0, 0, 0))
    screen.pixel(10, 10, rgb(255, 255, 0))
```

You can also manage the frame yourself with `screen.begin()` and `screen.end()`. Calling a drawing command outside a frame raises `StateError`.

The device itself is also a context manager. `with Device(...) as screen:` releases its framebuffer when the block ends.

## Color and coordinates

Use `rgb(red, green, blue)` for an opaque color or `rgba(red, green, blue, alpha)` for all four channels. Each channel is an integer from 0 to 255. The first pixel is at `(0, 0)` in the top-left corner. Coordinates outside the image raise `IndexError`.

## Save or inspect the pixels

```python
screen.save("picture.png")  # PNG
screen.save("picture.ppm")  # PPM, supported by many image tools
```

`screen.pixels` gives a read-only, row-major view of packed 32-bit colors. Each pixel uses `0xAABBGGRR` integer packing (RGBA bytes on little-endian computers).

## Small API reference

- `Device(width, height)` — create a framebuffer; each dimension must be from 1 to 8192.
- `screen.frame()` — safely open and close a drawing frame.
- `screen.clear(color)` — fill the image with one color.
- `screen.pixel(x, y, color)` — write one pixel inside a frame.
- `screen.raytrace(samples=4, bounces=2, seed=1)` — render the built-in scene; this manages its own frame.
- `screen.save(path)` — save `.png` or `.ppm` after a frame ends.
- `screen.pixels` — read-only row-major pixel view.
- `screen.close()` — release the framebuffer; also called when the device context exits.
- `rgb(r, g, b)` / `rgba(r, g, b, a)` — pack color channels.

## Common hiccups

- **`ModuleNotFoundError: No module named 'luma'`** — install with `python -m pip install luma-graphics`.
- **`StateError` while drawing** — put `clear()` and `pixel()` calls inside `with screen.frame():`.
- **The render looks noisy** — raise `samples`, or use a smaller image while experimenting.
- **Saving says the format is unsupported** — use a `.png` or `.ppm` file extension.

## Project details

Luma is an educational CPU renderer. Its path tracer is written in Python for accessibility, so it is slower than compiled renderers. The repository also contains an optional x86 assembly/C prototype, but the Python package does not compile or load that native code.

## License

MIT. See [`LICENSE`](LICENSE).
