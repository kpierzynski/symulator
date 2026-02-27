from abc import ABC, abstractmethod

from core.publisher import Publisher


class Sensor(ABC, Publisher):
    def __init__(self, name: str):
        super().__init__()

        self.name = name

    @abstractmethod
    def update(self, dt: float, world, robot) -> None:
        raise NotImplementedError
