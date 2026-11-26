from collections import defaultdict
from csv import DictReader
from .engine import assemble, series_for_window


def from_file(path):
    shipments = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as source:
        records = DictReader(source)
        for record in records:
            shipments[record["waybill"]].append(record)
    return {key: assemble(rows) for key, rows in sorted(shipments.items())}


def evidence(tapes):
    details = [
        {
            "运单": key,
            "可信（小时）": round(tape.trusted_hours, 2),
            "盲区（小时）": round(tape.blind_hours, 2),
            "冲突采样": len(tape.conflicts),
            "异常读数": tape.rejection_count,
        }
        for key, tape in sorted(tapes.items())
    ]
    return {
        "title": "传感间隙",
        "summary": f"存在盲区的运单 {sum(t.blind_hours > 0 for t in tapes.values())} 票",
        "records": details,
    }
