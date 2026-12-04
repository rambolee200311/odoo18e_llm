# Implementation Plan V2.0.1 Amendment — CB-07 Workbook Inspection Stage

| Item | Value |
|---|---|
| Baseline | Frozen `IMPLEMENTATION_PLAN_office_engine_m2_v2.0.1.md` |
| Applies to | Existing `CC-M2-CB-07` only |
| Status | **AUTHORIZED FOR THE CURRENT CC-M2-CB-07 EXECUTION** |

The CB-07 execution flow adds one bounded pre-edit step to the existing `office(action="plan")` action: if the current raw upload or Accepted Current has not been inspected for the current user Intent and source binding, use the trusted Responses Adapter + Hosted Code Interpreter for read-only workbook inspection. The Agent then supplies the existing structured Expected Effect based on that inspection; the server validates/canonicalizes it, computes the authoritative effect digest, and binds the result before the existing `office(action="edit")` Candidate path proceeds. The Agent replays the exact server-bound effect/digest for edit; a client-computed digest is not trusted. The initial-upload path is brought under the same plan/edit binding as later edits.

This is a versioned clarification of CB-07 sequencing, not a new CC or a new architecture component. No changes are made to Provider policy, Retriever, Candidate Validator semantics, Version Service, Accept/Reject, Finalize, or M1. Required evidence adds inspection request metadata, source-binding/staleness tests, and proof that inspection alone creates no Candidate or version-pointer change.

