# 冷链温偏索赔归因

面向冷链理赔的本地工作台。内置业务样例覆盖冷链运单温偏分类、接驳归因与索赔复核。样例采用确定性构造，适合复现实验和核查边界行为。

## 启动

```sh
docker compose up --build -d
```

打开 `http://127.0.0.1:18213/` 查看索赔复核队列。左侧六个入口可展开运行证据。调整「理赔复核时段（档）」，点击「重算索赔」比较处置结果。结束后执行 `docker compose down --remove-orphans`。

## 独立业务模块

- 交接扫描 `handoff_scans`
- 传感间隙 `logger_gaps`
- 温偏剂量 `thermal_exposure`
- 责任分类 `liability_model`
- 索赔排队 `claim_triage`
- 证据送审 `carrier_dossier`
- 承运商申诉回执 `carrier_appeals`

## 申诉回执

`POST /api/appeal-receipts` 接收 `{"appeals": [...]}`，按申诉号幂等出具现行回执。缺失段的可能结果能越过判决边界时返回「挂起补证」，否则返回「驳回申诉/维持原判」。计算只使用 `submitted_at`（或 `as_of`）前已入库的扫描；晚到证据放入 `next_appeal_scans`。同版交接冲突或有效覆盖率低于 72% 时锁定原赔付。同一 `appeal_id` 重算只替换一份现行回执。

## 查看运行结果

- `GET /api/overview` 返回默认运行及其指纹。
- `POST /api/scenario` 接收 `{"capacity": 3}`。入口接受 1–100 的整数，应用样例时使用该业务额度。
- `GET /api/stages/carrier_dossier` 查看该环节的独立证据，支持 `?capacity=3`。

```sh
docker compose exec -T app python -m coldroute.delivery evaluate --capacity 3
docker compose exec -T app pytest -q
```

数据和模型约定见 [业务契约](docs/SPEC.md)。模块、例外规则与验证入口见 [业务深度](docs/DEPTH.md)。
