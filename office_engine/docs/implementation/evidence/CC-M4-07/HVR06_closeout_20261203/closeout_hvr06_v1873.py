"""在原 Thread 中完成已通过 Oracle 的 Candidate 1873 标准确认交付。"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path(
    "/Users/lijianqiang/Documents/odoo18e_llm/office_engine/docs/implementation/evidence/"
    "CC-M4-07/HVR06_closeout_20261203"
)
THREAD_ID = 5721
VERSION_ID = 1873
USER_ID = 2
EXPECTED_SHA = "8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"


def _dump(path: Path, value):
    """将运行证据以仅当前用户可读写的权限写入 JSON 文件。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _message_evidence(messages):
    """保存 Thread 消息、工具参数与结构化回执，不保存 Retriever 原始业务行。"""
    result = []
    for message in messages:
        body_json = message.body_json if isinstance(message.body_json, dict) else {}
        item = {
            "id": message.id,
            "role": message.llm_role or None,
            "body": html2plaintext(message.body or ""),
            "is_error": bool(message.is_error),
            "tool_calls": [],
            "tool_result": None,
        }
        for call in body_json.get("tool_calls", []) if isinstance(body_json, dict) else []:
            fn = call.get("function") or {}
            item["tool_calls"].append({
                "call_id": call.get("id"),
                "tool": fn.get("name"),
                "arguments": fn.get("arguments"),
            })
        if message.llm_role == "tool":
            tool_result = body_json.get("result")
            if isinstance(tool_result, dict):
                item["tool_result"] = {
                    "tool_name": body_json.get("tool_name"),
                    "status": tool_result.get("status"),
                    "operation_status": tool_result.get("operation_status"),
                    "error_code": tool_result.get("error_code"),
                    "message": tool_result.get("message"),
                    "candidate_version_id": tool_result.get("candidate_version_id"),
                    "candidate_state": tool_result.get("candidate_state"),
                    "current_version_id": tool_result.get("current_version_id"),
                    "last_valid_version_id": tool_result.get("last_valid_version_id"),
                    "version_id": tool_result.get("version_id"),
                    "version_no": tool_result.get("version_no"),
                    "attachment_id": tool_result.get("attachment_id"),
                    "sha256": tool_result.get("sha256"),
                    "delivery_state": tool_result.get("delivery_state"),
                    "result_keys": sorted(tool_result),
                }
        result.append(item)
    return result


def run(env):
    """校验已批准候选，依次调用原 Thread Agent 接受和最终交付动作。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("Unexpected database; refusing HVR closeout.")
    if any(p.exists() for p in [ROOT / "closeout_result.json", ROOT / "agent_run_trace.json", AUDIT_PATH]):
        raise RuntimeError("Evidence path already exists; refusing to overwrite.")
    ROOT.mkdir(parents=True, exist_ok=True)
    os.chmod(ROOT, stat.S_IRWXU)

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    version = user_env["office.workbook.version"].browse(VERSION_ID).exists()
    if not thread or not version:
        raise RuntimeError("The original Thread or Candidate is unavailable.")
    if thread.user_id.id != USER_ID or version.thread_id.id != THREAD_ID:
        raise RuntimeError("Candidate ownership/thread binding does not match.")
    if version.state not in {"partially_verified", "verified"}:
        raise RuntimeError(f"Candidate is not awaiting acceptance: {version.state}")
    if version.validation_result not in {"PARTIALLY_VERIFIED", "VERIFIED"}:
        raise RuntimeError(f"Unexpected validation result: {version.validation_result}")
    if version.output_sha256 != EXPECTED_SHA:
        raise RuntimeError("Candidate SHA differs from the independently reviewed artifact.")
    attachment = version.output_attachment_id
    if not attachment:
        raise RuntimeError("Candidate attachment is unavailable.")
    attachment.check_access("read")
    raw = base64.b64decode(attachment.datas or b"")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA:
        raise RuntimeError("Candidate attachment bytes fail the known Oracle-passed SHA check.")
    candidate_copy = ROOT / "HVR06_v1873_candidate.xlsx"
    candidate_copy.write_bytes(raw)
    os.chmod(candidate_copy, stat.S_IRUSR | stat.S_IWUSR)

    provider = thread.provider_id
    model = thread.model_id
    if model.name != "gpt-5.6-sol" or model.provider_id != provider or provider.service != "openai":
        raise RuntimeError("The existing Agent model is not the approved provisional GPT-5.6 Sol baseline.")
    if version.provider_model and version.provider_model != model.name:
        raise RuntimeError("The stored Candidate Provider model does not match the Thread Agent model.")
    if "office" not in thread.tool_ids.mapped("name"):
        raise RuntimeError("The original Thread does not have the Office tool bound.")

    params = env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    audit_existed = bool(previous)
    previous_value = previous.value if previous else None
    allowed = {
        int(value.strip())
        for value in (previous_value or "").split(",")
        if value.strip().isdigit()
    }
    allowed.add(THREAD_ID)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(allowed))))
    env.cr.commit()

    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    run_rows = []
    try:
        for action, user_text in [
            ("accept", "接受"),
            ("finalize", "确认并生成正式文件"),
        ]:
            before_ids = set(user_env["mail.message"].search([
                ("model", "=", "llm.thread"), ("res_id", "=", THREAD_ID)
            ]).ids)
            started = time.perf_counter()
            event_types = []
            exception = None
            try:
                for event in thread.generate(user_message_body=user_text, attachment_ids=[]):
                    if isinstance(event, dict):
                        event_types.append(event.get("type"))
            except Exception as exc:
                exception = {"type": type(exc).__name__, "message": str(exc)[:1000]}
            elapsed = round(time.perf_counter() - started, 3)
            env.cr.commit()
            version.invalidate_recordset()
            session = version.session_id
            session.invalidate_recordset()
            after_msgs = user_env["mail.message"].search([
                ("model", "=", "llm.thread"), ("res_id", "=", THREAD_ID)
            ], order="id")
            new_msgs = after_msgs.filtered(lambda m: m.id not in before_ids)
            row = {
                "action": action,
                "user_message": user_text,
                "event_types": event_types,
                "exception": exception,
                "elapsed_seconds": elapsed,
                "new_message_ids": new_msgs.ids,
                "candidate_state": version.state,
                "validation_result": version.validation_result,
                "session_state": session.state,
                "current_version_id": session.current_version_id.id,
                "last_valid_version_id": session.last_valid_version_id.id,
            }
            run_rows.append(row)
            if action == "accept":
                if version.state not in {"accepted_current", "finalized"}:
                    break
            elif version.state != "finalized":
                break

        messages = user_env["mail.message"].search([
            ("model", "=", "llm.thread"), ("res_id", "=", THREAD_ID)
        ], order="id")
        usage = user_env["office.llm.usage"].search([("thread_id", "=", THREAD_ID)], order="id")
        version.invalidate_recordset()
        session = version.session_id
        session.invalidate_recordset()
        final_attachment = version.final_attachment_id if "final_attachment_id" in version._fields else False
        if not final_attachment and version.state == "finalized":
            finalize_msgs = messages.filtered(lambda m: m.llm_role == "tool")
            for msg in reversed(finalize_msgs):
                result = (msg.body_json or {}).get("result") if isinstance(msg.body_json, dict) else None
                aid = result.get("attachment_id") if isinstance(result, dict) else None
                if aid:
                    final_attachment = user_env["ir.attachment"].browse(aid).exists()
                    if final_attachment:
                        break
        final_receipt = None
        if final_attachment:
            final_attachment.check_access("read")
            final_raw = base64.b64decode(final_attachment.datas or b"")
            final_sha = hashlib.sha256(final_raw).hexdigest()
            final_path = ROOT / "HVR06_v1873_final.xlsx"
            final_path.write_bytes(final_raw)
            os.chmod(final_path, stat.S_IRUSR | stat.S_IWUSR)
            final_receipt = {
                "attachment_id": final_attachment.id,
                "filename": final_attachment.name,
                "mimetype": final_attachment.mimetype,
                "bytes": len(final_raw),
                "sha256": final_sha,
                "same_bytes_as_candidate": final_sha == EXPECTED_SHA,
            }

        trace = {
            "thread_id": THREAD_ID,
            "database": env.cr.dbname,
            "user_id": USER_ID,
            "provider": provider.name,
            "agent_model": model.name,
            "hosted_ci_model": version.provider_model,
            "provider_usage_prior_candidate": json.loads(version.provider_usage_json or "{}"),
            "runs": run_rows,
            "messages": _message_evidence(messages),
            "office_usage_records": [
                {
                    "model": row.model_name,
                    "provider": row.provider_code,
                    "prompt_tokens": row.prompt_tokens,
                    "completion_tokens": row.completion_tokens,
                    "total_tokens": row.total_tokens,
                    "outcome": row.outcome,
                    "error_code": row.error_code,
                }
                for row in usage
            ],
            "candidate": {
                "id": version.id,
                "state": version.state,
                "validation_result": version.validation_result,
                "sha256": version.output_sha256,
                "validation_profile": version.validation_profile if "validation_profile" in version._fields else None,
            },
            "session": {
                "id": session.id,
                "state": session.state,
                "current_version_id": session.current_version_id.id,
                "last_valid_version_id": session.last_valid_version_id.id,
            },
            "final_attachment": final_receipt,
            "ui_download_observed": False,
        }
        _dump(ROOT / "agent_run_trace.json", trace)
        _dump(ROOT / "closeout_result.json", {
            "status": "FINALIZED" if version.state == "finalized" and final_receipt else "INCOMPLETE",
            "thread_id": THREAD_ID,
            "candidate_id": VERSION_ID,
            "candidate_sha256": EXPECTED_SHA,
            "runs": run_rows,
            "final_attachment": final_receipt,
            "ui_download_observed": False,
            "limits": ["Odoo Shell 按钮/附件服务路径完成确认与附件投递；本轮没有实际浏览器下载事件。"],
        })
    finally:
        if audit_existed:
            params.set_param(AUDIT_PARAMETER, previous_value)
        else:
            current = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
            if current:
                current.unlink()
        env.cr.commit()
        if old_enabled is None:
            os.environ.pop("OFFICE_M4_TV_OBSERVABILITY", None)
        else:
            os.environ["OFFICE_M4_TV_OBSERVABILITY"] = old_enabled
        if old_path is None:
            os.environ.pop("OFFICE_M4_TV_PROVIDER_AUDIT_PATH", None)
        else:
            os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = old_path

    print(json.dumps(json.loads((ROOT / "closeout_result.json").read_text(encoding="utf-8")), ensure_ascii=False, indent=2))


run(env)
