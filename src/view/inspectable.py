from abc import ABC, abstractmethod
from collections.abc import Callable


class InspectableAction:
    def __init__(self, action_id: str, label: str, callback: Callable[[], None]):
        self.action_id = action_id
        self.label = label
        self._callback = callback

    def execute(self) -> None:
        self._callback()


class IInspectable(ABC):
    @abstractmethod
    def get_inspectable_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_display_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_numeric_fields(self) -> dict[str, float]:
        raise NotImplementedError

    @abstractmethod
    def set_numeric_field(self, name: str, value: float) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_actions(self) -> list[InspectableAction]:
        raise NotImplementedError
