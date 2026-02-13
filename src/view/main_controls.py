import pygame
import pygame_gui

from view.icontrols import IControls


class MainControls(IControls):
    def __init__(self, screen_size: tuple[int, int], config: dict[str, object]):
        self._window_x = int(config["padding_x"])
        self._window_y = int(config["padding_y"])
        self._window_width = int(config["width"])
        self._content_padding = int(config["content_padding"])
        self._label_width = int(config["label_width"])
        self._row_height = int(config["row_height"])
        self._row_gap = int(config["row_gap"])

        self._window_height = (self._content_padding * 2) + self._row_height
        self._content_width = self._window_width - (self._content_padding * 2)
        self._toggle_x = self._content_padding + self._label_width + self._row_gap
        self._toggle_width = self._content_width - self._label_width - self._row_gap

        theme = config.get("theme")
        if not isinstance(theme, dict):
            raise ValueError("Missing or invalid controls_panel.theme in config.")
        theme_path = self.create_theme_file(theme, "/tmp/symulator_controls_theme_main.json")
        self.ui_manager = pygame_gui.UIManager(screen_size, theme_path)

        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(
                self._window_x,
                self._window_y,
                self._window_width,
                self._window_height,
            ),
            manager=self.ui_manager,
            window_display_title="World Controls",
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

        self._obstacles_enabled = True
        self._refresh_obstacles_ui()

    @property
    def obstacles_enabled(self) -> bool:
        return self._obstacles_enabled

    @property
    def window_bottom(self) -> int:
        return self._window_y + self._window_height

    def process_event(self, event: pygame.event.Event) -> None:
        self.ui_manager.process_events(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.ui_toggle_obstacles:
                self._obstacles_enabled = not self._obstacles_enabled
                self._refresh_obstacles_ui()

    def update(self, dt: float) -> None:
        self.ui_manager.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.ui_manager.draw_ui(surface)

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return self.ui_window.get_abs_rect().collidepoint(pos)

    def _refresh_obstacles_ui(self) -> None:
        if self._obstacles_enabled:
            self.ui_toggle_obstacles.set_text("Hide")
        else:
            self.ui_toggle_obstacles.set_text("Show")
