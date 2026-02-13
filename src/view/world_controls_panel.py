import pygame
import pygame_gui

from view.robot_view import RobotView


class WorldControlsPanel:
    def __init__(self, screen_size: tuple[int, int]):
        self.ui_manager = pygame_gui.UIManager(screen_size)
        self.ui_window = pygame_gui.elements.UIWindow(
            rect=pygame.Rect(10, 10, 300, 300),
            manager=self.ui_manager,
            window_display_title="Controls",
        )
        self.ui_status = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 10, 260, 24),
            text="Obstacles: ON",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_toggle_obstacles = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(10, 40, 260, 30),
            text="Toggle obstacles",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_header = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 80, 260, 24),
            text="Selected robot",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_selected_id = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 104, 260, 20),
            text="id: -",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_pos_x_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 128, 50, 20),
            text="x:",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_pos_x_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(60, 126, 210, 24),
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_pos_y_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 154, 50, 20),
            text="y:",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_pos_y_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(60, 152, 210, 24),
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_heading_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 180, 50, 20),
            text="deg:",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_heading_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(60, 178, 210, 24),
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_motor_left_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 206, 50, 20),
            text="L:",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_motor_left_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(60, 204, 210, 24),
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_motor_right_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(10, 232, 50, 20),
            text="R:",
            manager=self.ui_manager,
            container=self.ui_window,
        )
        self.ui_motor_right_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(60, 230, 210, 24),
            manager=self.ui_manager,
            container=self.ui_window,
        )

        self._selected_robot: RobotView | None = None
        self._obstacles_enabled = True
        self._motor_overrides: dict[int, tuple[float, float]] = {}
        self._focused_entry: pygame_gui.elements.UITextEntryLine | None = None
        self._refresh_selected_robot_ui(force=True)

    @property
    def obstacles_enabled(self) -> bool:
        return self._obstacles_enabled

    def set_selected_robot(self, robot: RobotView | None) -> None:
        self._commit_focused_entry()
        self._selected_robot = robot
        self._focused_entry = None
        self._refresh_selected_robot_ui(force=True)

    def get_motor_override(self, robot_id: int) -> tuple[float, float] | None:
        return self._motor_overrides.get(robot_id)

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
            self._refresh_selected_robot_ui(force=True)

    def update(self, dt: float) -> None:
        self.ui_manager.update(dt)
        self._refresh_selected_robot_ui(force=False)

    def draw(self, surface: pygame.Surface) -> None:
        self.ui_manager.draw_ui(surface)

    def _commit_entry(self, ui_element: object) -> None:
        if self._selected_robot is None:
            return

        text = ""
        if ui_element == self.ui_pos_x_entry:
            text = self.ui_pos_x_entry.get_text()
        elif ui_element == self.ui_pos_y_entry:
            text = self.ui_pos_y_entry.get_text()
        elif ui_element == self.ui_heading_entry:
            text = self.ui_heading_entry.get_text()
        elif ui_element == self.ui_motor_left_entry:
            text = self.ui_motor_left_entry.get_text()
        elif ui_element == self.ui_motor_right_entry:
            text = self.ui_motor_right_entry.get_text()
        else:
            return

        value = self._parse_float(text)
        if value is None:
            return

        view = self._selected_robot
        robot_id = view.robot.robot_id

        if ui_element == self.ui_pos_x_entry:
            view.x = value
        elif ui_element == self.ui_pos_y_entry:
            view.y = value
        elif ui_element == self.ui_heading_entry:
            view.heading = value
        elif ui_element == self.ui_motor_left_entry:
            left, right = self._motor_overrides.get(robot_id, self._current_motor_inputs(view))
            left = max(-1.0, min(1.0, value))
            self._motor_overrides[robot_id] = (left, right)
            self._set_motor_inputs(view, left, right)
        elif ui_element == self.ui_motor_right_entry:
            left, right = self._motor_overrides.get(robot_id, self._current_motor_inputs(view))
            right = max(-1.0, min(1.0, value))
            self._motor_overrides[robot_id] = (left, right)
            self._set_motor_inputs(view, left, right)

    def _commit_focused_entry(self) -> None:
        if self._focused_entry is not None:
            self._commit_entry(self._focused_entry)

    def _refresh_selected_robot_ui(self, force: bool) -> None:
        if self._selected_robot is None:
            self.ui_selected_id.set_text("id: -")
            self._set_entry_text(self.ui_pos_x_entry, "", force)
            self._set_entry_text(self.ui_pos_y_entry, "", force)
            self._set_entry_text(self.ui_heading_entry, "", force)
            self._set_entry_text(self.ui_motor_left_entry, "", force)
            self._set_entry_text(self.ui_motor_right_entry, "", force)
            return

        view = self._selected_robot
        self.ui_selected_id.set_text(f"id: {view.robot.robot_id}")
        self._set_entry_text(self.ui_pos_x_entry, f"{view.x:.2f}", force)
        self._set_entry_text(self.ui_pos_y_entry, f"{view.y:.2f}", force)
        self._set_entry_text(self.ui_heading_entry, f"{view.heading:.2f}", force)
        left, right = self._current_motor_inputs(view)
        self._set_entry_text(self.ui_motor_left_entry, f"{left:.2f}", force)
        self._set_entry_text(self.ui_motor_right_entry, f"{right:.2f}", force)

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

    def _entry_at_pos(
        self,
        pos: tuple[int, int],
    ) -> pygame_gui.elements.UITextEntryLine | None:
        entries = [
            self.ui_pos_x_entry,
            self.ui_pos_y_entry,
            self.ui_heading_entry,
            self.ui_motor_left_entry,
            self.ui_motor_right_entry,
        ]
        for entry in entries:
            if entry.get_abs_rect().collidepoint(pos):
                return entry
        return None

    @staticmethod
    def _parse_float(text: str) -> float | None:
        try:
            return float(text.strip())
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _set_motor_inputs(view: RobotView, left: float, right: float) -> None:
        for actuator in view.robot.actuators:
            if actuator.name == "left_motor":
                actuator.set_input(left)
            elif actuator.name == "right_motor":
                actuator.set_input(right)

    @staticmethod
    def _current_motor_inputs(view: RobotView) -> tuple[float, float]:
        left = 0.0
        right = 0.0
        for actuator in view.robot.actuators:
            if actuator.name == "left_motor":
                value = actuator.get_input()
                left = float(value) if value is not None else 0.0
            elif actuator.name == "right_motor":
                value = actuator.get_input()
                right = float(value) if value is not None else 0.0
        return left, right
