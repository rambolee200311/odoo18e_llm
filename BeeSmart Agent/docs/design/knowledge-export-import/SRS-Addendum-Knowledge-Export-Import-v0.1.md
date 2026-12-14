# BeeSmart Agent SRS Addendum — Knowledge Export & Import v0.1

| Field | Value |
|---|---|
| Status | Frozen v0.1; approved for implementation |
| Date | 2026-12-14 |
| Baseline | BeeSmart Agent SRS v1.0, frozen 2026-12-14 |
| Capability | Knowledge Management |
| Proposed CC | CC-BSA-KEI-01 |

## 1. Purpose and Product Decision

Public Skills and Business Mappings are authored and validated in a development Odoo environment, then moved to a separate environment through a file package. Knowledge publishing is independent of program publishing: moving a package does not require GitHub, an Odoo module upgrade, or a migration. This feature is part of BeeSmart Agent v1.0 Knowledge Management.

The current static `post_init_hook` remains the first-install bootstrap for bundled knowledge. It is not the routine development-to-production knowledge release mechanism and is not replaced by this feature.

## 2. Users and Authorization

| Role | Allowed behavior |
|---|---|
| Odoo system administrator (`base.group_system`) | Export and import public knowledge; review import preview/results; explicitly publish imported drafts. |
| Ordinary internal user | No access to Export/Import actions or wizard methods. Existing Public/Private Skill viewing and Private Skill ownership/sharing rules remain unchanged. |

The authorization check applies in the UI and every server-side entry point. This feature does not create a new security group and does not modify Odoo ACLs, Record Rules, Agent Object Access, or Business API Access.

## 3. Functional Requirements

| ID | Requirement |
|---|---|
| FR-KEI-01 | From Knowledge Catalog, an administrator can export one or multiple Public Skills and/or Business Mappings. |
| FR-KEI-02 | Export contains the current published version only. Drafts and historical versions are not silently substituted. If a selected object or required linked Mapping has no current published version, export reports the object and does not produce an incomplete package. |
| FR-KEI-03 | Exporting a Public Skill includes the Mapping documents referenced by that Skill's current published version. Batch selections are de-duplicated by stable code. |
| FR-KEI-04 | Export produces a ZIP with UTF-8 Markdown content files and `manifest.json`. The manifest preserves schema version, kind, unique code, name, description, source version number, content SHA-256, necessary Catalog metadata, and relationship codes. It contains no database Record IDs. |
| FR-KEI-05 | An administrator can upload a package and inspect a preview before applying it. The preview identifies each object's action (new, update, identical/skip, or failure) and any unresolved references or validation errors. Preview does not change knowledge records. |
| FR-KEI-06 | Import matches by globally unique knowledge code. A missing code creates a new public document and Draft version. A code that exists with a different kind is a failure; import does not repurpose it. |
| FR-KEI-07 | Exact semantic matches are skipped. A changed published payload creates a new Draft version while leaving the current published version active until an administrator explicitly publishes the draft. |
| FR-KEI-08 | Idempotency compares Markdown, business metadata, and reference relations. It excludes source version number, export timestamp, and database IDs. The target database assigns its local version number through the existing mechanism; the source version number is retained only for traceability. |
| FR-KEI-09 | Import restores references by code. A Skill reference resolves only to a public Business Mapping represented in the package or an existing matching public Catalog record. Missing, duplicate, wrong-kind, or invalid references are reported; they are never converted into Record-ID guesses. |
| FR-KEI-10 | The administrator sees per-object import and publication outcomes: added, updated, skipped, failed, draft created, and published, with a concise actionable reason for failures. |
| FR-KEI-11 | The administrator explicitly confirms publication through the existing Publish lifecycle. Uploading or previewing a package never publishes content. The existing version history and Restore action remain available. |
| FR-KEI-12 | Export/import operates only on `visibility=public` Mapping and Skill documents. It does not read or alter Private Skills, owners, shared users, user records, business data, permissions, threads, or runtime configuration. |
| FR-KEI-13 | Import failures are isolated and visible per object. A failed Mapping prevents a Skill that depends on it from being published; unrelated valid objects can still be reported and processed. |
| FR-KEI-14 | The existing first-install `post_init_hook` and static asset importer remain in place and retain their existing semantics. |

## 4. Package Content Contract

Package schema v1 contains one root `manifest.json` and one Markdown file per unique public knowledge code. Each manifest object contains `kind`, `code`, `name`, `description`, source `version_no`, `content_sha256`, relative Markdown path, `active`, supported Mapping metadata (`aliases`, `model_hints`), and `mapping_codes` for Skill objects. Source provenance supported by the Catalog is retained in version provenance. Package paths and content are validated before use.

Private ownership, shared-user lists, database IDs, access grants, and business records are not valid package fields. Unsupported schema versions and invalid/missing payload files fail validation with item-level details.

## 5. Acceptance Criteria

The complete acceptance matrix is defined in CC-BSA-KEI-01. At minimum, it demonstrates administrator UI operation across two independent local databases; single and batch export; new and changed import; explicit publication; exact duplicate skip; code-based relationship recovery; restoration of an earlier imported version; malformed archive behavior; Private Skill/share/permission invariance; and ordinary-user denial.

No real model calls or production environment are used. Existing tests that are unaffected are reused rather than repeated as a new acceptance objective.

## 6. Baseline Integration

This frozen document supplements SRS v1.0 §5.2 Knowledge Management, §8 acceptance principles, and §9 implementation status. After implementation is accepted, incorporate the requirements and evidence links into the main product SRS and the product Release Acceptance Plan. Do not mark unverified requirements as implemented.

## 7. Frozen Technical Contracts

1. Source version number is provenance only; target uses existing local version numbering.
2. Idempotency includes Markdown, business metadata, and references, excluding source version number, export time, and database IDs.
3. A Version snapshot contains only knowledge-version metadata and references; it excludes ownership, sharing, and permission settings.
4. Restoring a Skill version does not roll back a referenced Mapping's current published version.
5. A legacy version without a metadata snapshot remains backward compatible; no historical values are invented.

The existing Version model is extended with the minimum snapshot data needed to implement these contracts. No independent version subsystem is introduced.
