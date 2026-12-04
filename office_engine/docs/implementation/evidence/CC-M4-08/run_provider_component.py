"""在 odoo18e_llm 中经真实 Agent、Collector、Hosted CI 验证上传模板集成。"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import stat
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from openpyxl import Workbook, load_workbook

from odoo.tools import html2plaintext


# Odoo Shell 执行 stdin 时不定义 __file__，因此使用仓库内固定证据目录。
EVIDENCE = (
    Path(__file__).resolve().parent
    if "__file__" in globals()
    else Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08"
)
DATABASE = "odoo18e_llm"
USER_ID = 2
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-6-luna"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = EVIDENCE / "provider_audit.jsonl"
CI_AUDIT_PATH = EVIDENCE / "hosted_ci_audit.jsonl"


def _write_private(path, value):
    """以仅当前用户可读写权限持久化本次合成验证证据。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = value if isinstance(value, bytes) else (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n"
    ).encode("utf-8")
    descriptor = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    try:
        os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
        os.write(descriptor, content)
    finally:
        os.close(descriptor)


def _safe(value, key=""):
    """递归脱敏认证信息，同时保留实际请求、响应、代码和 Token 用量。"""
    if re.search(r"(?i)(api.?key|authorization|secret|password|access.?token)", key):
        return "[REDACTED]"
    if hasattr(value, "model_dump"):
        try:
            return _safe(value.model_dump(mode="json", exclude_none=True), key)
        except Exception:
            return str(value)[:1000]
    if isinstance(value, dict):
        return {str(name): _safe(item, str(name)) for name, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    if isinstance(value, bytes):
        return {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    return value


class _AuditedResource:
    """透传现有 SDK 资源，并记录真实 Files / Responses 执行证据。"""

    def __init__(self, target, resource):
        self._target = target
        self._resource = resource

    def __getattr__(self, name):
        target = getattr(self._target, name)
        if name == "create" and self._resource == "files":
            def create_file(*args, **kwargs):
                value = kwargs.get("file")
                filename, content = (value[0], value[1]) if isinstance(value, tuple) and len(value) >= 2 else (None, None)
                raw = content if isinstance(content, bytes) else b""
                record = {
                    "event": "files.create.request",
                    "filename": filename,
                    "content_type": value[2] if isinstance(value, tuple) and len(value) > 2 else None,
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest() if raw else None,
                }
                if filename == "dataset.json" and raw:
                    _write_private(EVIDENCE / "dataset.json", raw)
                with CI_AUDIT_PATH.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                result = target(*args, **kwargs)
                with CI_AUDIT_PATH.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"event": "files.create.response", "result": _safe(result)}, ensure_ascii=False, default=str) + "\n")
                return result
            return create_file
        if name == "create" and self._resource == "responses":
            def create_response(*args, **kwargs):
                safe_request = _safe(kwargs)
                with CI_AUDIT_PATH.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"event": "responses.create.request", "request": safe_request}, ensure_ascii=False, default=str) + "\n")
                result = target(*args, **kwargs)
                raw = _safe(result)
                calls = []
                raw_output = raw.get("output", []) if isinstance(raw, dict) else []
                for item in raw_output:
                    if item.get("type") == "code_interpreter_call":
                        calls.append({
                            "id": item.get("id"),
                            "status": item.get("status"),
                            "code": item.get("code"),
                            "outputs": item.get("outputs"),
                        })
                with CI_AUDIT_PATH.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"event": "responses.create.response", "response": raw, "execution": calls}, ensure_ascii=False, default=str) + "\n")
                return result
            return create_response
        if name == "with_options":
            def with_options(*args, **kwargs):
                return _AuditedResource(target(*args, **kwargs), self._resource)
            return with_options
        return target


class _AuditedClient:
    """保留真实 OpenAI Client，仅包装实际 Files 与 Responses 边界。"""

    def __init__(self, target):
        self._target = target
        self.files = _AuditedResource(target.files, "files")
        self.responses = _AuditedResource(target.responses, "responses")

    def with_options(self, *args, **kwargs):
        """复制 timeout/retry 配置，并继续审计派生 Client 的调用。"""
        return _AuditedClient(self._target.with_options(*args, **kwargs))

    def __getattr__(self, name):
        return getattr(self._target, name)


def _message_summary(message):
    """汇总 Thread 消息中的实际工具调用和执行回执。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    calls = []
    for call in body_json.get("tool_calls", []):
        function = call.get("function") or {}
        calls.append({
            "id": call.get("id"),
            "name": function.get("name"),
            "arguments": function.get("arguments"),
        })
    result = body_json.get("result") if message.llm_role == "tool" else None
    return {
        "id": message.id,
        "role": message.llm_role,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
        "tool_calls": calls,
        "tool_name": body_json.get("tool_name") if message.llm_role == "tool" else None,
        "tool_result": _safe(result),
    }


def run(env):
    """创建合成联系人及模板，通过真实 Agent / Collector / Hosted CI 生成 Candidate。"""
    if env.cr.dbname != DATABASE:
        raise RuntimeError("Refusing to run outside the existing odoo18e_llm development database.")
    if AUDIT_PATH.exists() or CI_AUDIT_PATH.exists() or (EVIDENCE / "run_manifest.json").exists():
        raise RuntimeError("Existing CC-M4-08 integration evidence found; refusing to overwrite.")

    user_env = env(user=USER_ID)
    provider = user_env["llm.provider"].search([
        ("name", "=", PROVIDER_NAME), ("service", "=", "openai")
    ])
    model = user_env["llm.model"].search([
        ("provider_id", "=", provider.id), ("name", "=", MODEL_NAME)
    ]) if len(provider) == 1 else user_env["llm.model"]
    tools = user_env["llm.tool"].search([
        ("active", "=", True), ("name", "in", ["odoo_record_retriever", "office"])
    ])
    if len(provider) != 1 or len(model) != 1 or set(tools.mapped("name")) != {"odoo_record_retriever", "office"}:
        raise RuntimeError("Configured GPT-6 Luna Provider/model or required tools are unavailable.")

    marker = uuid4().hex[:10]
    contacts = user_env["res.partner"].create([
        {"name": f"CC M4-08 {marker} Contact {index}", "email": f"m408-{marker}-{index}@example.invalid"}
        for index in range(1, 4)
    ])
    expected = contacts.read(["id", "name", "email"])

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Contact List"
    sheet.merge_cells("A1:B1")
    sheet["A1"] = "Contact Directory"
    sheet["A1"].font = __import__("openpyxl").styles.Font(bold=True, size=14)
    sheet["A3"], sheet["B3"] = "Contact Name", "Email Address"
    sheet["A3"].font = sheet["B3"].font = __import__("openpyxl").styles.Font(bold=True)
    sheet.column_dimensions["A"].width = 34
    sheet.column_dimensions["B"].width = 40
    sheet.freeze_panes = "A4"
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    template_bytes = buffer.getvalue()
    template_path = EVIDENCE / "synthetic_template.xlsx"
    _write_private(template_path, template_bytes)
    template_sha = hashlib.sha256(template_bytes).hexdigest()

    names = "、".join(item["name"] for item in expected)
    task = (
        "请使用我上传的 Excel 模板，为这三位联系人填入一人一行的姓名和电子邮箱，并保留模板的工作表、标题、表头和版式。"
        f"\n联系人姓名：{names}。\n完成后给我一份待审核的 Excel。"
    )
    thread = user_env["llm.thread"].create({
        "name": f"CC-M4-08 synthetic upload integration {marker}",
        "provider_id": provider.id,
        "model_id": model.id,
        "tool_ids": [(6, 0, tools.ids)],
    })
    thread._office_bind_tools()
    attachment_values = {
        "name": "synthetic_contact_template.xlsx",
        "type": "binary",
        "datas": base64.b64encode(template_bytes),
        "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "res_model": "llm.thread",
        "res_id": thread.id,
        "public": False,
    }
    if "company_id" in user_env["ir.attachment"]._fields:
        attachment_values["company_id"] = user_env.company.id
    source_attachment = user_env["ir.attachment"].create(attachment_values)
    thread.message_post(
        body=task,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
        attachment_ids=[source_attachment.id],
    )
    thread._office_bind_tools()

    prepared = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
    formatted_tools = [
        provider._openai_format_tool(tool)
        for tool in (prepared.get("tools") or thread.tool_ids)
    ]
    _write_private(EVIDENCE / "provider_tool_schema.json", _safe(formatted_tools))

    params = user_env["ir.config_parameter"].sudo()
    old_allowlist = params.get_param(AUDIT_PARAMETER)
    allow_ids = {
        int(part.strip()) for part in (old_allowlist or "").split(",") if part.strip().isdigit()
    }
    allow_ids.add(thread.id)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(allow_ids))))
    env.cr.commit()

    original_env = {
        "enabled": os.environ.get("OFFICE_M4_TV_OBSERVABILITY"),
        "audit_path": os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH"),
    }
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    CI_AUDIT_PATH.touch(mode=0o600)

    deps = user_env["office.mapping.tool"]
    from odoo.addons.office_engine_m3.services.export_orchestrator import _provider_dependencies

    dependency_result = _provider_dependencies(user_env, thread)
    if not dependency_result or dependency_result[2] != MODEL_NAME:
        raise RuntimeError("The existing Office Route B Provider configuration did not resolve GPT-6 Luna.")
    adapter, client, active_model, limits = dependency_result
    audited_client = _AuditedClient(client)
    old_prepare = type(thread)._prepare_chat_kwargs
    started = time.perf_counter()
    exceptions = []
    events = []

    def _prepare_with_gpt6_reasoning(record, message_history, use_streaming):
        """沿用项目已验证的 GPT-6 Chat Completions 参数并保持其余请求不变。"""
        values = old_prepare(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    try:
        with patch.object(type(thread), "_prepare_chat_kwargs", _prepare_with_gpt6_reasoning), patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, audited_client, active_model, limits),
        ):
            for event in thread.generate():
                if isinstance(event, dict):
                    events.append(event.get("type"))
    except Exception as exc:
        exceptions.append({"type": type(exc).__name__, "message": str(exc)[:1200]})
    finally:
        elapsed = round(time.perf_counter() - started, 3)
        env.cr.commit()
        try:
            params.set_param(AUDIT_PARAMETER, old_allowlist or "")
            env.cr.commit()
        finally:
            if original_env["enabled"] is None:
                os.environ.pop("OFFICE_M4_TV_OBSERVABILITY", None)
            else:
                os.environ["OFFICE_M4_TV_OBSERVABILITY"] = original_env["enabled"]
            if original_env["audit_path"] is None:
                os.environ.pop("OFFICE_M4_TV_PROVIDER_AUDIT_PATH", None)
            else:
                os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = original_env["audit_path"]

    messages = user_env["mail.message"].search([
        ("model", "=", "llm.thread"), ("res_id", "=", thread.id)
    ], order="id")
    versions = user_env["office.workbook.version"].search([("thread_id", "=", thread.id)], order="id")
    sessions = user_env["office.mapping.session"].search([("thread_id", "=", thread.id)], order="id")
    usage = user_env["office.llm.usage"].search([("thread_id", "=", thread.id)], order="id")
    candidate_info = []
    workbook_summary = None
    for version in versions:
        attachment = version.output_attachment_id
        item = {
            "id": version.id,
            "version_kind": version.version_kind,
            "state": version.state,
            "validation_result": version.validation_result,
            "input_sha256": version.input_sha256,
            "output_sha256": version.output_sha256,
            "filename": version.filename,
            "file_size": version.file_size,
        }
        if attachment:
            attachment.check_access("read")
            output_bytes = base64.b64decode(attachment.datas or b"")
            actual_sha = hashlib.sha256(output_bytes).hexdigest()
            item["attachment_sha256"] = actual_sha
            item["attachment_sha_matches"] = actual_sha == version.output_sha256
            candidate_path = EVIDENCE / f"candidate_v{version.id}.xlsx"
            _write_private(candidate_path, output_bytes)
            opened = load_workbook(BytesIO(output_bytes), read_only=True, data_only=False)
            workbook_summary = {
                "sheetnames": opened.sheetnames,
                "dimensions": {name: opened[name].max_row for name in opened.sheetnames},
            }
            opened.close()
        candidate_info.append(item)

    chat_events = [json.loads(line) for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    ci_events = [json.loads(line) for line in CI_AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    token_usage = {"chat_input": 0, "chat_output": 0, "chat_total": 0, "chat_cached_input": 0,
                   "hosted_ci_input": 0, "hosted_ci_output": 0, "hosted_ci_total": 0}
    for event in chat_events:
        if event.get("event") != "provider_response_received":
            continue
        token_usage["chat_input"] += int(((event.get("response") or {}).get("usage") or {}).get("prompt_tokens") or 0)
        token_usage["chat_output"] += int(((event.get("response") or {}).get("usage") or {}).get("completion_tokens") or 0)
        token_usage["chat_total"] += int(((event.get("response") or {}).get("usage") or {}).get("total_tokens") or 0)
        token_usage["chat_cached_input"] += int(((((event.get("response") or {}).get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
    for event in ci_events:
        response = event.get("response") or {}
        token_usage["hosted_ci_input"] += int((response.get("usage") or {}).get("input_tokens") or 0)
        token_usage["hosted_ci_output"] += int((response.get("usage") or {}).get("output_tokens") or 0)
        token_usage["hosted_ci_total"] += int((response.get("usage") or {}).get("total_tokens") or 0)
    tool_calls = [call for message in messages for call in _message_summary(message)["tool_calls"]]
    report = {
        "status": "CANDIDATE_CREATED" if versions else "NO_CANDIDATE",
        "database": env.cr.dbname,
        "thread_id": thread.id,
        "user_id": USER_ID,
        "provider": PROVIDER_NAME,
        "agent_model": MODEL_NAME,
        "reasoning_effort": "none",
        "tool_names": sorted(thread.tool_ids.mapped("name")),
        "user_task": task,
        "synthetic_fixture": {"contact_count": len(expected), "names": [row["name"] for row in expected]},
        "template": {"filename": "synthetic_contact_template.xlsx", "sha256": template_sha,
                      "bytes": len(template_bytes), "attachment_id": source_attachment.id},
        "provider_chat_requests": sum(event.get("event") == "sdk_request_submitted" for event in chat_events),
        "provider_chat_responses": sum(event.get("event") == "provider_response_received" for event in chat_events),
        "hosted_ci_responses": sum(event.get("event") == "responses.create.response" for event in ci_events),
        "tool_call_count": len(tool_calls),
        "tool_calls": tool_calls,
        "events": events,
        "elapsed_seconds": elapsed,
        "token_usage": token_usage,
        "token_cost_usd": "UNKNOWN; provider telemetry did not include billing amount.",
        "candidates": candidate_info,
        "sessions": [{"id": row.id, "origin_kind": row.origin_kind,
                      "current_version_id": row.current_version_id.id or False,
                      "last_valid_version_id": row.last_valid_version_id.id or False} for row in sessions],
        "office_usage": [{"model": row.model_name, "prompt_tokens": row.prompt_tokens,
                          "completion_tokens": row.completion_tokens, "total_tokens": row.total_tokens,
                          "elapsed_ms": row.elapsed_ms, "outcome": row.outcome, "error_code": row.error_code}
                         for row in usage],
        "workbook": workbook_summary,
        "exceptions": exceptions,
        "thread_messages": [_message_summary(message) for message in messages],
        "oracle_source_records": [{"id": row["id"], "name": row["name"], "email": row["email"]} for row in expected],
        "ui_hvr": False,
    }
    _write_private(EVIDENCE / "provider_component_report.json", report)
    _write_private(EVIDENCE / "run_manifest.json", {
        key: report[key] for key in (
            "status", "database", "thread_id", "provider", "agent_model", "reasoning_effort",
            "provider_chat_requests", "provider_chat_responses", "hosted_ci_responses", "tool_call_count",
            "elapsed_seconds", "token_usage", "candidates", "exceptions", "ui_hvr"
        )
    })
    print(json.dumps({
        "status": report["status"], "thread_id": thread.id, "provider": PROVIDER_NAME,
        "model": MODEL_NAME, "chat_requests": report["provider_chat_requests"],
        "chat_responses": report["provider_chat_responses"], "hosted_ci_responses": report["hosted_ci_responses"],
        "tool_call_count": report["tool_call_count"], "elapsed_seconds": elapsed,
        "token_usage": token_usage, "candidates": candidate_info, "exceptions": exceptions,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
