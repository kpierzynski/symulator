import math
import random
from pathlib import Path

import pygame
from pygame import Surface

from core.robot import Robot
from sensors.bumper_sensor import BumperSensor
from sensors.camera_sensor import CameraSensor
from view.collidable import ICollidable
from view.drawable import Drawable
from view.inspectable import IInspectable, InspectableAction
from view.ipicture import IPicture


class RobotView(Drawable, ICollidable, IInspectable, IPicture):
    # Only body-mounted indicators need rotation; camera sectors draw in world space.
    ACTUATOR_LAYER_SIZE = 100
    IMAGE_PATH = Path(__file__).resolve().parent.parent / "assets" / "robot-v2.png"
    IMAGE_SCALE = 0.35
    IMAGE_ROTATION_OFFSET_DEG = -90.0
    IMAGE_TRANSLATION = (0.0, 0.0)

    def __init__(
            self,
            robot: Robot,
            position: tuple[int, int] | None = None,
            heading: float | None = None,
    ) -> None:
        self.robot = robot

        if position is not None:
            self.robot.state.x, self.robot.state.y = position
        if heading is not None:
            self.robot.state.heading = heading
        self._actuator_layer = pygame.Surface(
            (self.ACTUATOR_LAYER_SIZE, self.ACTUATOR_LAYER_SIZE),
            pygame.SRCALPHA,
        )
        self._label_font = pygame.font.Font(None, 20)
        self._label_fonts = {1: self._label_font}

        IPicture.__init__(
            self,
            picture_path=self.IMAGE_PATH,
            picture_scale=self.IMAGE_SCALE,
            picture_rotation_offset_deg=self.IMAGE_ROTATION_OFFSET_DEG,
            picture_translation_offset=self.IMAGE_TRANSLATION,
        )

    @property
    def x(self) -> float:
        return self.robot.state.x

    @x.setter
    def x(self, value: float) -> None:
        self.robot.state.x = value

    @property
    def y(self) -> float:
        return self.robot.state.y

    @y.setter
    def y(self, value: float) -> None:
        self.robot.state.y = value

    @property
    def heading(self) -> float:
        return self.robot.state.heading

    @heading.setter
    def heading(self, value: float) -> None:
        self.robot.state.heading = value

    def update_draw(self, dt: float, world: object | None = None) -> None:
        # Simulation.step owns all state updates. Drawing never advances physics.
        pass

    def draw(self, surface: Surface, scale: int = 1) -> None:
        color = (255, 255, 255)
        center = (round(self.x * scale), round(self.y * scale))

        nose_length = 24
        heading_rad = math.radians(self.heading)
        nose_x = self.x + math.cos(heading_rad) * nose_length
        nose_y = self.y + math.sin(heading_rad) * nose_length
        pygame.draw.line(surface, color, center, (round(nose_x * scale), round(nose_y * scale)), scale)

        layer_size = self.ACTUATOR_LAYER_SIZE * scale
        if self._actuator_layer.get_size() != (layer_size, layer_size):
            self._actuator_layer = pygame.Surface((layer_size, layer_size), pygame.SRCALPHA)
        bumpers = [sensor for sensor in self.robot.sensors if isinstance(sensor, BumperSensor)]
        if bumpers:
            self._actuator_layer.fill((0, 0, 0, 0))
            for bumper in bumpers:
                bumper.draw(self._actuator_layer, scale=scale)
            self._blit_rotated_layer(surface, center)

        self.draw_picture(surface, origin=(self.x, self.y), angle=self.heading, scale=scale)

        self._actuator_layer.fill((0, 0, 0, 0))
        for sensor in self.robot.sensors:
            if isinstance(sensor, CameraSensor):
                sensor.draw_at(surface, origin=(self.x, self.y), heading=self.heading, scale=scale)
            elif isinstance(sensor, Drawable) and not isinstance(sensor, BumperSensor):
                sensor.draw(self._actuator_layer, scale=scale)

        for actuator in self.robot.actuators:
            if isinstance(actuator, Drawable):
                actuator.draw(self._actuator_layer, scale=scale)

        self._blit_rotated_layer(surface, center)

        action_text = self.robot.current_action_name
        if action_text:
            if scale not in self._label_fonts:
                self._label_fonts[scale] = pygame.font.Font(None, 20 * scale)
            action_label = self._label_fonts[scale].render(action_text, True, (255, 255, 255))
            surface.blit(action_label, (round((self.x + 26) * scale), round((self.y - 30) * scale)))

    def _blit_rotated_layer(self, surface: Surface, center: tuple[int, int]) -> None:
        rotated_layer = pygame.transform.rotozoom(self._actuator_layer, -self.heading, 1.0)
        surface.blit(rotated_layer, rotated_layer.get_rect(center=center))

    def _get_motor_input(self, name: str) -> float:
        return self.robot.get_motor_input(name)

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        return self.robot.state.get_polygons()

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
            f"knowledge_{index}": f"{goal.name} | {goal.action.value} | R={goal.reward:.2f}"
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

    def get_editable_fields(self) -> tuple[str, ...]:
        return "x", "y", "heading", "left_motor", "right_motor"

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
