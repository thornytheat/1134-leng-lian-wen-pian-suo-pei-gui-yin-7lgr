"""申诉回执的样例装载、文件存储和工作台投影。"""

from __future__ import annotations

import json
from csv import DictReader
from decimal import Decimal
from pathlib import Path
from typing import Any

from ..handoff_scans.service import read as read_manifest
from ..logger_gaps.service import from_file as read_tapes
from ..pipeline import CUTOFF, DATA
from ..thermal_exposure.service import evaluate as evaluate_trips
from .contracts import receipt_record
from .engine import ReceiptBook, field, logical_field, run_batch


def read_appeals(path: str | Path) -> tuple[dict[str, Any], ...]:
    path = Path(path)
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload.get("appeals", payload) if isinstance(payload, dict) else payload
        return tuple(rows)
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = []
        for row in DictReader(source):
            normalized = dict(row)
            if row.get("claim_yuan") and "original_payout_cents" not in row:
                normalized["original_payout_cents"] = int(Decimal(row["claim_yuan"]) * 100)
            rows.append(normalized)
        return tuple(rows)


class JsonReceiptStore(ReceiptBook):
    """把现行回执保存为 JSON；同一申诉号始终只有一份。"""

    def __init__(self, path: str | Path | None = None, *, batch_id: str | None = None):
        super().__init__(batch_id=batch_id)
        self.path = Path(path) if path else None
        if self.path and self.path.exists():
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            for row in payload.get("receipts", []):
                from .contracts import AppealReceipt

                receipt = AppealReceipt(**row)
                self._receipts[receipt.appeal_id] = receipt

    def save(self, receipt):
        saved = super().save(receipt)
        self.persist()
        return saved

    def persist(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "batch_id": self.batch_id,
            "receipts": [json.loads(json.dumps(row.to_dict(), ensure_ascii=False, default=str)) for row in self.receipts],
        }
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def sample_cases() -> tuple[dict[str, Any], ...]:
    """构造本期交班的代表性申诉。

    这些票分别覆盖：不能反转、缺失剂量可能越线、同版冲突和覆盖不足。
    """

    return (
        {
            "appeal_id": "AP-3401",
            "waybill": "CL-3401",
            "carrier": "滨港冷链",
            "submitted_at": "2026-11-05T20:00:00Z",
            "original_decision": "驳回",
            "original_payout_cents": 64025,
            "current_value": 0.0,
            "threshold": 1.5,
            "direction": "above",
            "missing_segments": [{"segment_id": "CL-3401-gap", "max_effect": 2.0}],
        },
        {
            "appeal_id": "AP-3409",
            "waybill": "CL-3409",
            "carrier": "东渡物流",
            "submitted_at": "2026-11-05T20:00:00Z",
            "original_decision": "维持原赔付",
            "original_payout_cents": 276025,
            "same_version_conflict": False,
            "coverage": 1.0,
            "can_reverse": False,
        },
        {
            "appeal_id": "AP-3417",
            "waybill": "CL-3417",
            "carrier": "远泽运输",
            "submitted_at": "2026-11-05T20:00:00Z",
            "original_decision": "驳回",
            "original_payout_cents": 488025,
            "current_value": 0.0,
            "threshold": 1.5,
            "missing_segments": [],
        },
        {
            "appeal_id": "AP-3407",
            "waybill": "CL-3407",
            "carrier": "异常同版承运商",
            "submitted_at": "2026-11-05T20:00:00Z",
            "original_decision": "维持原赔付",
            "original_payout_cents": 223025,
        },
        {
            "appeal_id": "AP-3405",
            "waybill": "CL-3405",
            "carrier": "远泽运输",
            "submitted_at": "2026-11-05T20:00:00Z",
            "original_decision": "驳回",
            "original_payout_cents": 170025,
        },
    )


def sample_evidence():
    scans = read_manifest(DATA / "handoff_export.csv", CUTOFF)
    tapes = read_tapes(DATA / "transport_logger_readings.csv")
    trips = evaluate_trips(scans, tapes)
    return scans, {trip.waybill: trip for trip in trips}


def compile_sample_receipts(book: ReceiptBook | None = None):
    manifest, trips = sample_evidence()
    evidence: dict[str, Any] = {}
    for shipment in manifest.items:
        evidence[shipment.waybill] = [shipment, trips.get(shipment.waybill)]
    return run_batch(sample_cases(), evidence, book=book)


def evidence(batch_or_book: Any) -> dict[str, Any]:
    if isinstance(batch_or_book, ReceiptBook):
        return batch_or_book.evidence()
    if hasattr(batch_or_book, "evidence"):
        return batch_or_book.evidence()
    records = [receipt_record(row) for row in batch_or_book]
    return {"title": "承运商申诉回执", "summary": f"{len(records)} 票", "records": records}


def jsonable(value: Any) -> Any:
    """把回执/数据类/时间对象转成 Flask 可序列化结构。"""

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "to_dict"):
        return jsonable(value.to_dict())
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict

        return jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [jsonable(item) for item in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def api_payload(batch: Any, book: ReceiptBook | None = None) -> dict[str, Any]:
    receipts = tuple(batch) if not isinstance(batch, ReceiptBook) else batch.receipts
    projection = evidence(batch)
    return {
        "code": "OK",
        "title": "承运商申诉回执",
        "batch": projection,
        "receipts": [jsonable(row) for row in receipts],
        "records": [receipt_record(row) for row in receipts],
        "count": len(receipts),
        "current_count": len(book) if book is not None else len(receipts),
    }
