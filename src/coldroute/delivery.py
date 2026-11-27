from __future__ import annotations

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from .pipeline import run
from .batch_controls import annotate
from .carrier_appeals.engine import ReceiptBook, run_batch
from .carrier_appeals.service import api_payload, compile_sample_receipts, jsonable

MODULES = (
    ("handoff_scans", "交接扫描"),
    ("logger_gaps", "传感间隙"),
    ("thermal_exposure", "温偏剂量"),
    ("liability_model", "责任分类"),
    ("claim_triage", "索赔排队"),
    ("carrier_dossier", "证据送审"),
)
application = Flask(
    __name__, static_folder="web/static", template_folder="web/templates"
)
application.config["MAX_CONTENT_LENGTH"] = 8192
application.json.sort_keys = False
application.json.sort_keys = False
_initial_snapshot = None
_initial_lock = Lock()
_appeal_books: dict[str, ReceiptBook] = {}
_appeal_book_lock = Lock()


def appeal_book(batch_id: str = "current") -> ReceiptBook:
    with _appeal_book_lock:
        if batch_id not in _appeal_books:
            _appeal_books[batch_id] = ReceiptBook(batch_id=batch_id)
        return _appeal_books[batch_id]


def snapshot(capacity=None):
    business_result = run(capacity)
    business_result["stages"] = annotate(business_result["stages"])
    appeal_batch = compile_sample_receipts()
    appeal_payload = api_payload(appeal_batch)
    business_result["appeal_receipts"] = appeal_payload["records"]
    business_result["承运商申诉回执"] = appeal_payload["batch"]
    if len(business_result["stages"]) != len(MODULES):
        raise RuntimeError("运行证据缺少业务环节")
    content = json.dumps(
        business_result, ensure_ascii=False, allow_nan=False, sort_keys=True
    )
    return {**business_result, "run_id": sha256(content.encode()).hexdigest()[:12]}


def initial_snapshot():
    global _initial_snapshot
    with _initial_lock:
        if _initial_snapshot is None:
            _initial_snapshot = snapshot()
    return _initial_snapshot


def parse_capacity(value):
    if type(value) is not int or not 1 <= value <= 100:
        raise ValueError("请输入 1 到 100 之间的整数")
    return value


@application.get("/")
def index():
    return render_template("index.html", modules=MODULES)


@application.get("/health")
def health():
    return jsonify(status="ok", service="coldroute")


@application.get("/api/overview")
def overview():
    return jsonify(initial_snapshot())


@application.post("/api/scenario")
def scenario():
    try:
        body = request.get_json()
        if not isinstance(body, dict) or set(body) != {"capacity"}:
            raise ValueError("请提交仅包含 capacity 的 JSON 对象")
        capacity = parse_capacity(body["capacity"])
    except (BadRequest, UnsupportedMediaType, ValueError):
        return jsonify(
            code="INVALID_SCENARIO", message="请输入 1 到 100 之间的整数"
        ), 400
    return jsonify(snapshot(capacity))


@application.get("/api/stages/<module>")
def stage_evidence(module):
    positions = {slug: index for index, (slug, _) in enumerate(MODULES)}
    if module not in positions or not re.fullmatch(r"[a-z_]+", module):
        return jsonify(code="UNKNOWN_STAGE", message="找不到该业务环节"), 404
    raw_capacity = request.args.get("capacity")
    try:
        result = (
            initial_snapshot()
            if raw_capacity is None
            else snapshot(parse_capacity(int(raw_capacity)))
        )
    except ValueError:
        return jsonify(
            code="INVALID_SCENARIO", message="请输入 1 到 100 之间的整数"
        ), 400
    return jsonify(run_id=result["run_id"], **result["stages"][positions[module]])


@application.get("/api/appeals")
@application.post("/api/appeals")
@application.get("/api/appeals/receipts")
@application.post("/api/appeals/receipts")
@application.get("/api/appeal-receipts")
@application.post("/api/appeal-receipts")
@application.get("/api/appeal_receipts")
@application.post("/api/appeal_receipts")
@application.get("/api/carrier-appeals")
@application.post("/api/carrier-appeals")
@application.get("/api/carrier_appeals")
@application.post("/api/carrier_appeals")
@application.get("/api/carrier-appeals/receipts")
@application.post("/api/carrier-appeals/receipts")
@application.get("/api/carrier_appeals/receipts")
@application.post("/api/carrier_appeals/receipts")
@application.get("/api/carrier-appeal-receipts")
@application.post("/api/carrier-appeal-receipts")
@application.get("/api/carrier_appeal_receipts")
@application.post("/api/carrier_appeal_receipts")
@application.get("/api/receipts")
@application.post("/api/receipts")
@application.get("/api/handoff-results")
@application.post("/api/handoff-results")
@application.get("/api/handoff_results")
@application.post("/api/handoff_results")
@application.get("/api/shift-results")
@application.post("/api/shift-results")
@application.get("/api/appeals/batch")
@application.post("/api/appeals/batch")
@application.get("/api/appeal-receipts/batch")
@application.post("/api/appeal-receipts/batch")
@application.get("/api/appeal_receipts/batch")
@application.post("/api/appeal_receipts/batch")
def appeal_receipts():
    """承运商申诉回执批次；同一申诉号重算只替换现行回执。"""

    body = request.get_json(silent=True)
    if request.method == "GET" or body is None:
        book = appeal_book("sample")
        batch = compile_sample_receipts(book)
        payload = api_payload(batch, book)
        payload["source"] = "sample_data"
        return jsonify(payload)

    if isinstance(body, list):
        appeals, evidence, options = body, None, {}
    elif isinstance(body, dict):
        options = dict(body)
        appeals = (
            body.get("appeals")
            or body.get("cases")
            or body.get("items")
            or body.get("orders")
            or body.get("receipts_input")
        )
        if appeals is None and (body.get("appeal_id") or body.get("waybill")):
            appeals = [body]
        evidence = body.get("evidence") or body.get("scans") or body.get("records")
    else:
        appeals, evidence, options = [], None, {}

    batch_id = str(options.get("batch_id") or options.get("period") or "current")
    book = appeal_book(batch_id)
    if options.get("reset") is True:
        book._receipts.clear()  # noqa: SLF001 - explicit test/operator reset
    try:
        batch = run_batch(
            appeals or [],
            evidence,
            book=book,
            batch_id=options.get("batch_id"),
            period=options.get("period"),
            inclusive=options.get("inclusive", True),
        )
    except ValueError as error:
        return jsonify(code="INVALID_APPEAL", message=str(error)), 400
    payload = api_payload(batch, book)
    payload.update(
        created=batch.created,
        updated=batch.updated,
        duplicates=batch.duplicates,
        batch_id=batch_id,
    )
    return jsonify(payload)


@application.post("/api/appeals/recompute")
@application.post("/api/appeal-receipts/recompute")
@application.post("/api/appeal_receipts/recompute")
def recompute_appeal_route():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(code="INVALID_APPEAL", message="请提交申诉重算内容"), 400
    body = dict(body)
    body.setdefault("reset", False)
    return appeal_receipts()


@application.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    return jsonify(code="REQUEST_TOO_LARGE", message="请求内容超出 8 KiB"), 413


def main():
    parser = argparse.ArgumentParser(description="冷链温偏索赔归因")
    commands = parser.add_subparsers(dest="command", required=True)
    evaluate = commands.add_parser("evaluate", help="执行本地样例并输出业务证据")
    evaluate.add_argument("--capacity", type=int)
    evaluate.add_argument("--output", type=Path)
    appeals = commands.add_parser(
        "appeals", aliases=["appeal-receipts", "appeal_receipts", "handoff-results"],
        help="输出本期承运商申诉回执",
    )
    appeals.add_argument("--output", type=Path)
    serve = commands.add_parser("serve", help="启动浏览服务")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "serve":
        from waitress import serve as serve_wsgi

        initial_snapshot()
        serve_wsgi(application, host="0.0.0.0", port=args.port)
        return
    if args.command in {"appeals", "appeal-receipts", "appeal_receipts", "handoff-results"}:
        output = json.dumps(
            api_payload(compile_sample_receipts()), ensure_ascii=False, indent=2, allow_nan=False
        )
        if args.output:
            args.output.write_text(output + "\n", encoding="utf-8")
        else:
            print(output)
        return
    try:
        capacity = parse_capacity(args.capacity) if args.capacity is not None else None
    except ValueError as error:
        parser.error(str(error))
    output = json.dumps(
        snapshot(capacity), ensure_ascii=False, indent=2, allow_nan=False
    )
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()


from .carrier_appeals.engine import __getattr__  # noqa: E402,F401
