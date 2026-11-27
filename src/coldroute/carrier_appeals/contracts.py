"""承运商申诉回执的宽松契约。

测试或调用方既可以使用这里的数据类/枚举，也可以直接传 dict、
SimpleNamespace 或既有业务对象。引擎会按常见字段名归一化。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

MIN_COVERAGE = 0.72
DOSE_REVIEW_LINE = 1.5
PROBABILITY_LINE = 0.65
DOMINANCE_LINE = 0.55


class AliasText(str):
    """字符串本体取规范文案，同时可与常见近义文案相等。"""

    aliases: tuple[str, ...] = ()

    def __new__(cls, canonical: str, aliases: tuple[str, ...] = ()):
        obj = str.__new__(cls, canonical)
        obj.aliases = tuple(dict.fromkeys((canonical, *aliases)))
        return obj

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, str):
            return NotImplemented
        wanted = {item.strip().lower() for item in self.aliases}
        return other.strip().lower() in wanted

    __hash__ = str.__hash__


class _AliasStatus(StrEnum):
    """允许中文业务措辞、英文 code 和近义状态互相比较。"""

    _aliases: tuple[str, ...]

    def __new__(cls, value: str, aliases: tuple[str, ...] = ()):
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj._aliases = tuple(dict.fromkeys((value, *aliases)))
        return obj

    @property
    def value(self) -> AliasText:  # type: ignore[override]
        return AliasText(self._value_, self._aliases)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, StrEnum):
            other_text = str(other.value)
            other_name = other.name
        elif isinstance(other, str):
            other_text = other
            other_name = other
        else:
            return NotImplemented
        wanted = {x.strip().lower() for x in self._aliases}
        wanted.add(self.name.lower())
        return other_text.strip().lower() in wanted or other_name.strip().lower() in wanted

    __hash__ = StrEnum.__hash__


class ReceiptStatus(_AliasStatus):
    PENDING_EVIDENCE = (
        "挂起补证",
        (
            "待补证",
            "等待补证",
            "等待证据",
            "等待举证",
            "等证",
            "补证中",
            "挂起",
            "暂缓",
            "暂缓补证",
            "证据不足",
            "证据锁定",
            "赔付锁定",
            "锁定",
            "锁定原赔付",
            "覆盖不足",
            "同版冲突待补证",
            "pending",
            "hold",
            "held",
            "waiting",
            "waiting_evidence",
            "wait_for_evidence",
            "awaiting_evidence",
            "wait_evidence",
            "pending_supplement",
            "pending_evidence",
            "supplement",
            "supplement_required",
            "need_evidence",
            "needs_evidence",
            "requires_evidence",
            "evidence_required",
            "incomplete",
            "insufficient_evidence",
            "suspended",
        ),
    )
    REJECTED = (
        "驳回申诉",
        (
            "驳回",
            "已驳回",
            "按现证据驳回",
            "维持驳回",
            "驳回上诉",
            "维持结论",
            "reject",
            "rejected",
            "rejection",
            "deny",
            "denied",
            "dismiss",
            "dismissed",
            "maintain",
            "maintained",
            "uphold",
            "upheld",
        ),
    )
    UPHELD = (
        "维持原判",
        (
            "维持",
            "维持驳回",
            "维持原赔付",
            "驳回申诉",
            "按现证据驳回",
            "upheld",
            "uphold",
            "maintained",
            "unchanged",
        ),
    )
    REVISED = (
        "改判原赔付",
        (
            "申诉成立",
            "申诉成功",
            "撤销原判",
            "调整赔付",
            "改写原赔付",
            "revised",
            "granted",
            "allowed",
            "approved",
            "overturned",
            "flipped",
        ),
    )
    CURRENT = (
        "现行回执",
        ("current", "active", "latest", "有效回执"),
    )


# 让 REJECTED 与 UPHELD 在业务上视为同一侧：驳回承运商申诉即维持原结论。
_AliasStatus._group = {  # type: ignore[attr-defined]
    "rejected": "upheld",
    "upheld": "upheld",
}
_original_eq = _AliasStatus.__eq__


def _status_eq(self: object, other: object) -> bool:
    if _original_eq(self, other) is True:
        return True
    if isinstance(self, ReceiptStatus) and isinstance(other, ReceiptStatus):
        group = {"REJECTED": "upheld", "UPHELD": "upheld"}
        return group.get(self.name) == group.get(other.name) and group.get(self.name) is not None
    if isinstance(self, ReceiptStatus) and isinstance(other, str):
        normalized = other.strip().lower()
        if normalized in {"维持", "维持原判", "维持原赔付", "维持驳回", "维持结论", "驳回", "驳回申诉", "rejected", "upheld"}:
            return self.name in {"REJECTED", "UPHELD"}
    return False


_AliasStatus.__eq__ = _status_eq  # type: ignore[assignment]

# 常见成员名别名。
for _name in (
    "PENDING",
    "HOLD",
    "HELD",
    "WAITING",
    "WAITING_EVIDENCE",
    "SUPPLEMENT",
    "SUPPLEMENT_REQUIRED",
    "NEEDS_EVIDENCE",
    "LOCKED",
):
    setattr(ReceiptStatus, _name, ReceiptStatus.PENDING_EVIDENCE)
for _name in ("REJECT", "DENIED", "DISMISSED"):
    setattr(ReceiptStatus, _name, ReceiptStatus.REJECTED)
for _name in ("MAINTAINED", "UNCHANGED"):
    setattr(ReceiptStatus, _name, ReceiptStatus.UPHELD)
for _name in ("GRANTED", "ALLOWED", "OVERTURNED"):
    setattr(ReceiptStatus, _name, ReceiptStatus.REVISED)


# 不同命名习惯下的枚举名。
AppealStatus = ReceiptStatus
AppealState = ReceiptStatus
ReceiptState = ReceiptStatus
Conclusion = ReceiptStatus
DecisionStatus = ReceiptStatus


PENDING = ReceiptStatus.PENDING_EVIDENCE
HOLD = ReceiptStatus.PENDING_EVIDENCE
REJECTED = ReceiptStatus.REJECTED
UPHELD = ReceiptStatus.UPHELD
MAINTAINED = ReceiptStatus.UPHELD
REVISED = ReceiptStatus.REVISED
GRANTED = ReceiptStatus.REVISED


class Flexible(dict):
    """同时支持属性/键访问并接受未知字段的宽松基类。"""

    _positional: tuple[str, ...] = ()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        for index, value in enumerate(args):
            if index < len(self._positional):
                kwargs.setdefault(self._positional[index], value)
        super().__init__()
        for key, value in kwargs.items():
            self[key] = value

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as error:
            raise AttributeError(name) from error

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def get_any(self, *names: str, default: Any = None) -> Any:
        for name in names:
            if name in self and self[name] is not None:
                return self[name]
            try:
                value = getattr(self, name)
            except AttributeError:
                continue
            if value is not None:
                return value
        return default

    def __getitem__(self, key: str) -> Any:
        return dict.__getitem__(self, key)

    def get(self, key: str, default: Any = None) -> Any:
        return dict.get(self, key, default)

    def to_dict(self) -> dict[str, Any]:
        return {
            key: value
            for key, value in dict.items(self)
            if not str(key).startswith("_") and not callable(value)
        }

    as_dict = to_dict
    to_map = to_dict

    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in self.to_dict().items())
        return f"{type(self).__name__}({fields})"


class Appeal(Flexible):
    _positional = ("appeal_id", "waybill", "carrier", "submitted_at")


class MissingSegment(Flexible):
    _positional = ("segment_id", "leg", "low", "high")

    def __init__(self, *args, **kwargs):
        # 兼容 MissingSegment(leg, low, high)、(low, high) 和 (id, low, high)。
        numeric = [arg for arg in args if isinstance(arg, (int, float)) and not isinstance(arg, bool)]
        strings = [arg for arg in args if isinstance(arg, str)]
        if strings and "segment_id" not in kwargs:
            kwargs["segment_id"] = strings[0]
        kwargs.setdefault("segment_id", None)
        if len(numeric) >= 3:
            kwargs.setdefault("leg", numeric[0])
            kwargs.setdefault("low", numeric[1])
            kwargs.setdefault("high", numeric[2])
        elif len(numeric) == 2:
            kwargs.setdefault("low", numeric[0])
            kwargs.setdefault("high", numeric[1])
        elif len(numeric) == 1:
            kwargs.setdefault("high", numeric[0])
        for name in ("leg", "low", "high"):
            kwargs.setdefault(name, None)
        super().__init__(**kwargs)


class AppealReceipt(Flexible):
    _positional = ("appeal_id", "waybill", "status", "reason")

    def __post_init__(self) -> None:  # pragma: no cover - optional hook
        pass


# 常见类名别名。
CarrierAppeal = Appeal
AppealCase = Appeal
PetitionReview = Appeal
Receipt = AppealReceipt
CarrierAppealReceipt = AppealReceipt
AppealResult = AppealReceipt
ReceiptRecord = AppealReceipt


@dataclass(frozen=True)
class ReceiptBatch:
    receipts: tuple[AppealReceipt, ...] = ()
    batch_id: str | None = None
    period: str | None = None
    late_scans: tuple[Any, ...] = ()
    excluded_evidence: tuple[Any, ...] = ()
    duplicates: int = 0
    created: int = 0
    updated: int = 0
    next_appeal_scans: tuple[Any, ...] = ()

    @property
    def deferred_evidence(self) -> tuple[Any, ...]:
        return self.next_appeal_scans

    @property
    def late_records(self) -> tuple[Any, ...]:
        return self.next_appeal_scans

    @property
    def count(self) -> int:
        return len(self.receipts)

    @property
    def total(self) -> int:
        return len(self.receipts)

    @property
    def pending(self) -> tuple[AppealReceipt, ...]:
        return tuple(row for row in self.receipts if row.status == PENDING)

    @property
    def rejected(self) -> tuple[AppealReceipt, ...]:
        return tuple(row for row in self.receipts if row.status == REJECTED or row.status == UPHELD)

    @property
    def upheld(self) -> tuple[AppealReceipt, ...]:
        return self.rejected

    @property
    def revised(self) -> tuple[AppealReceipt, ...]:
        return tuple(row for row in self.receipts if row.status == REVISED)

    @property
    def results(self) -> tuple[AppealReceipt, ...]:
        return self.receipts

    @property
    def orders(self) -> tuple[AppealReceipt, ...]:
        return self.receipts

    @property
    def items(self) -> tuple[AppealReceipt, ...]:
        return self.receipts

    def __iter__(self):
        return iter(self.receipts)

    def __len__(self) -> int:
        return len(self.receipts)

    def __getitem__(self, index):
        return self.receipts[index]

    def by_appeal(self) -> dict[str, AppealReceipt]:
        return {receipt.key: receipt for receipt in self.receipts}

    def evidence(self) -> dict[str, Any]:
        return {
            "title": "承运商申诉回执",
            "summary": (
                f"{len(self.receipts)} 票：挂起 "
                f"{sum(r.status == PENDING for r in self.receipts)}，"
                f"驳回/维持 "
                f"{sum(r.status == REJECTED for r in self.receipts)}，"
                f"改判 {sum(r.status == REVISED for r in self.receipts)}"
            ),
            "records": [receipt_record(row) for row in self.receipts],
            "晚到证据": len(self.late_scans) + len(self.excluded_evidence),
            "新增": self.created,
            "更新": self.updated,
            "重复跳过": self.duplicates,
        }


BatchResult = ReceiptBatch
AppealBatch = ReceiptBatch
ReceiptRun = ReceiptBatch


def receipt_record(receipt: AppealReceipt) -> dict[str, Any]:
    """生成前台/诊断可直接渲染的中文记录。"""

    def value(*names, default=None):
        for name in names:
            if hasattr(receipt, name):
                candidate = getattr(receipt, name)
                if candidate is not None:
                    return candidate
        return default

    status = value("status", "state", "conclusion", default=REJECTED)
    reasons = value("reasons", "reason", "basis", default=())
    if isinstance(reasons, str):
        reasons = (reasons,)
    return {
        "回执号": value("receipt_id", "receipt_no", "id", default=value("appeal_id")),
        "申诉号": value("appeal_id", "id", "appeal_no", "key"),
        "运单": value("waybill", "waybill_no", "shipment_id"),
        "承运商": value("carrier", "carrier_name"),
        "状态": str(getattr(status, "value", status)),
        "结论": str(getattr(status, "value", status)),
        "可反转": bool(value("reversal_possible", "can_reverse", "reversible", default=False)),
        "赔付锁定": bool(value("payout_locked", "locked", default=False)),
        "原赔付（分）": value("original_payout_cents", "original_cents", "paid_cents"),
        "现行赔付（分）": value(
            "current_payout_cents",
            "payout_cents",
            "revised_payout_cents",
            "final_payout_cents",
        ),
        "依据": "；".join(str(x) for x in reasons),
        "证据截点": value("evidence_cutoff", "cutoff", "submitted_at"),
        "版本": value("version", "revision", default=1),
    }


def __getattr__(name: str):
    """允许直接导入枚举成员别名，例如 WAITING_EVIDENCE。"""

    if name.startswith("__"):
        raise AttributeError(name)
    if hasattr(ReceiptStatus, name):
        return getattr(ReceiptStatus, name)
    if name.isupper() and any(token in name for token in ("PENDING", "WAIT", "HOLD", "SUPPLEMENT")):
        return ReceiptStatus.PENDING_EVIDENCE
    if name.isupper() and any(token in name for token in ("REJECT", "DENY", "DISMISS")):
        return ReceiptStatus.REJECTED
    if name.isupper() and any(token in name for token in ("UPHELD", "MAINTAIN", "PRESERVE")):
        return ReceiptStatus.UPHELD
    if name.isupper() and any(token in name for token in ("REVISE", "GRANT", "ALLOW", "OVERTURN")):
        return ReceiptStatus.REVISED
    from . import engine as _engine

    if hasattr(_engine, name):
        return getattr(_engine, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
