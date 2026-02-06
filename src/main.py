from factories.robot_factory import RobotFactory
from time import sleep, time

print("start")

robot1 = RobotFactory.create()
robot2 = RobotFactory.create()

last_time = time()

while True:
    dt = time() - last_time
    robot1.update(dt)
    robot2.update(dt)

    last_time = time()

    sleep(1)
