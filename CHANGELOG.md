# Changelog

## 0.2.0 — first Python package release

- Added a dependency-free Python `Device` framebuffer API.
- Added frame context manager, RGB/RGBA helpers, and PNG/PPM export.
- Added a CPU path tracer with a built-in soft-lit room scene.
- Added beginner-oriented install and usage documentation.

## 0.3.0 — optional GPU rendering

- Added an OpenGL 4.3 compute-shader path tracer through the optional `gpu` extra.
- Kept the CPU renderer as the default and documented GPU setup and fallback.
- Rewrote the Python guide around install, first render, pixel drawing, quick reference, and common fixes.
