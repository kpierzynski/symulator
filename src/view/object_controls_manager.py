"""Keep object inspectors in stable, closable ImGui tabs."""

from collections.abc import Callable

import imgui

from view.inspectable import IInspectable
from view.object_controls import ObjectInspector


class ObjectControlsManager:
    def __init__(self, on_select: Callable[[IInspectable | None], None] | None = None):
        self._inspectors: dict[str, ObjectInspector] = {}
        self._selected_id: str | None = None
        self._focus_requested = False
        self._on_select = on_select

    def open_for(self, obj: IInspectable) -> None:
        obj_id = obj.get_inspectable_id()
        if self._selected_id != obj_id:
            self.commit_edits()
        if obj_id not in self._inspectors:
            self._inspectors[obj_id] = ObjectInspector(obj)
        self._selected_id = obj_id
        self._focus_requested = True
        if self._on_select is not None:
            self._on_select(obj)

    def commit_edits(self) -> None:
        for inspector in self._inspectors.values():
            inspector.commit_edits()

    def draw(self) -> None:
        if not self._inspectors:
            imgui.spacing()
            imgui.text_wrapped("Select element to inspect")
            return
        if imgui.begin_tab_bar("object_inspectors", flags=imgui.TAB_BAR_FITTING_POLICY_SCROLL):
            requested_id = self._selected_id if self._focus_requested else None
            for obj_id, inspector in list(self._inspectors.items()):
                flags = imgui.TAB_ITEM_SET_SELECTED if obj_id == requested_id else 0
                visible, opened = imgui.begin_tab_item(
                    f"{inspector.selected.get_display_name()}##{obj_id}", opened=True, flags=flags,
                )
                if visible:
                    if self._selected_id != obj_id and requested_id is None:
                        self.commit_edits()
                        self._selected_id = obj_id
                        if self._on_select is not None:
                            self._on_select(inspector.selected)
                    imgui.begin_child(f"inspector_body_{obj_id}")
                    inspector.draw()
                    imgui.end_child()
                    imgui.end_tab_item()
                if not opened:
                    inspector.commit_edits()
                    self._inspectors.pop(obj_id)
                    if self._selected_id == obj_id:
                        self._selected_id = None
                        if self._on_select is not None:
                            self._on_select(None)
            imgui.end_tab_bar()
        self._focus_requested = False
