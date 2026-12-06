"""ImGui layout: toolbar, object sidebar and a status bar around the scene."""

from collections.abc import Callable

import imgui
import pygame

from config import config
from view.icontrols import IControls
from view.imgui_theme import section_title
from view.inspectable import IInspectable
from view.main_controls import MainControls
from view.object_controls_manager import ObjectControlsManager


class WorldControlsPanel(IControls):
    PANEL_FLAGS = (
        imgui.WINDOW_NO_TITLE_BAR | imgui.WINDOW_NO_RESIZE | imgui.WINDOW_NO_MOVE
        | imgui.WINDOW_NO_COLLAPSE | imgui.WINDOW_NO_SAVED_SETTINGS
    )

    def __init__(
        self,
        screen_size: tuple[int, int],
        on_select: Callable[[IInspectable | None], None] | None = None,
    ):
        cfg = config.get("controls_panel")
        self._sidebar_width = int(cfg.get("sidebar_width", 340))
        self._toolbar_height = int(cfg.get("toolbar_height", 58))
        self._status_height = int(cfg.get("status_height", 30))
        self._screen_size = screen_size
        self._objects: list[IInspectable] = []
        self.main_controls = MainControls()
        self.object_controls = ObjectControlsManager(on_select)
        self.dt = 1 / 60

    @property
    def scene_rect(self) -> pygame.Rect:
        width, height = self._screen_size
        sidebar = min(self._sidebar_width, width // 2) if self.main_controls.sidebar_visible else 0
        top = min(self._toolbar_height, max(0, height - 1))
        bottom = min(self._status_height, max(0, height - top - 1))
        return pygame.Rect(0, top, max(1, width - sidebar), max(1, height - top - bottom))

    @property
    def obstacles_enabled(self) -> bool:
        return self.main_controls.obstacles_enabled

    @property
    def empathy_enabled(self) -> bool:
        return self.main_controls.empathy_enabled

    @property
    def paused(self) -> bool:
        return self.main_controls.paused

    def set_objects(self, objects: list[IInspectable]) -> None:
        self._objects = objects

    def open_object_controls(self, obj: IInspectable | None) -> None:
        if obj is not None:
            self.main_controls.sidebar_visible = True
            self.object_controls.open_for(obj)

    def set_mouse_world_position(self, x: float, y: float) -> None:
        self.main_controls.set_mouse_world_position(x, y)

    def process_event(self, event: pygame.event.Event) -> None:
        # Widgets consume input from the ImGui renderer during draw().
        pass

    def update(self, dt: float) -> None:
        self.dt = dt

    def draw(self) -> None:
        width, height = self._screen_size
        self._begin_panel("Toolbar", (0, 0), (width, self._toolbar_height))
        self.main_controls.draw_toolbar(width)
        imgui.end()
        scene = self.scene_rect
        if self.main_controls.sidebar_visible:
            self._begin_panel("Inspector", (scene.right, scene.top), (width - scene.right, scene.height))
            self.main_controls.draw_settings()
            section_title("Inspector")
            imgui.set_next_item_width(-1)
            if imgui.begin_combo("##select_object", "Select object..."):
                for obj in self._objects:
                    if imgui.selectable(f"{obj.get_display_name()}##select_{obj.get_inspectable_id()}")[0]:
                        self.object_controls.open_for(obj)
                imgui.end_combo()
            self.object_controls.draw()
            imgui.end()
        imgui.push_style_var(imgui.STYLE_WINDOW_PADDING, (12, 4))
        self._begin_panel("Status", (0, height - self._status_height), (width, self._status_height))
        self.main_controls.draw_status_bar(width)
        imgui.end()
        imgui.pop_style_var()

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return not self.scene_rect.collidepoint(pos)

    def set_window_size(self, size: tuple[int, int]) -> None:
        self._screen_size = size

    def consume_fit_request(self) -> bool:
        requested = self.main_controls.fit_requested
        self.main_controls.fit_requested = False
        return requested

    @classmethod
    def _begin_panel(cls, name: str, position, size) -> None:
        imgui.set_next_window_position(*position)
        imgui.set_next_window_size(*size)
        imgui.begin(name, flags=cls.PANEL_FLAGS)
