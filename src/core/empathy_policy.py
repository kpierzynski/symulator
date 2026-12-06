"""Decision making and learning, independent of sensors, physics and graphics."""

from collections.abc import Sequence
from typing import Literal

from core.lower_module import LowerModule
from core.models import Action, Decision, EVector, Goal, NeighbourObservation
from core.utils import fuzzy_similarity


class EmpathyPolicy:
    def __init__(
        self,
        *,
        similarity_threshold: float = 0.55,
        state_change_limit: float = 0.2,
        novelty_threshold: float = 0.8,
        empathy_enabled: bool = True,
    ):
        self.empathy_enabled = empathy_enabled
        self._similarity_threshold = similarity_threshold
        self._state_change_limit = state_change_limit
        self._novelty_threshold = novelty_threshold
        self.vector = EVector([0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0])
        self.stats = {"emp": 0, "ego": 0}
        self.goals = [
            Goal("approach_target", EVector([1, 0.33, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]), Action.APPROACH_TARGET, 1.0),
            Goal("grouping", EVector([0.5, 0.5, 1, 1, 0.5, 0.5, 0.5, 0.5]), Action.GROUPING, 1.0),
            Goal("disperse", EVector([0, 1, 1, 0, 0, 1, 0.5, 0.5]), Action.ESCAPE_STUCK, 1.0),
            Goal("random_walk", EVector([0.0, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]), Action.RANDOM_WALK, 1.0),
            Goal("escape_stuck", EVector([0, 1, 0.5, 0, 0.5, 1, 0.5, 0.5]), Action.ESCAPE_STUCK, 1.0),
            Goal("stop_low_battery", EVector([0, 1, 0.5, 0.5, 0.5, 0.5, 0, 0.5]), Action.STOP_LOW_BATTERY, 1.0),
        ]
        self.experience: list[Goal] = []
        self.lower_module = LowerModule()
        self._active_goal: Goal | None = None

    def step(
        self,
        own_state: EVector,
        neighbour_observations: Sequence[NeighbourObservation] = (),
        dt: float = 0.0,
    ) -> Decision:
        """Consume observations and return an action; actuator execution is external.

        Learning remains per step, as in the original algorithm. ``dt`` is part
        of the common controller interface and does not change those rules.
        """
        # step 0) snapshot the previous internal state
        previous_vector = self._step0_snapshot_vector()

        # step 1) accept the internal state assessed from sensor measurements
        current_vector = self._step1_assess_internal_state(own_state)
        kind: Literal["emp", "ego"] | None = None
        selected_neighbour = None

        # step 2) check for a significant change in internal state
        if self._step2_has_significant_change(previous_vector, current_vector):
            # step 3) decide, considering neighbours first
            kind, selected_neighbour = self._step3_decide(neighbour_observations)

        # step 4) learn after choosing with the existing knowledge
        self._step4_learn()

        return Decision(
            action=self._active_goal.action if self._active_goal else None,
            goal_name=self._active_goal.name if self._active_goal else None,
            kind=kind,
            neighbour_id=selected_neighbour.robot_id if selected_neighbour else None,
            neighbour_horizontal_position=selected_neighbour.horizontal_position if selected_neighbour else None,
        )

    def _step0_snapshot_vector(self) -> EVector:
        return EVector(list(self.vector))

    def _step1_assess_internal_state(self, own_state: EVector) -> EVector:
        """Robot supplies the sensor-derived assessment; the policy owns its copy."""
        self.vector = EVector(list(own_state))
        return self.vector

    def _step2_has_significant_change(self, previous: EVector, current: EVector) -> bool:
        return any(
            abs(before - after) > self._state_change_limit
            for before, after in zip(previous, current)
        )

    def _step3_decide(
        self, neighbours: Sequence[NeighbourObservation],
    ) -> tuple[Literal["emp", "ego"], NeighbourObservation | None]:
        # step 3.1) try a decision using a neighbour's projected state
        if self.empathy_enabled:
            selected_neighbour = self._step3_1_try_neighbors(neighbours)
            if selected_neighbour is not None:
                self.stats["emp"] += 1
                return "emp", selected_neighbour

        # step 3.2) decide using the robot's own state
        self._step3_2_decide_without_neighbors()
        self.stats["ego"] += 1
        return "ego", None

    def _step3_1_try_neighbors(self, neighbours: Sequence[NeighbourObservation]) -> NeighbourObservation | None:
        own_goal, _ = self._best_knowledge_match(self.vector)
        if own_goal is None:
            return None
        best_goal = None
        best_neighbour = None
        best_reward = float("-inf")
        for neighbour in neighbours:
            projected = EVector(list(self.vector))
            neighbour_vector = EVector(list(neighbour.vector))
            projected.is_stuck = neighbour_vector.is_stuck
            projected.battery = neighbour_vector.battery
            projected.certainty = neighbour_vector.certainty
            goal, _ = self._best_knowledge_match(projected)
            if goal is not None and own_goal.reward <= goal.reward and goal.reward > best_reward:
                best_goal, best_neighbour, best_reward = goal, neighbour, goal.reward
        if best_goal is not None:
            self._active_goal = best_goal
        return best_neighbour

    def _step3_2_decide_without_neighbors(self) -> None:
        goal, similarity = self._best_knowledge_match(self.vector)
        if goal is not None and similarity > self._similarity_threshold:
            self._active_goal = goal

    def _best_knowledge_match(self, vector: EVector) -> tuple[Goal | None, float]:
        best_goal = None
        best_similarity = -1.0
        for goal in self.knowledge:
            similarity = fuzzy_similarity(tuple(vector), tuple(goal.vector))
            if similarity > best_similarity:
                best_goal, best_similarity = goal, similarity
        return best_goal, best_similarity

    def _step4_learn(self) -> None:
        for goal in self.knowledge:
            if list(goal.vector) == list(self.vector):
                goal.reward = min(1.0, goal.reward + 0.1)
                return
        _, similarity = self._best_knowledge_match(self.vector)
        if similarity > self._novelty_threshold:
            return
        self.experience.append(Goal(
            name=f"experience_{len(self.experience) + 1}",
            vector=EVector(list(self.vector)),
            action=self.lower_module.decide(self.vector),
            reward=0.55,
        ))

    @property
    def knowledge(self) -> list[Goal]:
        return [*self.goals, *self.experience]
