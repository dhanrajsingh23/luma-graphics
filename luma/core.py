"""Pure Python Luma graphics API.

Pixels are packed as 0xAABBGGRR, so the byte view is RGBA on little-endian hosts.
"""

from __future__ import annotations

from array import array
from contextlib import contextmanager
import math
import random
import struct
import zlib
from pathlib import Path
from typing import Iterator

MAX_DIMENSION = 8192


class LumaError(Exception):
    """Base exception for Luma errors."""


class StateError(LumaError):
    """Raised when a frame or device operation is used in the wrong state."""


def rgba(r: int, g: int, b: int, a: int = 255) -> int:
    """Pack red, green, blue, alpha channels into Luma's 32-bit pixel value."""
    channels = (r, g, b, a)
    if any(not isinstance(c, int) or not 0 <= c <= 255 for c in channels):
        raise ValueError("color channels must be integers from 0 to 255")
    return r | (g << 8) | (b << 16) | (a << 24)


def rgb(r: int, g: int, b: int) -> int:
    """Pack an opaque RGB color."""
    return rgba(r, g, b, 255)


def _channels(color: int) -> tuple[int, int, int, int]:
    color = int(color) & 0xFFFFFFFF
    return color & 255, (color >> 8) & 255, (color >> 16) & 255, (color >> 24) & 255


class Device:
    """A framebuffer with a small device/frame API."""

    __slots__ = ("width", "height", "_pixels", "_recording", "_closed")

    def __init__(self, width: int, height: int):
        if not isinstance(width, int) or not isinstance(height, int):
            raise TypeError("width and height must be integers")
        if not (1 <= width <= MAX_DIMENSION and 1 <= height <= MAX_DIMENSION):
            raise ValueError(f"dimensions must be between 1 and {MAX_DIMENSION}")
        self.width, self.height = width, height
        try:
            self._pixels = array("I", [0]) * (width * height)
        except (MemoryError, OverflowError) as exc:
            raise MemoryError(f"could not allocate {width}x{height} framebuffer") from exc
        self._recording = False
        self._closed = False

    def _check_open(self) -> None:
        if self._closed:
            raise StateError("device has been destroyed")

    @property
    def recording(self) -> bool:
        """Whether a frame is currently open."""
        return self._recording

    @property
    def pixels(self) -> memoryview:
        """Read-only view of packed 32-bit pixels in row-major order."""
        self._check_open()
        return memoryview(self._pixels).toreadonly()

    def begin(self) -> "Device":
        """Start a frame. Raises StateError if a frame is already open."""
        self._check_open()
        if self._recording:
            raise StateError("a frame is already open")
        self._recording = True
        return self

    def end(self) -> "Device":
        """Finish the current frame."""
        self._check_open()
        if not self._recording:
            raise StateError("there is no open frame")
        self._recording = False
        return self

    @contextmanager
    def frame(self) -> Iterator["Device"]:
        """Open a frame for a with-block and always close it on exit."""
        self.begin()
        try:
            yield self
        finally:
            if not self._closed and self._recording:
                self.end()

    def clear(self, color: int) -> None:
        """Fill the framebuffer with one packed color during an open frame."""
        self._require_frame()
        self._pixels[:] = array("I", [int(color) & 0xFFFFFFFF]) * len(self._pixels)

    def pixel(self, x: int, y: int, color: int) -> None:
        """Write one pixel. Coordinates outside the framebuffer raise IndexError."""
        self._require_frame()
        if not 0 <= x < self.width or not 0 <= y < self.height:
            raise IndexError(f"pixel ({x}, {y}) is outside {self.width}x{self.height}")
        self._pixels[y * self.width + x] = int(color) & 0xFFFFFFFF

    def _require_frame(self) -> None:
        self._check_open()
        if not self._recording:
            raise StateError("drawing requires an open frame; use 'with device.frame()'")

    def raytrace(self, samples: int = 4, bounces: int = 2, seed: int = 1,
                 backend: str = "cpu") -> "Device":
        """Path-trace Luma's demo room into the framebuffer.

        ``samples`` is the number of camera paths per pixel (1..256), ``bounces``
        controls diffuse/reflection depth (1..12), and ``seed`` makes output repeatable.
        Use ``backend="gpu"`` to run the renderer on an OpenGL 4.3 GPU. Install
        the optional GPU support with ``pip install luma-graphics[gpu]``.
        This call manages its own frame and returns the device.
        """
        self._check_open()
        if self._recording:
            raise StateError("raytrace manages its own frame; close the current frame first")
        if not isinstance(samples, int) or not 1 <= samples <= 256:
            raise ValueError("samples must be an integer from 1 to 256")
        if not isinstance(bounces, int) or not 1 <= bounces <= 12:
            raise ValueError("bounces must be an integer from 1 to 12")
        if not isinstance(seed, int):
            raise TypeError("seed must be an integer")
        if backend not in ("cpu", "gpu"):
            raise ValueError("backend must be 'cpu' or 'gpu'")
        self.begin()
        try:
            if backend == "gpu":
                from .gpu import render
                render(self._pixels, self.width, self.height, samples, bounces, seed)
            else:
                scene = _Scene(random.Random(seed & 0xFFFFFFFF))
                scene.render(self._pixels, self.width, self.height, samples, bounces)
        finally:
            self.end()
        return self

    def save(self, path: str | Path) -> Path:
        """Save the framebuffer to PNG or PPM (chosen by the file extension)."""
        self._check_open()
        if self._recording:
            raise StateError("finish the frame before saving")
        target = Path(path)
        ext = target.suffix.lower()
        if ext == ".ppm":
            target.write_bytes(self._ppm())
        elif ext == ".png":
            target.write_bytes(self._png())
        else:
            raise ValueError("supported image formats are .png and .ppm")
        return target

    def _rgb_bytes(self) -> bytes:
        out = bytearray(len(self._pixels) * 3)
        j = 0
        for p in self._pixels:
            out[j] = p & 255
            out[j + 1] = (p >> 8) & 255
            out[j + 2] = (p >> 16) & 255
            j += 3
        return bytes(out)

    def _ppm(self) -> bytes:
        return f"P6\n{self.width} {self.height}\n255\n".encode("ascii") + self._rgb_bytes()

    def _png(self) -> bytes:
        rgb_data = self._rgb_bytes()
        stride = self.width * 3
        scanlines = b"".join(b"\0" + rgb_data[y * stride:(y + 1) * stride] for y in range(self.height))

        def chunk(kind: bytes, data: bytes) -> bytes:
            payload = kind + data
            return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)

        return (b"\x89PNG\r\n\x1a\n" +
                chunk(b"IHDR", struct.pack(">2I5B", self.width, self.height, 8, 2, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(scanlines, 6)) + chunk(b"IEND", b""))

    def close(self) -> None:
        """Release the framebuffer. Safe to call more than once."""
        if not self._closed:
            self._recording = False
            self._pixels = array("I")
            self._closed = True

    def __enter__(self) -> "Device":
        self._check_open()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _set(self, x: int, y: int, color: int) -> None:
        self._pixels[y * self.width + x] = color


def create_device(width: int, height: int) -> Device:
    """Create a framebuffer device. Rendering backend is selected per operation."""
    return Device(width, height)


Vec = tuple[float, float, float]
_SPHERES = (((-0.78, 0.72, 2.75), 0.72, 1), ((0.76, 0.92, 3.95), 0.92, 3))
_LIGHT = (0.0, 3.985, 3.05)
_LX, _LZ, _LE = 0.82, 0.72, 34.0
_PI = math.pi


def _add(a: Vec, b: Vec) -> Vec: return a[0]+b[0], a[1]+b[1], a[2]+b[2]
def _sub(a: Vec, b: Vec) -> Vec: return a[0]-b[0], a[1]-b[1], a[2]-b[2]
def _mul(a: Vec, s: float) -> Vec: return a[0]*s, a[1]*s, a[2]*s
def _dot(a: Vec, b: Vec) -> float: return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def _norm(a: Vec) -> Vec: return _mul(a, 1.0 / math.sqrt(_dot(a, a)))
def _had(a: Vec, b: Vec) -> Vec: return a[0]*b[0], a[1]*b[1], a[2]*b[2]
def _max0(x: float) -> float: return x if x > 0.0 else 0.0


class _Scene:
    def __init__(self, rng: random.Random):
        self.rng = rng

    def _hit(self, o: Vec, d: Vec) -> tuple[float, Vec, Vec, Vec, int, bool] | None:
        best = float("inf")
        result = None

        def offer(t: float, n: Vec, mat: int, light: bool = False) -> None:
            nonlocal best, result
            if t <= 0.0005 or t >= best:
                return
            p = (o[0]+d[0]*t, o[1]+d[1]*t, o[2]+d[2]*t)
            color = ((0.78, 0.12, 0.075) if mat == 1 else
                     (0.12, 0.28, 0.62) if mat == 2 else
                     (0.91, 0.72, 0.40) if mat == 3 else (0.72, 0.70, 0.64))
            best = t
            result = (t, p, n, color, mat, light)

        if abs(d[1]) > 1e-10:
            t = -o[1] / d[1]; x = o[0]+t*d[0]; z = o[2]+t*d[2]
            if -2 < x < 2 and 0 < z < 6: offer(t, (0, 1, 0), 0)
            t = (4-o[1]) / d[1]; x = o[0]+t*d[0]; z = o[2]+t*d[2]
            if -2 < x < 2 and 0 < z < 6 and t > 0.0005 and t < best:
                p = (o[0]+d[0]*t, 4, o[2]+d[2]*t)
                is_light = abs(p[0]-_LIGHT[0]) < _LX and abs(p[2]-_LIGHT[2]) < _LZ
                offer(t, (0, -1, 0), 0, is_light)
        if abs(d[2]) > 1e-10:
            t = (6-o[2]) / d[2]; x = o[0]+t*d[0]; y = o[1]+t*d[1]
            if -2 < x < 2 and 0 < y < 4: offer(t, (0, 0, -1), 0)
        if abs(d[0]) > 1e-10:
            t = (-2-o[0]) / d[0]; y = o[1]+t*d[1]; z = o[2]+t*d[2]
            if 0 < y < 4 and 0 < z < 6: offer(t, (1, 0, 0), 1)
            t = (2-o[0]) / d[0]; y = o[1]+t*d[1]; z = o[2]+t*d[2]
            if 0 < y < 4 and 0 < z < 6: offer(t, (-1, 0, 0), 2)
        for center, radius, mat in _SPHERES:
            oc = _sub(o, center); b = _dot(oc, d); c = _dot(oc, oc)-radius*radius
            disc = b*b-c
            if disc >= 0:
                q = math.sqrt(disc); t = -b-q
                if t <= 0.0005: t = -b+q
                if 0.0005 < t < best:
                    p = (o[0]+d[0]*t, o[1]+d[1]*t, o[2]+d[2]*t)
                    offer(t, _norm(_sub(p, center)), mat)
        return result

    def _cosine_dir(self, n: Vec) -> Vec:
        u = self.rng.random(); a = 2*_PI*self.rng.random(); rr = math.sqrt(u)
        local = (rr*math.cos(a), rr*math.sin(a), math.sqrt(1-u))
        helper = (0, 1, 0) if abs(n[1]) < 0.95 else (1, 0, 0)
        tangent = _norm((helper[1]*n[2]-helper[2]*n[1], helper[2]*n[0]-helper[0]*n[2], helper[0]*n[1]-helper[1]*n[0]))
        bitangent = (n[1]*tangent[2]-n[2]*tangent[1], n[2]*tangent[0]-n[0]*tangent[2], n[0]*tangent[1]-n[1]*tangent[0])
        return _norm(_add(_add(_mul(tangent, local[0]), _mul(bitangent, local[1])), _mul(n, local[2])))

    def _blocked(self, p: Vec, wi: Vec, distance: float) -> bool:
        h = self._hit(_add(p, _mul(wi, 0.001)), wi)
        return h is not None and h[0] < distance-0.002

    def _trace(self, o: Vec, d: Vec, depth: int) -> Vec:
        h = self._hit(o, d)
        if h is None: return (0.015, 0.02, 0.035)
        _, p, n, albedo, mat, light = h
        if light: return (_LE, _LE*0.96, _LE*0.88)
        out = (0.0, 0.0, 0.0)
        for _ in range(3):
            lp = (_LIGHT[0]+(2*self.rng.random()-1)*_LX, _LIGHT[1], _LIGHT[2]+(2*self.rng.random()-1)*_LZ)
            delta = _sub(lp, p); d2 = _dot(delta, delta); dist = math.sqrt(d2); wi = _mul(delta, 1/dist)
            cs = _max0(_dot(n, wi))
            if cs > 0 and not self._blocked(_add(p, _mul(n, 0.001)), wi, dist):
                factor = cs*_max0(-wi[1])*(4*_LX*_LZ)/(_PI*d2*3)
                out = _add(out, _mul(_had(albedo, (_LE, _LE*0.96, _LE*0.88)), factor))
        if depth <= 0: return out
        if mat == 3:
            rd = _norm(_sub(d, _mul(n, 2*_dot(d, n))))
            rd = _norm(_add(rd, _mul(self._cosine_dir(rd), 0.055)))
            return _add(out, _had(albedo, self._trace(_add(p, _mul(n, 0.001)), rd, depth-1)))
        wi = self._cosine_dir(n)
        return _add(out, _had(albedo, self._trace(_add(p, _mul(n, 0.001)), wi, depth-1)))

    @staticmethod
    def _aces(x: float) -> float:
        return min(1.0, max(0.0, x*(2.51*x+0.03)/(x*(2.43*x+0.59)+0.14)))

    def render(self, pixels: array, width: int, height: int, samples: int, bounces: int) -> None:
        camera = (0.0, 1.98, -6.2); target = (0.0, 1.9, 3.0)
        forward = _norm(_sub(target, camera)); right = _norm((forward[2], 0.0, -forward[0]))
        up = (forward[1]*right[2]-forward[2]*right[1], forward[2]*right[0]-forward[0]*right[2], forward[0]*right[1]-forward[1]*right[0])
        aspect = width/height; scale = math.tan(_PI/6); invw=1/width; invh=1/height
        for y in range(height):
            for x in range(width):
                total = (0.0, 0.0, 0.0)
                for _ in range(samples):
                    u=(2*((x+self.rng.random())*invw)-1)*aspect*scale
                    vv=(1-2*((y+self.rng.random())*invh))*scale
                    direction=_norm(_add(_add(forward,_mul(right,u)),_mul(up,vv)))
                    total=_add(total,self._trace(camera,direction,bounces))
                c=_mul(total,1/samples)
                pixels[y*width+x]=rgb(int(255*self._aces(c[0])**(1/2.2)),int(255*self._aces(c[1])**(1/2.2)),int(255*self._aces(c[2])**(1/2.2)))
        # Lightweight 3x3 Gaussian reconstruction filter to reduce path noise.
        k=(1,2,1); filtered=array("I",[0])*(width*height)
        for y in range(height):
            for x in range(width):
                sums=[0,0,0]; weight=0
                for dy in (-1,0,1):
                    yy=min(height-1,max(0,y+dy))
                    for dx in (-1,0,1):
                        xx=min(width-1,max(0,x+dx)); wt=k[dx+1]*k[dy+1]; p=pixels[yy*width+xx]
                        sums[0]+=(p&255)*wt; sums[1]+=((p>>8)&255)*wt; sums[2]+=((p>>16)&255)*wt; weight+=wt
                filtered[y*width+x]=rgb(sums[0]//weight,sums[1]//weight,sums[2]//weight)
        pixels[:]=filtered
