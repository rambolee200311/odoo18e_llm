"""在现有开发库中验证长 Thread 上下文及 M2/M3 真实 Provider 交接。

本脚本由 ``odoo-bin shell`` 加载，不提交、不创建数据库、不读取真实业务记录。
所有合成 ORM 数据及消息均在单一事务中回滚；外部 Hosted CI 请求只携带合成任务、
本脚本创建的合成联系人及空白工作簿。API 凭据不读取、不记录、不输出。
"""

import base64
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from openpyxl import load_workbook


EVIDENCE_DIR = os.environ["CC_M4_02_EVIDENCE_DIR"]
RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
TRACE_PATH = os.path.join(EVIDENCE_DIR, f"CTX-RUN-003_provider_component_{RUN_ID}.json")
M2_CI_AUDIT_PATH = os.path.join(EVIDENCE_DIR, f"CTX-RUN-003_m2_ci_sdk_audit_{RUN_ID}.jsonl")
M3_CI_AUDIT_PATH = os.path.join(EVIDENCE_DIR, f"CTX-RUN-003_m3_ci_sdk_audit_{RUN_ID}.jsonl")
CHAT_AUDIT_PATH = os.environ.get(
    "OFFICE_M4_TV_PROVIDER_AUDIT_PATH",
    os.path.join(EVIDENCE_DIR, f"CTX-RUN-003_chat_sdk_audit_{RUN_ID}.jsonl"),
)


def _write_private(path, content):
    """以 0600 权限保存测试证据，避免意外向其他本机用户公开。"""
    if isinstance(content, str):
        content = content.encode("utf-8")
    descriptor = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        os.write(descriptor, content)
    finally:
        os.close(descriptor)


def _json_safe(value, key=""):
    """转换 Provider 证据并移除认证凭据及文件内联字节。"""
    if re.search(r"(?i)(api.?key|authorization|secret|password|access.?token)", key):
        return "[REDACTED]"
    if hasattr(value, "model_dump"):
        try:
            return _json_safe(value.model_dump(mode="json"), key)
        except Exception:
            return str(value)
    if isinstance(value, dict):
        return {str(item_key): _json_safe(item, str(item_key)) for item_key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, bytes):
        return {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    if isinstance(value, str) and value.startswith("data:") and ";base64," in value:
        payload = value.split(";base64,", 1)[1]
        try:
            decoded = base64.b64decode(payload, validate=True)
        except Exception:
            decoded = payload.encode("utf-8")
        return {
            "inline_file": True,
            "bytes": len(decoded),
            "sha256": hashlib.sha256(decoded).hexdigest(),
            "media_type": value.split(";", 1)[0][5:],
        }
    return value


class _AuditProxy:
    """在 SDK 实际调用边界旁路记录请求/响应，再原样委派给真实客户端。"""

    def __init__(self, target, event_log, path="client"):
        self._target = target
        self._event_log = event_log
        self._path = path

    def __getattr__(self, name):
        target = getattr(self._target, name)
        path = f"{self._path}.{name}"
        if name == "with_options":
            def with_options(*args, **kwargs):
                return _AuditProxy(target(*args, **kwargs), self._event_log, self._path)
            return with_options
        if name == "create" and path.endswith("responses.create"):
            def create_response(*args, **kwargs):
                self._event_log.append({"event": "responses.create.submitted", "payload": _json_safe(kwargs)})
                response = target(*args, **kwargs)
                self._event_log.append({"event": "responses.create.returned", "response": _json_safe(response)})
                return response
            return create_response
        if name == "create" and path.endswith("files.create"):
            def create_file(*args, **kwargs):
                file_value = kwargs.get("file")
                if isinstance(file_value, tuple) and len(file_value) >= 2:
                    filename, stream = file_value[0], file_value[1]
                    if hasattr(stream, "getvalue"):
                        file_bytes = stream.getvalue()
                    elif hasattr(stream, "read"):
                        position = stream.tell() if hasattr(stream, "tell") else None
                        file_bytes = stream.read()
                        if position is not None:
                            stream.seek(position)
                    else:
                        file_bytes = b""
                    self._event_log.append({
                        "event": "files.create.submitted",
                        "filename": filename,
                        "content_type": file_value[2] if len(file_value) > 2 else None,
                        "bytes": len(file_bytes),
                        "sha256": hashlib.sha256(file_bytes).hexdigest(),
                    })
                    if filename == "dataset.json":
                        _write_private(os.path.join(EVIDENCE_DIR, f"CTX-RUN-003_dataset_{RUN_ID}.json"), file_bytes)
                response = target(*args, **kwargs)
                self._event_log.append({"event": "files.create.returned", "response": _json_safe(response)})
                return response
            return create_file
        if callable(target):
            return target
        return _AuditProxy(target, self._event_log, path)


def _finish_generator(generator):
    """穷尽 Odoo 的事件生成器并取回其 StopIteration 返回值；不提交事务。"""
    while True:
        try:
            next(generator)
        except StopIteration as stop:
            return stop.value


def _extract_calls(message):
    """取回 assistant 实际收到并持久化在测试 Thread 上的工具调用。"""
    return message.get_tool_calls() if message else []


def _record_user(thread, body):
    """添加当前合成用户轮次并返回 Odoo mail.message。"""
    return thread.message_post(body=body, llm_role="user", author_id=thread.env.user.partner_id.id)


def _create_thread(user_env, model, title):
    """为一项隔离测试创建 Thread，不修改任何既有对话。"""
    return user_env["llm.thread"].create({
        "name": f"CC-M4-02 context {title} {uuid4().hex[:12]}",
        "provider_id": model.provider_id.id,
        "model_id": model.id,
    })


def _agent_turn(thread, trace):
    """执行一次真实非流式 Provider 回合，不进入上游自动 commit 循环。"""
    started = time.monotonic()
    assistant = _finish_generator(thread._generate_assistant_response())
    elapsed_ms = round((time.monotonic() - started) * 1000, 2)
    if not assistant:
        trace.append({"event": "agent_turn", "thread_id": thread.id, "error": "no assistant message", "elapsed_ms": elapsed_ms})
        return None
    calls = _extract_calls(assistant)
    trace.append({
        "event": "agent_turn",
        "thread_id": thread.id,
        "assistant_message_id": assistant.id,
        "elapsed_ms": elapsed_ms,
        "tool_calls": _json_safe(calls),
        "assistant_text": assistant.body or "",
    })
    return assistant


def _execute_guarded_call(thread, assistant, call, trace, operation_guard):
    """通过 Odoo 原生 Tool 路径运行调用前，先检查测试数据范围。"""
    function = call.get("function") or {}
    tool_name = function.get("name")
    try:
        arguments = json.loads(function.get("arguments") or "{}")
    except (TypeError, ValueError):
        trace.append({"event": "tool_guard", "tool": tool_name, "status": "blocked", "reason": "invalid JSON arguments"})
        return None
    if not operation_guard(tool_name, arguments):
        trace.append({"event": "tool_guard", "tool": tool_name, "status": "blocked", "arguments": _json_safe(arguments)})
        return None
    result_message = _finish_generator(thread._execute_tool_call(call, assistant))
    result_data = result_message.get_tool_data() if result_message else {}
    trace.append({
        "event": "tool_result",
        "thread_id": thread.id,
        "tool_message_id": result_message.id if result_message else None,
        "tool": tool_name,
        "arguments": _json_safe(arguments),
        "result": _json_safe(result_data),
    })
    return result_message


def _response_client_with_audit(dependencies, event_log):
    """用真实 M2 Provider 依赖，仅包装 SDK 客户端以记录真实请求边界。"""
    adapter, provider_client, model, limits = dependencies
    return adapter, _AuditProxy(provider_client, event_log), model, limits


def _check_provider_model(user_env):
    """解析配置的 GPT-5.6 Luna，不读取或输出凭据。"""
    model = user_env["llm.model"].search([
        ("name", "ilike", "gpt-5.6-luna"),
        ("provider_id.service", "=", "openai"),
    ], limit=1)
    if not model:
        raise RuntimeError("Configured OpenAI GPT-5.6 Luna model is unavailable.")
    return model


def _m2_create(user_env, model, trace):
    """用真实 Agent 和 M2 Route B 完成一个全合成的多轮建表任务。"""
    thread = _create_thread(user_env, model, "M2")
    original = _record_user(
        thread,
        "This is a separate workbook, not the earlier Inventory task. Create one sheet named Summary. Put Status in A1 and Region in B1.",
    )
    clarification = _record_user(
        thread,
        "Change only A1 from Status to Current Status. Keep Region in B1 and keep exactly one Summary sheet.",
    )
    # 用无关但简短的历史交互使原始约束明确越过原生 25 条上下文窗口。
    for index in range(105):
        thread.message_post(
            body=f"Unrelated historical acknowledgement {index + 1}.",
            llm_role="assistant",
            author_id=False,
        )
    final_turn = _record_user(thread, "Please create the workbook now, preserving all still-valid requirements above.")
    from odoo.addons.office_engine_m2.services.mapping_service import create_fileless_session
    create_fileless_session(user_env, thread_id=thread.id, intent_message_id=final_turn.id)
    thread._office_bind_tools()
    user_env["ir.config_parameter"].sudo().set_param("office_engine.m4_tv.audit_thread_ids", str(thread.id))
    effective_messages = thread.get_llm_messages()
    native_window_ids = set(thread.message_ids.filtered(
        lambda item: item.llm_role and not item.is_error
    ).sorted(key=lambda item: (item.create_date, item.write_date, item.id))[-25:].ids)
    if original.id in native_window_ids or original.id not in effective_messages.ids:
        raise AssertionError("The synthetic original instruction did not exceed the native window or was not retained.")
    trace.append({
        "event": "m2_context_shape",
        "thread_id": thread.id,
        "message_count": len(thread.message_ids),
        "native_window_size": len(native_window_ids),
        "original_instruction_outside_native_window": original.id not in native_window_ids,
        "original_instruction_in_effective_context": original.id in effective_messages.ids,
        "clarification_in_effective_context": clarification.id in effective_messages.ids,
        "final_instruction_in_effective_context": final_turn.id in effective_messages.ids,
    })
    thread._office_bind_tools()
    provider_dependencies = __import__(
        "odoo.addons.office_engine_m2.services.edit_orchestrator", fromlist=["_provider_dependencies"]
    )._provider_dependencies(user_env, thread)
    if not provider_dependencies:
        raise RuntimeError("M2 trusted Provider dispatch is unavailable; no request was sent.")
    m2_events = []
    wrapped = _response_client_with_audit(provider_dependencies, m2_events)
    import odoo.addons.office_engine_m2.services.edit_orchestrator as m2_orchestrator
    from unittest.mock import patch
    with patch.object(m2_orchestrator, "_provider_dependencies", return_value=wrapped):
        assistant = _agent_turn(thread, trace)
        calls = _extract_calls(assistant)
        office_call = next((call for call in calls if call.get("function", {}).get("name") == "office"), None)
        if not office_call:
            trace.append({"event": "m2_handoff", "status": "not_reached", "reason": "Agent did not issue an Office call."})
        else:
            arguments = json.loads(office_call["function"]["arguments"])
            tool_message = _execute_guarded_call(
                thread,
                assistant,
                office_call,
                trace,
                lambda name, args: (
                    name == "office"
                    and args.get("action") == "create"
                    and isinstance(args.get("effective_task"), str)
                    and len(args["effective_task"].strip()) > 20
                ),
            )
            result_data = tool_message.get_tool_data() if tool_message else {}
            result = result_data.get("result") or {}
            trace.append({
                "event": "m2_handoff",
                "status": "executed" if tool_message else "guard_blocked",
                "thread_id": thread.id,
                "intent_message_id": final_turn.id,
                "effective_task": arguments.get("effective_task"),
                "tool_result": _json_safe(result_data),
            })
            version = user_env["office.workbook.version"].browse(result.get("version_id")).exists()
            if version and version.output_attachment_id:
                candidate_bytes = version.output_attachment_id.raw
                filename = f"CTX-RUN-003_m2_candidate_{RUN_ID}.xlsx"
                _write_private(os.path.join(EVIDENCE_DIR, filename), candidate_bytes)
                workbook = load_workbook(BytesIO(candidate_bytes), read_only=True, data_only=True)
                values = {
                    "sheetnames": workbook.sheetnames,
                    "A1": workbook["Summary"]["A1"].value if "Summary" in workbook.sheetnames else None,
                    "B1": workbook["Summary"]["B1"].value if "Summary" in workbook.sheetnames else None,
                }
                workbook.close()
                trace.append({
                    "event": "m2_candidate_oracle",
                    "candidate_filename": filename,
                    "bytes": len(candidate_bytes),
                    "sha256": hashlib.sha256(candidate_bytes).hexdigest(),
                    "actual": values,
                    "expected": {"sheetnames": ["Summary"], "A1": "Current Status", "B1": "Region"},
                    "pass": values == {"sheetnames": ["Summary"], "A1": "Current Status", "B1": "Region"},
                })
            else:
                trace.append({"event": "m2_candidate_oracle", "status": "not_reached", "reason": "No Candidate attachment was returned."})
            if tool_message and result.get("operation_status") == "created_v1_and_delivered":
                edit_request = _record_user(
                    thread,
                    "In the Summary workbook you just created, change only A1 to Revised Status. Keep B1 as Region and leave the sheet and every other cell unchanged.",
                )
                edit_assistant = _agent_turn(thread, trace)
                edit_call = next((
                    call for call in _extract_calls(edit_assistant)
                    if call.get("function", {}).get("name") == "office"
                ), None)
                if not edit_call:
                    trace.append({"event": "m2_edit_handoff", "status": "not_reached", "reason": "Agent did not issue an Office edit call."})
                else:
                    edit_arguments = json.loads(edit_call["function"]["arguments"])
                    edit_tool_message = _execute_guarded_call(
                        thread,
                        edit_assistant,
                        edit_call,
                        trace,
                        lambda name, args: (
                            name == "office"
                            and args.get("action") == "edit"
                            and isinstance(args.get("effective_task"), str)
                            and len(args["effective_task"].strip()) > 20
                        ),
                    )
                    edit_result_data = edit_tool_message.get_tool_data() if edit_tool_message else {}
                    edit_result = edit_result_data.get("result") or {}
                    trace.append({
                        "event": "m2_edit_handoff",
                        "status": "executed" if edit_tool_message else "guard_blocked",
                        "thread_id": thread.id,
                        "intent_message_id": edit_request.id,
                        "effective_task": edit_arguments.get("effective_task"),
                        "tool_result": _json_safe(edit_result_data),
                    })
                    edit_version = user_env["office.workbook.version"].browse(
                        edit_result.get("candidate_version_id")
                    ).exists()
                    if edit_version and edit_version.output_attachment_id:
                        edit_bytes = edit_version.output_attachment_id.raw
                        filename = f"CTX-RUN-003_m2_edit_candidate_{RUN_ID}.xlsx"
                        _write_private(os.path.join(EVIDENCE_DIR, filename), edit_bytes)
                        workbook = load_workbook(BytesIO(edit_bytes), read_only=True, data_only=True)
                        actual_values = {
                            "sheetnames": workbook.sheetnames,
                            "A1": workbook["Summary"]["A1"].value if "Summary" in workbook.sheetnames else None,
                            "B1": workbook["Summary"]["B1"].value if "Summary" in workbook.sheetnames else None,
                        }
                        workbook.close()
                        trace.append({
                            "event": "m2_edit_candidate_oracle",
                            "candidate_filename": filename,
                            "bytes": len(edit_bytes),
                            "sha256": hashlib.sha256(edit_bytes).hexdigest(),
                            "actual": actual_values,
                            "expected": {"sheetnames": ["Summary"], "A1": "Revised Status", "B1": "Region"},
                            "pass": actual_values == {"sheetnames": ["Summary"], "A1": "Revised Status", "B1": "Region"},
                        })
                    else:
                        trace.append({"event": "m2_edit_candidate_oracle", "status": "not_reached", "reason": "No editable Candidate attachment was returned."})
            else:
                trace.append({"event": "m2_edit_handoff", "status": "not_reached", "reason": "The fileless create operation did not complete."})
    if m2_events:
        _write_private(M2_CI_AUDIT_PATH, "\n".join(json.dumps(item, ensure_ascii=False, default=str) for item in m2_events) + "\n")
    return thread.id


def _m3_export(user_env, model, trace, synthetic_partners, marker):
    """让 Agent 从自然语言探索合成联系人，再真实调用 M3 Collector 与 Hosted CI。"""
    thread = _create_thread(user_env, model, "M3")
    initial = _record_user(
        thread,
        f"Export the two synthetic contacts whose names begin with {marker} into a new Excel workbook. Include their name and city, with exactly one row per contact.",
    )
    _record_user(thread, "Keep the same two-contact scope and fields; provide the file for review.")
    for index in range(30):
        thread.message_post(body=f"Unrelated short status acknowledgement {index + 1}.", llm_role="assistant", author_id=False)
    final_turn = _record_user(thread, "Proceed now with the same requested contact export.")
    thread._office_bind_tools()
    tools = {tool.name: tool for tool in thread.tool_ids}
    if "office" not in tools or "odoo_record_retriever" not in tools:
        raise RuntimeError("The M3 Office/ Retriever tools are not both bound to the synthetic Thread.")
    user_env["ir.config_parameter"].sudo().set_param("office_engine.m4_tv.audit_thread_ids", str(thread.id))
    dependencies = __import__(
        "odoo.addons.office_engine_m3.services.export_orchestrator", fromlist=["_provider_dependencies"]
    )._provider_dependencies(user_env, thread)
    if not dependencies:
        raise RuntimeError("M3 trusted Provider dispatch is unavailable; no request was sent.")
    ci_events = []
    wrapped = _response_client_with_audit(dependencies, ci_events)
    import odoo.addons.office_engine_m3.services.export_orchestrator as m3_orchestrator
    completed = False
    guard_blocked = False
    with patch.object(m3_orchestrator, "_provider_dependencies", return_value=wrapped):
        for _step in range(8):
            assistant = _agent_turn(thread, trace)
            if not assistant:
                break
            calls = _extract_calls(assistant)
            if not calls:
                break
            for call in calls:
                arguments = json.loads(call["function"]["arguments"])
                result_message = _execute_guarded_call(
                    thread,
                    assistant,
                    call,
                    trace,
                    lambda name, args: _m3_call_is_safe(
                        name, args, marker, set(synthetic_partners.ids), user_env
                    ),
                )
                if not result_message:
                    guard_blocked = True
                    break
                result_data = result_message.get_tool_data() or {}
                if call.get("function", {}).get("name") != "office":
                    continue
                trace.append({
                    "event": "m3_office_tool_completed",
                    "thread_id": thread.id,
                    "intent_message_id": final_turn.id,
                    "arguments": _json_safe(arguments),
                    "result": _json_safe(result_data),
                })
                result = result_data.get("result") or {}
                version = user_env["office.workbook.version"].browse(result.get("candidate_version_id")).exists()
                if version and version.output_attachment_id:
                    filename = f"CTX-RUN-003_m3_candidate_{RUN_ID}.xlsx"
                    candidate_bytes = version.output_attachment_id.raw
                    _write_private(os.path.join(EVIDENCE_DIR, filename), candidate_bytes)
                    workbook = load_workbook(BytesIO(candidate_bytes), read_only=True, data_only=True)
                    sheetnames = workbook.sheetnames
                    actual_rows = list(workbook.active.iter_rows(values_only=True))
                    header = [str(value or "").strip().casefold() for value in (actual_rows[0] if actual_rows else ())]
                    name_index = next((index for index, value in enumerate(header) if value in {"name", "contact name"}), None)
                    city_index = next((index for index, value in enumerate(header) if value in {"city", "contact city"}), None)
                    workbook.close()
                    actual = sorted(
                        (row[name_index], row[city_index])
                        for row in actual_rows[1:]
                        if row and any(v is not None for v in row) and name_index is not None and city_index is not None
                    )
                    expected = sorted((item.name, item.city or None) for item in synthetic_partners)
                    trace.append({
                        "event": "m3_candidate_oracle",
                        "candidate_filename": filename,
                        "bytes": len(candidate_bytes),
                        "sha256": hashlib.sha256(candidate_bytes).hexdigest(),
                        "sheetnames": sheetnames,
                        "actual_rows": actual,
                        "expected_rows": expected,
                        "pass": actual == expected and len(actual_rows) == 3 and name_index is not None and city_index is not None,
                    })
                    completed = True
                break
            if completed or guard_blocked:
                break
            if not calls:
                break
    _write_private(M3_CI_AUDIT_PATH, "\n".join(json.dumps(item, ensure_ascii=False, default=str) for item in ci_events) + ("\n" if ci_events else ""))
    if not completed:
        trace.append({
            "event": "m3_handoff",
            "status": "not_reached",
            "reason": "The Agent did not complete a guarded export_records call.",
            "harness_guard_blocked": guard_blocked,
        })
    return thread.id


def _m3_call_is_safe(name, arguments, marker, partner_ids, user_env):
    """只放行合成前缀元数据查询、合成记录检索及命中合成记录的 Office 收集计划。"""
    if name == "odoo_record_retriever":
        operation = arguments.get("operation") or "search"
        if operation in {"discover", "describe"}:
            return True
        return operation == "search" and marker.casefold() in json.dumps(arguments, ensure_ascii=False).casefold()
    if name != "office" or arguments.get("action") != "export_records":
        return False
    queries = []
    if isinstance(arguments.get("source_query"), dict):
        queries.append(arguments["source_query"])
    for source in arguments.get("sources") or []:
        if isinstance(source, dict) and isinstance(source.get("source_query"), dict):
            queries.append(source["source_query"])
    if not queries:
        return False
    try:
        for query in queries:
            model_name = query.get("model")
            if not model_name:
                return False
            records = user_env[model_name].search(query.get("domain") or [])
            if not set(records.ids).issubset(partner_ids):
                return False
            if set(records.ids) != partner_ids:
                return False
    except Exception:
        return False
    return True


def _run():
    """执行已批准的隔离验证，并在退出前恢复测试配置及回滚 Odoo 数据。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("Refusing to run outside the authorized development database.")
    admin = env.ref("base.user_admin")
    user_env = env(user=admin.id, context={"allowed_company_ids": admin.company_ids.ids or [admin.company_id.id]})
    model = _check_provider_model(user_env)
    config_parameter = user_env["ir.config_parameter"].sudo()
    previous_audit_ids = config_parameter.get_param("office_engine.m4_tv.audit_thread_ids")
    trace = [{
        "run_id": RUN_ID,
        "database": env.cr.dbname,
        "provider": model.provider_id.name,
        "model": model.name,
        "hosted_ci_audit_files": [os.path.basename(M2_CI_AUDIT_PATH), os.path.basename(M3_CI_AUDIT_PATH)],
        "chat_audit_file": os.path.basename(CHAT_AUDIT_PATH),
        "synthetic_only": True,
    }]
    try:
        m2_thread_id = None
        if os.environ.get("CC_M4_02_ONLY_M3") != "1":
            m2_thread_id = _m2_create(user_env, model, trace)

        m3_thread_id = None
        if os.environ.get("CC_M4_02_ONLY_M2") != "1":
            marker = "M4CTX" + uuid4().hex[:10].upper()
            partners = user_env["res.partner"].create([
                {"name": f"{marker} Alpha", "city": "Synthetic City A", "email": f"{marker.lower()}-a@example.invalid"},
                {"name": f"{marker} Beta", "city": "Synthetic City B", "email": f"{marker.lower()}-b@example.invalid"},
            ])
            m3_thread_id = _m3_export(user_env, model, trace, partners, marker)
        _write_private(TRACE_PATH, json.dumps(trace, ensure_ascii=False, indent=2, default=str))
        print(json.dumps({"status": "completed", "trace": os.path.basename(TRACE_PATH), "threads": [item for item in (m2_thread_id, m3_thread_id) if item]}, ensure_ascii=False))
    except Exception as exc:
        trace.append({"event": "harness_error", "error_type": type(exc).__name__, "error": str(exc)[:2000]})
        _write_private(TRACE_PATH, json.dumps(trace, ensure_ascii=False, indent=2, default=str))
        raise
    finally:
        config_parameter.set_param("office_engine.m4_tv.audit_thread_ids", previous_audit_ids or "")
        # The native Agent loop commits after each Tool Call. This harness invokes
        # only its non-committing primitives so every synthetic DB row can roll back.
        env.cr.rollback()


_run()
