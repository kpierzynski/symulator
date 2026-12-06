from abc import ABC, abstractmethod

import pygame


class IControls(ABC):
    @abstractmethod
    def process_event(self, event: pygame.event.Event) -> None:
        raise NotImplementedError

    @abstractmethod
    def update(self, dt: float) -> None:
        raise NotImplementedError

    @abstractmethod
    def draw(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        raise NotImplementedError
