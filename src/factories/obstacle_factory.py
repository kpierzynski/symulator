from view.obstacle_view import ObstacleView


class ObstacleFactory:
    @classmethod
    def create(cls, points: list[tuple[float, float]]) -> ObstacleView:
        return ObstacleView(points)
