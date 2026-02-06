import pygame
from pygame import Surface

from view.collidable import ICollidable
from view.drawable import Drawable


class ObstacleView(Drawable, ICollidable):
    def __init__(self, points: list[tuple[float, float]]):
        self.points = points

    def update_draw(self, dt: float) -> None:
        pass

    def draw(self, surface: Surface) -> None:
        if len(self.points) < 2:
            return
        pygame.draw.lines(surface, (255, 255, 255), True, self.points, 1)

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return [self.points]
