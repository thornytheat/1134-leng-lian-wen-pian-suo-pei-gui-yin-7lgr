from collections import defaultdict
from datetime import datetime, timezone
from .contracts import Manifest, Scan, Shipment


def timestamp(text):
    moment = datetime.fromisoformat(text)
    if moment.utcoffset() is None:
        raise ValueError("时间缺少时区")
    return moment.astimezone(timezone.utc)


def collect(rows, as_of):
    groups = defaultdict(list)
    problems = defaultdict(set)
    rejected = 0
    future = 0
    for row in rows:
        key = row.get("waybill", "").strip()
        try:
            if not key:
                raise ValueError("缺运单号")
            parsed = Scan(
                int(row["leg"]),
                timestamp(row["loaded"]),
                timestamp(row["unloaded"]),
                timestamp(row["recorded"]),
                row["carrier"].strip(),
                int(row["revision"]),
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            rejected += 1
            if key:
                problems[key].add("交接字段无效")
            continue
        if parsed.recorded_at > as_of:
            future += 1
            continue
        groups[key].append(parsed)
    shipments = tuple(
        reconcile(key, groups[key], problems[key])
        for key in sorted(groups.keys() | problems.keys())
    )
    return Manifest(shipments, rejected, future)


def reconcile(key, scans, invalid=()):
    by_leg = defaultdict(set)
    for scan in scans:
        by_leg[scan.truck_leg].add(scan)
    chosen = []
    flags = set(invalid)
    for index, entries in sorted(by_leg.items()):
        highest = max(scan.revision for scan in entries)
        latest = {scan for scan in entries if scan.revision == highest}
        if len(latest) != 1:
            flags.add(f"第 {index} 段同版冲突")
        else:
            chosen.append(next(iter(latest)))
    if chosen and [scan.truck_leg for scan in chosen] != list(
        range(1, len(chosen) + 1)
    ):
        flags.add("接驳编号不连续")
    for first, second in zip(chosen, chosen[1:]):
        if first.unloaded_at > second.loaded_at:
            flags.add("承运时窗重叠")
        elif first.unloaded_at < second.loaded_at:
            flags.add("接驳时间缺档")
    return Shipment(key, tuple(chosen), tuple(sorted(flags)))


def locate_leg(shipment, moment):
    for entry in shipment.scans:
        if entry.loaded_at <= moment < entry.unloaded_at:
            return entry
    return None


def carrier_totals(shipment):
    hours = defaultdict(float)
    for scan in shipment.scans:
        hours[scan.carrier] += (
            scan.unloaded_at - scan.loaded_at
        ).total_seconds() / 3600
    return dict(sorted(hours.items()))
