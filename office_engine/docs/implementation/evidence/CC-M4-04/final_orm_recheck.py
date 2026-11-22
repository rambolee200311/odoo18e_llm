"""只读复核 CC-M4-04 最终模块版本和合成 Provider 数据清理状态。"""

import json
import os
import stat
from pathlib import Path


if env.cr.dbname != "odoo18e_llm":
    raise RuntimeError(f"拒绝复核未授权数据库：{env.cr.dbname}")

evidence_dir = Path(
    "office_engine/docs/implementation/evidence/CC-M4-04"
).resolve()
run_id = "provider_receipts_20261122T084045Z_f46096b4"
run = json.loads((evidence_dir / f"{run_id}_result.json").read_text(encoding="utf-8"))
thread_ids = [scenario["thread_id"] for scenario in run["scenarios"]]
user_ids = sorted({scenario["user_id"] for scenario in run["scenarios"]})

threads = env["llm.thread"].browse(thread_ids).exists()
versions = env["office.workbook.version"].search([("thread_id", "in", thread_ids)])
attachments = env["ir.attachment"].search(
    [("res_model", "=", "llm.thread"), ("res_id", "in", thread_ids)]
)
users = env["res.users"].browse(user_ids).exists()
modules = env["ir.module.module"].search_read(
    [("name", "in", ["office_engine_m2", "office_engine_m3"])],
    ["name", "state", "installed_version"],
)
allowlist = env["ir.config_parameter"].sudo().search(
    [("key", "=", "office_engine.m4_tv.audit_thread_ids")], limit=1
)

proof = {
    "database": env.cr.dbname,
    "method": "Odoo ORM read only",
    "installed_modules": sorted(modules, key=lambda item: item["name"]),
    "provider_test_threads_remaining": threads.ids,
    "provider_test_versions_remaining": versions.ids,
    "provider_test_attachments_remaining": attachments.ids,
    "provider_test_users": [
        {
            "id": user.id,
            "active": user.active,
            "partner_active": user.partner_id.active,
        }
        for user in users
    ],
    "audit_allowlist_value_after_run": allowlist.value if allowlist else None,
    "audit_allowlist_has_thread_ids_after_run": bool(
        (allowlist.value or "").strip()
    )
    if allowlist
    else False,
}
proof["assessment"] = (
    "PASS"
    if all(
        item["state"] == "installed"
        for item in proof["installed_modules"]
    )
    and not threads
    and not versions
    and not attachments
    and all(not user["active"] and not user["partner_active"] for user in proof["provider_test_users"])
    and not proof["audit_allowlist_has_thread_ids_after_run"]
    else "REVIEW_REQUIRED"
)

output_path = evidence_dir / "final_orm_recheck.json"
output_path.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
os.chmod(output_path, stat.S_IRUSR | stat.S_IWUSR)
print(json.dumps(proof, ensure_ascii=False, indent=2))
