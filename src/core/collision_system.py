from core.collidable import ICollidable


class CollisionSystem:
    @staticmethod
    def is_colliding(a: ICollidable, b: ICollidable) -> bool:
        for poly_a in a.get_polygons():
            for poly_b in b.get_polygons():
                if CollisionSystem._polygons_collide(poly_a, poly_b):
                    return True
        return False

    @staticmethod
    def _polygons_collide(
        poly_a: list[tuple[float, float]],
        poly_b: list[tuple[float, float]],
    ) -> bool:
        if len(poly_a) < 3 or len(poly_b) < 3:
            return False
        for axis in CollisionSystem._axes(poly_a) + CollisionSystem._axes(poly_b):
            min_a, max_a = CollisionSystem._project(poly_a, axis)
            min_b, max_b = CollisionSystem._project(poly_b, axis)
            if max_a < min_b or max_b < min_a:
                return False
        return True

    @staticmethod
    def _axes(poly: list[tuple[float, float]]) -> list[tuple[float, float]]:
        axes: list[tuple[float, float]] = []
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            dx = x2 - x1
            dy = y2 - y1
            if dx == 0.0 and dy == 0.0:
                continue
            axes.append((-dy, dx))
        return axes

    @staticmethod
    def _project(
        poly: list[tuple[float, float]],
        axis: tuple[float, float],
    ) -> tuple[float, float]:
        ax, ay = axis
        min_p = (poly[0][0] * ax) + (poly[0][1] * ay)
        max_p = min_p
        for x, y in poly[1:]:
            p = (x * ax) + (y * ay)
            min_p = min(min_p, p)
            max_p = max(max_p, p)
        return min_p, max_p
