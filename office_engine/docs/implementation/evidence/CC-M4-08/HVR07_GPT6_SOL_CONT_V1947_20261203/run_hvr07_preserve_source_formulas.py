"""在原 Accepted Current v1904 上继续运行 GPT-6 Sol，保留源工作簿公式。"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_CONT_V1947_20261203"
DATABASE = "odoo18e_llm"
USER_ID = 2
THREAD_ID = 5762
SOURCE_VERSION_ID = 1904
SOURCE_SHA = "4d6b4e973b59ea72d933bc8f31be67650d0dd9aa2c488f8b655d5ad223d1bf55"
MODEL_NAME = "gpt-6-sol"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"
EDIT_TASK = (
    "请在当前对话中继续修订 CMR Excel，并以已经接受为 Current 的 Candidate v1904 为编辑来源。"
    "保留原工作簿中所有已核实业务内容、公式及其依赖关系，不要将公式计算结果改写为固定数值；"
    "保留原 CMR 模板的栏目编号、边框、合并单元格、版式和 A4 纵向单页打印设置。"
    "在对应的货物描述正文中标出系统订单记录所支持的 UN 3480 和对应的 2 units；"
    "不得据此推断未提供的危险品正式运输名称、ADR 类别或包装组，缺失内容继续留空并在审阅说明中列明。"
    "签名、盖章、实际收货确认栏保持空白。生成新 Candidate 供审核，不要 Accept 或 Finalize。"
)


def _write_json(path: Path, payload):
    """保存受限权限的结构化验收证据。"""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _message_summary(message):
    """提取 Thread 消息、工具参数和关键回执，不包含凭据。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    item = {
        "id": message.id,
        "role": message.llm_role or None,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
    }
    if message.llm_role == "assistant":
        item["tool_calls"] = [
            {
                "call_id": call.get("id"),
                "tool": (call.get("function") or {}).get("name"),
                "arguments": (call.get("function") or {}).get("arguments"),
            }
            for call in body_json.get("tool_calls", [])
        ]
    if message.llm_role == "tool":
        result = body_json.get("result") or {}
        item["tool_result"] = {
            key: result.get(key)
            for key in (
                "action", "status", "operation_status", "error_code", "message",
                "candidate_version_id", "candidate_state", "validation_result",
                "candidate_output_sha256", "current_version_id", "last_valid_version_id",
            )
            if key in result
        }
        provider = result.get("provider") or {}
        if provider:
            item["provider"] = {
                key: provider.get(key)
                for key in (
                    "request_id", "input_sha256", "container_id", "input_file_ids",
                    "provider_file_ids", "tool_call_ids", "operation_status", "usage", "duration_ms",
                )
                if key in provider
            }
    return item


def run(env):
    """在原 Thread 和 Accepted Current 上执行限定的 Agent 编辑。"""
    started = time.perf_counter()
    if env.cr.dbname != DATABASE:
        raise RuntimeError("Unexpected database; refusing HVR continuation.")
    if any(path.exists() for path in (ROOT / "run_manifest.json", ROOT / "agent_run_trace.json", AUDIT_PATH)):
        raise RuntimeError("Continuation evidence already exists; refusing to overwrite.")

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    source = user_env["office.workbook.version"].browse(SOURCE_VERSION_ID).exists()
    session = user_env["office.mapping.session"].search([("thread_id", "=", THREAD_ID)], limit=1)
    if not thread or not source or not session:
        raise RuntimeError("The approved Thread, source version, or Session is missing.")
    if (
        thread.user_id.id != USER_ID
        or source.thread_id != thread
        or source.session_id != session
        or source.state != "accepted_current"
        or source.output_sha256 != SOURCE_SHA
        or session.current_version_id != source
    ):
        raise RuntimeError("The approved source is no longer the exact Accepted Current; refusing to edit.")
    source.output_attachment_id.check_access("read")
    if hashlib.sha256(source.output_attachment_id.raw or b"").hexdigest() != SOURCE_SHA:
        raise RuntimeError("The Accepted Current attachment SHA changed.")

    provider_model = user_env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if (
        len(provider_model) != 1
        or provider_model.provider_id.name != PROVIDER_NAME
        or provider_model.provider_id.service != "openai"
        or thread.model_id != provider_model
    ):
        raise RuntimeError("The existing Thread is not configured for the approved GPT-6 Sol model.")
    thread._office_bind_tools()
    if not {"odoo_record_retriever", "office"}.issubset(set(thread.tool_ids.mapped("name"))):
        raise RuntimeError("The existing Thread is missing Retriever or Office.")

    intent = thread.message_post(
        body=EDIT_TASK,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
    )
    env.cr.commit()

    params = user_env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    prior_value = previous.value if previous else None
    audit_ids = {
        int(value.strip())
        for value in (prior_value or "").split(",")
        if value.strip().isdigit()
    }
    audit_ids.add(THREAD_ID)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(audit_ids))))
    env.cr.commit()

    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    event_types = []
    generation_error = None
    thread_class = type(thread)
    original_prepare = thread_class._prepare_chat_kwargs

    def prepare_gpt6_kwargs(record, history, use_streaming):
        """为既有 GPT-6 Sol Chat Completions 路径沿用已验证的 reasoning 配置。"""
        values = original_prepare(record, history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    thread_class._prepare_chat_kwargs = prepare_gpt6_kwargs
    provider_started = time.perf_counter()
    try:
        for event in thread.generate():
            if isinstance(event, dict):
                event_types.append(event.get("type"))
    except Exception as exc:
        generation_error = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        thread_class._prepare_chat_kwargs = original_prepare
        try:
            if previous:
                params.set_param(AUDIT_PARAMETER, prior_value)
            else:
                current = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
                if current:
                    current.unlink()
            env.cr.commit()
        finally:
            if old_enabled is None:
                os.environ.pop("OFFICE_M4_TV_OBSERVABILITY", None)
            else:
                os.environ["OFFICE_M4_TV_OBSERVABILITY"] = old_enabled
            if old_path is None:
                os.environ.pop("OFFICE_M4_TV_PROVIDER_AUDIT_PATH", None)
            else:
                os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = old_path

    env.cr.commit()
    messages = user_env["mail.message"].search([
        ("model", "=", "llm.thread"), ("res_id", "=", THREAD_ID),
    ], order="id")
    versions = user_env["office.workbook.version"].search([("thread_id", "=", THREAD_ID)], order="id")
    sessions = user_env["office.mapping.session"].search([("thread_id", "=", THREAD_ID)], order="id")
    candidates = []
    for version in versions:
        attachment = version.output_attachment_id
        if not attachment:
            continue
        attachment.check_access("read")
        content = attachment.raw or b""
        attachment_sha = hashlib.sha256(content).hexdigest()
        output_path = ROOT / f"Candidate_v{version.id}.xlsx"
        output_path.write_bytes(content)
        os.chmod(output_path, stat.S_IRUSR | stat.S_IWUSR)
        candidates.append({
            "version_id": version.id,
            "version_no": version.version_no,
            "state": version.state,
            "validation_result": version.validation_result,
            "input_sha256": version.input_sha256,
            "output_sha256": version.output_sha256,
            "attachment_id": attachment.id,
            "attachment_sha256": attachment_sha,
            "attachment_matches_version": attachment_sha == version.output_sha256,
            "path": str(output_path.resolve()),
        })

    audit = [json.loads(line) for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    responses = [item for item in audit if item.get("event") == "provider_response_received"]
    tokens = {key: 0 for key in (
        "prompt_tokens", "completion_tokens", "cached_prompt_tokens", "reasoning_tokens", "total_tokens",
    )}
    for item in responses:
        usage = (item.get("response") or {}).get("usage") or {}
        tokens["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
        tokens["completion_tokens"] += int(usage.get("completion_tokens") or 0)
        tokens["cached_prompt_tokens"] += int(((usage.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        tokens["reasoning_tokens"] += int(((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0)
        tokens["total_tokens"] += int(usage.get("total_tokens") or 0)

    trace = {
        "thread_id": THREAD_ID,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": PROVIDER_NAME,
        "agent_model": MODEL_NAME,
        "reasoning_effort": "none",
        "source_candidate_id": SOURCE_VERSION_ID,
        "source_candidate_sha256": SOURCE_SHA,
        "edit_intent_message_id": intent.id,
        "edit_task": EDIT_TASK,
        "elapsed_seconds": round(time.perf_counter() - provider_started, 3),
        "end_to_end_elapsed_seconds": round(time.perf_counter() - started, 3),
        "event_types": event_types,
        "generation_error": generation_error,
        "provider_request_count": sum(item.get("event") == "sdk_request_submitted" for item in audit),
        "provider_response_count": len(responses),
        "provider_error_count": sum(item.get("event") == "sdk_request_error" for item in audit),
        "token_usage": tokens,
        "tool_call_count_since_edit": sum(
            len(item.get("tool_calls", []))
            for item in map(_message_summary, messages)
            if item.get("id", 0) >= intent.id
        ),
        "thread_messages_since_edit": [
            _message_summary(message) for message in messages if message.id >= intent.id
        ],
        "candidates": candidates,
        "sessions": [{
            "id": item.id,
            "current_version_id": item.current_version_id.id or False,
            "last_valid_version_id": item.last_valid_version_id.id or False,
            "state": item.state,
        } for item in sessions],
        "ui_hvr": False,
        "api_cost_usd": "UNKNOWN; no billing amount in captured provider telemetry.",
    }
    _write_json(ROOT / "agent_run_trace.json", trace)
    _write_json(ROOT / "run_manifest.json", {
        "status": "CANDIDATE_CREATED" if any(item["version_id"] != SOURCE_VERSION_ID for item in candidates) else "NO_NEW_CANDIDATE",
        "thread_id": THREAD_ID,
        "source_candidate_id": SOURCE_VERSION_ID,
        "provider": PROVIDER_NAME,
        "agent_model": MODEL_NAME,
        "candidate_ids": [item["version_id"] for item in candidates],
        "provider_requests": trace["provider_request_count"],
        "provider_responses": trace["provider_response_count"],
        "provider_errors": trace["provider_error_count"],
        "token_usage": tokens,
        "end_to_end_elapsed_seconds": trace["end_to_end_elapsed_seconds"],
        "ui_hvr": False,
    })
    print(json.dumps({
        "thread_id": THREAD_ID,
        "source_version": SOURCE_VERSION_ID,
        "candidates": candidates,
        "provider_requests": trace["provider_request_count"],
        "provider_responses": trace["provider_response_count"],
        "provider_errors": trace["provider_error_count"],
        "token_usage": tokens,
        "elapsed_seconds": trace["end_to_end_elapsed_seconds"],
        "generation_error": generation_error,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
