from abc import ABC, abstractmethod


class ICollidable(ABC):
    @abstractmethod
    def get_polygons(self) -> list[list[tuple[float, float]]]:
        raise NotImplementedError
