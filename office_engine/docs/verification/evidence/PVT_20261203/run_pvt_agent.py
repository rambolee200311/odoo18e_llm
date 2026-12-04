"""通过正式 Odoo Thread、真实 Provider 与现有工具链运行 PVT 任务。"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path("office_engine/docs/verification/evidence/PVT_20261203").resolve()
USER_ID = 2
DATABASE = "odoo18e_llm"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
MODEL_NAME = os.environ.get("PVT_MODEL_NAME", "gpt-6-luna")


def _write_private_json(path: Path, payload) -> None:
    """以仅当前用户可读写的权限写入测试证据。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _message_evidence(message):
    """提取真实 Thread 消息、Tool Call 参数及 Tool 回执。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    result = {
        "id": message.id,
        "role": message.llm_role or None,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
        "tool_calls": [],
        "tool_result": None,
    }
    for call in body_json.get("tool_calls", []):
        function = call.get("function") or {}
        result["tool_calls"].append({
            "call_id": call.get("id"),
            "tool": function.get("name"),
            "arguments": function.get("arguments"),
        })
    if message.llm_role == "tool":
        tool_result = body_json.get("result")
        if isinstance(tool_result, dict):
            result["tool_result"] = {
                "tool_name": body_json.get("tool_name"),
                "status": tool_result.get("status"),
                "operation_status": tool_result.get("operation_status"),
                "error_code": tool_result.get("error_code"),
                "message": tool_result.get("message"),
                "record_count": tool_result.get("record_count", tool_result.get("count")),
                "returned_count": tool_result.get("returned_count"),
                "has_more": tool_result.get("has_more"),
                "candidate_version_id": tool_result.get("candidate_version_id"),
                "candidate_state": tool_result.get("candidate_state"),
                "candidate_sha256": tool_result.get("candidate_output_sha256"),
                "result_keys": sorted(tool_result),
            }
    return result


def run(env):
    """创建单项 PVT Thread、调用 Agent，并保存版本、附件及调用轨迹。"""
    started = time.perf_counter()
    spec_path = Path(os.environ["PVT_RUN_SPEC"]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    output_dir = Path(os.environ.get("PVT_OUTPUT_DIR", str(ROOT / spec["id"]))).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(output_dir, stat.S_IRWXU)
    if env.cr.dbname != DATABASE:
        raise RuntimeError("拒绝在非指定开发库执行 PVT。")

    user_env = env(user=USER_ID)
    model = user_env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if len(model) != 1 or model.provider_id.service != "openai":
        raise RuntimeError("GPT-6 Luna 模型不可用或配置不唯一。")
    tools = user_env["llm.tool"].search([
        ("name", "in", ["odoo_record_retriever", "office"]), ("active", "=", True)
    ])
    if set(tools.mapped("name")) != {"odoo_record_retriever", "office"}:
        raise RuntimeError("Retriever 与 Office 工具未同时启用。")

    existing_thread_id = int(os.environ.get("PVT_THREAD_ID", "0") or 0)
    if existing_thread_id:
        thread = user_env["llm.thread"].browse(existing_thread_id).exists()
        if not thread or thread.user_id.id != USER_ID or thread.model_id.id != model.id:
            raise RuntimeError("Existing PVT Thread does not match the expected user/model.")
    else:
        thread = user_env["llm.thread"].create({
            "name": f"PVT {spec['id']} {spec['title']} {MODEL_NAME}",
            "provider_id": model.provider_id.id,
            "model_id": model.id,
            "tool_ids": [(6, 0, tools.ids)],
        })
        thread._office_bind_tools()
    if thread.user_id.id != USER_ID or thread.model_id.name != MODEL_NAME:
        raise RuntimeError("新 Thread 的用户或 Agent 模型不符合验收配置。")

    uploaded = []
    for attachment_spec in spec.get("attachments", []):
        source = Path(attachment_spec["path"]).resolve()
        content = source.read_bytes()
        values = {
            "name": attachment_spec.get("name", source.name),
            "type": "binary",
            "datas": base64.b64encode(content),
            "mimetype": attachment_spec.get("mimetype", "application/octet-stream"),
            "res_model": "llm.thread",
            "res_id": thread.id,
            "public": False,
        }
        if "company_id" in user_env["ir.attachment"]._fields:
            values["company_id"] = user_env.company.id
        attachment = user_env["ir.attachment"].create(values)
        uploaded.append({
            "attachment_id": attachment.id,
            "filename": attachment.name,
            "sha256": hashlib.sha256(content).hexdigest(),
            "size_bytes": len(content),
        })

    context_messages = thread.get_llm_messages()
    prepared = thread._prepare_chat_kwargs(context_messages, use_streaming=False)
    schema = [model.provider_id._openai_format_tool(tool) for tool in prepared.get("tools", [])]
    _write_private_json(output_dir / "request_context.json", {
        "thread_id": thread.id,
        "database": env.cr.dbname,
        "uid": USER_ID,
        "provider": model.provider_id.name,
        "agent_model": model.name,
        "reasoning_effort": "none",
        "thread_tool_names": sorted(thread.tool_ids.mapped("name")),
        "provider_tool_names": sorted(tool.name for tool in prepared.get("tools", [])),
        "system_messages": prepared.get("prepend_messages") or [],
        "tool_schemas": schema,
        "task_prompts": spec.get("turns", [spec.get("prompt", "")]),
        "uploaded_files": uploaded,
    })

    # 只将 Thread ID 加入受限 Provider 审计白名单，运行后恢复原配置。
    params = user_env["ir.config_parameter"]
    previous = params.get_param(AUDIT_PARAMETER) or ""
    allowed = {int(value.strip()) for value in previous.split(",") if value.strip().isdigit()}
    allowed.add(thread.id)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(allowed))))
    env.cr.commit()

    audit_path = output_dir / "provider_sdk_audit.jsonl"
    audit_path.touch(mode=0o600)
    os.chmod(audit_path, stat.S_IRUSR | stat.S_IWUSR)
    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(audit_path)

    thread_class = type(thread)
    original_prepare = thread_class._prepare_chat_kwargs

    def prepare_gpt6_kwargs(record, message_history, use_streaming):
        """为 GPT-6 Chat Completions 使用项目既有兼容配置。"""
        values = original_prepare(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    thread_class._prepare_chat_kwargs = prepare_gpt6_kwargs
    events = []
    errors = []
    turn_traces = []
    try:
        for index, prompt in enumerate(spec.get("turns", [spec.get("prompt", "")]), start=1):
            attachment_ids = [row["attachment_id"] for row in uploaded] if index == 1 else []
            turn_start = time.perf_counter()
            try:
                # 使用 Odoo 原生公开生成入口创建用户消息并启动完整工具循环。
                for event in thread.generate(user_message_body=prompt, attachment_ids=attachment_ids):
                    if isinstance(event, dict):
                        events.append(event.get("type"))
                errors.append(None)
            except Exception as exc:  # 保存 Provider/执行异常，随后按原任务边界停止该项。
                errors.append({"type": type(exc).__name__, "message": str(exc)[:1600]})
            turn_traces.append({"turn": index, "prompt": prompt, "elapsed_seconds": round(time.perf_counter() - turn_start, 3)})
            env.cr.commit()
            if errors[-1]:
                break
    finally:
        thread_class._prepare_chat_kwargs = original_prepare
        try:
            params.set_param(AUDIT_PARAMETER, previous)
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

    messages = user_env["mail.message"].search([
        ("model", "=", "llm.thread"), ("res_id", "=", thread.id)
    ], order="id")
    message_rows = [_message_evidence(message) for message in messages]
    _write_private_json(output_dir / "agent_run_trace.json", {
        "thread_id": thread.id,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "events": events,
        "turns": turn_traces,
        "exceptions": errors,
        "messages": message_rows,
    })

    versions = user_env["office.workbook.version"].search([("thread_id", "=", thread.id)], order="id")
    version_rows = []
    for version in versions:
        row = {
            "version_id": version.id,
            "version_no": version.version_no,
            "state": version.state,
            "validation_result": version.validation_result,
            "provider_model": version.provider_model,
            "provider_usage_json": version.provider_usage_json,
            "filename": version.filename,
            "sha256": version.output_sha256,
            "file_size": version.file_size,
        }
        attachment = version.output_attachment_id
        if attachment:
            attachment.check_access("read")
            content = base64.b64decode(attachment.datas or b"")
            digest = hashlib.sha256(content).hexdigest()
            row.update({
                "attachment_id": attachment.id,
                "attachment_sha256": digest,
                "attachment_sha_matches_version": digest == version.output_sha256,
            })
            output_file = output_dir / f"Candidate_v{version.id}_{Path(version.filename or attachment.name).name}"
            output_file.write_bytes(content)
            os.chmod(output_file, stat.S_IRUSR | stat.S_IWUSR)
            row["local_evidence_file"] = str(output_file)
        version_rows.append(row)

    usage_rows = []
    if "office.llm.usage" in user_env.registry.models:
        usage_rows = user_env["office.llm.usage"].search([("thread_id", "=", thread.id)], order="id").read()
    _write_private_json(output_dir / "run_manifest.json", {
        "pvt_id": spec["id"],
        "title": spec["title"],
        "database": env.cr.dbname,
        "uid": USER_ID,
        "provider": model.provider_id.name,
        "model": model.name,
        "reasoning_effort": "none",
        "thread_id": thread.id,
        "thread_tools": sorted(thread.tool_ids.mapped("name")),
        "uploaded_files": uploaded,
        "version_count": len(version_rows),
        "versions": version_rows,
        "usage_records": usage_rows,
        "audit_path": str(audit_path),
    })
    print(json.dumps({
        "pvt_id": spec["id"],
        "thread_id": thread.id,
        "provider": model.provider_id.name,
        "model": model.name,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "message_count": len(message_rows),
        "tool_call_count": sum(len(row["tool_calls"]) for row in message_rows),
        "versions": version_rows,
        "errors": errors,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
