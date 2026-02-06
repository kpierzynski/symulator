from core.robot import Robot
from actuators.motor import Motor
from sensors.distance_sensor import DistanceSensor


class RobotFactory:
    _next_id = 0

    @classmethod
    def create(cls):
        sensor = DistanceSensor()
        left_motor = Motor(name="left_motor")
        right_motor = Motor(name="right_motor")
        robot = Robot(
            robot_id=cls._next_id,
            sensors=[sensor],
            actuators=[left_motor, right_motor],
        )

        cls._next_id += 1
        return robot
