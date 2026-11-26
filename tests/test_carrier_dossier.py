from dataclasses import replace
import pytest
from coldroute.thermal_exposure.contracts import CustodyDose, TripDose
from coldroute.carrier_dossier.contracts import EvidenceFlag
from coldroute.carrier_dossier.engine import (
    apportioned,
    audit_one,
    compile_dossier,
    trace_dose,
)


def trip(number="运1", first=1, second=3, disputed=False):
    parts = (
        CustodyDose("北江", 1, 1, 1, first, 1, 9),
        CustodyDose("天门", 2, 2, 2, second, 1, 12),
    )
    return TripDose(number, parts, disputed, 1, first + second, 0.75)


def test_renumbering_policy_rekeys_evidence():
    # TRAP-54
    original = trip()
    assert trace_dose(original, "2026-C") != trace_dose(original, "2026-D")
    assert trace_dose(original, "2026-C") == trace_dose(original, "2026-C")


def test_dossier_checks_per_waybill_not_only_total():
    a = replace(trip("A"), degrees=3)
    b = replace(trip("B"), degrees=5)
    with pytest.raises(ValueError, match="不守恒"):
        compile_dossier([a, b], "复核组", "D3")


def test_main_carrier_needs_dominance():
    evidence = audit_one(trip(), "D3")
    assert evidence.flag == EvidenceFlag.SHARE and evidence.carrier == "天门"
    evenly = audit_one(trip(first=3, second=3), "D3")
    assert evenly.flag == EvidenceFlag.MIXED and evenly.carrier is None


def test_disputed_degrees_go_to_unassigned_bucket():
    results = apportioned([trip("A"), trip("B", disputed=True)])
    assert results == {"北江": 1, "天门": 3, "覆盖不足": 4}


def test_evidence_is_same_under_batch_order():
    first, second = trip("A"), trip("B")
    assert compile_dossier([first, second], "复核组", "D3") == compile_dossier(
        [second, first], "复核组", "D3"
    )


def test_no_dose_is_clean():
    line = audit_one(trip(first=0, second=0), "D3")
    assert line.flag == EvidenceFlag.CLEAN and line.carrier is None


def test_repeated_waybill_is_not_a_new_dossier():
    item = trip()
    with pytest.raises(ValueError, match="重复"):
        compile_dossier([item, item], "复核组", "D3")
