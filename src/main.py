from pathlib import Path

from factories.obstacle_factory import ObstacleFactory
from factories.robot_drawable_factory import RobotDrawableFactory
from world import World


def main() -> None:
    config_path = Path(__file__).with_name("config.yaml")
    world = World(str(config_path))

    view1 = RobotDrawableFactory.create(position=(200, 300), heading=90.0)
    view2 = RobotDrawableFactory.create(position=(200, 600), heading=-90.0)

    world.add_robot(view1)
    world.add_robot(view2)

    obstacle = ObstacleFactory.create(
        points=[(308, 171), (432, 171), (501, 212), (432, 253), (308, 253)],
        picture={
            "path": str(Path(__file__).with_name("assets").joinpath("obsticle.png")),
            "scale": 0.5,
            "rotation": 0.0,
        },
    )
    world.add_obstacle(obstacle)

    world.run()


if __name__ == "__main__":
    main()
