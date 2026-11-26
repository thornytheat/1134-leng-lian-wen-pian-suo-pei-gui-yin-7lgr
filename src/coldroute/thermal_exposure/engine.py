from math import fsum
from .contracts import CustodyDose, TripDose
from ..logger_gaps.service import series_for_window


def trapezoid_above(first, last, hours, threshold):
    start, finish = first - threshold, last - threshold
    if min(start, finish) >= 0:
        return hours * (start + finish) / 2, hours if max(start, finish) > 0 else 0
    if max(start, finish) <= 0:
        return 0.0, 0.0
    top = max(start, finish)
    crossing = hours * top / abs(start - finish)
    return 0.5 * crossing * top, crossing


def custody(scan, tape, contract):
    duration = (scan.unloaded_at - scan.loaded_at).total_seconds() / 3600
    segments = (
        ()
        if tape is None
        else series_for_window(tape, scan.loaded_at, scan.unloaded_at)
    )
    trusted = tuple(segment for segment in segments if segment.trusted)
    areas = [
        trapezoid_above(s.start_temp, s.end_temp, s.hours, contract.threshold)
        for s in trusted
    ]
    peak = max((max(s.start_temp, s.end_temp) for s in trusted), default=None)
    return CustodyDose(
        scan.carrier,
        scan.truck_leg,
        duration,
        fsum(s.hours for s in trusted),
        fsum(value for value, _ in areas),
        fsum(time for _, time in areas),
        peak,
    )


def temperature_dossier(shipment, tape, contract):
    if not shipment.valid:
        return TripDose(shipment.waybill, (), True, 0, 0, 0)
    portions = tuple(custody(scan, tape, contract) for scan in shipment.scans)
    hours = fsum(segment.hours for segment in portions)
    visible = fsum(segment.observed_hours for segment in portions)
    total = fsum(segment.degree_hours for segment in portions)
    concentration = (
        max((segment.degree_hours / total for segment in portions), default=0)
        if total
        else 0
    )
    coverage = max(0, min(1, visible / hours)) if hours else 0
    return TripDose(
        shipment.waybill,
        portions,
        coverage < contract.min_coverage,
        coverage,
        total,
        concentration,
    )


def probable_custody(doses):
    if doses.disputed or not doses.degrees:
        return None
    winner = max(doses.doses, key=lambda row: (row.degree_hours, -row.leg))
    if winner.degree_hours <= doses.degrees * 0.55:
        return None
    return winner.carrier


def safety_summary(trip):
    return {
        "waybill": trip.waybill,
        "degree_hours": round(trip.degrees, 4),
        "coverage": round(trip.observed, 4),
        "cause_candidate": probable_custody(trip),
        "disputed": trip.disputed,
    }
