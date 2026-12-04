"""通过现有 OpenAI Provider 执行数据交付结构 A/B Hosted CI TV。

脚本由 Odoo shell 执行，以读取已配置的 Provider client；每种数据结构独立请求三次。
不调用 Office 编排器、M2 Candidate、产品验证器，也不写入 Odoo 业务记录。
"""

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
MODEL_NAME = "gpt-5.6-luna"
TIMEOUT_SECONDS = 120
MAX_OUTPUT_TOKENS = 16384
MEMORY_LIMIT = "1g"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# 六次调用共用同一段任务文本；A/B 唯一变化是 dataset.json 内部的关系表达结构。
COMMON_INSTRUCTION = """Use Hosted Code Interpreter to update the attached XLSX workbook.
Find the mounted JSON input file whose original filename is dataset.json and read it as data.
Keep the existing worksheet, every existing cell value, and its row order unchanged.
Add a worksheet named 入库明细位置. Create exactly one data row for each detail record represented in the JSON.
The visible columns must be 订单编号, Ref, and 目标位置. Also include hidden identity columns named __office_order_id and __office_detail_id.
Resolve each detail row to its order only through explicit record identities and relationship data in the workbook and JSON; never infer a parent from row order or current sheet alignment.
Do not aggregate or deduplicate detail rows, including when multiple rows share the same target location. Leave the target location blank only when the source detail has no target location.
Return the completed XLSX file. Do not print or restate business records."""


def _sha256(content: bytes) -> str:
    """返回字节内容的 SHA-256。"""
    return hashlib.sha256(content).hexdigest()


def _dump(value):
    """把 SDK 对象转换成 JSON 兼容值。"""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return value
    return json.loads(json.dumps(value, default=str))


def _write_json(path: Path, value):
    """写入 UTF-8 JSON，并限制证据文件为当前用户可读写。"""
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def _get_file_refs(response_dump):
    """从 Responses 输出标注中提取 XLSX 文件和容器标识。"""
    refs = []
    containers = set()
    tool_calls = []
    execution_items = []
    for item in response_dump.get("output", []) or []:
        if item.get("type") == "code_interpreter_call":
            if item.get("container_id"):
                containers.add(item["container_id"])
            if item.get("id"):
                tool_calls.append(item["id"])
            execution_items.append(item)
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
    return refs, sorted(containers), tool_calls, execution_items


def _download_file(client, *, container_id, file_id):
    """按当前 Adapter 的 streamed container-file 接口下载 Provider 文件。"""
    response_manager = client.containers.files.content.with_streaming_response.retrieve(
        file_id,
        container_id=container_id,
        timeout=TIMEOUT_SECONDS,
    )
    chunks = []
    request_id = None
    with response_manager as response:
        request_id = getattr(response, "request_id", None)
        for chunk in response.iter_bytes(chunk_size=64 * 1024):
            chunks.append(chunk)
    return b"".join(chunks), request_id


def _extract_text(response_dump):
    """读取 Responses 最终可见文本；不把缺失文本推断为成功。"""
    parts = []
    for item in response_dump.get("output", []) or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content", []) or []:
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts)


def _run_one(client, *, variant, run_number, workbook_bytes, dataset_bytes, output_root):
    """执行单次 Files API 上传、Responses 请求、XLSX 下载与远端清理。"""
    run_name = f"{variant}{run_number}"
    run_dir = output_root / run_name
    run_dir.mkdir(parents=True, exist_ok=False)
    run_dir.chmod(0o700)
    run_started = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    dataset_sha = _sha256(dataset_bytes)
    workbook_sha = _sha256(workbook_bytes)
    uploaded_file_id = None
    container_ids = []
    cleanup = {"container": "not_attempted", "input_file": "not_attempted"}
    result = {
        "run": run_name,
        "variant": variant,
        "started_at_utc": started_at,
        "request_model": MODEL_NAME,
        "input_workbook_sha256": workbook_sha,
        "dataset_sha256": dataset_sha,
        "dataset_bytes": len(dataset_bytes),
        "instruction_sha256": _sha256(COMMON_INSTRUCTION.encode("utf-8")),
        "input_tokens": None,
        "output_tokens": None,
        "reasoning_tokens": None,
        "code_interpreter_calls": 0,
        "response_latency_ms": None,
        "response_attempt_latency_ms": None,
        "upload_latency_ms": None,
        "download_latency_ms": None,
        "elapsed_before_cleanup_ms": None,
        "status": "started",
    }
    response_dump = None
    try:
        upload_started = time.monotonic()
        uploaded = client.files.create(
            file=("dataset.json", BytesIO(dataset_bytes), "application/json"),
            purpose="user_data",
        )
        result["upload_latency_ms"] = round((time.monotonic() - upload_started) * 1000)
        upload_dump = _dump(uploaded)
        uploaded_file_id = upload_dump.get("id")
        result["input_file_id"] = uploaded_file_id
        result["input_file_request_id"] = getattr(uploaded, "_request_id", None)
        result["input_file_purpose"] = upload_dump.get("purpose")
        if not uploaded_file_id:
            raise RuntimeError("Files API returned no input file id")
        _write_json(run_dir / "input_file_upload_response.json", upload_dump)

        file_data = "data:" + XLSX_MIME + ";base64," + base64.b64encode(workbook_bytes).decode("ascii")
        request_content = [
            {"type": "input_file", "filename": "input.xlsx", "file_data": file_data},
            {"type": "input_text", "text": COMMON_INSTRUCTION},
        ]
        container = {
            "type": "auto",
            "memory_limit": MEMORY_LIMIT,
            "network_policy": {"type": "disabled"},
            "file_ids": [uploaded_file_id],
        }
        request_manifest = {
            "request_model": MODEL_NAME,
            "input": [{
                "role": "user",
                "content": [
                    {"type": "input_file", "filename": "input.xlsx", "bytes": len(workbook_bytes), "sha256": workbook_sha},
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
                "purpose": "user_data",
                "bytes": len(dataset_bytes),
                "sha256": dataset_sha,
                "file_id": uploaded_file_id,
            },
            "redaction": "input.xlsx bytes represented by exact byte count and SHA-256; no Authorization headers or credentials captured.",
        }
        _write_json(run_dir / "request_manifest_redacted.json", request_manifest)

        response_started = time.monotonic()
        try:
            response = client.responses.create(
                model=MODEL_NAME,
                input=[{"role": "user", "content": request_content}],
                tools=[{"type": "code_interpreter", "container": container}],
                tool_choice="required",
                max_output_tokens=MAX_OUTPUT_TOKENS,
                store=False,
            )
        finally:
            result["response_attempt_latency_ms"] = round((time.monotonic() - response_started) * 1000)
        result["response_latency_ms"] = round((time.monotonic() - response_started) * 1000)
        response_dump = _dump(response)
        _write_json(run_dir / "raw_response.json", response_dump)
        result["provider_response_id"] = response_dump.get("id")
        result["provider_request_id"] = getattr(response, "_request_id", None)
        result["response_model"] = response_dump.get("model")
        result["response_status"] = response_dump.get("status")
        result["incomplete_details"] = response_dump.get("incomplete_details")
        usage = response_dump.get("usage") or {}
        result["input_tokens"] = usage.get("input_tokens")
        result["output_tokens"] = usage.get("output_tokens")
        result["reasoning_tokens"] = (usage.get("output_tokens_details") or {}).get("reasoning_tokens")
        refs, container_ids, tool_calls, execution_items = _get_file_refs(response_dump)
        result["code_interpreter_calls"] = len(tool_calls)
        result["code_interpreter_call_ids"] = tool_calls
        result["container_ids"] = container_ids
        result["output_file_refs"] = refs
        result["final_text"] = _extract_text(response_dump)
        for index, item in enumerate(execution_items, start=1):
            code = item.get("code") or ""
            (run_dir / f"ci_execution_{index:02d}.py").write_text(code, encoding="utf-8")
            (run_dir / f"ci_execution_{index:02d}.py").chmod(0o600)
            _write_json(run_dir / f"ci_execution_{index:02d}_record.json", item)

        if response_dump.get("status") != "completed":
            result["status"] = "provider_incomplete"
        elif len(container_ids) != 1:
            result["status"] = "missing_or_ambiguous_container"
        elif len(refs) != 1:
            result["status"] = "missing_or_ambiguous_xlsx"
        else:
            download_started = time.monotonic()
            output_bytes, download_request_id = _download_file(
                client,
                container_id=container_ids[0],
                file_id=refs[0]["file_id"],
            )
            result["download_latency_ms"] = round((time.monotonic() - download_started) * 1000)
            result["download_request_id"] = download_request_id
            output_path = run_dir / "candidate.xlsx"
            output_path.write_bytes(output_bytes)
            output_path.chmod(0o600)
            result["candidate_file"] = output_path.name
            result["candidate_bytes"] = len(output_bytes)
            result["candidate_sha256"] = _sha256(output_bytes)
            result["status"] = "candidate_downloaded"
    except Exception as exc:
        # 保留异常类别和消息供诊断；SDK 不会将 API key 放入该异常字段。
        result["status"] = "request_or_download_error"
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[:2000]
        cause = exc.__cause__ or exc.__context__
        chain = []
        while cause and len(chain) < 5:
            chain.append({"type": type(cause).__name__, "message": str(cause)[:1000]})
            cause = cause.__cause__ or cause.__context__
        result["error_chain"] = chain
    finally:
        result["elapsed_before_cleanup_ms"] = round((time.monotonic() - run_started) * 1000)
        result["cleanup"] = cleanup
        # 先保存已取得的响应/输出，再清理本轮专属的临时 Provider 资源。
        for container_id in container_ids:
            try:
                client.containers.delete(container_id, timeout=TIMEOUT_SECONDS)
                cleanup["container"] = "deleted"
            except Exception as exc:
                cleanup["container"] = "delete_failed"
                cleanup["container_error_type"] = type(exc).__name__
        if uploaded_file_id:
            try:
                client.files.delete(uploaded_file_id, timeout=TIMEOUT_SECONDS)
                cleanup["input_file"] = "deleted"
            except Exception as exc:
                cleanup["input_file"] = "delete_failed"
                cleanup["input_file_error_type"] = type(exc).__name__
        result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_json(run_dir / "run_result.json", result)


def run_ab_tv(env):
    """校验当前开发 Provider 配置后，以既定参数独立执行 A1-A3、B1-B3。"""
    output_root = ROOT / "runs"
    output_root.mkdir(parents=True, exist_ok=True)
    output_root.chmod(0o700)
    source_path = ROOT / "input_v2.xlsx"
    a_path = ROOT / "dataset_A_current_collector.json"
    b_path = ROOT / "dataset_B_nested.json"
    workbook_bytes = source_path.read_bytes()
    a_bytes = a_path.read_bytes()
    b_bytes = b_path.read_bytes()

    provider = env["llm.provider"].search(
        [("name", "=", "OpenAI GPT-5.6 Luna"), ("active", "=", True)], limit=2
    )
    model = env["llm.model"].search(
        [("name", "=", MODEL_NAME), ("provider_id", "in", provider.ids), ("active", "=", True)],
        limit=2,
    )
    if len(provider) != 1 or len(model) != 1 or provider.service != "openai":
        raise RuntimeError("Expected exactly one active configured OpenAI GPT-5.6 Luna provider/model")
    if not getattr(provider, "api_key", False):
        raise RuntimeError("The configured Provider has no API credential")
    from urllib.parse import urlparse
    host = urlparse(getattr(provider, "api_base", "") or "").hostname
    if host != "api.openai.com":
        raise RuntimeError("The configured Provider endpoint is not the expected OpenAI API host")

    configured_output_tokens = int(tools.config.get("office_engine_m2_provider_max_output_tokens", 0))
    configured_timeout = float(tools.config.get("office_engine_m2_provider_timeout_seconds", 0))
    configured_memory = tools.config.get("office_engine_m2_provider_memory_limit", "")
    if (configured_output_tokens, configured_timeout, configured_memory) != (
        MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS, MEMORY_LIMIT
    ):
        raise RuntimeError("The current configured Provider parameters differ from the frozen TV baseline")
    client = provider.openai_get_client().with_options(
        timeout=TIMEOUT_SECONDS,
        max_retries=0,
    )

    baseline = {
        "provider": provider.name,
        "provider_service": provider.service,
        "provider_host": host,
        "model": model.name,
        "api_key_present": True,
        "timeout_seconds": TIMEOUT_SECONDS,
        "sdk_max_retries": 0,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "code_interpreter_memory_limit": MEMORY_LIMIT,
        "network_policy": "disabled",
        "tool_choice": "required",
        "store": False,
        "source_workbook_sha256": _sha256(workbook_bytes),
        "instruction_sha256": _sha256(COMMON_INSTRUCTION.encode("utf-8")),
    }
    _write_json(ROOT / "provider_baseline.json", baseline)
    (ROOT / "common_task_instruction.txt").write_text(COMMON_INSTRUCTION + "\n", encoding="utf-8")
    (ROOT / "common_task_instruction.txt").chmod(0o600)

    runs = []
    for variant, dataset_bytes in (("A", a_bytes), ("B", b_bytes)):
        for run_number in range(1, 4):
            _run_one(
                client,
                variant=variant,
                run_number=run_number,
                workbook_bytes=workbook_bytes,
                dataset_bytes=dataset_bytes,
                output_root=output_root,
            )
            result = json.loads((output_root / f"{variant}{run_number}" / "run_result.json").read_text())
            runs.append(result)
            print(json.dumps({
                "run": result["run"],
                "status": result["status"],
                "code_interpreter_calls": result.get("code_interpreter_calls"),
                "input_tokens": result.get("input_tokens"),
                "output_tokens": result.get("output_tokens"),
                "elapsed_before_cleanup_ms": result.get("elapsed_before_cleanup_ms"),
                "candidate_sha256": result.get("candidate_sha256"),
            }, ensure_ascii=False))
    _write_json(ROOT / "provider_runs_summary.json", {
        "provider_baseline": baseline,
        "run_count": len(runs),
        "runs": runs,
    })


def retry_b_runs(env, count=3):
    """以新建 SDK client 继续完成 B 的独立实跑；保留此前连接失败记录。"""
    provider = env["llm.provider"].search(
        [("name", "=", "OpenAI GPT-5.6 Luna"), ("active", "=", True)], limit=2
    )
    if len(provider) != 1 or provider.service != "openai":
        raise RuntimeError("The configured OpenAI Provider is unavailable for the B rerun")
    source_bytes = (ROOT / "input_v2.xlsx").read_bytes()
    nested_bytes = (ROOT / "dataset_B_nested.json").read_bytes()
    # 清理首次失败时残留的、已知属于本 TV 的上传文件；不触碰其他 Provider 文件。
    for prior_run in ("B1", "B2", "B3"):
        prior_path = ROOT / "runs" / prior_run / "run_result.json"
        if not prior_path.exists():
            continue
        prior = json.loads(prior_path.read_text(encoding="utf-8"))
        prior_id = prior.get("input_file_id")
        if prior_id and prior.get("cleanup", {}).get("input_file") == "delete_failed":
            try:
                provider.openai_get_client().with_options(
                    timeout=TIMEOUT_SECONDS, max_retries=0
                ).files.delete(prior_id, timeout=TIMEOUT_SECONDS)
                prior["cleanup"]["input_file"] = "deleted_on_followup"
                _write_json(prior_path, prior)
            except Exception as exc:
                prior["cleanup"]["followup_delete_error_type"] = type(exc).__name__
                prior["cleanup"]["followup_delete_error"] = str(exc)[:1000]
                _write_json(prior_path, prior)

    results = []
    for index in range(1, count + 1):
        # 每次独立创建 SDK client，排除长连接复用失效这一干扰因素。
        client = provider.openai_get_client().with_options(
            timeout=TIMEOUT_SECONDS,
            max_retries=0,
        )
        _run_one(
            client,
            variant="B_retry",
            run_number=index,
            workbook_bytes=source_bytes,
            dataset_bytes=nested_bytes,
            output_root=ROOT / "runs",
        )
        item = json.loads(
            (ROOT / "runs" / f"B_retry{index}" / "run_result.json").read_text(encoding="utf-8")
        )
        results.append(item)
        print(json.dumps({
            "run": item["run"],
            "status": item["status"],
            "code_interpreter_calls": item.get("code_interpreter_calls"),
            "input_tokens": item.get("input_tokens"),
            "output_tokens": item.get("output_tokens"),
            "response_attempt_latency_ms": item.get("response_attempt_latency_ms"),
            "candidate_sha256": item.get("candidate_sha256"),
        }, ensure_ascii=False))
    _write_json(ROOT / "provider_b_rerun_summary.json", {
        "provider": "OpenAI GPT-5.6 Luna",
        "model": MODEL_NAME,
        "independent_client_per_run": True,
        "run_count": len(results),
        "runs": results,
    })


if globals().get("TV_ACTION", "run_all") == "run_all":
    run_ab_tv(env)
elif TV_ACTION == "retry_b":
    retry_b_runs(env, count=3)
