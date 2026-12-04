# CC-M2-CB-07 v0.2 Amendment — Workbook Inspection Before Expected Effect

| Item | Value |
|---|---|
| Base contract | `CC-M2-CB-07_Route_B_End-to-End_Integration_v0.2.md` (retained unchanged) |
| Design amendment | `TDD_office_engine_m2_v2.1.1_CB07_Workbook_Inspection_Amendment.md` |
| Status | **AUTHORIZED FOR THE CURRENT CC-M2-CB-07 EXECUTION** |
| Reason | HVR-18271 demonstrated that the Agent had no grounded workbook observations before it had to submit Expected Effect |

## Narrow contract clarification

1. The initial upload and a later Accepted Current use the same pre-execution sequence through the existing `office` Tool: `plan` without a matching inspection requests a read-only inspection; a later `plan` binds the model's existing structured Intent/Expected Effect to that inspection; `edit` then rechecks the binding and executes the existing Route B Candidate flow.
2. The inspection uses the current source XLSX through the existing trusted Responses Adapter and Hosted Code Interpreter, under the same Provider dispatch, file/data policy, and resource gates as edit. It is inspection-only and cannot return/register a Candidate or mutate version pointers.
3. The Agent is not required to obtain workbook coordinates from the user. It must use the inspection output to form concrete Expected Effect data. No new template-specific behavior or local effect-generation DSL is allowed.
4. Inspection output is an untrusted model claim. The inspection/source binding (Intent message, Thread, Session, parent version or raw-upload marker, input SHA, and revisions) must be rechecked immediately before effect binding and again before edit. A changed source requires inspection again.
5. Existing confirmation semantics apply after effect binding. Any required user decision is bound to that effect and source; inspection itself is not edit authorization. Existing CB-03 receipt, CB-02 Candidate/Accept/Reject, Current, Finalize, security, and M1 compatibility contracts remain unchanged.
6. `effect_digest` is computed and returned by the trusted server when binding a plan. The Agent must not calculate or choose it; if present in a plan proposal it is discarded and recomputed after the structured effect and current source bindings are validated. For `edit`, the Agent must replay the exact server-bound effect/digest and the server revalidates it against the stored plan.

## Acceptance additions

- Ordinary language requests can enter the read-only inspection stage without a user-supplied Sheet, cell coordinate, Expected Effect, or internal Tool parameter.
- Tests prove initial-upload and Current inspection, source/revision binding, stale rejection, confirmation preservation, no Candidate on inspection, and no edit Provider call before a valid plan.
- Tests prove a malformed structured effect remains rejected, a caller-supplied digest cannot determine the bound value, and a changed replayed digest cannot execute the edit.
- Real Provider HVR records distinct inspection and edit Responses IDs/usage, then continues the existing Candidate → user Accept/Reject → Current → Finalize/download flow. Mock/TransactionCase evidence is not real Provider/UI HVR evidence.

This amendment does not waive or weaken any frozen security, permission, Expected Effect, validation, version, user-decision, Provider policy, or production-release requirement.

