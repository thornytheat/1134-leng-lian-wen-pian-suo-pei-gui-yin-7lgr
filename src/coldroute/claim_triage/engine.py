from dataclasses import replace
from math import ceil
from .contracts import DeskOrder, ReviewBoard, Status


def label(petition, prediction, trip):
    minutes = ceil(petition.minutes / 15)
    if petition.expiration <= 2:
        issue, priority = "申诉即将失效", 4
    elif trip.disputed or prediction.probability is None:
        issue, priority = "复核链路证据", 3
    elif trip.degrees > 1.5 and prediction.probability >= 0.65:
        issue, priority = "高温偏且支持赔付", 2
    elif trip.degrees > 0.5 or petition.cost_cents >= 500000:
        issue, priority = "温偏或金额超过人工线", 1
    else:
        issue, priority = "剂量及金额低于复核线", 0
    status = Status.STANDBY if priority else Status.ARCHIVE
    return DeskOrder(
        petition, status, None, issue, priority, prediction.probability, minutes
    )


def rank_all(orders):
    return sorted(
        orders,
        key=lambda row: (
            -row.priority,
            row.item.expiration,
            -row.item.cost_cents,
            row.item.waybill,
        ),
    )


def fill_slots(petitions, predictions, trips, available):
    if not 0 <= available <= 100:
        raise ValueError("复核时段超出 0–100")
    if len({row.waybill for row in petitions}) != len(petitions):
        raise ValueError("索赔运单重复")
    profiles = {row.waybill: row for row in trips}
    queue = rank_all(
        label(item, predictions[item.waybill], profiles[item.waybill])
        for item in petitions
    )
    slots = available
    result = []
    cursor = 0
    for order in queue:
        if order.status == Status.ARCHIVE:
            result.append(order)
            continue
        if order.requested_slots <= slots:
            slots -= order.requested_slots
            cursor += 1
            result.append(replace(order, status=Status.ASSIGNED, position=cursor))
        else:
            result.append(order)
    return ReviewBoard(tuple(result), available - slots, available)


def urgency_breakdown(board):
    return {
        priority: sum(row.priority == priority for row in board.orders)
        for priority in range(5)
    }


from ..carrier_appeals.engine import __getattr__  # noqa: E402,F401
