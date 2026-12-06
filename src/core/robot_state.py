"""Physical robot state and kinematics, independent of its visualization."""

from dataclasses import dataclass
import math

from core.collidable import ICollidable


@dataclass
class RobotState(ICollidable):
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    radius: float = 20.0
    max_speed: float = 100.0
    wheel_base: float = 40.0

    @property
    def pose(self) -> tuple[float, float, float]:
        return self.x, self.y, self.heading

    @pose.setter
    def pose(self, value: tuple[float, float, float]) -> None:
        self.x, self.y, self.heading = value

    def integrate(self, left: float, right: float, dt: float) -> None:
        v_left = left * self.max_speed
        v_right = right * self.max_speed
        v = (v_left + v_right) / 2.0
        omega = (v_right - v_left) / self.wheel_base
        self.heading += math.degrees(omega) * dt
        heading_rad = math.radians(self.heading)
        self.x += math.cos(heading_rad) * v * dt
        self.y += math.sin(heading_rad) * v * dt

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        vertices = []
        for i in range(16):
            angle = math.radians(i * (360 / 16))
            vertices.append((self.x + math.cos(angle) * self.radius, self.y + math.sin(angle) * self.radius))
        return [vertices]
