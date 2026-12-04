<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Planning/IMPLEMENTATION_PLAN_TEMPLATE.md
Template version/status: v0.1 Draft
This plan is a frozen baseline. It does not by itself authorize CC implementation.
-->

# Office Engine M3 Implementation Plan

## Document Information

| Item | Value |
|---|---|
| Document | `IMPLEMENTATION_PLAN_office_engine_m3` |
| Version | `v0.1` |
| Status | **Frozen** |
| Baseline validity | `VALID` |
| Project / Module | `odoo18e_llm` / `office_engine` |
| Plan owner | Li Jianqiang (per project authorization register) |
| Created | 2026-11-13 |
| Baseline date | 2026-11-13 |
| Approval / baseline record | `PLAN-M3-001` in `docs/implementation/AUTHORIZATION_RECORDS.md` |

### Freeze Gate

The owner approved and froze this plan on 2026-11-13 under `PLAN-M3-001`. It is baselined against M3 TDD v0.2 (`FROZEN WITH OPEN ITEMS`) and the owner-approved M3 SRS N/A decision. This approval freezes the plan only; it does not close TDD OPEN items, authorize CC implementation, Provider use, database operations, deployment, or release.

### First CC Gate Checklist

- [x] M3 SRS applicability: owner-approved N/A; M2 SRS v1.1.0 remains the existing business baseline.
- [x] DDD applicability: owner-approved N/A because M3 adds no new business aggregate or domain state; recorded in `PLAN-M3-001`.
- [x] M3 TDD v0.2 has a recorded `FROZEN WITH OPEN ITEMS` disposition; unresolved items keep their original status and remain scoped CC entry gates.
- [x] This Implementation Plan has been reviewed, approved, and baselined under `PLAN-M3-001`.
- [x] The three proposed stages map one-to-one to planned CC IDs; none has been created.
- [ ] CC-M3-01 readiness: OPEN-01 Domain Schema facet, OPEN-05 metadata scope, qualified isolated environment, and assigned roles remain outstanding.

**Plan baseline result:** `FROZEN / VALID`. **First CC result:** `BLOCKED — CC-M3-01 cannot start until its OPEN-01 Domain Schema facet and OPEN-05 metadata exposure decision are resolved, the isolated environment and roles are qualified, and a separate CC Coding Authorization is recorded.` OPEN-01 handoff, OPEN-02/03/04, and OPEN-06 remain assigned to later CCs and do not block CC-M3-01.

**Evidence references:** `docs/implementation/AUTHORIZATION_RECORDS.md` (`PLAN-M3-001`); `docs/design/TDD_office_engine_m3_v0.2.md`.

## 1. Upstream Baselines

| Authority / Input | Version / ID | Status | Location |
|---|---|---|---|
| M2 SRS | v1.1.0 | Frozen; applies to existing M2 business semantics | `docs/requirement/SRS_office_engine_m2_ai_mapping_v1.1.0.md` |
| M3 SRS applicability | `DECISION-M3-SRS-NA-001` | Owner-approved N/A: M3 optimizes the existing Office Engine | `docs/implementation/AUTHORIZATION_RECORDS.md` |
| DDD | N/A | Owner-approved: no new domain aggregate/state in M3 | `docs/implementation/AUTHORIZATION_RECORDS.md` (`PLAN-M3-001`); TDD v0.2 §0.2 |
| M2 TDD | v2.1.0 with v2.1.1 and v2.1.2 amendments | Frozen compatibility baseline | `docs/design/TDD_office_engine_m2_v2.1.0_LLM_Native.md` and referenced amendments |
| M3 TDD | v0.2 | `FROZEN WITH OPEN ITEMS`; OPEN items remain scoped gates | `docs/design/TDD_office_engine_m3_v0.2.md` |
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

Global requirements apply before any CC: plan review/baseline approval, DDD N/A review (or DDD if scope changes), qualified isolated non-production environment, identified implementer/reviewer/test roles, and Coding Authorization for that CC. Provider access, external data, and HVR each need separate scope-specific authorization. These global requirements do not merge the technical OPEN gates below.

| TDD OPEN / readiness item | Required evidence | Blocks | Current status |
|---|---|---|---|
| OPEN-01 — Domain Schema facet | Verify scalar and `in` array compatibility across Provider tool schema, actual `llm.tool.execute()`, and ORM | CC-M3-01 | Missing; only this facet gates CC-M3-01 |
| OPEN-05 — metadata exposure | Approve generic model/field metadata exposure scope; preserve `fields_get()` group filtering | CC-M3-01 | Missing |
| OPEN-01 — Hosted CI handoff facet | Isolated test proves the complete handoff is visible to Hosted CI and can produce an output; select a carrier only from evidence | CC-M3-02 | Missing; the handoff format remains undecided |
| OPEN-02 — resource bounds | Synthetic benchmarks establish finite row, relation, bytes, Provider input/output, and wall-time limits | CC-M3-02 | Missing |
| OPEN-03 — transaction/freshness | Verify all root/relation pages share the required Odoo read view in target runtime; record freshness boundary | CC-M3-02 | Source default inspected; runtime evidence missing |
| OPEN-04 — task output verification | Validate generic evidence profiles for projection, aggregation, and semantic transforms | CC-M3-02 | Missing |
| OPEN-06 — visibility | Test Discuss history, SSE, Bus notification timing, mixed calls, errors, and streaming disposition | CC-M3-03 | Bus/UI missing; streaming continuation failed in prior TV |
| Environment and roles | Exact code/addon/runtime identity, isolated DB, ACL users, synthetic fixtures, named operators | All CCs | Not yet qualified |

OPEN-01 is tracked as one TDD item with two independently gated facets. The unverified Hosted CI facet, OPEN-02/03/04, and OPEN-06 must not block CC-M3-01. OPEN-06 must not block CC-M3-01 or CC-M3-02. The TDD OPEN is not represented as fully closed until all its required facets have evidence.

## 4. Implementation Stages

All IDs are **planned CC IDs only**. This draft creates or authorizes no CC. CC-M3-01 and CC-M3-02 close through automated and integration evidence; CC-M3-03 includes the final real UI HVR.

### CC-M3-01 — Retriever Enhancement

**Scope:** Extend the existing retriever tool protocol and downstream implementation for Registry discovery, pagination, deterministic sorting, `in` domains, structured errors, and backward compatibility.

**Deliverables:**

- `discover / describe / search` on the existing tool. Discovery uses `_name` / `_description` and returns `_rec_name`; description covers field names, labels, types, Selection values, and relation model/reverse-field metadata.
- Preserve `fields_get()` group filtering. Registry metadata discovery does not grant business record access; record reads use ORM ACLs, Record Rules, company context, and field access. No `sudo()`.
- Stable page contract (`limit`, `offset`, `count`, `returned_count`, `has_more`, `next_offset`), bounded page size, deterministic ID tie-breaker, and list-valued `in` domains.
- Stable error codes `MODEL_NOT_FOUND`, `FIELD_NOT_FOUND`, `ACCESS_DENIED`, `INVALID_QUERY`, `QUERY_FAILED`; success with zero visible rows stays distinct from an error.
- Old calls without `operation` and their prior successful response shape remain compatible.

**Dependencies / entry gate:** Global gates plus OPEN-01 Domain Schema facet and OPEN-05. OPEN-01 handoff, OPEN-02/03/04, and OPEN-06 are not prerequisites for this CC.

**Acceptance and evidence:** Unit, Odoo TransactionCase, and actual Tool Execute tests cover Provider Schema → dispatch → ORM compatibility; model/field metadata and group filtering; ACL/Record Rule behavior; first/middle/final/empty pages; stable ties; `in` values; unknown model/field, restricted field, invalid query, access denial, query failure, successful zero results, and legacy request/response regressions. Registry Discovery TV's three isolated tests remain scoped feasibility evidence only. No real-provider autonomy or UI pass is inferred here.

### CC-M3-02 — Complete Data → Office

**Scope:** Add deterministic full-data collection and complete handoff to existing Route B, let LLM + Hosted Code Interpreter generate/edit Excel, and verify output before using the M2 Candidate lifecycle.

**Deliverables:**

- Server-side page loop, de-duplication, deterministic termination, counts and identity checks; batch direct relation queries for multiple parents using `in`, preserving every parent-child pair. No page memory or record concatenation by the Agent.
- All collection queries use the verified read view. Record source-view/freshness metadata separately from completeness; do not default to a second full read.
- A format-neutral handoff contract and the smallest carrier supported by the OPEN-01 Hosted CI TV. Transfer the entire bounded dataset through the existing Route B request. Extend downstream only; do not edit upstream `odoo-llm` or add another Adapter/tool.
- Route B retains M2 new-workbook and existing-workbook editing. LLM + Hosted CI authors workbook content; local code performs no Excel content generation or repair.
- Source, handoff, and final workbook checks use task-appropriate evidence: exact identities/values for row projections; declared invariants for aggregates; explicit semantic assertions for transformations. Retain file byte/structure/SHA checks and a compact verification receipt.
- Register a complete M2 Candidate only after all checks pass; preserve Current, Accept, Reject, Finalize, version binding and confirmation gates. No Partial Candidate.

**Dependencies / entry gate:** CC-M3-01 accepted; global gates; all OPEN-01 handoff, OPEN-02, OPEN-03, and OPEN-04 evidence. OPEN-06 does not block this CC.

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
| Plan readiness | Approved plan baseline; DDD N/A decision recorded. Environment and role gates remain first-CC prerequisites | Frozen / first-CC readiness blocked |
| CC-M3-01 | Retriever contract, security, schema, paging, errors, and legacy tests pass | Not started |
| CC-M3-02 | Complete source → handoff → Hosted CI workbook integrity verified; M2 Candidate lifecycle automated/integration tests pass | Not started |
| CC-M3-03 | Silent visibility tests and full authorized UI HVR, 148-record readback, Accept/Finalize, M2 regression | Not started |

No dates or effort estimates are assigned; staffing and target dates are unknown. Each CC requires separate Coding Authorization after the plan is approved and its entry gates pass.

## 6. Acceptance and Verification Matrix

Planned work has not run. `Workflow Evidence Status` below is therefore `Missing`; inherited TV evidence is kept at its actual scoped status.

| CC | Required acceptance | Verification / evidence | Current evidence status |
|---|---|---|---|
| CC-M3-01 | Registry discovery/description and `fields_get()` filtering; provider/tool/ORM `in` compatibility; secure ORM reads; deterministic pagination/sort; typed errors vs zero; legacy call compatibility | Unit + TransactionCase + actual Tool Execute; authorized Provider schema check; ATR with code/runtime identity | NOT RUN / Missing. Registry TV: three isolated tests Passed for scoped feasibility only |
| CC-M3-02 | Server-side collection and relation batching; same read view; source/handoff/output completeness for projection, aggregate, semantic tasks; bounded fail-closed behavior; Hosted CI authors XLSX; M2 Candidate lifecycle | Automated and integration tests; synthetic 148 (100+48) plus larger bounded fixture; output readback, identities/relations, receipt/SHA; M2 regression | NOT RUN / Missing. Multi-page Hosted CI handoff unverified |
| CC-M3-03 | Pre-notify Bus suppression; Discuss/SSE/history behavior; mixed/error/clarification/confirmation visibility; audit/context retention; streaming claim boundary; full UI HVR and M2 regression | Odoo integration + Bus/SSE tests; authorized built-in browser HVR; downloaded file independent readback; ATR/HVR/FR evidence | NOT RUN / Missing. Silent Retrieval target not verified; Bus/UI missing and streaming continuation failed |

## 7. Verification Strategy

| Area | Evidence required |
|---|---|
| Automated / ORM / integration | Each CC records test commands, code/addon identity, isolated DB identity and native result in ATR. CC-M3-01/02/03 automation and integration evidence is a prerequisite to its FR. |
| Security | Separate registry metadata visibility from business-record permissions; test ACL, Record Rules, company context, and field groups as multiple users. Never use `sudo()`. |
| Hosted CI and file integrity | Authorized synthetic-data tests only before final HVR; retain input/output lineage, counts, task-profile checks, real file readback and SHA. A readable XLSX alone does not establish completeness. |
| Capacity and failure behavior | Synthetic benchmarks determine finite OPEN-02 limits. Inject page, relation, payload, Provider, output, and validator failures; no truncation or complete Candidate on failure. |
| UI / human verification | CC-M3-03 uses the current-session built-in browser on an authorized non-production Odoo. HVR records actual screen actions and independently inspected downloaded file. |
| Upgrade and regression | Isolated addon install/upgrade/rollback rehearsal, selected and required M1/M2 suites, Route B and lifecycle regression; preserve M2 version history. |

Prior TV evidence does not authorize a Provider call, external data transfer, database operation, or UI HVR. Obtain separate authorization for those actions.

## 8. Risks and Contingencies

| Risk | Impact | Mitigation / response | Gate |
|---|---|---|---|
| Provider/Tool Execute/ORM rejects `in` arrays or Retriever schema | CC-M3-01 cannot meet its contract | Verify all three boundaries before implementation; if unresolved, stop CC-M3-01 and return to TDD review | CC-M3-01 |
| Metadata exposure scope is too broad or undecided | Information disclosure | Owner/security decision; retain `fields_get()` filtering and ORM permission boundary | CC-M3-01 |
| No allowed Route B carrier transports the complete bounded dataset | Export cannot be complete | Prove handoff in Hosted CI TV; no transcript fallback or local Excel writer; if downstream extension cannot satisfy it, stop and revise TDD | CC-M3-02 |
| Resource or transaction limits prevent complete collection | Truncated/stale source data | Measure finite caps; verify same read view and freshness semantics; fail or ask user to narrow scope | CC-M3-02 |
| Task result cannot be validated | False complete delivery | Use task-specific evidence profile; fail closed where completeness cannot be established | CC-M3-02 |
| Silent message leaks or hides a needed message | User-visible noise or lost errors/confirmation | Test create-time Bus ordering, history, SSE and mixed calls; keep unverified streaming visible | CC-M3-03 |

## 9. Resources and Environments

| Resource | Requirement / status |
|---|---|
| Odoo test environment | Isolated non-production DB, exact Odoo/addon/runtime identity, synthetic fixtures and ACL profiles; not yet qualified |
| Hosted Code Interpreter / Provider | Current Route B path and measured input/output limits; multi-page handoff missing; each call needs separate authorization |
| HVR browser | Current-session built-in browser with authorized non-production login; availability to verify before CC-M3-03 |
| Fixtures | 148 roots, larger bounded dataset, multi-parent relation graph, permission/error cases; not yet prepared |
| Roles | Named implementer, reviewer, test operator, environment owner and HVR participant; assignments pending |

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

| TDD OPEN / plan item | Required disposition | Blocking CC | Owner / status |
|---|---|---|---|
| OPEN-01a — Domain Schema facet | Provider tool schema, Tool Execute and ORM compatibility evidence for scalar and `in` arrays | CC-M3-01 | Technical owner / Missing |
| OPEN-05 — Registry metadata exposure | Approve exposure scope and preserve `fields_get()` groups | CC-M3-01 | Security / project owner / Missing |
| OPEN-01b — Hosted CI handoff facet | Prove complete-data carrier and CI readability; decide carrier from evidence | CC-M3-02 | Technical owner / Missing |
| OPEN-02 — Resource budgets | Measure finite row/relation/byte/token/output/time limits | CC-M3-02 | Technical owner / Missing |
| OPEN-03 — Read view and freshness | Verify target transaction behavior and record freshness semantics | CC-M3-02 | Odoo / product owner / Runtime evidence missing |
| OPEN-04 — Output verification | Establish generic verification profiles for projection, aggregate, semantic tasks | CC-M3-02 | Technical owner / Missing |
| OPEN-06 — Silent Retrieval | Verify Bus, SSE, Discuss/history, mixed messages, errors and streaming boundary | CC-M3-03 | Technical owner / Bus/UI Missing; streaming Failed |
| Plan/global readiness | Isolated environment, exact runtime and role assignments; plan and DDD N/A are approved | All CCs | Project owner / Plan Frozen; environment and roles pending |

Closing a facet for a CC does not rewrite the TDD's original OPEN status or exemption record. Record the evidence and update the TDD disposition through its governed process when the full OPEN is resolved.

## 13. Traceability

### 13.1 Authority to Plan

| Authority / evidence | Planned CC | Coverage |
|---|---|---|
| M2 SRS v1.1.0 and M3 SRS N/A decision `DECISION-M3-SRS-NA-001` | CC-M3-01–03 | Preserve current business semantics; no separate M3 SRS baseline |
| M2 TDD v2.1.0 with v2.1.1/v2.1.2 amendments | CC-M3-01–03 | Preserve existing tools, Route B, file/version behavior, confirmation and Candidate lifecycle |
| M3 TDD v0.2 §§5–6 | CC-M3-01 | Registry, query contract, pagination, ordering, domains, errors and compatibility |
| M3 TDD v0.2 §§7–12 | CC-M3-02 | Complete collection, relations, handoff, task-profile verification, resource/security boundaries |
| M3 TDD v0.2 §13 | CC-M3-03 | Silent message lifecycle, SSE/Discuss/Bus and visibility boundaries |
| M3 TDD v0.2 §§14, 18, 20 | CC-M3-01–03 | Test matrix, gates, OPEN items and FWOI disposition |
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
