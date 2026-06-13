import pygame
from pygame import Surface

from core.actuator import Actuator
from view.drawable import Drawable


class Motor(Actuator[float], Drawable):
    def __init__(self, name: str):
        super().__init__(name)

    def update(self, dt: float) -> None:
        _ = dt
        pass

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        pass

    @staticmethod
    def _value_to_rgb(value):
        if value < 0:
            t = value + 1
            r = 255
            g = int(255 * t)
            b = int(255 * t)
        else:
            t = value
            r = int(255 * (1 - t))
            g = 255
            b = int(255 * (1 - t))
        return r, g, b

    def draw(
        self,
        surface: Surface,
    ) -> None:
        value = self.get_input() or 0.0
        color = self._value_to_rgb(value)
        offset_x, offset_y = self._get_local_offset()
        origin_x = surface.get_width() // 2
        origin_y = surface.get_height() // 2
        center = (int(origin_x + offset_x), int(origin_y + offset_y))
        pygame.draw.rect(surface, color, (center[0]-16/2, center[1]-6/2, 16, 6))

    def _get_local_offset(self) -> tuple[float, float]:
        if self.name == "left_motor":
            return 0.0, -20.0
        if self.name == "right_motor":
            return 0.0, 20.0
        return 0.0, 0.0
