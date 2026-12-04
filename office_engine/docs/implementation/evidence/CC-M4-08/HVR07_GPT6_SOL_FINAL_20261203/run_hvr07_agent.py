"""通过正式 Odoo Thread/Agent/Tool 链执行一次 HVR-07 CMR 任务。"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


# Odoo Shell 通过 stdin 执行本文件时没有 __file__，此时使用固定证据目录。
ROOT = (
    Path(__file__).resolve().parent
    if "__file__" in globals()
    else Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_FINAL_20261203"
)
TEMPLATE = ROOT / "CMR_A4_Template.xlsx"
TEMPLATE_SHA = "11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1"
DATABASE = "odoo18e_llm"
USER_ID = 2
ORDER_NUMBER = "OO202611092750"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-6-sol"
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"
TASK = (
    f"请根据已确认的出库订单 {ORDER_NUMBER}，使用我上传的 CMR Excel 模板，生成一份英文国际公路运输运单（CMR Consignment Note）。\n"
    "从系统中获取相关业务数据，按照 CMR 各栏目的业务含义填写。\n"
    "对于系统中不存在或无法确定的信息，保留空白并说明需要补充的内容，不得编造数据。\n"
    "保留模板原有的栏目编号、边框、合并单元格、版式及 A4 单页打印设置。\n"
    "签名、盖章及实际收货确认栏目留空。\n"
    "完成后提供 Excel 文件供我审核、确认和下载。\n"
    "上一份候选的业务数据基本正确，但没有纳入可用的包裹体积，且第4栏文字在打印时被截断。请从空白模板重新完成本任务并重新查询相关业务数据。\n"
    "请使用现有记录中可靠的包裹体积信息；未有来源的内容保持空白。第4栏只在来源能够证明承运人实际接管地点及时间时填写；仓库地点、计划时间或拣货完成时间不能替代实际接管信息，无法证明时整栏留空并在审阅说明中列出待补信息。\n"
    "确保已填写内容完整可读并保留原模板的编号、边框、合并单元格和A4纵向单页打印；所有签名、盖章和实际收货确认栏仍保持空白。"
)


def _write_json(path: Path, value):
    """将验收证据保存为 JSON，并限制为当前用户可读写。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _summary_message(message):
    """保存非原始业务数据的 Thread 消息和工具调用摘要。"""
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
        fn = call.get("function") or {}
        row["tool_calls"].append({
            "call_id": call.get("id"),
            "tool": fn.get("name"),
            "arguments": fn.get("arguments"),
        })
    if message.llm_role == "tool":
        result = body_json.get("result")
        if isinstance(result, dict):
            row["tool_result"] = {
                "tool_name": body_json.get("tool_name"),
                "status": result.get("status"),
                "operation_status": result.get("operation_status"),
                "error_code": result.get("error_code"),
                "message": result.get("message"),
                "record_count": result.get("record_count", result.get("count")),
                "returned_count": result.get("returned_count"),
                "has_more": result.get("has_more"),
                "source_record_count": result.get("source_record_count"),
                "source_relation_record_count": result.get("source_relation_record_count"),
                "candidate_version_id": result.get("candidate_version_id"),
                "candidate_state": result.get("candidate_state"),
                "candidate_sha256": result.get("candidate_output_sha256"),
                "result_keys": sorted(result),
            }
    return row


def run(env):
    """创建一次性验收 Thread，上传原模板并运行既有 Agent。"""
    task_started = time.perf_counter()
    if env.cr.dbname != DATABASE:
        raise RuntimeError("Unexpected database; refusing HVR-07 execution.")
    if any(path.exists() for path in [ROOT / "run_manifest.json", ROOT / "agent_run_trace.json", AUDIT_PATH]):
        raise RuntimeError("HVR-07 evidence already exists; refusing to overwrite.")
    if not TEMPLATE.is_file() or hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise RuntimeError("The original CMR template is missing or has changed.")

    user_env = env(user=USER_ID)
    provider_model = user_env["llm.model"].search([("name", "=", MODEL_NAME)], limit=2)
    if (
        len(provider_model) != 1
        or provider_model.provider_id.name != PROVIDER_NAME
        or provider_model.provider_id.service != "openai"
    ):
        raise RuntimeError("The authorized GPT-6 Luna Agent model is unavailable or ambiguous.")
    base_tools = user_env["llm.tool"].search([
        ("name", "in", ["odoo_record_retriever", "office"]), ("active", "=", True)
    ])
    if set(base_tools.mapped("name")) != {"odoo_record_retriever", "office"}:
        raise RuntimeError("The existing Retriever and Office tools are not both active.")

    thread = user_env["llm.thread"].create({
        "name": f"HVR-07 CMR GPT-6 Sol Final {ORDER_NUMBER} 2026-12-03",
        "provider_id": provider_model.provider_id.id,
        "model_id": provider_model.id,
        "tool_ids": [(6, 0, base_tools.ids)],
    })
    thread._office_bind_tools()
    if thread.user_id.id != USER_ID or thread.model_id.name != MODEL_NAME:
        raise RuntimeError("The HVR-07 Thread identity/model does not match the approved run.")

    template_bytes = TEMPLATE.read_bytes()
    attachment_vals = {
        "name": TEMPLATE.name,
        "type": "binary",
        "datas": base64.b64encode(template_bytes),
        "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "res_model": "llm.thread",
        "res_id": thread.id,
        "public": False,
    }
    if "company_id" in user_env["ir.attachment"]._fields:
        attachment_vals["company_id"] = user_env.company.id
    template_attachment = user_env["ir.attachment"].create(attachment_vals)
    thread.message_post(
        body=TASK,
        llm_role="user",
        author_id=user_env.user.partner_id.id,
        attachment_ids=[template_attachment.id],
    )
    thread._office_bind_tools()

    context_messages = thread.get_llm_messages()
    prepared = thread._prepare_chat_kwargs(context_messages, use_streaming=False)
    formatted_tools = [provider_model.provider_id._openai_format_tool(tool) for tool in prepared.get("tools", [])]
    system_messages = prepared.get("prepend_messages") or []
    _write_json(ROOT / "first_request_context.json", {
        "thread_id": thread.id,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": provider_model.provider_id.name,
        "agent_model": provider_model.name,
        "thread_tool_names": sorted(thread.tool_ids.mapped("name")),
        "provider_tool_names": sorted(tool.name for tool in prepared.get("tools", [])),
        "user_task": TASK,
        "template_attachment_id": template_attachment.id,
        "template_filename": template_attachment.name,
        "template_sha256": TEMPLATE_SHA,
        "system_messages": system_messages,
        "tool_schemas": formatted_tools,
    })

    params = user_env["ir.config_parameter"].sudo()
    previous = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
    audit_existed = bool(previous)
    previous_value = previous.value if previous else None
    allowed = {
        int(value.strip())
        for value in (previous_value or "").split(",")
        if value.strip().isdigit()
    }
    allowed.add(thread.id)
    params.set_param(AUDIT_PARAMETER, ",".join(map(str, sorted(allowed))))
    env.cr.commit()

    old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
    old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
    os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
    os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
    AUDIT_PATH.touch(mode=0o600)
    os.chmod(AUDIT_PATH, stat.S_IRUSR | stat.S_IWUSR)

    started = time.perf_counter()
    events = []
    exception = None
    thread_class = type(thread)
    original_prepare_chat_kwargs = thread_class._prepare_chat_kwargs

    def _prepare_gpt6_kwargs(record, message_history, use_streaming):
        """沿用 GPT-6 Luna 已验证的 Chat Completions 参数，不改变任务或 Schema。"""
        values = original_prepare_chat_kwargs(record, message_history, use_streaming)
        if record.model_id.name == MODEL_NAME and record._office_is_active():
            values["reasoning_effort"] = "none"
        return values

    thread_class._prepare_chat_kwargs = _prepare_gpt6_kwargs
    try:
        for event in thread.generate():
            if isinstance(event, dict):
                events.append(event.get("type"))
    except Exception as exc:
        exception = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        thread_class._prepare_chat_kwargs = original_prepare_chat_kwargs
    elapsed_seconds = round(time.perf_counter() - started, 3)
    total_elapsed_seconds = round(time.perf_counter() - task_started, 3)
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

    messages = user_env["mail.message"].search([
        ("model", "=", "llm.thread"), ("res_id", "=", thread.id)
    ], order="id")
    versions = user_env["office.workbook.version"].search([("thread_id", "=", thread.id)], order="id")
    sessions = user_env["office.mapping.session"].search([("thread_id", "=", thread.id)], order="id")
    usage = user_env["office.llm.usage"].search([("thread_id", "=", thread.id)], order="id")

    candidate_files = []
    for version in versions:
        attachment = version.output_attachment_id
        receipt = {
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
        if attachment:
            attachment.check_access("read")
            content = base64.b64decode(attachment.datas or b"")
            actual_sha = hashlib.sha256(content).hexdigest()
            receipt["attachment_id"] = attachment.id
            receipt["attachment_sha256"] = actual_sha
            receipt["attachment_sha_matches_version"] = actual_sha == version.output_sha256
            candidate_path = ROOT / f"Candidate_v{version.id}.xlsx"
            candidate_path.write_bytes(content)
            os.chmod(candidate_path, stat.S_IRUSR | stat.S_IWUSR)
            candidate_files.append({"version_id": version.id, "path": str(candidate_path.resolve()), "sha256": actual_sha})
        candidate_files.append(receipt)

    audit_lines = [line for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    audit_rows = [json.loads(line) for line in audit_lines]
    responses = [row for row in audit_rows if row.get("event") == "provider_response_received"]
    token_totals = {"prompt_tokens": 0, "completion_tokens": 0, "cached_prompt_tokens": 0, "reasoning_tokens": 0, "total_tokens": 0}
    for row in responses:
        usage_data = ((row.get("response") or {}).get("usage") or {})
        token_totals["prompt_tokens"] += int(usage_data.get("prompt_tokens") or 0)
        token_totals["completion_tokens"] += int(usage_data.get("completion_tokens") or 0)
        token_totals["cached_prompt_tokens"] += int(((usage_data.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        token_totals["reasoning_tokens"] += int(((usage_data.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0)
        token_totals["total_tokens"] += int(usage_data.get("total_tokens") or 0)

    trace = {
        "thread_id": thread.id,
        "user_id": USER_ID,
        "database": env.cr.dbname,
        "provider": provider_model.provider_id.name,
        "agent_model": provider_model.name,
        "hosted_ci_model_from_candidate": versions[-1].provider_model if versions else None,
        "task_elapsed_seconds": elapsed_seconds,
        "end_to_end_elapsed_seconds_including_thread_setup": total_elapsed_seconds,
        "event_types": events,
        "generation_exception": exception,
        "provider_request_count": sum(row.get("event") == "sdk_request_submitted" for row in audit_rows),
        "provider_response_count": len(responses),
        "provider_error_count": sum(row.get("event") == "sdk_request_error" for row in audit_rows),
        "token_usage_from_provider_audit": token_totals,
        "tool_call_count": sum(len(item["tool_calls"]) for item in [_summary_message(m) for m in messages]),
        "thread_messages": [_summary_message(m) for m in messages],
        "candidates": candidate_files,
        "sessions": [{"id": s.id, "state": s.state, "current_version_id": s.current_version_id.id, "last_valid_version_id": s.last_valid_version_id.id} for s in sessions],
        "office_usage_records": [{
            "provider": u.provider_code,
            "model": u.model_name,
            "prompt_tokens": u.prompt_tokens,
            "completion_tokens": u.completion_tokens,
            "reasoning_tokens": u.reasoning_tokens,
            "total_tokens": u.total_tokens,
            "elapsed_ms": u.elapsed_ms,
            "outcome": u.outcome,
            "error_code": u.error_code,
        } for u in usage],
        "ui_download_observed": False,
        "api_cost_usd": "UNKNOWN; provider telemetry did not include billing amount.",
    }
    _write_json(ROOT / "agent_run_trace.json", trace)
    _write_json(ROOT / "run_manifest.json", {
        "status": "CANDIDATE_CREATED" if versions else "NO_CANDIDATE",
        "thread_id": thread.id,
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "provider": provider_model.provider_id.name,
        "agent_model": provider_model.name,
        "candidate_ids": versions.ids,
        "elapsed_seconds": elapsed_seconds,
        "end_to_end_elapsed_seconds_including_thread_setup": total_elapsed_seconds,
        "provider_requests": trace["provider_request_count"],
        "provider_responses": trace["provider_response_count"],
        "provider_errors": trace["provider_error_count"],
        "token_usage": token_totals,
        "api_cost_usd": trace["api_cost_usd"],
        "template_filename": TEMPLATE.name,
        "template_sha256": TEMPLATE_SHA,
        "selected_order_number": ORDER_NUMBER,
        "ui_hvr": False,
    })
    print(json.dumps({
        "thread_id": thread.id,
        "candidate_ids": versions.ids,
        "elapsed_seconds": elapsed_seconds,
        "provider_requests": trace["provider_request_count"],
        "provider_responses": trace["provider_response_count"],
        "provider_errors": trace["provider_error_count"],
        "token_usage": token_totals,
        "candidate_summary": [x for x in candidate_files if "version_id" in x and "path" not in x],
        "exception": exception,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
