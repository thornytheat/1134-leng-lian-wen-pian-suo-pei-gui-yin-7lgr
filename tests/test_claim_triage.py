from types import SimpleNamespace as Obj
import pytest
from coldroute.claim_triage.contracts import Petition, Status
from coldroute.claim_triage.engine import fill_slots, label
from coldroute.claim_triage.service import evidence


def use(items, limit, probability=0.7, disputed=False, degrees=2):
    score = Obj(probability=probability)
    trips = [
        Obj(waybill=item.waybill, disputed=disputed, degrees=degrees) for item in items
    ]
    return fill_slots(items, {item.waybill: score for item in items}, trips, limit)


def test_expiring_claim_precedes_missing_evidence_independent_of_order():
    # TRAP-19
    items = [Petition("A", 13000, 15, 3), Petition("B", 12000, 15, 2)]
    actual = use(items, 1, disputed=True)
    assert actual == use(items[::-1], 1, disputed=True)
    assert actual.orders[0].item.waybill == "B" and actual.orders[0].position == 1


def test_short_review_can_fill_leftover_after_long_item_waits():
    sheet = use([Petition("A", 13000, 31, 3), Petition("B", 12000, 15, 4)], 2)
    assert [x.status for x in sheet.orders] == [Status.STANDBY, Status.ASSIGNED]
    assert sheet.used_slots == 1


def test_exact_capacity_is_available():
    result = use([Petition("A", 12000, 30, 6)], 2)
    assert result.orders[0].status == Status.ASSIGNED and result.used_slots == 2


def test_normal_shipment_does_not_spend_desk_time():
    report = use([Petition("A", 12000, 15, 6)], 6, probability=0.1, degrees=0)
    assert report.used_slots == 0 and report.orders[0].status == Status.ARCHIVE


def test_large_amount_only_routes_to_manual_review():
    report = use([Petition("A", 900000, 15, 6)], 2, probability=0.1, degrees=0)
    assert report.orders[0].reason == "温偏或金额超过人工线"


def test_receipt_tracks_priority_and_used_slots():
    report = use([Petition("A", 900000, 17, 6)], 2, probability=0.3, degrees=0)
    result = evidence(report)
    assert result["优先级分布"][1] == 1 and result["records"][0]["需档"] == 2


def test_duplicate_waybill_cannot_take_two_review_positions():
    row = Petition("A", 12, 15, 6)
    with pytest.raises(ValueError, match="重复"):
        use([row, row], 3)
