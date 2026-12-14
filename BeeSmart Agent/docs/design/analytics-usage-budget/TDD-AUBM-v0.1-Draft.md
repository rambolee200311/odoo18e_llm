# BeeSmart Agent AUBM — Technical Design v0.1

| 属性 | 内容 |
|---|---|
| 文档编号 | TDD-AUBM |
| 版本 | v0.1 |
| 日期 | 2026-12-14 |
| 状态 | Frozen v0.1 技术基线（v0.1.2 实施澄清）；PD-AUBM-01/02/03/04/05/08/09/10/11 均于 2026-12-14 批准 |
| 输入 | [源码审查与差距分析](Source-Review-and-Gap-Analysis-AUBM-v0.1-Draft.md)、[SRS-AUBM](SRS-AUBM-v0.1-Draft.md) |

## 1. 技术目标与边界

使用现有 wd_agent Runtime、Odoo ORM/ACL/Record Rules、Odoo Graph/Pivot/List，实现可追溯的使用量、本地费用估算和用户月预算。OpenAI Usage/Costs reporting 为上线后的可选公司级核对增强。跨越任务事务保存 Usage，是新增持久化模型的关键技术理由。

不改造 Runtime 执行结构；不建设计费引擎、BI/图表平台、预算审批平台或独立队列。唯一获批的运行策略是在创建新任务后、首次 Responses 请求前检查用户当月预算：未设置预算不限制；已知消费达到/超过预算则拒绝这次新提交；运行中的任务继续执行；未知费用不影响判断。不得新增单任务额度、耗时或调用次数限制。费用按已知分项累加并另列完整度；未知值不归零。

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
| wd.agent.usage.run | One Runtime task: unique run_id, user/company, logical Thread ID and User Message ID, task kind, timestamps, model, task status, Usage completeness, totals/durations, Knowledge Manifest reference/hash, last known event, known USD cost subtotal and cost completeness | System-created/updated by Usage and pricing services; read-only in ordinary UI. Thread/Message remain logical references. |
| wd.agent.usage.response | One Responses request: Run, sequence, request/response timestamps, Response ID, actual model, status, elapsed ms, nullable Usage, Hosted CI refs and latest cost snapshot pointer | Unique (run_id, request_seq); create before Provider call, update after result. |
| wd.agent.price | Provider, model or tool code, billing condition, usage metric, price unit divisor, USD rate, effective dates, source URL, check time/user and revision number | Append-only revisions. The existing Odoo system administrators maintain records manually; no web crawler, scheduled job or new group. Used rate and source are copied into the cost line. |
| wd.agent.usage.cost.snapshot | One immutable calculation generation per Response; sequence, trigger, creation time, status, exact known subtotal and unrounded USD aggregate | New generations append when Usage finalizes or missing rates are recalculated; historical generations remain readable. Aggregation selects `response.latest_cost_snapshot_id` exactly once per Response; older generations never contribute to current Analytics/Spend or budget totals. |
| wd.agent.usage.cost.line | One snapshot component: Usage quantity/unit, pricing status, rate/revision/source/effective date, exact decimal calculation and unrounded USD numeric amount | Lines never edited or deleted; missing prices or Usage remain explicit. |
| wd.agent.usage.ci.session | One unique provider/container-reference SHA-256 with first observed Response and Run | SQL uniqueness key prevents charging one reused container more than once across Runs; the first persisted Response owns its single session charge. |
| wd.agent.usage.tool (optional) | Known Function and CI facts: kind, name/type, count, elapsed, CI container/session reference and known duration/tier | Store no full arguments/results or file contents. If aggregate counts suffice, omit this model; decide in CC-01 against SRS needs. |
| wd.agent.provider.cost.bucket (future optional) | If Provider reconciliation is approved later: aggregate bucket, source, line item, model, project/key/API source/user where supplied, amount/currency/quantity/unit, import ID and source hash | Not part of first-release CC-01/02/03. If later approved, admin/import service only; idempotent source key; no fabricated end-user/task association. |
| wd.agent.budget | User, month key, immutable initial USD limit, company and timestamps | Unique user/company/Amsterdam month. Current limit = initial limit + append-only signed adjustments; exact Decimal strings are authoritative. No budget means no submission restriction. |
| wd.agent.budget.adjustment | Budget, signed delta, required reason, actor, timestamp | Append-only. Admin additions change remaining amount; new task resumes only when exact remaining amount > 0. |
| wd.agent.budget.alert | Budget, threshold 80/100, fired timestamp, delivery status | Unique budget/threshold; one in-app reminder per threshold and month. Historical repricing of a closed month does not send a live alert. |

Usage Run stores the numeric Odoo user/company IDs and logical Thread/Message IDs. Only user/company identities are relational fields; Thread/Message are not foreign keys and have no cascade behavior. A drill-down resolves a Thread or Message only if it still exists and the requesting user is allowed to access it. Each Response relates to the Run. Provider Response ID is indexed for trace lookup, not an authorization capability. Knowledge linkage stores only the existing Manifest ID/hash and version references; no knowledge body or transcript is copied.

### 3.1 Usage status semantics

- task_status records execution outcome (running, completed, incomplete, failed, interrupted/unknown), independently of Usage completeness.
- usage_status is complete, partial, pending_verification or unavailable. Task success never implies Usage completeness.
- Per-field counters are nullable. A missing final Response or missing Usage produces null and a reason/time marker, not zero.
- A known Provider count of zero is numeric 0 with usage_received=true and source evidence.
- Each charge component is known, pending_usage, rate_missing or not_applicable. A Run stores the sum of known components and a separate completeness state; an unknown CI/session component does not erase known token cost. Under approved PD-AUBM-02, known partial subtotals count as internal consumption and the missing remainder remains explicit.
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

For each Response, select the rate by the model actually returned by the Provider, observed billable conditions and Response timestamp. Response timestamps are stored in Odoo's UTC convention; convert to `Europe/Amsterdam` to select the inclusive `valid_from` / `valid_to` business date. Price rows and all internal estimates use USD; do not perform currency conversion.

Calculate each line with decimal arithmetic from the captured integer Usage quantity and the price revision's rate/unit divisor. Preserve the applied rate, quantity, unit, source, revision, exact decimal amount and an unrounded numeric USD projection. The exact decimal string is authoritative; amount projections are for Odoo display/query compatibility. Sum exact decimal Response lines into snapshots and Run known subtotals; currency display formatting is the only place that rounds to USD's display precision. Never round an individual Response to cents before summing.

For Responses Usage that reports cache-write tokens, treat both cached reads and cache writes as components of total Input. Calculate uncached Input as `Input Tokens - Cached Input Tokens - Cache Write Input Tokens` only when all three counts are known and their component sum does not exceed total Input. Price the uncached, cached-read and cache-write quantities as separate lines; never price any component again on top of the full Input quantity. If a breakdown is missing, keep the uncached remainder pending and retain only independently known components; if known components exceed total Input, mark the inconsistent input split pending rather than billing a negative or duplicated amount. Cache-write and Output are separate priced lines only when returned Usage and an applicable rate exist. Reasoning tokens are not charged as a second copy of Output unless an approved schedule defines an independent billable metric.

If cached tokens are included in total input, split the total into cached and uncached portions for pricing; do not charge the cached portion again on top of the full input total. Follow the selected model's published/contract price definitions rather than assuming every token category has a separate rate.

Hosted CI cost uses only observed container references and an effective `hosted_ci_session` rate. The unique key is `(provider, SHA-256(container_ref))` across local Usage Responses; the raw reference is not copied to the claim record. A new reference creates one session claim; the earliest persisted Response that reports it owns the charge. Later Responses that reuse the reference receive a `duplicate_session` zero-charge line. An observed reference is sufficient evidence even if call count is zero or unavailable; absent a reference, a positive/unknown CI call count remains pending and does not imply a session. Function Calls remain usage metrics and are not charged in this CC.

Price revisions are effective-dated and immutable; a later `valid_from` revision supersedes the earlier revision for dates on or after its start without rewriting the earlier row. `valid_to`, when supplied, is an inclusive expiry; an expired latest revision does not fall back to an older rate. Historical estimates copy the price revision and Usage facts. If no price applies, persist Usage and mark that component `rate_missing` without interrupting Runtime. An administrator can run a targeted missing-rate recalculation after adding a revision. It appends a new snapshot generation and leaves the original `rate_missing` lines unchanged. Modify pricing code only if a new pricing mechanism cannot be represented by the existing price structure.

Analytics and budget aggregation use the exact decimal amounts stored in the selected latest Response snapshots. The numeric Float values are display/query projections only and must not be the source of budget consumption or exact currency totals. A missing-rate recalculation retains the original Response timestamp and Europe/Amsterdam business date; it may create a later audit snapshot, but it does not move consumption to the recalculation month.

PD-AUBM-02/03/04/05 are approved: local Response Usage × effective rate, USD/no conversion, `Europe/Amsterdam` business dates with UTC storage, and manual maintenance by existing system administrators with per-revision source/check time/checker. The Price Catalog uses `base.group_system` and the existing administrators add revisions; revision values cannot be edited or deleted. Tax, discounts and financial postings are not defined or included. Budget rejection/reminder policy and administrator cross-user analytics remain outside CC-02.

The native Price Catalog form provides an administrator action to append recalculation snapshots for components that were previously `rate_missing`. This action is manual; it adds no Cron or Runtime gate.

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
- Cross-user Usage/Spend, budget and adjustment access reuses `base.group_system`; ordinary users are fixed to their own data. No new permission group.
- Long-term retention applies to Usage, cost snapshots, price revisions, budgets, adjustments and alert records; no new automatic deletion mechanism.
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
| Budget alert fails | Log/mark alert failure; never interrupt Runtime. The approved new-task check only applies to a fresh submission before Responses starts. |

Do not add a synthetic task-success or Usage-completeness validator. pending_verification is a truthful operational data status, not a task-success gate.

## 10. Test and validation design

### CC-01 automated component and integration tests

- Nullable Usage vs known zero; partial aggregates; Incomplete/failed responses and duplicate request sequence.
- Price effective-from/to boundaries in `Europe/Amsterdam`, USD component arithmetic, unrounded aggregation and immutable generations.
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
- Token price arithmetic prevents cached input from being double charged; USD decimal precision is retained through aggregation.
- A reused Hosted CI container reference is charged once across Runs; subsequent references are recorded as duplicate/no-charge.
- Price access and historical snapshot immutability are covered. Provider import/reconciliation tests belong to its separately approved post-launch extension.

### CC-03 automated integration plus final HVR

- RPC/ORM scope tests for ordinary user vs admin, including attempted scope expansion.
- Graph/Pivot/List/OWL filters, date boundary/timezone display, empty vs unavailable vs pending.
- Every Response contributes exactly one selected cost generation even when it has several preserved history snapshots; L1/L2 aggregate assertions compare against the authoritative exact decimal total.
- `rate_missing` recalculation keeps the original Response business month for Analytics and budget consumption while retaining the recalculation timestamp as audit evidence.
- The budget check uses only a configured current-month budget and exact known local consumption; absent budgets and unknown/missing rates do not deny. Known consumption `>=` limit denies a fresh submission only; running Tasks continue; admin top-up restores submission when remaining is `> 0`.
- 80%/100% in-app alerts are idempotent per user/month/threshold; recalculation of a closed month cannot emit a live alert.
- `base.group_system` manages cross-user operations; ordinary-user RPC, List, Pivot, Graph, exports and OWL calls remain scoped to own data. No new group.
- Append-only budget adjustments and long-term retention are covered; no automated deletion job is added.
- A real Hosted CI HVR records observed Usage and container references, bills each unique reference once across Responses/Runs, preserves known token costs, and explicitly marks missing rate/reference costs pending. No CI call count is substituted for a session.
- One full HVR in the approved local Docker environment: end-to-end Usage capture, partial/complete price estimate, dashboard drill-down, budget adjustment/notification and approved budget-submission policy. Provider reconciliation is not a release or HVR prerequisite. Separate Security, Technical Delivery, Usage/Cost Accuracy and Business Acceptance. No pre-set cost/performance pass threshold absent decision.

## 11. Risks and open decisions

PD-AUBM-01/02/03/04/05/08/09/10/11 are approved and recorded in [SRS §11](SRS-AUBM-v0.1-Draft.md#11-产品决策记录). PD-AUBM-06/07 Provider reconciliation/Project remain outside this CC by user direction. The one approved new-task budget rule is a monthly economic policy, not a per-task resource limit, approval workflow or in-flight cancellation mechanism.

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
| NP-17 | Conforms within approved scope: no Worker/compute-method restriction; the only new-task rule is the explicitly approved monthly budget policy, with no in-flight cancellation or per-task cap. |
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
| v0.1.1 | 2026-12-14 | Recorded approved USD/precision, Amsterdam/UTC, local partial consumption and administrator price-maintenance decisions; clarified CI container de-duplication and exact calculation snapshots. | Superseded by v0.1.2 |
| v0.1.2 | 2026-12-14 | CC-AUBM-03 integration review makes Cache Write Input an explicit subset in the Input decomposition and defines pending treatment when its breakdown is missing or inconsistent. | Frozen implementation clarification; see CC-AUBM-03 IHR/ATR |
