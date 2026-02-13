import pygame
import pygame_gui

from view.inspectable import IInspectable


class WorldControlsPanel:
    def __init__(self, screen_size: tuple[int, int]):
        self.ui_manager = pygame_gui.UIManager(screen_size)
        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(10, 10, 320, 360),
            manager=self.ui_manager,
            window_display_title="Controls",
        )
        self.ui_status = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 10, 280, 24),
            text="Obstacles: ON",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_toggle_obstacles = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(10, 40, 280, 30),
            text="Toggle obstacles",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_header = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 80, 280, 24),
            text="Selected object",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_id = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 104, 280, 20),
            text="id: -",
            manager=self.ui_manager,
            container=self.ui_window,
        )

        self._selected: IInspectable | None = None
        self._obstacles_enabled = True
        self._focused_entry: pygame_gui.elements.UITextEntryLine | None = None
        self._field_labels: list[pygame_gui.elements.UILabel] = []
        self._field_entries: dict[str, pygame_gui.elements.UITextEntryLine] = {}
        self._motor_overrides: dict[str, tuple[float, float]] = {}

    @property
    def obstacles_enabled(self) -> bool:
        return self._obstacles_enabled

    def set_selected_object(self, obj: IInspectable | None) -> None:
        self._commit_focused_entry()
        self._selected = obj
        self._focused_entry = None
        self._rebuild_fields()
        self._refresh_selected_ui(force=True)

    def get_motor_override(self, inspectable_id: str) -> tuple[float, float] | None:
        return self._motor_overrides.get(inspectable_id)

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

        y = 130
        for field_name in self._selected.get_numeric_fields().keys():
            label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(10, y, 90, 20),
                text=f"{self._field_label(field_name)}:",
                manager=self.ui_manager,
                container=self.ui_window,
            )
            entry = pygame_gui.elements.UITextEntryLine(
                relative_rect=pygame.Rect(100, y - 2, 190, 24),
                manager=self.ui_manager,
                container=self.ui_window,
            )
            self._field_labels.append(label)
            self._field_entries[field_name] = entry
            y += 26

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
        self._save_motor_override_if_applicable()

    def _save_motor_override_if_applicable(self) -> None:
        if self._selected is None:
            return
        fields = self._selected.get_numeric_fields()
        if "left_motor" not in fields or "right_motor" not in fields:
            return
        inspectable_id = self._selected.get_inspectable_id()
        self._motor_overrides[inspectable_id] = (
            max(-1.0, min(1.0, fields["left_motor"])),
            max(-1.0, min(1.0, fields["right_motor"])),
        )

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
        return field_name.replace("_", " ")

    @staticmethod
    def _parse_float(text: str) -> float | None:
        try:
            return float(text.strip())
        except (TypeError, ValueError):
            return None
