from csv import DictReader
from .engine import carrier_totals, collect, locate_leg, timestamp


def read(path, cutoff):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = DictReader(source)
        required = {
            "waybill",
            "leg",
            "loaded",
            "unloaded",
            "recorded",
            "carrier",
            "revision",
        }
        if not required <= set(rows.fieldnames or ()):
            raise ValueError("运单扫描列不完整")
        return collect(rows, cutoff)


def evidence(manifest):
    records = [
        {
            "运单": item.waybill,
            "承运段": len(item.scans),
            "承运（小时）": item.duration_hours,
            "承运公司": carrier_totals(item),
            "异常": item.notices,
        }
        for item in manifest.items
    ]
    return {
        "title": "交接扫描",
        "summary": f"{len(records)} 票，异常 {manifest.invalid_shipments} 票",
        "records": records,
        "隔离扫描": manifest.rejected_rows,
        "晚到扫描": manifest.after_cutoff,
    }
