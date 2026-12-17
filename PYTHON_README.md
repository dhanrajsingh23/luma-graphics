# Luma Graphics: complete guide

Luma is a small Python library for drawing pixels, saving images, and learning
how ray tracing works. Its API is designed to stay short: make a `Device`, draw
inside a frame, and save the result.

This guide explains the whole public Python API, how its state rules work, what
the built-in ray tracer renders, how to choose the CPU or GPU, and how to fix
common problems.

## Contents

1. [Install Luma](#1-install-luma)
2. [Your first image](#2-your-first-image)
3. [How a device and a frame work](#3-how-a-device-and-a-frame-work)
4. [Colors and pixels](#4-colors-and-pixels)
5. [Render the built-in 3D scene](#5-render-the-built-in-3d-scene)
6. [CPU and GPU backends](#6-cpu-and-gpu-backends)
7. [Save images and read pixels](#7-save-images-and-read-pixels)
8. [Complete API reference](#8-complete-api-reference)
9. [Errors and fixes](#9-errors-and-fixes)
10. [What Luma does and does not do](#10-what-luma-does-and-does-not-do)

## 1. Install Luma

Luma needs Python 3.10 or newer. The basic install has no third-party runtime
dependencies:

```console
python -m pip install luma-graphics
```

To use GPU path tracing, install the optional `gpu` extra:

```console
python -m pip install "luma-graphics[gpu]"
```

GPU rendering needs a graphics driver that exposes OpenGL 4.3 or newer. If your
computer has no supported GPU or driver, the CPU renderer still works. The GPU
extra is optional, so you do not need it for pixel drawing or CPU rendering.

To check the installed package version:

```python
import luma

print(luma.__version__)
```

## 2. Your first image

Create a file named `first_image.py`:

```python
from luma import Device, rgb

with Device(320, 200) as image:
    with image.frame():
        image.clear(rgb(24, 32, 48))

        blue = rgb(80, 180, 255)
        for x in range(20, 300):
            image.pixel(x, 20, blue)
            image.pixel(x, 179, blue)
        for y in range(20, 180):
            image.pixel(20, y, blue)
            image.pixel(299, y, blue)

    image.save("first_image.png")

print("Saved first_image.png")
```

Run it from the folder containing the file:

```console
python first_image.py
```

Open `first_image.png` with any image viewer. The `with Device(...)` line
creates the image buffer and releases it automatically when the indented block
ends. `image.frame()` marks the section where drawing commands are allowed.

## 3. How a device and a frame work

### Make a device

`Device(width, height)` creates an in-memory image with the requested width and
height in pixels. For example, `Device(640, 480)` creates a 640-by-480 image.
Each dimension must be an integer between 1 and 8192. Very large images need a
lot of memory; the maximum dimension is a limit, not a recommendation.

You can create a device directly:

```python
image = Device(320, 200)
try:
    with image.frame():
        image.clear(rgb(0, 0, 0))
    image.save("black.png")
finally:
    image.close()
```

Or use it as a context manager, as in the first example. A context manager
closes the device even when an error happens inside the block. After it is
closed, the framebuffer memory is released and normal device operations raise
`StateError`.

### Open and finish a frame

Drawing commands belong inside a frame. The easiest and safest form is:

```python
with image.frame():
    image.clear(rgb(0, 0, 0))
    image.pixel(10, 10, rgb(255, 255, 0))
```

The frame closes automatically when Python leaves the block, including when an
exception is raised. You may also control it directly:

```python
image.begin()
image.clear(rgb(0, 0, 0))
image.pixel(10, 10, rgb(255, 255, 0))
image.end()
```

`begin()` starts a frame and `end()` finishes it. Both return the same device,
so calls can be chained if desired. Only one frame can be open at a time.
`image.recording` tells you whether a frame is currently open.

`clear()` and `pixel()` require an open frame. `save()` requires that the frame
is already finished. The `raytrace()` method manages its own frame, so call it
only when no drawing frame is open.

## 4. Colors and pixels

### Make a color

Use `rgb(red, green, blue)` for an opaque color:

```python
sky = rgb(100, 180, 255)
```

Use `rgba(red, green, blue, alpha)` when you want to set all four channels:

```python
glass_blue = rgba(80, 160, 255, 128)
```

Each channel must be an integer from 0 to 255. `0` means none of that color; for
alpha, `0` means transparent. `255` means full color or fully opaque. `rgb()` is the same as
`rgba()` with alpha set to 255.

Alpha is kept in Luma's packed pixel values, but the current PNG and PPM writers
export RGB only. Saved files are therefore opaque; Luma does not blend
transparent pixels over a background.

Luma packs a color into one integer as `0xAABBGGRR`: alpha occupies the highest
byte, followed by blue, green, and red. This format means that on the usual
little-endian computer, the bytes in memory appear in RGBA order.

### Choose a pixel coordinate

The top-left corner is `(0, 0)`. `x` increases to the right and `y` increases
downward. For a 320-by-200 image, valid x coordinates are 0 through 319 and
valid y coordinates are 0 through 199. Asking for an out-of-range coordinate
raises `IndexError`.

`pixel(x, y, color)` changes one pixel. `clear(color)` fills every pixel with
the same color. Both are drawing operations and must be called inside a frame.

## 5. Render the built-in 3D scene

Luma includes one fixed demonstration room. It has colored side walls, a floor
and ceiling, a back wall, two spheres, and a rectangular ceiling light. The
renderer calculates soft shadows, direct light, diffuse bounce light, and a
slightly blurred reflection from one sphere. It saves the finished rendering
into the device's image buffer:

```python
from luma import Device

with Device(240, 150) as image:
    image.raytrace(samples=16, bounces=3, seed=7, backend="cpu")
    image.save("room.png")
```

`raytrace()` returns the same `Device`, so you can also write
`image.raytrace(...).save("room.png")` when you are not using a context block.

### Samples

`samples` is the number of camera rays calculated per pixel. More rays usually
make the image less grainy, but rendering takes longer. It must be an integer
from 1 to 256. Try 4 or 8 while learning, then raise it for a cleaner image.

### Bounces

`bounces` is the maximum number of times light can bounce from one surface to
another. More bounces can add more indirect light and reflection, and take
longer to calculate. It must be an integer from 1 to 12. A value of 1 is a
quick preview; 2 to 4 is a useful starting range.

### Seed

`seed` initializes the random sampling pattern. Reusing the same seed makes the
sampling repeatable on the same backend and setup. It must be an integer. CPU
and GPU output is not guaranteed to be pixel-for-pixel identical because their
random number generation and math differ.

### What the renderer does

For each sample, Luma sends a slightly different camera ray through a pixel and
checks where it hits the room, spheres, or ceiling light. It adds direct light
from several random points on the light panel, checks whether surfaces block
that light, then follows diffuse or reflective rays up to the bounce limit.
Luma averages the samples, applies a tone curve, and stores the resulting
colors in the image. The CPU renderer applies a small 3-by-3 smoothing filter
after rendering; the GPU renderer does not, so their images can have different
noise and detail even with the same settings.

## 6. CPU and GPU backends

Choose a path tracing backend with the `backend` argument:

```python
image.raytrace(backend="cpu")  # works without optional packages
image.raytrace(backend="gpu")  # uses the OpenGL compute-shader renderer
```

The default is `backend="cpu"`, so existing code continues to work without a
GPU. To select the GPU, install the optional dependency and make sure a
compatible graphics driver is installed:

```console
python -m pip install "luma-graphics[gpu]"
```

The GPU backend runs a compute shader and copies the finished pixels back into
the ordinary Luma image buffer. The output can therefore be saved with the same
`save()` method and inspected through `pixels`. Luma creates a standalone GPU
context during each GPU render; it does not create a game window or keep a
long-running graphics device open.

If GPU setup fails, Python raises `RuntimeError` with a message about the
missing dependency or OpenGL error. Install the `gpu` extra, update the graphics
driver, or change the call to `backend="cpu"`. Unknown backend names raise
`ValueError`.

## 7. Save images and read pixels

### Save a PNG or PPM

Call `save(path)` after drawing has finished:

```python
image.save("picture.png")
image.save("picture.ppm")
```

Luma chooses the file format from the filename extension, ignoring letter case.
PNG is suitable for most everyday use. PPM is a simple image format supported
by many image tools. Other extensions raise `ValueError`. Luma writes to the
path you provide; it does not create missing parent folders for you.

`save()` returns a `pathlib.Path` for the saved file. For example:

```python
saved_path = image.save("renders/room.png")
print(saved_path)
```

The `renders` folder must already exist.

### Inspect the image buffer

`image.pixels` returns a read-only, row-major memory view. Row-major means that
the pixels are ordered left to right across the first row, then left to right
across the second row, and so on. The number of elements equals
`width * height`. Each element is a packed `0xAABBGGRR` color integer.

For example, get the color at `(x, y)` like this:

```python
packed_color = image.pixels[y * image.width + x]
red = packed_color & 255
green = (packed_color >> 8) & 255
blue = (packed_color >> 16) & 255
alpha = (packed_color >> 24) & 255
```

The view is read-only: use `pixel()` inside a frame to change a pixel.

## 8. Complete API reference

Everything listed here is imported from the top-level `luma` package.

### `luma.__version__`

Text value with the installed package version, for example `"0.4.0"`.

### `luma.__all__`

List of public names re-exported by `from luma import *`: `Device`,
`LumaError`, `StateError`, `create_device`, `rgb`, and `rgba`.

### `Device(width, height)`

Create a blank image buffer and drawing device.

- **`width`**: number of horizontal pixels, integer from 1 to 8192.
- **`height`**: number of vertical pixels, integer from 1 to 8192.
- **Returns**: a `Device` object.
- **Raises**: `TypeError` for non-integer dimensions; `ValueError` for an
  out-of-range dimension; `MemoryError` if the buffer cannot be allocated.

The device supports `with Device(...) as image:`. Leaving the `with` block
closes the device automatically. A device you already created can also be used
as `with image:`; that form returns the same device and closes it on exit.

### `create_device(width, height)`

Convenience function that creates and returns a `Device`. It accepts the same
dimensions and raises the same errors as the constructor:

```python
from luma import create_device

image = create_device(320, 200)
```

### `image.begin()`

Open a drawing frame. Returns the same device. Raises `StateError` if the
device is closed or another frame is already open.

### `image.end()`

Close the current drawing frame. Returns the same device. Raises `StateError`
if no frame is open or the device has been closed.

### `image.frame()`

Return a context manager for a drawing frame. It calls `begin()` when entering
the block, yields the same device for use inside the block, and calls `end()`
when leaving it, including if the block raises an error. You can use it only
when another frame is not already open.

### `image.recording`

Read-only boolean property. It is `True` while a frame is open and `False`
otherwise.

### Device state at a glance

| Operation | Must be inside a frame? | Notes |
| --- | --- | --- |
| `clear()` | Yes | Replaces every pixel. |
| `pixel()` | Yes | Changes exactly one in-range pixel. |
| `raytrace()` | No; it opens its own | Close any drawing frame first. |
| `save()` | No; frame must be closed | Writes the current buffer. |
| Read `pixels` | No | Returns a read-only view. |
| `close()` | No | Releases the buffer and ends an open frame. |

### `image.clear(color)`

Fill the whole image with `color`. The color is a packed integer, usually made
with `rgb()` or `rgba()`. Must be called inside a frame. Returns `None`.

### `image.pixel(x, y, color)`

Set one pixel to `color`. `x` and `y` are zero-based coordinates. Must be
called inside a frame. Returns `None`. Raises `IndexError` if the coordinate
is outside the image.

### `image.raytrace(samples=4, bounces=2, seed=1, backend="cpu")`

Render Luma's built-in room into the image buffer. It opens and closes its own
frame, so do not call it while `image.recording` is `True`.

- **`samples`**: integer from 1 to 256; more samples reduce noise and take
  longer.
- **`bounces`**: integer from 1 to 12; more bounces add indirect light and
  reflections and take longer.
- **`seed`**: integer random seed used for repeatable sampling.
- **`backend`**: `"cpu"` (default) or `"gpu"`.
- **Returns**: the same device, allowing chained calls.
- **Raises**: `TypeError` or `ValueError` for invalid settings; `StateError`
  if closed or already drawing; `RuntimeError` if GPU support is unavailable
  or GPU rendering fails.

### `image.save(path)`

Save the current image as a PNG or PPM file, based on `.png` or `.ppm` at the
end of the path. Must be called after a frame ends.

- **`path`**: string or `pathlib.Path` destination.
- **Returns**: the destination as a `pathlib.Path`.
- **Raises**: `ValueError` for other extensions; `StateError` if the image is
  closed or a frame is open; normal file errors (for example, `FileNotFoundError`)
  if the destination cannot be written.

### `image.pixels`

Read-only row-major memory view of all packed pixels. Raises `StateError` if
the device has been closed.

### `image.close()`

Close the device and release its image buffer. Safe to call more than once.
Closing a device also closes any open frame. The context manager calls this
method automatically.

### `rgb(r, g, b)`

Pack three channel values into one opaque color integer. Each argument must be
an integer from 0 to 255. Returns the packed integer; raises `ValueError` when
a channel is outside that range or is not an integer.

### `rgba(r, g, b, a=255)`

Pack red, green, blue, and alpha channel values into one color integer. Each
argument must be an integer from 0 to 255. Alpha defaults to 255 (opaque).
Returns the packed integer; raises `ValueError` for an invalid channel.

### `LumaError` and `StateError`

`LumaError` is the base class for Luma-specific exceptions. `StateError` is a
subclass used when an operation is performed at the wrong time, such as drawing
outside a frame, saving during a frame, or using a closed device. You can catch
all Luma-specific errors with `except LumaError:` or just state errors with
`except StateError:`.

## 9. Errors and fixes

| Error or symptom | What it means | What to do |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'luma'` | Luma is not installed in the Python environment running your script. | Run `python -m pip install luma-graphics` with that same Python. |
| `ModuleNotFoundError: No module named 'moderngl'` | The optional GPU dependency is missing. | Install `python -m pip install "luma-graphics[gpu]"` or choose the CPU backend. |
| GPU/OpenGL `RuntimeError` | The driver or graphics device cannot create an OpenGL 4.3 compute context. | Update the graphics driver or use `backend="cpu"`. |
| `StateError` from `clear()` or `pixel()` | No drawing frame is open. | Put drawing calls inside `with image.frame():`. |
| `StateError` from `raytrace()` | Another drawing frame is still open. | Finish the frame before tracing. |
| `StateError` from `save()` | A frame is still open, or the device was closed. | End the frame and save before closing the device. |
| `IndexError` from `pixel()` | A coordinate is outside the image. | Use `0 <= x < image.width` and `0 <= y < image.height`. |
| `ValueError` from `rgb()` / `rgba()` | A color channel is not an integer from 0 through 255. | Check every channel value. |
| `ValueError` from `save()` | The filename does not end in `.png` or `.ppm`. | Use one of those extensions. |
| Image looks grainy | Too few paths were sampled for each pixel. | Increase `samples`; start with a smaller image to keep iteration quick. |

## 10. What Luma does and does not do

Luma is a compact learning library, not a general-purpose graphics engine. It
currently offers a CPU framebuffer, drawing of individual pixels, PNG/PPM
export, and one built-in room scene for path tracing. Its GPU option accelerates
that ray tracer with an OpenGL compute shader. Drawing commands are stored in
memory and exported as an image; Luma does not create a live window.

The assembly and C files in the repository are educational prototypes. The
Python package does not compile or load them. The CPU renderer is implemented
in Python for clarity and portability, so it can be slower than native
renderers. Luma is MIT licensed; see [`LICENSE`](LICENSE).
