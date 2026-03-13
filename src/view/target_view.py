from pathlib import Path

import pygame
from pygame import Surface

from view.collidable import ICollidable
from view.drawable import Drawable
from view.inspectable import IInspectable, InspectableAction
from view.ipicture import IPicture


class TargetView(Drawable, ICollidable, IInspectable, IPicture):
    def __init__(
        self,
        target_id: int,
        position: tuple[float, float],
        radius: float = 20.0,
        picture: dict[str, str | float] | None = None,
    ) -> None:
        assert radius > 0

        self.target_id = target_id
        self.x = float(position[0])
        self.y = float(position[1])
        self.radius = float(radius)
        self._picture_angle_deg = 0.0
        self._has_picture = False

        if picture is not None:
            path = picture.get("path")
            scale = float(picture.get("scale", 1.0))
            rotation = float(picture.get("rotation", 0.0))
            IPicture.__init__(
                self,
                picture_path=path,
                picture_scale=scale,
                picture_rotation_offset_deg=0.0,
            )
            self._picture_angle_deg = rotation
            self._has_picture = True

    def update_draw(self, dt: float, world: object | None = None) -> None:
        _ = dt, world
        return

    def draw(self, surface: Surface) -> None:
        if self._has_picture:
            self.draw_picture(surface, origin=(self.x, self.y), angle=self._picture_angle_deg)
            return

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
