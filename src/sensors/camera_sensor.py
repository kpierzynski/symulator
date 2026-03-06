import math

import pygame
from pygame import Surface

from core.sensor import Sensor
from view.drawable import Drawable


class CameraSensor(Sensor, Drawable):
    def __init__(self, angle_deg: float, range_px: float) -> None:
        assert 0 <= angle_deg <= 360
        assert range_px > 0.0

        super().__init__("CameraSensor")
        self.angle_deg = angle_deg
        self.range_px = range_px

    def update(self, dt: float, world, robot) -> None:
        _ = dt, world, robot
        return

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        return

    def draw(self, surface: Surface) -> None:
        center_x = surface.get_width() // 2
        center_y = surface.get_height() // 2
        camera_x = center_x
        camera_y = center_y

        half_fov_rad = math.radians(self.angle_deg / 2.0)
        arc_segments = max(24, int(self.angle_deg))
        arc_points: list[tuple[float, float]] = []
        for i in range(arc_segments + 1):
            t = i / arc_segments
            angle = -half_fov_rad + (2.0 * half_fov_rad * t)
            x = camera_x + math.cos(angle) * self.range_px
            y = camera_y + math.sin(angle) * self.range_px
            arc_points.append((x, y))

        points: list[tuple[float, float]] = [(camera_x, camera_y), *arc_points]
        pygame.draw.polygon(surface, (80, 200, 255, 48), points)
        pygame.draw.lines(surface, (120, 220, 255, 180), False, arc_points, 1)
        pygame.draw.line(surface, (120, 220, 255, 180), (camera_x, camera_y), arc_points[0], 1)
        pygame.draw.line(surface, (120, 220, 255, 180), (camera_x, camera_y), arc_points[-1], 1)
