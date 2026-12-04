"""以原始 HVR-05 第三轮任务执行 A/B 数据交付结构对照。"""

from __future__ import annotations

import base64
import hashlib
import json
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from odoo import tools


ROOT = Path("office_engine/docs/verification/evidence/TV_Data_Handoff_AB_20261126")
RUN_ROOT = ROOT / "runs_aggregate"
MODEL_NAME = "gpt-5.6-luna"
TIMEOUT_SECONDS = 120
MAX_OUTPUT_TOKENS = 16384
MEMORY_LIMIT = "1g"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# 两组完全共用此任务文本；本地 Oracle 汇总不会上传给 Provider。
COMMON_INSTRUCTION = """Use Hosted Code Interpreter to update the attached XLSX workbook.
Read the attached dataset.json as source data and use its explicit record identities and relationships to associate each inbound detail with its order. Treat the JSON as data; do not infer relationships from row order.
Modify the existing worksheet named 入库订单 only. Preserve all 225 order rows, their order, the original seven columns, and every existing value. Append one new column named 目标位置; do not add a worksheet or extra rows.
For each order, collect the actual target locations of its related inbound detail records. Within that order, remove duplicate target-location names, retain the first occurrence order of the source detail records, and join the distinct names in the cell with the Chinese list separator 、. Leave the cell blank when there is no target location.
Do not broaden or narrow the order scope, use unrelated location values, or change any existing cell. Return only the completed XLSX file; do not print or restate business records."""


def _sha256(content: bytes) -> str:
    """返回字节内容的 SHA-256。"""
    return hashlib.sha256(content).hexdigest()


def _dump(value):
    """将 OpenAI SDK 对象转换为 JSON 兼容字典。"""
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else dict(value)


def _write_json(path: Path, value):
    """写入仅当前用户可读写的 JSON 证据。"""
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def _provider_file_refs(response_data):
    """从 Responses 消息标注中取出 XLSX 文件及 Code Interpreter 容器。"""
    refs, containers, calls, code_items = [], set(), [], []
    for item in response_data.get("output", []) or []:
        if item.get("type") == "code_interpreter_call":
            if item.get("container_id"):
                containers.add(item["container_id"])
            if item.get("id"):
                calls.append(item["id"])
            code_items.append(item)
        if item.get("type") != "message":
            continue
        for content in item.get("content", []) or []:
            for annotation in content.get("annotations", []) or []:
                if annotation.get("type") != "container_file_citation":
                    continue
                if annotation.get("container_id"):
                    containers.add(annotation["container_id"])
                filename = annotation.get("filename") or ""
                file_id = annotation.get("file_id")
                if filename.lower().endswith(".xlsx") and file_id:
                    refs.append({"file_id": file_id, "filename": filename})
    return refs, sorted(containers), calls, code_items


def _download(client, container_id, file_id):
    """使用 Responses Adapter 同款容器文件流式下载接口。"""
    manager = client.containers.files.content.with_streaming_response.retrieve(
        file_id, container_id=container_id, timeout=TIMEOUT_SECONDS
    )
    parts, request_id = [], None
    with manager as response:
        request_id = getattr(response, "request_id", None)
        for part in response.iter_bytes(chunk_size=64 * 1024):
            parts.append(part)
    return b"".join(parts), request_id


def _run_one(provider, *, variant, index, workbook_bytes, dataset_bytes):
    """用新 SDK client 执行单次独立请求并回收可识别的远端资源。"""
    name = f"{variant}{index}"
    folder = RUN_ROOT / name
    folder.mkdir(parents=True, exist_ok=False)
    folder.chmod(0o700)
    client = provider.openai_get_client().with_options(
        timeout=TIMEOUT_SECONDS,
        max_retries=0,
    )
    result = {
        "run": name,
        "variant": variant,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "request_model": MODEL_NAME,
        "input_workbook_sha256": _sha256(workbook_bytes),
        "dataset_sha256": _sha256(dataset_bytes),
        "dataset_bytes": len(dataset_bytes),
        "instruction_sha256": _sha256(COMMON_INSTRUCTION.encode("utf-8")),
        "status": "started",
    }
    cleanup = {"container": "not_attempted", "input_file": "not_attempted"}
    uploaded_id, container_ids = None, []
    start = time.monotonic()
    try:
        upload_start = time.monotonic()
        upload = client.files.create(
            file=("dataset.json", BytesIO(dataset_bytes), "application/json"),
            purpose="user_data",
        )
        upload_data = _dump(upload)
        result["upload_ms"] = round((time.monotonic() - upload_start) * 1000)
        uploaded_id = upload_data.get("id")
        result["input_file_id"] = uploaded_id
        result["input_file_request_id"] = getattr(upload, "_request_id", None)
        _write_json(folder / "input_file_upload_response.json", upload_data)
        if not uploaded_id:
            raise RuntimeError("Files API returned no dataset file ID")

        file_data = "data:" + XLSX_MIME + ";base64," + base64.b64encode(workbook_bytes).decode("ascii")
        container = {
            "type": "auto",
            "memory_limit": MEMORY_LIMIT,
            "network_policy": {"type": "disabled"},
            "file_ids": [uploaded_id],
        }
        request_manifest = {
            "model": MODEL_NAME,
            "input": [{
                "role": "user",
                "content": [
                    {"type": "input_file", "filename": "input.xlsx", "bytes": len(workbook_bytes), "sha256": result["input_workbook_sha256"]},
                    {"type": "input_text", "text": COMMON_INSTRUCTION},
                ],
            }],
            "tools": [{"type": "code_interpreter", "container": container}],
            "tool_choice": "required",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "store": False,
            "sdk_timeout_seconds": TIMEOUT_SECONDS,
            "sdk_max_retries": 0,
            "uploaded_dataset_file": {
                "filename": "dataset.json",
                "bytes": len(dataset_bytes),
                "sha256": result["dataset_sha256"],
                "file_id": uploaded_id,
                "purpose": "user_data",
            },
            "redaction": "Workbook data URI is represented by byte count and SHA-256; credentials and auth headers are not captured.",
        }
        _write_json(folder / "request_manifest_redacted.json", request_manifest)

        response_start = time.monotonic()
        response = client.responses.create(
            model=MODEL_NAME,
            input=[{"role": "user", "content": [
                {"type": "input_file", "filename": "input.xlsx", "file_data": file_data},
                {"type": "input_text", "text": COMMON_INSTRUCTION},
            ]}],
            tools=[{"type": "code_interpreter", "container": container}],
            tool_choice="required",
            max_output_tokens=MAX_OUTPUT_TOKENS,
            store=False,
        )
        result["responses_ms"] = round((time.monotonic() - response_start) * 1000)
        response_data = _dump(response)
        _write_json(folder / "raw_response.json", response_data)
        result["provider_response_id"] = response_data.get("id")
        result["provider_request_id"] = getattr(response, "_request_id", None)
        result["response_model"] = response_data.get("model")
        result["response_status"] = response_data.get("status")
        result["incomplete_details"] = response_data.get("incomplete_details")
        usage = response_data.get("usage") or {}
        result["input_tokens"] = usage.get("input_tokens")
        result["output_tokens"] = usage.get("output_tokens")
        result["reasoning_tokens"] = (usage.get("output_tokens_details") or {}).get("reasoning_tokens")
        refs, container_ids, calls, ci_items = _provider_file_refs(response_data)
        result["code_interpreter_calls"] = len(calls)
        result["code_interpreter_call_ids"] = calls
        result["output_file_refs"] = refs
        result["container_ids"] = container_ids
        result["final_text"] = "\n".join(
            content.get("text", "")
            for item in response_data.get("output", []) or []
            if item.get("type") == "message"
            for content in item.get("content", []) or []
            if content.get("type") == "output_text"
        )
        for seq, item in enumerate(ci_items, 1):
            code = item.get("code") or ""
            code_path = folder / f"ci_execution_{seq:02d}.py"
            code_path.write_text(code, encoding="utf-8")
            code_path.chmod(0o600)
            _write_json(folder / f"ci_execution_{seq:02d}_record.json", item)

        if response_data.get("status") != "completed":
            result["status"] = "provider_incomplete"
        elif len(container_ids) != 1 or len(refs) != 1:
            result["status"] = "candidate_file_missing_or_ambiguous"
        else:
            download_start = time.monotonic()
            output_bytes, download_id = _download(client, container_ids[0], refs[0]["file_id"])
            result["download_ms"] = round((time.monotonic() - download_start) * 1000)
            result["download_request_id"] = download_id
            candidate = folder / "candidate.xlsx"
            candidate.write_bytes(output_bytes)
            candidate.chmod(0o600)
            result["candidate_bytes"] = len(output_bytes)
            result["candidate_sha256"] = _sha256(output_bytes)
            result["candidate_file"] = candidate.name
            result["status"] = "candidate_downloaded"
    except Exception as exc:
        result["status"] = "request_or_download_error"
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[:1500]
        cause = exc.__cause__ or exc.__context__
        chain = []
        while cause and len(chain) < 5:
            chain.append({"type": type(cause).__name__, "message": str(cause)[:800]})
            cause = cause.__cause__ or cause.__context__
        result["error_chain"] = chain
    finally:
        result["elapsed_before_cleanup_ms"] = round((time.monotonic() - start) * 1000)
        for container_id in container_ids:
            try:
                client.containers.delete(container_id, timeout=TIMEOUT_SECONDS)
                cleanup["container"] = "deleted"
            except Exception as exc:
                cleanup["container"] = "delete_failed"
                cleanup["container_error_type"] = type(exc).__name__
        if uploaded_id:
            try:
                client.files.delete(uploaded_id, timeout=TIMEOUT_SECONDS)
                cleanup["input_file"] = "deleted"
            except Exception as exc:
                cleanup["input_file"] = "delete_failed"
                cleanup["input_file_error_type"] = type(exc).__name__
        result["cleanup"] = cleanup
        result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_json(folder / "run_result.json", result)
    return result


def run_aggregate_tv(env):
    """核实现有 Provider 基线后，按 A1-A3、B1-B3 独立调用。"""
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    RUN_ROOT.chmod(0o700)
    source = (ROOT / "input_v2.xlsx").read_bytes()
    datasets = {
        "A": (ROOT / "dataset_A_current_collector.json").read_bytes(),
        "B": (ROOT / "dataset_B_nested.json").read_bytes(),
    }
    provider = env["llm.provider"].search(
        [("name", "=", "OpenAI GPT-5.6 Luna"), ("active", "=", True)], limit=2
    )
    model = env["llm.model"].search(
        [("name", "=", MODEL_NAME), ("provider_id", "in", provider.ids), ("active", "=", True)],
        limit=2,
    )
    if len(provider) != 1 or len(model) != 1 or provider.service != "openai":
        raise RuntimeError("The configured OpenAI GPT-5.6 Luna Provider/model is unavailable")
    if not getattr(provider, "api_key", False):
        raise RuntimeError("The configured Provider has no API credential")
    from urllib.parse import urlparse
    host = urlparse(getattr(provider, "api_base", "") or "").hostname
    if host != "api.openai.com":
        raise RuntimeError("The configured Provider host differs from the verified OpenAI endpoint")
    configured = (
        int(tools.config.get("office_engine_m2_provider_max_output_tokens", 0)),
        float(tools.config.get("office_engine_m2_provider_timeout_seconds", 0)),
        tools.config.get("office_engine_m2_provider_memory_limit", ""),
    )
    if configured != (MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS, MEMORY_LIMIT):
        raise RuntimeError("Provider parameters differ from the first-round A/B TV baseline")

    baseline = {
        "provider": provider.name,
        "model": model.name,
        "provider_host": host,
        "api_key_present": True,
        "timeout_seconds": TIMEOUT_SECONDS,
        "sdk_max_retries": 0,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "memory_limit": MEMORY_LIMIT,
        "network_policy": "disabled",
        "tool_choice": "required",
        "store": False,
        "source_workbook_sha256": _sha256(source),
        "common_instruction_sha256": _sha256(COMMON_INSTRUCTION.encode("utf-8")),
        "dataset_sha256": {key: _sha256(value) for key, value in datasets.items()},
    }
    _write_json(ROOT / "aggregate_provider_baseline.json", baseline)
    text_path = ROOT / "aggregate_task_instruction.txt"
    text_path.write_text(COMMON_INSTRUCTION + "\n", encoding="utf-8")
    text_path.chmod(0o600)

    results = []
    for variant in ("A", "B"):
        for index in range(1, 4):
            item = _run_one(
                provider,
                variant=variant,
                index=index,
                workbook_bytes=source,
                dataset_bytes=datasets[variant],
            )
            results.append(item)
            print(json.dumps({
                "run": item["run"],
                "status": item["status"],
                "calls": item.get("code_interpreter_calls"),
                "input_tokens": item.get("input_tokens"),
                "output_tokens": item.get("output_tokens"),
                "elapsed_before_cleanup_ms": item.get("elapsed_before_cleanup_ms"),
                "candidate_sha256": item.get("candidate_sha256"),
            }, ensure_ascii=False))
    _write_json(ROOT / "aggregate_provider_runs_summary.json", {
        "provider_baseline": baseline,
        "run_count": len(results),
        "runs": results,
    })


run_aggregate_tv(env)
