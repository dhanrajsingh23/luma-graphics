"""High-level 3D game helpers backed by Panda3D's real-time renderer.

Panda3D is loaded only when :meth:`Game3D.run` opens a window. Install the
optional dependency with ``pip install luma-graphics[game3d]``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable


def _panda():
    try:
        from direct.showbase.ShowBase import ShowBase
        from direct.task import Task
        from panda3d.core import AmbientLight, ClockObject, DirectionalLight, Vec3, Vec4, WindowProperties
    except ImportError as exc:
        raise RuntimeError("3D games need Panda3D. Install it with: python -m pip install 'luma-graphics[game3d]'") from exc
    return ShowBase, Task, AmbientLight, ClockObject, DirectionalLight, Vec3, Vec4, WindowProperties


def _vec3(value, label: str) -> tuple[float, float, float]:
    if len(value) != 3:
        raise ValueError(f"{label} must contain exactly three numbers")
    return tuple(float(v) for v in value)


@dataclass
class Camera3D:
    """Simple perspective camera in Panda3D coordinates (X right, Y forward, Z up)."""
    position: tuple[float, float, float] = (0.0, -12.0, 6.0)
    target: tuple[float, float, float] = (0.0, 0.0, 0.0)
    fov: float = 60.0


class Input3D:
    """Keyboard state snapshot passed to each 3D game's update callback."""
    def __init__(self, down: set[str], pressed: set[str], released: set[str]):
        self._down, self._pressed, self._released = down, pressed, released

    def down(self, key: str) -> bool:
        """Return true while a key is held; key names are lowercase (for example, ``w``)."""
        return key.lower() in self._down

    def pressed(self, key: str) -> bool:
        """Return true on the frame the key goes down."""
        return key.lower() in self._pressed

    def released(self, key: str) -> bool:
        """Return true on the frame the key is released."""
        return key.lower() in self._released


class Entity3D:
    """A model in 3D space. Transforms use position ``(x, y, z)`` and angles in degrees."""
    def __init__(self, model: str = "models/box", position=(0, 0, 0),
                 scale: float | tuple[float, float, float] = 1.0,
                 color: tuple[float, float, float] | tuple[float, float, float, float] = (0.8, 0.8, 0.85, 1.0),
                 rotation=(0, 0, 0), *, texture: str | Path | None = None,
                 velocity=(0, 0, 0), name: str | None = None):
        self.model = str(model)
        self.position = _vec3(position, "position")
        self.rotation = _vec3(rotation, "rotation")
        self.velocity = _vec3(velocity, "velocity")
        self.scale = float(scale) if isinstance(scale, (int, float)) else _vec3(scale, "scale")
        if len(color) not in (3, 4):
            raise ValueError("color must have three RGB values or four RGBA values from 0.0 to 1.0")
        if any(not 0.0 <= float(c) <= 1.0 for c in color):
            raise ValueError("color values must be between 0.0 and 1.0")
        self.color = tuple(float(c) for c in color)
        if len(self.color) == 3:
            self.color += (1.0,)
        self.texture = str(texture) if texture is not None else None
        self.name = name or self.model
        self.visible = True
        self.node = None  # Panda3D NodePath, available after Game3D starts.

    def move(self, x: float = 0, y: float = 0, z: float = 0) -> None:
        """Add a relative offset to the entity's position."""
        self.position = (self.position[0] + x, self.position[1] + y, self.position[2] + z)
        if self.node is not None:
            self.node.setPos(*self.position)

    def update(self, dt: float, input: Input3D) -> None:
        """Override for per-frame behavior; ``dt`` is seconds."""


class Game3D:
    """A small 3D game runner with models, perspective camera, lights, and input.

    The real-time 3D scene is rendered by Panda3D. Luma's separate path tracer
    currently renders its built-in sample room into a :class:`Device` image.
    """
    def __init__(self, title: str = "Luma 3D game", width: int = 1280, height: int = 720,
                 *, background=(0.025, 0.035, 0.06, 1.0), target_fps: int = 60,
                 camera: Camera3D | None = None, shadows: bool = False):
        if width < 1 or height < 1 or target_fps < 1:
            raise ValueError("width, height, and target_fps must be positive")
        if len(background) != 4 or any(not 0 <= float(c) <= 1 for c in background):
            raise ValueError("background must be RGBA values between 0.0 and 1.0")
        self.title, self.width, self.height = title, int(width), int(height)
        self.background = tuple(float(c) for c in background)
        self.target_fps = int(target_fps)
        self.camera = camera or Camera3D()
        self.shadows = bool(shadows)
        self.entities: list[Entity3D] = []
        self.running = False
        self._base = None
        self._input_down: set[str] = set()
        self._input_pressed: set[str] = set()
        self._input_released: set[str] = set()

    def add(self, entity: Entity3D) -> Entity3D:
        """Add an entity and return it. Add entities before calling ``run()``."""
        if self.running:
            raise RuntimeError("add entities before Game3D.run() starts")
        self.entities.append(entity)
        return entity

    def add_box(self, position=(0, 0, 0), *, scale=1.0, color=(0.8, 0.8, 0.85, 1.0), name="box") -> Entity3D:
        """Create and add a cube using Panda3D's built-in box model."""
        return self.add(Entity3D("models/box", position, scale, color, name=name))

    def add_sphere(self, position=(0, 0, 0), *, scale=1.0, color=(0.8, 0.8, 0.85, 1.0), name="sphere") -> Entity3D:
        """Create and add a sphere using Panda3D's built-in sphere model."""
        return self.add(Entity3D("models/misc/sphere", position, scale, color, name=name))

    def stop(self) -> None:
        """Close the game loop."""
        self.running = False
        if self._base is not None:
            self._base.userExit()

    def _key_event(self, key: str, is_down: bool) -> None:
        if is_down:
            if key not in self._input_down:
                self._input_pressed.add(key)
            self._input_down.add(key)
        else:
            self._input_down.discard(key)
            self._input_released.add(key)

    def _start_entity(self, entity: Entity3D, base, Vec4) -> None:
        node = base.loader.loadModel(entity.model)
        node.setName(entity.name)
        node.reparentTo(base.render)
        node.setPos(*entity.position)
        node.setHpr(*entity.rotation)
        if isinstance(entity.scale, tuple):
            node.setScale(*entity.scale)
        else:
            node.setScale(entity.scale)
        node.setColorScale(Vec4(*entity.color))
        if entity.texture is not None:
            tex = base.loader.loadTexture(entity.texture)
            if tex is None:
                raise FileNotFoundError(f"could not load texture: {entity.texture}")
            node.setTexture(tex, 1)
        node.setShaderAuto()
        node.show() if entity.visible else node.hide()
        entity.node = node

    def run(self, *, update: Callable[[float, Input3D], None] | None = None) -> None:
        """Open a GPU-rendered 3D window and run until closed or ``stop()`` is called."""
        ShowBase, Task, AmbientLight, ClockObject, DirectionalLight, Vec3, Vec4, WindowProperties = _panda()
        base = ShowBase(windowType="onscreen")
        self._base = base
        self.running = True
        props = WindowProperties()
        props.setTitle(self.title)
        props.setSize(self.width, self.height)
        base.win.requestProperties(props)
        base.setBackgroundColor(*self.background)
        base.camLens.setFov(self.camera.fov)
        base.camera.setPos(*self.camera.position)
        base.camera.lookAt(*self.camera.target)

        ambient = AmbientLight("luma-ambient")
        ambient.setColor(Vec4(0.48, 0.48, 0.52, 1))
        base.render.setLight(base.render.attachNewNode(ambient))
        sun = DirectionalLight("luma-sun")
        sun.setColor(Vec4(0.95, 0.9, 0.82, 1))
        sun.setDirection(Vec3(1, -2, -3))
        if self.shadows:
            sun.setShadowCaster(True, 1024, 1024)
        base.render.setLight(base.render.attachNewNode(sun))

        names = [*(chr(c) for c in range(ord("a"), ord("z") + 1)), "space", "escape",
                 "arrow_up", "arrow_down", "arrow_left", "arrow_right", "shift", "control"]
        for key in names:
            base.accept(key, self._key_event, [key, True])
            base.accept(key + "-up", self._key_event, [key, False])
        for entity in self.entities:
            self._start_entity(entity, base, Vec4)

        clock = ClockObject.getGlobalClock()
        clock.setMode(clock.MLimited)
        clock.setFrameRate(self.target_fps)

        def frame(task):
            dt = min(float(clock.getDt()), 0.1)
            state = Input3D(set(self._input_down), set(self._input_pressed), set(self._input_released))
            self._input_pressed.clear()
            self._input_released.clear()
            for entity in tuple(self.entities):
                entity.position = tuple(entity.position[i] + entity.velocity[i] * dt for i in range(3))
                if entity.node is not None:
                    entity.node.setPos(*entity.position)
                entity.update(dt, state)
            if update is not None:
                update(dt, state)
            return Task.cont if self.running else Task.done

        base.taskMgr.add(frame, "luma-game-update")
        try:
            base.run()
        finally:
            self.running = False
            for entity in self.entities:
                entity.node = None
            base.destroy()
            self._base = None
