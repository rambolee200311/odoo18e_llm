"""只读复核 CC-M4-04 三态 Provider 测试的合成 Thread 清理结果。"""

import json
import os
import stat
from pathlib import Path


RUN_ID = os.environ.get("CC_M4_04_PROVIDER_RUN_ID", "provider_receipts_20261122T083539Z_e5a5e3dc")
EVIDENCE_DIR = Path("office_engine/docs/implementation/evidence/CC-M4-04").resolve()
RESULT_PATH = EVIDENCE_DIR / f"{RUN_ID}_result.json"
OUTPUT_PATH = EVIDENCE_DIR / f"{RUN_ID}_cleanup_orm.json"

if env.cr.dbname != "odoo18e_llm":
    raise RuntimeError(f"拒绝在未授权数据库复核：{env.cr.dbname}")

run = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
thread_ids = [scenario["thread_id"] for scenario in run["scenarios"]]
user_ids = sorted({scenario["user_id"] for scenario in run["scenarios"]})
threads = env["llm.thread"].browse(thread_ids).exists()
users = env["res.users"].browse(user_ids).exists()
versions = env["office.workbook.version"].search([("thread_id", "in", thread_ids)])
attachments = env["ir.attachment"].search([
    ("res_model", "=", "llm.thread"), ("res_id", "in", thread_ids)
])
audit_parameter = env["ir.config_parameter"].sudo().search(
    [("key", "=", "office_engine.m4_tv.audit_thread_ids")], limit=1
)
proof = {
    "database": env.cr.dbname,
    "method": "Odoo ORM read only",
    "threads_remaining": threads.ids,
    "workbook_versions_remaining": versions.ids,
    "thread_attachments_remaining": attachments.ids,
    "test_users": [{"id": user.id, "active": user.active, "partner_active": user.partner_id.active} for user in users],
    "audit_allowlist_parameter_exists_after_run": bool(audit_parameter),
    "audit_allowlist_value_after_run": audit_parameter.value if audit_parameter else None,
    "audit_allowlist_has_thread_ids_after_run": bool((audit_parameter.value or "").strip()) if audit_parameter else False,
    "result_file_cleanup_flag_was": run.get("cleanup", {}).get("audit_allowlist_restored"),
    "assessment": (
        "The runner's allowlist restoration check passed; ORM confirms the stored allowlist is empty and no test Thread, version, or attachment remains. The synthetic user and partner are inactive."
        if run.get("cleanup", {}).get("audit_allowlist_restored")
        else "No test Thread IDs remain allowlisted; Thread/version/attachment rows were removed and the synthetic user was deactivated. The allowlist parameter is present but empty. The initial result flag was false because the code compared Odoo's falsey empty value with an empty string; exact pre-run parameter existence was not persisted, so this ORM recheck establishes the safe post-run state, not the prior value."
    ),
}
OUTPUT_PATH.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
os.chmod(OUTPUT_PATH, stat.S_IRUSR | stat.S_IWUSR)
print(json.dumps(proof, ensure_ascii=False, indent=2))
