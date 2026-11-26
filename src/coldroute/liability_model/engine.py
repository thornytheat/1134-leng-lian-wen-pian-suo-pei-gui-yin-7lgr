from math import exp, fsum, log, sqrt
from .contracts import ClaimProbability, Prediction


def sigmoid(x):
    e = exp(-abs(x))
    return 1 / (1 + e) if x >= 0 else e / (1 + e)


def columns(points):
    return tuple(zip(*points, strict=True))


def means(points):
    return tuple(fsum(col) / len(col) for col in columns(points))


def scaled(model, vector):
    return tuple(
        (value - average) / width
        for value, average, width in zip(vector, model.center, model.scale, strict=True)
    )


def evidence_logit(model, values):
    squared_negative = [
        (value - center) ** 2
        for value, center in zip(values, model.mean_dismissed, strict=True)
    ]
    squared_positive = [
        (value - center) ** 2
        for value, center in zip(values, model.mean_upheld, strict=True)
    ]
    return log(model.ratio) + 0.5 * (fsum(squared_negative) - fsum(squared_positive))


def fit(examples, split, cutoff):
    reference = [
        row for row in examples if row.evidence_on < split and row.decided_on <= split
    ]
    adjustment = [
        row for row in examples if split <= row.evidence_on and row.decided_on <= cutoff
    ]
    positives = sum(row.upheld for row in reference)
    if not 0 < positives < len(reference) or not adjustment:
        raise ValueError("判决样本不足，或校准期还未关账")
    points = [row.vector for row in reference]
    center = means(points)
    vectors = columns(points)
    scale = tuple(
        max(sqrt(fsum((x - average) ** 2 for x in col) / len(col)), 0.000001)
        for col, average in zip(vectors, center, strict=True)
    )

    def whiten(point):
        return tuple(
            (x - avg) / stdev
            for x, avg, stdev in zip(point, center, scale, strict=True)
        )

    positive = means([whiten(row.vector) for row in reference if row.upheld])
    negative = means([whiten(row.vector) for row in reference if not row.upheld])
    core = (
        center,
        scale,
        tuple(map(min, vectors)),
        tuple(map(max, vectors)),
        positive,
        negative,
        positives / (len(reference) - positives),
    )
    provisional = ClaimProbability(*core, 0, 1, len(reference), len(adjustment))
    estimates = [
        (max(-16, min(16, evidence_logit(provisional, whiten(row.vector)))), row.upheld)
        for row in adjustment
    ]
    slope, offset = fit_calibration(estimates)
    return ClaimProbability(*core, offset, slope, len(reference), len(adjustment))


def fit_calibration(points):
    slope, offset = 1.0, 0.0
    rate = 0.09 / (1 + max((x * x for x, _ in points), default=1))
    for _ in range(165):
        residual = [(x, sigmoid(slope * x + offset) - outcome) for x, outcome in points]
        slope = max(
            0,
            slope
            - rate
            * (
                fsum(x * error for x, error in residual) / len(points)
                + 0.01 * (slope - 1)
            ),
        )
        offset -= rate * fsum(error for _, error in residual) / len(points)
    return slope, offset


def predict(model, vector, disputed=False, distance_limit=3.2):
    scaled_values = scaled(model, vector)
    raw = evidence_logit(model, scaled_values)
    outside = sqrt(
        fsum(
            (max(low - x, x - high, 0) / width) ** 2
            for x, low, high, width in zip(
                vector, model.lower, model.upper, model.scale, strict=True
            )
        )
    )
    if disputed:
        return Prediction(sigmoid(raw), None, outside, "温偏证据不足")
    if outside > distance_limit:
        return Prediction(sigmoid(raw), None, outside, "历史分布外")
    return Prediction(
        sigmoid(raw),
        sigmoid(
            model.intercept_adjustment
            + model.weight_adjustment * max(-16, min(16, raw))
        ),
        outside,
        "可供复核",
    )


def error_statistics(values):
    accepted = [(p, outcome) for p, outcome in values if p is not None]
    if not accepted:
        return {"评估笔数": 0, "命中率": None, "召回率": None, "Brier": None}
    hits = sum((p >= 0.5) == bool(outcome) for p, outcome in accepted)
    expected = sum(outcome for _, outcome in accepted)
    recovered = sum(p >= 0.5 and outcome for p, outcome in accepted)
    return {
        "评估笔数": len(accepted),
        "命中率": hits / len(accepted),
        "召回率": recovered / expected if expected else None,
        "Brier": fsum((p - outcome) ** 2 for p, outcome in accepted) / len(accepted),
    }
