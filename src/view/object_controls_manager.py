import pygame
import pygame_gui

from config import config
from view.icontrols import IControls
from view.inspectable import IInspectable
from view.object_controls import ObjectControlsWindow


class ObjectControlsManager(IControls):
    def __init__(
        self,
        ui_manager: pygame_gui.UIManager,
        screen_size: tuple[int, int],
        window_y: int,
    ):
        controls_panel_cfg = config.get("controls_panel")
        assert isinstance(controls_panel_cfg, dict)

        self.ui_manager = ui_manager
        self._window_width = int(controls_panel_cfg["width"])
        self._window_height = int(controls_panel_cfg["height"])
        self._default_x = int(controls_panel_cfg["padding_x"])
        self._default_y = int(window_y)
        self._offset_x = int(controls_panel_cfg.get("multi_window_offset_x", 28))
        self._offset_y = int(controls_panel_cfg.get("multi_window_offset_y", 22))
        self._screen_size = screen_size
        self._next_window_index = 0
        self._windows_by_id: dict[str, ObjectControlsWindow] = {}

    def open_for(
        self,
        obj: IInspectable,
        click_pos: tuple[int, int] | None = None,
    ) -> None:
        obj_id = obj.get_inspectable_id()
        existing = self._windows_by_id.get(obj_id)
        if existing is not None:
            existing.focus()
            return

        position = self._compute_window_position(click_pos)
        window = ObjectControlsWindow(
            ui_manager=self.ui_manager,
            selected=obj,
            position=position,
        )
        self._windows_by_id[obj_id] = window
        self._next_window_index += 1

    def process_event(self, event: pygame.event.Event) -> None:
        self._prune_closed_windows()

        if event.type == pygame_gui.UI_WINDOW_CLOSE:
            for obj_id, window in list(self._windows_by_id.items()):
                if window.is_closed_by(event):
                    self._windows_by_id.pop(obj_id, None)
                    return

        for window in list(self._windows_by_id.values()):
            window.process_event(event)

    def update(self, dt: float) -> None:
        self._prune_closed_windows()
        for window in list(self._windows_by_id.values()):
            window.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        _ = surface

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        for window in self._windows_by_id.values():
            if window.is_mouse_over(pos):
                return True
        return False

    def set_window_size(self, size: tuple[int, int]) -> None:
        self._screen_size = size

    def _compute_window_position(
        self,
        click_pos: tuple[int, int] | None,
    ) -> tuple[int, int]:
        if click_pos is not None:
            x = int(click_pos[0]) + 12
            y = int(click_pos[1]) + 12
        else:
            x = self._default_x + (self._next_window_index * self._offset_x)
            y = self._default_y + (self._next_window_index * self._offset_y)

        max_x = max(0, self._screen_size[0] - self._window_width)
        max_y = max(0, self._screen_size[1] - self._window_height)
        x = min(max(0, x), max_x)
        y = min(max(0, y), max_y)
        return x, y

    def _prune_closed_windows(self) -> None:
        for obj_id, window in list(self._windows_by_id.items()):
            if hasattr(window.ui_window, "alive") and not window.ui_window.alive():
                self._windows_by_id.pop(obj_id, None)
