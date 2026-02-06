import math
import pygame
from pygame import Surface

from core.robot import Robot
from view.drawable import Drawable


class RobotView(Drawable):
    def __init__(self, robot: Robot, position: tuple[int, int] = (0, 0)  ):
        self.robot = robot

        self.x, self.y = position
        self.heading = 0.0

    def update_draw(self, dt: float) -> None:
        self.robot.update(dt)

        left = self._get_motor_input("left_motor")
        right = self._get_motor_input("right_motor")

        max_speed = 100.0
        wheel_base = 40.0

        v_left = left * max_speed
        v_right = right * max_speed
        v = (v_left + v_right) / 2.0
        omega = (v_right - v_left) / wheel_base

        self.heading += omega * dt
        self.x += math.cos(self.heading) * v * dt
        self.y += math.sin(self.heading) * v * dt

    def draw(self, surface: Surface) -> None:
        color = (255, 255, 255)
        center = (int(self.x), int(self.y))
        pygame.draw.circle(surface, color, center, 20, 4)

        nose_length = 24
        nose_x = self.x + math.cos(self.heading) * nose_length
        nose_y = self.y + math.sin(self.heading) * nose_length
        pygame.draw.line(surface, color, center, (int(nose_x), int(nose_y)), 2)

    def _get_motor_input(self, name: str) -> float:
        for actuator in self.robot.actuators:
            if actuator.name == name:
                value = actuator.get_input()
                return float(value) if value is not None else 0.0
        return 0.0
