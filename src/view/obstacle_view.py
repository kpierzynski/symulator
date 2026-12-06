import pygame
from pygame import Surface

from core.collidable import ICollidable
from core.scene_objects import Obstacle
from view.drawable import Drawable
from view.ipicture import IPicture
from view.inspectable import IInspectable, InspectableAction


class ObstacleView(Drawable, ICollidable, IInspectable, IPicture):
    def __init__(
        self,
        obstacle_id: int | None = None,
        points: list[tuple[float, float]] | None = None,
        picture: dict | None = None,
        *,
        model: Obstacle | None = None,
    ):
        if model is None:
            if obstacle_id is None or points is None:
                raise ValueError("An obstacle model or id and points are required")
            model = Obstacle(obstacle_id, points)
        self.model = model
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

    def draw(self, surface: Surface, scale: int = 1) -> None:
        if self._has_picture:
            self.draw_picture(
                surface,
                origin=(self.x, self.y),
                angle=self._picture_angle_deg,
                scale=scale,
            )
        points = [(x * scale, y * scale) for x, y in self.points]
        pygame.draw.lines(surface, (255, 255, 255), True, points, scale)

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return self.model.get_polygons()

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

    def get_editable_fields(self) -> tuple[str, ...]:
        return "x", "y"

    @property
    def obstacle_id(self) -> int:
        return self.model.obstacle_id

    @property
    def points(self) -> list[tuple[float, float]]:
        return self.model.points

    @property
    def x(self) -> float:
        return self.model.x

    @x.setter
    def x(self, value: float) -> None:
        self.model.x = value

    @property
    def y(self) -> float:
        return self.model.y

    @y.setter
    def y(self, value: float) -> None:
        self.model.y = value
