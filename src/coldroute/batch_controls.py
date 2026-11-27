from .handoff_scans import diagnostics as handoff_scans
from .logger_gaps import diagnostics as logger_gaps
from .thermal_exposure import diagnostics as thermal_exposure
from .liability_model import diagnostics as liability_model
from .claim_triage import diagnostics as claim_triage
from .carrier_dossier import diagnostics as carrier_dossier
from .carrier_appeals import *  # noqa: F401,F403
from .carrier_appeals.engine import __getattr__  # noqa: F401

PROJECTIONS = (
    handoff_scans,
    logger_gaps,
    thermal_exposure,
    liability_model,
    claim_triage,
    carrier_dossier,
)
TITLES = (
    "承运时长偏移",
    "探头盲区",
    "分段暴露",
    "历史分布支持",
    "复核用时",
    "可用日志覆盖",
)


def annotate(stages):
    if len(stages) != len(PROJECTIONS):
        raise ValueError("业务诊断与运行阶段数量不一致")
    enriched = []
    for stage, implementation, title in zip(stages, PROJECTIONS, TITLES, strict=True):
        diagnostics = implementation.report(stage)
        enriched.append({**stage, "诊断": {**diagnostics, "标题": title}})
    return enriched
