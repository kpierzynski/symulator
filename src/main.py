from pathlib import Path

from factories.obstacle_factory import ObstacleFactory
from factories.robot_drawable_factory import RobotDrawableFactory
from factories.target_factory import TargetFactory
from world import World


def main() -> None:
    config_path = Path(__file__).with_name("config.yaml")
    world = World(str(config_path))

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

    view1 = RobotDrawableFactory.create(position=(200, 300), heading=90.0)
    view2 = RobotDrawableFactory.create(position=(200, 600), heading=-90.0)

    world.add_robot(view1)
    world.add_robot(view2)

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
