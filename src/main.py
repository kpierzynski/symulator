import math
import random
from pathlib import Path

from config import config
from factories.obstacle_factory import ObstacleFactory
from factories.robot_drawable_factory import RobotDrawableFactory
from factories.target_factory import TargetFactory
from view.collidable import ICollidable
from view.collision_system import CollisionSystem
from view.robot_view import RobotView
from world import World


class _RobotSpawnCandidate(ICollidable):
    RADIUS = 20.0

    def __init__(self, position: tuple[int, int]) -> None:
        self.x, self.y = position

    def get_polygons(self) -> list[list[tuple[float, float]]]:
        vertices: list[tuple[float, float]] = []
        for i in range(16):
            angle = math.radians(i * (360 / 16))
            x = self.x + math.cos(angle) * self.RADIUS
            y = self.y + math.sin(angle) * self.RADIUS
            vertices.append((x, y))
        return [vertices]


def main() -> None:
    random_seed = random.randrange(0, 2**32)
    random.seed(random_seed)
    world = World(random_seed=random_seed)

    wall_thickness = 10.0
    wall_margin = 10.0
    world_width, world_height = world.world_size[0], world.world_size[1]
    t = wall_thickness
    left = wall_margin
    top = wall_margin
    right = world_width - wall_margin
    bottom = world_height - 2*wall_margin

    world.add_obstacle(
        ObstacleFactory.create(
            points=[(left + t, top), (right - t, top), (right - t, top + t), (left + t, top + t)],
        )
    )
    world.add_obstacle(
        ObstacleFactory.create(
            points=[
                (left + t, bottom - t),
                (right - t, bottom - t),
                (right - t, bottom),
                (left + t, bottom),
            ],
        )
    )
    world.add_obstacle(
        ObstacleFactory.create(
            points=[(left, top), (left + t, top), (left + t, bottom), (left, bottom)],
        )
    )
    world.add_obstacle(
        ObstacleFactory.create(
            points=[
                (right - t, top),
                (right, top),
                (right, bottom),
                (right - t, bottom),
            ],
        )
    )

    target = TargetFactory.create(position=(400.0, 300.0), radius=20.0)
    world.add_target(target)

    obstacle = ObstacleFactory.create(
        points=[(308, 171), (432, 171), (501, 212), (432, 253), (308, 253)],
        picture={
            "path": str(Path(__file__).with_name("assets").joinpath("obsticle.png")),
            "scale": 0.5,
            "rotation": 0.0,
            "translation": (5.0, 0.0)
        },
    )
    world.add_obstacle(obstacle)

    robots_cfg = config.get("robots")
    assert isinstance(robots_cfg, dict)
    robot_count = int(robots_cfg["count"])
    spawn_attempts = int(robots_cfg["spawn_attempts"])
    assert robot_count >= 0
    assert spawn_attempts > 0

    spawn_margin = 80.0
    for _ in range(robot_count):
        view = _create_robot_without_spawn_collision(
            world=world,
            left=left + t + spawn_margin,
            right=right - t - spawn_margin,
            top=top + t + spawn_margin,
            bottom=bottom - t - spawn_margin,
            spawn_attempts=spawn_attempts,
        )
        world.add_robot(view)

    world.run()


def _create_robot_without_spawn_collision(
    *,
    world: World,
    left: float,
    right: float,
    top: float,
    bottom: float,
    spawn_attempts: int,
) -> RobotView:
    for _ in range(spawn_attempts):
        position = (
            int(random.uniform(left, right)),
            int(random.uniform(top, bottom)),
        )
        candidate = _RobotSpawnCandidate(position)
        if _collides_with_world(candidate, world):
            continue

        heading = random.uniform(0.0, 360.0)
        return RobotDrawableFactory.create(position=position, heading=heading)

    assert False, "Could not spawn robot without collision"


def _collides_with_world(candidate: ICollidable, world: World) -> bool:
    for view in world.views:
        if CollisionSystem.is_colliding(candidate, view):
            return True
    for obstacle in world.obstacles:
        if CollisionSystem.is_colliding(candidate, obstacle):
            return True
    for target in world.targets:
        if CollisionSystem.is_colliding(candidate, target):
            return True
    return False


if __name__ == "__main__":
    main()
