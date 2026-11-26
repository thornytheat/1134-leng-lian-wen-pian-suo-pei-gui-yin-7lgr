from collections import defaultdict
from statistics import median
from .contracts import Measurement, Span, ThermalTape
from ..handoff_scans.service import timestamp


def celsius(number, scale):
    reading = float(number)
    if scale == "C":
        return reading
    if scale == "F":
        return (reading - 32) * 5 / 9
    raise ValueError("探头计量单位未知")


def assemble(rows, gap_hours=1.25, precision=0.4):
    if gap_hours <= 0 or precision < 0:
        raise ValueError("缺测策略无效")
    grouped = defaultdict(set)
    rejected = 0
    for data in rows:
        try:
            item = Measurement(
                timestamp(data["at"]),
                celsius(data["temperature"], data["scale"]),
                data["logger"].strip(),
            )
        except (KeyError, ValueError, TypeError, AttributeError):
            rejected += 1
            continue
        grouped[item.timestamp].add(item)
    keep = []
    blocked = []
    for stamp, samples in sorted(grouped.items()):
        temperatures = [row.celsius for row in samples]
        if max(temperatures) - min(temperatures) > precision:
            blocked.append(stamp)
        else:
            keep.append(
                Measurement(
                    stamp, median(temperatures), min(row.logger for row in samples)
                )
            )
    blocked_set = set(blocked)
    spans = []
    for a, b in zip(keep, keep[1:]):
        duration = (b.timestamp - a.timestamp).total_seconds() / 3600
        conflict = any(a.timestamp < point < b.timestamp for point in blocked_set)
        spans.append(
            Span(
                a.timestamp,
                b.timestamp,
                a.celsius,
                b.celsius,
                duration <= gap_hours and not conflict,
            )
        )
    return ThermalTape(tuple(keep), tuple(blocked), tuple(spans), rejected)


def trim_span(segment, begin, end):
    left = max(segment.begin, begin)
    right = min(segment.end, end)
    if left >= right:
        return None
    delta = segment.end_temp - segment.start_temp
    total = (segment.end - segment.begin).total_seconds()
    a = (left - segment.begin).total_seconds() / total
    b = (right - segment.begin).total_seconds() / total
    return Span(
        left,
        right,
        segment.start_temp + a * delta,
        segment.start_temp + b * delta,
        segment.trusted,
    )


def series_for_window(tape, begin, end):
    spans = [trim_span(span, begin, end) for span in tape.spans]
    return tuple(span for span in spans if span is not None)
