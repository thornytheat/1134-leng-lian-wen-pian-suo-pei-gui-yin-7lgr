from datetime import date
from dataclasses import replace
import pytest
from coldroute.liability_model.contracts import ClosedClaim
from coldroute.liability_model.engine import (
    error_statistics,
    fit,
    predict,
    sigmoid,
    fit_calibration,
)

CUT = date(2026, 11, 5)
SPLIT = date(2026, 10, 3)


def sample():
    rows = []
    for i in range(1, 9):
        start = date(2026, 9, i) if i < 6 else date(2026, 10, i)
        rows.append(
            ClosedClaim(
                str(i),
                start,
                start.replace(day=start.day + 1),
                (i, 0.9, 0.6, 8 + i),
                i % 2 == 0,
            )
        )
    return rows


def test_negative_logits_do_not_overflow():
    # TRAP-31
    assert sigmoid(-1500) == 0 and sigmoid(1500) == 1


def test_after_cutoff_claim_cannot_change_any_fit_parameters():
    # TRAP-42
    items = sample()
    model = fit(items, SPLIT, CUT)
    amended = replace(
        items[-1],
        filing="open-3",
        decided_on=date(2026, 11, 7),
        vector=(99, 0.9, 0.6, 98),
    )
    assert fit([*items, amended], SPLIT, CUT) == model


def test_constant_coverage_and_concentration_keep_finite_scales():
    # TRAP-32
    model = fit(sample(), SPLIT, CUT)
    assert model.scale[1:3] == (0.000001, 0.000001)
    assert 0 < predict(model, (4, 0.9, 0.6, 12)).probability < 1


def test_extreme_outside_range_is_abstained():
    # TRAP-44
    model = fit(sample(), SPLIT, CUT)
    anomaly = predict(model, (111, 0.9, 0.6, 15))
    assert anomaly.probability is None and anomaly.distance > 3.2


def test_disputed_evidence_is_not_scored_even_within_distribution():
    model = fit(sample(), SPLIT, CUT)
    assert predict(model, (4, 0.9, 0.6, 12), True).status == "温偏证据不足"


def test_all_negative_recall_is_not_zero_or_falsely_perfect():
    # TRAP-43
    score = error_statistics([(0.2, False), (0.1, False), (None, True)])
    assert score["命中率"] == 1 and score["召回率"] is None and score["评估笔数"] == 2


def test_platt_fit_preserves_order_and_calibration_prior():
    slope, intercept = fit_calibration([(1, False)] * 7 + [(1, True)])
    assert slope >= 0 and sigmoid(slope + intercept) < sigmoid(1)


def test_train_without_both_outcomes_is_rejected():
    with pytest.raises(ValueError):
        fit([replace(row, upheld=False) for row in sample()], SPLIT, CUT)
