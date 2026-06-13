import random
from pathlib import Path

from config import config
from factories.obstacle_factory import ObstacleFactory
from factories.robot_drawable_factory import RobotDrawableFactory
from factories.target_factory import TargetFactory
from world import World


def main() -> None:
    world = World()

    wall_thickness = 40.0
    wall_margin = 40.0
    world_width, world_height = world.world_size[0], world.world_size[1]//2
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

    robots_cfg = config.get("robots")
    assert isinstance(robots_cfg, dict)
    robot_count = int(robots_cfg["count"])
    assert robot_count >= 0

    spawn_margin = 80.0
    for _ in range(robot_count):
        x = random.uniform(left + t + spawn_margin, right - t - spawn_margin)
        y = random.uniform(top + t + spawn_margin, bottom - t - spawn_margin)
        heading = random.uniform(0.0, 360.0)
        view = RobotDrawableFactory.create(position=(int(x), int(y)), heading=heading)
        world.add_robot(view)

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

    world.run()


if __name__ == "__main__":
    main()
