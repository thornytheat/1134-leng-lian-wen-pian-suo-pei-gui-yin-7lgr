from coldroute.pipeline import run


def test_real_route_has_evidence_gaps_and_conserves_dose():
    result = run(7)
    assert len(result["rows"]) == 18
    assert result["metrics"]["待核证据"] >= 3
    assert result["metrics"]["累计度时"] > 0
    assert any(row["carrier"] for row in result["rows"])


def test_max_capacity_keeps_attribution_evidence_stable():
    small = run(1)
    large = run(100)
    assert small["stages"][-1] == large["stages"][-1]
    assert small["metrics"]["已用复核时段"] < large["metrics"]["已用复核时段"]
