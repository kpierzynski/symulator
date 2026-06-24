import random

from core.event import Event
from core.sensor import Sensor


class BatteryLevelSensor(Sensor):
    def __init__(
        self,
        *,
        initial_level_percent: int = 100,
        min_drop_interval_s: float = 10.0,
        max_drop_interval_s: float = 20.0,
    ) -> None:
        super().__init__("BatteryLevelSensor")
        assert 0 <= initial_level_percent <= 100
        assert min_drop_interval_s > 0.0
        assert max_drop_interval_s >= min_drop_interval_s

        self._level_percent = initial_level_percent
        self._min_drop_interval_s = min_drop_interval_s
        self._max_drop_interval_s = max_drop_interval_s
        self._time_to_next_drop_s = self._sample_drop_interval()

    @property
    def level_percent(self) -> int:
        return self._level_percent

    def update(self, dt: float, world, robot) -> None:
        _ = world, robot
        self._time_to_next_drop_s -= dt

        while self._time_to_next_drop_s <= 0.0 and self._level_percent > 0:
            self._level_percent -= 1
            self._time_to_next_drop_s += self._sample_drop_interval()

        self.publish(Event[int](self._level_percent))

    def _sample_drop_interval(self) -> float:
        return random.uniform(self._min_drop_interval_s, self._max_drop_interval_s)
