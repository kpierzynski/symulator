import math
from dataclasses import dataclass

import pygame
from pygame import Surface

from core.event import Event
from core.sensor import Sensor
from view.drawable import Drawable

Point = tuple[float, float]


@dataclass(frozen=True)
class CameraDetection:
    object_type: str  # "robot" | "target"
    object_id: int
    horizontal_position: float  # -1.0 (max left) to 1.0 (max right)
    distance: float
    object: object


class CameraSensor(Sensor, Drawable):
    def __init__(self, angle_deg: float, range_px: float) -> None:
        assert 0 <= angle_deg <= 360
        assert range_px > 0.0

        super().__init__("CameraSensor")
        self.angle_deg = angle_deg
        self.range_px = range_px

    def update(self, dt: float, world, robot) -> None:
        detections: list[CameraDetection] = []

        origin = (robot.state.x, robot.state.y)
        heading = robot.state.heading

        for object_type, object_id, detected_object, target_position in self._iter_detectable_objects(world, robot):
            dx = target_position[0] - origin[0]
            dy = target_position[1] - origin[1]
            distance = math.hypot(dx, dy)
            if distance > self.range_px:
                continue

            bearing = math.degrees(math.atan2(dy, dx))
            delta = self._normalize_angle_deg(bearing - heading)
            half_fov = self.angle_deg / 2.0
            if abs(delta) > half_fov:
                continue

            if self._is_occluded(origin, target_position, world):
                continue

            normalized_position = 0.0 if half_fov <= 0.0 else (delta / half_fov)
            normalized_position = max(-1.0, min(1.0, normalized_position))
            detections.append(
                CameraDetection(
                    object_type=object_type,
                    object_id=object_id,
                    horizontal_position=normalized_position,
                    distance=distance,
                    object=detected_object,
                )
            )

        detections.sort(key=lambda detection: detection.distance)
        self.publish(Event[list[CameraDetection]](detections))

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        pass

    def draw(self, surface: Surface, scale: int = 1) -> None:
        self.draw_at(
            surface,
            origin=(surface.get_width() / (2 * scale), surface.get_height() / (2 * scale)),
            heading=0.0,
            scale=scale,
        )

    def draw_at(
        self,
        surface: Surface,
        *,
        origin: Point,
        heading: float,
        scale: int = 1,
    ) -> None:
        camera_x, camera_y = origin[0] * scale, origin[1] * scale

        half_fov_rad = math.radians(self.angle_deg / 2.0)
        heading_rad = math.radians(heading)
        arc_segments = max(24, int(self.angle_deg * scale))
        arc_points: list[tuple[float, float]] = []
        for i in range(arc_segments + 1):
            t = i / arc_segments
            angle = heading_rad - half_fov_rad + (2.0 * half_fov_rad * t)
            x = camera_x + math.cos(angle) * self.range_px * scale
            y = camera_y + math.sin(angle) * self.range_px * scale
            arc_points.append((x, y))

        points: list[tuple[float, float]] = [(camera_x, camera_y), *arc_points]
        # Draw directly at the final angle, without rotating a large raster layer.
        # A local alpha surface preserves transparency when the destination is RGB.
        left = math.floor(min(x for x, _ in points)) - scale
        top = math.floor(min(y for _, y in points)) - scale
        right = math.ceil(max(x for x, _ in points)) + scale + 1
        bottom = math.ceil(max(y for _, y in points)) + scale + 1
        bounds = pygame.Rect(left, top, right - left, bottom - top).clip(surface.get_clip())
        if not bounds.width or not bounds.height:
            return
        layer = pygame.Surface(bounds.size, pygame.SRCALPHA)
        local_points = [(x - bounds.x, y - bounds.y) for x, y in points]
        local_arc = local_points[1:]
        local_origin = local_points[0]
        fill_color = (80, 200, 255, 48)
        line_color = (120, 220, 255, 180)
        pygame.draw.polygon(layer, fill_color, local_points)
        pygame.draw.lines(layer, line_color, False, local_arc, scale)
        pygame.draw.line(layer, line_color, local_origin, local_arc[0], scale)
        pygame.draw.line(layer, line_color, local_origin, local_arc[-1], scale)
        surface.blit(layer, bounds.topleft)

    @staticmethod
    def _iter_detectable_objects(world, robot):
        for other in world.robots:
            if other is robot:
                continue
            yield (
                "robot",
                other.robot_id,
                other,
                (other.state.x, other.state.y),
            )

        for target in world.targets:
            yield "target", target.target_id, target, (target.x, target.y)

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
