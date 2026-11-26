from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    ASSIGNED = "复核已排"
    STANDBY = "等待复核"
    ARCHIVE = "低温偏归档"


@dataclass(frozen=True)
class Petition:
    waybill: str
    cost_cents: int
    minutes: int
    expiration: int

    def __post_init__(self):
        if not self.waybill or min(self.cost_cents, self.minutes, self.expiration) < 1:
            raise ValueError("索赔金额、审核时长或失效窗无效")


@dataclass(frozen=True)
class DeskOrder:
    item: Petition
    status: Status
    position: int | None
    reason: str
    priority: int
    score: float | None
    requested_slots: int


@dataclass(frozen=True)
class ReviewBoard:
    orders: tuple[DeskOrder, ...]
    used_slots: int
    available_slots: int

    def __post_init__(self):
        reserved = sum(
            row.requested_slots for row in self.orders if row.status == Status.ASSIGNED
        )
        if self.used_slots != reserved or reserved > self.available_slots:
            raise ValueError("审核时段未守恒")
