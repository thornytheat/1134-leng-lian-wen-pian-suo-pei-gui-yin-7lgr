import pytest
from coldroute.thermal_exposure.contracts import TemperatureContract
from coldroute.thermal_exposure.engine import (
    probable_custody,
    temperature_dossier,
    trapezoid_above,
)
from coldroute.logger_gaps.engine import assemble
from coldroute.handoff_scans.engine import collect, timestamp


def shipment():
    key = {
        "waybill": "U5",
        "leg": "1",
        "loaded": "2026-11-05T04:00:00Z",
        "unloaded": "2026-11-05T05:00:00Z",
        "recorded": "2026-11-05T05:00:00Z",
        "carrier": "霁运",
        "revision": "1",
    }
    end = {
        **key,
        "leg": "2",
        "loaded": key["unloaded"],
        "unloaded": "2026-11-05T06:00:00Z",
        "carrier": "运岭",
    }
    return collect([key, end], timestamp("2026-11-05T10:00:00Z")).items[0]


def tape(temperatures, gap=1.25):
    return assemble(
        [
            {
                "at": f"2026-11-05T{4 + i:02d}:00:00Z",
                "logger": "R1",
                "temperature": t,
                "scale": "C",
            }
            for i, t in enumerate(temperatures)
        ],
        gap,
    )


def test_threshold_crossing_integrates_only_hot_triangle():
    assert trapezoid_above(6, 10, 2, 8) == (1, 1)
    assert trapezoid_above(10, 6, 2, 8) == (1, 1)


def test_exact_threshold_is_no_excursion():
    assert trapezoid_above(8, 8, 3, 8) == (0, 0)


def test_hot_windows_split_at_handover_without_double_count():
    dose = temperature_dossier(shipment(), tape([7, 9, 11]), TemperatureContract())
    assert [p.degree_hours for p in dose.doses] == [0.25, 2]
    assert dose.degrees == 2.25
    assert probable_custody(dose) == "运岭"


def test_unlogged_transport_does_not_become_zero_risk():
    dose = temperature_dossier(shipment(), None, TemperatureContract())
    assert dose.observed == 0 and dose.disputed
    assert probable_custody(dose) is None


def test_disputed_coverage_blocks_single_carrier_attribution():
    dose = temperature_dossier(shipment(), tape([9, 11]), TemperatureContract())
    assert dose.degrees == 2
    assert dose.observed == 0.5 and dose.disputed
    assert probable_custody(dose) is None


def test_equal_dose_across_two_carriers_is_unassigned():
    dose = temperature_dossier(shipment(), tape([10, 10, 10]), TemperatureContract())
    assert dose.main_dose_share == 0.5 and probable_custody(dose) is None


def test_invalid_contract_prevents_run():
    with pytest.raises(ValueError):
        TemperatureContract(min_coverage=1.3)
