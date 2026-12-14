# Cross-Database ORM Results — CC-BSA-KEI-01

## Environment

- Source database: `beesmart_kei_source_20261214b`
- Target database: `beesmart_kei_target_20261214a`
- Both are separate local validation databases. The 8070 production-equivalent user database was not used as a target.
- Shell used the Docker-local generated Odoo configuration and disposable `--data-dir=/tmp/kei-odoo-data`. No credentials are included.
- No model calls were made.

## Archived Artifacts

- [Source package v1](package-v1.zip)
- [Source package v2](package-v2.zip)
- [Source-only ID provenance](source-provenance.json) — record IDs are evidence only and are not in either ZIP manifest.
- [Source v1 export script](crossdb_source_v1.py)
- [Source v2 export script](crossdb_source_v2.py)
- [Target v1 import script](crossdb_target_v1.py)
- [Target v2 import and restore script](crossdb_target_v2_restore.py)

## Observed Results

### Source v1 export

```json
{
  "source_db": "beesmart_kei_source_20261214b",
  "source_ids": {"mapping_a": 110, "mapping_b": 111, "skill": 112},
  "objects_in_zip": ["mapping.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2.a", "skill.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2"],
  "manifest_has_record_ids": false
}
```

The Skill's Mapping dependency was included. The source package did not contain Mapping B because the Skill v1 reference pointed to Mapping A.

### Target v1 import, publish and duplicate import

```json
{
  "preview": {"mapping.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2.a": "new", "skill.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2": "new"},
  "source_ids": {"mapping_a": 110, "mapping_b": 111, "skill": 112},
  "target_ids": {"mapping_a": 14, "skill": 15},
  "published_version": 1,
  "references": ["mapping.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2.a"],
  "reimport": "all skipped; no version duplicated"
}
```

The different IDs demonstrate the package did not rely on the source database's Record IDs. The published Skill relationship resolved to Mapping A by its stable code.

### Source v2 and target version restore

Source v2 exported Mapping B plus the Skill. Target preview returned Mapping B `new` and Skill `update`. Import/publish assigned target-local Skill version 2 and Mapping B version 1. The target then independently published Mapping B version 2, restored Skill history version 1, and verified that Skill v1 again referenced Mapping A while Mapping B remained at its independent version 2.

```json
{
  "target_skill_local_version_after_v2_import": 2,
  "target_mapping_b_local_version_after_import": 1,
  "target_mapping_b_local_version_before_skill_restore": 2,
  "restored_skill_version": 1,
  "restored_skill_mapping_codes": ["mapping.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2.a"],
  "mapping_b_remained_at_version": 2,
  "source_skill_version_no_used_as_target_number": false
}
```

The unit test also imports a semantic change with source version `999` and confirms the target creates its local version 2. Thus source provenance, export time and database IDs do not affect semantic equality or target numbering.
