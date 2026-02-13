import pygame
import pygame_gui

from view.inspectable import IInspectable


class WorldControlsPanel:
    def __init__(
        self,
        screen_size: tuple[int, int],
        config: dict[str, str | int | float],
    ):
        self._window_x = int(config["x"])
        self._window_y = int(config["y"])
        self._window_width = int(config["width"])
        self._window_height = int(config["height"])
        self._title = str(config["title"])
        self._padding_x = int(config["padding_x"])
        self._status_y = int(config["status_y"])
        self._status_height = int(config["status_height"])
        self._toggle_y = int(config["toggle_y"])
        self._toggle_height = int(config["toggle_height"])
        self._selected_header_y = int(config["selected_header_y"])
        self._selected_id_y = int(config["selected_id_y"])
        self._row_start_y = int(config["row_start_y"])
        self._row_height = int(config["row_height"])
        self._label_width = int(config["label_width"])
        self._field_height = int(config["field_height"])
        self._content_width = self._window_width - (self._padding_x * 2)
        self._entry_width = self._content_width - self._label_width

        self.ui_manager = pygame_gui.UIManager(screen_size)
        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(
                self._window_x,
                self._window_y,
                self._window_width,
                self._window_height,
            ),
            manager=self.ui_manager,
            window_display_title=self._title,
        )
        self.ui_status = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._padding_x,
                self._status_y,
                self._content_width,
                self._status_height,
            ),
            text="Obstacles: ON",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_toggle_obstacles = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(
                self._padding_x,
                self._toggle_y,
                self._content_width,
                self._toggle_height,
            ),
            text="Toggle Obstacles",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_header = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._padding_x,
                self._selected_header_y,
                self._content_width,
                self._field_height,
            ),
            text="Selected Object",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_id = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._padding_x,
                self._selected_id_y,
                self._content_width,
                self._field_height,
            ),
            text="id: -",
            manager=self.ui_manager,
            container=self.ui_window,
        )

        self._selected: IInspectable | None = None
        self._obstacles_enabled = True
        self._focused_entry: pygame_gui.elements.UITextEntryLine | None = None
        self._field_labels: list[pygame_gui.elements.UILabel] = []
        self._field_entries: dict[str, pygame_gui.elements.UITextEntryLine] = {}

    @property
    def obstacles_enabled(self) -> bool:
        return self._obstacles_enabled

    def set_selected_object(self, obj: IInspectable | None) -> None:
        self._commit_focused_entry()
        self._selected = obj
        self._focused_entry = None
        self._rebuild_fields()
        self._refresh_selected_ui(force=True)

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return self.ui_window.get_abs_rect().collidepoint(pos)

    def process_event(self, event: pygame.event.Event) -> None:
        self.ui_manager.process_events(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.ui_toggle_obstacles:
                self._obstacles_enabled = not self._obstacles_enabled
                state = "ON" if self._obstacles_enabled else "OFF"
                self.ui_status.set_text(f"Obstacles: {state}")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked_entry = self._entry_at_pos(event.pos)
            if clicked_entry is not self._focused_entry:
                self._commit_focused_entry()
                self._focused_entry = clicked_entry
        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            self._commit_entry(event.ui_element)
            if event.ui_element == self._focused_entry:
                self._focused_entry = None
            self._refresh_selected_ui(force=True)

    def update(self, dt: float) -> None:
        self.ui_manager.update(dt)
        self._refresh_selected_ui(force=False)

    def draw(self, surface: pygame.Surface) -> None:
        self.ui_manager.draw_ui(surface)

    def _rebuild_fields(self) -> None:
        for label in self._field_labels:
            label.kill()
        for entry in self._field_entries.values():
            entry.kill()
        self._field_labels = []
        self._field_entries = {}

        if self._selected is None:
            return

        y = self._row_start_y
        for field_name in self._selected.get_numeric_fields().keys():
            label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._padding_x,
                    y,
                    self._label_width,
                    self._field_height,
                ),
                text=f"{self._field_label(field_name)}:",
                manager=self.ui_manager,
                container=self.ui_window,
            )
            entry = pygame_gui.elements.UITextEntryLine(
                relative_rect=pygame.Rect(
                    self._padding_x + self._label_width,
                    y,
                    self._entry_width,
                    self._field_height,
                ),
                manager=self.ui_manager,
                container=self.ui_window,
            )
            self._field_labels.append(label)
            self._field_entries[field_name] = entry
            y += self._row_height

    def _refresh_selected_ui(self, force: bool) -> None:
        if self._selected is None:
            self.ui_selected_id.set_text("id: -")
            for entry in self._field_entries.values():
                self._set_entry_text(entry, "", force)
            return

        self.ui_selected_id.set_text(self._selected.get_display_name())
        fields = self._selected.get_numeric_fields()
        for field_name, value in fields.items():
            entry = self._field_entries.get(field_name)
            if entry is None:
                continue
            self._set_entry_text(entry, f"{value:.2f}", force)

    def _commit_focused_entry(self) -> None:
        if self._focused_entry is not None:
            self._commit_entry(self._focused_entry)

    def _commit_entry(self, ui_element: object) -> None:
        if self._selected is None:
            return
        field_name = self._field_for_entry(ui_element)
        if field_name is None:
            return
        entry = self._field_entries[field_name]
        value = self._parse_float(entry.get_text())
        if value is None:
            return

        self._selected.set_numeric_field(field_name, value)

    def _field_for_entry(self, entry_obj: object) -> str | None:
        for field_name, entry in self._field_entries.items():
            if entry is entry_obj:
                return field_name
        return None

    def _entry_at_pos(
        self,
        pos: tuple[int, int],
    ) -> pygame_gui.elements.UITextEntryLine | None:
        for entry in self._field_entries.values():
            if entry.get_abs_rect().collidepoint(pos):
                return entry
        return None

    def _set_entry_text(
        self,
        entry: pygame_gui.elements.UITextEntryLine,
        text: str,
        force: bool,
    ) -> None:
        if not force and self._focused_entry == entry:
            return
        if entry.get_text() != text:
            entry.set_text(text)

    @staticmethod
    def _field_label(field_name: str) -> str:
        return field_name.replace("_", " ").title()

    @staticmethod
    def _parse_float(text: str) -> float | None:
        try:
            return float(text.strip())
        except (TypeError, ValueError):
            return None
