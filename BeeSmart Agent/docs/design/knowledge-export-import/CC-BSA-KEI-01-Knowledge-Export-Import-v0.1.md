# CC-BSA-KEI-01 — Knowledge Export & Import v0.1

| Field | Value |
|---|---|
| Status | **CLOSED** — approved 2026-12-14 |
| Product | BeeSmart Agent v1.0 — Knowledge Management |
| Date | 2026-12-14 |
| Environment | Two independent local Odoo databases; no production connection |
| Model calls | None |

## 1. Objective

Provide administrator-controlled, file-based promotion of Public Skills and Business Mappings between independent Odoo databases, using stable knowledge codes and the current Knowledge Catalog version lifecycle. Knowledge promotion must not depend on GitHub, module upgrade, or migration.

## 2. Scope

Included: single/bulk ZIP export; Skill-associated Mapping inclusion; manifest and Markdown; upload and preview; code-based match; create, skip, update draft, explicit publication; per-object result report; metadata/relation snapshot and version restore; admin-only controls; two-database local UI validation; documentation updates after implementation.

Excluded: Private Skills, sharing/ownership transfer, ACL/Record Rules or Agent permission changes, business data, automated synchronization, external services, production access, model calls, third-party dependencies, static `post_init_hook` redesign, new approval/workflow or Runtime components.

## 3. Required Behavior

1. Export only each selected object's current published version. Exporting a Public Skill automatically includes its referenced current published public Mappings; batch results deduplicate by code.
2. A ZIP contains UTF-8 Markdown and a versioned `manifest.json`, with codes and no database record IDs. The package retains name, description, source version number, Markdown hash, necessary metadata, and reference codes.
3. Upload/preview does not mutate Catalog state. Import matches by code; absent knowledge creates a public document and Draft; a kind collision or invalid reference is reported as failure.
4. Identical semantic payload is skipped. A differing payload creates a new Draft while the prior published version remains current. The administrator explicitly publishes selected eligible drafts through the existing Publish action.
5. Restore reactivates a prior imported version, including its versioned metadata and relationship snapshot. History remains intact.
6. Each operation shows per-object action and result: added, updated, skipped, failed, draft-created, or published. A failed dependency prevents publication of its dependent Skill, and unrelated items can still complete.
7. Export/import never changes Private Skill records, shares, business data, ACL/Rules, Agent Object Access, or Business API Access.
8. Only `base.group_system` administrators can use the UI and server methods.

## 4. Planned CC Work Items

| Work item | Deliverable |
|---|---|
| WI-01 Version lifecycle | Snapshot required Catalog metadata in existing Version records and restore it through existing version restoration; maintain backward compatibility for older versions. |
| WI-02 Export | Catalog action/wizard, current published version serialization, dependency closure, ZIP/manifest/hash, private attachment download. |
| WI-03 Import | Upload wizard, schema/ZIP validation, preview, stable-code resolution, Draft creation, per-item result details. |
| WI-04 Publication and access | Explicit administrator publish confirmation; per-object server guards; no permission-model change. |
| WI-05 Verification | Targeted L1/L2 tests, two independent local databases, full admin UI path and ordinary-user denial. |
| WI-06 Product docs | Update main SRS/TDD, Deployment Guide, Knowledge Management User Guide, Release Acceptance Plan; archive IHR/ATR/CC evidence. |

## 5. Acceptance Matrix

| ID | Acceptance condition | Evidence |
|---|---|---|
| A-01 | Export one Mapping, one Skill, and a mixed batch; Skill's associated Mapping is included once. | UI capture and ZIP inspection |
| A-02 | Export uses only current published versions and retains code, name, description, source version, SHA-256, metadata, and refs. | Manifest/body/hash comparison |
| A-03 | Import a new package into a distinct local target database and publish through the administrator confirmation action. | Target Catalog and publish audit |
| A-04 | Import changed content/metadata/ref creates a new draft, preserves previous History, and leaves current version unchanged until publication. | Before/after version state and pointer evidence |
| A-05 | Reimporting an identical published package skips it without duplicating a version; reimporting an already staged identical package does not duplicate the draft. | Status report and version counts |
| A-06 | Cross-database Skill-Mapping relations are restored by code with no Record-ID dependency. | Source/target manifest and relation codes |
| A-07 | Restore an older imported version and verify its Markdown, metadata snapshot, and references become current. | Version UI and current snapshot comparison |
| A-08 | Invalid archives, manifests, hashes, duplicate codes, unsafe paths, and missing/wrong-kind refs are reported and do not corrupt or publish invalid knowledge. | Invalid package cases and Catalog state |
| A-09 | Private Skills, owner/shared-user relations, ACL/Rules and Agent permission records are unchanged by before/after comparison. | Protected-state snapshot |
| A-10 | System administrator completes export/download/upload/preview/import/publish; ordinary user cannot see or invoke the feature. | Browser evidence and denied server-method test |
| A-11 | Existing static bootstrap remains available and its current behavior is unchanged. | Existing test evidence reused; code review |

## 6. Test Layers and Evidence

- **L1:** archive/schema/hash validation, deterministic serialization, code matching, semantic equality, draft/version lifecycle, rollback metadata, server authorization, and invalid-package cases.
- **L2:** ORM integration for dependency order, per-object failures, no current-pointer change before publication, and protected-state invariance.
- **Integrated UI acceptance:** source and target are separate local Odoo databases with independent IDs. Complete the administrator flow using the browser. Verify ordinary-user access denial. No model call.

Evidence includes test command/output, source and target database profile identifiers (not package fields), ZIP/manifest samples without sensitive data, before/after version states, UI screenshots, result summaries, IHR, ATR, and final CC acceptance report.

## 7. Dependencies and Constraints

- Reuse `wd.agent.knowledge.document`, `wd.agent.knowledge.version`, existing source refs and version relationships, Catalog actions, `base.group_system`, Odoo transient wizard and attachment patterns.
- Use Python standard library only; do not extract user archives to disk.
- Preserve immutable published/history versions and existing transaction/row-lock semantics.
- Keep import/export independent of first-install bootstrap. Do not modify Product Security or Runtime components.
- Frozen contracts: source version is provenance only; target uses existing local numbering; equality includes Markdown/business metadata/references but excludes source version, export time, and IDs; snapshots exclude ownership/shares/permissions; Skill restore does not roll back Mapping versions; legacy metadata remains absent rather than fabricated.

## 8. Exit Conditions

All acceptance conditions have evidence or an explicitly reported failure/limitation; updated product docs state only verified behavior; historic failures remain visible; and the user receives the final CC report for closure approval. This frozen CC authorizes implementation within the scope above.

## 9. Closure Record

The user approved closure on 2026-12-14 after reviewing the final acceptance report. A-01 through A-11 are complete for the frozen CC scope. Security, Technical Delivery, and Knowledge Acceptance are PASS; Business Acceptance is not applicable because no business model task or real model call was part of this CC.

Source single-item and batch ZIPs were downloaded through the Knowledge Catalog UI and inspected. The user completed target upload, validation, import as Draft, and publication; the persisted published target record was verified. Historical Skill restore was performed through the UI. An ordinary user did not see the Knowledge Package-specific Export/Import actions. Standard Odoo `Import records` and `Export All` remain visible and are explicitly distinguished in the execution report.

The historical full module-suite result of 4 Fail / 18 Error of 135 tests, test-counter discrepancies, setup failures, and other execution records remain unchanged and are carried into BeeSmart Agent v1.0 product comprehensive acceptance. No additional tests, model calls, production deployment, or release tag were performed for closure.
