from factories.robot_factory import RobotFactory
from time import sleep

print("start")

robot1 = RobotFactory.create()
robot2 = RobotFactory.create()

while True:
    robot1.update()
    robot2.update()

    sleep(1)