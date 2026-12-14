# BeeSmart Agent Knowledge Export & Import — Implementation Plan v0.1

| Field | Value |
|---|---|
| Status | Frozen v0.1; implementation authorized |
| Date | 2026-12-14 |
| Proposed CC | CC-BSA-KEI-01 |
| Target environment | Local Docker Odoo; two isolated local databases |

## 1. Objective

Implement Public Skill and Business Mapping package transfer inside Knowledge Catalog, reusing existing document/version/publish/restore behavior. Keep knowledge releases independent of source-code releases. Preserve the existing first-install static `post_init_hook` unchanged.

## 2. Work Sequence

### Phase A — Confirm design and package contract

1. Use the approved metadata snapshot, source/local version-number, idempotency, Mapping restore, and legacy-version contracts in the SRS/TDD addenda.
2. Freeze the manifest v1 field allowlist and status vocabulary before coding.

### Phase B — Existing version lifecycle support

1. Add metadata snapshot storage to the existing Knowledge Version model.
2. Snapshot metadata and relation references when publishing.
3. Ensure Restore reapplies the selected version's metadata and existing relationship snapshot while preserving legacy versions without a metadata snapshot.
4. Keep published/history records immutable and preserve the existing publish lock/transaction semantics.

### Phase C — Export

1. Add Catalog list selection action and an administrator wizard.
2. Read current published versions only and serialize document metadata, body hash, source version, and relationship codes.
3. Include direct Mapping dependencies for selected Skills; deduplicate by code.
4. Build the ZIP in memory with standard-library APIs and return it as a private wizard-bound attachment.
5. Report missing current versions/references without emitting an incomplete archive.

### Phase D — Import, preview, and publication

1. Add authenticated upload and read-only preview.
2. Validate schema, paths, duplicate entries/codes, UTF-8 text, hashes, kinds, metadata field types, and relationship codes before any write.
3. Resolve objects by unique `code`, reject kind collisions, and calculate create/update/skip/fail actions.
4. Create documents and Draft versions only after explicit Import-as-Draft action; retain currently published pointers.
5. Make repeat imports idempotent against both current published payloads and equivalent staged package drafts.
6. Add explicit Publish Selected action using existing version publication, processing mappings before skills. Report every object outcome and dependency failure.
7. Enforce `base.group_system` in UI and server methods; do not change the existing permission model.

### Phase E — Verification and documentation

1. Add targeted L1/L2 tests for archive validation, idempotence, access denial, version snapshots, publish, restore, and failure isolation.
2. Use two separate local Odoo databases with independent Record IDs for end-to-end package transfer.
3. Complete administrator and ordinary-user UI acceptance for the full export/download/upload/preview/import/publish path.
4. Record source/target database identifiers as local test evidence only; do not include them in package contents.
5. Update the main product SRS/TDD, Deployment Guide, Knowledge Management User Guide, and Release Acceptance Plan after implementation results are known. Submit IHR, ATR, evidence, and final CC report; preserve any failures and unverified results.

## 3. Verification Matrix

| Area | Planned check | Evidence |
|---|---|---|
| Export selection | One Mapping, one Skill, mixed batch, overlapping Skill Mapping closure | UI screenshots; ZIP entries; manifest and hashes |
| New package | Import previously unknown public codes into a clean target DB; stage then publish | Target Catalog versions; status report; code references |
| Update/history | Change Markdown or versioned metadata/refs; confirm prior current pointer stays active until Publish; publish then restore older version | Version list/state; hashes; metadata and reference snapshots before/after Restore |
| Idempotence | Import same package after publish and while equivalent package draft is staged | `skipped` statuses; no duplicate versions |
| Cross-database refs | Source and target have independent database IDs; relations map by code | Manifest lacks IDs; target Version relation codes equal source package codes |
| Invalid package | Invalid ZIP, unsupported schema, missing Markdown, hash mismatch, duplicate code/member, path traversal, wrong-kind/missing ref | Per-item failures; no corrupted/published records |
| Isolation | Snapshot Private Skills, owners/shares, ACL/Rules, Object/API grants before/after | Equal protected-state snapshots |
| Authorization | Admin path succeeds; ordinary internal user cannot see action or invoke methods | UI and model-method access evidence |
| Bootstrap compatibility | Reuse existing post-init test evidence; no behavior change in static importer | Existing test reference plus changed-file review |

No model task, production service, migration script, module upgrade to a shared database, or new third-party package is part of this plan.

## 4. Delivery and Exit Conditions

CC-BSA-KEI-01 is complete when required L1/L2 tests and the two-database administrator UI flow pass, evidence is archived, the existing knowledge/security behavior remains unchanged, updated product documents accurately reflect observed results, and the implementation report records any failures or exclusions. User approval is required to close the CC.

## 5. Frozen Contract Notes

- Source version number is traceability only; target uses existing local version numbering.
- Idempotency compares Markdown, business metadata, and references, excluding source version number, export time, and database IDs.
- Version snapshots include only knowledge-version metadata and references; they exclude ownership, sharing, and permissions.
- Restoring a Skill version does not change a referenced Mapping's current published version.
- Legacy versions without metadata snapshots retain backward-compatible behavior; no historical values are invented.

## 6. Dependencies and Risks

- Metadata currently lives on Knowledge Document rather than immutable versions. Snapshot and Restore behavior must be implemented within the existing Version model before full package rollback can pass.
- The source `version_no` is provenance only; the target uses its existing sequence mechanism.
- ZIP parsing is new product code but uses only the Python standard library; no extraction-to-disk is needed.
- Existing Odoo admin ACL/rules are not changed. New wizard models need narrowly scoped ACL rows for `base.group_system` and explicit method guards.
- Local database/filestore profiles must be isolated so the two environments do not share Catalog IDs or state.
