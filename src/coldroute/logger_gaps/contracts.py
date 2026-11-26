from dataclasses import dataclass
from datetime import datetime
from math import isfinite


@dataclass(frozen=True, order=True)
class Measurement:
    timestamp: datetime
    celsius: float
    logger: str

    def __post_init__(self):
        if self.timestamp.tzinfo is None or not self.logger:
            raise ValueError("传感器记录缺时区或编号")
        if not isfinite(self.celsius) or not -70 <= self.celsius <= 90:
            raise ValueError("超出探头标称量程")


@dataclass(frozen=True)
class Span:
    begin: datetime
    end: datetime
    start_temp: float
    end_temp: float
    trusted: bool

    @property
    def hours(self):
        return (self.end - self.begin).total_seconds() / 3600

    def __post_init__(self):
        if self.end <= self.begin or any(
            not isfinite(t) for t in (self.start_temp, self.end_temp)
        ):
            raise ValueError("传感窗口非法")


@dataclass(frozen=True)
class ThermalTape:
    readings: tuple[Measurement, ...]
    conflicts: tuple[datetime, ...]
    spans: tuple[Span, ...]
    rejection_count: int

    @property
    def trusted_hours(self):
        return sum(segment.hours for segment in self.spans if segment.trusted)

    @property
    def blind_hours(self):
        return sum(segment.hours for segment in self.spans if not segment.trusted)
