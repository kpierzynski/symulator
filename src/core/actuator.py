from abc import ABC, abstractmethod


class Actuator[T](ABC):
    def __init__(self, name: str):
        self.name = name
        self._input: T | None = None

    def set_input(self, value: T) -> None:
        self._input = value

    def get_input(self) -> T | None:
        return self._input

    @abstractmethod
    def update(self, dt: float) -> None:
        pass
