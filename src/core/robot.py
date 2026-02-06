from core.sensor import Sensor
from core.subscriber import Subscriber, Event
from sensors.distance_sensor import DistanceSensor


class Robot(Subscriber):
    def message(self, sender: object, event: Event) -> None:
        if isinstance(sender, DistanceSensor):
            print(sender.name)
        print("Robot got message", event)

    def __init__(self, robot_id: int, sensors: list[Sensor]):
        self.robot_id = robot_id
        self.sensors = sensors

        for sensor in self.sensors:
            sensor.subscribe(self)

    def update(self, dt: float) -> None:
        for sensor in self.sensors:
            sensor.update(dt)

