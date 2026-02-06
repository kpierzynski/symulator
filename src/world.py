import pygame
import yaml

from view.robot_view import RobotView


class World:
    def __init__(self, config_path: str):
        config = self._load_config(config_path)

        window_cfg = config.get("window")
        width = int(window_cfg.get("width"))
        height = int(window_cfg.get("height"))

        self.size = (width, height)
        self.fps = int(config.get("fps", 60))

        background_cfg = config.get("background", {})
        color = background_cfg.get("color", [0, 0, 0])
        self.background_color = (int(color[0]), int(color[1]), int(color[2]))

        pygame.init()
        self.screen = pygame.display.set_mode(self.size)
        self.clock = pygame.time.Clock()

        self.views: list[RobotView] = []
        self.running = False

    def add_robot(self, view: RobotView) -> None:
        self.views.append(view)

    def update(self, dt: float) -> None:
        self._handle_input()
        for view in self.views:
            view.update_draw(dt)

    def draw(self) -> None:
        self.screen.fill(self.background_color)
        for view in self.views:
            view.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        self.running = True
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            dt = self.clock.tick(self.fps) / 1000.0
            self.update(dt)
            self.draw()

        pygame.quit()

    def _handle_input(self) -> None:
        keys = pygame.key.get_pressed()
        forward = 0.0
        turn = 0.0

        if keys[pygame.K_w]:
            forward += 1.0
        if keys[pygame.K_s]:
            forward -= 1.0
        if keys[pygame.K_a]:
            turn -= 1.0
        if keys[pygame.K_d]:
            turn += 1.0

        turn_scale = 0.5
        left = forward - (turn * turn_scale)
        right = forward + (turn * turn_scale)

        left = max(-1.0, min(1.0, left))
        right = max(-1.0, min(1.0, right))

        for view in self.views:
            for actuator in view.robot.actuators:
                if actuator.name == "left_motor":
                    actuator.set_input(left)
                elif actuator.name == "right_motor":
                    actuator.set_input(right)

    @staticmethod
    def _load_config(config_path: str) -> dict[str, str | float | dict | list]:
        with open(config_path, "r", encoding="utf-8") as handle:
            config = yaml.safe_load(handle) or {}
        return config
