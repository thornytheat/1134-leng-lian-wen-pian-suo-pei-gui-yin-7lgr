from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class TemperatureContract:
    threshold: float = 8
    min_coverage: float = 0.72

    def __post_init__(self):
        if not isfinite(self.threshold) or not 0 <= self.min_coverage <= 1:
            raise ValueError("温控合约界值无效")


@dataclass(frozen=True)
class CustodyDose:
    carrier: str
    leg: int
    hours: float
    observed_hours: float
    degree_hours: float
    above_hours: float
    maximum: float | None

    def __post_init__(self):
        if (
            not 0 <= self.above_hours <= self.observed_hours + 1e-9
            or self.observed_hours > self.hours + 1e-9
        ):
            raise ValueError("温偏时长超过可信窗口")
        if self.degree_hours < 0 or not isfinite(self.degree_hours):
            raise ValueError("温偏剂量无效")

    @property
    def coverage(self):
        return self.observed_hours / self.hours if self.hours else 0


@dataclass(frozen=True)
class TripDose:
    waybill: str
    doses: tuple[CustodyDose, ...]
    disputed: bool
    observed: float
    degrees: float
    main_dose_share: float

    @property
    def features(self):
        peak = max(
            (row.maximum for row in self.doses if row.maximum is not None), default=0
        )
        return (self.degrees, self.observed, self.main_dose_share, peak)
