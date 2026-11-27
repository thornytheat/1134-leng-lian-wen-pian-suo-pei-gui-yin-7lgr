from datetime import date, datetime, timezone
from pathlib import Path
from .handoff_scans import service as custody
from .logger_gaps import service as logs
from .thermal_exposure import service as exposure
from .liability_model import service as liability
from .claim_triage import service as claims
from .carrier_dossier import service as dossier
from .carrier_dossier.review_cost import as_records, project_desk

DATA = Path(__file__).resolve().parents[2] / "sample_data"
CUTOFF = datetime(2026, 11, 6, 8, tzinfo=timezone.utc)
FOLD = date(2026, 10, 1)


def run(capacity=None):
    allowed = 14 if capacity is None else capacity
    scans = custody.read(DATA / "handoff_export.csv", CUTOFF)
    tapes = logs.from_file(DATA / "transport_logger_readings.csv")
    trips = exposure.evaluate(scans, tapes)
    training = liability.read(DATA / "settled_claim_vectors.csv")
    fit = liability.fit(training, FOLD, CUTOFF.date())
    assessments = liability.score(fit, trips)
    filing = claims.read(DATA / "claim_desk_register.csv")
    board = claims.fill_slots(filing, assessments, trips, allowed)
    packages = dossier.compile_dossier(trips, "中转理赔组", "2026-11/custody-8C")
    joined = {line.waybill: line for line in packages.lines}
    records = []
    for item in board.orders:
        evidence = joined[item.item.waybill]
        records.append(
            {
                "waybill": item.item.waybill,
                "carrier": evidence.carrier,
                "dose": round(evidence.degrees, 3),
                "prob": None if item.score is None else round(item.score, 4),
                "status": item.status,
                "reason": item.reason,
                "seat": item.position,
                "amount": item.item.cost_cents / 100,
            }
        )
    return {
        "metrics": {
            "在途卷宗": len(packages.lines),
            "待核证据": len(packages.lines) - packages.usable_trips,
            "已用复核时段": board.used_slots,
            "累计度时": round(packages.total_degree_hours, 2),
        },        "columns": {
            "waybill": "运单",
            "carrier": "主暴露段承运方",
            "dose": "剂量（度时）",
            "prob": "支持复核概率",
            "status": "处置状态",
            "reason": "复核依据",
            "seat": "排位",
            "amount": "申报（元）",
        },
        "rows": records,
        "series": [
            {"label": part.waybill, "value": round(part.degrees, 4)} for part in trips
        ],
        "stages": [
            custody.evidence(scans),
            logs.evidence(tapes),
            exposure.evidence(trips),
            liability.evidence(fit, assessments, training, FOLD, CUTOFF.date()),
            claims.evidence(board),
            {
                **dossier.evidence(packages, trips),
                "复核额度回放": as_records(
                    project_desk(filing, assessments, trips, [1, allowed, 100])
                ),
            },
        ],
    }


from .carrier_appeals import *  # noqa: E402,F401,F403
from .carrier_appeals.engine import __getattr__  # noqa: E402,F401
