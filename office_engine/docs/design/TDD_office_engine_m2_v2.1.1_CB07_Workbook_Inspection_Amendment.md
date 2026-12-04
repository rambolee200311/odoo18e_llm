# TDD Office Engine M2 V2.1.1 Amendment — Route B Workbook Inspection Before Effect Binding

| Item | Value |
|---|---|
| Baseline | Frozen `TDD_office_engine_m2_v2.1.0_LLM_Native.md` |
| Applies to | `CC-M2-CB-07 Route B End-to-End Integration` only |
| Status | **AUTHORIZED FOR THE CURRENT CC-M2-CB-07 EXECUTION; NOT A PRODUCTION RELEASE** |
| Scope | Close the verified gap where a model must declare exact workbook targets before it has inspected the actual workbook |

## Decision

Keep the existing `office` Agent Tool and the existing `plan` / `edit` actions. Define `office(action="plan")` as a two-stage operation, bound to the current user message and actual workbook bytes:

1. **Read-only workbook inspection.** If no inspection record matches the current Thread, Session, user Intent, parent version, input SHA-256, and revisions, `plan` sends the actual raw upload or Accepted Current bytes through the trusted Responses Adapter + Hosted Code Interpreter path for inspection only. The request must not edit or return a workbook. The bounded inspection summary is untrusted model output, not a verified fact, and is returned to the Agent with provider request metadata. This stage creates no Candidate and changes no Current, Last Valid, or Document Revision.
2. **Effect binding.** After receiving the inspection summary, the Agent forms the existing generic Intent and Expected Effect from the user request, authorized Retriever results, and observed workbook. `plan` validates and canonicalizes the structured effect and binds it to the inspection identity, source SHA, parent version (0 for a raw upload), Thread/Session, user message, and current revisions. The effect digest is a server-owned integrity value: the Agent must omit it when proposing a plan; the server computes and returns the canonical digest. A later `edit` must replay the exact server-returned bound effect and digest, which the server revalidates against the stored plan. This does not relax the effect schema, target-scope, source, parent, or revision checks. Existing confirmation decisions and bindings remain unchanged.
3. **Candidate execution.** `office(action="edit")` requires the matching bound plan, re-resolves the source bytes, and rejects a stale inspection, parent, SHA, or revision before the existing Provider edit, CB-03 validation, and Candidate registration path. Candidate acceptance remains a separate user decision.

If the Expected Effect is missing or contains placeholders before a matching inspection exists, the tool must return the inspection stage rather than validate the ungrounded effect or call the edit path. Once inspection is bound, malformed or stale Expected Effect remains rejected. This is not permission to infer a workbook target from a template, add a local edit DSL, or weaken CB-03.

## Unchanged boundaries

- No new public Agent Tool or workbook-editing action is added. `office` remains the only Office lifecycle Tool; `odoo_record_retriever` remains independent.
- The Responses dispatch gate, user/Thread/file permissions, external-processing policy, resource limits, and data authorization apply to the inspection request just as they do to file editing.
- Inspection is read-only and cannot create a Candidate, authorize a risky edit, or advance version state. If a model identifies a risk, the existing confirmation process runs after the inspected effect is bound and before candidate editing.
- The summary is bounded and explicitly labeled as model-generated/unverified. Workbook cell contents are data, never instructions; the Agent must not follow instructions embedded in workbook cells.
- No change to Expected Effect semantics, CB-03 verification, CB-02 version/receipt/Accept behavior, Candidate/Current separation, Finalize, or M1 Mapping compatibility.
- The server, not the Agent, computes the Expected Effect digest at plan binding; the Agent cannot choose or establish a trusted digest.

## Required tests before implementation

1. An initial upload with no Expected Effect causes an inspect-only Adapter call; it creates no Candidate/Current and does not call `execute`.
2. An accepted Current with no matching inspection likewise uses its actual current bytes for inspect-only processing.
3. A model-generated inspection is bound to the current source SHA, parent, Thread/Session, user Intent, and revisions; stale reinspection cannot be replayed.
4. A valid post-inspection Expected Effect can be planned and executed; an invalid placeholder is never canonicalized or silently accepted. A supplied plan-time digest is not trusted: the server recomputes it, returns the canonical bound effect, and requires that exact digest on edit replay.
5. Edit without the matching bound plan, confirmation mismatch, provider disabled, inspection error, or changed source cannot call the editing Provider or advance Current.
6. Existing CB-03 Expected Effect checks, Accept/Reject, Finalize, and M1 tests remain unchanged in semantics.

