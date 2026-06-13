import pygame
import pygame_gui

from config import config
from view.icontrols import IControls


class MainControls(IControls):
    def __init__(self, ui_manager: pygame_gui.UIManager):
        controls_panel_cfg = config.get("controls_panel")
        assert isinstance(controls_panel_cfg, dict)

        self._window_x = int(controls_panel_cfg["padding_x"])
        self._window_y = int(controls_panel_cfg["padding_y"])
        self._window_width = int(controls_panel_cfg["width"])
        self._content_padding = int(controls_panel_cfg["content_padding"])
        self._label_width = int(controls_panel_cfg["label_width"])
        self._row_height = int(controls_panel_cfg["row_height"])
        self._row_gap = int(controls_panel_cfg["row_gap"])

        self._window_height = (
            (self._content_padding * 2)
            + (self._row_height * 2)
            + self._row_gap
            + self._row_height
        )
        self._content_width = self._window_width - (self._content_padding * 2)
        self._toggle_x = self._content_padding + self._label_width + self._row_gap
        self._toggle_width = self._content_width - self._label_width - self._row_gap
        self._mouse_row_y = self._content_padding + self._row_height + self._row_gap

        self.ui_manager = ui_manager

        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(
                self._window_x,
                self._window_y,
                self._window_width,
                self._window_height,
            ),
            manager=self.ui_manager,
            window_display_title="World Controls",
            object_id="#main_controls_window",
        )
        self.ui_obstacles_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._content_padding,
                self._label_width,
                self._row_height,
            ),
            text="Obstacles",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_toggle_obstacles = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(
                self._toggle_x,
                self._content_padding,
                self._toggle_width,
                self._row_height,
            ),
            text="",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_mouse_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._mouse_row_y,
                self._label_width,
                self._row_height,
            ),
            text="Mouse (world)",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_mouse_value = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._toggle_x,
                self._mouse_row_y,
                self._toggle_width,
                self._row_height,
            ),
            text="(0.0, 0.0)",
            manager=self.ui_manager,
            container=self.ui_window,
        )

        self._obstacles_enabled = True
        self._refresh_obstacles_ui()

    @property
    def obstacles_enabled(self) -> bool:
        return self._obstacles_enabled

    @property
    def window_bottom(self) -> int:
        return self._window_y + self._window_height

    def process_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame_gui.UI_BUTTON_PRESSED and event.ui_element == self.ui_toggle_obstacles:
            self._obstacles_enabled = not self._obstacles_enabled
            self._refresh_obstacles_ui()

    def update(self, dt: float) -> None:
        _ = dt
        pass

    def draw(self, surface: pygame.Surface) -> None:
        _ = surface
        pass

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return self.ui_window.get_abs_rect().collidepoint(pos)

    def _refresh_obstacles_ui(self) -> None:
        if self._obstacles_enabled:
            self.ui_toggle_obstacles.set_text("Hide")
        else:
            self.ui_toggle_obstacles.set_text("Show")

    def set_mouse_world_position(self, x: float, y: float) -> None:
        self.ui_mouse_value.set_text(f"({x:.1f}, {y:.1f})")
