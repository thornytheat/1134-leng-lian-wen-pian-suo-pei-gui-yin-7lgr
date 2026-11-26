from datetime import datetime, timezone
from coldroute.handoff_scans.engine import collect, locate_leg, timestamp
from coldroute.handoff_scans.service import evidence

NOW = timestamp("2026-11-05T20:00:00Z")


def scans():
    base = {
        "waybill": "C-21",
        "leg": "1",
        "loaded": "2026-11-05T06:00:00Z",
        "unloaded": "2026-11-05T10:00:00Z",
        "recorded": "2026-11-05T10:00:00Z",
        "carrier": "华峻冷运",
        "revision": "1",
    }
    return [
        base,
        {
            **base,
            "leg": "2",
            "loaded": base["unloaded"],
            "unloaded": "2026-11-05T14:00:00Z",
            "carrier": "冰海",
        },
    ]


def test_half_open_handoff_assigns_boundary_to_next_carrier():
    # TRAP-23
    shipment = collect(scans(), NOW).items[0]
    assert (
        locate_leg(shipment, timestamp("2026-11-05T18:00:00+08:00")).carrier == "冰海"
    )
    assert locate_leg(shipment, timestamp("2026-11-05T14:00:00Z")) is None


def test_conflicting_equal_versions_wait_for_original_document():
    # TRAP-14
    rows = scans()
    rows.append({**rows[0], "carrier": "另一承运商"})
    assert collect(rows, NOW) == collect(rows[::-1], NOW)
    assert "第 1 段同版冲突" in collect(rows, NOW).items[0].notices


def test_future_correction_does_not_overwrite_handover():
    # TRAP-42
    rows = scans()
    visible = collect(rows, NOW).items
    rows.append(
        {
            **rows[0],
            "revision": "2",
            "carrier": "晚到更正",
            "recorded": "2026-11-06T01:00:00Z",
        }
    )
    corrected = collect(rows, NOW)
    assert corrected.items == visible
    assert corrected.after_cutoff == 1


def test_same_scan_twice_is_idempotent():
    rows = scans()
    assert collect([*rows, rows[0]], NOW) == collect(rows, NOW)


def test_offset_represents_same_utc_instant():
    assert timestamp("2026-11-05T14:00:00+08:00") == datetime(
        2026, 11, 5, 6, tzinfo=timezone.utc
    )


def test_overlapping_scans_require_review():
    rows = scans()
    rows[1]["loaded"] = "2026-11-05T09:00:00Z"
    result = collect(rows, NOW)
    assert result.items[0].notices == ("承运时窗重叠",)
    assert evidence(result)["records"][0]["承运段"] == 2


def test_naive_time_is_quarantined():
    rows = scans()
    rows[0]["loaded"] = "2026-11-05T06:00:00"
    result = collect(rows, NOW)
    assert result.rejected_rows == 1 and not result.items[0].valid
