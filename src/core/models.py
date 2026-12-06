import math
from abc import ABC
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Float(ABC):
    nbits: int = 0

    def __init__(self, value: float):
        obj = self.from_float(value)
        self.bits = obj.bits
        self.max_int = obj.max_int

    @classmethod
    def from_float(cls, value: float):
        assert 0 <= value <= 1
        max_int = (1 << cls.nbits) - 1
        bits = round(value * max_int)
        obj = cls.__new__(cls)
        obj.bits = bits
        obj.max_int = max_int
        return obj

    def to_float(self) -> float:
        return self.bits / self.max_int

    def __repr__(self):
        return f"{self.__class__.__name__}({self.to_float()})"


class Float3(Float):
    nbits = 3


class Float2(Float):
    nbits = 2


class EVector(list[float]):
    SIZE = 8
    _BOOL_INDEXES = {0, 2, 3, 5, 6}
    _FLOAT2_INDEXES = {1, 7}
    _FLOAT3_INDEXES = {4}

    def __init__(self, values: list[float] | None = None):
        if values is None:
            values = [0.0] * self.SIZE
        assert len(values) == self.SIZE
        super().__init__(float(v) for v in values)

    @classmethod
    def bits_required(cls) -> int:
        return 12

    @classmethod
    def trits_required(cls) -> float:
        return math.log(2 ** cls.bits_required(), 3)

    def encode(self) -> int:
        assert len(self) == self.SIZE
        encoded = 0
        shift = 0

        for index, value in enumerate(self):
            if index in self._BOOL_INDEXES:
                raw = 1 if bool(value) else 0
                nbits = 1
            elif index in self._FLOAT2_INDEXES:
                raw = Float2(value).bits
                nbits = Float2.nbits
            elif index in self._FLOAT3_INDEXES:
                raw = Float3(value).bits
                nbits = Float3.nbits
            else:
                assert False

            encoded |= raw << shift
            shift += nbits

        return encoded

    def decode(self, encoded: int) -> None:
        assert len(self) == self.SIZE
        assert encoded >= 0
        assert encoded < (1 << self.bits_required())

        shift = 0
        for index in range(self.SIZE):
            if index in self._BOOL_INDEXES:
                raw = (encoded >> shift) & 0b1
                self[index] = float(raw)
                shift += 1
            elif index in self._FLOAT2_INDEXES:
                raw = (encoded >> shift) & 0b11
                self[index] = raw / ((1 << Float2.nbits) - 1)
                shift += Float2.nbits
            elif index in self._FLOAT3_INDEXES:
                raw = (encoded >> shift) & 0b111
                self[index] = raw / ((1 << Float3.nbits) - 1)
                shift += Float3.nbits
            else:
                assert False

    @property
    def target_visible(self) -> float:
        return self[0]

    @target_visible.setter
    def target_visible(self, value: float) -> None:
        self[0] = float(value)

    @property
    def target_distance(self) -> float:
        return self[1]

    @target_distance.setter
    def target_distance(self, value: float) -> None:
        self[1] = float(value)

    @property
    def neighbour_visible(self) -> float:
        return self[2]

    @neighbour_visible.setter
    def neighbour_visible(self, value: float) -> None:
        self[2] = float(value)

    @property
    def neighbour_visible_target(self) -> float:
        return self[3]

    @neighbour_visible_target.setter
    def neighbour_visible_target(self, value: float) -> None:
        self[3] = float(value)

    @property
    def neighbour_distance(self) -> float:
        return self[4]

    @neighbour_distance.setter
    def neighbour_distance(self, value: float) -> None:
        self[4] = float(value)

    @property
    def is_stuck(self) -> float:
        return self[5]

    @is_stuck.setter
    def is_stuck(self, value: float) -> None:
        self[5] = float(value)

    @property
    def battery(self) -> float:
        return self[6]

    @battery.setter
    def battery(self, value: float) -> None:
        self[6] = float(value)

    @property
    def certainty(self) -> float:
        return self[7]

    @certainty.setter
    def certainty(self, value: float) -> None:
        self[7] = float(value)


class Action(StrEnum):
    APPROACH_TARGET = "action_approach_target"
    GROUPING = "action_grouping"
    ESCAPE_STUCK = "action_escape_stuck"
    RANDOM_WALK = "action_random_walk"
    STOP_LOW_BATTERY = "action_stop_low_battery"


@dataclass
class Goal:
    name: str
    vector: EVector
    action: Action
    reward: float


@dataclass(frozen=True)
class NeighbourObservation:
    robot_id: int
    vector: tuple[float, ...]
    horizontal_position: float


@dataclass(frozen=True)
class Decision:
    """Active action plus metadata about the decision attempted in this step."""

    action: Action | None = None
    goal_name: str | None = None
    kind: Literal["emp", "ego"] | None = None
    neighbour_id: int | None = None
    neighbour_horizontal_position: float | None = None

    @property
    def display_name(self) -> str:
        if self.action is None:
            return ""
        return f"{self.action.value}_{self.goal_name}"
