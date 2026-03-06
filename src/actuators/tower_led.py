from random import randint as rnd
from time import time

import pygame
from pygame import Surface

from core.actuator import Actuator
from view.drawable import Drawable


class TowerLed(Actuator[int], Drawable):
    AVAILABLE_COLORS = {
        0: (255, 0, 0),
        1: (0, 255, 0),
        2: (0, 0, 255),
    }

    LENGTH = 8

    def __init__(self, name: str) -> None:
        super().__init__(name)

        self.last_time_change: float = 0

        assert self.LENGTH > 0
        assert len(self.AVAILABLE_COLORS) > 0

        self.set_input(0)

    def set_input(self, value: int) -> None:
        assert value >= 0
        assert value < len(self.AVAILABLE_COLORS) ** self.LENGTH

        super().set_input(value)

    @property
    def led(self) -> str:
        return self.to_color_base_string(self._input)

    def to_color_base_string(self, value: int) -> str:
        base = len(self.AVAILABLE_COLORS)

        if value == 0:
            return "0".zfill(self.LENGTH)

        digits: list[str] = []
        current = value
        while current > 0:
            current, remainder = divmod(current, base)
            digits.append(str(remainder))

        return "".join(reversed(digits)).zfill(self.LENGTH)

    def draw(self, surface: Surface) -> None:
        led_width = 8
        led_height = 10
        led_gap = 2

        strip_width = (self.LENGTH * led_width) + ((self.LENGTH - 1) * led_gap)
        origin_x = surface.get_width() // 2
        origin_y = surface.get_height() // 2
        start_x = origin_x - (strip_width // 2)
        y = origin_y - 34

        for index, led_digit in enumerate(self.led):
            color_id = int(led_digit)
            color = self.AVAILABLE_COLORS[color_id]
            x = start_x + index * (led_width + led_gap)
            rect = pygame.Rect(x, y, led_width, led_height)
            pygame.draw.rect(surface, color, rect)

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        return

    def update(self, dt: float) -> None:

        if time() - self.last_time_change > 1:
            self.set_input(rnd(0, len(self.AVAILABLE_COLORS) ** self.LENGTH))
            self.last_time_change = time()
