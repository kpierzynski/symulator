import math
from typing import get_type_hints

from core.models import Float2, Float3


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


