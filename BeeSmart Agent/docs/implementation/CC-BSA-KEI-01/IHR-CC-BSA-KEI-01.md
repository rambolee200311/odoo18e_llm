# IHR — CC-BSA-KEI-01 Knowledge Export & Import

| Field | Value |
|---|---|
| Status | **CLOSED** — approved 2026-12-14 |
| Date | 2026-12-14 |
| Product baseline | BeeSmart Agent v1.0; workspace candidate `wd_agent 18.0.1.0.41` |
| Environment | Two disposable local Odoo databases; no production connection |
| Model calls | None |

## 1. Objective and Scope

Implemented administrator-controlled ZIP export/import for Public Skills and Business Mappings inside the existing Knowledge Catalog. The feature reuses existing document/version/publish/restore models, an Odoo transient wizard, private Odoo attachments, and Python standard-library ZIP/JSON/hash APIs. The first-install static `post_init_hook`, Runtime, Security policy and authorization models were not changed.

Implementation is limited to the frozen CC-BSA-KEI-01 contract. It does not move Private Skills, owners, shares, ACLs, Record Rules, Agent Object/API grants, user data or business records.

## 2. Implementation Summary

1. Added `catalog_snapshot_json` to the existing Knowledge Version. Publishing snapshots only version-related Catalog metadata and reference codes. Restore reapplies that snapshot where present; a legacy empty snapshot does not synthesize metadata. Restoring a Skill does not change any referenced Mapping's current published version.
2. Added `wd.agent.knowledge.transfer.wizard` and transient result rows. The server methods check `base.group_system`, and the wizard ACL is limited to that group. Import/export buttons are available from the Knowledge Catalog list action.
3. Export serializes current published versions, deduplicates a Skill's referenced public Mappings by code, writes Markdown plus `manifest.json` to an in-memory ZIP, and stores the download as a private wizard-bound attachment. Package fields exclude database IDs.
4. Import validates schema, JSON fields, safe relative paths, ZIP members, UTF-8 Markdown and SHA-256. Preview is read-only. Import creates local Drafts, compares Markdown plus business metadata and references for idempotency, records source version/time only as provenance, and uses the target document's existing local version numbering.
5. Explicit publication processes Mapping before Skill and reports item outcomes. Per-object savepoints preserve independent results. A failed or unresolved Mapping dependency blocks its Skill publication.
6. Acceptance review found that a packaged Skill could be named as another Skill's Mapping reference and was only rejected during the write path. Added preview-time kind validation and a regression case; this is within A-08 and does not change authorization behavior.

## 3. Changed Product Files

- `wd_agent/models/knowledge_catalog.py` — version metadata snapshot, publish and restore behavior.
- `wd_agent/models/knowledge_transfer.py` — export/import wizard, ZIP contract, validation, preview, Draft, publication and access guards.
- `wd_agent/views/knowledge_transfer_views.xml` — Knowledge Catalog actions and wizard views.
- `wd_agent/security/ir.model.access.csv` — system-administrator-only transient model ACL.
- `wd_agent/models/__init__.py`, `wd_agent/tests/__init__.py`, `wd_agent/__manifest__.py` — registration, tests, view loading and module version.
- `wd_agent/tests/test_knowledge_transfer.py` — lifecycle, idempotency, export, malformed package, access and invariance tests.

No third-party dependency was added. No Runtime or Security implementation file was changed.

## 4. Environment and Execution History

| Event | Observed result | Handling |
|---|---|---|
| First isolated database setup | Filestore mount was missing for the disposable database. | Added distinct disposable source and target filestore profiles; no product database was altered. |
| First test output capture | The evidence directory did not yet exist, so the output capture failed. | Re-ran and captured the test output in `ATR-RUN-001`/`ATR-RUN-002`. The test runner itself reported zero failures/errors in those runs. |
| Initial shell integration invocation | Using the host Odoo config inside Docker attempted `127.0.0.1:5555` and received connection refused. | Switched to the container-generated `/tmp/odoo-ipcc03-l2.conf` which uses `host.docker.internal`. |
| Shell attachment write | The default `/var/lib/odoo/filestore/<test-db>` path was not writable for the isolated shell command. | Used a dedicated disposable `/tmp/kei-odoo-data` directory; then source and target ORM transfer checks completed. |
| Module-wide Odoo suite run after new coverage | 135 tests: 4 failures and 18 errors. Failures include missing Agent Read grants in unrelated result/view tests, unavailable configured local Python Worker image, existing skip setup errors, and an unrelated Runtime continuation assertion. | Preserved as `ATR-RUN-003`; did not repair or reclassify these out-of-scope results. Ran the CC-specific Knowledge Transfer test class separately. |

These environment/test-suite issues are not evidence of an Export/Import defect. The complete error details remain in the linked run log for product-level release triage.

## 5. Two-Database ORM Integration Evidence

The isolated source and target databases were `beesmart_kei_source_20261214b` and `beesmart_kei_target_20261214a`. Their IDs were demonstrably different. The source ZIPs and provenance file are archived under `evidence/`; source record IDs exist only in provenance evidence and are absent from both ZIP manifests.

- Package v1 exported a Skill and its Mapping once. Source IDs were Mapping A `110`, Mapping B `111`, Skill `112`; manifest objects were only the stable codes for Mapping A and Skill, with no record IDs.
- Target preview classified both objects as new. After publication, target Mapping A ID was `14` and Skill ID `15`; the Skill version linked to Mapping A by code. Reimport classified all package objects as skipped and added no version.
- Package v2 preview classified Mapping B as new and Skill as update. Target Draft publication used local versions. Restoring Skill v1 restored its Mapping A relationship while Mapping B remained independently current at its later target version 2.
- The Odoo regression suite separately proves source version `999` does not become target version `999`; target version numbering follows the existing local sequence.

Exact shell output and package details: [Cross-Database ORM Results](evidence/Cross-Database-ORM-Results.md).

## 6. Documentation and Traceability

Updated the product SRS/TDD, Deployment Guide, Knowledge Management Guide and Release Acceptance Plan. Current status and evidence are linked in the [ATR](ATR-CC-BSA-KEI-01.md), [Final Acceptance Report](Final-Acceptance-Report.md) and [evidence index](evidence/README.md).

## 7. Worktree and Release Status

The implementation is uncommitted. The unrelated user-modified IP-CC-04 final report remains untouched and unstaged. The source/target isolated databases are not production databases. No shell command targeted the `odoo18e_llm` database, and the Odoo 8070 service was not restarted or upgraded for this CC.

The model-level implementation and cross-database ORM behavior are complete. Follow-up UI evidence includes downloaded and inspected single-item and mixed-batch source ZIPs. The user confirmed completing target Upload, Validate/Preview, Import as Draft and Publish through the UI; the target record shows package provenance and published metadata. The agent then restored historical Skill v2 in the target UI and reloaded the form to verify v2 current, v1 History, and the Mapping B relation. The target ordinary-user session (Marc Demo) did not expose the Knowledge Package-specific Import/Export actions. Standard Odoo Import records/Export All actions remained visible and are distinguished from the feature in the UI report. The user approved closure on 2026-12-14; A-01 through A-11 are complete for the frozen Knowledge Package feature scope. The historical full-suite result remains unchanged and is assigned to v1.0 product comprehensive acceptance.
