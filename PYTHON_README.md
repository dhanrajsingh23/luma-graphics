# Luma Graphics: complete guide

Luma is a beginner-friendly Python library for making 2D and 3D games, drawing
pixels, saving images, and learning how ray tracing works. Optional extras add
a 2D game framework or a real-time 3D game framework.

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
10. [What Luma includes today](#10-what-luma-includes-today)
11. [Build a 2D game](#11-build-a-2d-game)
12. [Build a 3D game](#12-build-a-3d-game)

## 1. Install Luma

Luma needs Python 3.10 or newer. The basic install has no third-party runtime
dependencies:

```console
python -m pip install luma-graphics
```

To make a game with a window, install the optional `game` extra:

```console
python -m pip install "luma-graphics[game]"
```

For real-time 3D games, install the optional `game3d` extra:

```console
python -m pip install "luma-graphics[game3d]"
```

To use GPU path tracing, install the optional `gpu` extra:

```console
python -m pip install "luma-graphics[gpu]"
```

GPU rendering needs a graphics driver that exposes OpenGL 4.3 or newer. If your
computer has no supported GPU or driver, the CPU renderer still works. The GPU
extra is optional, so you do not need it for pixel drawing or CPU rendering.
You can install all the optional backends with
`python -m pip install "luma-graphics[game,game3d,gpu]"`.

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

Text value with the installed package version, for example `"0.6.0"`.

### `luma.__all__`

List of public names re-exported by `from luma import *`: `Device`, `Entity`,
`Camera3D`, `Device`, `Entity`, `Entity3D`, `Game`, `Game3D`, `Input`, `Input3D`,
`LumaError`, `Scene`, `StateError`, `create_device`, `rgb`, and `rgba`.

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

The game APIs also add `Game3D`, `Entity3D`, `Camera3D`, and `Input3D`. See
[Build a 2D game](#11-build-a-2d-game) and [Build a 3D game](#12-build-a-3d-game).
The windows require their optional install extras; importing these names does
not load pygame-ce or Panda3D until the relevant renderer starts.

## 9. Errors and fixes

| Error or symptom | What it means | What to do |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'luma'` | Luma is not installed in the Python environment running your script. | Run `python -m pip install luma-graphics` with that same Python. |
| `ModuleNotFoundError: No module named 'moderngl'` | The optional GPU dependency is missing. | Install `python -m pip install "luma-graphics[gpu]"` or choose the CPU backend. |
| `RuntimeError` says the game window needs pygame-ce | The window dependency is missing. | Install `python -m pip install "luma-graphics[game]"`. |
| `RuntimeError` says 3D games need Panda3D | The optional 3D engine is missing. | Install `python -m pip install "luma-graphics[game3d]"`. |
| A model or texture file cannot load | The path is wrong or the file uses an unsupported format. | Check the path and use a Panda3D-readable model or image file. |
| GPU/OpenGL `RuntimeError` | The driver or graphics device cannot create an OpenGL 4.3 compute context. | Update the graphics driver or use `backend="cpu"`. |
| `StateError` from `clear()` or `pixel()` | No drawing frame is open. | Put drawing calls inside `with image.frame():`. |
| `StateError` from `raytrace()` | Another drawing frame is still open. | Finish the frame before tracing. |
| `StateError` from `save()` | A frame is still open, or the device was closed. | End the frame and save before closing the device. |
| `IndexError` from `pixel()` | A coordinate is outside the image. | Use `0 <= x < image.width` and `0 <= y < image.height`. |
| `ValueError` from `rgb()` / `rgba()` | A color channel is not an integer from 0 through 255. | Check every channel value. |
| `ValueError` from `save()` | The filename does not end in `.png` or `.ppm`. | Use one of those extensions. |
| Image looks grainy | Too few paths were sampled for each pixel. | Increase `samples`; start with a smaller image to keep iteration quick. |

## 10. What Luma includes today

Luma includes a beginner-oriented 2D game loop and a real-time 3D layer backed
by Panda3D. The 3D API supports model loading, transforms, basic lighting,
textures, a perspective camera, input, and update callbacks. The 3D scene is
rendered by Panda3D's conventional real-time renderer, not by Luma's path tracer.
Luma's separate optional GPU path tracer uses an OpenGL compute shader to render
its built-in demonstration room. It does not currently trace arbitrary 3D game
entities or provide real-time ray tracing. Luma is a growing game framework,
not yet a mature engine with an editor, physics system, animation pipeline,
networking layer, or full asset pipeline.

The assembly and C files in the repository are educational prototypes. The
Python package does not compile or load them. The CPU renderer is implemented
in Python for clarity and portability, so it can be slower than native
renderers. Luma is MIT licensed; see [`LICENSE`](LICENSE).

## 11. Build a 2D game

The `Game` API opens a window, runs a clocked update/draw loop, and routes
keyboard and mouse events. `Scene` stores entities. Each `Entity` is a rectangle
or circle that can move using velocity, draw an image texture, and check
axis-aligned collisions. This is a small 2D framework; it does not include a
3D camera or arbitrary-scene ray tracing.

Install the game support first:

```console
python -m pip install "luma-graphics[game]"
```

Save this as `game.py` and run `python game.py`:

```python
import pygame
from luma import Entity, Game, Scene

game = Game("My first Luma game", 800, 450)
game.scene = Scene(background=(25, 32, 48))
player = game.scene.add(Entity(100, 180, 40, 40, (80, 190, 255)))
game.scene.add(Entity(500, 200, 100, 30, (235, 120, 80)))

def update(dt, input):
    speed = 220  # pixels per second
    player.velocity_x = (input.down(pygame.K_RIGHT) - input.down(pygame.K_LEFT)) * speed
    player.velocity_y = (input.down(pygame.K_DOWN) - input.down(pygame.K_UP)) * speed
    if input.pressed(pygame.K_ESCAPE):
        game.stop()

game.run(update=update)
```

The callback's `dt` is elapsed time in seconds (capped at 0.1 seconds after a
slow frame). Multiplying speed by `dt` makes movement approximately consistent
across frame rates. `input.down(key)` reports held keys; `input.pressed(key)`
and `input.released(key)` report the one frame when a key changes state. Use
`pygame.K_*` key constants.

### Main game classes

#### `Game(title="Luma game", width=960, height=540, *, resizable=True, target_fps=60)`

Creates a game runner. Set `game.scene` to the scene to show, then call
`game.run(update=None, draw=None)`. The optional update callback receives
`(dt, input)`. The optional draw callback receives the pygame display surface
after the scene has drawn, so it can draw overlays with pygame. Close the window
or call `game.stop()` to exit. `Game.load_texture(path)` loads an image for an
entity. `Game.image_texture(device)` turns a finished Luma `Device` into a
pygame image surface, including a path-traced render.

#### `Scene(background=(24, 28, 40))`

Stores `entities`, `camera_x`, and `camera_y`. Call `scene.add(entity)` to add
and return an entity, or `scene.remove(entity)` to remove it. `camera_x` and
`camera_y` shift the drawn scene, allowing simple scrolling. The background is
an `(r, g, b)` tuple or a packed Luma color.

#### `Entity(x=0, y=0, width=32, height=32, color=(235, 190, 70), *, shape="rect", z=0, texture=None)`

Creates a visible rectangle (`shape="rect"`) or ellipse (`shape="circle"`).
Coordinates start at the top-left. Higher `z` values draw later, above lower
ones. Set `visible=False` to hide it; set `velocity_x` or `velocity_y` in
pixels/second to move it automatically. `entity.update(dt, input)` is an empty
method intended for subclasses. `entity.draw(surface, camera_x, camera_y)` can
also be overridden for custom drawing. Provide a texture surface to draw an
image instead of a solid shape. `entity.collides_with(other)` checks overlap
between the two rectangular bounds, even for circle-shaped entities.

#### `Input`

Passed to update callbacks each frame. Methods: `down(key)`, `pressed(key)`,
`released(key)`, `mouse_down(button=1)`, `mouse_pressed(button=1)`, and
`mouse_released(button=1)`. Mouse position is available as `mouse_x` and
`mouse_y`. Key values are pygame key constants; mouse buttons start at 1 (left).

### Show a path-traced image in the game

The existing ray tracer renders the built-in 3D room into a `Device`. Convert
that finished image into a surface, then put it on an entity like any other
texture:

```python
from luma import Device, Entity, Game, Scene

with Device(320, 200) as image:
    image.raytrace(samples=8, bounces=3, backend="gpu")  # or backend="cpu"
    texture = Game.image_texture(image)

game = Game("Ray-traced backdrop", 960, 600)
game.scene = Scene()
game.scene.add(Entity(0, 0, 960, 600, texture=texture, z=-10))
game.run()
```

The game display is managed by pygame-ce. Luma's GPU path tracer creates its
own compute context for each render and copies the result to CPU memory before
display. This makes the APIs usable together, but does not share a live GPU
context or provide real-time ray tracing of game objects.

## 12. Build a 3D game

Luma's 3D window is backed by Panda3D, a real-time 3D engine. You can load 3D
models and textures, place and rotate entities in world space, configure a
perspective camera, add basic scene lighting, read keyboard input, and update
the world each frame. Install the optional 3D support:

```console
python -m pip install "luma-graphics[game3d]"
```

Save this as `game3d.py` and run `python game3d.py`:

```python
from luma import Camera3D, Game3D

game = Game3D(
    title="My first 3D game",
    width=1280,
    height=720,
    camera=Camera3D(position=(0, -12, 6), target=(0, 0, 0)),
)
game.add_box(position=(0, 0, -1), scale=(12, 12, 0.5), color=(0.22, 0.28, 0.2))
player = game.add_box(position=(0, 0, 0), scale=1.0, color=(0.2, 0.55, 1.0))

def update(dt, input):
    speed = 4.0  # world units per second
    x = input.down("d") - input.down("a")
    y = input.down("w") - input.down("s")
    player.move(x * speed * dt, y * speed * dt, 0)
    if input.pressed("escape"):
        game.stop()

game.run(update=update)
```

The coordinate convention is **X right, Y forward, Z up**. `dt` is seconds per
frame. Multiplying movement by `dt` keeps the speed similar at different frame
rates. `input.down(key)` reports a held key; `input.pressed(key)` and
`input.released(key)` report its one-frame transitions. Keys are lowercase names
such as `"w"`, `"space"`, `"arrow_up"`, and `"escape"`.

### 3D API reference

#### `Game3D(title="Luma 3D game", width=1280, height=720, *, background=(0.025, 0.035, 0.06, 1.0), target_fps=60, camera=None, shadows=False)`

Creates the 3D game runner. `background` is RGBA with channel values between
0 and 1. `camera` is a `Camera3D`; `shadows=True` enables shadow mapping for
the directional light and costs extra rendering time. Call `add()` or
`add_box()` / `add_sphere()` before `run()`. `run(update=None)` opens the
window and repeatedly calls `update(dt, input)`. Closing the window or calling
`stop()` ends the loop. Panda3D is required only when `run()` is called.

#### `Camera3D(position=(0, -12, 6), target=(0, 0, 0), fov=60)`

Describes the camera position and look-at target in world coordinates. `fov`
is its perspective field of view in degrees.

#### `Entity3D(model="models/box", position=(0, 0, 0), scale=1.0, color=(0.8, 0.8, 0.85, 1.0), rotation=(0, 0, 0), *, texture=None, velocity=(0, 0, 0), name=None)`

Describes a 3D model. `model` is a Panda3D model path or a model file path;
`texture` is an optional image file. `position`, `rotation`, and `velocity`
are three-number tuples; rotation is in degrees and velocity is world units
per second. `scale` is one number or a three-number tuple. `color` uses RGB or
RGBA values between 0 and 1. `visible` can hide the model after it loads.
`move(x, y, z)` adds an offset. Override `update(dt, input)` for per-entity
behavior. `node` is the underlying Panda3D NodePath after the game starts.

#### `game.add(entity)`, `game.add_box(...)`, `game.add_sphere(...)`

Add and return an `Entity3D`. The convenience methods create Panda3D's built-in
box or sphere model. Add entities before starting the game.

#### `Input3D`

Passed into game and entity update callbacks. Provides `down(key)`,
`pressed(key)`, and `released(key)` methods for keyboard input.

### How 3D rendering and ray tracing fit together

`Game3D` renders moving 3D models in real time through Panda3D. The existing
`Device.raytrace()` method is a separate offline path tracer that renders Luma's
fixed sample room into a pixel buffer. You can still save that buffer as an
image, but it does not yet path-trace the models in a `Game3D` world. For now,
use `Game3D` for interactive 3D graphics and `Device.raytrace()` for the
separate path-tracing demonstration.
