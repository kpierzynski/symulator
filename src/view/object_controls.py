"""Inspector content shared by robot, target and obstacle tabs."""

import imgui

from view.imgui_theme import ACCENT, MUTED, section_title
from view.inspectable import IInspectable
from view.robot_view import RobotView


class ObjectInspector:
    VECTOR_LABELS = (
        "Target visible", "Target distance", "Neighbour visible", "Neighbour sees target",
        "Neighbour distance", "Stuck", "Battery", "Certainty",
    )

    def __init__(self, selected: IInspectable):
        self.selected = selected
        self._field_values: dict[str, float] = {}
        self._edited_fields: set[str] = set()
        self._active_field: str | None = None

    def draw(self) -> None:
        imgui.text_colored(self.selected.get_display_name(), *ACCENT)
        if isinstance(self.selected, RobotView):
            self._draw_robot_summary(self.selected)
        self._draw_actions()
        section_title("Properties")
        fields = self.selected.get_fields()
        editable = self.selected.get_editable_fields()
        imgui.columns(2, "editable_properties", border=False)
        imgui.set_column_width(0, 100)
        for name in editable:
            if name in fields:
                self._draw_numeric_field(name, float(fields[name]))
        imgui.columns(1)
        if isinstance(self.selected, RobotView):
            self._draw_robot_state(self.selected)
            self._draw_knowledge(self.selected)
        else:
            for name, value in fields.items():
                if name not in editable:
                    imgui.text_wrapped(f"{self._field_label(name)}: {value}")

    def _draw_numeric_field(self, name: str, current_value: float) -> None:
        if self._active_field != name and name not in self._edited_fields:
            self._field_values[name] = current_value
        imgui.text_colored(self._field_label(name), *MUTED)
        imgui.next_column()
        imgui.set_next_item_width(-1)
        changed, value = imgui.input_float(f"##{name}", self._field_values[name], format="%.3f")
        active = imgui.is_item_active()
        if changed:
            self._field_values[name] = value
            self._edited_fields.add(name)
        if active:
            self._active_field = name
        enter = active and imgui.is_key_pressed(imgui.get_io().key_map[imgui.KEY_ENTER])
        if imgui.is_item_deactivated_after_edit() or enter:
            self._commit_field(name)
        if self._active_field == name and not active:
            self._active_field = None
        imgui.next_column()

    def _commit_field(self, name: str) -> None:
        if name in self._edited_fields:
            self.selected.set_numeric_field(name, self._field_values[name])
            self._edited_fields.discard(name)

    def commit_edits(self) -> None:
        for name in tuple(self._edited_fields):
            self._commit_field(name)
        self._active_field = None

    def _draw_actions(self) -> None:
        actions = self.selected.get_actions()
        if not actions:
            return
        section_title("Controls")
        available = imgui.get_content_region_available_width()
        for index, action in enumerate(actions):
            if index % 2:
                imgui.same_line()
            last_single_button = index == len(actions) - 1 and index % 2 == 0
            width = available if last_single_button else (available - imgui.get_style().item_spacing.x) / 2
            if imgui.button(action.label, width=width):
                self.commit_edits()
                action.execute()

    @staticmethod
    def _draw_robot_summary(view: RobotView) -> None:
        robot = view.robot
        action = robot.decision.action
        label = action.value.removeprefix("action_").replace("_", " ").capitalize() if action else "Idle"
        imgui.text_wrapped(label)
        emp, ego = robot.stats["emp"], robot.stats["ego"]
        imgui.text_colored(f"Decisions   {emp} empathetic  /  {ego} individual", *MUTED)

    def _draw_robot_state(self, view: RobotView) -> None:
        if imgui.collapsing_header("Internal state", flags=imgui.TREE_NODE_DEFAULT_OPEN)[0]:
            imgui.columns(2, "state_vector", border=False)
            imgui.set_column_width(0, 170)
            for label, value in zip(self.VECTOR_LABELS, view.robot.vector):
                imgui.text_colored(label, *MUTED)
                imgui.next_column()
                imgui.progress_bar(max(0.0, min(1.0, value)), size=(-1, 18), overlay=f"{value:.2f}")
                imgui.next_column()
            imgui.columns(1)

    @staticmethod
    def _draw_knowledge(view: RobotView) -> None:
        knowledge = view.robot.knowledge
        if imgui.collapsing_header(f"Knowledge ({len(knowledge)})")[0]:
            for index, goal in enumerate(knowledge):
                if imgui.tree_node(f"{goal.name}##knowledge_{index}"):
                    imgui.text_wrapped(goal.action.value.removeprefix("action_"))
                    imgui.text(f"Reward  {goal.reward:.2f}")
                    imgui.text_wrapped(str(list(goal.vector)))
                    imgui.tree_pop()

    @staticmethod
    def _field_label(name: str) -> str:
        return name.replace("_", " ").capitalize()
