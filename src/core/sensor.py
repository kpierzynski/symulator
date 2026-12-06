from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from core.publisher import Publisher

if TYPE_CHECKING:
    from core.robot import Robot
    from simulation import Simulation


class Sensor(ABC, Publisher):
    def __init__(self, name: str):
        super().__init__()

        self.name = name

    @abstractmethod
    def update(self, dt: float, world: "Simulation", robot: "Robot") -> None:
        raise NotImplementedError
