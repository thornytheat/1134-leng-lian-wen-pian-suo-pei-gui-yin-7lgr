from .contracts import TemperatureContract
from .engine import probable_custody, safety_summary, temperature_dossier


def evaluate(manifest, tapes, contract=TemperatureContract()):
    return tuple(
        temperature_dossier(item, tapes.get(item.waybill), contract)
        for item in manifest.items
    )


def evidence(trips):
    records = []
    for trip in trips:
        for part in trip.doses:
            records.append(
                {
                    "运单": trip.waybill,
                    "承运商": part.carrier,
                    "承运段": part.leg,
                    "采样覆盖": round(part.coverage, 3),
                    "超标小时": round(part.above_hours, 3),
                    "温偏剂量": round(part.degree_hours, 3),
                }
            )
    return {
        "title": "温偏剂量",
        "summary": f"累计 {sum(t.degrees for t in trips):.2f} 度时",
        "records": records,
        "disputed": [trip.waybill for trip in trips if trip.disputed],
    }
