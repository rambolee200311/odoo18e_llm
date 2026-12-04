"""通过原 HVR-07 Agent Thread 请求修订 CMR Candidate，不改变产品实现。"""

from __future__ import annotations

import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_AFTER_ACL_20261203"
THREAD_ID = 5760
USER_ID = 2
MODEL_NAME = "gpt-6-luna"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_revision_audit.jsonl"
FEEDBACK = (
    "请检查刚生成的 CMR 候选工作簿并在原模板基础上修订，提交新 Candidate 供审核，不要 Accept 或 Finalize。"
    "保留 CMR 工作表原有栏目编号、边框、合并单元格和 A4 纵向单页布局；当前有些长文本在打印时被截断，请调整措辞或版面参数，使所有已填写内容完整可读且不越过单元格边界。"
    "只把有业务数据依据的信息填入 CMR。仓库计划时间或仓库拣货时间不能表述为承运人实际接管时间；无法确认的接管日期保持空白，并在 Review Notes 说明。"
    "请重新核查已收集的包裹数据：若其中有可靠的体积数据，将其填写到对应的 CMR 栏目；没有来源依据的内容继续留空。"
    "保持产品行、数量、ADR/UN 信息、收货方和地址等已核实内容准确；所有签名、盖章及实际收货确认栏目仍保持空白。"
)


def _write_json(path: Path, value):
    """将本次 Provider 复测摘要以仅当前用户可读写的权限保存。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _message_summary(message):
    """提取 Agent、工具和错误的摘要以供复测审计。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    row = {
        "id": message.id,
        "role": message.llm_role or None,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
        "tool_calls": [],
        "tool_result": None,
    }
    for call in body_json.get("tool_calls", []):
        function = call.get("function") or {}
        row["tool_calls"].append({
            "call_id": call.get("id"),
            "tool": function.get("name"),
            "arguments": function.get("arguments"),
        })
    if message.llm_role == "tool":
        result = body_json.get("result")
        if isinstance(result, dict):
            row["tool_result"] = {
                key: result.get(key)
                for key in [
                    "status", "operation_status", "error_code", "message", "record_count",
                    "returned_count", "source_record_count", "source_relation_record_count",
                    "candidate_version_id", "candidate_state", "candidate_output_sha256",
                    "validation_result", "verification_result", "delivery_state",
                ]
                if key in result
            }
    return row


def run(env):
    """追加自然语言审阅意见并通过既有 Thread.generate 调用真实 Agent。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在验收开发库之外执行 Agent 复测。")
    if AUDIT_PATH.exists():
        raise RuntimeError("复测审计文件已存在，拒绝覆盖。")

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    if not thread or thread.user_id.id != USER_ID or thread.model_id.name != MODEL_NAME:
        raise RuntimeError("验收 Thread、用户或模型不匹配。")
    if thread.provider_id.service != "openai":
        raise RuntimeError("Thread Provider 不符合原始验收配置。")
    latest = user_env["office.workbook.version"].search([("thread_id", "=", THREAD_ID)], order="id desc", limit=1)
    if latest.id != 1900 or latest.state not in {"candidate", "partially_verified"}:
        raise RuntimeError(f"当前版本状态变化，停止复测：version={latest.id}, state={latest.state}")

    thread._office_bind_tools()
    thread.message_post(
        body=FEEDBACK,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
    )
    thread._office_bind_tools()

    params = user_env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    audit_existed = bool(previous)
    previous_value = previous.value if previous else None
    enabled_ids = {
        int(value.strip())
        for value in (previous_value or "").split(",")
        if value.strip().isdigit()
    }
    enabled_ids.add(THREAD_ID)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(enabled_ids))))
    env.cr.commit()

    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    started = time.perf_counter()
    event_types = []
    exception = None
    thread_class = type(thread)
    original_prepare = thread_class._prepare_chat_kwargs

    def _prepare_gpt6_kwargs(record, message_history, use_streaming):
        """保持 GPT-6 Luna 的已验证 reasoning 参数，不修改 Tool Schema。"""
        values = original_prepare(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    thread_class._prepare_chat_kwargs = _prepare_gpt6_kwargs
    try:
        for event in thread.generate():
            if isinstance(event, dict):
                event_types.append(event.get("type"))
    except Exception as exc:
        exception = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        thread_class._prepare_chat_kwargs = original_prepare
    elapsed = round(time.perf_counter() - started, 3)
    env.cr.commit()

    try:
        if audit_existed:
            params.set_param(AUDIT_PARAMETER, previous_value)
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

    messages = user_env["mail.message"].search([("model", "=", "llm.thread"), ("res_id", "=", THREAD_ID)], order="id")
    versions = user_env["office.workbook.version"].search([("thread_id", "=", THREAD_ID)], order="id")
    result = {
        "thread_id": THREAD_ID,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": thread.provider_id.name,
        "agent_model": thread.model_id.name,
        "reasoning_effort": "none",
        "review_feedback": FEEDBACK,
        "elapsed_seconds": elapsed,
        "event_types": event_types,
        "exception": exception,
        "message_count": len(messages),
        "messages": [_message_summary(message) for message in messages[-40:]],
        "versions": [{
            "id": version.id,
            "version_no": version.version_no,
            "state": version.state,
            "validation_result": version.validation_result,
            "output_sha256": version.output_sha256,
            "attachment_id": version.output_attachment_id.id,
            "filename": version.output_attachment_id.name,
            "byte_size": len(version.output_attachment_id.raw or b""),
        } for version in versions],
    }
    _write_json(ROOT / "revision_run_manifest.json", result)
    print(json.dumps({
        "thread_id": THREAD_ID,
        "elapsed_seconds": elapsed,
        "event_count": len(event_types),
        "message_count": len(messages),
        "candidate_versions": len(versions),
        "latest_version_id": versions[-1].id if versions else None,
        "latest_state": versions[-1].state if versions else None,
        "provider_audit": str(AUDIT_PATH),
        "exception": exception,
    }, ensure_ascii=False))


run(env)
