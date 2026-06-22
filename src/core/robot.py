import random
from collections import deque

from actuators.tower_led import TowerLed
from config import config
from core.actuator import Actuator
from core.lower_module import LowerModule
from core.models import EVector, Goal
from core.sensor import Sensor
from core.subscriber import Subscriber, Event
from core.utils import fuzzy_similarity
from sensors.battery_level_sensor import BatteryLevelSensor
from sensors.bumper_sensor import BumperSensor
from sensors.camera_sensor import CameraDetection, CameraSensor


class Robot(Subscriber):
    STUCK_BUMPER_TIME_S = 3.0
    TARGET_STOP_DISTANCE = 0.2
    GROUP_STOP_DISTANCE = 0.2
    RANDOM_WALK_INTERVAL_S = 1.2
    ESCAPE_REVERSE_TIME_S = 0.8
    ESCAPE_TURN_TIME_S = 1.0

    def __init__(self, robot_id: int, sensors: list[Sensor], actuators: list[Actuator]):
        self.robot_id = robot_id
        self.sensors = sensors
        self.actuators = actuators
        self.current_action_name = ""
        self._movement_enabled = True
        thresholds = config.get("thresholds")
        assert isinstance(thresholds, dict)
        self._similarity_threshold = float(thresholds.get("similarity_threshold", 0.55))
        self._state_change_limit = float(thresholds.get("state_change_limit", 0.2))
        self._novelty_threshold = float(thresholds.get("novelty_threshold", 0.8))

        self.stats = {
            "emp": 0,
            "ego": 0
        }

        # "target_visible;target_distance;neighbour_visible;neighbour_visible_target;neighbour_distance;is_stuck;battery;certainty"

        self.vector = EVector([0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0])
        self.goals: list[Goal] = [
            Goal(
                name="approach_target",
                vector=EVector([1, 0.33, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]),
                action=self.action_approach_target,
                reward=1.0,
            ),
            Goal(
                name="grouping",
                vector=EVector([0.5, 0.5, 1, 1, 0.5, 0.5, 0.5, 0.5]),
                action=self.action_grouping,
                reward=1.0,
            ),
            Goal(
                name="disperse",
                vector=EVector([0, 1, 1, 0, 0, 1, 0.5, 0.5]),
                action=self.action_escape_stuck,
                reward=1.0,
            ),
            Goal(
                name="random_walk",
                vector=EVector([0.0, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]),
                action=self.action_random_walk,
                reward=1.0,
            ),
            # "target_visible;target_distance;neighbour_visible;neighbour_visible_target;neighbour_distance;is_stuck;battery;certainty"
            Goal(
                name="escape_stuck",
                vector=EVector([0, 1, 0.5, 0, 0.5, 1, 0.5, 0.5]),
                action=self.action_escape_stuck,
                reward=1.0,
            ),
            Goal(
                name="stop_low_battery",
                vector=EVector([0, 1, 0.5, 0.5, 0.5, 0.5, 0, 0.5]),
                action=self.action_stop_low_battery,
                reward=1.0,
            )
        ]
        self.experience: list[Goal] = []
        self.lower_module = LowerModule(self)
        self._active_goal: Goal | None = None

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

    def update(self, dt: float, world) -> None:
        self._target_horizontal_position = None
        self._neighbour_horizontal_position = None
        self._visible_robot_detections = []

        # step 0) snapshot current vector
        previous_vector = self._step0_snapshot_vector()

        # step 1) assess internal state
        current_vector = self._step1_assess_internal_state(dt, world)

        # step 2) check if any significant change occur in vector (STATE_CHANGE_LIMIT threshold)
        has_significant_change = self._step2_has_significant_change(previous_vector, current_vector)

        if has_significant_change:
            # step 3) check if any neighbors nearby
            # step 3.1) they are
            # step 3.2) they are not
            self._step3_decide()

        # step 4) learn
        self._step4_learn()

        # step 5) execute selected action
        self._step5_execute_active_action(dt)

        # step 6) update actuators
        self._step6_update_actuators(dt)

    def _step0_snapshot_vector(self) -> EVector:
        return EVector(list(self.vector))

    def _step1_assess_internal_state(self, dt: float, world) -> EVector:
        for sensor in self.sensors:
            sensor.update(dt, world, self)
        self._update_stuck_state(dt)
        return self.vector

    def _update_stuck_state(self, dt: float) -> None:
        if any(self._bumper_pressed.values()):
            self._bumper_pressed_elapsed += dt
        else:
            self._bumper_pressed_elapsed = 0.0

        self.vector.is_stuck = (
            1.0 if self._bumper_pressed_elapsed >= self.STUCK_BUMPER_TIME_S else 0.0
        )
        self._sync_tower_led()

    def _step2_has_significant_change(
            self,
            previous_vector: EVector,
            current_vector: EVector,
    ) -> bool:
        assert len(previous_vector) == len(current_vector)
        for previous, current in zip(previous_vector, current_vector):
            if abs(current - previous) > self._state_change_limit:
                return True
        return False

    def _step3_decide(self) -> None:
        if self._step3_1_try_neighbors():
            self.stats["emp"] += 1
            return

        self._step3_2_decide_without_neighbors()
        self.stats["ego"] += 1

    def _step3_1_try_neighbors(self) -> bool:
        if not self._visible_robot_detections:
            return False

        own_goal, _ = self._best_knowledge_match(self.vector)
        if own_goal is None:
            return False

        best_candidate: tuple[Goal, CameraDetection] | None = None
        best_candidate_reward = float("-inf")

        for detection in self._visible_robot_detections:
            assert isinstance(detection.object, Robot)
            projected_vector = self._project_own_x_with_neighbor_y(detection.object)
            projected_goal, _ = self._best_knowledge_match(projected_vector)
            if projected_goal is None:
                continue

            if own_goal.reward <= projected_goal.reward:
                if projected_goal.reward > best_candidate_reward:
                    best_candidate = (projected_goal, detection)
                    best_candidate_reward = projected_goal.reward

        if best_candidate is None:
            return False

        selected_goal, selected_detection = best_candidate
        self._neighbour_horizontal_position = selected_detection.horizontal_position
        self._activate_goal(selected_goal)
        return True

    def _step3_2_decide_without_neighbors(self) -> None:
        best_goal, best_similarity = self._best_knowledge_match(self.vector)
        if best_goal is None:
            return

        if best_similarity <= self._similarity_threshold:
            return

        self._activate_goal(best_goal)

    def _activate_goal(self, goal: Goal) -> None:
        self._active_goal = goal
        self.current_action_name = f"{goal.action.__name__}_{goal.name}"

    def _step5_execute_active_action(self, dt: float) -> None:
        if self._active_goal is None:
            self.current_action_name = ""
            return

        self._active_goal.action(
            horizontal_position=self._target_horizontal_position,
            neighbour_horizontal_position=self._neighbour_horizontal_position,
            dt=dt,
        )

    def _step6_update_actuators(self, dt: float) -> None:
        for actuator in self.actuators:
            actuator.update(dt)

    def _project_own_x_with_neighbor_y(self, neighbor_robot: "Robot") -> EVector:
        projected = EVector(list(self.vector))
        projected.is_stuck = neighbor_robot.vector.is_stuck
        projected.battery = neighbor_robot.vector.battery
        projected.certainty = neighbor_robot.vector.certainty
        return projected

    def _best_knowledge_match(self, vector: EVector) -> tuple[Goal | None, float]:
        best_goal: Goal | None = None
        best_similarity = -1.0

        for goal in self.knowledge:
            similarity = fuzzy_similarity(tuple(vector), tuple(goal.vector))
            if similarity > best_similarity:
                best_similarity = similarity
                best_goal = goal

        return best_goal, best_similarity

    def _step4_learn(self) -> None:
        if self._boost_exact_knowledge_match():
            return

        _, max_knowledge_similarity = self._best_knowledge_match(self.vector)
        if max_knowledge_similarity > self._novelty_threshold:
            return

        action = self.lower_module.decide(self.vector)
        if action is None:
            return

        reward = self._max_similarity_to_goals(self.vector)
        reward = 0.55 # how to deal with it?
        self.experience.append(
            Goal(
                name=f"experience_{len(self.experience) + 1}",
                vector=EVector(list(self.vector)),
                action=action,
                reward=reward,
            )
        )

    def _boost_exact_knowledge_match(self) -> bool:
        for goal in self.knowledge:
            if list(goal.vector) == list(self.vector):
                goal.reward = min(1.0, goal.reward + 0.1)
                return True
        return False

    def _max_similarity_to_goals(self, vector: EVector) -> float:
        best_similarity = -1.0
        for goal in self.goals:
            similarity = fuzzy_similarity(tuple(vector), tuple(goal.vector))
            if similarity > best_similarity:
                best_similarity = similarity
        return best_similarity

    @property
    def knowledge(self) -> list[Goal]:
        return [*self.goals, *self.experience]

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
