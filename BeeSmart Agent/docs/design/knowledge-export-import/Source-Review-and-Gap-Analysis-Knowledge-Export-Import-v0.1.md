# BeeSmart Agent Knowledge Export & Import — Source Review and Gap Analysis v0.1

| Field | Value |
|---|---|
| Status | Frozen for implementation after user approval |
| Date | 2026-12-14 |
| Product baseline | BeeSmart Agent v1.0 SRS/TDD, frozen 2026-12-14 |
| Proposed CC | CC-BSA-KEI-01 |
| Scope | Public Skill and Business Mapping package exchange between independent Odoo databases |

## 1. Summary

Knowledge Catalog already provides stable knowledge codes, published Markdown versions, immutable version history, publish/restore actions, Public Skill-to-Mapping associations, administrator catalog UI, and a first-install static importer. It does not provide archive export/import, cross-database object resolution, import preview/result reporting, or import-driven draft publication. The existing static importer is intentionally limited to the fixed Markdown assets shipped with `wd_agent`; it is not suitable as the production knowledge package importer.

The smallest fit is to add Odoo-native administrator actions and transient wizards around the existing Catalog and version lifecycle. Use Python standard-library ZIP/JSON/hash functions, map relationships by stable codes, and keep package publication separate from module deployment. Preserve the current `post_init_hook` and static asset importer unchanged.

## 2. Source Review

### 2.1 Examined implementation and evidence

| Area | Current source | Observed behavior |
|---|---|---|
| Knowledge documents | `wd_agent/models/knowledge_catalog.py`, `WdAgentKnowledgeDocument` | `code` is globally SQL-unique; `kind` is `mapping` or `skill`; `visibility` is `public` or `private`. Document metadata includes `name`, `scope` (the Catalog Description), `aliases`, `model_hints`, `active`, `mapping_ids`, and `source_path`. |
| Published versions | Same file, `WdAgentKnowledgeVersion` | Stores `version_no`, state, Markdown, SHA-256, source references, change summary, provenance, and publish/activation audit fields. Published/history bodies are immutable. Current code hashes the Markdown body as UTF-8. |
| Relationship history | Version model and `action_publish` | Publish snapshots `document.mapping_ids` and `document.public_skill_ids` into version relations. Skill-to-Mapping references therefore have version-specific record links in the target database; an export package must convert these to stable codes. |
| Lifecycle | `action_create_draft`, `action_publish`, `action_restore` | Draft creation copies current Markdown/source refs; publish advances the pointer and retains the previous version as History; restore makes a History version current. Restore currently changes the current pointer and version state but does not restore mutable document metadata or `document.mapping_ids`. Runtime consumes version snapshots. |
| Static knowledge import | `_static_knowledge_specs`, `_migrate_static_knowledge`, `hooks.py`, `__manifest__.py` | First installation invokes the existing importer through `post_init_hook`; it imports the fixed shipped Mapping/Skill files. Exact current body/hash is skipped, missing documents are created and published, and same-code differences are reported as conflicts and left unchanged. Related mappings are wired using in-database records. |
| Catalog UI and access | `views/knowledge_catalog_views.xml`, `security/ir.model.access.csv`, `security/wd_agent_rules.xml` | Catalog menu/action is restricted to `base.group_system`. Ordinary internal users can maintain only owned Private Skills under existing model checks/rules. Existing version Publish and Restore controls are explicit. |
| Import/export primitives | `wd_agent` source search | No Knowledge ZIP package importer/exporter or corresponding UI exists. Existing attachment/Binary use elsewhere demonstrates Odoo attachment storage patterns. No production knowledge ZIP dependency exists. |
| Tests | `tests/test_knowledge_catalog.py` | Covers code uniqueness, version immutability, publish/restore, static importer idempotence/conflicts, runtime use of published version, and Catalog access/view registration. No cross-database package round-trip tests exist. |

### 2.2 Gaps against the requested product behavior

1. There is no single/bulk export action, downloadable ZIP, `manifest.json`, or stable-code reference representation.
2. There is no upload/parse/preview/import path, cross-database mapping by code, or per-object result report.
3. Static migration does not create a new version for changed package content; it reports a conflict. It publishes new static records immediately and has no administrator import confirmation step.
4. The existing document model keeps description/aliases/model hints and current associations outside immutable version content. The version retains Markdown/hash and relationship snapshots, but not a historical snapshot of all catalog metadata. Restore does not roll metadata back. This must be addressed or explicitly limited to meet metadata preservation and rollback expectations.
5. The Catalog already has the required administrator boundary for its menu, but new wizard methods must also enforce `base.group_system` at the server/model method level; UI visibility alone is not an authorization boundary.
6. Existing version numbers are local to a Catalog record. A database transfer must preserve the source version number as package provenance without assuming that target-side local sequence numbers match it.

### 2.3 Existing assets to reuse

- `wd.agent.knowledge.document` and `wd.agent.knowledge.version`, including stable codes, current published pointer, SHA-256, immutable versions, source provenance, relationship snapshots, publish and restore.
- Odoo `base.group_system`, the existing Knowledge Catalog list/form actions, `TransientModel`, Binary/attachment patterns, and Odoo ORM transactions.
- Python standard library `zipfile`, `json`, `hashlib`, `io`, and `base64`; no third-party package is indicated.
- Existing static importer and `post_init_hook` solely for first-install static knowledge bootstrap. It remains separate from routine knowledge package release.

## 3. Architecture Review Against Governance

| Reference | Result | Application to this proposal |
|---|---|---|
| ERP Agent Architecture Design Philosophy v1.2 | Conforms | Mapping and Skill remain reusable business knowledge in the Catalog; knowledge packaging does not add task-specific execution behavior. |
| ERP Agent Construction and Validation Guide v1.1 | Conforms | Separate L1/L2 implementation checks from the final two-database UI acceptance; keep source, package, UI, and evidence traceable. |
| ERP Agent Negative Architecture Principles v1.3, NP-05 | Conforms | No rules are moved into Runtime prompt or code. |
| NP-07 | Conforms | Uses native Odoo Catalog, list actions and transient wizards; no knowledge platform, knowledge graph, or approval workflow. The explicit Publish button is the existing version action, not a new workflow. |
| NP-24 | Conforms | Reuses existing version/publish/restore and security evidence; adds tests only for changed package paths and cross-database behavior. |
| NP-27 | Conforms | This document review is not made into a product gate or approval application. |
| NP-33 | Conforms | Prefer native Odoo ORM, attachment, and UI capabilities; only add narrowly missing package operations. |
| ERP Agent Security Policy v1.4 | Conforms | Package operations are admin-only and touch public knowledge only. No private Skill, sharing, business data, or permission changes are imported/exported. |

## 4. Frozen Resolution

The frozen SRS/TDD addenda define a knowledge package as an archive of the current published public knowledge payload. Code is the cross-database identity; record IDs never appear in the manifest. A Skill package includes its current published Mapping references. New/changed content is staged through existing Draft/Version behavior and becomes active only after explicit administrator publication.

The following implementation contracts are frozen:

1. **Version snapshot:** the existing Version record stores only knowledge-version metadata and references. It excludes ownership, sharing, and permission configuration. Restoring a Skill version restores that Skill's metadata and its Mapping references without changing a referenced Mapping's current published version. Legacy versions without metadata snapshots remain compatible; no historical values are fabricated.
2. **Equality and numbering:** idempotency compares Markdown, business metadata, and reference relations. It excludes source version number, export timestamp, and database IDs. The target uses existing local version numbering; source version number is provenance only.

## 5. Scope Boundary

Included: Public Skill and Business Mapping export/import, ZIP schema, stable-code links, Catalog metadata/version lifecycle, administrator authorization, and local two-database validation.

Excluded: Private Skills, owners/shares, ACL/Record Rules/Agent permissions, business records, runtime/model behavior, Git/program deployment, automatic synchronization, approval workflow, migration of prior source code, or changes to first-install static bootstrap.

## 6. Traceability

| Requirement area | SRS addendum | TDD addendum | CC-BSA-KEI-01 evidence |
|---|---|---|---|
| Public-only single/bulk ZIP export | SRS §4 | TDD §4 | Single/bulk export and manifest inspection |
| Skill Mapping inclusion and code-only linking | SRS §4 | TDD §§3–4 | Cross-database package round trip |
| New/update/skip/history/idempotence | SRS §§4–5 | TDD §§4–6 | New, changed, repeated import and history checks |
| Explicit admin publication and security | SRS §§3–5 | TDD §§3–6 | Admin/ordinary user UI and server-method checks |
| Restore and metadata preservation | SRS §§4–5 | TDD §§3–6 | Restore previous imported version and verify current payload |
| Private/share/security isolation | SRS §5 | TDD §§2, 5 | Before/after protected-state comparison |
| Post-init static bootstrap retained | SRS §6 | TDD §2 | Existing test evidence reused; no bootstrap behavior change |
