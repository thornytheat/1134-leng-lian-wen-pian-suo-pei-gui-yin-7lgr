import pytest
from coldroute.logger_gaps.engine import assemble, celsius, series_for_window
from coldroute.logger_gaps.service import evidence
from coldroute.handoff_scans.engine import timestamp


def point(hour, temp, logger="T05", scale="C"):
    return {
        "at": f"2026-11-05T{hour:02d}:00:00Z",
        "temperature": temp,
        "scale": scale,
        "logger": logger,
    }


def test_gap_at_strict_limit_uses_declared_policy():
    rows = [point(4, 2), point(5, 6)]
    assert assemble(rows, 1).trusted_hours == 1
    assert assemble(rows, 0.999).blind_hours == 1


def test_conflicting_loggers_break_interpolation():
    rows = [point(4, 2), point(5, 6), point(5, 9, "T06"), point(6, 7)]
    tape = assemble(rows, gap_hours=5)
    assert tape.blind_hours == 2
    assert len(tape.conflicts) == 1


def test_unit_conversion_preserves_celsius_ties():
    assert celsius(41, "F") == 5
    assert assemble([point(4, 41, scale="F"), point(4, 5)]).readings[0].celsius == 5


def test_window_split_interpolates_boundary_temperature():
    tape = assemble([point(4, 2), point(5, 6)])
    t = timestamp("2026-11-05T04:30:00Z")
    slices = series_for_window(tape, t, timestamp("2026-11-05T05:00:00Z"))
    assert slices[0].hours == 0.5 and slices[0].start_temp == 4


def test_no_interpolation_outside_logged_range():
    tape = assemble([point(4, 2)])
    assert (
        series_for_window(
            tape, timestamp("2026-11-05T00:00:00Z"), timestamp("2026-11-05T15:00:00Z")
        )
        == ()
    )


def test_nonfinite_values_are_isolated():
    tape = assemble([point(4, "NaN"), point(5, 3)])
    assert tape.rejection_count == 1
    assert evidence({"C": tape})["records"][0]["异常读数"] == 1


def test_reversal_and_exact_duplicates_are_idempotent():
    originals = [point(4, 3), point(5, 4), point(6, 7)]
    assert assemble(originals) == assemble([*originals[::-1], originals[0]])
    with pytest.raises(ValueError):
        celsius(4, "K")
