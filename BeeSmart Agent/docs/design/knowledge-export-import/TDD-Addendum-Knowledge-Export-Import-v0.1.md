# BeeSmart Agent TDD Addendum — Knowledge Export & Import v0.1

| Field | Value |
|---|---|
| Status | Frozen v0.1; approved for implementation |
| Date | 2026-12-14 |
| Baseline | BeeSmart Agent TDD v1.0, frozen 2026-12-14 |
| Proposed CC | CC-BSA-KEI-01 |

## 1. Design Summary

Add administrator-only Export and Import actions to the existing Odoo Knowledge Catalog. Use Odoo list selection, transient wizards, private attachments, the existing `wd.agent.knowledge.document` and `wd.agent.knowledge.version` models, and the current draft/publish/history/restore lifecycle. Package handling uses Python standard-library ZIP/JSON/hash functions. It introduces no independent knowledge platform, importer engine, approval workflow, runtime component, or third-party package.

Knowledge movement remains independent of source-code deployment. The existing module `post_init_hook` continues to seed the fixed bundled assets on first installation.

## 2. Current Technical Baseline and Gaps

Current models and lifecycle are documented in SRS/TDD v1.0 §3.2/§4.4 and detailed in the source review report. The current `code` uniqueness, version body/hash, version association snapshots, explicit publish, and restore can be reused. The static importer remains dedicated to fixed module files: identical content is skipped, changed same-code content is reported as a conflict, and missing static records are immediately published. It must not be repurposed for administrator package uploads.

Current `action_publish` snapshots the document's Mapping relations, but current version rows do not preserve the rest of the Catalog metadata; `action_restore` changes the version pointer without restoring mutable Catalog metadata. The proposed implementation adds a metadata snapshot to the existing Version model, not a new persistent knowledge model. This is the smallest way to make package metadata and version rollback consistent.

## 3. Components and Data Contract

### 3.1 Odoo entry points

- Add an administrator-only list action for selected public Catalog rows and a Catalog-level Import action.
- Use a `TransientModel` wizard for upload, validation preview, execution results, and download. Binary attachments remain private and are related to the wizard; no public attachment URL is created.
- Apply `base.group_system` restrictions to menu/action/view and enforce `_check_knowledge_admin()` in every preview, export, import, and publish method. Do not rely only on hidden buttons.
- Use transient result rows for per-object status; no persistent import-job, deployment, synchronization, or approval model is introduced.

### 3.2 ZIP package v1

```json
{
  "format": "beesmart-agent-knowledge",
  "schema_version": 1,
  "exported_at": "ISO-8601 timestamp",
  "objects": [
    {
      "kind": "skill",
      "code": "skill.example",
      "name": "Example Skill",
      "description": "...",
      "source_version_no": 4,
      "content_sha256": "64 lowercase hex characters",
      "markdown_path": "objects/<stable-code-digest>.md",
      "active": true,
      "aliases": [],
      "model_hints": [],
      "mapping_codes": ["mapping.example"]
    }
  ]
}
```

The real schema uses only supported fields and the digest path is derived from the stable code, not a database ID. Mapping objects have an empty `mapping_codes` list. The package carries `source_version_no` and Catalog source provenance. Target-side `version_no` remains the sequence managed by that target document's existing version model.

Export reads the current published Version row. For a Skill, it traverses that version's snapshotted Mapping relations and includes each referenced public Mapping's current published version once. It fails with a clear report if a selected item or required relation has no exportable published version. It never includes drafts/history, Private Skills, shared-user data, Record IDs, or arbitrary ORM fields.

### 3.3 Published metadata snapshot

Add one JSON-text snapshot field to `wd.agent.knowledge.version` for version-related business metadata: `name`, `description` (`scope`), `aliases`, `model_hints`, and `active`. Preserve Markdown SHA-256 in the existing `content_sha256`; preserve source and transfer provenance in existing `source_refs_json`; preserve relationship records in existing version `mapping_ids`/`public_skill_ids` snapshots and stable codes in the metadata snapshot/package. Never store document ownership, shared-user lists, or permission configuration in the version snapshot. At publish, store a canonical snapshot. At restore, reapply the selected version's own metadata and its relationship to Mapping records. Restoring a Skill never changes the current published version of any referenced Mapping. Legacy versions with no metadata snapshot remain restorable without synthesizing old metadata; leave current document metadata as-is and rely on whatever relationship snapshot the legacy Version already has.

### 3.4 Import flow and state transitions

1. **Upload and Preview:** read the ZIP in memory; parse and validate format/schema; compute each Markdown SHA-256 from the exact UTF-8 body; validate member paths and reference types; resolve target objects by `code`; show new/update/skip/fail without writing knowledge documents or versions.
2. **Import as Draft:** process Mapping objects before Skills. Missing codes create public document records; changed semantic payloads create Draft versions; unchanged published payloads are skipped. For updates, current published pointers and published versions remain unchanged. The draft carries imported metadata, source version/provenance, and resolved relationship codes/links. Matching already staged package drafts are not duplicated. Conflicting pending drafts are reported for administrator resolution.
3. **Confirm Publish:** show staged drafts and dependency statuses. The administrator explicitly publishes selected eligible drafts through the existing `action_publish` path. Publish Mapping drafts before dependent Skill drafts. A failed Mapping prevents dependent Skill publication; unrelated items retain their individual status. Result details remain visible in the wizard.

Semantic equality is a canonical comparison of Markdown, business metadata, and ordered/deduplicated relation codes. Exclude source version number, export timestamp, and database IDs. If business payload differs, create a new draft version even when Markdown is unchanged. The target uses the existing local version numbering mechanism; the source version number remains traceability metadata only. Duplicate objects or codes inside one package, kind conflicts, unknown or private object kinds, missing files, hash mismatches, path traversal, absolute paths, symlink entries, duplicate ZIP member names, malformed manifest data, and unresolved/wrong-kind references are rejected and reported. These checks protect the file-import boundary and do not add Agent Runtime limits.

Each object's write/publish work uses the existing Odoo request transaction with a per-object savepoint so an item failure can be reported without erasing unrelated successful results. No operation commits independently of Odoo's request transaction.

## 4. Security and Privacy

- Only `base.group_system` administrators (or Odoo superuser context) may use export/import methods. Ordinary-user RPC attempts are denied by the same server-side guard.
- Export queryset is restricted to active/inactive `visibility=public` documents with `kind in (skill, mapping)`; Skill references are checked as public Mapping documents. Private objects are excluded by selection and revalidated before serialization.
- Import accepts only the package schema allowlist. It creates/updates public Mapping/Skill documents by code; it never writes owner, shared users, permissions, ACL/Record Rules, Agent Access, users, threads, or business models.
- Attachments are private, wizard-bound Odoo attachments. Downloads use Odoo's authenticated attachment route/access rules.
- ZIP content is never extracted to a filesystem path. Standard library parsing is used; archive names and entries are validated before reading content.

## 5. Transactions and Failure Reporting

Preview is read-only. Import Draft creates a target document/version only within the current Odoo transaction. Publish uses the current version lifecycle and its row lock. Per-object savepoints isolate validation or persistence failures; result rows show code, kind, requested action, target/local version, status, and safe actionable reason. A failing item does not change its prior current-published pointer. No external API, model call, migration, or remote connection is used.

## 6. Verification Design

- L1: unit tests for schema, UTF-8/hash, manifest/member binding, deterministic output, duplicate codes, ZIP safety, identity/equality, code resolution, version draft creation, publish, history, restore, and admin checks.
- L2: integration tests for new/updated/identical imports, per-item failures, Mapping-before-Skill publication, unchanged current pointers until confirmation, attachment access, and unchanged Private Skill/share/security state.
- Two-database local verification: export from an isolated source Odoo database, import into a distinct target database with independent database IDs, and verify code-resolved relations and content/version hashes.
- UI acceptance: administrator single/bulk export and download, upload/preview, draft result review, explicit publication, duplicate import, history restore; ordinary-user denial. No real model calls.

## 7. Product Document Integration

After implementation and evidence review, merge the approved clauses into the frozen main SRS/TDD as a versioned v1.0 addendum or revision, update the Deployment Guide, Knowledge Management User Guide, and product Release Acceptance Plan, and preserve previous approved revisions and source evidence. Do not mark unverified claims as implemented.
