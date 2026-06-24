from core.robot import Robot
from actuators.motor import Motor
from actuators.tower_led import TowerLed
from sensors.battery_level_sensor import BatteryLevelSensor
from sensors.bumper_sensor import BumperSensor
from sensors.camera_sensor import CameraSensor
from sensors.distance_sensor import DistanceSensor


class RobotFactory:
    _next_id = 0

    @classmethod
    def create(cls):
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
        robot = Robot(
            robot_id=cls._next_id,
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

        cls._next_id += 1
        return robot
