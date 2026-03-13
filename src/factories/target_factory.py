from view.target_view import TargetView


class TargetFactory:
    _next_id = 1

    @classmethod
    def create(
        cls,
        position: tuple[float, float],
        radius: float = 20.0,
        picture: dict[str, str | float] | None = None,
    ) -> TargetView:
        target_id = cls._next_id
        cls._next_id += 1
        return TargetView(
            target_id=target_id,
            position=position,
            radius=radius,
            picture=picture,
        )
