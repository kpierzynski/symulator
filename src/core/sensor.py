from abc import ABC, abstractmethod
from dataclasses import dataclass

from core.publisher import Publisher


@dataclass(frozen=True)
class SensorData[T]:
    value: T


class Sensor(ABC, Publisher):
    def __init__(self, name: str):
        super().__init__()

        self.name = name
        self._data: SensorData | None = None

    @abstractmethod
    def update(self, dt: float) -> None:
        pass
