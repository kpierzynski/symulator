"""Experiment controls and live status, drawn with Dear ImGui."""

import imgui

from view.imgui_theme import ACCENT, MUTED, section_title


class MainControls:
    def __init__(self):
        self.obstacles_enabled = True
        self.empathy_enabled = True
        self.paused = False
        self.fit_requested = False
        self.sidebar_visible = True
        self._mouse_world_position = (0.0, 0.0)
        self._elapsed_time = 0.0
        self._random_seed: int | None = None
        self._robot_count = 0
        self._zoom = 1.0
        self._fps = 0.0

    def set_status(self, *, elapsed: float, seed: int | None, robot_count: int, zoom: float, fps: float) -> None:
        self._elapsed_time, self._random_seed = elapsed, seed
        self._robot_count, self._zoom, self._fps = robot_count, zoom, fps

    def set_mouse_world_position(self, x: float, y: float) -> None:
        self._mouse_world_position = (x, y)

    def draw_toolbar(self, width: int) -> None:
        imgui.text_colored("symulator", *ACCENT)
        imgui.same_line(position=max(310, width - 310))
        if imgui.button("Resume" if self.paused else "Pause", width=86):
            self.paused = not self.paused
        imgui.same_line()
        if imgui.button("Fit scene", width=86):
            self.fit_requested = True
        imgui.same_line()
        if imgui.button("Inspector", width=96):
            self.sidebar_visible = not self.sidebar_visible

    def draw_settings(self) -> None:
        section_title("Experiment")
        status = "PAUSED" if self.paused else "RUNNING"
        color = (0.95, 0.72, 0.35, 1) if self.paused else ACCENT
        imgui.text_colored(status, *color)
        imgui.same_line()
        imgui.text(f"{self._elapsed_time:7.2f} s  /  {self._robot_count} robots")
        imgui.text_colored(f"Seed  {self._random_seed}", *MUTED)
        _, self.obstacles_enabled = imgui.checkbox("Enable obstacles", self.obstacles_enabled)
        _, self.empathy_enabled = imgui.checkbox("Enable empathy", self.empathy_enabled)

    def draw_status_bar(self, width: int) -> None:
        imgui.text_colored("drag robot to move  |  drag background to pan  |  wheel to zoom", *MUTED)
        if width >= 1000:
            imgui.same_line(position=width - 300)
            x, y = self._mouse_world_position
            imgui.text_colored(f"{x:.0f}, {y:.0f}   /   {self._zoom:.0%}   /   {self._fps:.0f} fps", *MUTED)
