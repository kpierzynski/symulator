from pathlib import Path

import pygame
from pygame import Surface


class IPicture:
    def __init__(self,
                 picture_path: str | Path,
                 picture_scale: float,
                 picture_rotation_offset_deg: float,
                 ) -> None:
        assert picture_scale > 0.0

        self._picture_path = Path(picture_path)
        self._picture_scale = picture_scale
        self._picture_rotation_offset_deg = picture_rotation_offset_deg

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
        rotated_picture = pygame.transform.rotate(
            self._picture_surface,
            -angle + self._picture_rotation_offset_deg,
        )
        picture_rect = rotated_picture.get_rect(center=(int(origin[0]), int(origin[1])))
        surface.blit(rotated_picture, picture_rect.topleft)
