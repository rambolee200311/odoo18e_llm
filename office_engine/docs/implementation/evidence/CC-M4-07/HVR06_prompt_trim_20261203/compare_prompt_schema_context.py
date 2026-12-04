"""从 Thread 5520/5717 的真实 Provider 审计提取提示词与 Schema 并作规模对比。"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / "HVR06_shell_20261203" / "provider_sdk_audit.jsonl"
CURRENT = ROOT / "provider_sdk_audit.jsonl"

def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def first_request(rows, thread_id):
    return next(row for row in rows if row.get("event") == "sdk_request_submitted" and thread_id in (row.get("thread_ids") or []))

def extract(path, rows, thread_id, label):
    req = first_request(rows, thread_id)
    payload = req["payload"]
    messages = payload.get("messages") or []
    tools = payload.get("tools") or []
    system = [message for message in messages if message.get("role") == "system"]
    prompt_text = "\n\n".join(
        f"[system message {index + 1}]\n{message.get('content') or ''}"
        for index, message in enumerate(system)
    ) + "\n"
    prompt_path = ROOT / f"{label}_system_prompt.txt"
    prompt_path.write_text(prompt_text, encoding="utf-8")
    prompt_path.chmod(0o600)
    schema_path = ROOT / f"{label}_tool_schema.json"
    schema_text = json.dumps(tools, ensure_ascii=False, indent=2) + "\n"
    schema_path.write_text(schema_text, encoding="utf-8")
    schema_path.chmod(0o600)
    compact_schema = json.dumps(tools, ensure_ascii=False, separators=(",", ":"))
    all_requests = [row for row in rows if row.get("event") == "sdk_request_submitted" and thread_id in (row.get("thread_ids") or [])]
    response_by_id = {
        row.get("request_id"): row
        for row in rows
        if row.get("event") == "provider_response_received" and thread_id in (row.get("thread_ids") or [])
    }
    agent_requests = [row for row in all_requests if (row.get("payload") or {}).get("tools")]
    sdk_totals = {key: 0 for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
    agent_totals = {key: 0 for key in sdk_totals}
    for row in all_requests:
        response = response_by_id.get(row.get("request_id"), {})
        usage = ((response.get("response") or {}).get("usage") or {})
        for key in sdk_totals:
            sdk_totals[key] += int(usage.get(key) or 0)
    for row in agent_requests:
        response = response_by_id.get(row.get("request_id"), {})
        usage = ((response.get("response") or {}).get("usage") or {})
        for key in agent_totals:
            agent_totals[key] += int(usage.get(key) or 0)
    mapping_sizes = [
        {"index": index, "chars": len(message.get("content") or ""), "mapping_id": ((message.get("content") or "").splitlines()[0])}
        for index, message in enumerate(system, start=1)
        if (message.get("content") or "").startswith(("Business Mapping ", "Source-controlled Business Semantic Mapping "))
    ]
    tool_replies = {}
    tool_reply_occurrences = []
    for row in all_requests:
        messages = (row.get("payload") or {}).get("messages") or []
        call_names = {}
        for message in messages:
            for call in message.get("tool_calls") or []:
                call_names[call.get("id")] = (call.get("function") or {}).get("name")
        for message in messages:
            if message.get("role") != "tool":
                continue
            call_id = message.get("tool_call_id")
            tool_name = call_names.get(call_id, "unknown")
            key = (tool_name, call_id or json.dumps(message, ensure_ascii=False, sort_keys=True))
            tool_replies[key] = message
            tool_reply_occurrences.append((tool_name, message))
    tool_reply_metrics = {}
    for tool_name in sorted({key[0] for key in tool_replies}):
        unique = [message for (name, _), message in tool_replies.items() if name == tool_name]
        occurrences = [message for name, message in tool_reply_occurrences if name == tool_name]
        tool_reply_metrics[tool_name] = {
            "unique_reply_count": len(unique),
            "unique_reply_chars": sum(len(message.get("content") or "") for message in unique),
            "reply_occurrences_in_all_requests": len(occurrences),
            "reply_chars_in_all_requests": sum(len(message.get("content") or "") for message in occurrences),
        }
    return {
        "thread_id": thread_id,
        "provider": req.get("provider_name"),
        "model": payload.get("model"),
        "first_request_id": req.get("request_id"),
        "first_request_usage": ((response_by_id.get(req.get("request_id"), {}).get("response") or {}).get("usage") or {}),
        "first_request_message_count": len(messages),
        "first_request_message_json_chars": len(json.dumps(messages, ensure_ascii=False, separators=(",", ":"))),
        "first_request_message_json_bytes": len(json.dumps(messages, ensure_ascii=False, separators=(",", ":")).encode("utf-8")),
        "system_message_count": len(system),
        "system_chars": sum(len(message.get("content") or "") for message in system),
        "system_utf8_bytes": sum(len((message.get("content") or "").encode("utf-8")) for message in system),
        "mapping_system_messages": mapping_sizes,
        "non_mapping_system_chars": sum(len(message.get("content") or "") for message in system) - sum(item["chars"] for item in mapping_sizes),
        "tool_names": [tool.get("function", {}).get("name") for tool in tools],
        "tool_count": len(tools),
        "compact_schema_json_chars": len(compact_schema),
        "compact_schema_json_utf8_bytes": len(compact_schema.encode("utf-8")),
        "pretty_schema_json_chars": len(schema_text),
        "prompt_extract": prompt_path.name,
        "schema_extract": schema_path.name,
        "agent_provider_request_count": len(agent_requests),
        "agent_provider_usage": agent_totals,
        "all_sdk_request_count": len(all_requests),
        "all_sdk_usage": sdk_totals,
        "unique_tool_reply_count": len(tool_replies),
        "unique_tool_reply_chars": sum(len(message.get("content") or "") for message in tool_replies.values()),
        "tool_reply_occurrences_in_all_requests": len(tool_reply_occurrences),
        "tool_reply_chars_in_all_requests": sum(len(message.get("content") or "") for _, message in tool_reply_occurrences),
        "tool_reply_metrics_by_name": tool_reply_metrics,
    }

baseline_rows = read_rows(BASELINE)
current_rows = read_rows(CURRENT)
baseline = extract(BASELINE, baseline_rows, 5520, "before_thread5520")
current = extract(CURRENT, current_rows, 5717, "after_thread5717")

def schema_signature(value):
    """移除纯描述文字后保留 Schema 结构、类型、枚举和 required 约束。"""
    if isinstance(value, dict):
        return {key: schema_signature(item) for key, item in value.items() if key not in {"description", "title"}}
    if isinstance(value, list):
        return [schema_signature(item) for item in value]
    return value

before_schema = json.loads((ROOT / baseline["schema_extract"]).read_text(encoding="utf-8"))
after_schema = json.loads((ROOT / current["schema_extract"]).read_text(encoding="utf-8"))
comparison = {
    "note": "System/Schema byte sizes are direct serialized evidence. The schemas are structurally identical after removing description/title text. Token totals are provider-reported; task inputs and tool-result trajectories differ, so aggregate token reduction is descriptive, not a controlled isolated benchmark. Tool reply sizes reflect different Agent call trajectories; no Retriever result fields were deleted in this change.",
    "schema_structure_equal_ignoring_description_and_title": schema_signature(before_schema) == schema_signature(after_schema),
    "baseline": baseline,
    "after": current,
    "deltas": {
        "system_chars_reduction_pct": round((1-current["system_chars"]/baseline["system_chars"])*100, 2),
        "non_mapping_system_chars_reduction_pct": round((1-current["non_mapping_system_chars"]/baseline["non_mapping_system_chars"])*100, 2),
        "schema_compact_json_chars_reduction_pct": round((1-current["compact_schema_json_chars"]/baseline["compact_schema_json_chars"])*100, 2),
        "agent_provider_total_tokens_reduction_pct": round((1-current["agent_provider_usage"]["total_tokens"]/baseline["agent_provider_usage"]["total_tokens"])*100, 2),
        "agent_provider_requests_reduction_pct": round((1-current["agent_provider_request_count"]/baseline["agent_provider_request_count"])*100, 2),
        "repeated_system_chars_baseline": baseline["system_chars"]*baseline["agent_provider_request_count"],
        "repeated_system_chars_after": current["system_chars"]*current["agent_provider_request_count"],
        "repeated_schema_chars_baseline": baseline["compact_schema_json_chars"]*baseline["agent_provider_request_count"],
        "repeated_schema_chars_after": current["compact_schema_json_chars"]*current["agent_provider_request_count"],
        "unique_retriever_reply_chars_reduction_pct": round((1-current["tool_reply_metrics_by_name"]["odoo_record_retriever"]["unique_reply_chars"]/baseline["tool_reply_metrics_by_name"]["odoo_record_retriever"]["unique_reply_chars"])*100, 2),
        "repeated_retriever_reply_chars_reduction_pct": round((1-current["tool_reply_metrics_by_name"]["odoo_record_retriever"]["reply_chars_in_all_requests"]/baseline["tool_reply_metrics_by_name"]["odoo_record_retriever"]["reply_chars_in_all_requests"])*100, 2),
    },
}
out = ROOT / "prompt_schema_context_comparison.json"
out.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
out.chmod(0o600)
print(json.dumps(comparison, ensure_ascii=False, indent=2))
