import base64
import json
import uuid
import zipfile

from pathlib import Path


admin = env.ref("base.user_admin")
Document = env["wd.agent.knowledge.document"].with_user(admin)
Wizard = env["wd.agent.knowledge.transfer.wizard"].with_user(admin)
Version = env["wd.agent.knowledge.version"].with_user(admin)
token = uuid.uuid4().hex
codes = {
    "mapping_a": f"mapping.kei.cross.{token}.a",
    "mapping_b": f"mapping.kei.cross.{token}.b",
    "skill": f"skill.kei.cross.{token}",
}


def publish(document, body):
    action = document.action_create_draft()
    version = Version.browse(action["res_id"])
    version.write({"markdown_body": body, "change_summary": "CC-BSA-KEI-01 cross-database validation"})
    version.action_publish()
    return version


mapping_a = Document.create({"code": codes["mapping_a"], "name": "KEI Cross Mapping A", "kind": "mapping"})
mapping_b = Document.create({"code": codes["mapping_b"], "name": "KEI Cross Mapping B", "kind": "mapping"})
version_a = publish(mapping_a, "# Mapping A v1\n")
version_b = publish(mapping_b, "# Mapping B v1\n")
skill = Document.create({
    "code": codes["skill"],
    "name": "KEI Cross Skill v1",
    "kind": "skill",
    "scope": "Cross-database v1",
    "mapping_ids": [(6, 0, mapping_a.ids)],
})
skill_version = publish(skill, "# Cross Skill v1\n")
action = Wizard.action_open_export(skill.ids)
wizard = Wizard.browse(action["res_id"])
zip_bytes = base64.b64decode(wizard.download_file)
with zipfile.ZipFile(__import__("io").BytesIO(zip_bytes)) as archive:
    manifest = json.loads(archive.read("manifest.json"))
    object_codes = {item["code"] for item in manifest["objects"]}
    assert object_codes == {codes["mapping_a"], codes["skill"]}
    assert all("id" not in item for item in manifest["objects"])
    assert not any(key in ("id", "database_id", "record_id") for key in manifest)

out_dir = Path("/tmp/kei-crossdb")
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "package-v1.zip").write_bytes(zip_bytes)
(out_dir / "provenance.json").write_text(json.dumps({
    "source_db": env.cr.dbname,
    "codes": codes,
    "source_ids": {"mapping_a": mapping_a.id, "mapping_b": mapping_b.id, "skill": skill.id},
    "source_versions": {"mapping_a": version_a.version_no, "mapping_b": version_b.version_no, "skill": skill_version.version_no},
}, sort_keys=True), encoding="utf-8")
env.cr.commit()
print(json.dumps({"source_db": env.cr.dbname, "codes": codes, "source_ids": {"mapping_a": mapping_a.id, "mapping_b": mapping_b.id, "skill": skill.id}, "objects_in_zip": sorted(object_codes), "manifest_has_record_ids": False}, sort_keys=True))
