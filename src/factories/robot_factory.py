from core.robot import Robot
from config import config
from core.empathy_policy import EmpathyPolicy
from core.robot_state import RobotState
from actuators.motor import Motor
from actuators.tower_led import TowerLed
from sensors.battery_level_sensor import BatteryLevelSensor
from sensors.bumper_sensor import BumperSensor
from sensors.camera_sensor import CameraSensor
from sensors.distance_sensor import DistanceSensor


class RobotFactory:
    _next_id = 0

    @classmethod
    def create(
        cls,
        *,
        position: tuple[float, float] = (0, 0),
        heading: float = 0.0,
        robot_id: int | None = None,
        policy: EmpathyPolicy | None = None,
    ) -> Robot:
        distance_sensor = DistanceSensor()
        camera_sensor = CameraSensor(angle_deg=60.0, range_px=240.0)
        battery_sensor = BatteryLevelSensor()
        front_bumper = BumperSensor("front")
        rear_bumper = BumperSensor("rear")
        left_bumper = BumperSensor("left")
        right_bumper = BumperSensor("right")
        left_motor = Motor(name="left_motor")
        right_motor = Motor(name="right_motor")
        tower_led = TowerLed(name="tower_led")
        if policy is None:
            thresholds = config.get("thresholds")
            policy = EmpathyPolicy(
                similarity_threshold=float(thresholds.get("similarity_threshold", 0.55)),
                state_change_limit=float(thresholds.get("state_change_limit", 0.2)),
                novelty_threshold=float(thresholds.get("novelty_threshold", 0.8)),
            )
        robot = Robot(
            robot_id=cls._next_id if robot_id is None else robot_id,
            state=RobotState(x=position[0], y=position[1], heading=heading),
            policy=policy,
            sensors=[
                distance_sensor,
                camera_sensor,
                battery_sensor,
                front_bumper,
                rear_bumper,
                left_bumper,
                right_bumper,
            ],
            actuators=[left_motor, right_motor, tower_led],
        )

        cls._next_id = max(cls._next_id, robot.robot_id + 1)
        return robot
