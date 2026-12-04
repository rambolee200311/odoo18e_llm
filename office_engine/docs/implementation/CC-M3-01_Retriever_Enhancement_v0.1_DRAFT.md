<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Coding/Coding_Contract模板.md
Template version/status: v1.0.0 Frozen
This is a review draft only. It is not a frozen CC and does not authorize implementation or external operations.
-->

# CC-M3-01 — Retriever Enhancement

## 0. Document Governance

| Item | Value |
|---|---|
| Intent ID | `OFFICE-ENGINE-M3-CC-01` |
| Contract | `CC-M3-01 — Retriever Enhancement` |
| Version | `v0.1` |
| Status | **DRAFT — NOT FROZEN — NOT AUTHORIZED — NOT EFFECTIVE** |
| Module | `odoo18e_llm` / `office_engine_m3` |
| Frozen Implementation Plan | `docs/implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.1.md`, v0.1 Frozen, baseline `VALID` |
| Frozen technical baseline | `docs/design/TDD_office_engine_m3_v0.2.md`, `FROZEN WITH OPEN ITEMS` |
| Coding Authorization | None. CC-M3-01 remains blocked by the entry gates in §2.5 and §12. |

> This file is a substantive CC review draft prepared at the owner's request. It is not the formal CC required for implementation. Do not code, run Provider compatibility calls, install/upgrade modules, or access/write a database under this draft. Formal CC freeze and a separate Coding Authorization are required after the scoped gates pass.

## 1. Contract Goal

Extend the existing `odoo_record_retriever` through the downstream `office_engine_m3` addon so the same public tool supports generic Registry `discover` / `describe` operations and enhanced `search`, while preserving legacy calls, stable pagination, `in` domains, typed errors, and current-user ORM security.

This CC covers only the Retriever contract and its automated / Odoo integration evidence. Full-data collection, Hosted Code Interpreter handoff, Office Candidate lifecycle, Silent Retrieval, and final Agent UI HVR remain in later CCs.

## 2. Authority Baseline and Required Approval Sequence

| Baseline / decision | Status and application |
|---|---|
| M3 Implementation Plan v0.1 | Frozen and valid under `PLAN-M3-001`; defines the 3-CC order and gates. |
| M2 SRS v1.1.0 | Frozen; existing business semantics remain applicable. |
| M3 SRS | Owner-approved N/A under `DECISION-M3-SRS-NA-001`; no new business requirements are created here. |
| DDD | Owner-approved N/A under `PLAN-M3-001`; no new aggregate or domain state is introduced. |
| M3 TDD v0.2 | Frozen with open items; this draft cites only `API-RET-001`, `T-M3-SEC-001`, `T-M3-RET-001/002`, and `TEST-RET-001` through `TEST-RET-005`. |
| Registry Discovery TV | Three isolated tests passed for downstream method/permission feasibility only; not evidence of Provider acceptance or Agent autonomy. |
| Retriever source | Current implementation is in upstream `odoo-llm/llm_tool/models/llm_tool_record_retriever.py`; upstream is read-only for this scope. |

### 2.1 SRS Reference

| SRS ID | Relevance |
|---|---|
| M3 SRS | N/A by owner decision `DECISION-M3-SRS-NA-001`. |
| M2 SRS v1.1.0 | Context only: preserve existing M2 / M1 business behavior and user-facing contracts; this CC introduces no independent business behavior. |

### 2.2 DDD Reference

N/A by the owner-approved plan decision `PLAN-M3-001`. No DDD identifiers are introduced.

### 2.3 TDD Reference

| TDD ID | Application in this CC |
|---|---|
| `API-RET-001` | Existing retriever gains optional `operation`; `discover`, `describe`, `search`; operation omission preserves legacy search semantics and successful response shape. |
| `T-M3-SEC-001` | Registry metadata does not grant business-record access; fields use current-user `fields_get()` filtering; business reads remain current-user ORM reads. |
| `T-M3-RET-001` | Stable ordering, pagination fields, and legacy response compatibility. |
| `T-M3-RET-002` | Standard Odoo Domain only; `in` / `not in` array schema must pass actual tool, ORM, and authorized Provider-schema validation. |
| `TEST-RET-001`–`TEST-RET-005` | Required automated/integration acceptance scenarios in §11. |

### 2.4 Plan / TV References

`IMPLEMENTATION_PLAN_office_engine_m3_v0.1.md` §4 `CC-M3-01`; Registry Discovery TV report; Retriever query capability read-only review in M3 TDD §0.2. Prior evidence is limited to its recorded scope and is not upgraded to a pass by this CC.

The scope matches the frozen plan's Retriever Enhancement stage. The TDD v0.2 `API-RET-001`, `T-M3-SEC-001`, `T-M3-RET-001/002`, and `TEST-RET-001`–`005` map to this CC. The plan's OPEN-01 Schema and OPEN-05 entries remain the only M3 technical OPEN gates assigned to this CC; the OPEN-01 Hosted CI facet and OPEN-02/03/04/06 remain later-stage gates. The source facts in §5.1 describe existing behavior; they do not revise the planned M3 page contract.

### 2.5 Entry Gates — Currently BLOCKED

#### OPEN-01 — Domain Schema facet (`T-M3-RET-002`, `TEST-RET-004`)

- **Current status:** `Missing`. This revision did not call a Provider or execute Tool/ORM tests. The TDD exemption permits a `FROZEN WITH OPEN ITEMS` baseline only; it is not a pass.
- **Closure condition / verification:** validate one generated schema across all three boundaries: (1) the configured Provider accepts scalar and list-valued `in` / `not in`; (2) actual `llm.tool.execute()` validates and dispatches those arguments, not merely a direct Python method call; (3) Odoo ORM Domain returns expected fixture rows under the invoking user's ACLs and Record Rules. Missing or failed evidence at any layer keeps the gate open and blocks formal CC freeze.
- **Required evidence:** Provider/model/schema identity and schema acceptance evidence with sensitive values redacted; Tool Execute and ORM ATR runs with code/addon/test-DB identity, inputs, results, and native statuses; recorded OPEN-01 disposition.
- **Responsibility:** Technical owner coordinates the three-layer validation. Provider operator performs a real Provider check only after separate authorization. Test operator runs Tool Execute/ORM cases in the qualified isolated DB. Project owner reviews and records closure; implementer cannot self-waive it.

#### OPEN-05 — Metadata exposure (`T-M3-SEC-001`, `TEST-RET-002`)

- **Current status:** `Missing`; no role-scope decision is recorded. The TDD exemption is not approval to expose metadata.
- **Entry-gate closure:** before implementation, owner/security records which roles may use `discover` and `describe`, and which metadata is exposed (`_name`, `_description`, `_rec_name`, field labels/types/selections/relations). Preserve TDD `fields_get()` group filtering and do not change business ACLs. The decision plus an explicit OPEN-05 disposition closes this policy gate.
- **CC acceptance verification:** after implementation, verify the approved matrix with Odoo TransactionCase users covering allowed/denied roles; test group-hidden fields and confirm `search` still follows ORM ACL/Record Rules with no privilege fallback. Do not treat planned tests as executed gate evidence.
- **Required evidence:** before entry, a dated owner/security decision ID, role/metadata matrix, and recorded OPEN-05 disposition. For CC acceptance, TransactionCase ATR with user/group setup, expected visible metadata, hidden-field assertions, record-access outcomes, code/addon/test-DB identity, and native statuses.
- **Responsibility:** Project owner/security authority decides visibility and closes the policy gate. Technical/test owner translates it into fixtures and executes acceptance tests. Implementer does not choose the policy or claim closure from source inspection alone.

#### Global First-CC Readiness

**Current status:** `Blocked / not qualified`. Identify the exact non-production Odoo/addon/runtime, isolated test DB and fixtures, named implementer/reviewer/test operator; complete formal CC review/freeze and separate Coding Authorization. Evidence is environment qualification, role assignments, approved/frozen CC reference, and Coding Authorization. Project/environment owner and project owner are responsible; authorization must be explicit and recorded.

The Hosted CI handoff facet of OPEN-01 and OPEN-02/03/04/06 are assigned to later CCs and do not block this CC. OPEN-01 Domain Schema and OPEN-05 remain `Missing` in TDD v0.2 and the frozen plan until their evidence and owner dispositions are recorded. No gate is marked Passed in this draft. No Provider call or database test was run while revising this document.

## 3. Scope Freeze

### 3.1 In Scope

- Extend the existing `odoo_record_retriever` tool protocol and dispatcher in downstream code for optional `operation`: `discover`, `describe`, and `search`.
- `discover`: generic substring matching on model technical `_name` and `_description`; return `_name`, `_description`, `_rec_name`, and deterministic page metadata. Do not query business records.
- `describe`: return model description, `_rec_name`, and requested/paged field metadata from the current user's `fields_get()`: technical name, label, type, Selection key/label pairs, related model, and One2many inverse field where available. Many2many metadata must not invent a reverse field.
- `search`: preserve existing ORM behavior and implement the TDD explicit-operation page contract, stable ID ordering, and list-valued `in` / `not in` values.
- Return stable error codes `MODEL_NOT_FOUND`, `FIELD_NOT_FOUND`, `ACCESS_DENIED`, `INVALID_QUERY`, and `QUERY_FAILED`; distinguish successful zero results from errors and preserve restricted diagnostic detail internally.
- Keep the omitted-`operation` legacy path and its exact prior successful list / pagination response shape.
- Add automated, ORM, and actual Tool Execute coverage for `TEST-RET-001`–`TEST-RET-005` and applicable M2 retriever regressions.

### 3.2 Out of Scope

- Deterministic full-data collection, cross-page orchestration, parent/child batch collection, handoff payloads, or Hosted Code Interpreter / Provider export calls.
- `office` tool or M2 Route B changes; Candidate, Current, Accept, Reject, Finalize, versioning, or file validation changes.
- Silent Retrieval, SSE, Discuss, Bus, Agent instructions, or real Agent UI HVR.
- New public tools, separate Registry/Batch Query tools, generic query services, model-specific code, WMS fields, or business rules.
- Changes to upstream `odoo-llm`, new/changed upstream adapters, or copies of upstream ORM logic.
- `sudo()`, direct SQL/cursor reads, alternate privileged users, ACL/Record Rule relaxation, or database writes from Retriever behavior.
- Provider calls, production access, database/module install or upgrade, deployment, or release under this draft.

### 3.3 Non-Goals

- Proving natural-language model autonomy or full Office Engine E2E. Those are assigned to CC-M3-03.
- Closing the Hosted CI part of OPEN-01 or claiming full-data export support.
- Deciding metadata exposure policy inside implementation. This remains the OPEN-05 owner/security gate.

### 3.4 Traceability Rule

Only the TDD items listed in §§2.3 and 14 are in this CC. No other M3 TDD requirement is authorized by it. Every included item must map to a `CC-CHANGE` below.

## 4. Change Boundaries

### 4.1 Permitted Implementation Area (for a separately authorized implementation)

| Type | Boundary |
|---|---|
| New addon | `office_engine/office_engine_m3/**` only: manifest, initialization, downstream `llm.tool` extension, data/schema extension where supported, and tests. The addon does not yet exist; its load path and installation identity must be confirmed before formal CC freeze. |
| Tests | `office_engine/office_engine_m3/tests/**`, using isolated fixtures and the real Tool Execute path for the integration cases. |
| Draft documentation | This CC draft only until the formal CC is reviewed/frozen. |

### 4.2 Prohibited Changes

| Area | Prohibition |
|---|---|
| Upstream | No edits under `odoo-llm/**`, including `llm_tool_record_retriever.py`, upstream data XML, schemas, or adapters. |
| M2 module | No edits to `office_engine/office_engine_m2/**` or M2 Candidate / version behavior. |
| Other project code | No changes outside the new M3 addon and its explicitly authorized tests. |
| Permissions | No `sudo()`, SQL, privileged fallback, ACL/Record Rule bypass, or expanded business-record access. |
| Public tools | No new Registry / batch / export tool and no removal or rename of `odoo_record_retriever`. |
| Unresolved policy | No Registry metadata policy assumption before OPEN-05 is closed. |

If the required tool-schema or dispatch extension cannot be implemented from the downstream addon without touching upstream code or changing the frozen TDD, stop and return to TDD review.

## 5. Required Behavior Changes

### 5.1 Source-Verified Current `limit` / `offset` Behavior

Reviewed `odoo-llm/llm_tool/models/llm_tool_record_retriever.py`, `LLMToolRecordRetriever.odoo_record_retriever_execute()` (current source, lines 19–98):

- Defaults are `limit=100`, `offset=0`, `order=""`, and `include_pagination=False`.
- `limit` must have exact Python type `int` and be in 1–500; `offset` must have exact type `int` and be non-negative. Invalid values raise `ValidationError`.
- An explicit non-empty `order` gets `id` appended if no ID term is present. Empty `order` becomes `None` for `search()` / `search_read()`, so the current implementation does **not** guarantee ID ordering in that case.
- With `include_pagination=False`, the method returns the serialized record list. With it set to `True`, the wrapper returns `records`, `count`, `offset`, `limit`, and `has_more`; it does not currently return `returned_count` or `next_offset`.

These are observations of the existing implementation only. The explicit M3 `search` contract below remains the frozen TDD design; the omitted-`operation` compatibility path keeps the prior successful response shape.

| ID | Current behavior | Required behavior | Trace |
|---|---|---|---|
| 1 | Retriever supports `search`; no Registry operations. | Add optional operation dispatch for `discover` / `describe` / explicit `search` on the existing tool; Registry model discovery returns `_name`, `_description`, `_rec_name`; describe returns only TDD-defined visible metadata. | CC-CHANGE-001 / `API-RET-001`, `TEST-RET-001/002` |
| 2 | Existing code validates `limit` as exact integer 1–500 and `offset` as exact non-negative integer. Explicit order gets an ID tie-breaker; empty order is passed to ORM as `None`. Optional pagination returns `records/count/offset/limit/has_more`, without `returned_count/next_offset` (see §5.1). | Explicit M3 search uses the unchanged TDD pagination metadata and stable ordering (`id asc` if empty; append ID tie-breaker otherwise); enforce TDD page bounds. | CC-CHANGE-002 / `T-M3-RET-001`, `TEST-RET-003` |
| 3 | Tool schema does not express list-valued `in` domains end-to-end. | Accept only standard Odoo Domain structure; support JSON scalar arrays for `in` / `not in` within the TDD bounds after all three compatibility layers pass. | CC-CHANGE-003 / `T-M3-RET-002`, `TEST-RET-004` |
| 4 | Errors are not consistently classified; callers can confuse failure with no rows. | Emit the five stable error codes; keep successful zero results as success with an empty result; prevent sensitive internal details from reaching the user. | CC-CHANGE-004 / `TEST-RET-005` |
| 5 | Existing calls without `operation` have established success shapes and current-user ORM semantics. | Preserve legacy input interpretation and response shape exactly; all business queries remain current-user ORM operations. | CC-CHANGE-005 / `API-RET-001`, `T-M3-SEC-001`, `TEST-RET-001/002` |

## 6. Existing Behavior Preservation

| ID | Behavior to preserve | Reason | Trace |
|---|---|---|---|
| 1 | Existing `odoo_record_retriever` name, public tool identity, old parameter calls, and old successful response shape when `operation` is omitted. | M1 and existing assistants depend on this protocol. | CC-PRESERVE-001 |
| 2 | Business record search/read uses the invoking user's ORM context, ACLs, Record Rules, company context, and field access. | Security and existing data visibility semantics. | CC-PRESERVE-002 / `T-M3-SEC-001` |
| 3 | Existing limit/offset validation and JSON serialization behavior except where explicit M3 `search` is governed by TDD v0.2. | Avoid changing old consumers while extending the explicit operation path. | CC-PRESERVE-003 |
| 4 | Registry model enumeration does not grant business-record read permission; field metadata is subject to `fields_get()` group filtering. | Keeps metadata and record-access boundaries distinct. | CC-PRESERVE-004 / `T-M3-SEC-001` |
| 5 | No test or contract claims that Registry TV already proved Provider acceptance, real Agent autonomy, or full UI behavior. | Evidence must retain its original scope. | CC-PRESERVE-005 |

## 7. Applicable TDD Guardrails

| TDD Guardrail | Application | Verification |
|---|---|---|
| `T-M3-SEC-001` | No `sudo()` or direct SQL; `discover` metadata never authorizes record access; `describe` uses current-user `fields_get()` filtering; `search` uses ORM ACLs/Record Rules. | `TEST-RET-002`, `TEST-RET-005` under multiple users. |
| `T-M3-RET-001` | Stable ID ordering, bounded pagination, explicit page envelope, and old operation-missing response compatibility. | `TEST-RET-001`, `TEST-RET-003`. |
| `T-M3-RET-002` | Standard Odoo Domain and `in` / `not in` list values only after schema compatibility is evidenced. | `TEST-RET-004`; no direct-method-only evidence. |

The guardrail definitions remain in M3 TDD v0.2. This draft does not alter them or decide OPEN-01/05.

## 8. Data / Migration Impact

| Item | Value |
|---|---|
| Business data migration | No planned business-record migration. |
| Schema / metadata change | Potential tool schema/data extension in the new addon; exact downstream mechanism must be proven before CC freeze. |
| Database use | Future implementation tests may use only the qualified isolated test database under separate environment authorization. No database access is authorized by this draft. |
| Rollback | Remove/disable the M3 addon in the isolated test environment; any persistent metadata effect must be documented and verified before formal CC freeze. No production rollback is in scope. |

## 9. API / Integration Impact

| Item | Value |
|---|---|
| Public tool | Existing `odoo_record_retriever`; no new public tool. |
| Operation API | Optional `operation`: omitted = legacy search; explicit `discover`, `describe`, or `search` follows TDD v0.2. |
| Backward compatibility | Required for old calls and their prior success shapes. |
| Provider / Tool Execute | `in` / `not in` arrays must be checked through actual generated schema, `llm.tool.execute()`, and ORM. Provider schema validation is blocked until separately authorized and OPEN-01 is closed. |
| Upstream adapter | No change. |

## 10. Security / Permission Impact

| Item | Requirement |
|---|---|
| Registry discovery | Follow TDD v0.2 and the approved OPEN-05 metadata exposure decision; do not use business ACLs as a substitute policy and do not expose more than `_name` / `_description` / `_rec_name` plus approved metadata. |
| Field description | Current-user `fields_get()`; retain group filtering and avoid leaking the existence of restricted fields in user-visible diagnostics. |
| Business records | Current-user ORM only; ACL, Record Rules, company boundaries, and field access remain enforced. |
| Privilege escalation | Prohibited: no `sudo()`, direct cursor/SQL, service identity, or fallback user. |
| Error detail | Stable user-facing code/message; protected diagnostics stay in controlled server logs and do not include credentials, traceback, SQL, or full sensitive domain values. |

## 11. Test Contract

All test rows are planned; no test was run for this draft. Preserve native ATR results and record environment/code identity when formally executed. CC-M3-01 is accepted through automated and Odoo integration evidence; no manual HVR is assigned to this CC.

| Test ID | Behavior | Upstream | Type | Required assertion | Human verification | Why |
|---|---|---|---|---|---|---|
| `TEST-RET-001` | Operation and compatibility | `API-RET-001` | Unit + actual Tool Execute | Omitted operation preserves old call/result; explicit discover/describe/search route through the same tool; unsupported operation is `INVALID_QUERY`. | No | Protect existing M1 callers and verify real dispatch. |
| `TEST-RET-002` | Registry / record permission boundary | `T-M3-SEC-001` | Odoo TransactionCase | A user without business-model read ACL can perform only approved Registry metadata discovery; `fields_get()` group-hidden fields remain filtered; business search is denied by ORM. | No | Verify metadata never grants business-record access. |
| `TEST-RET-003` | Pagination and stable sorting | `T-M3-RET-001` | Unit + TransactionCase | Empty order is ID ascending; explicit order has one stable ID tie-breaker; page bounds, count, returned_count, has_more, and next_offset match TDD; old response shape remains unchanged. | No | Prevent unstable or incompatible paging. |
| `TEST-RET-004` | Domain Schema compatibility | `T-M3-RET-002` | Provider-schema validation + actual Tool Execute + ORM integration | Scalar and `in` / `not in` arrays pass every layer and ORM results obey ACL/Record Rules. A failed/unavailable layer blocks the CC; local JSON validation alone is insufficient. | No | Close OPEN-01 Domain Schema facet without changing upstream. |
| `TEST-RET-005` | Structured errors and zero results | `T-M3-SEC-001` / `API-RET-001` | Unit + TransactionCase + failure injection | Unknown model/field, restricted field, invalid domain/order, access denial, and runtime query failure map to the TDD codes; Record Rule zero is successful empty data; no permission failure is reported as model-not-found. | No | Let the Agent distinguish repairable input, permission, zero, and runtime failures. |
| M2 Retriever regression | Legacy request/response and existing user/ORM behavior | M2 baseline | Existing selected test suite | Existing Retriever integration tests pass; report each test's actual status and do not infer all-addon green from a selected run. | No | Protect M1/M2 behavior. |

### Required Test Evidence

- `TEST-RET-004` requires actual Odoo Tool Execute and ORM; it cannot be satisfied by directly calling the Python method.
- Provider schema evidence requires separate authorization; do not run a real Provider in the absence of that authorization.
- Isolated fixtures must include permitted and denied users, restricted field groups, visible and Record-Rule-hidden rows, empty and multi-page results, stable sort ties, invalid input, and legacy callers.
- `Workflow Evidence Status` is `Missing` / native `NOT RUN` for every planned test at drafting time. No pass is claimed.

## 12. Stop Conditions / Escalation Gates

| Trigger | Required action |
|---|---|
| OPEN-01 Domain Schema facet is not closed or Provider use is not authorized | Do not freeze/execute the formal CC or run dependent compatibility tests. Record the blocker; request the required evidence/authorization. |
| OPEN-05 metadata exposure decision is missing or conflicts with TDD | Do not implement Registry exposure; return to owner/security review. |
| No supported downstream route can extend the existing tool schema/dispatch | Stop; do not edit `odoo-llm`; return to TDD version review. |
| ACL, Record Rule, company, or field access would need bypass/change | Stop and return to TDD/security review; no `sudo()` workaround. |
| TDD v0.2 is insufficient or conflicts with source behavior | Stop affected work and obtain an approved versioned TDD update before continuing. |
| Scope needs data collection, export, Candidate lifecycle, UI, or Silent Retrieval | Defer to CC-M3-02/03; do not expand this CC. |
| Test environment is production, shared, or not identified | Stop; qualify isolated test environment first. |

## 13. Completion Definition

This section is a prospective gate; no result is asserted by this draft.

| Gate | Completion criterion |
|---|---|
| Scope | Every applicable `CC-CHANGE` is implemented only in the authorized downstream addon; no prohibited area changed. |
| Entry gates | OPEN-01 Domain Schema facet, OPEN-05, environment qualification, formal CC freeze, and Coding Authorization are recorded before implementation. |
| Tests | `TEST-RET-001`–`TEST-RET-005` and selected M2 Retriever regressions have actual ATR evidence; applicable TDD guardrails pass. |
| Compatibility | Legacy operation-missing request/response remains compatible; explicit M3 search uses the approved envelope. |
| Security | Multiple-user tests confirm no privilege escalation and no business access beyond current-user ORM permissions. |
| Closure | IHR, ATR, and FR cite this CC and preserve any actual failures/missing evidence. No manual UI HVR is required for this CC; full E2E remains CC-M3-03. |

## 14. Traceability

### 14.1 In-Scope Upstream to Change

| Upstream ID | CC-CHANGE | Coverage |
|---|---|---|
| `API-RET-001`, M3-REQ-01 | `CC-CHANGE-001`, `CC-CHANGE-005` | Discover/describe/search dispatch, metadata contract, legacy compatibility. |
| `T-M3-RET-001` | `CC-CHANGE-002`, `CC-CHANGE-005` | Stable pagination/order and backward compatibility. |
| `T-M3-RET-002` | `CC-CHANGE-003` | Domain schema / `in` arrays across Tool Execute and ORM. |
| `T-M3-SEC-001` | `CC-CHANGE-001`, `CC-CHANGE-004`, `CC-CHANGE-005` | Registry-vs-record permission boundary and safe error behavior. |
| `TEST-RET-001`–`TEST-RET-005` | §11 test rows | Acceptance evidence for all in-scope contract behavior. |

### 14.2 Change to Upstream

| CC change | Upstream reference | Type |
|---|---|---|
| `CC-CHANGE-001` | `API-RET-001`, `T-M3-SEC-001` | TDD |
| `CC-CHANGE-002` | `T-M3-RET-001` | TDD |
| `CC-CHANGE-003` | `T-M3-RET-002` | TDD |
| `CC-CHANGE-004` | `API-RET-001`, `T-M3-SEC-001` | TDD |
| `CC-CHANGE-005` | M2 SRS v1.1.0, `API-RET-001` | SRS / TDD preservation |

### 14.3 DDD

N/A under `PLAN-M3-001`. No DDD identifiers are introduced.

## Appendix A — CC Decisions

No new business, domain, or architecture decision is made in this draft. `operation` compatibility, Registry semantics, pagination, sorting, Domain, and errors are inherited from frozen M3 TDD v0.2. Any implementation-level choice that affects these contracts requires a CC revision or TDD escalation as appropriate.

## Appendix B — Version History

| Version | Date | Change | Status |
|---|---|---|---|
| v0.1 | 2026-11-13 | Corrected source-verified `limit/offset` facts; specified OPEN-01/05 closure checks, evidence, and owners; rechecked TDD/plan alignment. Both gates remain Missing. | Draft — not frozen / not authorized |
