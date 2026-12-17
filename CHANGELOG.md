# Changelog

## 0.5.0 — 2D game development API

- Added the optional pygame-ce game window, clocked loop, scenes, drawable
  rectangle/circle entities, movement, z-order, scrolling offsets, keyboard and
  mouse input, and axis-aligned collision checks.
- Added conversion of Luma framebuffer output, including path-traced images,
  into game textures.
- Expanded the Python guide with a playable starter example, game API reference,
  installation help, and clear notes on current 2D and ray-tracing limits.

## 0.5.0 — 2D game development API

- Added an optional pygame-ce window and game loop (`Game`).
- Added scenes, drawable rectangle/circle entities, velocity-based movement,
  z-order, camera offsets, keyboard/mouse input, and rectangle collision checks.
- Added conversion from a Luma framebuffer to a game texture, so path-traced
  images can be displayed in a game.
- Expanded the Python guide with installation, a playable starter example,
  API details, and clear scope notes.

## 0.2.0 — first Python package release

- Added a dependency-free Python `Device` framebuffer API.
- Added frame context manager, RGB/RGBA helpers, and PNG/PPM export.
- Added a CPU path tracer with a built-in soft-lit room scene.
- Added beginner-oriented install and usage documentation.

## 0.3.0 — optional GPU rendering

- Added an OpenGL 4.3 compute-shader path tracer through the optional `gpu` extra.
- Kept the CPU renderer as the default and documented GPU setup and fallback.
- Rewrote the Python guide around install, first render, pixel drawing, quick reference, and common fixes.

## 0.4.0 — complete Python API guide

- Replaced the short quick-start with a full beginner-friendly guide and reference for every public Python API.
- Explained frames, device state, color packing, alpha handling, pixel memory layout, ray tracing controls, CPU/GPU behavior, image saving, and common errors.
