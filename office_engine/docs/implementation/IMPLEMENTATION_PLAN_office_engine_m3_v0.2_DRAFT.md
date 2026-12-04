<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Planning/IMPLEMENTATION_PLAN_TEMPLATE.md
Template version/status: v0.1 Frozen; this is a proposed v0.2 revision and remains Draft
This proposed revision is not frozen or baselined. It does not authorize CC implementation.
-->

# Office Engine M3 Implementation Plan v0.2 (Draft)

## Document Information

| Item | Value |
|---|---|
| Document | `IMPLEMENTATION_PLAN_office_engine_m3` |
| Version | `v0.2` |
| Status | **Draft — awaiting owner review** |
| Baseline validity | `IMPACT REVIEW REQUIRED` |
| Project / Module | `odoo18e_llm` / `office_engine` |
| Plan owner | Li Jianqiang (per project authorization register) |
| Created | 2026-11-13 |
| Baseline date | 2026-11-13 |
| Approval / baseline record | None; proposed revision to frozen `PLAN-M3-001` |

### Revision and Gate Status

Frozen Plan v0.1 (`PLAN-M3-001`) remains unchanged and historically records the original TDD v0.2 gates. The owner has now decided that Registry `discover` / `describe` expose Registry Schema without business ACL, Record Rule, or field-group checks, and that OPEN-01 Domain Schema compatibility is a CC-M3-01 implementation acceptance condition. These decisions affect the frozen plan baseline, so its applicability to the proposed TDD v0.3 is `IMPACT REVIEW REQUIRED` until this revision is reviewed and approved. This draft is not a new baseline.

### Proposed First-CC Gate Checklist

- [x] M3 SRS applicability: owner-approved N/A; M2 SRS v1.1.0 remains the existing business baseline.
- [x] DDD applicability: owner-approved N/A because M3 adds no new business aggregate or domain state.
- [ ] TDD v0.3: proposed Draft; owner review and freeze remain pending.
- [ ] This plan v0.2: proposed Draft; review and baseline approval remain pending.
- [x] CC-M3-01 metadata policy decision: closed by the owner's current instruction; no OPEN-05 design approval gate remains. Implementation evidence is still NOT RUN.
- [ ] CC-M3-01 acceptance: retain Provider Schema / actual Tool Execute / ORM compatibility tests for scalar and `in` arrays; tests are not pre-implementation gates.
- [ ] CC-M3-02 readiness: complete OPEN-01b Hosted CI handoff Spike and the applicable OPEN-02/03/04 gates before that CC begins.
- [ ] Before tests, verify the existing development server is configured for database `odoo18e_llm`; use synthetic test data and rollback transactions. Do not create a database. Environment qualification is not a technical-freeze condition.

**Current plan result:** frozen v0.1 remains an historical baseline, but its applicability to proposed TDD v0.3 requires impact review. **Proposed first-CC result:** not authorized by this draft. Personnel assignments are operational planning details, not technical-freeze gates. Separate CC approval and Coding Authorization remain required before implementation under the governed workflow.

**Evidence references:** `docs/implementation/AUTHORIZATION_RECORDS.md` (`PLAN-M3-001`); frozen `docs/design/TDD_office_engine_m3_v0.2.md`; proposed `docs/design/TDD_office_engine_m3_v0.3_DRAFT.md`.

## 1. Upstream Baselines

| Authority / Input | Version / ID | Status | Location |
|---|---|---|---|
| M2 SRS | v1.1.0 | Frozen; applies to existing M2 business semantics | `docs/requirement/SRS_office_engine_m2_ai_mapping_v1.1.0.md` |
| M3 SRS applicability | `DECISION-M3-SRS-NA-001` | Owner-approved N/A: M3 optimizes the existing Office Engine | `docs/implementation/AUTHORIZATION_RECORDS.md` |
| DDD | N/A | Owner-approved: no new domain aggregate/state in M3 | `docs/implementation/AUTHORIZATION_RECORDS.md` (`PLAN-M3-001`); TDD v0.2 §0.2 |
| M2 TDD | v2.1.0 with v2.1.1 and v2.1.2 amendments | Frozen compatibility baseline | `docs/design/TDD_office_engine_m2_v2.1.0_LLM_Native.md` and referenced amendments |
| M3 TDD current frozen baseline | v0.2 | `FROZEN WITH OPEN ITEMS`; preserved unchanged as historical baseline | `docs/design/TDD_office_engine_m3_v0.2.md` |
| Proposed M3 TDD revision | v0.3 | Draft; metadata decision and OPEN-01 gate lifecycle revised; not yet approved/frozen | `docs/design/TDD_office_engine_m3_v0.3_DRAFT.md` |
| Registry Discovery TV | Current report | Three isolated tests passed; no real Provider round | `docs/verification/TV_Retriever_Registry_Discovery_Report.md` |
| Silent Retrieval TV | Current report | Target not verified; Bus/UI missing and streaming continuation failed | `docs/verification/TV_Silent_Retrieval_Report.md` |
| Retriever query capability review | Read-only source/test review | Pagination envelope, stable order, `in`, and typed errors remain gaps | M3 TDD §0.2 and §§5–6 |
| M2 Route B / Hosted CI TV | Current report | Small XLSX input/output evidenced; multi-page data handoff unverified | `docs/verification/TV_LLM_Native_Excel_Production.md` |

If a frozen upstream baseline changes, mark this plan `IMPACT REVIEW REQUIRED`, stop affected work, and update the baseline and mappings after upstream review.

## 2. Objective and Scope

### 2.1 Objective

Let a user request an Odoo data export in natural language and receive a complete, task-appropriate Excel Candidate through the existing M2 Route B and confirmation lifecycle. Deterministic server-side collection and verification must make completeness independent of LLM context memory.

### 2.2 In Scope

- Extend the existing `odoo_record_retriever` with generic Registry `discover` / `describe`, compatible `search`, stable pagination and ordering, `in` domains, and structured errors.
- Collect all requested root and direct relation records through the current user's ORM; transfer the complete dataset to the existing Route B / Hosted Code Interpreter path using a carrier proven by an isolated compatibility test.
- Preserve LLM + Hosted Code Interpreter as the Excel content generator/editor for both new and existing workbooks. Local code handles permissions, collection, handoff, integrity checks, versions, and confirmation gates only.
- Preserve the M2 Candidate, Current, Accept, Reject, and Finalize lifecycle.
- Add Silent Retrieval within proven visibility boundaries while retaining audit records, tool context, execution state, and diagnostics.
- Cover 148 records, larger bounded synthetic datasets, relation completeness, error/security cases, and final authorized Agent UI HVR.

### 2.3 Out of Scope

- New public Registry, Batch Query, or report-generation tool; changes to upstream `odoo-llm`; model-specific logic, templates, columns, coordinates, or business rules.
- Local deterministic Excel content generation or repair, replacement of M2 Route B, or changes to M2 general file-edit capability.
- Partial Candidate / Partial Accept, persistent source snapshots, dataset caches, or recursive relationship expansion.
- Production data, Provider calls, deployment, or release without separate scope-specific authorization.

### 2.4 Constraints

- Extend downstream only. Keep `odoo_record_retriever` and `office` as the public tools.
- Do not choose a handoff format before Hosted CI input/output compatibility evidence; do not rely on conversation context to carry or join pages.
- Verify source, handoff, and final output according to the requested task profile. Completeness and source freshness are distinct; do not repeat a full query by default.
- On collection, transfer, output, integrity, or resource-limit failure, fail closed; do not deliver an incomplete workbook as complete. Ask the user to narrow the scope when needed.
- Keep TDD OPEN statuses and TV results factual. A freeze exemption is not a pass or implementation authorization.

## 3. Readiness and CC-Scoped Gates

Technical design freeze does not require a qualified test environment or named implementer, reviewer, or test operator. Before each test, confirm the existing development database is `odoo18e_llm`, use synthetic fixtures with rollback, and confirm any Provider authorization needed for that test. Do not create a database. Formal CC approval and separate Coding Authorization remain necessary before implementation.

| TDD OPEN / readiness item | Required evidence | Blocks | Proposed status |
|---|---|---|---|
| OPEN-01a — Domain Schema compatibility | Provider Tool Schema, actual `llm.tool.execute()`, and Odoo ORM accept scalar and list-valued `in` / `not in`; retain end-to-end evidence | CC-M3-01 acceptance, not entry/freeze | NOT RUN; implementation acceptance |
| OPEN-05 — metadata scope | Owner decision: all existing Retriever tool callers may discover Registry model/field Schema; no business ACL, Record Rule, or field-group check; no business records; no `sudo()` | None as a design gate | Closed by owner decision; implementation test remains NOT RUN |
| OPEN-01b — Hosted CI handoff | Isolated feasibility Spike proves a complete synthetic dataset reaches and is readable by Hosted CI; select the carrier from evidence | CC-M3-02 entry | Missing; format remains undecided |
| OPEN-02 — resource bounds | Synthetic benchmarks establish finite row, relation, bytes, Provider input/output, and wall-time limits | CC-M3-02 entry | Missing |
| OPEN-03 — transaction/freshness | Verify root/relation pages share the required Odoo read view in target runtime; record freshness boundary | CC-M3-02 entry | Source default inspected; runtime evidence missing |
| OPEN-04 — task output verification | Validate generic evidence profiles for projection, aggregation, and semantic transforms | CC-M3-02 entry | Missing |
| OPEN-06 — visibility | Test Discuss history, SSE, Bus timing, mixed calls, errors, and streaming disposition | CC-M3-03 entry/acceptance | Bus/UI missing; streaming continuation failed in prior TV |
| Test execution environment | Confirm exact code/addon/runtime and the existing development DB `odoo18e_llm`; use synthetic fixtures and rollback transactions; no database creation | Before tests run | Owner identified the allowed DB; config check confirms `db_name=odoo18e_llm`, no test run yet |

OPEN-01 is tracked as two independently handled facets in this proposed revision. OPEN-01a is mandatory CC-M3-01 acceptance evidence, not a pre-code compatibility Spike or freeze gate. OPEN-01b is the smallest required handoff feasibility Spike before CC-M3-02. OPEN-05 is a closed design decision; it is not a test pass. OPEN-02/03/04 and OPEN-06 retain the frozen design's scope and owners.

## 4. Implementation Stages

All IDs are **planned CC IDs only**. This draft creates or authorizes no CC. CC-M3-01 and CC-M3-02 close through automated and integration evidence; CC-M3-03 includes the final real UI HVR.

### CC-M3-01 — Retriever Enhancement

**Scope:** Extend the existing Retriever protocol and downstream implementation for Registry discovery, pagination, deterministic sorting, `in` domains, structured errors, and backward compatibility.

**Deliverables:**

- `discover / describe / search` on the existing tool. `discover` uses `_name` / `_description` and returns `_rec_name`; `describe` returns model field names, labels, types, Selection definitions, relation models, and available inverse-field metadata.
- Registry Schema is available to existing Retriever tool callers without business model ACL, Record Rule, or field-group checks. Discovery reads no business records and does not use `sudo()`. `search` and relation queries use the invoking user's ORM permissions.
- Stable page contract (`limit`, `offset`, `count`, `returned_count`, `has_more`, `next_offset`), bounded page size, deterministic ID tie-breaker, and list-valued `in` domains.
- Stable error codes `MODEL_NOT_FOUND`, `FIELD_NOT_FOUND`, `ACCESS_DENIED`, `INVALID_QUERY`, `QUERY_FAILED`; successful zero visible rows remain distinct from an error.
- Old calls without `operation` and their prior successful response shape remain compatible.

**Dependencies / entry gate:** Approved/frozen revised TDD and approved/baselined aligned plan, plus the required separate Coding Authorization. OPEN-05 is closed by owner decision. OPEN-01a is not an entry gate; its complete Provider Schema / Tool Execute / ORM verification is mandatory for CC acceptance. Confirm the isolated test environment and authorization before running tests. OPEN-01b and OPEN-02/03/04/06 are not prerequisites for CC-M3-01.

**Acceptance and evidence:** Unit, Odoo TransactionCase, and actual Tool Execute tests cover the three compatibility layers; Registry-only metadata exposure with no business-record query or permission filtering; ORM ACL / Record Rule behavior for `search`; first/middle/final/empty pages; stable ties; `in` values; unknown model/field, invalid query, access denial, query failure, successful zero results, and legacy request/response regressions. Registry Discovery TV remains scoped feasibility evidence only. No real-provider autonomy or UI pass is inferred here.

### CC-M3-02 — Complete Data → Office

**Scope:** Add deterministic full-data collection and complete handoff to existing Route B, let LLM + Hosted Code Interpreter generate/edit Excel, and verify output before using the M2 Candidate lifecycle.

**Deliverables:**

- Server-side page loop, de-duplication, deterministic termination, counts and identity checks; batch direct relation queries for multiple parents using `in`, preserving every parent-child pair. No page memory or record concatenation by the Agent.
- All collection queries use the verified read view. Record source-view/freshness metadata separately from completeness; do not default to a second full read.
- A format-neutral handoff contract and the smallest carrier supported by the OPEN-01b Hosted CI Spike. Transfer the entire bounded dataset through the existing Route B request. Extend downstream only; do not edit upstream `odoo-llm` or add another Adapter/tool.
- Route B retains M2 new-workbook and existing-workbook editing. LLM + Hosted CI authors workbook content; local code performs no Excel content generation or repair.
- Source, handoff, and final workbook checks use task-appropriate evidence: exact identities/values for row projections; declared invariants for aggregates; explicit semantic assertions for transformations. Retain file byte/structure/SHA checks and a compact verification receipt.
- Register a complete M2 Candidate only after all checks pass; preserve Current, Accept, Reject, Finalize, version binding and confirmation gates. No Partial Candidate.

**Dependencies / entry gate:** CC-M3-01 accepted; global gates; OPEN-01b handoff Spike, OPEN-02, OPEN-03, and OPEN-04 evidence. OPEN-06 does not block this CC.

**Acceptance and evidence:** Automated and integration tests demonstrate full transfer and final output for 148 rows across 100 + 48 pages and a larger bounded dataset, with no missing/duplicate identities; batched child pairs are complete; output SHA/receipt bind to the Candidate; resource, page, transfer, and verification failures never create a complete Candidate; supported new/edit Route B cases work; Accept/Reject/Finalize and M2 regression pass. Use synthetic data for this CC's Hosted CI test under separate authorization. These tests do not substitute for final Agent UI HVR.

### CC-M3-03 — Silent Retrieval + Final HVR

**Scope:** Implement and verify Silent Retrieval across Discuss, SSE, and Bus, then run the complete authorized Odoo UI → Agent → Retriever → Office → Excel → Accept → Finalize HVR and M2 regression.

**Deliverables:**

- Classify at creation time so a successful pure Retriever message is suppressed before Bus notification and excluded from user-facing Discuss/SSE views while retained in `mail.message`, tool call/result records, LLM context, execution state, and diagnostics.
- Keep final answers, clarifications, failures, confirmations, Office operations, and any mixed assistant message containing a non-Retriever tool visible. Never hide an entire mixed message.
- Exercise streaming continuation. The earlier streaming failure and limited GPT-5 non-streaming mock/ORM evidence are not passes. An unverified path remains visible or outside the claimed silent scope; do not change upstream code.
- Produce HVR, independent downloaded workbook readback, ATR, and M2 regression evidence.

**Dependencies / entry gate:** CC-M3-01 and CC-M3-02 accepted; OPEN-06 closed for each path claimed silent; isolated Odoo UI environment, browser, fixture and separate real-Provider/HVR authorization. Unverified streaming may remain visible only if the HVR explicitly tests and documents that boundary.

**Acceptance and evidence:** Automated message lifecycle, Bus, SSE, Discuss-history, mixed-tool, error, and context/audit-retention tests pass. Final HVR starts with a business name alone and verifies that the Agent discovers the appropriate model, fields, and relationships before following the full user-visible flow. The final workbook contains all 148 expected identities exactly once (including relation checks where requested), is independently read back, matches its verification receipt/SHA, and completes Accept and Finalize. M2 behavior and old retriever calls regress successfully. No homepage screenshot, command-line redirect, isolated mock, or integration test alone counts as this HVR.

## 5. Order and Milestones

```mermaid
flowchart TD
    G[Plan approval + global readiness] --> C1[CC-M3-01 Retriever Enhancement]
    C1 --> C2[CC-M3-02 Complete Data → Office]
    C2 --> C3[CC-M3-03 Silent Retrieval + Final HVR]
```

| Milestone | Exit evidence | Status |
|---|---|---|
| Plan readiness | Revised TDD/plan review and baseline alignment; test environment confirmed only before testing | Draft / impact review required |
| CC-M3-01 | Retriever contract, security, schema, paging, errors, and legacy tests pass | Not started |
| CC-M3-02 | Complete source → handoff → Hosted CI workbook integrity verified; M2 Candidate lifecycle automated/integration tests pass | Not started |
| CC-M3-03 | Silent visibility tests and full authorized UI HVR, 148-record readback, Accept/Finalize, M2 regression | Not started |

No dates or effort estimates are assigned; staffing and target dates are unknown. Each CC requires separate Coding Authorization after the plan is approved and its entry gates pass.

## 6. Acceptance and Verification Matrix

Planned work has not run. `Workflow Evidence Status` below is therefore `Missing`; inherited TV evidence is kept at its actual scoped status.

| CC | Required acceptance | Verification / evidence | Current evidence status |
|---|---|---|---|
| CC-M3-01 | Registry discovery/description without business-permission filtering; Provider/Tool/ORM `in` compatibility; secure ORM reads; deterministic pagination/sort; typed errors vs zero; legacy compatibility | Unit + TransactionCase + actual Tool Execute; authorized Provider schema check; ATR with code/runtime identity | NOT RUN / Missing. Registry TV: three isolated tests Passed for scoped feasibility only |
| CC-M3-02 | Server-side collection and relation batching; same read view; source/handoff/output completeness for projection, aggregate, semantic tasks; bounded fail-closed behavior; Hosted CI authors XLSX; M2 Candidate lifecycle | Automated and integration tests; synthetic 148 (100+48) plus larger bounded fixture; output readback, identities/relations, receipt/SHA; M2 regression | NOT RUN / Missing. Multi-page Hosted CI handoff unverified |
| CC-M3-03 | Pre-notify Bus suppression; Discuss/SSE/history behavior; mixed/error/clarification/confirmation visibility; audit/context retention; streaming claim boundary; full UI HVR and M2 regression | Odoo integration + Bus/SSE tests; authorized built-in browser HVR; downloaded file independent readback; ATR/HVR/FR evidence | NOT RUN / Missing. Silent Retrieval target not verified; Bus/UI missing and streaming continuation failed |

## 7. Verification Strategy

| Area | Evidence required |
|---|---|
| Automated / ORM / integration | Each CC records test commands, code/addon identity, isolated DB identity and native result in ATR. CC-M3-01/02/03 automation and integration evidence is a prerequisite to its FR. |
| Security | Registry Schema is not filtered by business ACL, Record Rules, or field groups and reads no business records. Verify current-user ACL, Record Rules, company context, and field access for `search` / related reads only. Never use `sudo()`. |
| Hosted CI and file integrity | Authorized synthetic-data tests using the existing `odoo18e_llm` development DB only before final HVR; retain input/output lineage, counts, task-profile checks, real file readback and SHA. A readable XLSX alone does not establish completeness. |
| Capacity and failure behavior | Synthetic benchmarks determine finite OPEN-02 limits. Inject page, relation, payload, Provider, output, and validator failures; no truncation or complete Candidate on failure. |
| UI / human verification | CC-M3-03 uses the current-session built-in browser on an authorized non-production Odoo. HVR records actual screen actions and independently inspected downloaded file. |
| Upgrade and regression | Isolated addon install/upgrade/rollback rehearsal, selected and required M1/M2 suites, Route B and lifecycle regression; preserve M2 version history. |

Prior TV evidence does not authorize a Provider call, external data transfer, database operation, or UI HVR. Obtain separate authorization for those actions.

## 8. Risks and Contingencies

| Risk | Impact | Mitigation / response | Gate |
|---|---|---|---|
| Provider/Tool Execute/ORM rejects `in` arrays or Retriever schema | CC-M3-01 cannot meet its acceptance contract | Implement within the approved schema design; run all three compatibility checks as CC-M3-01 acceptance. Failure blocks CC closure; if the contract proves infeasible, stop and return to TDD review | CC-M3-01 |
| Registry Schema is mistaken for business-data access | Agent assumes metadata grants record access | Explicitly separate public-to-tool-callers Registry Schema from current-user ORM `search`; no records or `sudo()` in discovery | CC-M3-01 |
| No allowed Route B carrier transports the complete bounded dataset | Export cannot be complete | Prove handoff in Hosted CI TV; no transcript fallback or local Excel writer; if downstream extension cannot satisfy it, stop and revise TDD | CC-M3-02 |
| Resource or transaction limits prevent complete collection | Truncated/stale source data | Measure finite caps; verify same read view and freshness semantics; fail or ask user to narrow scope | CC-M3-02 |
| Task result cannot be validated | False complete delivery | Use task-specific evidence profile; fail closed where completeness cannot be established | CC-M3-02 |
| Silent message leaks or hides a needed message | User-visible noise or lost errors/confirmation | Test create-time Bus ordering, history, SSE and mixed calls; keep unverified streaming visible | CC-M3-03 |

## 9. Resources and Environments

| Resource | Requirement / status |
|---|---|
| Odoo test environment | Use only the existing development database `odoo18e_llm`; confirm exact Odoo/addon/runtime, synthetic fixtures, transaction rollback and any required authorization before tests. Do not create a database |
| Hosted Code Interpreter / Provider | Current Route B path and measured input/output limits; multi-page handoff missing; each call needs separate authorization |
| HVR browser | Current-session built-in browser with authorized non-production login; availability to verify before CC-M3-03 |
| Fixtures | 148 roots, larger bounded dataset, multi-parent relation graph, permission/error cases; not yet prepared |
| Roles | Implementation, review, test, environment, and HVR assignments are operational planning details; they are not technical-freeze gates and may be confirmed when work is scheduled |

## 10. Change Control

- New independent business behavior returns to the owner for SRS applicability/change review; M3 SRS N/A does not pre-approve scope growth.
- A change to frozen M2/M3 TDD stops affected work. Obtain upstream approval, version the TDD, then update this plan and mappings before resuming.
- If evidence shows Route B cannot accept the complete handoff through the permitted downstream boundary, stop CC-M3-02 and return to TDD review. Do not modify upstream `odoo-llm`, add a second Adapter, or substitute a local writer.
- Every CC requires its own scope review and Coding Authorization. The plan does not authorize code, Provider use, data egress, database mutation, deployment, or release.
- Preserve original failed, missing, and skipped evidence; do not claim capability beyond the tested scope.

## 11. Deliverables and Project Handoff

| Deliverable | CC | Completion evidence | Status |
|---|---|---|---|
| Retriever Registry/query contract and regression suite | CC-M3-01 | Schema, ORM, permission, paging, error, and legacy-call ATR | Planned |
| Deterministic collection, verified Route B handoff, XLSX Candidate and lifecycle | CC-M3-02 | Full source/handoff/output evidence; Hosted CI workbook readback; M2 lifecycle ATR | Planned |
| Silent Retrieval plus full UI HVR and M2 regression | CC-M3-03 | Bus/SSE/Discuss ATR; full-flow HVR; 148 identities and file SHA; Accept/Finalize record | Planned |

At project closure, reconcile each deliverable to its CC, IHR/ATR/HVR, FR and PVR. This plan does not replace requirement coverage or project closure review.

## 12. Open Decisions and Follow-up

| TDD OPEN / plan item | Required disposition | Blocking CC | Proposed status |
|---|---|---|---|
| OPEN-01a — Domain Schema compatibility | Provider Tool Schema, actual Tool Execute and ORM evidence for scalar and `in` arrays | CC-M3-01 acceptance | NOT RUN; mandatory acceptance, not entry gate |
| OPEN-05 — Registry metadata exposure | Owner decision allows Registry Schema discovery independent of business ACL / Record Rules / field groups; no business records and no `sudo()` | None as design gate | Closed by owner instruction; TEST-RET-002 remains NOT RUN |
| OPEN-01b — Hosted CI handoff | Prove complete-data carrier and Hosted CI readability; choose carrier from evidence | CC-M3-02 | Missing; pre-CC-M3-02 Spike |
| OPEN-02 — Resource budgets | Measure finite row/relation/byte/token/output/time limits | CC-M3-02 | Missing |
| OPEN-03 — Read view and freshness | Verify target transaction behavior and record freshness semantics | CC-M3-02 | Runtime evidence missing |
| OPEN-04 — Output verification | Establish generic verification profiles for projection, aggregate, semantic tasks | CC-M3-02 | Missing |
| OPEN-06 — Silent Retrieval | Verify Bus, SSE, Discuss/history, mixed messages, errors and streaming boundary | CC-M3-03 | Bus/UI Missing; streaming Failed |
| Environment qualification | Confirm isolated environment and authorization before test execution; do not gate technical freeze on names or environment readiness | Before any test | Not checked here; no tests run |

These proposed dispositions do not alter frozen Plan v0.1 or TDD v0.2. After owner approval and freeze of the revised TDD, complete plan impact review, approval, and baseline update before creating the first CC. Test environment is confirmed before execution, not as a technical-freeze condition; personnel assignments are not freeze gates. Do not mark unrun evidence Passed.

## 13. Traceability

### 13.1 Authority to Plan

| Authority / evidence | Planned CC | Coverage |
|---|---|---|
| M2 SRS v1.1.0 and M3 SRS N/A decision `DECISION-M3-SRS-NA-001` | CC-M3-01–03 | Preserve current business semantics; no separate M3 SRS baseline |
| M2 TDD v2.1.0 with v2.1.1/v2.1.2 amendments | CC-M3-01–03 | Preserve existing tools, Route B, file/version behavior, confirmation and Candidate lifecycle |
| Proposed M3 TDD v0.3 Draft §§5–6 | CC-M3-01 | Registry, query contract, pagination, ordering, domains, errors and compatibility |
| Proposed M3 TDD v0.3 Draft §§7–12 | CC-M3-02 | Complete collection, relations, handoff, task-profile verification, resource/security boundaries |
| Proposed M3 TDD v0.3 Draft §13 | CC-M3-03 | Silent message lifecycle, SSE/Discuss/Bus and visibility boundaries |
| Proposed M3 TDD v0.3 Draft §§14, 18, 20 | CC-M3-01–03 | Test matrix, gates, OPEN items and FWOI disposition |
| Registry Discovery TV / retriever read-only review | CC-M3-01 | Reuse only scoped evidence; run actual Tool Execute, ORM and compatibility tests |
| M2 Route B TV and `ResponsesAdapter.execute()` | CC-M3-02 | Preserve LLM + Hosted CI authoring; prove full-data handoff before export claim |
| Silent Retrieval TV | CC-M3-03 | Bus/UI gap and streaming failure remain explicit entry/acceptance evidence |

### 13.2 Plan to Coding Closure

| Planned CC / scope | IHR / ATR / HVR | FR | Project evidence |
|---|---|---|---|
| CC-M3-01 — Retriever Enhancement | Planned; not created | Planned | Final M3 PVR |
| CC-M3-02 — Complete Data → Office | Planned; not created | Planned | Final M3 PVR |
| CC-M3-03 — Silent Retrieval + Final HVR | Planned; not created | Planned | Final M3 PVR |

## 14. Change History

| Version | Date | Status | Change and reason | Baseline |
|---|---|---|---|---|
| v0.1 | 2026-11-13 | Frozen | Owner approved the three-CC plan and DDD N/A applicability; scoped TDD OPEN gates by CC. First CC remains blocked by its own technical/environment gates | `PLAN-M3-001`; baseline valid |
| v0.2 | 2026-11-13 | Draft | Align proposed plan with TDD v0.3 Draft and owner metadata decision; move Domain Schema three-layer verification to CC-M3-01 acceptance, close OPEN-05 design gate, retain Hosted CI Spike before CC-M3-02, and defer environment confirmation until test execution. Not approved or baselined | Proposed revision; impact review required |
