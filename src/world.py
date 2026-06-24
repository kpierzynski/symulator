from pathlib import Path
import math

import pygame
from config import config

from sensors.bumper_sensor import BumperSensor
from view.camera import Camera
from view.collidable import ICollidable
from view.collision_system import CollisionSystem
from view.inspectable import IInspectable
from view.obstacle_view import ObstacleView
from view.robot_view import RobotView
from view.target_view import TargetView
from view.world_controls_panel import WorldControlsPanel


class World:
    BG_TEXTURE_PATH = Path(__file__).resolve().parent / "assets" / "bg.png"
    ALL_ROBOTS_STILL_DURATION_S = 5.0

    def __init__(self, random_seed: int | None = None):
        cfg = config

        window_cfg = cfg.get("window")
        width = int(window_cfg.get("width"))
        height = int(window_cfg.get("height"))

        self.size = (width, height)
        self.fps = int(cfg.get("fps"))

        world_cfg = cfg.get("world")
        world_width = int(world_cfg.get("width"))
        world_height = int(world_cfg.get("height"))
        self.world_size = (world_width, world_height)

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
        self.screen = pygame.display.set_mode(self.size, pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.world_surface = pygame.Surface(self.world_size)
        self.background_surface = self._build_repeating_background(self.world_size)
        self.controls_panel = WorldControlsPanel(self.size)

        self.views: list[RobotView] = []
        self.selectables: list[ICollidable] = []
        self.obstacles: list[ObstacleView] = []
        self.targets: list[TargetView] = []
        self.running = False
        self.camera = Camera(self.world_size, self.size)
        self._panning = False
        self._last_mouse_pos: tuple[int, int] | None = None
        self._dragged_robot: RobotView | None = None
        self._selected_robot: RobotView | None = None
        self._drag_offset: tuple[float, float] = (0.0, 0.0)
        self._elapsed_time = 0.0
        self._all_robots_still_time = 0.0
        self._all_robots_still_reported = False
        self._random_seed = random_seed

        self._report_file = open(f"report_{random_seed}.txt", "w")

    def add_robot(self, view: RobotView) -> None:
        self.views.append(view)
        self.selectables.append(view)

    def add_obstacle(self, obstacle: ObstacleView) -> None:
        self.obstacles.append(obstacle)
        self.selectables.append(obstacle)

    def add_target(self, target: TargetView) -> None:
        self.targets.append(target)
        self.selectables.append(target)

    def update(self, dt: float) -> None:
        self._elapsed_time += dt
        all_robots_still = bool(self.views) and self._dragged_robot is None

        for view in self.views:
            if view is self._dragged_robot:
                continue
            prev_pose = (view.x, view.y, view.heading)
            view.update_draw(dt, self)
            if self._collides_with_any(view):
                view.x, view.y, view.heading = prev_pose
            if self._pose_changed(prev_pose, (view.x, view.y, view.heading)):
                all_robots_still = False

        self._update_bumper_sensors(dt)
        self._update_all_robots_still_timer(dt, all_robots_still)

    @staticmethod
    def _pose_changed(
        previous: tuple[float, float, float],
        current: tuple[float, float, float],
    ) -> bool:
        return any(abs(before - after) > 0.000001 for before, after in zip(previous, current))

    def _update_all_robots_still_timer(self, dt: float, all_robots_still: bool) -> None:
        if self._all_robots_still_reported:
            return

        if all_robots_still:
            self._all_robots_still_time += dt
        else:
            self._all_robots_still_time = 0.0

        if self._all_robots_still_time >= self.ALL_ROBOTS_STILL_DURATION_S:
            stopped_after = self._elapsed_time - self._all_robots_still_time

            self._report_file .write(f"# Experiment report\n")
            self._report_file .write(f"## Experiment #{self._random_seed}\n")
            self._report_file .write(f"## Time: {stopped_after:.2f}s\n")

            self._print_robot_stats_table()
            self._all_robots_still_reported = True
            self.running = False

    def _print_robot_stats_table(self) -> None:
        rows: list[tuple[int, int, int, int, int, float]] = []
        for view in self.views:
            ego = int(view.robot.stats.get("ego", 0))
            emp = int(view.robot.stats.get("emp", 0))
            distance = self._distance_to_closest_target(view)
            rows.append((view.robot.robot_id, ego, emp, ego + emp, abs(ego - emp), distance))

        total_ego = sum(row[1] for row in rows)
        total_emp = sum(row[2] for row in rows)
        total_sum = sum(row[3] for row in rows)
        total_diff = sum(row[4] for row in rows)
        total_distance = sum(row[5] for row in rows)

        with self._report_file as f:
            f.write("\n## Decision stats\n")
            f.write("| id | ego | emp | sum | diff | target_distance |\n")
            f.write("| --- | ---: | ---: | ---: | ---: | ---: |\n")
            for row in rows:
                f.write(
                    f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | "
                    f"{row[4]} | {row[5]:.2f} |\n"
                )
            f.write(
                f"| total | {total_ego} | {total_emp} | {total_sum} | "
                f"{total_diff} | {total_distance:.2f} |\n"
            )

    def _distance_to_closest_target(self, view: RobotView) -> float:
        if not self.targets:
            return 0.0
        return min(math.hypot(view.x - target.x, view.y - target.y) for target in self.targets)

    def _update_bumper_sensors(self, dt: float) -> None:
        for view in self.views:
            for sensor in view.robot.sensors:
                if isinstance(sensor, BumperSensor):
                    sensor.update(dt, self, view.robot)

    def draw(self) -> None:
        self.world_surface.blit(self.background_surface, (0, 0))
        if self.controls_panel.obstacles_enabled:
            for obstacle in self.obstacles:
                obstacle.draw(self.world_surface)
        for target in self.targets:
            target.draw(self.world_surface)
        for view in self.views:
            view.draw(self.world_surface)
            self._draw_robot_marker(view)

        view_rect = self.camera.get_view_rect()
        view_rect.clamp_ip(self.world_surface.get_rect())
        frame = self.world_surface.subsurface(view_rect)
        if self.camera.zoom != 1.0:
            frame = pygame.transform.smoothscale(frame, self.size)
        self.screen.blit(frame, (0, 0))
        self.controls_panel.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        self.running = True
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    continue
                if event.type == pygame.VIDEORESIZE:
                    self._resize_window(event.w, event.h)
                    continue
                if event.type == pygame.WINDOWSIZECHANGED:
                    self._resize_window(event.x, event.y)
                    continue

                self.controls_panel.process_event(event)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.controls_panel.is_mouse_over(event.pos):
                        continue

                    world_pos = self._screen_to_world(event.pos)
                    picked = self._pick_selectable(world_pos)
                    inspectable: IInspectable | None = None
                    if isinstance(picked, IInspectable):
                        inspectable = picked
                    self.controls_panel.open_object_controls(inspectable, event.pos)

                    if isinstance(picked, RobotView):
                        self._start_robot_drag(picked, world_pos)
                        continue

                    if picked is None:
                        self._start_panning(event.pos)
                        continue

                    self._clear_selection_and_interaction()
                    continue

                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self._stop_interaction()
                    continue

                if event.type == pygame.MOUSEMOTION and self._dragged_robot is not None:
                    world_pos = self._screen_to_world(event.pos)
                    self._dragged_robot.x = world_pos[0] + self._drag_offset[0]
                    self._dragged_robot.y = world_pos[1] + self._drag_offset[1]
                    continue

                if event.type == pygame.MOUSEMOTION and self._panning and self._last_mouse_pos is not None:
                    dx = event.pos[0] - self._last_mouse_pos[0]
                    dy = event.pos[1] - self._last_mouse_pos[1]
                    self.camera.move(-dx / self.camera.zoom, -dy / self.camera.zoom)
                    self._last_mouse_pos = event.pos
                    continue

                if event.type == pygame.MOUSEWHEEL:
                    zoom_factor = 1.0
                    if event.y > 0:
                        zoom_factor = 1.1
                    elif event.y < 0:
                        zoom_factor = 1 / 1.1

                    if zoom_factor != 1.0:
                        mouse_pos = pygame.mouse.get_pos()
                        world_before = self._screen_to_world(mouse_pos)
                        self.camera.zoom_by(zoom_factor)
                        world_after = self._screen_to_world(mouse_pos)
                        self.camera.move(
                            world_before[0] - world_after[0],
                            world_before[1] - world_after[1],
                        )

            mouse_world_pos = self._screen_to_world(pygame.mouse.get_pos())
            self.controls_panel.set_mouse_world_position(mouse_world_pos[0], mouse_world_pos[1])
            dt = self.clock.tick(self.fps) / 1000.0
            self.update(dt)
            self.controls_panel.update(dt)
            self.draw()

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

    def _collides_with_any(self, view: RobotView) -> bool:
        for other in self.views:
            if other is view:
                continue
            if CollisionSystem.is_colliding(view, other):
                return True
        for target in self.targets:
            if CollisionSystem.is_colliding(view, target):
                return True
        if self.controls_panel.obstacles_enabled:
            for obstacle in self.obstacles:
                if CollisionSystem.is_colliding(view, obstacle):
                    return True
        return False

    def _screen_to_world(self, pos: tuple[int, int]) -> tuple[float, float]:
        view_rect = self.camera.get_view_rect()
        view_rect.clamp_ip(self.world_surface.get_rect())
        sx, sy = pos
        x_ratio = sx / self.size[0]
        y_ratio = sy / self.size[1]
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
        self.camera.set_screen_size(self.size)
        self.controls_panel.set_window_size(self.size)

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
            (int(view.x), int(view.y)),
            self._robot_marker_radius,
            width,
        )
