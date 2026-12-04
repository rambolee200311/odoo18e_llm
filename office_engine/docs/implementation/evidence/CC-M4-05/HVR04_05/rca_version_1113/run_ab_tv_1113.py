"""对版本 1113 的原始与简化指令执行隔离 Hosted CI A/B TV。

脚本由现有 Odoo shell 执行，以 Thread 3288 的已配置 OpenAI Provider 构造客户端；
不创建或修改业务记录。每次 Provider 响应、CI 代码、日志和 XLSX 都先落盘，之后
才尝试删除本次上传文件和远端容器。API Key 仅保留在现有 Odoo 配置和进程内存中。
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path


ROOT = Path(
    "office_engine/docs/implementation/evidence/CC-M4-05/HVR04_05/rca_version_1113"
).resolve()
DATASET_PATH = ROOT / "dataset.json"
CARRIER_PATH = ROOT / "blank_carrier_input.xlsx"
ORIGINAL_INSTRUCTION_PATH = ROOT / "provider_instruction_1113.txt"
MODEL = "gpt-5.6-luna"
MAX_OUTPUT_TOKENS = 16384
TIMEOUT_SECONDS = 120
MEMORY_LIMIT = "1g"

B_INSTRUCTION = """Use the Hosted Code Interpreter to create one XLSX workbook from the attached blank workbook and the mounted `/mnt/data/dataset.json` file. Read the JSON file. Its `dataset.root.records` array contains the source records, and `provider_projection.worksheets[0]` defines the output worksheet, visible column labels, source-field mapping, and hidden identity column. Write exactly one output row for every source record, in the supplied order, using the specified source-field values exactly as supplied and the record's supplied identity value. The source count is 225. Do not filter, clean, deduplicate, sort, truncate, aggregate, or otherwise change or substitute any source value. Do not invent rows. Return only the completed XLSX artifact."""


def sha256(data: bytes) -> str:
    """计算原始文件或 Provider 候选文件的 SHA-256。"""
    return hashlib.sha256(data).hexdigest()


def json_write(path: Path, payload: object) -> None:
    """以 UTF-8 JSON 保存 Provider 请求、响应或执行证据，并限制文件权限。"""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n")
    path.chmod(0o600)


def sanitize_error(error: BaseException) -> str:
    """移除异常文本中可能意外出现的 Bearer 或 OpenAI API 凭据。"""
    text = f"{type(error).__name__}: {error}"
    text = re.sub(r"(?i)bearer\s+[^\s,;]+", "Bearer [REDACTED]", text)
    text = re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "[REDACTED_API_KEY]", text)
    return text[:4000]


def dump_response(response) -> dict:
    """完整序列化 SDK Response，保留 CI 调用代码、输出及文件引用。"""
    return response.model_dump(mode="json")


def capture_ci_items(label: str, response_data: dict) -> tuple[list[str], list[dict], list[dict]]:
    """把响应中的 CI 代码、调用元数据及日志分文件保存，返回容器与 XLSX 引用。"""
    container_ids = set()
    code_ids = []
    calls = []
    xlsx_refs = []
    for item in response_data.get("output", []) or []:
        if item.get("type") == "code_interpreter_call":
            container_id = item.get("container_id")
            if container_id:
                container_ids.add(container_id)
            call_id = item.get("id") or f"call-{len(calls) + 1}"
            code = item.get("code")
            call_record = {
                "id": call_id,
                "container_id": container_id,
                "status": item.get("status"),
                "code": code,
                "outputs": item.get("outputs", []),
            }
            calls.append(call_record)
            if isinstance(code, str):
                code_path = ROOT / f"{label}_ci_{len(calls):02d}_{call_id}.py"
                code_path.write_text(code, encoding="utf-8")
                code_path.chmod(0o600)
                code_ids.append(str(code_path.name))
        if item.get("type") == "message":
            for content in item.get("content", []) or []:
                for annotation in content.get("annotations", []) or []:
                    if annotation.get("type") == "container_file_citation":
                        filename = annotation.get("filename") or "output.bin"
                        file_id = annotation.get("file_id")
                        container_id = annotation.get("container_id")
                        if filename.lower().endswith(".xlsx") and file_id and container_id:
                            xlsx_refs.append({
                                "filename": filename,
                                "file_id": file_id,
                                "container_id": container_id,
                            })
    json_write(ROOT / f"{label}_ci_calls_and_outputs.json", calls)
    return sorted(container_ids), calls, xlsx_refs


def download_container_file(client, ref: dict, label: str) -> tuple[Path, str | None, int]:
    """在容器清理前下载并持久化 Provider 产生的 XLSX 文件。"""
    started = time.monotonic()
    manager = client.containers.files.content.with_streaming_response.retrieve(
        ref["file_id"], container_id=ref["container_id"], timeout=TIMEOUT_SECONDS
    )
    chunks = []
    request_id = None
    with manager as streamed:
        request_id = getattr(streamed, "request_id", None)
        for chunk in streamed.iter_bytes(chunk_size=64 * 1024):
            chunks.append(chunk)
    content = b"".join(chunks)
    output_path = ROOT / f"candidate_{label}.xlsx"
    output_path.write_bytes(content)
    output_path.chmod(0o600)
    return output_path, request_id, int((time.monotonic() - started) * 1000)


def run_case(label: str, instruction: str, provider, base_client) -> dict:
    """上传相同输入并执行单次 Responses 请求，先保存证据再清理远端资源。"""
    dataset_bytes = DATASET_PATH.read_bytes()
    carrier_bytes = CARRIER_PATH.read_bytes()
    file_upload = None
    uploaded_file_id = None
    container_ids = []
    evidence = {
        "label": label,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": {
            "id": provider.id,
            "name": provider.name,
            "service": provider.service,
            "api_base": provider.api_base,
            "model": MODEL,
        },
        "input_files": {
            "dataset.json": {"bytes": len(dataset_bytes), "sha256": sha256(dataset_bytes)},
            "blank_carrier_input.xlsx": {"bytes": len(carrier_bytes), "sha256": sha256(carrier_bytes)},
            "instruction": {"bytes": len(instruction.encode("utf-8")), "sha256": sha256(instruction.encode("utf-8"))},
        },
        "request_settings": {
            "endpoint": f"{provider.api_base.rstrip('/')}/responses",
            "http_method": "POST",
            "timeout_seconds": TIMEOUT_SECONDS,
            "max_retries": 0,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "container": {
                "type": "auto",
                "memory_limit": MEMORY_LIMIT,
                "network_policy": {"type": "disabled"},
                "file_ids": "the uploaded dataset.json file id recorded below",
            },
            "tool_choice": "required",
            "store": False,
            "sampling_parameters": "not supplied; Provider defaults used, matching version 1113 adapter path",
        },
    }
    result = {"label": label, "status": "started"}
    try:
        client = base_client.with_options(timeout=TIMEOUT_SECONDS, max_retries=0)
        upload_started = time.monotonic()
        uploaded = client.files.create(
            file=("dataset.json", BytesIO(dataset_bytes), "application/json"),
            purpose="user_data",
        )
        upload_elapsed_ms = int((time.monotonic() - upload_started) * 1000)
        uploaded_file_id = uploaded.id
        file_upload = uploaded.model_dump(mode="json")
        evidence["dataset_upload"] = {
            "method": "POST",
            "endpoint": f"{provider.api_base.rstrip('/')}/files",
            "request": {
                "purpose": "user_data",
                "filename": "dataset.json",
                "content_type": "application/json",
                "bytes": len(dataset_bytes),
                "sha256": sha256(dataset_bytes),
            },
            "response": file_upload,
            "elapsed_ms": upload_elapsed_ms,
        }
        data_url = "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64," + base64.b64encode(carrier_bytes).decode("ascii")
        request_payload = {
            "model": MODEL,
            "input": [{
                "role": "user",
                "content": [
                    {"type": "input_file", "filename": "input.xlsx", "file_data": data_url},
                    {"type": "input_text", "text": instruction},
                ],
            }],
            "tools": [{
                "type": "code_interpreter",
                "container": {
                    "type": "auto",
                    "memory_limit": MEMORY_LIMIT,
                    "network_policy": {"type": "disabled"},
                    "file_ids": [uploaded_file_id],
                },
            }],
            "tool_choice": "required",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "store": False,
        }
        evidence["responses_request"] = request_payload
        # 请求参数在调用 Provider 前落盘，供复核实际发送的模型、工具及文件引用。
        json_write(ROOT / f"request_{label}.json", evidence)
        request_started = time.monotonic()
        response = client.responses.create(**request_payload)
        request_elapsed_ms = int((time.monotonic() - request_started) * 1000)
        response_data = dump_response(response)
        # 保留完整可观察响应，但不持久化 Provider 的非用户可见 reasoning 内容。
        reasoning_items = [item for item in response_data.get("output", []) if item.get("type") == "reasoning"]
        response_data["output"] = [item for item in response_data.get("output", []) if item.get("type") != "reasoning"]
        response_data["evidence_redactions"] = {
            "reasoning_items_omitted": len(reasoning_items),
            "reason": "Non-user-facing Provider reasoning artifacts are excluded; other response fields are retained.",
        }
        # 可观察响应和其中的 CI 源码/状态必须在任何远端清理之前写入证据目录。
        json_write(ROOT / f"response_{label}.json", response_data)
        container_ids, calls, xlsx_refs = capture_ci_items(label, response_data)
        evidence["response_summary"] = {
            "id": response_data.get("id"),
            "request_id": getattr(response, "_request_id", None),
            "model": response_data.get("model"),
            "status": response_data.get("status"),
            "incomplete_details": response_data.get("incomplete_details"),
            "usage": response_data.get("usage"),
            "elapsed_ms": request_elapsed_ms,
            "code_interpreter_call_count": len(calls),
            "tool_call_ids": [item.get("id") for item in calls],
            "container_ids": container_ids,
            "xlsx_output_refs": xlsx_refs,
            "response_file": f"response_{label}.json",
            "ci_evidence_file": f"{label}_ci_calls_and_outputs.json",
        }
        evidence["status"] = "response_received"
        evidence["response_summary"] = result["response_summary"] = result.get("response_summary") or evidence["response_summary"]
        output_downloads = []
        for idx, ref in enumerate(xlsx_refs, start=1):
            local_path, download_request_id, download_elapsed_ms = download_container_file(client, ref, label if len(xlsx_refs) == 1 else f"{label}_{idx}")
            output_downloads.append({
                **ref,
                "local_file": local_path.name,
                "bytes": local_path.stat().st_size,
                "sha256": sha256(local_path.read_bytes()),
                "download_request_id": download_request_id,
                "download_elapsed_ms": download_elapsed_ms,
            })
        result.update({
            "status": "completed" if response_data.get("status") == "completed" else "incomplete",
            "response_summary": evidence["response_summary"],
            "output_downloads": output_downloads,
        })
        evidence["output_downloads"] = output_downloads
    except Exception as exc:
        result = {"label": label, "status": "error", "error": sanitize_error(exc)}
        evidence["status"] = "error"
        evidence["error"] = result["error"]
        # 若请求已返回但后续处理出错，保留已收集的 ID 和错误边界，不含任何凭据。
    finally:
        evidence["cleanup"] = {"container_ids": container_ids, "uploaded_file_id": uploaded_file_id, "attempts": []}
        # 先持久化所有请求、响应、代码、日志及输出证据，然后才做远端清理。
        json_write(ROOT / f"request_{label}.json", evidence)
        for container_id in container_ids:
            try:
                base_client.containers.delete(container_id, timeout=TIMEOUT_SECONDS)
                evidence["cleanup"]["attempts"].append({"resource": "container", "id": container_id, "status": "deleted"})
            except Exception as exc:
                evidence["cleanup"]["attempts"].append({"resource": "container", "id": container_id, "status": "delete_failed", "error": sanitize_error(exc)})
        if uploaded_file_id:
            try:
                base_client.files.delete(uploaded_file_id, timeout=TIMEOUT_SECONDS)
                evidence["cleanup"]["attempts"].append({"resource": "file", "id": uploaded_file_id, "status": "deleted"})
            except Exception as exc:
                evidence["cleanup"]["attempts"].append({"resource": "file", "id": uploaded_file_id, "status": "delete_failed", "error": sanitize_error(exc)})
        evidence["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        json_write(ROOT / f"request_{label}.json", evidence)
        result["evidence_file"] = f"request_{label}.json"
    return result


def main() -> None:
    """在 Odoo shell 环境中核验输入并顺序执行 A、B 两个 Provider 请求。"""
    assert env.cr.dbname == "odoo18e_llm", "只允许在授权的本地开发数据库执行。"
    assert DATASET_PATH.is_file() and CARRIER_PATH.is_file() and ORIGINAL_INSTRUCTION_PATH.is_file()
    envelope = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    root_records = envelope["dataset"]["root"]["records"]
    assert len(root_records) == 225 and envelope["dataset"]["root"]["record_count"] == 225
    assert sha256(DATASET_PATH.read_bytes()) == "4f8d1a620af277e8efce1a47696c145e7abee8b37b48b937d329e22087b481e0"
    assert sha256(CARRIER_PATH.read_bytes()) == "8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6"
    thread = env["llm.thread"].browse(3288)
    assert thread.exists() and thread.model_id.name == MODEL
    provider = thread.provider_id
    assert provider.exists() and provider.service == "openai"
    client = provider.openai_get_client()
    original_instruction = ORIGINAL_INSTRUCTION_PATH.read_text(encoding="utf-8")
    results = [
        run_case("A", original_instruction, provider, client),
        run_case("B", B_INSTRUCTION, provider, client),
    ]
    json_write(ROOT / "ab_tv_summary.json", {
        "test": "Hosted Code Interpreter independent A/B TV for version 1113",
        "database": env.cr.dbname,
        "thread_id_for_provider_configuration_only": thread.id,
        "provider": {"id": provider.id, "name": provider.name, "service": provider.service, "api_base": provider.api_base},
        "model": MODEL,
        "shared_parameters": {
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "timeout_seconds": TIMEOUT_SECONDS,
            "max_retries": 0,
            "memory_limit": MEMORY_LIMIT,
            "tool_choice": "required",
            "network_policy": "disabled",
            "store": False,
        },
        "input": {
            "dataset_sha256": sha256(DATASET_PATH.read_bytes()),
            "dataset_bytes": DATASET_PATH.stat().st_size,
            "record_count": len(root_records),
            "blank_xlsx_sha256": sha256(CARRIER_PATH.read_bytes()),
            "blank_xlsx_bytes": CARRIER_PATH.stat().st_size,
        },
        "results": results,
    })
    print(json.dumps(results, ensure_ascii=False, indent=2))


main()
