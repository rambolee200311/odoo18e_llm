"""使用精简后的正式 Agent 配置执行原始 HVR-06 Shell 验收。"""

import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path("office_engine/docs/implementation/evidence/CC-M4-07/HVR06_model_compare_20261203_gpt6_luna").resolve()
DATABASE = "odoo18e_llm"
USER_ID = 2
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-6-luna"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"
SNAPSHOT_PATH = ROOT / "first_request_context_snapshot.json"
TRACE_PATH = ROOT / "agent_run_trace.json"
MANIFEST_PATH = ROOT / "run_manifest.json"

ORIGINAL_TASK = """我统计 HOYMILES 主项目2026年6月至9月的仓储业务情况。
按照订单日期统计已确认的入库订单和出库订单，不包含服务类订单及测试项目。
生成一个 Excel 文件，包含三个工作表：

1. 月度汇总

按月份和产品汇总，包含以下字段：
- 月份
- 产品编码
- 产品名称
- 入库数量
- 出库数量
- 结余数量

结余数量为当月入库数量减去当月出库数量。
同一个月、同一个产品只保留一行，按月份、产品编码升序排列。

2. 入库订单明细
- 订单编号
- Ref
- 订单日期
- 产品编码
- 产品名称
- 数量

3. 出库订单明细
- 订单编号
- Ref
- 订单日期
- 产品编码
- 产品名称
- 数量

另外，在月度汇总工作表中独立列出各月入库订单数和出库订单数。
所有数量均为产品数量，不统计托盘数量。"""

CONFIRMED_SCOPE = (
    "只统计 HOYMILES 主项目。测试项目不属于这个主项目的记录一律排除；"
    "不把其他包含 HOYMILES 字样的项目纳入，也不额外扩大项目范围。"
)


def _message_row(message):
    """记录非敏感 Thread 消息和结构化工具轨迹，省略 Retriever 的原始数据行。"""
    body_json = message.body_json if isinstance(message.body_json, dict) else {}
    row = {
        "id": message.id,
        "role": message.llm_role or None,
        "body": html2plaintext(message.body or ""),
        "is_error": bool(message.is_error),
        "tool_calls": [],
        "tool_result": None,
    }
    for call in body_json.get("tool_calls", []) if isinstance(body_json, dict) else []:
        function = call.get("function") or {}
        row["tool_calls"].append({
            "call_id": call.get("id"),
            "tool": function.get("name"),
            "arguments": function.get("arguments"),
        })
    if message.llm_role == "tool" and isinstance(body_json, dict):
        result = body_json.get("result")
        if isinstance(result, dict):
            row["tool_result"] = {
                "tool_name": body_json.get("tool_name"),
                "status": result.get("status"),
                "error_code": result.get("error_code"),
                "message": result.get("message"),
                "result_keys": sorted(result.keys()),
                "record_count": result.get("count", result.get("record_count")),
                "returned_count": result.get("returned_count"),
                "has_more": result.get("has_more"),
                "next_offset": result.get("next_offset"),
                "source_record_count": result.get("source_record_count"),
                "source_relation_record_count": result.get("source_relation_record_count"),
                "candidate_id": result.get("candidate_id"),
                "version_id": result.get("version_id"),
            }
        else:
            row["tool_result"] = {"tool_name": body_json.get("tool_name"), "result_type": type(result).__name__}
    return row


def _write_json(path, value):
    """以 UTF-8 JSON 保存验收证据并将权限限制为当前用户。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def run(env):
    """创建新的 Administrator Thread，调用正式 Agent/Provider/Tool 执行链并保存证据。"""
    if env.cr.dbname != DATABASE:
        raise RuntimeError(f"Unexpected database: {env.cr.dbname}")
    if any(path.exists() for path in (AUDIT_PATH, SNAPSHOT_PATH, TRACE_PATH, MANIFEST_PATH)):
        raise RuntimeError("Refusing to overwrite prompt-trim HVR-06 evidence.")

    model = env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if len(model) != 1 or model.provider_id.name != PROVIDER_NAME or model.provider_id.service != "openai":
        raise RuntimeError("The expected OpenAI GPT-5.6 Luna model is unavailable or ambiguous.")
    user = env["res.users"].browse(USER_ID).exists()
    if not user:
        raise RuntimeError("Administrator user is unavailable.")
    comparison_thread_tools = [
        "odoo_record_retriever", "office", "office_finalize", "office_prepare_context",
        "office_restore_proposal_revision", "office_save_mapping_preview",
    ]
    tools = env["llm.tool"].search([
        ("name", "in", comparison_thread_tools),
        ("active", "=", True),
    ])
    if set(tools.mapped("name")) != set(comparison_thread_tools):
        raise RuntimeError("Thread 5721's tool bindings are not all active; no Provider call made.")

    user_env = env(user=USER_ID)
    thread = user_env["llm.thread"].create({
        "name": "HVR-06 model comparison GPT-6-LUNA 2026-12-03",
        "provider_id": model.provider_id.id,
        "model_id": model.id,
        "tool_ids": [(6, 0, tools.ids)],
    })
    thread._office_bind_tools()
    if thread.user_id.id != USER_ID:
        raise RuntimeError("The Thread owner does not match Administrator.")

    thread.message_post(
        body=ORIGINAL_TASK,
        llm_role="user",
        author_id=user.partner_id.id,
    )
    thread.message_post(
        body=CONFIRMED_SCOPE,
        llm_role="user",
        author_id=user.partner_id.id,
    )

    history = thread.get_llm_messages()
    kwargs = thread._prepare_chat_kwargs(history, use_streaming=False)
    provider = model.provider_id
    serialized_tools = [provider._openai_format_tool(tool) for tool in kwargs.get("tools", [])]
    prepend = kwargs.get("prepend_messages") or []
    snapshot = {
        "thread_id": thread.id,
        "database": env.cr.dbname,
        "provider": provider.name,
        "model": model.name,
        "tool_names": sorted(tool.name for tool in kwargs.get("tools", [])),
        "thread_tools": sorted(thread.tool_ids.mapped("name")),
        "user_message_count": sum(1 for msg in history if msg.llm_role == "user"),
        "thread_messages": [
            {"role": msg.llm_role, "body": html2plaintext(msg.body or "")}
            for msg in history
        ],
        "system_messages": prepend,
        "system_chars": sum(len(str(item.get("content", ""))) for item in prepend if item.get("role") == "system"),
        "schema_json": serialized_tools,
        "schema_chars_compact_json": len(json.dumps(serialized_tools, ensure_ascii=False, separators=(",", ":"))),
    }
    # 请求前逐字核对系统指引、四份 Mapping 与 Schema，确保对照只改变模型。
    baseline_path = Path(
        "/Users/lijianqiang/Documents/odoo18e_llm/office_engine/docs/implementation/evidence/CC-M4-07/"
        "HVR06_model_compare_20261203_gpt56_sol/first_request_context_snapshot.json"
    )
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    if snapshot["system_messages"] != baseline["system_messages"]:
        raise RuntimeError("System Prompt/Mapping differs from Thread 5717; no Provider call made.")
    if snapshot["schema_json"] != baseline["schema_json"]:
        raise RuntimeError("Provider Tool Schema differs from Thread 5717; no Provider call made.")
    if snapshot["tool_names"] != baseline["tool_names"]:
        raise RuntimeError("Tool selection differs from Thread 5721; no Provider call made.")
    if snapshot["thread_tools"] != baseline["thread_tools"]:
        raise RuntimeError("Bound Thread tools differ from Thread 5721; no Provider call made.")
    current_user_messages = [item["body"] for item in snapshot["thread_messages"] if item.get("role") == "user"]
    baseline_user_messages = [item["body"] for item in baseline["thread_messages"] if item.get("role") == "user"][:2]
    if current_user_messages != baseline_user_messages:
        raise RuntimeError("Original task or confirmed business scope differs from Thread 5717; no Provider call made.")
    snapshot["comparison_baseline"] = {
        "thread_id": baseline["thread_id"],
        "model": baseline["model"],
        "system_prompt_exact_match": True,
        "schema_exact_match": True,
        "tool_selection_exact_match": True,
        "thread_tool_bindings_exact_match": True,
        "user_task_and_scope_exact_match": True,
    }
    snapshot["runtime_comparison_config"] = {
        "agent_model": model.name,
        "hosted_ci_model": "gpt-5.6-sol (same as Thread 5721 Candidate 1873)",
        "reasoning_effort": "none (process-local for this Agent model only)",
        "route": "existing /v1/chat/completions Agent tool-call route and existing Responses Hosted CI route",
    }
    _write_json(SNAPSHOT_PATH, snapshot)

    params = env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    previous_value = previous.value if previous else None
    audit_existed = bool(previous)
    params.set_param(AUDIT_PARAMETER, str(thread.id))
    env.cr.commit()

    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    # Pin Hosted CI to Thread 5721's actual model while only changing the Agent model.
    import importlib
    from types import SimpleNamespace
    m2_edit = importlib.import_module("odoo.addons.office_engine_m2.services.edit_orchestrator")
    m3_export = importlib.import_module("odoo.addons.office_engine_m3.services.export_orchestrator")
    hosted_model = env["llm.model"].search([("name", "=", "gpt-5.6-sol")], limit=2)
    if len(hosted_model) != 1:
        raise RuntimeError("Thread 5721 Hosted CI model gpt-5.6-sol is unavailable or ambiguous.")
    hosted_dependencies = m2_edit._provider_dependencies(env, SimpleNamespace(model_id=hosted_model))
    if not hosted_dependencies or hosted_dependencies[2] != "gpt-5.6-sol":
        raise RuntimeError("Could not reproduce the Thread 5721 Hosted CI model/configuration.")
    original_export_dependencies = m3_export._provider_dependencies
    m3_export._provider_dependencies = lambda _env, _thread: hosted_dependencies

    thread_class = type(thread)
    original_prepare_chat_kwargs = thread_class._prepare_chat_kwargs
    def _prepare_gpt6_kwargs(record, message_history, use_streaming):
        """仅为当前对照 Thread 设置 API 参数；不改变 Prompt、Tool Schema 或产品文件。"""
        values = original_prepare_chat_kwargs(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    thread_class._prepare_chat_kwargs = _prepare_gpt6_kwargs
    started = time.perf_counter()
    event_types = []
    generation_exception = None
    try:
        try:
            for event in thread.generate():
                if isinstance(event, dict):
                    event_types.append(event.get("type"))
        except Exception as exc:
            generation_exception = {"type": type(exc).__name__, "message": str(exc)[:1000]}
    finally:
        thread_class._prepare_chat_kwargs = original_prepare_chat_kwargs
        m3_export._provider_dependencies = original_export_dependencies
    elapsed_seconds = round(time.perf_counter() - started, 3)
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

    messages = user_env["mail.message"].search([
        ("model", "=", "llm.thread"),
        ("res_id", "=", thread.id),
    ], order="id")
    message_rows = [_message_row(message) for message in messages]
    versions = user_env["office.workbook.version"].search([("thread_id", "=", thread.id)], order="version_no, id")
    sessions = user_env["office.mapping.session"].search([("thread_id", "=", thread.id)], order="id")
    office_usage = user_env["office.llm.usage"].search([("thread_id", "=", thread.id)], order="id")

    audit_rows = [json.loads(line) for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    requests = [row for row in audit_rows if row.get("event") == "sdk_request_submitted"]
    responses = [row for row in audit_rows if row.get("event") == "provider_response_received"]
    errors = [row for row in audit_rows if row.get("event") == "sdk_request_error"]
    tokens = {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "cached_prompt_tokens": 0, "total_tokens": 0}
    for row in responses:
        usage = ((row.get("response") or {}).get("usage") or {})
        tokens["requests"] += 1
        tokens["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
        tokens["completion_tokens"] += int(usage.get("completion_tokens") or 0)
        tokens["cached_prompt_tokens"] += int(((usage.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        tokens["total_tokens"] += int(usage.get("total_tokens") or 0)

    tool_calls = [call for message in message_rows for call in message["tool_calls"]]
    count_by_name = {}
    for call in tool_calls:
        count_by_name[call.get("tool") or "unknown"] = count_by_name.get(call.get("tool") or "unknown", 0) + 1
    output_files = []
    for version in versions:
        output_files.append({
            "version_id": version.id,
            "version_no": version.version_no,
            "state": version.state,
            "validation_result": version.validation_result,
            "filename": version.filename,
            "file_size": version.file_size,
            "output_sha256": version.output_sha256,
            "provider_model": version.provider_model,
            "source_record_count": None,
            "source_relation_record_count": None,
            "provider_usage_json": version.provider_usage_json,
        })

    trace = {
        "thread_id": thread.id,
        "provider": provider.name,
        "model": model.name,
        "generation_elapsed_seconds": elapsed_seconds,
        "event_types": event_types,
        "generation_exception": generation_exception,
        "provider_request_count": len(requests),
        "provider_response_count": len(responses),
        "provider_error_count": len(errors),
        "request_parameters": [{
            "model": row.get("model"),
            "reasoning_effort": (row.get("payload") or {}).get("reasoning_effort"),
            "stream": (row.get("payload") or {}).get("stream"),
        } for row in requests],
        "token_usage": tokens,
        "hosted_ci_model": "gpt-5.6-sol (pinned to Thread 5721)",
        "hosted_ci_configuration_verified": hosted_dependencies[2] == "gpt-5.6-sol",
        "office_usage": [{
            "provider": item.provider_code,
            "model": item.model_name,
            "prompt_tokens": item.prompt_tokens,
            "completion_tokens": item.completion_tokens,
            "total_tokens": item.total_tokens,
            "elapsed_ms": item.elapsed_ms,
            "outcome": item.outcome,
            "error_code": item.error_code,
        } for item in office_usage],
        "tool_call_count": len(tool_calls),
        "tool_calls_by_name": count_by_name,
        "tool_calls": tool_calls,
        "thread_messages": message_rows,
        "sessions": [{"id": item.id, "origin_kind": item.origin_kind, "state": item.state} for item in sessions],
        "workbook_versions": output_files,
        "raw_provider_audit": str(AUDIT_PATH),
        "raw_provider_audit_sha256": hashlib.sha256(AUDIT_PATH.read_bytes()).hexdigest(),
        "raw_provider_audit_bytes": AUDIT_PATH.stat().st_size,
        "ui_hvr_status": "NOT RUN; this execution used the actual Odoo Shell Thread.generate chain, not the browser/UI.",
    }
    _write_json(TRACE_PATH, trace)
    _write_json(MANIFEST_PATH, {
        "database": env.cr.dbname,
        "thread_id": thread.id,
        "user_id": user.id,
        "provider": provider.name,
        "model": model.name,
        "tools_bound_to_thread": sorted(thread.tool_ids.mapped("name")),
        "tool_call_count": len(tool_calls),
        "tool_calls_by_name": count_by_name,
        "provider_requests": len(requests),
        "provider_responses": len(responses),
        "provider_errors": len(errors),
        "token_usage": tokens,
        "generation_elapsed_seconds": elapsed_seconds,
        "session_count": len(sessions),
        "candidate_count": len(versions),
        "candidate_states": [item.state for item in versions],
        "audit_sha256": trace["raw_provider_audit_sha256"],
        "audit_bytes": trace["raw_provider_audit_bytes"],
        "generation_exception": generation_exception,
    })
    print(json.dumps({
        "database": env.cr.dbname,
        "thread_id": thread.id,
        "provider": provider.name,
        "model": model.name,
        "tool_calls_by_name": count_by_name,
        "provider_requests": len(requests),
        "provider_errors": len(errors),
        "tokens": tokens,
        "elapsed_seconds": elapsed_seconds,
        "candidate_versions": output_files,
        "generation_exception": generation_exception,
        "audit_sha256": trace["raw_provider_audit_sha256"],
    }, ensure_ascii=False, indent=2))


run(env)
