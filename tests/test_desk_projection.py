from types import SimpleNamespace

from coldroute.carrier_dossier.review_cost import as_records, project_desk
from coldroute.claim_triage.contracts import Petition


def test_review_cost_changes_only_when_a_whole_slot_window_is_available():
    petitions = [Petition("A", 10000, 30, 2), Petition("B", 25000, 15, 4)]
    predictions = {key: SimpleNamespace(probability=0.8) for key in ("A", "B")}
    trips = [
        SimpleNamespace(waybill=entry.waybill, disputed=False, degrees=2)
        for entry in petitions
    ]
    actual = project_desk(petitions, predictions, trips, [3, 0, 1, 3])
    assert [item.allowance for item in actual] == [0, 1, 3]
    assert [item.reviewed_cents for item in actual] == [0, 25000, 35000]
    assert [item.expiring_waiting_cents for item in actual] == [10000, 10000, 0]
    assert actual[-1].idle == 0
    assert as_records(actual)[-1]["已排运单"] == 2


def test_empty_desk_retains_unused_hours():
    result = project_desk([], {}, [], [4])
    assert result[0].allocated == 0
    assert result[0].idle == 4
