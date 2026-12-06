"""Simulation stepping and experiment results, without a display or GUI."""

from collections.abc import Collection
import math
from typing import TextIO, TYPE_CHECKING

from core.collidable import ICollidable
from core.collision_system import CollisionSystem
from core.scene_objects import Obstacle, Target
from sensors.bumper_sensor import BumperSensor

if TYPE_CHECKING:
    from core.robot import Robot


class Simulation:
    ALL_ROBOTS_STILL_DURATION_S = 5.0

    def __init__(
        self,
        world_size: tuple[int, int] = (1000, 760),
        random_seed: int | None = None,
        *,
        empathy_enabled: bool = True,
    ):
        self.world_size = world_size
        self.random_seed = random_seed
        self.robots: list[Robot] = []
        self.obstacles: list[Obstacle] = []
        self.targets: list[Target] = []
        self.obstacles_enabled = True
        self._empathy_enabled = empathy_enabled
        self.elapsed_time = 0.0
        self.all_robots_still_time = 0.0
        self.finished = False
        self.stopped_after: float | None = None

    @property
    def empathy_enabled(self) -> bool:
        return self._empathy_enabled

    @empathy_enabled.setter
    def empathy_enabled(self, enabled: bool) -> None:
        self._empathy_enabled = enabled
        for robot in self.robots:
            robot.policy.empathy_enabled = enabled

    def add_robot(self, robot: "Robot") -> None:
        if any(other.robot_id == robot.robot_id for other in self.robots):
            raise ValueError(f"Duplicate robot id: {robot.robot_id}")
        self.robots.append(robot)
        robot.policy.empathy_enabled = self.empathy_enabled

    def add_obstacle(self, obstacle: Obstacle) -> None:
        self.obstacles.append(obstacle)

    def add_target(self, target: Target) -> None:
        self.targets.append(target)

    def step(self, dt: float, *, paused_robot_ids: Collection[int] = ()) -> None:
        """Advance in the original sequential order, preserving sensor timing."""
        self.elapsed_time += dt
        all_robots_still = bool(self.robots) and not paused_robot_ids
        for robot in self.robots:
            if robot.robot_id in paused_robot_ids:
                continue
            previous = robot.state.pose
            robot.update(dt, self)
            robot.state.integrate(robot.get_motor_input("left_motor"), robot.get_motor_input("right_motor"), dt)
            if self._collides_with_any(robot):
                robot.state.pose = previous
            if any(abs(before - after) > 0.000001 for before, after in zip(previous, robot.state.pose)):
                all_robots_still = False

        # The second bumper pass observes poses after all collision rollbacks.
        for robot in self.robots:
            for sensor in robot.sensors:
                if isinstance(sensor, BumperSensor):
                    sensor.update(dt, self, robot)

        if not self.finished:
            self.all_robots_still_time = self.all_robots_still_time + dt if all_robots_still else 0.0
            if self.all_robots_still_time >= self.ALL_ROBOTS_STILL_DURATION_S:
                self.stopped_after = self.elapsed_time - self.all_robots_still_time
                self.finished = True

    def collides(self, candidate: ICollidable) -> bool:
        """Check a spawn candidate against all existing scene objects."""
        objects = [robot.state for robot in self.robots] + self.obstacles + self.targets
        return any(CollisionSystem.is_colliding(candidate, other) for other in objects)

    def _collides_with_any(self, robot: "Robot") -> bool:
        for other in self.robots:
            if other is not robot and CollisionSystem.is_colliding(robot.state, other.state):
                return True
        if any(CollisionSystem.is_colliding(robot.state, target) for target in self.targets):
            return True
        return self.obstacles_enabled and any(
            CollisionSystem.is_colliding(robot.state, obstacle) for obstacle in self.obstacles
        )

    def decision_stats(self) -> list[tuple[int, int, int, int, int, float]]:
        rows = []
        for robot in self.robots:
            ego, emp = int(robot.stats.get("ego", 0)), int(robot.stats.get("emp", 0))
            distance = min(
                (math.hypot(robot.state.x - target.x, robot.state.y - target.y) for target in self.targets),
                default=0.0,
            )
            rows.append((robot.robot_id, ego, emp, ego + emp, abs(ego - emp), distance))
        return rows

    def write_report(self, handle: TextIO) -> None:
        """Serialize results to a caller-owned stream; stepping never writes files."""
        handle.write("# Experiment report\n")
        handle.write(f"## Experiment #{self.random_seed}\n")
        duration = self.stopped_after if self.stopped_after is not None else self.elapsed_time
        handle.write(f"## Time: {duration:.2f}s\n")
        handle.write("\n## Decision stats\n")
        handle.write("| id | ego | emp | sum | diff | target_distance |\n")
        handle.write("| --- | ---: | ---: | ---: | ---: | ---: |\n")
        rows = self.decision_stats()
        for row in rows:
            handle.write(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]:.2f} |\n")
        totals = [sum(row[index] for row in rows) for index in range(1, 6)]
        handle.write(f"| total | {totals[0]} | {totals[1]} | {totals[2]} | {totals[3]} | {totals[4]:.2f} |\n")
