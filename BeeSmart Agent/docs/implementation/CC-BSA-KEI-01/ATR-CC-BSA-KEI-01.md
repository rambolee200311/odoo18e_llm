# ATR — CC-BSA-KEI-01 Knowledge Export & Import

| Field | Value |
|---|---|
| Status | **CLOSED** — approved 2026-12-14; targeted L1/L2, two-database ORM checks, and scoped UI acceptance pass |
| Date | 2026-12-14 |
| Environment | Local Docker Odoo; separate disposable source and target databases |
| Real model calls | None |

## 1. Test Environment

| Role | Database | Purpose |
|---|---|---|
| Source | `beesmart_kei_source_20261214b` | Static catalog, package export, L1/L2 and source version creation |
| Target | `beesmart_kei_target_20261214a` | Independent import, local version numbering, relation recovery and restore |

Both databases were separate from `odoo18e_llm`; no production endpoint was contacted. The module upgrade log for the target is [target-module-upgrade.log](evidence/target-module-upgrade.log). The source upgrade and earlier targeted runs are included in [ATR-RUN-001](evidence/ATR-RUN-001-local-l1l2.log) and [ATR-RUN-002](evidence/ATR-RUN-002-local-l1l2.log).

## 2. Test Results

### CC-specific L1/L2

The final targeted Odoo invocation ran `TestWdAgentKnowledgeTransfer` with the configured local test database and a disposable data directory. [ATR-RUN-005](evidence/ATR-RUN-005-targeted-knowledge-transfer.log) reports `0 failed, 0 error(s) of 9 tests`; the Odoo stats line reports 11 tests. This count mismatch is retained as printed and is not normalized. The run exercised:

- single Mapping export, Skill export with Mapping dependency, mixed selection de-duplication, current-version metadata and no IDs;
- create/update/skip and staged-draft idempotency; no current-pointer change until explicit publish;
- target-local version numbering despite different source version values;
- history restore, version metadata/reference restore, Mapping current-version independence, and empty legacy snapshot compatibility;
- Private Skill ownership/share, ACL and Agent Object/API grants invariance;
- admin-only wizard and method guards;
- unsupported schema, absent Markdown, duplicate knowledge codes, missing/wrong-kind Mapping references, invalid hash, corrupt ZIP CRC, duplicate archive members and path traversal.

The existing static `post_init_hook` idempotence test was included in the earlier targeted source run and the unchanged importer loaded/skipped the 11 bundled Knowledge Catalog records. No hook code or initialization contract changed.

### Two-database ORM integration

[Cross-Database ORM Results](evidence/Cross-Database-ORM-Results.md) records the source/target results and the exact archive artifacts. Different IDs and restored relation codes confirm transfer is based on stable knowledge codes. Reimport skipped without a version duplicate. Skill history restore left the related Mapping's later target version current.

### Module upgrade

Target database upgrade completed without error; the log shows `knowledge_transfer_views.xml` loaded and the Odoo registry returned cleanly. Source database test/upgrade completed during ATR-RUN-002 and ATR-RUN-005.

## 3. Full Module Regression Attempt — Preserved Failure

After adding the A-01/A-08 regression cases, a module-level tag unintentionally selected the full `wd_agent` suite. [ATR-RUN-003](evidence/ATR-RUN-003-local-l1l2.log) reports **4 failed and 18 errors of 135 tests** and exits non-zero. The captured cases include:

- local Python execution tests cannot run because no preloaded Worker image is configured in this isolated profile;
- multiple result/view tests are denied because their expected Agent Object Read grants are absent in this test database;
- existing test setup paths call `skipTest()` without its required reason;
- one `TestWdAgentRuntimeKnowledge.test_same_run_function_call_continuation_reuses_exact_instructions` assertion fails;
- one View Generator error-classification assertion reports `protected_object` where the test expects `access_denied`.

These results are outside the KEI feature path; they are retained without code changes or a claim that each is a historical baseline failure. The subsequent exact Knowledge Transfer class run passed. An intermediate targeted invocation used the configured log destination and did not capture its final summary; it is preserved as [ATR-RUN-004](evidence/ATR-RUN-004-targeted-knowledge-transfer.log), and the fully captured run is ATR-RUN-005.

Earlier Odoo logs also print intentional unique-constraint, lock-timeout and access-denial probes from existing tests while reporting zero failed/error tests. They are not re-labelled as failed assertions.

## 4. Acceptance Matrix A-01 to A-11

| ID | Result | Evidence and limit |
|---|---|---|
| A-01 | **PASS** | The source UI downloaded and inspected both the single Contact Mapping ZIP and a mixed batch ZIP. The batch artifact contains the two selected objects plus the Skill's referenced Mapping B. See [single ZIP](evidence/source-ui-single-export.zip) and [batch ZIP](evidence/source-ui-batch-export.zip); hashes are in the UI report. |
| A-02 | **PASS (model/package + UI)** | Current published versions, manifest metadata, hashes, reference codes and ID exclusion are covered by tests and archived packages. The actual single and batch UI downloads were inspected; the batch includes the Skill's Mapping dependency exactly once. |
| A-03 | **PASS (user-confirmed UI flow; state verified)** | User confirmed target UI Upload, Validate/Preview, Import as Draft and Publish. The target version record shows package provenance and Published state. UI Restore was performed and verified: Skill v2 is now current, v1 is History, and the relation points to Mapping B. The transient upload/preview/Draft screens were not captured by the agent. |
| A-04 | **PASS (model)** | Metadata/reference change creates a local Draft; previous current version remains until publish; history retained. Covered by L1/L2 and cross-database run. |
| A-05 | **PASS (model)** | Published and already-staged identical imports skip without duplicate versions; provenance fields do not affect equality. |
| A-06 | **PASS (model)** | Source IDs and target IDs differ; target references resolve by code. Package manifests contain no database IDs. |
| A-07 | **PASS (model)** | Imported Skill v1 restore reapplies prior metadata/reference and leaves Mapping's later current version unchanged. Legacy empty metadata snapshot remains empty. |
| A-08 | **PASS (covered cases)** | Automated invalid schema, missing body, duplicate code/member, wrong-kind and missing reference, invalid hash, CRC corruption and unsafe path tests pass. |
| A-09 | **PASS (model)** | Automated before/after comparison for Private Skill owner/share, Odoo ACL records and Agent Object/API grants passes. No extra permissions or records are created by import. |
| A-10 | **PASS (Knowledge Package scope)** | Existing server-side administrator checks and ordinary-user denied create/import/export methods pass automated tests. In the target UI, Marc Demo ordinary-user session did not show the custom **Import Knowledge Package** or **Export Knowledge Package** actions. Odoo generic **Import records** and **Export All** remain visible; see the scope note in the [UI report](evidence/UI-Execution-Report.md). |
| A-11 | **PASS (regression reused)** | Existing post-init/static knowledge idempotence test passes; initialization code was unchanged. |

## 5. UI Evidence and Limitations

See [UI Execution Report](evidence/UI-Execution-Report.md). Both single-item and mixed batch source exports were downloaded and inspected. The user confirmed completing target Upload, Validate/Preview, Import as Draft and Publish; the target version detail shows package provenance and publication data. The agent then restored historical Skill v2 through the UI and reloaded the form to verify v2 is current, v1 is History, and Mapping B is related. The transient import wizard screens were user-operated and are attributed to the user's confirmation.

The target ordinary-user session confirmed that the Knowledge Package-specific actions are hidden; generic Odoo Import records/Export All remain visible and are explicitly distinguished in the report. The browser execution record includes a screenshot of the ordinary-user catalog menu and a DOM snapshot. A-10 passes for the package feature scope.

## 6. Final Result

Security method/ACL checks, targeted L1/L2, two-database ORM transfer behavior, and the scoped UI acceptance pass. No real model was called, no runtime/security architecture was changed, and no production environment was used. The user approved closure on 2026-12-14; A-01 through A-11 are complete within the frozen scope. This ATR preserves the broad-suite failure rather than treating it as a KEI pass or repairing unrelated test/environment requirements. The CC is closed.
