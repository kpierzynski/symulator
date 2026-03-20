import random

from core.actuator import Actuator
from core.models import Float2, Float3
from core.sensor import Sensor
from core.subscriber import Subscriber, Event
from sensors.camera_sensor import CameraDetection, CameraSensor

from core.stats import bits_required, trits_required

class VectorDescription:
    def __init__(self):
        print(f"bits required to encode {self.__class__.__name__} class: {bits_required(VectorDescription)}")
        print(f"trits required to encode {self.__class__.__name__} class: {trits_required(VectorDescription)}")

    target_visible: bool = False
    target_distance: Float2 = Float2(1)
    neighbour_visible: bool = False
    neighbour_visible_target: bool = False
    neighbour_distance: Float3 = Float3(1)

    is_stuck: bool = False
    battery: bool = 1
    certainty: Float2 = Float2(0)


class Robot(Subscriber):
    def message(self, sender: object, event: Event) -> None:
        if isinstance(sender, CameraSensor):
            detections = event.data
            if not isinstance(detections, list) or not detections:
                return
            target = detections[0]
            if not isinstance(target, CameraDetection):
                return
            self._follow_target(target.horizontal_position)

    def __init__(self, robot_id: int, sensors: list[Sensor], actuators: list[Actuator]):
        self.robot_id = robot_id
        self.sensors = sensors
        self.actuators = actuators
        self._target_seen_this_step = False
        self._random_walk_interval = 1.2
        self._random_walk_elapsed = self._random_walk_interval

        # empatia
        self.vector = VectorDescription()

        for sensor in self.sensors:
            sensor.subscribe(self)

    def update(self, dt: float, world) -> None:
        self._target_seen_this_step = False
        for sensor in self.sensors:
            sensor.update(dt, world, self)
        if not self._target_seen_this_step:
            self._update_random_walk(dt)
        for actuator in self.actuators:
            actuator.update(dt)

    def _follow_target(self, horizontal_position: float) -> None:
        self._target_seen_this_step = True
        base_speed = 0.6
        turn_gain = 0.5
        left_motor = base_speed - (turn_gain * horizontal_position)
        right_motor = base_speed + (turn_gain * horizontal_position)
        self._set_motor_input("left_motor", self._clamp_motor(left_motor))
        self._set_motor_input("right_motor", self._clamp_motor(right_motor))

    def _update_random_walk(self, dt: float) -> None:
        self._random_walk_elapsed += dt
        if self._random_walk_elapsed < self._random_walk_interval:
            return
        self._random_walk_elapsed = 0.0

        base_speed = random.uniform(0.2, 0.8)
        turn_left = random.uniform(-0.7, 0.7)
        turn_right = random.uniform(-0.7, 0.7)
        left_motor = base_speed - turn_left
        right_motor = base_speed - turn_right
        self._set_motor_input("left_motor", self._clamp_motor(left_motor))
        self._set_motor_input("right_motor", self._clamp_motor(right_motor))

    def _set_motor_input(self, motor_name: str, value: float) -> None:
        for actuator in self.actuators:
            if actuator.name == motor_name:
                actuator.set_input(value)
                return

    @staticmethod
    def _clamp_motor(value: float) -> float:
        return max(-1.0, min(1.0, value))
