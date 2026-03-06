import math

import pygame
from pygame import Surface

from actuators.tower_led import TowerLed
from core.sensor import Sensor
from view.drawable import Drawable

Point = tuple[float, float]


class CameraSensor(Sensor, Drawable):
    def __init__(self, angle_deg: float, range_px: float) -> None:
        assert 0 <= angle_deg <= 360
        assert range_px > 0.0

        super().__init__("CameraSensor")
        self.angle_deg = angle_deg
        self.range_px = range_px
        self._has_visible_robot = False
        self.last_seen_leds: dict[int, str] = {}

    def update(self, dt: float, world, robot) -> None:
        _ = dt, world, robot
        self._has_visible_robot = False
        self.last_seen_leds = {}

        robot_view = self._find_robot_view(world, robot)
        if robot_view is None:
            return

        origin = (robot_view.x, robot_view.y)
        heading = robot_view.heading

        for target_view in world.views:
            if target_view.robot is robot:
                continue

            target = (target_view.x, target_view.y)
            dx = target[0] - origin[0]
            dy = target[1] - origin[1]
            distance = math.hypot(dx, dy)
            if distance > self.range_px:
                continue

            bearing = math.degrees(math.atan2(dy, dx))
            delta = self._normalize_angle_deg(bearing - heading)
            if abs(delta) > (self.angle_deg / 2.0):
                continue

            if self._is_occluded(origin, target, world):
                continue

            tower_led = self._find_tower_led(target_view.robot)
            if tower_led is not None:
                self.last_seen_leds[target_view.robot.robot_id] = tower_led.led
            self._has_visible_robot = True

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
        fill_color = (80, 220, 120, 48) if self._has_visible_robot else (80, 200, 255, 48)
        line_color = (120, 255, 170, 180) if self._has_visible_robot else (120, 220, 255, 180)
        pygame.draw.polygon(surface, fill_color, points)
        pygame.draw.lines(surface, line_color, False, arc_points, 1)
        pygame.draw.line(surface, line_color, (camera_x, camera_y), arc_points[0], 1)
        pygame.draw.line(surface, line_color, (camera_x, camera_y), arc_points[-1], 1)

    @staticmethod
    def _find_robot_view(world, robot):
        for view in world.views:
            if view.robot is robot:
                return view
        return None

    @staticmethod
    def _find_tower_led(robot) -> TowerLed | None:
        for actuator in robot.actuators:
            if isinstance(actuator, TowerLed):
                return actuator
        return None

    def _is_occluded(self, origin: Point, target: Point, world) -> bool:
        for obstacle in world.obstacles:
            for polygon in obstacle.get_polygons():
                if len(polygon) < 2:
                    continue
                for idx in range(len(polygon)):
                    start = polygon[idx]
                    end = polygon[(idx + 1) % len(polygon)]
                    if self._segments_intersect(origin, target, start, end):
                        return True
        return False

    @staticmethod
    def _segments_intersect(a1: Point, a2: Point, b1: Point, b2: Point) -> bool:
        ax = a2[0] - a1[0]
        ay = a2[1] - a1[1]
        bx = b2[0] - b1[0]
        by = b2[1] - b1[1]

        denominator = CameraSensor._cross(ax, ay, bx, by)
        if abs(denominator) < 1e-9:
            return False

        qpx = b1[0] - a1[0]
        qpy = b1[1] - a1[1]
        t = CameraSensor._cross(qpx, qpy, bx, by) / denominator
        u = CameraSensor._cross(qpx, qpy, ax, ay) / denominator

        # Treat only strict interior intersections as occlusion.
        epsilon = 1e-6
        return epsilon < t < (1.0 - epsilon) and 0.0 <= u <= 1.0

    @staticmethod
    def _cross(ax: float, ay: float, bx: float, by: float) -> float:
        return (ax * by) - (ay * bx)

    @staticmethod
    def _normalize_angle_deg(angle: float) -> float:
        return ((angle + 180.0) % 360.0) - 180.0
