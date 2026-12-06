from __future__ import annotations

from core.models import Action, EVector


class LowerModule:
    def __init__(self):
        self._rules: list[tuple[EVector, Action]] = [
            (EVector([0.5, 0.5, 0.5, 0.5, 0.5, 1.0, 0.5, 0.5]), Action.ESCAPE_STUCK),
            (EVector([0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.0, 0.5]), Action.STOP_LOW_BATTERY),
            (EVector([1.0, 0.33, 0.5, 0.5, 0.5, 0.0, 0.5, 0.5]), Action.APPROACH_TARGET),
            (EVector([0.5, 0.5, 1.0, 1.0, 0.5, 0.0, 0.5, 0.5]), Action.GROUPING),
            (EVector([0.0, 0.5, 0.0, 0.5, 0.5, 0.0, 0.5, 0.5]), Action.RANDOM_WALK),
        ]

        assert len(self._rules)

    def decide(self, vector: EVector) -> Action:
        _, first_action = self._rules[0]
        best_action = first_action

        best_distance = float("inf")
        for candidate_vector, candidate_action in self._rules:
            distance = self._squared_euclidean_distance(vector, candidate_vector)
            if distance < best_distance:
                best_distance = distance
                best_action = candidate_action

        return best_action

    @staticmethod
    def _squared_euclidean_distance(a: EVector, b: EVector) -> float:
        assert len(a) == len(b)
        return sum((x - y) ** 2 for x, y in zip(a, b))
