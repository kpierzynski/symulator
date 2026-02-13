from abc import ABC, abstractmethod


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
