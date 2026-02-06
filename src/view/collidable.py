from abc import ABC, abstractmethod


class ICollidable(ABC):
    @abstractmethod
    def get_polygon(self) -> list[tuple[float, float]]:
        raise NotImplementedError
