from collections import deque
import random
from typing import TYPE_CHECKING

from actuators.tower_led import TowerLed
from core.actuator import Actuator
from core.empathy_policy import EmpathyPolicy
from core.models import Decision, EVector, Goal, NeighbourObservation
from core.robot_state import RobotState
from core.sensor import Sensor
from core.subscriber import Subscriber, Event
from sensors.battery_level_sensor import BatteryLevelSensor
from sensors.bumper_sensor import BumperSensor
from sensors.camera_sensor import CameraDetection, CameraSensor

if TYPE_CHECKING:
    from simulation import Simulation


class Robot(Subscriber):
    """Sensor integration and actuator control; decisions belong to the policy."""

    STUCK_BUMPER_TIME_S = 3.0
    TARGET_STOP_DISTANCE = 0.2
    GROUP_STOP_DISTANCE = 0.2
    RANDOM_WALK_INTERVAL_S = 1.2
    ESCAPE_REVERSE_TIME_S = 0.8
    ESCAPE_TURN_TIME_S = 1.0

    def __init__(
        self,
        robot_id: int,
        sensors: list[Sensor],
        actuators: list[Actuator],
        *,
        state: RobotState | None = None,
        policy: EmpathyPolicy | None = None,
    ):
        self.robot_id = robot_id
        self.sensors = sensors
        self.actuators = actuators
        self.state = state if state is not None else RobotState()
        self.policy = policy if policy is not None else EmpathyPolicy()
        self.decision = Decision()
        self.vector = EVector(list(self.policy.vector))
        self._movement_enabled = True
        self._target_horizontal_position: float | None = None
        self._neighbour_horizontal_position: float | None = None
        self._visible_robot_detections: list[CameraDetection] = []
        self._bumper_pressed: dict[str, bool] = {}
        self._bumper_pressed_elapsed = 0.0
        self._target_seen_history: deque[bool] = deque(maxlen=5)
        self._random_walk_elapsed = self.RANDOM_WALK_INTERVAL_S
        self._escape_elapsed = 0.0
        self._escape_turn_direction = random.choice((-1.0, 1.0))
        for sensor in self.sensors:
            sensor.subscribe(self)

    @property
    def current_action_name(self) -> str:
        return self.decision.display_name

    @property
    def stats(self) -> dict[str, int]:
        return self.policy.stats

    @property
    def knowledge(self) -> list[Goal]:
        return self.policy.knowledge

    def message(self, sender: object, event: Event) -> None:
        if isinstance(sender, CameraSensor):
            detections = event.data
            assert isinstance(detections, list)
            self._handle_camera_detections(detections, sender)

        elif isinstance(sender, BatteryLevelSensor):
            level = event.data
            assert isinstance(level, (int, float))
            level_norm = float(level) / 100.0
            self.vector.battery = level_norm

        elif isinstance(sender, BumperSensor):
            pressed = event.data
            assert isinstance(pressed, bool)
            self._bumper_pressed[sender.position] = pressed

        self._sync_tower_led()

    def _handle_camera_detections(
        self,
        detections: list[CameraDetection],
        sender: CameraSensor,
    ) -> None:
        nearest_target: CameraDetection | None = None
        nearest_robot: CameraDetection | None = None
        neighbour_visible_target = False

        for detection in detections:
            assert isinstance(detection, CameraDetection)

            if nearest_target is None and detection.object_type == "target":
                nearest_target = detection
            elif nearest_robot is None and detection.object_type == "robot":
                nearest_robot = detection
            if detection.object_type == "robot":
                self._visible_robot_detections.append(detection)
            if detection.object_type == "robot" and bool(detection.object.vector.target_visible):
                neighbour_visible_target = True

        target_visible = nearest_target is not None
        robot_visible = nearest_robot is not None
        self._target_seen_history.append(target_visible)
        self._target_horizontal_position = (
            nearest_target.horizontal_position if nearest_target is not None else None
        )
        self._neighbour_horizontal_position = (
            nearest_robot.horizontal_position if nearest_robot is not None else None
        )

        camera_range_px = float(sender.range_px)

        target_distance = (
            nearest_target.distance / camera_range_px if nearest_target is not None else 1.0
        )
        robot_distance = (
            nearest_robot.distance / camera_range_px if nearest_robot is not None else 1.0
        )

        history = list(self._target_seen_history)
        if len(history) >= 5 and all(history[-5:]):
            certainty = 1.0
        elif len(history) >= 3 and all(history[-3:]):
            certainty = 2.0 / 3.0
        elif robot_visible:
            certainty = 2.0 / 3.0
        elif len(history) >= 2 and any(history[-2:]):
            certainty = 1.0 / 3.0
        else:
            certainty = 0.0

        self.vector.target_visible = 1.0 if target_visible else 0.0
        self.vector.target_distance = target_distance
        self.vector.neighbour_visible = 1.0 if robot_visible else 0.0
        self.vector.neighbour_visible_target = 1.0 if neighbour_visible_target else 0.0
        self.vector.neighbour_distance = robot_distance
        self.vector.certainty = certainty

    def update(self, dt: float, world: "Simulation") -> None:
        self._target_horizontal_position = None
        self._neighbour_horizontal_position = None
        self._visible_robot_detections = []
        for sensor in self.sensors:
            sensor.update(dt, world, self)
        self._update_stuck_state(dt)

        neighbours = [
            NeighbourObservation(
                robot_id=detection.object_id,
                vector=tuple(detection.object.vector),
                horizontal_position=detection.horizontal_position,
            )
            for detection in self._visible_robot_detections
        ]
        self.decision = self.policy.step(self.vector, neighbours, dt)
        if self.decision.neighbour_horizontal_position is not None:
            self._neighbour_horizontal_position = self.decision.neighbour_horizontal_position

        # step 5) execute the action selected by the empathy policy
        if self.decision.action is not None:
            action = getattr(self, self.decision.action.value)
            action(
                horizontal_position=self._target_horizontal_position,
                neighbour_horizontal_position=self._neighbour_horizontal_position,
                dt=dt,
            )

        # step 6) update actuators
        for actuator in self.actuators:
            actuator.update(dt)

    def get_motor_input(self, name: str) -> float:
        if not self._movement_enabled:
            return 0.0
        for actuator in self.actuators:
            if actuator.name == name:
                value = actuator.get_input()
                return float(value) if value is not None else 0.0
        return 0.0

    def _update_stuck_state(self, dt: float) -> None:
        if any(self._bumper_pressed.values()):
            self._bumper_pressed_elapsed += dt
        else:
            self._bumper_pressed_elapsed = 0.0

        self.vector.is_stuck = (
            1.0 if self._bumper_pressed_elapsed >= self.STUCK_BUMPER_TIME_S else 0.0
        )
        self._sync_tower_led()

    def action_random_walk(self, *args, **kwargs) -> None:
        dt = self._action_dt(args, kwargs)

        self._random_walk_elapsed += dt
        if self._random_walk_elapsed < self.RANDOM_WALK_INTERVAL_S:
            return
        self._random_walk_elapsed = 0.0

        base_speed = random.uniform(0.2, 0.7)
        turn = random.uniform(-0.7, 0.7)
        self._drive(base_speed, turn, turn_gain=0.6)

    def action_approach_target(self, *args, **kwargs) -> None:
        horizontal_position = kwargs.get("horizontal_position")
        if horizontal_position is None:
            self.action_random_walk(*args, **kwargs)
            return

        assert isinstance(horizontal_position, float)
        if self.vector.target_distance <= self.TARGET_STOP_DISTANCE:
            self._stop_motors()
            return

        self._drive(base_speed=0.6, horizontal_position=horizontal_position, turn_gain=0.5)

    def _set_motor_input(self, motor_name: str, value: float) -> None:
        if not self._movement_enabled:
            value = 0.0
        value = min(1.0, max(-1.0, value))
        for actuator in self.actuators:
            if actuator.name == motor_name:
                actuator.set_input(value)
                return

    def _drive(self, base_speed: float, horizontal_position: float, turn_gain: float) -> None:
        left_motor = base_speed - (turn_gain * horizontal_position)
        right_motor = base_speed + (turn_gain * horizontal_position)
        self._set_motor_input("left_motor", left_motor)
        self._set_motor_input("right_motor", right_motor)

    def _stop_motors(self) -> None:
        self._set_motor_input("left_motor", 0.0)
        self._set_motor_input("right_motor", 0.0)

    def is_movement_enabled(self) -> bool:
        return self._movement_enabled

    def set_movement_enabled(self, enabled: bool) -> None:
        self._movement_enabled = enabled
        if not enabled:
            self._set_motor_input("left_motor", 0.0)
            self._set_motor_input("right_motor", 0.0)

    def toggle_movement_enabled(self) -> None:
        self.set_movement_enabled(not self._movement_enabled)

    def _sync_tower_led(self) -> None:
        encoded_vector = self.vector.encode()
        for actuator in self.actuators:
            if isinstance(actuator, TowerLed):
                actuator.set_input(encoded_vector)

    def action_grouping(self, *args, **kwargs) -> None:
        horizontal_position = kwargs.get("neighbour_horizontal_position")
        if horizontal_position is None:
            self.action_random_walk(*args, **kwargs)
            return

        if self.vector.neighbour_distance <= self.GROUP_STOP_DISTANCE:
            self._stop_motors()
            return

        assert isinstance(horizontal_position, float)
        self._drive(base_speed=0.5, horizontal_position=horizontal_position, turn_gain=0.5)

    def action_escape_stuck(self, *args, **kwargs) -> None:
        dt = self._action_dt(args, kwargs)
        self._escape_elapsed += dt

        phase_time = self._escape_elapsed % (
            self.ESCAPE_REVERSE_TIME_S + self.ESCAPE_TURN_TIME_S
        )
        if phase_time < self.ESCAPE_REVERSE_TIME_S:
            escape_speed = self._escape_speed_from_bumpers()
            self._set_motor_input("left_motor", escape_speed)
            self._set_motor_input("right_motor", escape_speed)
            return

        turn_speed = 0.45 * self._escape_turn_direction
        self._set_motor_input("left_motor", -turn_speed)
        self._set_motor_input("right_motor", turn_speed)

    def action_not_stuck(self, *args, **kwargs) -> None:
        self.action_random_walk(*args, **kwargs)

    def action_stop_low_battery(self, *_args, **_kwargs) -> None:
        self._stop_motors()

    def action_target_in_sight(self, *args, **kwargs) -> None:
        self.action_approach_target(*args, **kwargs)

    def action_sure(self, *args, **kwargs) -> None:
        self.action_approach_target(*args, **kwargs)

    def action_charged(self, *args, **kwargs) -> None:
        self.action_stop_low_battery(*args, **kwargs)

    def _escape_speed_from_bumpers(self) -> float:
        if self._bumper_pressed.get("front", False):
            return -0.5
        if self._bumper_pressed.get("rear", False):
            return 0.5
        return -0.5

    @staticmethod
    def _action_dt(args, kwargs) -> float:
        dt = kwargs.get("dt")
        if dt is None and args:
            dt = args[0]
        assert isinstance(dt, (int, float))
        return float(dt)
