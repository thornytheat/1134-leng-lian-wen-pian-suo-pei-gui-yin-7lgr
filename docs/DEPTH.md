# 冷链温偏索赔归因的业务深度

AI/ML / 传统ML

## 功能模块

| 模块 | 职责 | 使用的计算或裁决 | 核心文件 | 独立测试 |
|---|---|---|---|---|
| M1 交接扫描 | 交接扫描 | UTC 半开承运时段和同版冲突隔离 | `src/coldroute/handoff_scans/contracts.py` `src/coldroute/handoff_scans/engine.py` `src/coldroute/handoff_scans/service.py` | `tests/test_handoff_scans.py` |
| M2 传感间隙 | 传感间隙 | 温标归一和冲突探头禁插值 | `src/coldroute/logger_gaps/contracts.py` `src/coldroute/logger_gaps/engine.py` `src/coldroute/logger_gaps/service.py` | `tests/test_logger_gaps.py` |
| M3 温偏剂量 | 温偏剂量 | 按承运时段切割线性积分 | `src/coldroute/thermal_exposure/contracts.py` `src/coldroute/thermal_exposure/engine.py` `src/coldroute/thermal_exposure/service.py` | `tests/test_thermal_exposure.py` |
| M4 责任分类 | 责任分类 | 共享方差朴素贝叶斯与 Platt 调整 | `src/coldroute/liability_model/contracts.py` `src/coldroute/liability_model/engine.py` `src/coldroute/liability_model/service.py` | `tests/test_liability_model.py` |
| M5 索赔排队 | 索赔排队 | 临期优先、15 分钟粒度控制 | `src/coldroute/claim_triage/contracts.py` `src/coldroute/claim_triage/engine.py` `src/coldroute/claim_triage/service.py` | `tests/test_claim_triage.py` |
| M6 证据送审 | 证据送审 | 按运单逐笔守恒与凭证指纹 | `src/coldroute/carrier_dossier/contracts.py` `src/coldroute/carrier_dossier/engine.py` `src/coldroute/carrier_dossier/service.py` | `tests/test_carrier_dossier.py` |

## 边界与证据

| 编号 | 触发条件 | 风险 | 处理规则 | 位置 | 验证 |
|---|---|---|---|---|---|
| TRAP-23 | 交接精确到截点 | 产生错误的业务记录或评分 | 半开时段只归属一次 | `src/coldroute/handoff_scans/engine.py` | `tests/test_handoff_scans.py::test_half_open_handoff_assigns_boundary_to_next_carrier` |
| TRAP-14 | 同一运段同版冲突 | 产生错误的业务记录或评分 | 按运单保留歧义 | `src/coldroute/handoff_scans/engine.py` | `tests/test_handoff_scans.py::test_conflicting_equal_versions_wait_for_original_document` |
| TRAP-42 | 追加未成熟判决 | 产生错误的业务记录或评分 | 所有参数保持稳定 | `src/coldroute/liability_model/engine.py` | `tests/test_liability_model.py::test_after_cutoff_claim_cannot_change_any_fit_parameters` |
| TRAP-31 | 极端对数比 | 产生错误的业务记录或评分 | 递减指数避免上溢 | `src/coldroute/liability_model/engine.py` | `tests/test_liability_model.py::test_negative_logits_do_not_overflow` |
| TRAP-32 | 覆盖率与占比为常数 | 产生错误的业务记录或评分 | 中心化并设置最小方差尺度 | `src/coldroute/liability_model/engine.py` | `tests/test_liability_model.py::test_constant_coverage_and_concentration_keep_finite_scales` |
| TRAP-44 | 分布外样本 | 产生错误的业务记录或评分 | 不给出校准概率 | `src/coldroute/liability_model/engine.py` | `tests/test_liability_model.py::test_extreme_outside_range_is_abstained` |
| TRAP-43 | 留出集全负类 | 产生错误的业务记录或评分 | 保留空召回并对比 Brier | `src/coldroute/liability_model/engine.py` | `tests/test_liability_model.py::test_all_negative_recall_is_not_zero_or_falsely_perfect` |
| TRAP-19 | 临期且待补证 | 产生错误的业务记录或评分 | 先防止申诉失效 | `src/coldroute/claim_triage/engine.py` | `tests/test_claim_triage.py::test_expiring_claim_precedes_missing_evidence_independent_of_order` |
| TRAP-54 | 证据版本改变 | 产生错误的业务记录或评分 | 拒绝以旧指纹复用证据 | `src/coldroute/carrier_dossier/engine.py` | `tests/test_carrier_dossier.py::test_renumbering_policy_rekeys_evidence` |
