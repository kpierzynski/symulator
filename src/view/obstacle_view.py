from pathlib import Path

import pygame
from pygame import Surface

from view.collidable import ICollidable
from view.drawable import Drawable
from view.ipicture import IPicture
from view.inspectable import IInspectable, InspectableAction


class ObstacleView(Drawable, ICollidable, IInspectable, IPicture):
    def __init__(
        self,
        obstacle_id: int,
        points: list[tuple[float, float]],
        picture: dict | None = None,
    ):
        normalized_points = self._normalize_points(points)
        self._validate_polygon(normalized_points)

        self.obstacle_id = obstacle_id
        self.points = normalized_points
        self._picture_angle_deg = 0.0
        self._has_picture = False

        if picture is not None:
            path = picture.get("path")
            scale = picture.get("scale", 1.0)
            rotation = picture.get("rotation", 0.0)
            translation: tuple[float, float] = picture.get("translation")

            IPicture.__init__(
                self,
                picture_path=path,
                picture_scale=scale,
                picture_rotation_offset_deg=0.0,
                picture_translation_offset=translation,
            )

            self._picture_angle_deg = rotation
            self._has_picture = True

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        pass

    def draw(self, surface: Surface) -> None:
        if self._has_picture:
            self.draw_picture(
                surface,
                origin=(self.x, self.y),
                angle=self._picture_angle_deg,
            )
        pygame.draw.lines(surface, (255, 255, 255), True, self.points, 1)

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return [self.points]

    def get_inspectable_id(self) -> str:
        return f"obstacle:{self.obstacle_id}"

    def get_display_name(self) -> str:
        return f"Obstacle {self.obstacle_id}"

    def get_fields(self) -> dict[str, float | str]:
        return {"x": self.x, "y": self.y}

    def set_numeric_field(self, name: str, value: float) -> None:
        if name == "x":
            self.x = value
            return
        if name == "y":
            self.y = value

    def get_actions(self) -> list[InspectableAction]:
        return []

    @property
    def x(self) -> float:
        return sum(px for px, _ in self.points) / len(self.points)

    @x.setter
    def x(self, value: float) -> None:
        dx = value - self.x
        self._translate(dx, 0.0)

    @property
    def y(self) -> float:
        return sum(py for _, py in self.points) / len(self.points)

    @y.setter
    def y(self, value: float) -> None:
        dy = value - self.y
        self._translate(0.0, dy)

    @staticmethod
    def _normalize_points(
        points: list[tuple[float, float]],
    ) -> list[tuple[float, float]]:
        if len(points) >= 2 and points[0] == points[-1]:
            return points[:-1]
        return points

    @staticmethod
    def _validate_polygon(points: list[tuple[float, float]]) -> None:
        if len(points) < 3:
            raise ValueError("Obstacle polygon must have at least 3 edges.")

        if len(set(points)) < 3:
            raise ValueError("Obstacle polygon must contain at least 3 unique points.")

        # Non-zero area check rejects degenerate / non-closed polygon definitions.
        area2 = 0.0
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            area2 += (x1 * y2) - (x2 * y1)
        if area2 == 0.0:
            raise ValueError("Obstacle polygon must form a closed non-degenerate figure.")

    def _translate(self, dx: float, dy: float) -> None:
        self.points = [(px + dx, py + dy) for px, py in self.points]
