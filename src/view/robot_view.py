from pygame import Surface

from core.robot import Robot
from view.drawable import Drawable


class RobotView(Drawable):
    def __init__(self, robot: Robot):
        self.robot = robot

    def update_draw(self, dt: float) -> None:
        self.robot.update(dt)

    def draw(self, surface: Surface) -> None:
        pass