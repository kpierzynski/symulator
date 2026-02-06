from factories.robot_factory import RobotFactory
from view.robot_view import RobotView


class RobotDrawableFactory:
    @classmethod
    def create(cls) -> RobotView:
        robot = RobotFactory.create()
        return RobotView(robot)
