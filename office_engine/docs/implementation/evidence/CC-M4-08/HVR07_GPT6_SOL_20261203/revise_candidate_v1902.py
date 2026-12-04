"""基于真实审阅差异，通过原 HVR Thread 请求一次 CMR Candidate 修订。"""

from __future__ import annotations

import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_20261203"
THREAD_ID = 5761
USER_ID = 2
MODEL_NAME = "gpt-6-sol"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_revision_audit.jsonl"
FEEDBACK = (
    "我检查了候选工作簿，发现两处需要修订。请在本线程当前候选的基础上继续修改，提交新的 Candidate 供审核，不要 Accept 或 Finalize。"
    "第一，CMR 第4栏的仓库地点文字在打印预览中被截断。只有无法证实实际承运人接管时间时，整栏保持空白；把仓库、计划或拣货信息与实际承运人接管区分开，在审阅说明中解释即可。"
    "第二，包裹记录含有可验证的尺寸和体积资料。请先从 Odoo 核对这些现有记录，再按 CMR 体积栏目的含义填入真实数据，不要漏掉已有来源，也不要推算缺失信息。"
    "请确保 CMR 表单内所有已填内容打印时均完整可读、不截断、不越界；保持模板原编号、边框、合并单元格和 A4 纵向单页设置。"
    "其余已核实的收货方、地址、产品行、数量、包装数、毛重和 ADR/UN 信息保持准确；未知字段留空，签名、盖章和实际收货确认留空。"
)


def _write_json(path: Path, value):
    """保存仅供当前用户访问的真实 Provider 复测摘要。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def run(env):
    """通过既有 Thread Agent 调用链提交审阅意见并运行 GPT-6 Sol。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在验收开发库之外执行修订。")
    if AUDIT_PATH.exists():
        raise RuntimeError("复测审计文件已存在，拒绝覆盖。")

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    if not thread or thread.user_id.id != USER_ID or thread.model_id.name != MODEL_NAME:
        raise RuntimeError("HVR Thread、用户或模型不匹配。")
    latest = user_env["office.workbook.version"].search([("thread_id", "=", THREAD_ID)], order="id desc", limit=1)
    if latest.id != 1902 or latest.state not in {"candidate", "partially_verified"}:
        raise RuntimeError(f"Candidate 状态有变化，停止修订：{latest.id}/{latest.state}")

    thread._office_bind_tools()
    thread.message_post(body=FEEDBACK, llm_role="user", author_id=user_env.user.partner_id.id)
    thread._office_bind_tools()

    params = user_env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    audit_existed = bool(previous)
    previous_value = previous.value if previous else None
    enabled = {int(x.strip()) for x in (previous_value or "").split(",") if x.strip().isdigit()}
    enabled.add(THREAD_ID)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(enabled))))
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
    cls = type(thread)
    original_prepare = cls._prepare_chat_kwargs

    def _prepare_gpt6_kwargs(record, message_history, use_streaming):
        """保持原 GPT-6 Sol 调用配置，不改变工具 Schema。"""
        values = original_prepare(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    cls._prepare_chat_kwargs = _prepare_gpt6_kwargs
    try:
        for event in thread.generate():
            if isinstance(event, dict):
                event_types.append(event.get("type"))
    except Exception as exc:
        exception = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        cls._prepare_chat_kwargs = original_prepare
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
    version_summaries = []
    for version in versions:
        attachment = version.output_attachment_id
        data = attachment.raw or b""
        target = ROOT / f"Candidate_v{version.id}.xlsx"
        if version.id > 1902 and data:
            target.write_bytes(data)
            os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
        version_summaries.append({
            "id": version.id,
            "version_no": version.version_no,
            "state": version.state,
            "validation_result": version.validation_result,
            "output_sha256": version.output_sha256,
            "attachment_id": attachment.id,
            "filename": attachment.name,
            "byte_size": len(data),
            "local_evidence_file": str(target) if version.id > 1902 and data else None,
        })
    summary = {
        "thread_id": THREAD_ID,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": thread.provider_id.name,
        "agent_model": thread.model_id.name,
        "reasoning_effort": "none",
        "feedback": FEEDBACK,
        "elapsed_seconds": elapsed,
        "event_types": event_types,
        "exception": exception,
        "messages": [{
            "id": message.id,
            "role": message.llm_role,
            "body": html2plaintext(message.body or ""),
            "is_error": bool(message.is_error),
            "body_json": message.body_json if message.body_json else None,
        } for message in messages[-25:]],
        "versions": version_summaries,
    }
    _write_json(ROOT / "revision_run_manifest.json", summary)
    print(json.dumps({
        "thread_id": THREAD_ID,
        "elapsed_seconds": elapsed,
        "provider_audit": str(AUDIT_PATH),
        "latest_version_id": versions[-1].id if versions else None,
        "latest_state": versions[-1].state if versions else None,
        "latest_sha256": versions[-1].output_sha256 if versions else None,
        "exception": exception,
    }, ensure_ascii=False))


run(env)
