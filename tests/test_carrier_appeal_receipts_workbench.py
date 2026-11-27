from coldroute.carrier_appeals import ReceiptBook, run_batch
from coldroute.carrier_appeals.engine import evaluate_appeal
from coldroute.delivery import application


def appeal(**changes):
    case = {
        "appeal_id": "AP-1",
        "waybill": "CL-1",
        "original_decision": "驳回",
        "current_value": 0.0,
        "threshold": 2.0,
        "missing_segments": [{"low": 0.0, "high": 1.0}],
        "original_payout_cents": 12345,
    }
    case.update(changes)
    return case


def test_missing_segment_that_can_reverse_waits_otherwise_rejects():
    waiting = evaluate_appeal(appeal(missing_segments=[{"high": 3.0}]))
    rejected = evaluate_appeal(appeal(missing_segments=[{"high": 1.0}]))

    assert waiting.status == "待补证"
    assert waiting.reversal_possible is True
    assert rejected.status == "按现证据驳回"
    assert rejected.reversal_possible is False


def test_only_evidence_warehoused_before_submission_is_used():
    scans = [
        {
            "waybill": "CL-1", "leg": 1,
            "loaded": "2026-11-01T00:00:00Z", "unloaded": "2026-11-01T01:00:00Z",
            "recorded_at": "2026-11-01T01:00:00Z", "carrier": "甲", "revision": 1,
        },
        {
            "waybill": "CL-1", "leg": 2,
            "loaded": "2026-11-01T01:00:00Z", "unloaded": "2026-11-01T02:00:00Z",
            "recorded_at": "2026-11-03T00:00:00Z", "carrier": "乙", "revision": 1,
        },
    ]
    receipt = evaluate_appeal(appeal(submitted_at="2026-11-02T00:00:00Z"), scans)

    assert receipt.timely_evidence_count == 1
    assert len(receipt.late_evidence) == 1
    assert receipt.next_appeal_evidence


def test_equal_revision_conflict_and_low_coverage_lock_original_payout():
    conflict_scans = [
        {
            "waybill": "CL-1", "leg": 1,
            "loaded": "2026-11-01T00:00:00Z", "unloaded": "2026-11-01T01:00:00Z",
            "recorded_at": "2026-11-01T01:00:00Z", "carrier": "甲", "revision": 1,
        },
        {
            "waybill": "CL-1", "leg": 1,
            "loaded": "2026-11-01T00:00:00Z", "unloaded": "2026-11-01T01:00:00Z",
            "recorded_at": "2026-11-01T01:00:00Z", "carrier": "乙", "revision": 1,
        },
    ]
    conflicted = evaluate_appeal(appeal(can_reverse=False), conflict_scans)
    low_coverage = evaluate_appeal(appeal(coverage=0.5, can_reverse=False))

    assert conflicted.conflict and conflicted.payout_locked
    assert low_coverage.coverage_blocked and low_coverage.payout_locked
    assert conflicted.current_payout_cents == 12345
    assert low_coverage.current_payout_cents == 12345


def test_recompute_keeps_one_current_receipt_without_duplicate_records():
    book = ReceiptBook("2026-11")
    first = run_batch([appeal()], book=book)
    second = run_batch([appeal()], book=book)

    assert len(book) == 1
    assert first.created == 1 and second.duplicates == 1
    assert len(book.history) == 1

    supplemented = appeal(missing_segments=[{"high": 3.0}])
    changed = run_batch([supplemented], book=book)
    repeated = run_batch([supplemented], book=book)

    assert changed.updated == 1
    assert repeated.duplicates == 1
    assert len(book.current) == 1
    assert book.get("AP-1").status == "挂起补证"
    assert len(book.history) == 2


def test_appeal_endpoint_returns_current_batch():
    client = application.test_client()
    response = client.post(
        "/api/appeal-receipts?reset=1",
        json={
            "batch_id": "unit",
            "reset": True,
            "appeals": [appeal(appeal_id="API-1", missing_segments=[])],
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["count"] == 1
    assert payload["records"][0]["运单"] == "CL-1"
