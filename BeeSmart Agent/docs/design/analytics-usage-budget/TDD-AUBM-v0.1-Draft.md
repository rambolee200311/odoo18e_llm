# BeeSmart Agent AUBM — Technical Design v0.1

| 属性 | 内容 |
|---|---|
| 文档编号 | TDD-AUBM |
| 版本 | v0.1 |
| 日期 | 2026-12-14 |
| 状态 | Frozen v0.1 技术基线；未决产品决策须先确认 |
| 输入 | [源码审查与差距分析](Source-Review-and-Gap-Analysis-AUBM-v0.1-Draft.md)、[SRS-AUBM](SRS-AUBM-v0.1-Draft.md) |

## 1. 技术目标与边界

使用现有 wd_agent Runtime、Odoo ORM/ACL/Record Rules、Odoo Graph/Pivot/List，实现可追溯的使用量、本地费用估算和用户月预算。OpenAI Usage/Costs reporting 为上线后的可选公司级核对增强。跨越任务事务保存 Usage，是新增持久化模型的关键技术理由。

不改造 Runtime 执行结构；不建设计费引擎、BI/图表平台、预算审批平台或独立队列；不以单任务额度、未批准的预算策略或诊断写入结果控制任务。费用按已知分项累加并另列完整度；未知值不归零。

### 1.1 架构治理依据

- [ERP Agent 架构设计思想 v1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)：保留模型主导的任务执行与 ERP 原生能力。
- [ERP Agent 建设与验证指南 v1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)：组件先做自动化/集成验证，完整用户 HVR 放最终整合阶段。
- [ERP Agent 负向架构设计原则 v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)：逐项符合性见 §12。
- [ERP Agent Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md)：复用 Odoo ACL/Record Rules 和既有授权路径，不新增 AUBM Runtime 权限模型。

这些治理文件是设计约束，不转换成产品运行时审核门禁。

## 2. 逻辑结构

Existing Controller/Runtime emits events to a best-effort Usage writer using a dedicated Odoo cursor. That writer persists a Run, one row per Responses request, and known safe Function/Hosted CI usage facts. The first release adds effective-dated prices, immutable partial/complete estimate snapshots and monthly budgets. Provider aggregate import/reconciliation is an optional post-launch extension, not a dependency for user pricing, Analytics or Budgets. OWL composes native Graph/Pivot/List views.

The Usage writer must close its cursor reliably and must not commit the Runtime request cursor. Failure to persist an operational fact is logged through the existing Runtime logger where available and must not fail the Agent task. No general-purpose queue or runtime gate is added.

## 3. Proposed Odoo records

Names below are proposals; final technical names are confirmed during approved implementation. Models stay inside the existing wd_agent module.

| Model | Purpose and main fields | Mutation rule |
|---|---|---|
| wd.agent.usage.run | One Runtime task: unique run_id, user/company, logical Thread ID and User Message ID, task kind, timestamps, model, task status, Usage completeness, totals/durations, Knowledge Manifest reference/hash, last known event, cost state/snapshot | System-created/updated by Usage service; read-only in ordinary UI. thread_record_id and user_message_id are integer logical references, not foreign keys. This avoids visibility/lock/cascade dependency on a Thread or Message in the task cursor and preserves the Run after rollback or later Thread deletion. |
| wd.agent.usage.response | One Responses request: Run, sequence, request/response timestamps, Response ID, model, status, elapsed ms, nullable input/cached/cache-write/output/reasoning/total tokens and usage_received | Unique (run_id, request_seq); create before Provider call, update after result. |
| wd.agent.usage.tool (optional) | Known Function and CI facts: kind, name/type, count, elapsed, CI container/session reference and known duration/tier | Store no full arguments/results or file contents. If aggregate counts suffice, omit this model; decide in CC-01 against SRS needs. |
| wd.agent.price | Provider, actual model, billable condition, metric, amount/unit/currency, valid-from/to, official source reference, last checked date, checker, revision | Price owner checks the official price page weekly and checks a model before adding or switching to it. A provider price change creates a new effective-dated revision; never overwrite a revision already used. |
| wd.agent.usage.cost.snapshot or embedded fields | Per-charge known amount/currency, known subtotal, missing component state, source Usage rows, rate revision IDs and quantities, estimate completeness | Preserve applied rate and calculation inputs. A later price addition may append a recalculation snapshot for rate_missing Usage; preserve the earlier missing-rate state and all raw Usage. |
| wd.agent.provider.cost.bucket (future optional) | If Provider reconciliation is approved later: aggregate bucket, source, line item, model, project/key/API source/user where supplied, amount/currency/quantity/unit, import ID and source hash | Not part of first-release CC-01/02/03. If later approved, admin/import service only; idempotent source key; no fabricated end-user/task association. |
| wd.agent.budget | User, month key, approved amount/currency, budget basis, company/timezone | One budget per agreed user/company/month uniqueness key. |
| wd.agent.budget.adjustment | Budget, signed delta/new limit, reason, actor, timestamp, source | Append-only; never rewrite adjustment history. |
| wd.agent.budget.alert | Budget, threshold/rule version, crossing event, channel, status/time | Only if alert policy is approved; notifications do not control Runtime execution. |

Usage Run stores the numeric Odoo user/company IDs and logical Thread/Message IDs. Only user/company identities are relational fields; Thread/Message are not foreign keys and have no cascade behavior. A drill-down resolves a Thread or Message only if it still exists and the requesting user is allowed to access it. Each Response relates to the Run. Provider Response ID is indexed for trace lookup, not an authorization capability. Knowledge linkage stores only the existing Manifest ID/hash and version references; no knowledge body or transcript is copied.

### 3.1 Usage status semantics

- task_status records execution outcome (running, completed, incomplete, failed, interrupted/unknown), independently of Usage completeness.
- usage_status is complete, partial, pending_verification or unavailable. Task success never implies Usage completeness.
- Per-field counters are nullable. A missing final Response or missing Usage produces null and a reason/time marker, not zero.
- A known Provider count of zero is numeric 0 with usage_received=true and source evidence.
- Each charge component is known, pending_usage, rate_missing or not_applicable. A Run stores the sum of known components and a separate completeness state; an unknown CI/session component does not erase known token cost. The budget consumption basis remains subject to PD-AUBM-02; if local estimates are approved, known partial subtotals are included and the missing remainder remains explicit.
- Idempotency key (run_id, request_seq) supports safe update/reconciliation; it must not invoke the model again.

## 4. Runtime integration and transaction isolation

1. Existing controller/Runtime creates run_id; immediately attempt a Usage Run insert using an independent cursor. Do not commit the current task cursor early.
2. Before each Responses call, increment the in-memory request sequence and insert a pending Response row independently. If the Provider call does not return, this proves an attempted request, not its Usage.
3. Upon receiving final or incomplete response metadata, update the row in a new independent transaction with Response ID, status, model, Usage values exactly as returned and elapsed duration. Keep nullable subfields; never coerce to zero.
4. Record available Function count, outcome and duration using safe aggregate metadata. Keep existing redacted Runtime logs. Hosted CI call/session facts are distinct. Container ID and session count are captured only when supplied; one code call is not one session.
5. At task end, independently update Run terminal state/totals and Knowledge Manifest reference/hash. Aggregate totals are complete only if every included constituent is known; otherwise mark partial and retain per-Response rows.
6. Main HTTP transaction then commits or rolls back as today. Independent Usage facts survive either outcome.
7. If a ledger operation fails, emit a non-blocking logger event and continue Runtime. Never propagate ledger persistence exceptions to task execution.

Before implementation, trace the current Thread-create/send transaction boundary and prove that a first-task Usage Run can be written even if the Thread is not visible to the independent cursor. Use a logical Thread ID rather than a database foreign key, so creation visibility, row locks, deletion or cascade cannot erase the Usage facts.

Review connection/cursor lifetime, Odoo registry access, superuser context, rollback on exceptions and concurrency/deadlock risk. One independent transaction per state transition favors durability but adds writes; measure in CC-01. Batch only if measurements prove a need without weakening durability.

## 5. Usage, price and spend calculations

For each Response, select the rate by the model actually returned by the Provider, observed billable conditions and Response timestamp. Calculate each known usage component using the rate revision effective at that time. Price records cached input, uncached input, cache-write, output and reasoning only where the schedule defines them. Store unrounded quantities and calculation inputs, then round display/aggregate values at the approved currency precision.

If cached tokens are included in total input, split the total into cached and uncached portions for pricing; do not charge the cached portion again on top of the full input total. Follow the selected model's published/contract price definitions rather than assuming every token category has a separate rate.

Hosted CI cost in the first release uses only an observed billable session/container measurement paired with an effective rate, if that measurement exists in the Runtime data. Do not infer one session per Function call. If session usage or applicable price is missing, mark that component pending/rate_missing while preserving known Token cost. Provider Costs line items may be used by the optional reconciliation extension. Function calls are usage metrics only unless a corresponding provider-priced item is approved.

Price revisions are effective-dated; historical estimates store the price revision and usage facts. If no price applies, persist Usage and mark that component rate_missing without interrupting Runtime. A later approved price revision can calculate that component and append a recalculation record; it must not overwrite raw Usage or silently rewrite the original estimate history. Modify pricing code only if a new pricing mechanism cannot be represented by the existing price structure.

Currency conversion, rounding, discounts and price ownership are unresolved decisions. This internal tool will not represent taxes, financial ledger postings, invoices or customer charges.

## 6. Optional post-launch extension: Provider Usage/Costs reconciliation

Provider reconciliation is not part of the first release and does not block CC-01/02/03. If prioritized after launch, candidate sources are administrator-imported OpenAI CSV exports or a dedicated read-only Organization Admin reporting key. Do not assume the Runtime inference key can access reporting. Source, credential, access policy, sync frequency and any implementation CC require a separate approval.

- Fetch explicit UTC/time windows and supported grouping; follow pagination/bucket cursors and persist source/export timestamp, Provider organization/project/key scope, import batch ID and source hash.
- Idempotently identify source rows using a stable Provider composite key. Preserve original amount, currency, bucket and grouping dimensions.
- Compare internal Usage and estimate to Provider Usage/Costs on common dimensions/time buckets. Present freshness and scope; delayed Provider data is not final.
- Costs API daily totals can be reconciled by day/project/model/API key/API source/line item where supplied. It does not expose Response, Thread, Task/Run, Skill or Odoo user. Never distribute daily residuals across users.
- Provider user IDs are not automatically BeeSmart identities. Add no identity mapping without explicit approval.
- Code Interpreter sessions endpoint is project/time-bucket aggregate; it cannot link a session to a specific code call. Preserve the distinction.
- If source or dimensions are absent, show unavailable/unallocated, not zero or a false match.

Official references: [Usage and Spend dashboard](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs), [Completions Usage API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/completions), [Code Interpreter Sessions API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/code_interpreter_sessions), [Costs API](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/costs), [CSV export](https://help.openai.com/en/articles/20001072-exporting-monthly-usage-details-from-the-api-usage-dashboard), [Code Interpreter guide](https://developers.openai.com/api/docs/guides/tools-code-interpreter).

## 7. Analytics and Odoo UI

Provide Odoo menus/actions for My Usage/My Budget and admin Analytics, Price Catalog and Budget Management. OWL dashboard shell supplies global date/filter state, KPI cards and navigation. Existing Odoo Graph, Pivot, List, Search, Form and read_group render aggregates/detail; add no charting library. Provider Reconciliation menu/data are reserved for an approved future extension.

Use the wireframe and interaction description in [SRS §5](SRS-AUBM-v0.1-Draft.md#5-analytics-工作台布局草案). Keep Date/Timezone, filters, metric/group-by and chart controls above KPIs/chart; show known subtotal, partial, pending and rate_missing explicitly. Admin-only User filters remain unavailable to ordinary users. Provider filters belong to the future reconciliation extension. Drill-down opens a permission-checked Odoo List/Form. Do not expose prompts, response bodies, Function arguments/results, uploaded files or business row contents.

All dashboard reads use server-side ORM/read_group under ACL/Record Rules. Hiding OWL controls is not security. CSV export follows the same access policy. A user cannot broaden scope by changing RPC parameters.

## 8. Security, privacy and audit

- Ordinary user: read only Usage Runs they initiated and their own budget; no write access to Usage, Response or Provider ledger.
- Admin: cross-user analytics, price and budget maintenance under the approved group; changes record actor and timestamp. Provider import is a future optional capability.
- Existing Odoo ACL/Record Rules remain the authorization mechanism; no replacement authorization model or Runtime permission gate.
- If the later Provider import/API extension is approved, its secret is held only in an approved secret/config mechanism; never return it to browser or LLM, and redact logs.
- Persist only Provider identifiers and aggregate operational facts needed for reconciliation. Exclude prompts, full outputs, full Function args/results, customer data, file bytes and Knowledge Manifest body.
- Review multi-company isolation, exports, CSV formula injection, deleted user/thread behavior, retention and Provider key access before implementation.

## 9. Error handling and consistency

| Failure | Required behavior |
|---|---|
| Run insert fails | Log safely and continue; Usage completeness is unavailable if no ledger exists. |
| Pending Response insert fails | Continue Provider call; log failure; do not claim complete ledger. |
| Final Response update fails | Continue task; retain pending row if present; do not fabricate Usage. |
| Worker killed after Provider accepted request | Pending row may remain; reconcile only by known Provider reference; unknown Usage remains unknown. |
| Main Odoo request rolls back | Independently committed Usage remains; logical Message ID may have no committed Message. |
| Duplicate Provider import | Idempotency key/source hash prevents duplicate bucket amounts. |
| Effective price missing | Usage remains visible; cost state is rate_missing. |
| Budget alert fails | Log/mark alert failure; never interrupt Runtime. |

Do not add a synthetic task-success or Usage-completeness validator. pending_verification is a truthful operational data status, not a task-success gate.

## 10. Test and validation design

### CC-01 automated component and integration tests

- Nullable Usage vs known zero; partial aggregates; Incomplete/failed responses and duplicate request sequence.
- Price effective-from/to boundaries, token price components, decimal arithmetic and rounding after currency decision.
- Idempotent Response update and Provider bucket import; cursor close/rollback on exceptions.
- Independent Usage commit survives task-cursor rollback and never commits task business changes.
- New Thread first task and existing Thread follow-up both produce independent ledger rows. Test the Thread-create/send visibility boundary, task rollback, worker/process termination after a pending request row is committed, and Thread deletion; usage facts must survive and Thread drill-down may simply be unavailable after deletion.
- Ledger write failure does not fail Runtime (stubbed boundary; no model call).
- Function count vs Hosted CI call vs session count semantics.

### CC-02 automated component and integration tests

- Every Response selects price from actual returned model and known billing conditions, not merely the configured model.
- Effective price revision yields a traceable estimate and leaves prior snapshot unchanged; weekly review metadata and model-switch price check are available.
- A missing rate leaves the task running and Usage intact; adding a later applicable rate can price the missing component while retaining the original rate_missing evidence.
- Partial task cost keeps known subtotals while marking missing lines pending/rate_missing; the approved budget basis uses known partial amounts without treating them as complete totals.
- Token price arithmetic prevents cached input from being double charged; currency and precision tests follow the approved currency decision.
- Price access and historical snapshot immutability are covered. Provider import/reconciliation tests belong to its separately approved post-launch extension.

### CC-03 automated integration plus final HVR

- RPC/ORM scope tests for ordinary user vs admin, including attempted scope expansion.
- Graph/Pivot/List/OWL filters, date boundary/timezone display, empty vs unavailable vs pending.
- One full HVR in the approved configured environment: end-to-end Usage capture, partial/complete price estimate, dashboard drill-down, budget adjustment/notification and the explicitly approved budget-submission policy. Provider reconciliation is not a release or HVR prerequisite. Separate security, technical, usage/cost accuracy and business acceptance. No pre-set cost/performance pass threshold absent decision.

## 11. Risks and open decisions

Open product choices are listed in [SRS §11](SRS-AUBM-v0.1-Draft.md#11-待决产品决策). Implementation depends on budget basis, currency/timezone, price ownership, alert policy, history backfill, admin group and retention. Provider reporting is optional and separately sequenced. Do not introduce a new-task budget deny/approval gate until PD-AUBM-01 is explicitly approved. Usage fact capture itself does not depend on those decisions.

## 12. Negative Architecture Principles review (NP-01–NP-33)

Reviewed against [ERP Agent Negative Architecture Principles v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md). This is a design review, not a runtime gate.

| Principle | AUBM disposition |
|---|---|
| NP-01 | Conforms: no local planner; existing LLM Runtime remains. |
| NP-02 | Conforms: no prebuilt task-specific execution path. |
| NP-03 | Conforms: ledger records facts; does not compensate for LLM reasoning. |
| NP-04 | Conforms: Manifest references only; no duplicate knowledge discovery. |
| NP-05 | Conforms: no prompt expansion to replace knowledge. |
| NP-06 | Conforms: no task-specific Skill. |
| NP-07 | Conforms: no new knowledge-management feature. |
| NP-08 | Conforms: no full business dataset/transcript in ledger. |
| NP-09 | Conforms: paginated ORM reporting; no fixed record cap. |
| NP-10 | Conforms: reuse ORM/read_group and native Odoo views. |
| NP-11 | Conforms: ledger separated from business mutations. |
| NP-12 | Conforms: no replacement data engine. |
| NP-13 | Conforms: aggregates computed from usage facts, not LLM computation. |
| NP-14 | Conforms: no intermediate orchestration layer. |
| NP-15 | Conforms: no business-result validator; only cost arithmetic and record semantics. |
| NP-16 | Conforms: technical Usage and business acceptance stay separate. |
| NP-17 | Conforms: no execution restrictions in current task. |
| NP-18 | Conforms: AUBM writes only operational records. |
| NP-19 | Conforms: native Odoo list/form/graph/pivot handle presentation. |
| NP-20 | Conforms: passive ledger around existing Runtime route. |
| NP-21 | Conforms: task failures do not become feature requirements. |
| NP-22 | Conforms: test requirements stay test artifacts. |
| NP-23 | Conforms: ledger/alert failure cannot block tasks. |
| NP-24 | Conforms: existing metrics/logging/ORM reused; only proven gaps added. |
| NP-25 | Conforms: component automation; full manual HVR at final integration. |
| NP-26 | Conforms: requested OWL shell only; no wider platform. |
| NP-27 | Conforms: architecture review is not runtime enforcement. |
| NP-28 | Conforms: Function semantics observed, not changed. |
| NP-29 | Conforms: no LLM tool exploration/hidden rule changes. |
| NP-30 | Conforms: operational Usage state is clarified without changing Function errors. |
| NP-31 | Conforms: no Local Data Workspace or forced materialization. |
| NP-32 | Conforms: native Odoo/OpenAI behaviors reviewed before attribution. |
| NP-33 | Conforms: official APIs and Odoo views reused; new rows address proven gaps. |

## 13. Revision history

| Version | Date | Change | Status |
|---|---|---|---|
| v0.1 | 2026-12-14 | Initial proposal refined after review: logical Thread/Message references, partial cost snapshots, price review/versioning and optional Provider reconciliation. | Frozen |
