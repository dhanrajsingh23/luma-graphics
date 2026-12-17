"""Small, beginner-friendly 2D game loop built on the Luma framebuffer API.

Install the optional window backend with ``pip install luma-graphics[game]``.
The module imports pygame lazily, so image rendering does not require it.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .core import Device, rgb


def _pygame():
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError("The game window needs pygame-ce. Install it with: python -m pip install 'luma-graphics[game]'") from exc
    return pygame


@dataclass
class Input:
    """Keyboard and mouse state for the current game frame."""
    keys: object
    mouse_x: int
    mouse_y: int
    mouse_buttons: tuple[bool, ...]
    _pressed: set[int]
    _released: set[int]
    _mouse_pressed: set[int]
    _mouse_released: set[int]

    def down(self, key: int) -> bool:
        """Return whether a key is held. Use constants from ``pygame``."""
        return bool(self.keys[key])

    def pressed(self, key: int) -> bool:
        """Return true only on the frame the key was pressed."""
        return key in self._pressed

    def released(self, key: int) -> bool:
        """Return true only on the frame the key was released."""
        return key in self._released

    def mouse_down(self, button: int = 1) -> bool:
        return 1 <= button <= len(self.mouse_buttons) and self.mouse_buttons[button - 1]

    def mouse_pressed(self, button: int = 1) -> bool:
        return button in self._mouse_pressed

    def mouse_released(self, button: int = 1) -> bool:
        return button in self._mouse_released


class Entity:
    """A drawable 2D game object. Positions are measured in screen pixels."""
    def __init__(self, x: float = 0, y: float = 0, width: int = 32, height: int = 32,
                 color: int | tuple[int, int, int] = (235, 190, 70), *,
                 shape: str = "rect", z: int = 0, texture=None):
        if width < 0 or height < 0:
            raise ValueError("entity width and height cannot be negative")
        if shape not in ("rect", "circle"):
            raise ValueError("shape must be 'rect' or 'circle'")
        self.x, self.y = float(x), float(y)
        self.width, self.height = int(width), int(height)
        self.color = rgb(*color) if isinstance(color, tuple) else int(color)
        self.shape, self.z, self.texture = shape, int(z), texture
        self.visible = True
        self.velocity_x, self.velocity_y = 0.0, 0.0
        self.scene: Scene | None = None

    def update(self, dt: float, input: Input) -> None:
        """Override this method to add per-frame behavior."""

    def draw(self, surface, camera_x: float, camera_y: float) -> None:
        """Override to draw custom graphics with pygame's drawing API."""
        if not self.visible:
            return
        pg = _pygame()
        rect = pg.Rect(round(self.x - camera_x), round(self.y - camera_y), self.width, self.height)
        if self.texture is not None:
            surface.blit(self.texture, rect)
        elif self.shape == "circle":
            pg.draw.ellipse(surface, self._rgb(), rect)
        else:
            pg.draw.rect(surface, self._rgb(), rect)

    def _rgb(self) -> tuple[int, int, int]:
        return self.color & 255, (self.color >> 8) & 255, (self.color >> 16) & 255

    def collides_with(self, other: "Entity") -> bool:
        """Return whether this entity's axis-aligned bounds overlap another's."""
        return (self.x < other.x + other.width and self.x + self.width > other.x
                and self.y < other.y + other.height and self.y + self.height > other.y)


class Scene:
    """A collection of game objects and a camera offset."""
    def __init__(self, background: int | tuple[int, int, int] = (24, 28, 40)):
        self.background = rgb(*background) if isinstance(background, tuple) else int(background)
        self.entities: list[Entity] = []
        self.camera_x = 0.0
        self.camera_y = 0.0
        self._game: Game | None = None

    def add(self, entity: Entity) -> Entity:
        if entity.scene is not None:
            entity.scene.remove(entity)
        self.entities.append(entity)
        entity.scene = self
        return entity

    def remove(self, entity: Entity) -> None:
        self.entities.remove(entity)
        entity.scene = None

    def update(self, dt: float, input: Input) -> None:
        for entity in tuple(self.entities):
            entity.x += entity.velocity_x * dt
            entity.y += entity.velocity_y * dt
            entity.update(dt, input)

    def draw(self, surface) -> None:
        pg = _pygame()
        c = (self.background & 255, (self.background >> 8) & 255, (self.background >> 16) & 255)
        surface.fill(c)
        for entity in sorted(self.entities, key=lambda item: item.z):
            entity.draw(surface, self.camera_x, self.camera_y)


class Game:
    """Window, input manager, clock, and main loop for a Luma 2D game."""
    def __init__(self, title: str = "Luma game", width: int = 960, height: int = 540,
                 *, resizable: bool = True, target_fps: int = 60):
        if width < 1 or height < 1 or target_fps < 1:
            raise ValueError("width, height, and target_fps must be positive")
        self.title, self.width, self.height = title, int(width), int(height)
        self.resizable, self.target_fps = bool(resizable), int(target_fps)
        self.scene = Scene()
        self.running = False
        self._on_update: Callable[[float, Input], None] | None = None
        self._on_draw: Callable[[object], None] | None = None

    def run(self, *, update: Callable[[float, Input], None] | None = None,
            draw: Callable[[object], None] | None = None) -> None:
        """Open the window and run until it is closed or ``stop()`` is called.

        ``update(dt, input)`` receives elapsed seconds and current input.
        ``draw(surface)`` is an optional callback for custom pygame drawing.
        """
        pg = _pygame()
        pg.init()
        flags = pg.RESIZABLE if self.resizable else 0
        screen = pg.display.set_mode((self.width, self.height), flags)
        pg.display.set_caption(self.title)
        clock = pg.time.Clock()
        self.running = True
        self._on_update, self._on_draw = update, draw
        try:
            while self.running:
                pressed: set[int] = set(); released: set[int] = set()
                mouse_pressed: set[int] = set(); mouse_released: set[int] = set()
                for event in pg.event.get():
                    if event.type == pg.QUIT:
                        self.running = False
                    elif event.type == pg.KEYDOWN:
                        pressed.add(event.key)
                    elif event.type == pg.KEYUP:
                        released.add(event.key)
                    elif event.type == pg.MOUSEBUTTONDOWN:
                        mouse_pressed.add(event.button)
                    elif event.type == pg.MOUSEBUTTONUP:
                        mouse_released.add(event.button)
                    elif event.type == pg.VIDEORESIZE and self.resizable:
                        screen = pg.display.set_mode(event.size, flags)
                mx, my = pg.mouse.get_pos()
                state = Input(pg.key.get_pressed(), mx, my, tuple(pg.mouse.get_pressed()),
                              pressed, released, mouse_pressed, mouse_released)
                dt = min(clock.tick(self.target_fps) / 1000.0, 0.1)
                self.scene.update(dt, state)
                if update is not None:
                    update(dt, state)
                self.scene.draw(screen)
                if draw is not None:
                    draw(screen)
                pg.display.flip()
        finally:
            self.running = False
            pg.quit()

    def stop(self) -> None:
        """Ask the game loop to exit after its current frame."""
        self.running = False

    @staticmethod
    def load_texture(path: str | Path):
        """Load an image as a texture usable by an ``Entity``."""
        pg = _pygame()
        # Avoid convert_alpha(), which requires an active display; users often
        # load textures while preparing their scene before Game.run().
        return pg.image.load(str(path))

    @staticmethod
    def image_texture(device: Device):
        """Convert a finished Luma framebuffer into a drawable pygame texture."""
        pg = _pygame()
        raw = bytearray(len(device.pixels) * 3)
        for i, packed in enumerate(device.pixels):
            raw[i * 3:i * 3 + 3] = bytes((packed & 255, (packed >> 8) & 255, (packed >> 16) & 255))
        return pg.image.frombytes(bytes(raw), (device.width, device.height), "RGB")
