from dataclasses import dataclass

from ..claim_triage.contracts import Status
from ..claim_triage.service import fill_slots


@dataclass(frozen=True)
class DeskProjection:
    allowance: int
    allocated: int
    reviewed_cents: int
    expiring_waiting_cents: int
    idle: int


def project_desk(petitions, forecasts, trips, allowances):
    """Replay review coverage with the same evidence and different staffing."""
    result = []
    for allowance in sorted(set(allowances)):
        board = fill_slots(petitions, forecasts, trips, allowance)
        assigned = [
            record for record in board.orders if record.status == Status.ASSIGNED
        ]
        expiring = [
            record
            for record in board.orders
            if record.status == Status.STANDBY and record.item.expiration <= 2
        ]
        result.append(
            DeskProjection(
                allowance,
                len(assigned),
                sum(record.item.cost_cents for record in assigned),
                sum(record.item.cost_cents for record in expiring),
                allowance - board.used_slots,
            )
        )
    return tuple(result)


def as_records(items):
    return [
        {
            "复核时段": item.allowance,
            "已排运单": item.allocated,
            "已排金额（分）": item.reviewed_cents,
            "临期未排（分）": item.expiring_waiting_cents,
            "空闲时段": item.idle,
        }
        for item in items
    ]
