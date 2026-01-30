from abc import ABC, abstractmethod

from core.event import Event


class Subscriber(ABC):
    @abstractmethod
    def message(self, sender: object, event: Event) -> None:
        raise NotImplementedError
