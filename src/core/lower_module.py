from __future__ import annotations

from collections.abc import Callable

from core.models import EVector


class LowerModule:
    def __init__(self, robot):
        self.robot = robot
        self._rules: list[tuple[EVector, Callable]] = [
            (EVector([0.5, 0.5, 0.5, 0.5, 0.5, 1.0, 0.5, 0.5]), self.robot.action_escape_stuck),
            (EVector([0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.0, 0.5]), self.robot.action_stop_low_battery),
            (EVector([1.0, 0.33, 0.5, 0.5, 0.5, 0.0, 0.5, 0.5]), self.robot.action_approach_target),
            (EVector([0.5, 0.5, 1.0, 1.0, 0.5, 0.0, 0.5, 0.5]), self.robot.action_grouping),
            (EVector([0.0, 0.5, 0.0, 0.5, 0.5, 0.0, 0.5, 0.5]), self.robot.action_random_walk),
        ]

        assert len(self._rules)

    def decide(self, vector: EVector) -> Callable:
        first_vector, first_action = self._rules[0]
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
