import math
from pathlib import Path

import pygame
from pygame import Surface


class IPicture:
    def __init__(self,
                 picture_path: str | Path,
                 picture_scale: float,
                 picture_rotation_offset_deg: float,
                 picture_translation_offset: tuple[float, float] = (0.0, 0.0),
                 ) -> None:
        assert picture_scale > 0.0

        self._picture_path = Path(picture_path)
        self._picture_scale = picture_scale
        self._picture_rotation_offset_deg = picture_rotation_offset_deg
        self._picture_translation_offset = picture_translation_offset

        loaded_image = pygame.image.load(str(self._picture_path)).convert_alpha()
        target_size = (
            max(1, int(loaded_image.get_width() * self._picture_scale)),
            max(1, int(loaded_image.get_height() * self._picture_scale)),
        )
        loaded_image = pygame.transform.smoothscale(loaded_image, target_size)
        self._picture_surface = loaded_image

    def draw_picture(
            self,
            surface: Surface,
            *,
            origin: tuple[float, float],
            angle: float,
    ) -> None:
        angle_rad = math.radians(angle)
        tx, ty = self._picture_translation_offset
        translated_origin = (
            origin[0] + (tx * math.cos(angle_rad)) - (ty * math.sin(angle_rad)),
            origin[1] + (tx * math.sin(angle_rad)) + (ty * math.cos(angle_rad)),
        )

        rotated_picture = pygame.transform.rotate(
            self._picture_surface,
            -angle + self._picture_rotation_offset_deg,
        )
        picture_rect = rotated_picture.get_rect(
            center=(int(translated_origin[0]), int(translated_origin[1])),
        )
        surface.blit(rotated_picture, picture_rect.topleft)
