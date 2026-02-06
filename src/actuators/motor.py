from core.actuator import Actuator


class Motor(Actuator[float]):
    def __init__(self, name: str):
        super().__init__(name)

    def update(self, dt: float) -> None:
        return
