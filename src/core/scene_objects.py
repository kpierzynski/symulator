"""Geometry shared by simulation sensors, collision handling and views."""

from dataclasses import dataclass

from core.collidable import ICollidable


class Obstacle(ICollidable):
    def __init__(self, obstacle_id: int, points: list[tuple[float, float]]):
        self.obstacle_id = obstacle_id
        self.points = points[:-1] if len(points) >= 2 and points[0] == points[-1] else list(points)
        if len(set(self.points)) < 3:
            raise ValueError("Obstacle polygon must contain at least 3 unique points.")
        area2 = sum(
            x1 * y2 - x2 * y1
            for (x1, y1), (x2, y2) in zip(self.points, self.points[1:] + self.points[:1])
        )
        if area2 == 0.0:
            raise ValueError("Obstacle polygon must form a closed non-degenerate figure.")

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return [self.points]

    @property
    def x(self) -> float:
        return sum(x for x, _ in self.points) / len(self.points)

    @x.setter
    def x(self, value: float) -> None:
        dx = value - self.x
        self.points = [(x + dx, y) for x, y in self.points]

    @property
    def y(self) -> float:
        return sum(y for _, y in self.points) / len(self.points)

    @y.setter
    def y(self, value: float) -> None:
        dy = value - self.y
        self.points = [(x, y + dy) for x, y in self.points]


@dataclass
class Target(ICollidable):
    target_id: int
    x: float
    y: float
    radius: float = 20.0

    def __post_init__(self) -> None:
        if self.radius <= 0:
            raise ValueError("Target radius must be positive")

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        # Preserve the original square collision shape, including corner contacts.
        r = self.radius
        return [[(self.x - r, self.y - r), (self.x + r, self.y - r),
                 (self.x + r, self.y + r), (self.x - r, self.y + r)]]
