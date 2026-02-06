from core.publisher import Event
from core.sensor import Sensor


class DistanceSensor(Sensor):
    def __init__(self):
        super().__init__("DistanceSensor")

        self.cnt = 0

    def update(self, dt: float) -> None:
        print(f"Called update from sensor {self.name}")

        if self.cnt % 2 == 0:
            self.publish(Event[int](self.cnt))

        self.cnt += 1

