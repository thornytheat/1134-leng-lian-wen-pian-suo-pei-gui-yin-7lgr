from dataclasses import dataclass
from enum import StrEnum


class EvidenceFlag(StrEnum):
    SHARE = "单段占主导"
    MIXED = "多段暴露"
    BLIND = "覆盖不足"
    CLEAN = "无可确认剂量"


@dataclass(frozen=True)
class AuditLine:
    waybill: str
    carrier: str | None
    flag: EvidenceFlag
    degrees: float
    coverage: float
    trace_id: str


@dataclass(frozen=True)
class Dossier:
    lines: tuple[AuditLine, ...]
    operator: str
    total_degree_hours: float
    usable_trips: int

    def __post_init__(self):
        if (
            not self.operator
            or self.total_degree_hours < 0
            or not 0 <= self.usable_trips <= len(self.lines)
        ):
            raise ValueError("复核证据有空值或错账")
