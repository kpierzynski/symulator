import math

from view.collidable import ICollidable


class CollisionSystem:
    @staticmethod
    def is_colliding(a: ICollidable, b: ICollidable) -> bool:
        (ax, ay), ar = CollisionSystem._bounding_circle(a.get_polygon())
        (bx, by), br = CollisionSystem._bounding_circle(b.get_polygon())
        dx = ax - bx
        dy = ay - by
        return (dx * dx + dy * dy) <= (ar + br) * (ar + br)

    @staticmethod
    def _bounding_circle(
        polygon: list[tuple[float, float]],
    ) -> tuple[tuple[float, float], float]:
        if not polygon:
            return (0.0, 0.0), 0.0
        cx = sum(x for x, _ in polygon) / len(polygon)
        cy = sum(y for _, y in polygon) / len(polygon)
        radius = 0.0
        for x, y in polygon:
            radius = max(radius, math.hypot(x - cx, y - cy))
        return (cx, cy), radius
