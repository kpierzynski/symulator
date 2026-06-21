import pygame
import pygame_gui

from config import config
from view.icontrols import IControls
from view.inspectable import IInspectable, InspectableAction


class ObjectControlsWindow(IControls):
    def __init__(
        self,
        ui_manager: pygame_gui.UIManager,
        selected: IInspectable,
        position: tuple[int, int],
    ):
        controls_panel_cfg = config.get("controls_panel")
        assert isinstance(controls_panel_cfg, dict)

        self._selected = selected
        self._window_x = int(position[0])
        self._window_y = int(position[1])
        self._window_width = int(controls_panel_cfg["width"])
        self._window_height = int(controls_panel_cfg["height"])

        self._content_padding = int(controls_panel_cfg["content_padding"])
        self._label_width = int(controls_panel_cfg["label_width"])
        self._row_height = int(controls_panel_cfg["row_height"])
        self._row_gap = int(controls_panel_cfg["row_gap"])

        self._content_width = self._window_width - (self._content_padding * 2)
        self._field_height = max(22, self._row_height - 6)
        self._fields_inner_padding = self._row_gap
        self._panel_content_width = self._content_width - (self._fields_inner_padding * 2)
        self._entry_width = self._panel_content_width - self._label_width

        self._selection_y = self._content_padding
        self._fields_panel_y = self._selection_y + self._row_height + self._row_gap
        self._fields_panel_height = (
            self._window_height - self._fields_panel_y - self._content_padding
        )

        self.ui_manager = ui_manager
        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(
                self._window_x,
                self._window_y,
                self._window_width,
                self._window_height,
            ),
            manager=self.ui_manager,
            window_display_title=f"Object: {self._selected.get_display_name()}",
            object_id="#object_controls_window",
        )
        self.ui_selected_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._selection_y,
                self._content_width,
                self._row_height,
            ),
            text=f"[SELECTED: {self._selected.get_display_name()}]",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_fields_scroll = pygame_gui.elements.UIScrollingContainer(
            relative_rect=pygame.Rect(
                self._content_padding,
                self._fields_panel_y,
                self._content_width,
                self._fields_panel_height,
            ),
            manager=self.ui_manager,
            container=self.ui_window,
            allow_scroll_x=False,
            allow_scroll_y=True,
        )
        self._fields_container = self.ui_fields_scroll.get_container()
        self.ui_fields_scroll.set_scrollable_area_dimensions(
            (self._content_width, self._fields_panel_height),
        )

        self._focused_entry: pygame_gui.elements.UITextEntryLine | None = None
        self._field_labels: list[pygame_gui.elements.UILabel] = []
        self._field_entries: dict[str, pygame_gui.elements.UITextEntryLine] = {}
        self._action_buttons: list[pygame_gui.elements.UIButton] = []
        self._action_by_button_id: dict[int, InspectableAction] = {}
        self._dynamic_labels: list[pygame_gui.elements.UILabel] = []
        self._rebuild_content()
        self._refresh_ui(force=True)

    @property
    def inspectable_id(self) -> str:
        return self._selected.get_inspectable_id()

    def focus(self) -> None:
        self.ui_window.focus()

    def process_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            action = self._action_by_button_id.get(id(event.ui_element))
            if action is not None:
                self._commit_focused_entry()
                action.execute()
                self._rebuild_content()
                self._refresh_ui(force=True)
                return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked_entry = self._entry_at_pos(event.pos)
            if clicked_entry is not self._focused_entry:
                self._commit_focused_entry()
                self._focused_entry = clicked_entry
        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            self._commit_entry(event.ui_element)
            if event.ui_element == self._focused_entry:
                self._focused_entry = None
            self._refresh_ui(force=True)

    def update(self, dt: float) -> None:
        _ = dt
        self._refresh_ui(force=False)

    def draw(self, surface: pygame.Surface) -> None:
        _ = surface
        pass

    def is_mouse_over(self, pos: tuple[int, int]) -> bool:
        return self.ui_window.get_abs_rect().collidepoint(pos)

    def is_closed_by(self, event: pygame.event.Event) -> bool:
        return event.type == pygame_gui.UI_WINDOW_CLOSE and event.ui_element == self.ui_window

    def _rebuild_content(self) -> None:
        for label in self._dynamic_labels:
            label.kill()
        for label in self._field_labels:
            label.kill()
        for entry in self._field_entries.values():
            entry.kill()
        for button in self._action_buttons:
            button.kill()

        self._dynamic_labels = []
        self._field_labels = []
        self._field_entries = {}
        self._action_buttons = []
        self._action_by_button_id = {}

        y = self._fields_inner_padding

        actions = self._selected.get_actions()
        if actions:
            actions_label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding,
                    y,
                    self._panel_content_width,
                    self._field_height,
                ),
                text="Actions",
                manager=self.ui_manager,
                container=self._fields_container,
            )
            self._dynamic_labels.append(actions_label)
            y += self._row_height

            for action in actions:
                button = pygame_gui.elements.UIButton(
                    relative_rect=pygame.Rect(
                        self._fields_inner_padding,
                        y,
                        self._panel_content_width,
                        self._row_height,
                    ),
                    text=action.label,
                    manager=self.ui_manager,
                    container=self._fields_container,
                )
                self._action_buttons.append(button)
                self._action_by_button_id[id(button)] = action
                y += self._row_height + self._row_gap

            y += self._row_gap

        fields = self._selected.get_fields()
        if fields:
            header_property = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding,
                    y,
                    self._label_width,
                    self._field_height,
                ),
                text="Property",
                manager=self.ui_manager,
                container=self._fields_container,
            )
            header_value = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding + self._label_width,
                    y,
                    self._entry_width,
                    self._field_height,
                ),
                text="Value",
                manager=self.ui_manager,
                container=self._fields_container,
            )
            self._dynamic_labels.append(header_property)
            self._dynamic_labels.append(header_value)
            y += self._row_height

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
                    container=self._fields_container,
                )
                entry = pygame_gui.elements.UITextEntryLine(
                    relative_rect=pygame.Rect(
                        self._fields_inner_padding + self._label_width,
                        y,
                        self._entry_width,
                        self._field_height,
                    ),
                    manager=self.ui_manager,
                    container=self._fields_container,
                )
                self._field_labels.append(label)
                self._field_entries[field_name] = entry
                y += self._row_height
        else:
            empty_label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self._fields_inner_padding,
                    y,
                    self._panel_content_width,
                    self._field_height,
                ),
                text="[NO MODIFIABLE PROPERTIES]",
                manager=self.ui_manager,
                container=self._fields_container,
            )
            self._dynamic_labels.append(empty_label)

        scroll_height = max(self._fields_panel_height, y + self._fields_inner_padding)
        self.ui_fields_scroll.set_scrollable_area_dimensions(
            (self._content_width, scroll_height),
        )

    def _refresh_ui(self, force: bool) -> None:
        self.ui_selected_label.set_text(f"[SELECTED: {self._selected.get_display_name()}]")
        fields = self._selected.get_fields()
        if list(fields.keys()) != list(self._field_entries.keys()):
            self._commit_focused_entry()
            self._focused_entry = None
            self._rebuild_content()
            force = True

        for field_name, value in fields.items():
            entry = self._field_entries.get(field_name)
            if entry is None:
                continue
            self._set_entry_text(entry, self._format_field_value(value), force)

    def _commit_focused_entry(self) -> None:
        if self._focused_entry is not None:
            self._commit_entry(self._focused_entry)

    def _commit_entry(self, ui_element: object) -> None:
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
    def _format_field_value(value: object) -> str:
        if isinstance(value, (int, float)):
            return f"{float(value):.2f}"
        return str(value)

    @staticmethod
    def _parse_float(text: str) -> float | None:
        try:
            return float(text.strip())
        except (TypeError, ValueError):
            return None
