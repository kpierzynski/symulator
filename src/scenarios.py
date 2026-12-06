"""Build the default experiment without constructing any views or opening a window."""

import random

from config import config
from core.robot_state import RobotState
from core.scene_objects import Obstacle, Target
from factories.robot_factory import RobotFactory
from simulation import Simulation


def create_default_simulation(random_seed: int) -> Simulation:
    random.seed(random_seed)
    world_cfg = config.get("world")
    empathy_enabled = config.get("empathy_enabled")
    if empathy_enabled is None:
        empathy_enabled = True
    if not isinstance(empathy_enabled, bool):
        raise ValueError("empathy_enabled must be true or false")
    simulation = Simulation(
        (int(world_cfg["width"]), int(world_cfg["height"])),
        random_seed,
        empathy_enabled=empathy_enabled,
    )

    wall_thickness = 10.0
    wall_margin = 10.0
    world_width, world_height = simulation.world_size
    t = wall_thickness
    left, top = wall_margin, wall_margin
    right, bottom = world_width - wall_margin, world_height - 2 * wall_margin
    walls = [
        [(left + t, top), (right - t, top), (right - t, top + t), (left + t, top + t)],
        [(left + t, bottom - t), (right - t, bottom - t), (right - t, bottom), (left + t, bottom)],
        [(left, top), (left + t, top), (left + t, bottom), (left, bottom)],
        [(right - t, top), (right, top), (right, bottom), (right - t, bottom)],
    ]
    for points in walls:
        simulation.add_obstacle(Obstacle(len(simulation.obstacles) + 1, points))

    for x, y, width, height in [
        (135.0, 45.0, 27.0, 194.0),
        (300.0, 270.0, 35.0, 230.0),
        (335.0, 230.0, 265.0, 40.0),
        (335.0 + 265 - 32, 175.0, 32.0, 55.0),
        (567.0, 451.0, 330.0, 33.0),
        (803.0, 632.0, 28.0, 92.0),
    ]:
        _add_rect_obstacle(simulation, x, y, width, height)

    simulation.add_target(Target(1, 400.0, 300.0, 20.0))

    robots_cfg = config.get("robots")
    robot_count, spawn_attempts = int(robots_cfg["count"]), int(robots_cfg["spawn_attempts"])
    if robot_count < 0 or spawn_attempts <= 0:
        raise ValueError("Robot count must be nonnegative and spawn attempts positive")
    spawn_margin = 80.0
    for robot_id in range(robot_count):
        for _ in range(spawn_attempts):
            position = (
                int(random.uniform(left + t + spawn_margin, right - t - spawn_margin)),
                int(random.uniform(top + t + spawn_margin, bottom - t - spawn_margin)),
            )
            candidate = RobotState(x=position[0], y=position[1])
            if simulation.collides(candidate):
                continue
            heading = random.uniform(0.0, 360.0)
            simulation.add_robot(RobotFactory.create(position=position, heading=heading, robot_id=robot_id))
            break
        else:
            raise RuntimeError("Could not spawn robot without collision")
    return simulation


def _add_rect_obstacle(simulation: Simulation, x: float, y: float, width: float, height: float) -> None:
    simulation.add_obstacle(Obstacle(
        len(simulation.obstacles) + 1,
        [(x, y), (x + width, y), (x + width, y + height), (x, y + height)],
    ))
