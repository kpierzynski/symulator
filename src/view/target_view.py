from pathlib import Path

import pygame
from pygame import Surface

from view.collidable import ICollidable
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
        target_id: int,
        position: tuple[float, float],
        radius: float = 20.0,
    ) -> None:
        assert radius > 0

        self.target_id = target_id
        self.x = float(position[0])
        self.y = float(position[1])
        self.radius = float(radius)

        IPicture.__init__(
            self,
            picture_path=self.IMAGE_PATH,
            picture_scale=self.IMAGE_SCALE,
            picture_rotation_offset_deg=self.IMAGE_ROTATION_DEG,
            picture_translation_offset=self.IMAGE_TRANSLATION,
        )

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        return

    def draw(self, surface: Surface) -> None:
        self.draw_picture(surface, origin=(self.x, self.y), angle=self.IMAGE_ROTATION_DEG)

        pygame.draw.circle(
            surface,
            (255, 210, 80),
            (int(self.x), int(self.y)),
            int(self.radius),
            2,
        )

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        r = self.radius
        return [[
            (self.x - r, self.y - r),
            (self.x + r, self.y - r),
            (self.x + r, self.y + r),
            (self.x - r, self.y + r),
        ]]

    def get_inspectable_id(self) -> str:
        return f"target:{self.target_id}"

    def get_display_name(self) -> str:
        return f"Target {self.target_id}"

    def get_numeric_fields(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y}

    def set_numeric_field(self, name: str, value: float) -> None:
        if name == "x":
            self.x = value
            return
        if name == "y":
            self.y = value

    def get_actions(self) -> list[InspectableAction]:
        return []
