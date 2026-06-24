import math
from typing import Literal

import pygame
from pygame import Surface

from core.event import Event
from core.sensor import Sensor
from view.collidable import ICollidable
from view.collision_system import CollisionSystem
from view.drawable import Drawable

Point = tuple[float, float]
BumperPosition = Literal["front", "rear", "left", "right"]


class _BumperProbe(ICollidable):
    def __init__(self, polygon: list[Point]):
        self._polygon = polygon

    def get_polygons(self) -> list[list[Point]]:
        return [self._polygon]


class BumperSensor(Sensor, Drawable):
    ROBOT_RADIUS = 20.0

    def __init__(
        self,
        position: BumperPosition,
        *,
        width: float = 32.0,
        depth: float = 9.0,
    ):
        assert position in ("front", "rear", "left", "right")
        assert width > 0.0
        assert depth > 0.0

        super().__init__(f"{position}_bumper")
        self.position = position
        self.width = width
        self.depth = depth
        self._pressed = False

    def update(self, dt: float, world, robot) -> None:
        robot_view = self._find_robot_view(world, robot)
        if robot_view is None:
            self._pressed = False
            self.publish(Event[bool](False))
            return

        probe = _BumperProbe(self._build_probe_polygon(robot_view))
        self._pressed = self._is_probe_pressed(probe, world, robot)
        self.publish(Event[bool](self._pressed))

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        pass

    def draw(self, surface: Surface) -> None:
        color = (255, 70, 70) if self._pressed else (120, 120, 120)
        center_x = surface.get_width() // 2
        center_y = surface.get_height() // 2
        center_distance = self.ROBOT_RADIUS + (self.depth / 2.0)
        rect = self._local_rect(center_x, center_y, center_distance)
        pygame.draw.rect(surface, color, rect, 0)

    def _build_probe_polygon(self, robot_view) -> list[Point]:
        heading_rad = math.radians(robot_view.heading)
        forward = (math.cos(heading_rad), math.sin(heading_rad))
        right = (-forward[1], forward[0])
        direction = self._direction()

        center_distance = self.ROBOT_RADIUS + (self.depth / 2.0)
        half_depth = self.depth / 2.0
        half_width = self.width / 2.0

        if self.position in ("front", "rear"):
            center = (
                robot_view.x + forward[0] * center_distance * direction,
                robot_view.y + forward[1] * center_distance * direction,
            )
            depth_axis = forward
            width_axis = right
        else:
            center = (
                robot_view.x + right[0] * center_distance * direction,
                robot_view.y + right[1] * center_distance * direction,
            )
            depth_axis = right
            width_axis = forward

        return [
            self._offset(center, depth_axis, width_axis, -half_depth, -half_width),
            self._offset(center, depth_axis, width_axis, half_depth, -half_width),
            self._offset(center, depth_axis, width_axis, half_depth, half_width),
            self._offset(center, depth_axis, width_axis, -half_depth, half_width),
        ]

    def _local_rect(
        self,
        center_x: int,
        center_y: int,
        center_distance: float,
    ) -> pygame.Rect:
        direction = self._direction()
        if self.position in ("front", "rear"):
            rect = pygame.Rect(0, 0, int(self.depth), int(self.width))
            rect.center = (int(center_x + center_distance * direction), center_y)
            return rect

        rect = pygame.Rect(0, 0, int(self.width), int(self.depth))
        rect.center = (center_x, int(center_y + center_distance * direction))
        return rect

    def _direction(self) -> float:
        if self.position in ("front", "right"):
            return 1.0
        return -1.0

    def _is_probe_pressed(self, probe: ICollidable, world, robot) -> bool:
        for view in world.views:
            if view.robot is robot:
                continue
            if CollisionSystem.is_colliding(probe, view):
                return True

        for target in world.targets:
            if CollisionSystem.is_colliding(probe, target):
                return True

        if world.controls_panel.obstacles_enabled:
            for obstacle in world.obstacles:
                if CollisionSystem.is_colliding(probe, obstacle):
                    return True

        return False

    @staticmethod
    def _offset(
        center: Point,
        forward: Point,
        right: Point,
        forward_offset: float,
        right_offset: float,
    ) -> Point:
        return (
            center[0] + (forward[0] * forward_offset) + (right[0] * right_offset),
            center[1] + (forward[1] * forward_offset) + (right[1] * right_offset),
        )

    @staticmethod
    def _find_robot_view(world, robot):
        return next((view for view in world.views if view.robot is robot), None)
