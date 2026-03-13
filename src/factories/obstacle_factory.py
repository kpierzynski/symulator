from view.obstacle_view import ObstacleView


class ObstacleFactory:
    _next_id = 1

    @classmethod
    def create(
        cls,
        points: list[tuple[float, float]],
        picture: dict[str, str | float] | None = None,
    ) -> ObstacleView:
        obstacle_id = cls._next_id
        cls._next_id += 1
        return ObstacleView(obstacle_id=obstacle_id, points=points, picture=picture)
