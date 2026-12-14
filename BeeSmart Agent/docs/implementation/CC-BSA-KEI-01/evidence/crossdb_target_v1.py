import base64
import json
from pathlib import Path


out_dir = Path("/tmp/kei-crossdb")
provenance = json.loads((out_dir / "provenance.json").read_text(encoding="utf-8"))
admin = env.ref("base.user_admin")
Document = env["wd.agent.knowledge.document"].with_user(admin)
Wizard = env["wd.agent.knowledge.transfer.wizard"].with_user(admin)

# Shift target IDs so the imported objects cannot accidentally rely on source IDs.
for suffix in ("one", "two"):
    Document.create({
        "code": f"mapping.kei.target.offset.{suffix}.{provenance['codes']['skill'].split('.')[-1]}",
        "name": f"Target ID Offset {suffix}",
        "kind": "mapping",
    })

package = base64.b64encode((out_dir / "package-v1.zip").read_bytes())
wizard = Wizard.create({"operation": "import", "upload_file": package, "upload_filename": "package-v1.zip"})
wizard.action_preview()
preview = {line.code: line.status for line in wizard.result_line_ids}
assert set(preview.values()) == {"new"}, preview
wizard.action_import_drafts()
wizard.action_publish_ready()
target_skill = Document.search([("code", "=", provenance["codes"]["skill"])], limit=1)
target_mapping = Document.search([("code", "=", provenance["codes"]["mapping_a"])], limit=1)
assert target_skill and target_mapping
assert target_skill.current_published_version_id.mapping_ids == target_mapping
target_ids = {"mapping_a": target_mapping.id, "skill": target_skill.id}
assert target_ids["mapping_a"] != provenance["source_ids"]["mapping_a"]
assert target_ids["skill"] != provenance["source_ids"]["skill"]
assert target_skill.current_published_version_id.version_no == 1

duplicate = Wizard.create({"operation": "import", "upload_file": package, "upload_filename": "package-v1.zip"})
duplicate.action_preview()
assert all(line.status == "skip" for line in duplicate.result_line_ids)
before_count = target_skill.version_ids.search_count([("document_id", "=", target_skill.id)])
duplicate.action_import_drafts()
assert target_skill.version_ids.search_count([("document_id", "=", target_skill.id)]) == before_count

env.cr.commit()
print(json.dumps({
    "target_db": env.cr.dbname,
    "source_ids": provenance["source_ids"],
    "target_ids": target_ids,
    "preview": preview,
    "published_version": target_skill.current_published_version_id.version_no,
    "references": target_skill.current_published_version_id.mapping_ids.mapped("code"),
    "reimport": "all skipped; no version duplicated",
}, sort_keys=True))
