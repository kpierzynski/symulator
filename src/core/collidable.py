from abc import ABC, abstractmethod


class ICollidable(ABC):
    @abstractmethod
    def get_polygons(self) -> list[list[tuple[float, float]]]:
        raise NotImplementedError

    def contains_point(self, point: tuple[float, float]) -> bool:
        for polygon in self.get_polygons():
            if self._point_in_polygon(point, polygon):
                return True
        return False

    @staticmethod
    def _point_in_polygon(
        point: tuple[float, float],
        polygon: list[tuple[float, float]],
    ) -> bool:
        if len(polygon) < 3:
            return False
        px, py = point
        inside = False
        j = len(polygon) - 1
        for i in range(len(polygon)):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            intersects = (yi > py) != (yj > py)
            if intersects:
                x_at_y = (xj - xi) * (py - yi) / (yj - yi) + xi
                if px < x_at_y:
                    inside = not inside
            j = i
        return inside
