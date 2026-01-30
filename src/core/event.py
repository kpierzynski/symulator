from dataclasses import dataclass, field
from time import time


@dataclass(frozen=True)
class Event[T]:
    data: T
    timestamp: float = field(default_factory=time)

