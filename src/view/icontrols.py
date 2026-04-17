from abc import ABC, abstractmethod
import json
from typing import Any

import pygame


class IControls(ABC):
    @abstractmethod
    def process_event(self, event: pygame.event.Event) -> None:
        raise NotImplementedError

    @abstractmethod
    def update(self, dt: float) -> None:
        raise NotImplementedError

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        raise NotImplementedError

    @abstractmethod
    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        raise NotImplementedError

    @staticmethod
    def create_theme_file(theme: dict[str, Any], path: str) -> str:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(IControls.build_theme(theme), handle)
        return path

    @staticmethod
    def build_theme(theme: dict[str, Any]) -> dict[str, object]:
        background = str(theme.get("background", "#FFFFFF"))
        text = str(theme.get("text", "#000000"))
        border = str(theme.get("border", "#000000"))
        hover = str(theme.get("hover", "#F2F2F2"))
        active = str(theme.get("active", "#EAEAEA"))

        return {
            "defaults": {
                "colours": {
                    "normal_bg": background,
                    "dark_bg": background,
                    "hovered_bg": hover,
                    "active_bg": active,
                    "selected_bg": background,
                    "normal_border": border,
                    "hovered_border": border,
                    "active_border": border,
                    "selected_border": border,
                    "normal_text": text,
                    "selected_text": text,
                    "text_shadow": background,
                }
            },
            "window": {
                "colours": {
                    "normal_bg": background,
                    "dark_bg": background,
                    "normal_border": border,
                    "normal_text": text,
                },
                "misc": {
                    "enable_close_button": 1,
                },
            },
            "window.#main_controls_window": {
                "misc": {
                    "enable_close_button": 0,
                }
            },
            "panel": {
                "colours": {
                    "normal_bg": background,
                    "dark_bg": background,
                    "normal_border": border,
                }
            },
            "label": {"colours": {"normal_text": text, "dark_bg": background}},
            "button": {
                "colours": {
                    "normal_bg": background,
                    "hovered_bg": hover,
                    "active_bg": active,
                    "normal_text": text,
                    "normal_border": border,
                    "hovered_border": border,
                    "active_border": border,
                }
            },
            "text_entry_line": {
                "colours": {
                    "normal_bg": background,
                    "dark_bg": background,
                    "selected_bg": background,
                    "normal_text": text,
                    "selected_text": text,
                    "normal_border": border,
                    "selected_border": border,
                }
            },
        }
