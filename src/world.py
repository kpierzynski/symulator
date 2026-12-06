from pathlib import Path

import pygame
from config import config

from simulation import Simulation
from view.camera import Camera
from view.collidable import ICollidable
from view.inspectable import IInspectable
from view.imgui_renderer import ImGuiRenderer
from view.obstacle_view import ObstacleView
from view.robot_view import RobotView
from view.target_view import TargetView
from view.world_controls_panel import WorldControlsPanel


class World:
    BG_TEXTURE_PATH = Path(__file__).resolve().parent / "assets" / "bg.png"

    def __init__(self, random_seed: int | None = None, *, simulation: Simulation | None = None):
        cfg = config

        window_cfg = cfg.get("window")
        width = int(window_cfg.get("width"))
        height = int(window_cfg.get("height"))

        self.size = (width, height)
        self.fps = int(cfg.get("fps"))
        self._background_color = tuple(cfg.get("background").get("color", (30, 30, 30)))

        world_cfg = cfg.get("world")
        world_width = int(world_cfg.get("width"))
        world_height = int(world_cfg.get("height"))
        self.simulation = simulation if simulation is not None else Simulation((world_width, world_height), random_seed)
        self.world_size = self.simulation.world_size
        rendering_cfg = cfg.get("rendering") or {}
        self._render_scale = rendering_cfg.get("supersampling", 2)
        if type(self._render_scale) is not int or not 1 <= self._render_scale <= 4:
            raise ValueError("rendering.supersampling must be an integer from 1 to 4")

        marker_cfg = cfg.get("robot_marker")
        marker_color = marker_cfg.get("color")
        self._robot_marker_color = (
            int(marker_color[0]),
            int(marker_color[1]),
            int(marker_color[2]),
        )
        self._robot_marker_radius = int(marker_cfg.get("radius", 42))
        self._robot_marker_selected_width = int(marker_cfg.get("selected_width", 1))
        self._robot_marker_drag_width = int(marker_cfg.get("drag_width", 4))

        pygame.init()
        pygame.display.set_caption("symulator")
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 2)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 1)
        self.screen = pygame.display.set_mode(self.size, pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE)
        self._renderer = ImGuiRenderer(self.size, int(cfg.get("controls_panel").get("font_size", 16)))
        self._closed = False
        self.clock = pygame.time.Clock()
        render_size = tuple(dimension * self._render_scale for dimension in self.world_size)
        self.world_surface = pygame.Surface(render_size)
        background = self._build_repeating_background(self.world_size)
        self.background_surface = pygame.transform.smoothscale(background, render_size)
        self.controls_panel = WorldControlsPanel(self.size, on_select=self._select_inspectable)
        self.controls_panel.main_controls.empathy_enabled = self.simulation.empathy_enabled
        self._scene_rect = self.controls_panel.scene_rect
        self.scene_surface = pygame.Surface(self._scene_rect.size)

        self.views: list[RobotView] = []
        self.selectables: list[ICollidable] = []
        self.obstacles: list[ObstacleView] = []
        self.targets: list[TargetView] = []
        self.running = False
        fit_zoom = min(self._scene_rect.width / self.world_size[0], self._scene_rect.height / self.world_size[1])
        self.camera = Camera(self.world_size, self._scene_rect.size, zoom=fit_zoom)
        self._fit_scene()
        self._panning = False
        self._last_mouse_pos: tuple[int, int] | None = None
        self._dragged_robot: RobotView | None = None
        self._selected_robot: RobotView | None = None
        self._drag_offset: tuple[float, float] = (0.0, 0.0)
        self.controls_panel.set_objects(self.selectables)
        self._report_written = False
        self._report_file = open(f"report_{self.simulation.random_seed}.txt", "w", encoding="utf-8")
        for obstacle in self.simulation.obstacles:
            self.add_obstacle(ObstacleView(model=obstacle))
        for target in self.simulation.targets:
            self.add_target(TargetView(model=target))
        for robot in self.simulation.robots:
            self.add_robot(RobotView(robot))

    def add_robot(self, view: RobotView) -> None:
        if not any(robot is view.robot for robot in self.simulation.robots):
            self.simulation.add_robot(view.robot)
        self.views.append(view)
        self.selectables.append(view)

    def add_obstacle(self, obstacle: ObstacleView) -> None:
        if not any(model is obstacle.model for model in self.simulation.obstacles):
            self.simulation.add_obstacle(obstacle.model)
        self.obstacles.append(obstacle)
        self.selectables.append(obstacle)

    def add_target(self, target: TargetView) -> None:
        if not any(model is target.model for model in self.simulation.targets):
            self.simulation.add_target(target.model)
        self.targets.append(target)
        self.selectables.append(target)

    @property
    def _elapsed_time(self) -> float:
        return self.simulation.elapsed_time

    def update(self, dt: float) -> None:
        # Forward UI commands explicitly; the engine never reads widgets or views.
        self.simulation.obstacles_enabled = self.controls_panel.obstacles_enabled
        self.simulation.empathy_enabled = self.controls_panel.empathy_enabled
        paused = (self._dragged_robot.robot.robot_id,) if self._dragged_robot is not None else ()
        if not self.controls_panel.paused:
            self.simulation.step(dt, paused_robot_ids=paused)
        if self.simulation.finished and not self._report_written:
            self.simulation.write_report(self._report_file)
            self._report_file.close()
            self._report_written = True
            self.running = False

    def draw(self) -> None:
        self.controls_panel.main_controls.set_status(
            elapsed=self.simulation.elapsed_time,
            seed=self.simulation.random_seed,
            robot_count=len(self.simulation.robots),
            zoom=self.camera.zoom,
            fps=self.clock.get_fps(),
        )
        self._renderer.begin_frame(self.size, self.controls_panel.dt)
        self.controls_panel.draw()
        self._sync_scene_viewport()
        if self.controls_panel.consume_fit_request():
            self._fit_scene()
        self._draw_scene()
        self._renderer.present(self.scene_surface, self._scene_rect)

    def _draw_scene(self) -> None:
        """Render the camera viewport in software; ImGui presents it as a texture."""
        self.world_surface.blit(self.background_surface, (0, 0))
        if self.controls_panel.obstacles_enabled:
            for obstacle in self.obstacles:
                obstacle.draw(self.world_surface, scale=self._render_scale)
        for target in self.targets:
            target.draw(self.world_surface, scale=self._render_scale)
        for view in self.views:
            view.draw(self.world_surface, scale=self._render_scale)
            self._draw_robot_marker(view)

        view_rect = self.camera.get_view_rect()
        visible_rect = view_rect.clip(pygame.Rect((0, 0), self.world_size))
        render_rect = pygame.Rect(
            visible_rect.x * self._render_scale,
            visible_rect.y * self._render_scale,
            visible_rect.width * self._render_scale,
            visible_rect.height * self._render_scale,
        )
        # Scale the visible part to its place in the viewport, keeping margins
        # when the viewport extends beyond the world. Input uses the same rect.
        width, height = self._scene_rect.size
        left = round((visible_rect.left - view_rect.left) * width / view_rect.width)
        top = round((visible_rect.top - view_rect.top) * height / view_rect.height)
        right = round((visible_rect.right - view_rect.left) * width / view_rect.width)
        bottom = round((visible_rect.bottom - view_rect.top) * height / view_rect.height)
        destination = pygame.Rect(left, top, right - left, bottom - top)
        frame = self.world_surface.subsurface(render_rect)
        if frame.get_size() != destination.size:
            frame = pygame.transform.smoothscale(frame, destination.size)
        self.scene_surface.fill(self._background_color)
        self.scene_surface.blit(frame, destination.topleft)

    def run(self) -> None:
        self.running = True
        try:
            while self.running:
                for event in pygame.event.get():
                    self.process_event(event)
                if not self.running:
                    break
                mouse_pos = self._screen_to_world(pygame.mouse.get_pos())
                self.controls_panel.set_mouse_world_position(*mouse_pos)
                dt = self.clock.tick(self.fps) / 1000.0
                self.controls_panel.update(dt)
                self.update(dt)
                self.draw()
        finally:
            self.close()

    def process_event(self, event: pygame.event.Event) -> None:
        """Send input to ImGui first, then route scene gestures outside the panels."""
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.VIDEORESIZE:
            self._resize_window(event.w, event.h)
            return
        if event.type == pygame.WINDOWSIZECHANGED:
            self._resize_window(event.x, event.y)
            return
        self._renderer.process_event(event)
        if event.type == pygame.WINDOWFOCUSLOST:
            self._stop_interaction()
            return
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._stop_interaction()
            return
        if event.type == pygame.KEYDOWN and not self._renderer.wants_keyboard:
            if event.key == pygame.K_SPACE:
                self.controls_panel.main_controls.paused = not self.controls_panel.paused
            elif event.key == pygame.K_f:
                self._fit_scene()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._gui_captures_mouse(event.pos):
                return
            world_pos = self._screen_to_world(event.pos)
            picked = self._pick_selectable(world_pos)
            self.controls_panel.open_object_controls(picked if isinstance(picked, IInspectable) else None)
            if isinstance(picked, RobotView):
                self._start_robot_drag(picked, world_pos)
            elif picked is None:
                self._start_panning(event.pos)
            else:
                self._clear_selection_and_interaction()
            return
        if event.type == pygame.MOUSEMOTION:
            if not self._scene_rect.collidepoint(event.pos):
                return
            if self._dragged_robot is not None:
                world_pos = self._screen_to_world(event.pos)
                self._dragged_robot.x = world_pos[0] + self._drag_offset[0]
                self._dragged_robot.y = world_pos[1] + self._drag_offset[1]
            elif self._panning and self._last_mouse_pos is not None:
                dx = event.pos[0] - self._last_mouse_pos[0]
                dy = event.pos[1] - self._last_mouse_pos[1]
                self.camera.move(-dx / self.camera.zoom, -dy / self.camera.zoom)
            self._last_mouse_pos = event.pos
            return
        if event.type == pygame.MOUSEWHEEL:
            pos = getattr(event, "pos", pygame.mouse.get_pos())
            if self._gui_captures_mouse(pos):
                return
            world_before = self._screen_to_world(pos)
            self.camera.zoom_by(1.1 ** event.y)
            world_after = self._screen_to_world(pos)
            self.camera.move(world_before[0] - world_after[0], world_before[1] - world_after[1])

    def _gui_captures_mouse(self, pos: tuple[int, int]) -> bool:
        return self.controls_panel.is_mouse_over(pos) or self._renderer.wants_mouse

    def _select_inspectable(self, obj: IInspectable | None) -> None:
        self._selected_robot = obj if isinstance(obj, RobotView) else None

    def _sync_scene_viewport(self) -> None:
        rect = self.controls_panel.scene_rect
        if rect != self._scene_rect:
            self._scene_rect = rect
            self.scene_surface = pygame.Surface(rect.size)
            self.camera.set_screen_size(rect.size)

    def _fit_scene(self) -> None:
        fit_zoom = min(self._scene_rect.width / self.world_size[0], self._scene_rect.height / self.world_size[1])
        self.camera.zoom_by(fit_zoom / self.camera.zoom)
        self.camera.move(self.world_size[0] / 2 - self.camera.x, self.world_size[1] / 2 - self.camera.y)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.controls_panel.object_controls.commit_edits()
        self._renderer.close()
        if not self._report_file.closed:
            self._report_file.close()
        pygame.quit()

    def _start_robot_drag(
        self,
        robot: RobotView,
        world_pos: tuple[float, float],
    ) -> None:
        self._selected_robot = robot
        self._dragged_robot = robot
        self._drag_offset = (
            robot.x - world_pos[0],
            robot.y - world_pos[1],
        )
        self._panning = False
        self._last_mouse_pos = None

    def _start_panning(self, mouse_pos: tuple[int, int]) -> None:
        self._selected_robot = None
        self._panning = True
        self._last_mouse_pos = mouse_pos
        self._dragged_robot = None

    def _clear_selection_and_interaction(self) -> None:
        self._selected_robot = None
        self._panning = False
        self._last_mouse_pos = None
        self._dragged_robot = None

    def _stop_interaction(self) -> None:
        self._panning = False
        self._last_mouse_pos = None
        self._dragged_robot = None

    def _screen_to_world(self, pos: tuple[int, int]) -> tuple[float, float]:
        view_rect = self.camera.get_view_rect()
        sx, sy = pos[0] - self._scene_rect.x, pos[1] - self._scene_rect.y
        x_ratio = sx / self._scene_rect.width
        y_ratio = sy / self._scene_rect.height
        wx = view_rect.left + (x_ratio * view_rect.width)
        wy = view_rect.top + (y_ratio * view_rect.height)
        return wx, wy

    def _pick_selectable(self, world_pos: tuple[float, float]) -> ICollidable | None:
        for obj in reversed(self.selectables):
            if obj.contains_point(world_pos):
                return obj
        return None

    def _resize_window(self, width: int, height: int) -> None:
        resized = (max(1, int(width)), max(1, int(height)))
        if resized == self.size:
            return
        self.size = resized
        current_surface = pygame.display.get_surface()
        if current_surface is not None:
            self.screen = current_surface
        self.controls_panel.set_window_size(self.size)
        self._sync_scene_viewport()

    def _build_repeating_background(
        self,
        size: tuple[int, int],
    ) -> pygame.Surface:
        assert self.BG_TEXTURE_PATH.exists()
        texture = pygame.image.load(str(self.BG_TEXTURE_PATH)).convert()
        tile_width, tile_height = texture.get_size()
        assert tile_width > 0
        assert tile_height > 0

        background = pygame.Surface(size).convert()
        for y in range(0, size[1], tile_height):
            for x in range(0, size[0], tile_width):
                background.blit(texture, (x, y))
        return background

    def _draw_robot_marker(self, view: RobotView) -> None:
        if view is not self._selected_robot:
            return
        width = (
            self._robot_marker_drag_width
            if view is self._dragged_robot
            else self._robot_marker_selected_width
        )
        pygame.draw.circle(
            self.world_surface,
            self._robot_marker_color,
            (round(view.x * self._render_scale), round(view.y * self._render_scale)),
            self._robot_marker_radius * self._render_scale,
            width * self._render_scale,
        )
