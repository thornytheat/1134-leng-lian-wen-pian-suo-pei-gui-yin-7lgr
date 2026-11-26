from dataclasses import dataclass
from datetime import date
from math import isfinite


@dataclass(frozen=True)
class ClosedClaim:
    filing: str
    evidence_on: date
    decided_on: date
    vector: tuple[float, ...]
    upheld: bool

    def __post_init__(self):
        if (
            self.decided_on <= self.evidence_on
            or len(self.vector) != 4
            or not all(map(isfinite, self.vector))
        ):
            raise ValueError("历史理赔观测维度或顺序错误")


@dataclass(frozen=True)
class ClaimProbability:
    center: tuple[float, ...]
    scale: tuple[float, ...]
    lower: tuple[float, ...]
    upper: tuple[float, ...]
    mean_upheld: tuple[float, ...]
    mean_dismissed: tuple[float, ...]
    ratio: float
    intercept_adjustment: float
    weight_adjustment: float
    reference_count: int
    adjustment_count: int


@dataclass(frozen=True)
class Prediction:
    raw_probability: float
    probability: float | None
    distance: float
    status: str
