import pygame
from pygame import Surface

from core.robot import Robot
from view.drawable import Drawable


class RobotView(Drawable):
    def __init__(self, robot: Robot, position: tuple[int, int] = (0, 0)  ):
        self.robot = robot

        self.x, self.y = position

    def update_draw(self, dt: float) -> None:
        self.robot.update(dt)

    def draw(self, surface: Surface) -> None:
        color = (255, 255, 255)
        pygame.draw.circle(surface, color, (self.x, self.y), 20, 4)
