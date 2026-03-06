import math

from pygame import Surface

from core.publisher import Event
from core.sensor import Sensor
from view.drawable import Drawable

Point = tuple[float, float]


class DistanceSensor(Sensor, Drawable):
    def __init__(self, max_range: float = 1000.0):
        super().__init__("DistanceSensor")
        self._max_range = max_range
        self._last_distance = max_range

    @property
    def last_distance(self) -> float:
        return self._last_distance

    def update(self, dt: float, world, robot) -> None:
        _ = dt
        distance = self._distance_to_closest_obstacle(world, robot)
        self._last_distance = distance
        self.publish(Event[float](distance))

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        return

    def draw(self, surface: Surface) -> None:
        _ = surface
        return

    def _distance_to_closest_obstacle(self, world, robot) -> float:
        robot_view = self._find_robot_view(world, robot)
        if robot_view is None:
            return self._max_range

        x, y, heading_deg = robot_view.x, robot_view.y, robot_view.heading
        heading_rad = math.radians(heading_deg)
        ray_direction = (math.cos(heading_rad), math.sin(heading_rad))

        closest = self._max_range
        for obstacle in world.obstacles:
            for polygon in obstacle.get_polygons():
                if len(polygon) < 2:
                    continue
                for idx in range(len(polygon)):
                    start = polygon[idx]
                    end = polygon[(idx + 1) % len(polygon)]
                    distance = self._ray_segment_distance(
                        origin=(x, y),
                        direction=ray_direction,
                        segment_start=start,
                        segment_end=end,
                    )
                    if distance is None:
                        continue
                    if 0.0 <= distance <= self._max_range:
                        closest = min(closest, distance)

        return closest

    @staticmethod
    def _find_robot_view(world, robot):
        for view in world.views:
            if view.robot is robot:
                return view
        return None

    @staticmethod
    def _ray_segment_distance(
            origin: Point,
            direction: Point,
            segment_start: Point,
            segment_end: Point,
    ) -> float | None:
        ox, oy = origin
        rx, ry = direction
        x1, y1 = segment_start
        x2, y2 = segment_end
        sx = x2 - x1
        sy = y2 - y1

        denominator = DistanceSensor._cross(rx, ry, sx, sy)
        if abs(denominator) < 1e-9:
            return None

        qpx = x1 - ox
        qpy = y1 - oy
        t = DistanceSensor._cross(qpx, qpy, sx, sy) / denominator
        u = DistanceSensor._cross(qpx, qpy, rx, ry) / denominator
        if t < 0.0:
            return None
        if u < 0.0 or u > 1.0:
            return None

        # `direction` is normalized, so `t` is world distance.
        return t

    @staticmethod
    def _cross(ax: float, ay: float, bx: float, by: float) -> float:
        return (ax * by) - (ay * bx)
