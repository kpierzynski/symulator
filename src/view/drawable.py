from abc import ABC, abstractmethod

from pygame import Surface


class Drawable(ABC):
    @abstractmethod
    def update_draw(self, dt: float, world: object | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def draw(self, surface: Surface) -> None:
        raise NotImplementedError
