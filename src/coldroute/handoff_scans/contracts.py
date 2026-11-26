from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, order=True)
class Scan:
    truck_leg: int
    loaded_at: datetime
    unloaded_at: datetime
    recorded_at: datetime
    carrier: str
    revision: int

    def __post_init__(self):
        timestamps = (self.loaded_at, self.unloaded_at, self.recorded_at)
        if any(t.tzinfo is None for t in timestamps):
            raise ValueError("交接扫描须附时区")
        if (
            self.unloaded_at <= self.loaded_at
            or not self.carrier
            or min(self.revision, self.truck_leg) < 1
        ):
            raise ValueError("交接扫描缺字段或时窗无效")
        if self.recorded_at < self.loaded_at:
            raise ValueError("扫描入库时间早于装载")


@dataclass(frozen=True)
class Shipment:
    waybill: str
    scans: tuple[Scan, ...]
    notices: tuple[str, ...]

    @property
    def valid(self):
        return bool(self.scans) and not self.notices

    @property
    def duration_hours(self):
        return sum(
            (s.unloaded_at - s.loaded_at).total_seconds() / 3600 for s in self.scans
        )


@dataclass(frozen=True)
class Manifest:
    items: tuple[Shipment, ...]
    rejected_rows: int
    after_cutoff: int

    @property
    def invalid_shipments(self):
        return sum(not item.valid for item in self.items)
