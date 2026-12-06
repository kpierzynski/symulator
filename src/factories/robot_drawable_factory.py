from factories.robot_factory import RobotFactory
from view.robot_view import RobotView


class RobotDrawableFactory:
    @classmethod
    def create(cls, *, position: tuple[int, int] = (0, 0), heading: float = 0.0) -> RobotView:
        robot = RobotFactory.create(position=position, heading=heading)
        return RobotView(robot)
