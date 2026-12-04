"""通过现有 OpenAI Provider 文件通道执行三次独立多根 Hosted CI TV。

本脚本仅在 Odoo shell 中读取现有 Provider 配置，调用 Responses + Hosted CI；
不经过 Office 业务编排，不创建 Candidate，不写入 Odoo 业务记录。
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from odoo import tools


ROOT = Path("office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127")
MODEL_NAME = "gpt-5.6-luna"
TIMEOUT_SECONDS = 120
MAX_OUTPUT_TOKENS = 16384
MEMORY_LIMIT = "1g"

BUSINESS_TASK = """我统计 HOYMILES 主项目2026年6月至9月的仓储业务情况。

按照订单日期统计已确认的入库订单和出库订单，不包含服务类订单及测试项目。

生成一个 Excel 文件，包含三个工作表：

1. 月度汇总
按月份和产品汇总，包含以下字段：月份、产品编码、产品名称、入库数量、出库数量、结余数量。
结余数量为当月入库数量减去当月出库数量。同一个月、同一个产品只保留一行，按月份、产品编码升序排列。

2. 入库订单明细
订单编号、Ref、订单日期、产品编码、产品名称、数量。

3. 出库订单明细
订单编号、Ref、订单日期、产品编码、产品名称、数量。

另外，在月度汇总工作表中独立列出各月入库订单数和出库订单数。
所有数量均为产品数量，不统计托盘数量。"""

INSTRUCTION = """使用 Hosted Code Interpreter 读取已挂载的 dataset.json，并仅以该文件中的多根记录及其显式嵌套关系作为源数据。该文件包含分别由 Collector 收集的多个独立根数据集；请读取全部根数据集，按下述用户任务制作一个全新的 Excel 工作簿。不要筛除、去重、臆造或改写源记录和字段值；需要的业务计算在 Hosted Code Interpreter 中完成。将结果保存为 hvr06_multiroot.xlsx，并作为 XLSX 文件返回，不要在回复中打印业务记录。

用户任务：
""" + BUSINESS_TASK


def _sha256(content: bytes) -> str:
    """返回数据字节的 SHA-256。"""
    return hashlib.sha256(content).hexdigest()


def _dump(value):
    """将 OpenAI SDK 对象转换为可审计的 JSON 值。"""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return value
    return json.loads(json.dumps(value, default=str))


def _write_json(path: Path, value):
    """保存 UTF-8 JSON，并限制仅当前用户访问。"""
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def _response_artifacts(response_dump):
    """提取 CI 调用、容器、输出文件引用及执行记录。"""
    refs, containers, tool_calls, execution_items = [], set(), [], []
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
    """使用 Responses 容器文件下载接口保存 Hosted CI 输出。"""
    manager = client.containers.files.content.with_streaming_response.retrieve(
        file_id,
        container_id=container_id,
        timeout=TIMEOUT_SECONDS,
    )
    chunks, request_id = [], None
    with manager as response:
        request_id = getattr(response, "request_id", None)
        for chunk in response.iter_bytes(chunk_size=64 * 1024):
            chunks.append(chunk)
    return b"".join(chunks), request_id


def _final_text(response_dump):
    """提取 Provider 最终文本；没有文本时返回空串。"""
    return "\n".join(
        content.get("text", "")
        for item in response_dump.get("output", []) or []
        if item.get("type") == "message"
        for content in item.get("content", []) or []
        if content.get("type") == "output_text"
    )


def _run_one(provider, *, index, dataset_bytes, output_root):
    """单独上传数据、调用一次 Provider、保留回执/文件并清理远端资源。"""
    run_name = f"run_{index:02d}"
    run_dir = output_root / run_name
    run_dir.mkdir(parents=True, exist_ok=False)
    run_dir.chmod(0o700)
    client = provider.openai_get_client().with_options(timeout=TIMEOUT_SECONDS, max_retries=0)
    started = time.monotonic()
    result = {
        "run": run_name,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": provider.name,
        "model": MODEL_NAME,
        "dataset_bytes": len(dataset_bytes),
        "dataset_sha256": _sha256(dataset_bytes),
        "instruction_sha256": _sha256(INSTRUCTION.encode("utf-8")),
        "input_tokens": None,
        "output_tokens": None,
        "reasoning_tokens": None,
        "code_interpreter_calls": 0,
        "upload_ms": None,
        "response_ms": None,
        "download_ms": None,
        "elapsed_ms": None,
        "status": "started",
    }
    input_file_id, container_ids = None, []
    cleanup = {"container": "not_attempted", "input_file": "not_attempted"}
    try:
        upload_start = time.monotonic()
        uploaded = client.files.create(
            file=("dataset.json", BytesIO(dataset_bytes), "application/json"),
            purpose="user_data",
        )
        result["upload_ms"] = round((time.monotonic() - upload_start) * 1000)
        upload_dump = _dump(uploaded)
        input_file_id = upload_dump.get("id")
        result["input_file_id"] = input_file_id
        result["input_file_purpose"] = upload_dump.get("purpose")
        result["input_upload_request_id"] = getattr(uploaded, "_request_id", None)
        if not input_file_id:
            raise RuntimeError("Files API upload did not return a file ID")
        _write_json(run_dir / "input_upload_response.json", upload_dump)

        container = {
            "type": "auto",
            "memory_limit": MEMORY_LIMIT,
            "network_policy": {"type": "disabled"},
            "file_ids": [input_file_id],
        }
        manifest = {
            "model": MODEL_NAME,
            "input_text": INSTRUCTION,
            "tools": [{"type": "code_interpreter", "container": container}],
            "tool_choice": "required",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "store": False,
            "sdk_timeout_seconds": TIMEOUT_SECONDS,
            "sdk_max_retries": 0,
            "uploaded_file": {
                "filename": "dataset.json",
                "purpose": upload_dump.get("purpose"),
                "file_id": input_file_id,
                "bytes": len(dataset_bytes),
                "sha256": _sha256(dataset_bytes),
            },
            "credentials_captured": False,
            "workbook_input": None,
        }
        _write_json(run_dir / "request_manifest_redacted.json", manifest)

        response_start = time.monotonic()
        response = client.responses.create(
            model=MODEL_NAME,
            input=[{"role": "user", "content": [{"type": "input_text", "text": INSTRUCTION}]}],
            tools=[{"type": "code_interpreter", "container": container}],
            tool_choice="required",
            max_output_tokens=MAX_OUTPUT_TOKENS,
            store=False,
        )
        result["response_ms"] = round((time.monotonic() - response_start) * 1000)
        response_dump = _dump(response)
        _write_json(run_dir / "raw_response.json", response_dump)
        result["provider_response_id"] = response_dump.get("id")
        result["provider_request_id"] = getattr(response, "_request_id", None)
        result["response_model"] = response_dump.get("model")
        result["response_status"] = response_dump.get("status")
        result["incomplete_details"] = response_dump.get("incomplete_details")
        result["final_text"] = _final_text(response_dump)
        usage = response_dump.get("usage") or {}
        result["input_tokens"] = usage.get("input_tokens")
        result["output_tokens"] = usage.get("output_tokens")
        result["reasoning_tokens"] = (usage.get("output_tokens_details") or {}).get("reasoning_tokens")
        refs, container_ids, calls, executions = _response_artifacts(response_dump)
        result["code_interpreter_calls"] = len(calls)
        result["code_interpreter_call_ids"] = calls
        result["container_ids"] = container_ids
        result["output_file_refs"] = refs
        for number, item in enumerate(executions, start=1):
            source = item.get("code") or ""
            source_path = run_dir / f"ci_execution_{number:02d}.py"
            source_path.write_text(source, encoding="utf-8")
            source_path.chmod(0o600)
            _write_json(run_dir / f"ci_execution_{number:02d}_record.json", item)

        if response_dump.get("status") != "completed":
            result["status"] = "provider_incomplete"
        elif len(container_ids) != 1 or len(refs) != 1:
            result["status"] = "missing_or_ambiguous_output"
        else:
            download_start = time.monotonic()
            output_bytes, download_request_id = _download_file(
                client,
                container_id=container_ids[0],
                file_id=refs[0]["file_id"],
            )
            result["download_ms"] = round((time.monotonic() - download_start) * 1000)
            result["download_request_id"] = download_request_id
            path = run_dir / "candidate.xlsx"
            path.write_bytes(output_bytes)
            path.chmod(0o600)
            result["candidate_file"] = path.name
            result["candidate_bytes"] = len(output_bytes)
            result["candidate_sha256"] = _sha256(output_bytes)
            result["status"] = "candidate_downloaded"
    except Exception as exc:
        result["status"] = "request_or_download_error"
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[:2000]
        cause, chain = exc.__cause__ or exc.__context__, []
        while cause and len(chain) < 5:
            chain.append({"type": type(cause).__name__, "message": str(cause)[:1000]})
            cause = cause.__cause__ or cause.__context__
        result["error_chain"] = chain
    finally:
        result["elapsed_ms"] = round((time.monotonic() - started) * 1000)
        for container_id in container_ids:
            try:
                client.containers.delete(container_id, timeout=TIMEOUT_SECONDS)
                cleanup["container"] = "deleted"
            except Exception as exc:
                cleanup.update({"container": "delete_failed", "container_error_type": type(exc).__name__})
        if input_file_id:
            try:
                client.files.delete(input_file_id, timeout=TIMEOUT_SECONDS)
                cleanup["input_file"] = "deleted"
            except Exception as exc:
                cleanup.update({"input_file": "delete_failed", "input_file_error_type": type(exc).__name__})
        result["cleanup"] = cleanup
        result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_json(run_dir / "run_result.json", result)
    return result


def run_multi_root_tv(env):
    """核验已配置 Provider 后依序独立执行三次完全相同的多根输入。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("This TV is authorized only for the existing odoo18e_llm database")
    providers = env["llm.provider"].search(
        [("name", "=", "OpenAI GPT-5.6 Luna"), ("active", "=", True)], limit=2
    )
    models = env["llm.model"].search(
        [("name", "=", MODEL_NAME), ("provider_id", "in", providers.ids), ("active", "=", True)], limit=2
    )
    if len(providers) != 1 or len(models) != 1 or providers.service != "openai":
        raise RuntimeError("Expected one active OpenAI GPT-5.6 Luna provider and model")
    from urllib.parse import urlparse
    host = urlparse(getattr(providers, "api_base", "") or "").hostname
    if host != "api.openai.com" or not getattr(providers, "api_key", False):
        raise RuntimeError("Provider host or credential presence does not match the approved TV baseline")
    configured_tokens = int(tools.config.get("office_engine_m2_provider_max_output_tokens", 0))
    configured_timeout = float(tools.config.get("office_engine_m2_provider_timeout_seconds", 0))
    configured_memory = tools.config.get("office_engine_m2_provider_memory_limit", "")
    if (configured_tokens, configured_timeout, configured_memory) != (
        MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS, MEMORY_LIMIT
    ):
        raise RuntimeError("Provider parameters differ from the documented HVR/TV baseline")

    data = (ROOT / "dataset.json").read_bytes()
    output_root = ROOT / "runs"
    output_root.mkdir(parents=True, exist_ok=True)
    output_root.chmod(0o700)
    (ROOT / "provider_task_instruction.txt").write_text(INSTRUCTION + "\n", encoding="utf-8")
    (ROOT / "provider_task_instruction.txt").chmod(0o600)
    baseline = {
        "provider": providers.name,
        "service": providers.service,
        "api_host": host,
        "model": models.name,
        "output_tokens": MAX_OUTPUT_TOKENS,
        "timeout_seconds": TIMEOUT_SECONDS,
        "max_retries": 0,
        "container_memory": MEMORY_LIMIT,
        "network_policy": "disabled",
        "tool_choice": "required",
        "store": False,
        "dataset_bytes": len(data),
        "dataset_sha256": _sha256(data),
        "instruction_sha256": _sha256(INSTRUCTION.encode("utf-8")),
        "no_workbook_input": True,
        "database": env.cr.dbname,
    }
    _write_json(ROOT / "provider_baseline.json", baseline)
    results = []
    for index in range(1, 4):
        result = _run_one(providers, index=index, dataset_bytes=data, output_root=output_root)
        results.append(result)
        print(json.dumps({
            "run": result["run"],
            "status": result["status"],
            "provider_request_id": result.get("provider_request_id"),
            "code_interpreter_calls": result.get("code_interpreter_calls"),
            "input_tokens": result.get("input_tokens"),
            "output_tokens": result.get("output_tokens"),
            "elapsed_ms": result.get("elapsed_ms"),
            "candidate_sha256": result.get("candidate_sha256"),
            "cleanup": result.get("cleanup"),
        }, ensure_ascii=False))
    _write_json(ROOT / "provider_runs_summary.json", {"baseline": baseline, "runs": results})


run_multi_root_tv(env)
