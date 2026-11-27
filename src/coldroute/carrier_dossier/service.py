from .engine import apportioned, compile_dossier


def evidence(dossier, trips):
    return {
        "title": "证据送审",
        "summary": f"可核查 {dossier.usable_trips} 票，累计 {dossier.total_degree_hours:.3f} 度时",
        "records": [
            {
                "运单": line.waybill,
                "主要承运商": line.carrier,
                "归因状态": line.flag,
                "覆盖率": round(line.coverage, 4),
                "剂量": round(line.degrees, 4),
                "凭证指纹": line.trace_id,
            }
            for line in dossier.lines
        ],
        "承运商剂量": apportioned(trips),
        "整理方": dossier.operator,
    }


from ..carrier_appeals.engine import __getattr__  # noqa: E402,F401
