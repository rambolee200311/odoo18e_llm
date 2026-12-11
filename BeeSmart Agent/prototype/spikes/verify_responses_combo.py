"""验证 Responses Conversation、Function Calling 与 Hosted CI 的真实组合。"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook, load_workbook


MODEL = "gpt-6-luna"
OUTPUT_DIR = Path("BeeSmart Agent/prototype/evidence")


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fixture_records():
    """返回纯合成的 ORM 工具响应样本，不读取任何客户业务数据。"""
    return [
        {"sku": "BS-DEMO-001", "product": "Sample cable", "on_hand": 12, "zone": "A-01"},
        {"sku": "BS-DEMO-002", "product": "Sample adapter", "on_hand": 7, "zone": "A-02"},
        {"sku": "BS-DEMO-003", "product": "Sample carton", "on_hand": 4, "zone": "B-01"},
    ]


def _make_template() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventory"
    sheet["A1"] = "BeeSmart Demo Inventory"
    sheet.append([])
    sheet.append(["SKU", "Product", "On hand", "Zone"])
    sheet["C4"] = "=SUM(C5:C7)"
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def _response_files(response):
    files = []
    containers = set()
    call_ids = []
    for item in _get(response, "output", []) or []:
        if _get(item, "type") == "code_interpreter_call":
            container_id = _get(item, "container_id")
            if container_id:
                containers.add(container_id)
            call_id = _get(item, "id")
            if call_id:
                call_ids.append(call_id)
        if _get(item, "type") != "message":
            continue
        for content in _get(item, "content", []) or []:
            for annotation in _get(content, "annotations", []) or []:
                if _get(annotation, "type") == "container_file_citation":
                    file_id = _get(annotation, "file_id")
                    filename = _get(annotation, "filename")
                    container_id = _get(annotation, "container_id")
                    if file_id and filename:
                        files.append((file_id, filename))
                    if container_id:
                        containers.add(container_id)
    return files, call_ids, containers


def run(env):
    """使用 Odoo 中已有 OpenAI 配置执行一次合成数据组合验证。"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    provider = env["llm.provider"].search([("service", "=", "openai")], limit=1)
    if not provider or not provider.api_key:
        raise RuntimeError("openai_provider_not_configured")

    client = provider.openai_get_client().with_options(timeout=180, max_retries=0)
    started = time.monotonic()
    uploaded_ids = []
    container_id = None
    conversation_id = None
    receipt = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_requested": MODEL,
        "provider_label": provider.display_name,
        "data_classification": "synthetic_only",
        "checks": {},
        "cleanup": {},
    }
    try:
        conversation = client.conversations.create()
        conversation_id = _get(conversation, "id")
        receipt["conversation_id"] = conversation_id

        function = {
            "type": "function",
            "name": "read_demo_inventory",
            "description": "Read the complete synthetic inventory fixture for this API integration check.",
            "parameters": {
                "type": "object",
                "properties": {"scope": {"type": "string"}},
                "required": ["scope"],
                "additionalProperties": False,
            },
            "strict": True,
        }
        function_response = client.responses.create(
            model=MODEL,
            conversation=conversation_id,
            input="Call read_demo_inventory for the full demo scope.",
            tools=[function],
            tool_choice="required",
            max_output_tokens=1200,
        )
        receipt["function_response_id"] = _get(function_response, "id")
        receipt["function_request_id"] = _get(function_response, "_request_id")
        receipt["function_actual_model"] = _get(function_response, "model")
        calls = [
            item for item in (_get(function_response, "output", []) or [])
            if _get(item, "type") == "function_call"
            and _get(item, "name") == "read_demo_inventory"
        ]
        if _get(function_response, "status") != "completed" or len(calls) != 1:
            raise RuntimeError("function_call_not_completed")
        call = calls[0]
        records = _fixture_records()
        tool_output = json.dumps(
            {"records": records, "record_count": len(records)},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        receipt["checks"]["function_call"] = {
            "status": "passed",
            "call_id": _get(call, "call_id"),
            "record_count": len(records),
        }

        dataset_bytes = json.dumps(
            {"records": records},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        template_bytes = _make_template()
        dataset_file = client.files.create(
            file=("dataset.json", BytesIO(dataset_bytes), "application/json"),
            purpose="user_data",
        )
        template_file = client.files.create(
            file=("template.xlsx", BytesIO(template_bytes), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            purpose="user_data",
        )
        dataset_id = _get(dataset_file, "id")
        template_id = _get(template_file, "id")
        if not dataset_id or not template_id:
            raise RuntimeError("input_file_upload_failed")
        uploaded_ids.extend([dataset_id, template_id])
        receipt["input_files"] = {
            "dataset": {"file_id": dataset_id, "bytes": len(dataset_bytes), "sha256": _sha(dataset_bytes)},
            "template": {"file_id": template_id, "bytes": len(template_bytes), "sha256": _sha(template_bytes)},
        }

        interpreter_response = client.responses.create(
            model=MODEL,
            conversation=conversation_id,
            input=[
                {
                    "type": "function_call_output",
                    "call_id": _get(call, "call_id"),
                    "output": tool_output,
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "Use the full dataset.json records and edit template.xlsx in the mounted files. "
                                "Preserve A1 and the existing headers. Fill all three inventory rows below the "
                                "headers, and preserve the existing formula in C4. Use the Code Interpreter and "
                                "return the edited workbook as an .xlsx file."
                            ),
                        }
                    ],
                },
            ],
            tools=[
                {
                    "type": "code_interpreter",
                    "container": {
                        "type": "auto",
                        "memory_limit": "1g",
                        "file_ids": [dataset_id, template_id],
                    },
                }
            ],
            tool_choice="required",
            max_output_tokens=4000,
        )
        receipt["ci_response_id"] = _get(interpreter_response, "id")
        receipt["ci_request_id"] = _get(interpreter_response, "_request_id")
        receipt["actual_model"] = _get(interpreter_response, "model")
        receipt["usage"] = _get(interpreter_response, "usage")
        files, call_ids, containers = _response_files(interpreter_response)
        receipt["ci_tool_call_ids"] = call_ids
        if len(containers) == 1:
            container_id = next(iter(containers))
        if _get(interpreter_response, "status") != "completed":
            raise RuntimeError("code_interpreter_response_not_completed")
        if len(files) != 1 or not container_id:
            receipt["ci_output_files_found"] = len(files)
            receipt["ci_container_count"] = len(containers)
            raise RuntimeError("code_interpreter_output_file_missing_or_ambiguous")

        output_file_id, output_filename = files[0]
        stream_factory = client.containers.files.content.with_streaming_response
        with stream_factory.retrieve(output_file_id, container_id=container_id, timeout=180) as download:
            output_bytes = b"".join(download.iter_bytes(chunk_size=64 * 1024))
            download_request_id = _get(download, "request_id")
        if not output_bytes:
            raise RuntimeError("empty_output_file")

        workbook = load_workbook(BytesIO(output_bytes), data_only=False)
        sheet = workbook["Inventory"] if "Inventory" in workbook.sheetnames else workbook.active
        actual = [tuple(sheet.cell(row=row, column=column).value for column in range(1, 5)) for row in range(5, 8)]
        expected = [(r["sku"], r["product"], r["on_hand"], r["zone"]) for r in records]
        checks = {
            "title_preserved": sheet["A1"].value == "BeeSmart Demo Inventory",
            "headers_preserved": [sheet.cell(3, col).value for col in range(1, 5)] == ["SKU", "Product", "On hand", "Zone"],
            "formula_preserved": sheet["C4"].value == "=SUM(C5:C7)",
            "rows_match_fixture": actual == expected,
        }
        receipt["checks"]["workbook"] = checks
        receipt["output_file"] = {
            "file_id": output_file_id,
            "filename": output_filename,
            "bytes": len(output_bytes),
            "sha256": _sha(output_bytes),
            "download_request_id": download_request_id,
        }
        evidence_path = OUTPUT_DIR / "api-combo-luna-output.xlsx"
        evidence_path.write_bytes(output_bytes)
        receipt["output_file"]["local_evidence_path"] = str(evidence_path)
        receipt["checks"]["overall"] = "passed" if all(checks.values()) else "failed"
        receipt["duration_seconds"] = round(time.monotonic() - started, 3)
        return receipt
    except Exception as exc:
        # 不把 SDK 异常正文写入证据，以免混入请求内容或凭据。
        receipt["error"] = {
            "category": type(exc).__name__,
            "http_status": _get(exc, "status_code"),
            "provider_code": _get(exc, "code"),
        }
        receipt["duration_seconds"] = round(time.monotonic() - started, 3)
        return receipt
    finally:
        if container_id:
            try:
                client.containers.delete(container_id)
                receipt["cleanup"]["container"] = "deleted"
            except Exception:
                receipt["cleanup"]["container"] = "delete_failed"
        for file_id in uploaded_ids:
            try:
                client.files.delete(file_id)
                receipt["cleanup"].setdefault("input_files", []).append({"file_id": file_id, "status": "deleted"})
            except Exception:
                receipt["cleanup"].setdefault("input_files", []).append({"file_id": file_id, "status": "delete_failed"})
        if conversation_id:
            try:
                client.conversations.delete(conversation_id)
                receipt["cleanup"]["conversation"] = "deleted"
            except Exception:
                receipt["cleanup"]["conversation"] = "delete_failed_or_unsupported"
        receipt["duration_seconds"] = round(time.monotonic() - started, 3)
        (OUTPUT_DIR / "api-combo-luna.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
