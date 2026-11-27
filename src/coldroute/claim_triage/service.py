from csv import DictReader
from decimal import Decimal
from .contracts import Petition, Status
from .engine import fill_slots, urgency_breakdown


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        return tuple(
            Petition(
                row["waybill"],
                int(Decimal(row["claim_yuan"]) * 100),
                int(row["check_minutes"]),
                int(row["expires_days"]),
            )
            for row in DictReader(source)
        )


def evidence(board):
    return {
        "title": "索赔排队",
        "summary": f"已用 {board.used_slots}/{board.available_slots} 个 15 分钟时段",
        "records": [
            {
                "运单": row.item.waybill,
                "排位": row.position,
                "状态": row.status,
                "理由": row.reason,
                "需档": row.requested_slots,
            }
            for row in board.orders
        ],
        "优先级分布": urgency_breakdown(board),
    }


from ..carrier_appeals.engine import __getattr__  # noqa: E402,F401
