import math
import random
from pathlib import Path

import pygame
from pygame import Surface

from core.robot import Robot
from view.collidable import ICollidable
from view.drawable import Drawable
from view.inspectable import IInspectable, InspectableAction
from view.ipicture import IPicture


class RobotView(Drawable, ICollidable, IInspectable, IPicture):
    ACTUATOR_LAYER_SIZE = 600
    IMAGE_PATH = Path(__file__).resolve().parent.parent / "assets" / "robot.png"
    IMAGE_SCALE = 0.35
    IMAGE_ROTATION_OFFSET_DEG = -90.0
    IMAGE_TRANSLATION = (0.0, 0.0)

    def __init__(
            self,
            robot: Robot,
            position: tuple[int, int] = (0, 0),
            heading: float = 0.0,
    ) -> None:
        self.robot = robot

        self.x, self.y = position
        self.heading = heading
        self._actuator_layer = pygame.Surface(
            (self.ACTUATOR_LAYER_SIZE, self.ACTUATOR_LAYER_SIZE),
            pygame.SRCALPHA,
        )
        self._label_font = pygame.font.Font(None, 20)

        IPicture.__init__(
            self,
            picture_path=self.IMAGE_PATH,
            picture_scale=self.IMAGE_SCALE,
            picture_rotation_offset_deg=self.IMAGE_ROTATION_OFFSET_DEG,
            picture_translation_offset=self.IMAGE_TRANSLATION,
        )

    def update_draw(self, dt: float, world: object | None = None) -> None:
        self.robot.update(dt, world)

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
        pygame.draw.circle(surface, color, center, 20, 1)

        nose_length = 24
        heading_rad = math.radians(self.heading)
        nose_x = self.x + math.cos(heading_rad) * nose_length
        nose_y = self.y + math.sin(heading_rad) * nose_length
        pygame.draw.line(surface, color, center, (int(nose_x), int(nose_y)), 1)

        self.draw_picture(surface, origin=(self.x, self.y), angle=self.heading)

        self._actuator_layer.fill((0, 0, 0, 0))
        for sensor in self.robot.sensors:
            if isinstance(sensor, Drawable):
                sensor.draw(self._actuator_layer)

        for actuator in self.robot.actuators:
            if isinstance(actuator, Drawable):
                actuator.draw(self._actuator_layer)

        rotated_layer = pygame.transform.rotate(self._actuator_layer, -self.heading)
        rotated_rect = rotated_layer.get_rect(center=center)
        surface.blit(rotated_layer, rotated_rect.topleft)

        action_text = self.robot.current_action_name
        if action_text:
            action_label = self._label_font.render(action_text, True, (255, 255, 255))
            surface.blit(action_label, (int(self.x + 26), int(self.y - 30)))

    def _get_motor_input(self, name: str) -> float:
        if not self.robot.is_movement_enabled():
            return 0.0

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

    def get_inspectable_id(self) -> str:
        return f"robot:{self.robot.robot_id}"

    def get_display_name(self) -> str:
        return f"Robot {self.robot.robot_id}"

    def get_fields(self) -> dict[str, float | str]:
        left = self._get_motor_input("left_motor")
        right = self._get_motor_input("right_motor")
        return {
            "knowledge_count": len(self.robot.knowledge),
            **self._knowledge_fields(),
            "x": self.x,
            "y": self.y,
            "heading": self.heading,
            "left_motor": left,
            "right_motor": right,
            "vector": str(list(self.robot.vector)),
        }

    def _knowledge_fields(self) -> dict[str, str]:
        return {
            f"knowledge_{index}": f"{goal.name} | {goal.action.__name__} | R={goal.reward:.2f}"
            for index, goal in enumerate(self.robot.knowledge, start=1)
        }

    def set_numeric_field(self, name: str, value: float) -> None:
        if name == "x":
            self.x = value
            return
        if name == "y":
            self.y = value
            return
        if name == "heading":
            self.heading = value
            return
        if name == "left_motor":
            self._set_motor_input("left_motor", max(-1.0, min(1.0, value)))
            return
        if name == "right_motor":
            self._set_motor_input("right_motor", max(-1.0, min(1.0, value)))
            return

    def get_actions(self) -> list[InspectableAction]:
        return [
            InspectableAction(
                action_id="stop_motors",
                label="Stop motors",
                callback=self._stop_motors,
            ),
            InspectableAction(
                action_id="start_motors",
                label="Start motors",
                callback=self._start_motors
            ),
            InspectableAction(
                action_id="toggle_movement",
                label="Disable movement" if self.robot.is_movement_enabled() else "Enable movement",
                callback=self._toggle_movement,
            )
        ]

    def _set_motor_input(self, name: str, value: float) -> None:
        for actuator in self.robot.actuators:
            if actuator.name == name:
                actuator.set_input(value)

    def _start_motors(self) -> None:
        self._set_motor_input("left_motor", random.uniform(-1.0, 1.0))
        self._set_motor_input("right_motor", random.uniform(-1.0, 1.0))

    def _stop_motors(self) -> None:
        self._set_motor_input("left_motor", 0.0)
        self._set_motor_input("right_motor", 0.0)

    def _toggle_movement(self) -> None:
        self.robot.toggle_movement_enabled()
