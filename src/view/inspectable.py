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
    def get_fields(self) -> dict[str, float | str]:
        raise NotImplementedError

    @abstractmethod
    def set_numeric_field(self, name: str, value: float) -> None:
        raise NotImplementedError

    def get_editable_fields(self) -> tuple[str, ...]:
        """Numeric fields which the inspector may edit, in display order."""
        return ()

    @abstractmethod
    def get_actions(self) -> list[InspectableAction]:
        raise NotImplementedError
