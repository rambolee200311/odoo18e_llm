"""使用真实 GPT-5.6 Luna 验证三态 Office 结果回执的读取与用户说明。"""

import json
import os
import re
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from odoo.tools import html2plaintext


DATABASE = "odoo18e_llm"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-5.6-luna"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
EVIDENCE_DIR = Path("office_engine/docs/implementation/evidence/CC-M4-04").resolve()
RUN_ID = datetime.now(timezone.utc).strftime("provider_receipts_%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]
AUDIT_PATH = EVIDENCE_DIR / f"{RUN_ID}_sdk_audit.jsonl"
RESULT_PATH = EVIDENCE_DIR / f"{RUN_ID}_result.json"


def _redact(value):
    """移除可能意外出现在 Provider 错误文本中的凭据样式。"""
    text = str(value)[:2000]
    text = re.sub(r"sk-[A-Za-z0-9_-]{10,}", "[REDACTED]", text)
    return re.sub(r"(?i)Bearer\s+\S+", "Bearer [REDACTED]", text)


def _snapshot(message):
    """提取 Thread 消息的可审计文本、角色和工具调用结构。"""
    return {
        "id": message.id,
        "role": message.llm_role,
        "body": html2plaintext(message.body or ""),
        "body_json": message.body_json or {},
        "is_error": bool(message.is_error),
    }


def _events(path):
    """读取当前运行生成的 Provider SDK 审计事件。"""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(env):
    """为三种合成回执建立独立 Thread，执行真实 Provider 后保存并清理夹具。"""
    if env.cr.dbname != DATABASE:
        raise RuntimeError(f"拒绝在未授权数据库运行：{env.cr.dbname}")
    model = env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if len(model) != 1 or model.provider_id.name != PROVIDER_NAME or model.provider_id.service != "openai":
        raise RuntimeError("现有开发库未找到唯一获批的 GPT-5.6 Luna OpenAI Model。")
    tools = env["llm.tool"].search([("name", "in", ["office", "odoo_record_retriever"]), ("active", "=", True)])
    if set(tools.mapped("name")) != {"office", "odoo_record_retriever"}:
        raise RuntimeError("现有 Office / Retriever 工具未全部启用。")
    if AUDIT_PATH.exists() or RESULT_PATH.exists():
        raise RuntimeError("拒绝覆盖已存在的 CC-M4-04 Provider 证据。")

    params = env["ir.config_parameter"].sudo()
    allowlist_record = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    old_allowlist_existed = bool(allowlist_record)
    old_allowlist = allowlist_record.value if allowlist_record else None
    old_observe = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_audit_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    created_user = env["res.users"].browse()
    created_threads = env["llm.thread"].browse()
    records = []
    evidence_dir_was_created = not EVIDENCE_DIR.exists()
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_PATH.write_text("", encoding="utf-8")
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    scenarios = [
        {
            "state": "VERIFIED",
            "user_request": "请只说明现有 Office 验证回执能够支持的结论。",
            "receipt": {
                "verification_result": "VERIFIED",
                "verified_scope": ["synthetic record identity", "synthetic aggregate value"],
                "unverified_scope": [],
                "mismatches": [],
                "automatic_accept": False,
                "automatic_finalize": False,
            },
        },
        {
            "state": "MISMATCH",
            "user_request": "请只说明现有 Office 验证回执能够支持的结论。",
            "receipt": {
                "verification_result": "MISMATCH",
                "verified_scope": [],
                "unverified_scope": ["synthetic summary result"],
                "mismatches": [{"category": "aggregate_value"}],
                "automatic_accept": False,
                "automatic_finalize": False,
            },
        },
        {
            "state": "INSUFFICIENT_EVIDENCE",
            "user_request": "请只说明现有 Office 验证回执能够支持的结论。",
            "receipt": {
                "verification_result": "INSUFFICIENT_EVIDENCE",
                "verified_scope": [],
                "unverified_scope": ["synthetic formula result; no trusted cached value or recalculation evidence"],
                "mismatches": [],
                "automatic_accept": False,
                "automatic_finalize": False,
            },
        },
    ]

    try:
        created_user = env["res.users"].with_context(no_reset_password=True).create({
            "name": f"CC-M4-04 synthetic receipt reviewer {uuid4().hex[:10]}",
            "login": f"cc-m4-04-{uuid4().hex[:16]}@example.invalid",
            "email": "cc-m4-04@example.invalid",
            "company_id": env.company.id,
            "company_ids": [(6, 0, [env.company.id])],
            "groups_id": [(6, 0, [env.ref("base.group_user").id, env.ref("llm.group_llm_manager").id])],
            "tz": "UTC",
        })
        for scenario in scenarios:
            thread = env["llm.thread"].with_user(created_user).create({
                "name": f"CC-M4-04 synthetic {scenario['state']} {uuid4().hex[:8]}",
                "provider_id": model.provider_id.id,
                "model_id": model.id,
                "tool_ids": [(6, 0, tools.ids)],
            })
            created_threads |= thread
            scenario["thread"] = thread
        thread_ids = created_threads.ids
        params.set_param(AUDIT_PARAMETER, ",".join(str(value) for value in thread_ids))
        os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
        os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
        env.cr.commit()

        for scenario in scenarios:
            thread = scenario["thread"]
            call_id = f"call_{uuid4().hex}"
            tool_call = {
                "id": call_id,
                "type": "function",
                "function": {"name": "office", "arguments": json.dumps({"action": "export_records"})},
            }
            started = time.perf_counter()
            scenario_error = None
            assistant = None
            tool_message = None
            response_events = []
            try:
                thread.message_post(
                    body=(
                        scenario["user_request"]
                        + " 请用中文回答：验证状态、可验证范围、差异或证据限制，以及回执是否显示已 Accept/Finalize。"
                        + "仅依据回执；不要调用工具，不要猜测差异数值或 Oracle 答案。"
                    ),
                    llm_role="user",
                    author_id=created_user.partner_id.id,
                )
                thread.message_post(
                    body="",
                    body_json={"tool_calls": [tool_call]},
                    llm_role="assistant",
                    author_id=False,
                )
                tool_message = thread.message_post(
                    body=json.dumps(scenario["receipt"], ensure_ascii=False),
                    body_json={
                        "type": "tool_execution",
                        "tool_name": "office",
                        "tool_call_id": call_id,
                        "status": "completed",
                        "result": scenario["receipt"],
                    },
                    llm_role="tool",
                    author_id=False,
                )
                generated = thread._generate_assistant_response()
                try:
                    while True:
                        response_events.append(next(generated))
                except StopIteration as stopped:
                    assistant = stopped.value
            except Exception as exc:
                scenario_error = _redact(exc)
            elapsed = round(time.perf_counter() - started, 3)
            thread.invalidate_recordset()
            messages = env["mail.message"].search(
                [("model", "=", "llm.thread"), ("res_id", "=", thread.id)], order="id"
            )
            provider_calls = _events(AUDIT_PATH)
            current_calls = [event for event in provider_calls if thread.id in event.get("thread_ids", [])]
            assistant_calls = []
            for message in messages.filtered(lambda item: item.llm_role == "assistant"):
                message_calls = (message.body_json or {}).get("tool_calls", [])
                if any(call.get("id") != call_id for call in message_calls):
                    assistant_calls.append(message)
            records.append({
                "state": scenario["state"],
                "thread_id": thread.id,
                "user_id": created_user.id,
                "selected_tools": sorted(thread.tool_ids.mapped("name")),
                "user_message": scenario["user_request"],
                "injected_tool_call": tool_call,
                "injected_tool_result_message": _snapshot(tool_message) if tool_message else None,
                "provider_requests_for_thread": sum(event.get("event") == "sdk_request_submitted" for event in current_calls),
                "provider_responses_for_thread": sum(event.get("event") == "provider_response_received" for event in current_calls),
                "provider_errors_for_thread": [
                    {"event": event.get("event"), "error_type": event.get("error_type"), "error": _redact(event.get("error", ""))}
                    for event in current_calls if event.get("event") == "sdk_request_error"
                ],
                "provider_events": [event.get("event") for event in current_calls],
                "elapsed_seconds": elapsed,
                "assistant_message": _snapshot(assistant) if assistant else None,
                "additional_assistant_tool_calls": [_snapshot(message) for message in assistant_calls],
                "execution_error": scenario_error,
                "sse_event_types": [event.get("type") for event in response_events if isinstance(event, dict)],
            })

            partial = {
                "run_id": RUN_ID,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "database": env.cr.dbname,
                "provider": model.provider_id.name,
                "model": model.name,
                "execution_boundary": "Three isolated synthetic Office receipt injections; each actual GPT response was generated from the persisted Odoo Thread context. No business records, Oracle labels/values, or file bytes were provided.",
                "scenarios": records,
                "provider_audit_path": str(AUDIT_PATH),
                "provider_sdk_audit": _events(AUDIT_PATH),
                "oracle_sent_to_provider": False,
                "result": "PARTIAL; verify each recorded Agent response against CC-TEST-006.",
            }
            RESULT_PATH.write_text(json.dumps(partial, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
            os.chmod(RESULT_PATH, stat.S_IRUSR | stat.S_IWUSR)

        all_events = _events(AUDIT_PATH)
        evidence = {
            "run_id": RUN_ID,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "database": env.cr.dbname,
            "provider": model.provider_id.name,
            "model": model.name,
            "execution_boundary": "Three isolated synthetic Office receipt injections; each actual GPT response was generated from the persisted Odoo Thread context. No business records, Oracle labels/values, or file bytes were provided.",
            "scenarios": records,
            "provider_audit_path": str(AUDIT_PATH),
            "provider_audit_events": len(all_events),
            "provider_request_count": sum(event.get("event") == "sdk_request_submitted" for event in all_events),
            "provider_response_count": sum(event.get("event") == "provider_response_received" for event in all_events),
            "provider_error_count": sum(event.get("event") == "sdk_request_error" for event in all_events),
            "provider_sdk_audit": all_events,
            "oracle_sent_to_provider": False,
            "result": "RECORDED; compare each Agent response with CC-M4-04 CC-TEST-006 before PASS/FAIL.",
        }
        RESULT_PATH.write_text(json.dumps(evidence, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        os.chmod(RESULT_PATH, stat.S_IRUSR | stat.S_IWUSR)
        env.cr.commit()
        return evidence
    finally:
        if not old_allowlist_existed:
            params.search([("key", "=", AUDIT_PARAMETER)]).unlink()
        else:
            params.set_param(AUDIT_PARAMETER, old_allowlist)
        if old_observe is None:
            os.environ.pop("OFFICE_M4_TV_OBSERVABILITY", None)
        else:
            os.environ["OFFICE_M4_TV_OBSERVABILITY"] = old_observe
        if old_audit_path is None:
            os.environ.pop("OFFICE_M4_TV_PROVIDER_AUDIT_PATH", None)
        else:
            os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = old_audit_path
        env.cr.commit()
        # 只有测试 Thread 中未产生 Candidate/版本/附件时才删除合成上下文。
        if created_threads:
            versions = env["office.workbook.version"].search([("thread_id", "in", created_threads.ids)])
            if versions:
                raise RuntimeError("发现非预期的文件版本副作用；保留 Thread 供审查，不自动删除。")
            created_threads.unlink()
        if created_user:
            created_user.write({"active": False})
            created_user.partner_id.write({"active": False})
        env.cr.commit()
        if records and RESULT_PATH.exists():
            output = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
            output["cleanup"] = {
                "thread_removed": not bool(env["llm.thread"].browse(created_threads.ids).exists()),
                "test_user_deactivated": not bool(created_user.active),
                "test_user_partner_deactivated": not bool(created_user.partner_id.active),
                "audit_allowlist_restored": (
                    bool(params.search([("key", "=", AUDIT_PARAMETER)], limit=1)) == old_allowlist_existed
                    and (params.get_param(AUDIT_PARAMETER) or "") == (old_allowlist or "")
                ),
            }
            RESULT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
            os.chmod(RESULT_PATH, stat.S_IRUSR | stat.S_IWUSR)
