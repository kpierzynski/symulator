from pathlib import Path

import pygame
from pygame import Surface

from core.collidable import ICollidable
from core.scene_objects import Target
from view.drawable import Drawable
from view.inspectable import IInspectable, InspectableAction
from view.ipicture import IPicture


class TargetView(Drawable, ICollidable, IInspectable, IPicture):
    IMAGE_PATH = Path(__file__).resolve().parent.parent / "assets" / "target.png"
    IMAGE_SCALE = 0.6
    IMAGE_ROTATION_DEG = 0.0
    IMAGE_TRANSLATION = (5.0, -5.0)

    def __init__(
        self,
        target_id: int | None = None,
        position: tuple[float, float] | None = None,
        radius: float = 20.0,
        *,
        model: Target | None = None,
    ) -> None:
        if model is None:
            if target_id is None or position is None:
                raise ValueError("A target model or id and position are required")
            model = Target(target_id, float(position[0]), float(position[1]), float(radius))
        self.model = model

        IPicture.__init__(
            self,
            picture_path=self.IMAGE_PATH,
            picture_scale=self.IMAGE_SCALE,
            picture_rotation_offset_deg=self.IMAGE_ROTATION_DEG,
            picture_translation_offset=self.IMAGE_TRANSLATION,
        )

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        pass

    def draw(self, surface: Surface, scale: int = 1) -> None:
        self.draw_picture(surface, origin=(self.x, self.y), angle=self.IMAGE_ROTATION_DEG, scale=scale)

        pygame.draw.circle(
            surface,
            (255, 210, 80),
            (round(self.x * scale), round(self.y * scale)),
            round(self.radius * scale),
            2 * scale,
        )

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return self.model.get_polygons()

    @property
    def target_id(self) -> int:
        return self.model.target_id

    @property
    def radius(self) -> float:
        return self.model.radius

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

    def get_inspectable_id(self) -> str:
        return f"target:{self.target_id}"

    def get_display_name(self) -> str:
        return f"Target {self.target_id}"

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
