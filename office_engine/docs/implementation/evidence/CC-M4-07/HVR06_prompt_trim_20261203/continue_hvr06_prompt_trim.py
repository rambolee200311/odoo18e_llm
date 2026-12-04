"""在原 HVR-06 Thread 上记录一次通用继续请求并保留同一 Provider 审计链。"""

import json
import os
import stat
import time
from pathlib import Path

from odoo.tools import html2plaintext


ROOT = Path("office_engine/docs/implementation/evidence/CC-M4-07/HVR06_prompt_trim_20261203").resolve()
DATABASE = "odoo18e_llm"
THREAD_ID = 5717
USER_ID = 2
AUDIT_PARAMETER = "office_engine.m4_tv.audit_thread_ids"
AUDIT_PATH = ROOT / "provider_sdk_audit.jsonl"
FOLLOW_UP = "请根据刚才工具返回的错误自行修正，继续完成已授权的原始任务，保持所有业务范围及输出要求不变。"


def _dump(path, value):
    """以受限权限保存续跑期间的新增 Thread 证据。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


if env.cr.dbname != DATABASE:
    raise RuntimeError(f"Unexpected database: {env.cr.dbname}")
user_env = env(user=USER_ID)
thread = user_env["llm.thread"].browse(THREAD_ID).exists()
if not thread or thread.user_id.id != USER_ID:
    raise RuntimeError("The original Administrator-owned HVR-06 Thread is unavailable.")

params = env["ir.config_parameter"].sudo()
existing = params.search([("key", "=", AUDIT_PARAMETER)], limit=1)
old_value = existing.value if existing else None
had_value = bool(existing)
params.set_param(AUDIT_PARAMETER, str(thread.id))
env.cr.commit()

old_enabled = os.environ.get("OFFICE_M4_TV_OBSERVABILITY")
old_path = os.environ.get("OFFICE_M4_TV_PROVIDER_AUDIT_PATH")
os.environ["OFFICE_M4_TV_OBSERVABILITY"] = "1"
os.environ["OFFICE_M4_TV_PROVIDER_AUDIT_PATH"] = str(AUDIT_PATH)
prior_ids = set(thread.message_ids.ids)
started = time.perf_counter()
events = []
failure = None
try:
    for event in thread.generate(user_message_body=FOLLOW_UP, attachment_ids=[]):
        if isinstance(event, dict):
            events.append(event.get("type"))
except Exception as exc:
    failure = {"type": type(exc).__name__, "message": str(exc)[:1000]}
elapsed = round(time.perf_counter() - started, 3)
try:
    if had_value:
        params.set_param(AUDIT_PARAMETER, old_value)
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

new_messages = thread.message_ids.filtered(lambda message: message.id not in prior_ids).sorted(key=lambda item: item.id)
rows = []
tool_counts = {}
for message in new_messages:
    data = message.body_json if isinstance(message.body_json, dict) else {}
    row = {"id": message.id, "role": message.llm_role, "body": html2plaintext(message.body or ""), "tool_calls": []}
    for call in data.get("tool_calls", []):
        function = call.get("function") or {}
        name = function.get("name") or "unknown"
        tool_counts[name] = tool_counts.get(name, 0) + 1
        row["tool_calls"].append({"tool": name, "arguments": function.get("arguments")})
    if message.llm_role == "tool":
        result = data.get("result")
        row["tool_result"] = {
            "tool_name": data.get("tool_name"),
            "status": result.get("status") if isinstance(result, dict) else None,
            "error_code": result.get("error_code") if isinstance(result, dict) else None,
            "message": result.get("message") if isinstance(result, dict) else None,
            "source_record_count": result.get("source_record_count") if isinstance(result, dict) else None,
            "source_relation_record_count": result.get("source_relation_record_count") if isinstance(result, dict) else None,
        }
    rows.append(row)

result = {
    "thread_id": thread.id,
    "follow_up": FOLLOW_UP,
    "elapsed_seconds": elapsed,
    "event_types": events,
    "exception": failure,
    "new_message_count": len(rows),
    "new_tool_calls_by_name": tool_counts,
    "new_messages": rows,
}
_dump(ROOT / "continuation_trace.json", result)
print(json.dumps({
    "thread_id": thread.id,
    "elapsed_seconds": elapsed,
    "new_tool_calls_by_name": tool_counts,
    "final_assistant_text": next((row["body"] for row in reversed(rows) if row["role"] == "assistant" and row["body"]), None),
    "exception": failure,
}, ensure_ascii=False, indent=2))
