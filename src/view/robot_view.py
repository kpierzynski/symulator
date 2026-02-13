import math
import pygame
from pygame import Surface

from core.robot import Robot
from view.drawable import Drawable
from view.collidable import ICollidable


class RobotView(Drawable, ICollidable):
    def __init__(self, robot: Robot, position: tuple[int, int] = (0, 0), heading: float = 0.0  ) -> None:
        self.robot = robot

        self.x, self.y = position
        self.heading = heading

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
        omega_deg = math.degrees(omega)

        self.heading += omega_deg * dt
        heading_rad = math.radians(self.heading)
        self.x += math.cos(heading_rad) * v * dt
        self.y += math.sin(heading_rad) * v * dt

    def draw(self, surface: Surface) -> None:
        color = (255, 255, 255)
        center = (int(self.x), int(self.y))
        pygame.draw.circle(surface, color, center, 20, 4)

        nose_length = 24
        heading_rad = math.radians(self.heading)
        nose_x = self.x + math.cos(heading_rad) * nose_length
        nose_y = self.y + math.sin(heading_rad) * nose_length
        pygame.draw.line(surface, color, center, (int(nose_x), int(nose_y)), 2)

    def _get_motor_input(self, name: str) -> float:
        for actuator in self.robot.actuators:
            if actuator.name == name:
                value = actuator.get_input()
                return float(value) if value is not None else 0.0
        return 0.0

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        radius = 20.0
        vertices: list[tuple[float, float]] = []
        for i in range(16):
            angle = math.radians(i * (360 / 16))
            x = self.x + math.cos(angle) * radius
            y = self.y + math.sin(angle) * radius
            vertices.append((x, y))
        return [vertices]

    def contains_point(self, point: tuple[float, float]) -> bool:
        for polygon in self.get_polygons():
            if self._point_in_polygon(point, polygon):
                return True
        return False

    def get_robot_info(self) -> dict[str, str]:
        left = self._get_motor_input("left_motor")
        right = self._get_motor_input("right_motor")
        return {
            "id": str(self.robot.robot_id),
            "pos": f"({self.x:.1f}, {self.y:.1f})",
            "heading": f"{self.heading:.1f} deg",
            "motors": f"L={left:.2f} R={right:.2f}",
        }

    @staticmethod
    def _point_in_polygon(
        point: tuple[float, float],
        polygon: list[tuple[float, float]],
    ) -> bool:
        if len(polygon) < 3:
            return False
        px, py = point
        inside = False
        j = len(polygon) - 1
        for i in range(len(polygon)):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            intersects = (yi > py) != (yj > py)
            if intersects:
                x_at_y = (xj - xi) * (py - yi) / (yj - yi) + xi
                if px < x_at_y:
                    inside = not inside
            j = i
        return inside
