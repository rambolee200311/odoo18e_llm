import base64
import json
import zipfile
from pathlib import Path


out_dir = Path("/tmp/kei-crossdb")
provenance = json.loads((out_dir / "provenance.json").read_text(encoding="utf-8"))
admin = env.ref("base.user_admin")
Document = env["wd.agent.knowledge.document"].with_user(admin)
Wizard = env["wd.agent.knowledge.transfer.wizard"].with_user(admin)
Version = env["wd.agent.knowledge.version"].with_user(admin)
skill = Document.search([("code", "=", provenance["codes"]["skill"])], limit=1)
mapping_b = Document.search([("code", "=", provenance["codes"]["mapping_b"])], limit=1)
skill.write({
    "name": "KEI Cross Skill v2",
    "scope": "Cross-database v2",
    "mapping_ids": [(6, 0, mapping_b.ids)],
})
action = skill.action_create_draft()
version = Version.browse(action["res_id"])
version.write({"markdown_body": "# Cross Skill v2\n", "change_summary": "CC-BSA-KEI-01 cross-database version 2"})
version.action_publish()
export_action = Wizard.action_open_export(skill.ids)
wizard = Wizard.browse(export_action["res_id"])
zip_bytes = base64.b64decode(wizard.download_file)
with zipfile.ZipFile(__import__("io").BytesIO(zip_bytes)) as archive:
    manifest = json.loads(archive.read("manifest.json"))
    object_codes = {item["code"] for item in manifest["objects"]}
    assert object_codes == {provenance["codes"]["mapping_b"], provenance["codes"]["skill"]}
(out_dir / "package-v2.zip").write_bytes(zip_bytes)
env.cr.commit()
print(json.dumps({"source_db": env.cr.dbname, "skill_source_version": version.version_no, "objects_in_zip": sorted(object_codes)}, sort_keys=True))
