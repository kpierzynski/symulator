from abc import ABC, abstractmethod

from pygame import Surface


class Drawable(ABC):
    @abstractmethod
    def update_draw(self, dt: float, world: object | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def draw(self, surface: Surface, scale: int = 1) -> None:
        """Draw in world units, multiplied by the rendering scale."""
        raise NotImplementedError
