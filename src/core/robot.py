from core.actuator import Actuator
from core.sensor import Sensor
from core.subscriber import Subscriber, Event
from sensors.camera_sensor import CameraSensor
from sensors.distance_sensor import DistanceSensor


class Robot(Subscriber):
    def message(self, sender: object, event: Event) -> None:
        # if isinstance(sender, DistanceSensor):
        #     print(sender.name)
        # print("Robot got message", event)
        if isinstance(sender, CameraSensor):
            print(sender.name, event)

    def __init__(self, robot_id: int, sensors: list[Sensor], actuators: list[Actuator]):
        self.robot_id = robot_id
        self.sensors = sensors
        self.actuators = actuators

        for sensor in self.sensors:
            sensor.subscribe(self)

    def update(self, dt: float, world) -> None:
        for sensor in self.sensors:
            sensor.update(dt, world, self)
        for actuator in self.actuators:
            actuator.update(dt)
