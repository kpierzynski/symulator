from core.robot import Robot
from sensors.distance_sensor import DistanceSensor


class RobotFactory:
    _next_id = 0

    @classmethod
    def create(cls):
        sensor = DistanceSensor()
        robot = Robot(robot_id=cls._next_id, sensors=[sensor])

        cls._next_id += 1
        return robot