"""沿用现有 Odoo Thread，以 GPT-6 Sol 修订已批准作为底稿的 CMR Candidate。"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = (
    Path(__file__).resolve().parent
    if "__file__" in globals()
    else Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_CONT_V1904_20261203"
)
DATABASE = "odoo18e_llm"
USER_ID = 2
THREAD_ID = 5762
SOURCE_VERSION_ID = 1904
SOURCE_SHA = "4d6b4e973b59ea72d933bc8f31be67650d0dd9aa2c488f8b655d5ad223d1bf55"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-6-sol"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"
APPROVAL_TEXT = "接受"
EDIT_TASK = (
    "请根据已确认的出库订单 OO202611092750，使用当前 Thread 中的 CMR Excel 模板，"
    "完成英文国际公路运输运单。原始任务要求从系统获取相关业务数据，按 CMR 栏目含义填写；"
    "未知信息留空，不编造；保留原栏目编号、边框、合并单元格、版式及 A4 纵向单页打印设置；"
    "签名、盖章及实际收货确认栏留空。当前明确修改要求：将有来源支持的 UN 3480 危险品信息"
    "正确呈现在 CMR 正文；保留其他已核实业务数据和模板版式，不推断缺失的危险品分类信息。"
    "提交新 Candidate 供审核，不要 Accept 或 Finalize。"
)


def _write_json(path: Path, payload):
    """将执行结果保存为仅当前用户可读写的 JSON 证据。"""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _message_summary(message):
    """提取 Thread 消息和工具调用摘要，不复制完整 Provider 密钥或附件字节。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    row = {
        "id": message.id,
        "role": message.llm_role or None,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
    }
    if message.llm_role == "assistant":
        row["tool_calls"] = [
            {
                "call_id": item.get("id"),
                "tool": (item.get("function") or {}).get("name"),
                "arguments": (item.get("function") or {}).get("arguments"),
            }
            for item in body_json.get("tool_calls", [])
        ]
    if message.llm_role == "tool":
        result = body_json.get("result") or {}
        row["tool_result"] = {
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
            row["provider"] = {
                key: provider.get(key)
                for key in (
                    "request_id", "input_sha256", "container_id", "input_file_ids",
                    "provider_file_ids", "tool_call_ids", "operation_status", "usage", "duration_ms",
                )
                if key in provider
            }
    return row


def run(env):
    """记录已批准的中间 Accept，并在原 Thread 上执行真实 GPT-6 Sol 编辑。"""
    started = time.perf_counter()
    if env.cr.dbname != DATABASE:
        raise RuntimeError("Unexpected database; refusing HVR continuation.")
    if any(path.exists() for path in (ROOT / "run_manifest.json", ROOT / "agent_run_trace.json", AUDIT_PATH)):
        raise RuntimeError("Continuation evidence already exists; refusing to overwrite.")

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    candidate = user_env["office.workbook.version"].browse(SOURCE_VERSION_ID).exists()
    session = user_env["office.mapping.session"].search([("thread_id", "=", THREAD_ID)], limit=1)
    if not thread or not candidate or not session:
        raise RuntimeError("The approved Thread, Candidate, or version Session is missing.")
    if (
        thread.user_id.id != USER_ID
        or candidate.thread_id != thread
        or candidate.session_id != session
        or candidate.state != "partially_verified"
        or candidate.output_sha256 != SOURCE_SHA
        or session.current_version_id
    ):
        raise RuntimeError("Candidate or Current state changed; refusing the approved transition.")

    candidate.output_attachment_id.check_access("read")
    if hashlib.sha256(candidate.output_attachment_id.raw or b"").hexdigest() != SOURCE_SHA:
        raise RuntimeError("The Candidate attachment SHA does not match the approved source SHA.")

    # 记录真实的 Codex 用户授权来源，避免把 Agent 自述或测试程序判断冒充用户决定。
    decision = thread.message_post(
        body=APPROVAL_TEXT,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
    )
    tool_message = thread.message_post(
        body="Office accept Candidate v1904",
        body_json={"type": "tool_execution", "tool_name": "office", "status": "executing"},
        llm_role="tool",
        author_id=False,
    )
    office_tool = user_env["office.mapping.tool"].with_context(message=tool_message)
    accept_result = office_tool.office(action="accept", candidate_version_id=SOURCE_VERSION_ID)
    tool_message.write({
        "body_json": {
            "type": "tool_execution", "tool_name": "office", "status": "completed", "result": accept_result,
        }
    })
    env.cr.commit()
    session.invalidate_recordset()
    candidate.invalidate_recordset()
    if accept_result.get("operation_status") != "accepted_current" or session.current_version_id != candidate:
        _write_json(ROOT / "accept_result.json", {
            "thread_id": THREAD_ID,
            "user_decision_message_id": decision.id,
            "tool_result_message_id": tool_message.id,
            "result": accept_result,
        })
        raise RuntimeError("Existing Candidate acceptance flow did not advance v1904 to Current.")

    intent = thread.message_post(
        body=EDIT_TASK,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
    )
    env.cr.commit()

    provider_model = user_env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if (
        len(provider_model) != 1
        or provider_model.provider_id.name != PROVIDER_NAME
        or provider_model.provider_id.service != "openai"
    ):
        raise RuntimeError("The approved GPT-6 Sol model/provider is unavailable or ambiguous.")
    thread.invalidate_recordset()
    if thread.model_id != provider_model:
        raise RuntimeError("Existing Thread is not configured for GPT-6 Sol.")
    thread._office_bind_tools()
    required_tools = {"odoo_record_retriever", "office"}
    if not required_tools.issubset(set(thread.tool_ids.mapped("name"))):
        raise RuntimeError("The existing Thread is missing Retriever or Office.")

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
    original_prepare = type(thread)._prepare_chat_kwargs

    def prepare_gpt6_kwargs(record, history, use_streaming):
        values = original_prepare(record, history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    type(thread)._prepare_chat_kwargs = prepare_gpt6_kwargs
    provider_started = time.perf_counter()
    try:
        for event in thread.generate():
            if isinstance(event, dict):
                event_types.append(event.get("type"))
    except Exception as exc:
        generation_error = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        type(thread)._prepare_chat_kwargs = original_prepare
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
        actual_sha = hashlib.sha256(content).hexdigest()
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
            "attachment_sha256": actual_sha,
            "attachment_matches_version": actual_sha == version.output_sha256,
            "path": str(output_path.resolve()),
        })

    audit = [json.loads(line) for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    responses = [row for row in audit if row.get("event") == "provider_response_received"]
    token_totals = {key: 0 for key in ("prompt_tokens", "completion_tokens", "cached_prompt_tokens", "reasoning_tokens", "total_tokens")}
    for row in responses:
        usage = (row.get("response") or {}).get("usage") or {}
        token_totals["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
        token_totals["completion_tokens"] += int(usage.get("completion_tokens") or 0)
        token_totals["cached_prompt_tokens"] += int(((usage.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        token_totals["reasoning_tokens"] += int(((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0)
        token_totals["total_tokens"] += int(usage.get("total_tokens") or 0)

    trace = {
        "thread_id": THREAD_ID,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": PROVIDER_NAME,
        "agent_model": MODEL_NAME,
        "reasoning_effort": "none",
        "source_candidate_id": SOURCE_VERSION_ID,
        "source_candidate_sha256": SOURCE_SHA,
        "acceptance_message_id": decision.id,
        "acceptance_decision_text": APPROVAL_TEXT,
        "acceptance_authorization_origin": "The project owner explicitly approved Candidate v1904 as Current in the Codex conversation; this exact decision is transcribed into the existing Odoo review flow.",
        "acceptance_tool_result": accept_result,
        "edit_intent_message_id": intent.id,
        "task_elapsed_seconds": round(time.perf_counter() - provider_started, 3),
        "end_to_end_elapsed_seconds": round(time.perf_counter() - started, 3),
        "event_types": event_types,
        "generation_error": generation_error,
        "provider_request_count": sum(row.get("event") == "sdk_request_submitted" for row in audit),
        "provider_response_count": len(responses),
        "provider_error_count": sum(row.get("event") == "sdk_request_error" for row in audit),
        "token_usage": token_totals,
        "tool_call_count": sum(len(row.get("tool_calls", [])) for row in map(_message_summary, messages)),
        "thread_messages": [_message_summary(message) for message in messages if message.id >= decision.id],
        "candidates": candidates,
        "sessions": [{
            "id": item.id,
            "state": item.state,
            "current_version_id": item.current_version_id.id or False,
            "last_valid_version_id": item.last_valid_version_id.id or False,
        } for item in sessions],
        "ui_download_observed": False,
        "api_cost_usd": "UNKNOWN; provider telemetry did not include billing amount.",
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
        "token_usage": token_totals,
        "end_to_end_elapsed_seconds": trace["end_to_end_elapsed_seconds"],
        "ui_hvr": False,
    })
    print(json.dumps({
        "thread_id": THREAD_ID,
        "source_version": SOURCE_VERSION_ID,
        "candidate_versions": candidates,
        "provider_requests": trace["provider_request_count"],
        "provider_responses": trace["provider_response_count"],
        "provider_errors": trace["provider_error_count"],
        "token_usage": token_totals,
        "elapsed_seconds": trace["end_to_end_elapsed_seconds"],
        "generation_error": generation_error,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
