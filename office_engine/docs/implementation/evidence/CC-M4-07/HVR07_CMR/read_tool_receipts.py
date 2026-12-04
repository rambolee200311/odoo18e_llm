"""只读导出 HVR-07 两次 Office Tool 回执的消息结构。"""

import json
from pathlib import Path


EXPECTED_DB = "odoo18e_llm"
THREAD_ID = 5724
MESSAGE_IDS = [577243, 577244, 577245, 577246]


def run(env):
    """通过 ORM 读取指定 Thread 消息，不修改数据库。"""
    if env.cr.dbname != EXPECTED_DB:
        raise RuntimeError("Unexpected database; refusing to inspect HVR evidence.")
    user_env = env(user=2)
    thread = user_env["llm.thread"].browse(THREAD_ID).exists()
    if not thread:
        raise RuntimeError("HVR-07 Thread not found.")
    output = []
    for message in user_env["mail.message"].browse(MESSAGE_IDS).exists():
        body_json = message.body_json if isinstance(message.body_json, dict) else {}
        tool_result = body_json.get("result")
        summary = {
            "id": message.id,
            "thread_id": message.res_id if message.model == "llm.thread" else None,
            "role": message.llm_role,
            "body": message.body,
            "body_json_keys": sorted(body_json),
            "tool_name": body_json.get("tool_name"),
            "status": body_json.get("status"),
            "error": body_json.get("error"),
            "arguments": body_json.get("arguments"),
            "result": tool_result if isinstance(tool_result, dict) else None,
        }
        output.append(summary)
        print(json.dumps(summary, ensure_ascii=False, default=str))
    report_path = Path(
        "/Users/lijianqiang/Documents/odoo18e_llm/office_engine/docs/implementation/"
        "evidence/CC-M4-07/HVR07_CMR/office_tool_receipts.json"
    )
    report_path.write_text(json.dumps(output, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


run(env)
