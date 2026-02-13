import json

import pygame
import pygame_gui

from view.inspectable import IInspectable


class WorldControlsPanel:
    def __init__(
        self,
        screen_size: tuple[int, int],
        config: dict[str, object],
    ):
        self._window_x = int(config["padding_x"])
        self._window_y = int(config["padding_y"])
        self._window_width = int(config["width"])
        self._window_height = int(config["height"])
        self._title = str(config["title"])

        self._content_padding = int(config["content_padding"])
        self._label_width = int(config["label_width"])
        self._row_height = int(config["row_height"])
        self._row_gap = int(config["row_gap"])

        self._content_width = self._window_width - (self._content_padding * 2)
        self._field_height = max(22, self._row_height - 6)

        self._top_y = self._content_padding
        self._separator_y = self._top_y + self._row_height + self._row_gap
        self._selection_y = self._separator_y + self._row_gap
        self._fields_panel_y = self._selection_y + self._row_height + self._row_gap
        self._fields_panel_height = (
            self._window_height - self._fields_panel_y - self._content_padding
        )

        self._fields_inner_padding = self._row_gap
        self._panel_content_width = self._content_width - (self._fields_inner_padding * 2)
        self._entry_width = self._panel_content_width - self._label_width
        self._toggle_x = self._content_padding + self._label_width + self._row_gap
        self._toggle_width = self._content_width - self._label_width - self._row_gap
        self._fields_header_y = self._fields_inner_padding
        self._fields_row_start_y = (
            self._fields_header_y + self._field_height + self._row_gap
        )

        theme = config.get("theme")
        if not isinstance(theme, dict):
            raise ValueError("Missing or invalid controls_panel.theme in config.")
        theme_path = "/tmp/symulator_controls_theme.json"
        with open(theme_path, "w", encoding="utf-8") as handle:
            json.dump(self._build_theme(theme), handle)

        self.ui_manager = pygame_gui.UIManager(screen_size, theme_path)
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
        self.ui_obstacles_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._top_y,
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
                self._top_y,
                self._toggle_width,
                self._row_height,
            ),
            text="",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._selection_y,
                self._content_width,
                self._row_height,
            ),
            text="[SELECT OBJECT TO VIEW]",
            manager=self.ui_manager,
            container=self.ui_window,
        )

        self.ui_fields_panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._fields_panel_y,
                self._content_width,
                self._fields_panel_height,
            ),
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_fields_header_name = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._fields_inner_padding,
                self._fields_header_y,
                self._label_width,
                self._field_height,
            ),
            text="Property",
            manager=self.ui_manager,
            container=self.ui_fields_panel,
        )
        self.ui_fields_header_value = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._fields_inner_padding + self._label_width,
                self._fields_header_y,
                self._entry_width,
                self._field_height,
            ),
            text="Value",
            manager=self.ui_manager,
            container=self.ui_fields_panel,
        )
        self.ui_fields_empty = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._fields_inner_padding,
                self._fields_row_start_y,
                self._panel_content_width,
                self._field_height,
            ),
            text="[NO MODIFIABLE PROPERTIES]",
            manager=self.ui_manager,
            container=self.ui_fields_panel,
        )

        self._selected: IInspectable | None = None
        self._obstacles_enabled = True
        self._focused_entry: pygame_gui.elements.UITextEntryLine | None = None
        self._field_labels: list[pygame_gui.elements.UILabel] = []
        self._field_entries: dict[str, pygame_gui.elements.UITextEntryLine] = {}

        self._refresh_obstacles_ui()
        self._refresh_selected_ui(force=True)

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
                self._refresh_obstacles_ui()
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
        self._draw_separator(surface)

    def _draw_separator(self, surface: pygame.Surface) -> None:
        label_rect = self.ui_obstacles_label.get_abs_rect()
        toggle_rect = self.ui_toggle_obstacles.get_abs_rect()
        line_left = label_rect.left
        line_right = toggle_rect.right
        line_y = max(label_rect.bottom, toggle_rect.bottom) + self._row_gap
        pygame.draw.line(surface, (0, 0, 0), (line_left, line_y), (line_right, line_y), 1)

    def _rebuild_fields(self) -> None:
        for label in self._field_labels:
            label.kill()
        for entry in self._field_entries.values():
            entry.kill()
        self._field_labels = []
        self._field_entries = {}

        if self._selected is None:
            self.ui_fields_header_name.hide()
            self.ui_fields_header_value.hide()
            self.ui_fields_empty.hide()
            return

        y = self._fields_row_start_y
        fields = self._selected.get_numeric_fields()
        for field_name in fields.keys():
            label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding,
                    y,
                    self._label_width,
                    self._field_height,
                ),
                text=f"{self._field_label(field_name)}:",
                manager=self.ui_manager,
                container=self.ui_fields_panel,
            )
            entry = pygame_gui.elements.UITextEntryLine(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding + self._label_width,
                    y,
                    self._entry_width,
                    self._field_height,
                ),
                manager=self.ui_manager,
                container=self.ui_fields_panel,
            )
            self._field_labels.append(label)
            self._field_entries[field_name] = entry
            y += self._row_height

        self.ui_fields_header_name.show()
        self.ui_fields_header_value.show()
        if fields:
            self.ui_fields_empty.hide()
        else:
            self.ui_fields_empty.show()

    def _refresh_selected_ui(self, force: bool) -> None:
        if self._selected is None:
            self.ui_selected_label.set_text("[SELECT OBJECT TO VIEW]")
            for entry in self._field_entries.values():
                self._set_entry_text(entry, "", force)
            return

        self.ui_selected_label.set_text(f"[SELECTED: {self._selected.get_display_name()}]")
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

    def _refresh_obstacles_ui(self) -> None:
        if self._obstacles_enabled:
            self.ui_toggle_obstacles.set_text("Hide")
        else:
            self.ui_toggle_obstacles.set_text("Show")

    @staticmethod
    def _field_label(field_name: str) -> str:
        return field_name.replace("_", " ").title()

    @staticmethod
    def _parse_float(text: str) -> float | None:
        try:
            return float(text.strip())
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _build_theme(theme: dict[str, object]) -> dict[str, object]:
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
