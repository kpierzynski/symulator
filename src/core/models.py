import math
from abc import ABC
from typing import get_type_hints, Callable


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


class VectorDescription:
    _printed = False

    def __new__(cls, *args, **kwargs):
        if not cls._printed:
            print(f"bits required to encode {cls.__name__} class: {cls.bits_required()}")
            print(f"trits required to encode {cls.__name__} class: {cls.trits_required()}")
            cls._printed = True
        return super().__new__(cls)

    @classmethod
    def _fields(cls):
        return list(get_type_hints(cls).keys())

    def __iter__(self):
        for f in self._fields():
            v = getattr(self, f)
            if isinstance(v, Float):
                yield v.to_float()
            else:
                yield float(v)

    def __len__(self):
        return len(self._fields())

    def __getitem__(self, i):
        f = self._fields()[i]
        v = getattr(self, f)
        if isinstance(v, Float):
            return v.to_float()
        return float(v)

    @classmethod
    def bits_required(cls):
        total = 0

        for t in get_type_hints(cls).values():
            match t:
                case _ if t is bool:
                    total += 1
                case _ if t is Float3:
                    total += 3
                case _ if t is Float2:
                    total += 2

        return total

    @classmethod
    def trits_required(cls):
        states = 1

        for t in get_type_hints(cls).values():
            match t:
                case _ if t is bool:
                    states *= (2 ** 1)
                case _ if t is Float3:
                    states *= (2 ** 3)
                case _ if t is Float2:
                    states *= (2 ** 2)

        return math.log(states, 3)

    def __init__(self, vector: list[float] | None = None):
        if vector is None:
            return

        self.target_visible = bool(vector[0])
        self.target_distance = Float2(vector[1])
        self.neighbour_visible = bool(vector[2])
        self.neighbour_visible_target = bool(vector[3])
        self.neighbour_distance = Float3(vector[4])

        self.is_stuck = bool(vector[5])
        self.battery = bool(vector[6])
        self.certainty = Float2(vector[7])

    def encode(self) -> int:
        encoded = 0
        shift = 0
        field_types = get_type_hints(type(self))

        for field_name, field_type in field_types.items():
            field_value = getattr(self, field_name)

            if field_type is bool:
                raw = 1 if bool(field_value) else 0
                nbits = 1
            elif field_type is Float2:
                raw = field_value.bits if isinstance(field_value, Float2) else Float2(field_value).bits
                nbits = Float2.nbits
            elif field_type is Float3:
                raw = field_value.bits if isinstance(field_value, Float3) else Float3(field_value).bits
                nbits = Float3.nbits
            else:
                assert False

            encoded |= raw << shift
            shift += nbits

        return encoded

    def decode(self, encoded: int) -> None:
        assert encoded >= 0
        assert encoded < (1 << VectorDescription.bits_required())

        shift = 0
        field_types = get_type_hints(type(self))

        for field_name, field_type in field_types.items():
            if field_type is bool:
                raw = (encoded >> shift) & 0b1
                setattr(self, field_name, bool(raw))
                shift += 1
            elif field_type is Float2:
                raw = (encoded >> shift) & 0b11
                setattr(self, field_name, Float2(raw / ((1 << Float2.nbits) - 1)))
                shift += Float2.nbits
            elif field_type is Float3:
                raw = (encoded >> shift) & 0b111
                setattr(self, field_name, Float3(raw / ((1 << Float3.nbits) - 1)))
                shift += Float3.nbits
            else:
                assert False

    target_visible: bool = False
    target_distance: Float2 = Float2(1)
    neighbour_visible: bool = False
    neighbour_visible_target: bool = False
    neighbour_distance: Float3 = Float3(1)

    is_stuck: bool = False
    battery: bool = 1
    certainty: Float2 = Float2(0)


class Goal:
    def __init__(self, *, name: str, vector: VectorDescription, action: Callable, reward: float):
        self.name = name
        self.vector = vector
        self.action = action
        self.reward = reward

    name: str
    vector: VectorDescription
    action: Callable
    reward: float
