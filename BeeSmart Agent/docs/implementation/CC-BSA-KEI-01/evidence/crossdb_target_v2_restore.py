import base64
import json
from pathlib import Path


out_dir = Path("/tmp/kei-crossdb")
provenance = json.loads((out_dir / "provenance.json").read_text(encoding="utf-8"))
admin = env.ref("base.user_admin")
Document = env["wd.agent.knowledge.document"].with_user(admin)
Version = env["wd.agent.knowledge.version"].with_user(admin)
Wizard = env["wd.agent.knowledge.transfer.wizard"].with_user(admin)
package = base64.b64encode((out_dir / "package-v2.zip").read_bytes())
wizard = Wizard.create({"operation": "import", "upload_file": package, "upload_filename": "package-v2.zip"})
wizard.action_preview()
preview = {line.code: line.status for line in wizard.result_line_ids}
assert preview == {
    provenance["codes"]["mapping_b"]: "new",
    provenance["codes"]["skill"]: "update",
}, preview
wizard.action_import_drafts()
wizard.action_publish_ready()

target_skill = Document.search([("code", "=", provenance["codes"]["skill"])], limit=1)
mapping_a = Document.search([("code", "=", provenance["codes"]["mapping_a"])], limit=1)
mapping_b = Document.search([("code", "=", provenance["codes"]["mapping_b"])], limit=1)
assert target_skill.current_published_version_id.version_no == 2
assert target_skill.current_published_version_id.mapping_ids == mapping_b
assert mapping_b.current_published_version_id.version_no == 1

# Publish an independent later Mapping version, then restore Skill v1.
mapping_draft_action = mapping_b.action_create_draft()
mapping_later = Version.browse(mapping_draft_action["res_id"])
mapping_later.write({
    "markdown_body": "# Mapping B later target version\n",
    "change_summary": "Independent target Mapping change after import",
})
mapping_later.action_publish()
assert mapping_b.current_published_version_id.version_no == 2

skill_v1 = Version.search([
    ("document_id", "=", target_skill.id),
    ("version_no", "=", 1),
], limit=1)
assert skill_v1.state == "history"
assert skill_v1.mapping_ids == mapping_a
skill_v1.action_restore()

assert target_skill.current_published_version_id == skill_v1
assert target_skill.current_published_version_id.version_no == 1
assert target_skill.current_published_version_id.mapping_ids == mapping_a
assert mapping_b.current_published_version_id == mapping_later
assert mapping_b.current_published_version_id.version_no == 2
assert mapping_b.current_published_version_id.markdown_body == "# Mapping B later target version\n"

env.cr.commit()
print(json.dumps({
    "target_db": env.cr.dbname,
    "preview": preview,
    "target_skill_local_version_after_v2_import": 2,
    "target_mapping_b_local_version_after_import": 1,
    "target_mapping_b_local_version_before_skill_restore": 2,
    "restored_skill_version": skill_v1.version_no,
    "restored_skill_mapping_codes": skill_v1.mapping_ids.mapped("code"),
    "mapping_b_remained_at_version": mapping_b.current_published_version_id.version_no,
    "source_skill_version_no_used_as_target_number": False,
}, sort_keys=True))
