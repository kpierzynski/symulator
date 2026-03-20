from abc import ABC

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