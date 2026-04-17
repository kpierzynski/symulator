import pygame
import pygame_gui

from config import config
from view.icontrols import IControls
from view.inspectable import IInspectable
from view.main_controls import MainControls
from view.object_controls_manager import ObjectControlsManager


class WorldControlsPanel(IControls):
    def __init__(
        self,
        screen_size: tuple[int, int],
    ):
        controls_panel_cfg = config.get("controls_panel")
        assert isinstance(controls_panel_cfg, dict)

        theme = controls_panel_cfg.get("theme")
        if not isinstance(theme, dict):
            raise ValueError("Missing or invalid controls_panel.theme in config.")
        theme_path = self.create_theme_file(theme, "/tmp/symulator_controls_theme.json")
        self.ui_manager = pygame_gui.UIManager(screen_size, theme_path)

        self.main_controls = MainControls(self.ui_manager)
        object_window_y = self.main_controls.window_bottom + int(controls_panel_cfg["row_gap"])
        self.object_controls = ObjectControlsManager(
            ui_manager=self.ui_manager,
            screen_size=screen_size,
            window_y=object_window_y,
        )

    @property
    def obstacles_enabled(self) -> bool:
        return self.main_controls.obstacles_enabled

    def open_object_controls(
        self,
        obj: IInspectable | None,
        click_pos: tuple[int, int] | None = None,
    ) -> None:
        if obj is None:
            return
        self.object_controls.open_for(obj, click_pos)

    def set_mouse_world_position(self, x: float, y: float) -> None:
        self.main_controls.set_mouse_world_position(x, y)

    def process_event(self, event: pygame.event.Event) -> None:
        self.ui_manager.process_events(event)
        self.main_controls.process_event(event)
        self.object_controls.process_event(event)

    def update(self, dt: float) -> None:
        self.ui_manager.update(dt)
        self.main_controls.update(dt)
        self.object_controls.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.ui_manager.draw_ui(surface)

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return self.main_controls.is_mouse_over(pos) or self.object_controls.is_mouse_over(pos)

    def set_window_size(self, size: tuple[int, int]) -> None:
        self.ui_manager.set_window_resolution(size)
        self.object_controls.set_window_size(size)
