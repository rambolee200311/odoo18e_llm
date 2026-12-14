# BeeSmart Agent AUBM — 源码审查与能力差距分析 v0.1

| 属性 | 内容 |
|---|---|
| 项目 | Analytics, Usage & Budget Management（AUBM） |
| 日期 | 2026-12-14 |
| 状态 | Frozen v0.1；源码审查结论按本次评审归档 |
| 审查范围 | `wd_agent` 当前源码、主 SRS/TDD/Implementation Plan、四份核心架构治理文件及 OpenAI 官方 Platform/API 资料 |
| 本轮边界 | 只读源码审查与设计；未修改产品代码，未启动 Docker/Odoo，未调用 OpenAI Usage/Costs API |

## 1. 结论摘要

现有 Runtime 已采集 Responses 聚合 Usage，并以脱敏事务外 JSON 日志保留请求、Function、失败及执行链路。但这尚不是可供普通用户和管理员查询的用量台账：逐 Response 数据不独立持久化；`run_id` 只存在于 Runtime 日志及 Knowledge Manifest；Assistant Message 的 `usage_json` 是任务级聚合，且跟随 HTTP 数据库事务。模型成本价目、价格生效历史、用户预算、预算变更及 Spend/Analytics 界面均未发现。

OpenAI 官方 Platform 区分 Usage 与 Spend。其 Usage/Costs Reporting API 可用于 Provider 组织级或项目级核对，但返回按时间桶及项目、模型、API Key、line item 等维度聚合的数据，不能反向恢复 BeeSmart Thread、单次 Task 或 Knowledge Manifest。Hosted Code Interpreter 的 API Usage 端点可返回项目/时间桶级 session 数；计费单位是容器 session/时长档位，不应把一次 `code_interpreter_call` 当作一次可直接计价的 session。

最小方案是在现有 `wd_agent` 中增加独立于任务主事务提交的 Usage Run/Response 记录、有效期价目数据、月度预算/调整记录；Provider 汇总核对列为首期后的可选增强；按现有 Odoo ORM/ACL/Record Rules 管理；OWL 仅作为 Analysis 工作台壳层，复用 Odoo Graph/Pivot/List。Usage 记录失败不得阻断任务；无最终 Usage 的请求保持待核实，不计为零，也不得因预算超额中断正在执行的任务。

## 2. 审查依据与来源

### 2.1 仓库治理及产品基线

- [ARCHIVE-INDEX](../../archive/ARCHIVE-INDEX.md) 指定四份核心架构治理文件：架构设计思想 v1.2、建设与验证指南 v1.1、负向架构设计原则 v1.3、Security Policy v1.4。
- [BeeSmart Agent SRS v1.0](../../SRS-BeeSmart-Agent-v1.0.md) 已把 Token/耗时/工具/执行失败诊断列入产品能力，但不含计费或预算管理。
- [BeeSmart Agent TDD v1.0](../BeeSmart-Agent-TDD-v1.0.md) 定义事务外 Runtime 日志和日志失败不阻断任务；现有记录是诊断日志，不是 Odoo 可查询的运营台账。
- [BeeSmart Agent Implementation Plan v1.0](../BeeSmart-Agent-Implementation-Plan-v1.0.md) 以增量 CC、组件自动化/集成测试和最终完整用户任务验收为建设节奏。
- [ERP Agent Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md) 将用户消费预算作为独立运营管理事项，要求不以单次 Token 上限替代周期预算管理；已归档的 Agent Object/API 授权路径保持不变。

### 2.2 当前 OpenAI Platform/API 参考

- OpenAI Platform 的官方 [Usage 与 Spend Analytics 使用说明](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)说明了 Analytics > Usage/Spend、日期范围、API source、API key、Model、User、Project、Metrics、Group by、Line item、表格分解及 CSV 导出等实际工作台行为。当前 Usage 页面入口为 [platform.openai.com/analytics/usage](https://platform.openai.com/analytics/usage)。
- 官方 [Usage Completions API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/completions)提供按时间桶统计的 input/cached/cache-write/output tokens、模型请求数、Project/User/API Key/Model 等 Provider 维度；它不是逐 Response/Thread API。
- 官方 [Code Interpreter Sessions Usage API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/code_interpreter_sessions)按时间桶和 Project 返回 `num_sessions`，没有 Odoo 用户、Thread 或 Task 字段。
- 官方 [Costs API](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/costs)返回金额、币种、line item、模型、数量和计价单位等账单汇总；目前 Costs 时间桶为每日，支持 Project、User、API Key、API source、line item 等分组，仍不提供 Response ID、Thread ID 或 Skill ID。
- [Responses API 参考](https://developers.openai.com/api/reference/cli/resources/responses/methods/create)展示 Response 内含 `usage`，且可包含 cached input、cache-write 和 reasoning-token 分项；[Usage/Cost Dashboard 说明](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)指出最终核对应比较同一 project/model/time window 的 Usage 与 Spend。
- OpenAI [API Pricing](https://platform.openai.com/pricing/)公开模型 Token 与工具价格。Code Interpreter 通过 Hosted container/session 计价；官方 [Code Interpreter 指南](https://developers.openai.com/api/docs/guides/tools-code-interpreter)说明 Auto container 可在后续调用中复用，故 CI call 次数不等于容器 session 数或最终金额。
- Admin Usage/Costs reporting 需要组织级 Admin API reporting access。应用当前 Runtime API Key 是推理凭证，不可默认视为拥有 Usage/Costs 读取权限。

### 2.3 源码证据索引

以下结论来自工作区当前源码静态审查；链接行号定位到本次核对的实现段落：

- [Runtime run_turn 与 Usage 聚合](../../../wd_agent/models/agent_runtime.py#L229)：创建 run_id、执行 Responses 循环、统计 Function Call，并对 nullable Usage 以 0 累加。
- [Responses 请求及事务外事件](../../../wd_agent/models/agent_runtime.py#L615)：请求开始事件、request_seq、stream、Response 完成/失败日志及 Hosted CI 信号。
- [response_usage 与 JSON 日志 flush](../../../wd_agent/models/runtime_logging.py#L76)：Usage 字段提取、缺失时 None 语义、sanitize 和 logger handler flush。
- [send Controller 与主事务提交](../../../wd_agent/controllers/main.py#L160)：在请求 Cursor 中创建消息，运行 Runtime，保存 Assistant 聚合 usage_json 并提交；常规异常路径写失败消息后提交。
- [Message 持久字段](../../../wd_agent/models/agent_message.py#L32)：Knowledge Manifest、附件、最后 Response ID、Model 和 usage_json。
- [Thread 所有者和 Conversation 关联](../../../wd_agent/models/agent_thread.py#L26)：Odoo user/company、Message relation 与 OpenAI Conversation ID。
- [Knowledge Manifest 生成及 Run 关联](../../../wd_agent/models/agent_runtime.py#L2003)：Manifest 保存 Thread/Message/Run 标识、知识条目版本与 hash；该 JSON 不构成独立 Run ORM 行。

## 3. 当前源码执行与持久化链

### 3.1 关联关系

```text
Odoo User ── owns ── wd.agent.thread ── has ── wd.agent.message
                              │                        │
                              │                        ├─ user message: prompt / attachments / knowledge_manifest_json
                              │                        └─ assistant message: last provider_response_id / model_id / usage_json
                              └─ openai_conversation_id

Runtime run_id ── currently only in transaction-independent runtime events
                 and the message's Knowledge Manifest; no dedicated Run ORM record

Response request_seq / Response ID / function sequence / CI output
                 ── primarily in runtime logs; not normalized as persistent records
```

`wd.agent.thread` 保存 Odoo owner、company、messages 与 OpenAI Conversation ID。`wd.agent.message` 保存 role/body、knowledge mode/selection、Knowledge Manifest、附件、最后一个 `provider_response_id`、`model_id` 与 `usage_json`。Manifest 包含当前 Run 的 Thread/Message/Run 标识及知识版本/哈希，但没有直接的 Run relation。

### 3.2 已有 Usage 数据

| 数据 | 当前来源 | 当前保存位置 | 可用粒度 / 限制 |
|---|---|---|---|
| Input/Output/Cached Input Tokens | `response.usage` | Response 完成日志；全任务累加后写 Assistant Message `usage_json` | Message 任务聚合；没有逐 Response ORM 行。Cached usage 未知时 `response_usage()` 返回 `None`，Runtime 聚合以 `or 0` 累加，未保留 unknown 语义。 |
| Responses 数量 | `run_turn()` 请求循环 | Task `usage_json`、Runtime task event | 只有聚合数，无独立 Run 记录。 |
| Function Calls | Response output 中 `function_call` item 数 | Task `usage_json`; 每次调用的状态/名称/参数摘要/结果或异常/耗时另记 Runtime 日志 | Message 聚合数与详细日志分离；数据库没有逐 Function 记录。 |
| Hosted Code Interpreter | Response stream/output item 与 CI 输出 | 事务外 Runtime 事件/Response output 日志、SSE UI 状态 | `usage_json` 未保存 CI call 数、container session 数、容器 tier 或可计价时长；Runtime UI 事件在每个 Response 内只发一次 running/completed 指示。 |
| 执行耗时 | Runtime monotonic timer、HTTP request timer、逐 Function timer | Task `usage_json` 或 Runtime 日志 | 成功/Incomplete task 有 Runtime/HTTP 聚合；逐 Response/Function 时间主要留在日志。 |
| 任务状态 | Runtime `complete/incomplete` 和 Controller SSE `done` | Assistant 文本/Incomplete 的 `usage_json.response_status`、Runtime 日志 | Completed 状态未统一进 `usage_json`; Failed Assistant Message 通常无 `usage_json`; 硬 Worker 终止可能没有终态。 |
| 价格/金额/预算 | 未发现 | 无持久模型、价目、账单核对或预算记录 | 不支持 Spend/Budgets。 |

### 3.3 事务回滚、超时和 Usage 缺口

`/wd_agent/send` 在同一请求 Cursor 中创建 User Message/附件、运行 Runtime，再提交 Assistant Message、输出附件和聚合 Usage。正常 Runtime 异常分支会创建失败 Assistant Message 后提交；若 Odoo HTTP Worker 被强制终止，Controller 的 Python 异常处理不一定执行，主事务内的新消息或聚合 Usage 可能回滚。

`runtime_logging.py` 的 JSON 事件经独立 logger flush，不依赖 ORM 主事务；这能保留已输出的 `task_started`、`responses_request_started`、Response 完成/Incomplete、Function 和 task终态事件。若 Worker 在请求中途被强杀，日志可能只有请求开始记录，缺少最终 Response ID/Usage/终态；该情况无法从现有记录中断言 Token 或成本为 0。日志还受文件保存、保留期、搜索能力与字段脱敏限制，不能代替产品内 Usage Ledger。

缺失 Usage 的确切问题是：Response-level `usage=None` 会进入 `response_usage()` 的 null 返回值，但 `run_turn()` 用 `(value or 0)` 累加，丢失未知标记。必须在新增 Usage Ledger 中按 Response 保存 nullable 原始计数，并将 no-final-usage 行标为“待核实”；不要把旧 `usage_json` 聚合的 0 自动解释为实耗为零。

### 3.4 Thread 与 Message 的独立关联边界

当前 send Controller 在独立 request cursor 中按 thread_id 读取已有 Thread，再创建本轮 User Message 并调用 Runtime；Message 和最后的 Assistant Message 跟随该任务事务。Thread 本身正常路径由前序交互建立，但 Usage 写入不能假设 Message 在独立 Usage cursor 中可见，也不能依赖 Thread/Message 的外键或删除级联。首期 Usage Run 对 Thread ID 和 Message ID 存逻辑整数，不建外键；测试覆盖新 Thread 首次任务、已有 Thread、主事务回滚、Worker 终止以及后续 Thread 删除。删除后保留 Usage，若原 Thread 已不存在则只禁用关联跳转。

## 4. Hosted CI 计价与 Provider 对账适用性

1. `function_call_count` 是 Agent 工具使用指标；Function Calls 不按调用数自动产生独立费用。实际 Provider 计价若有相应 line item，应以有效价格表或 OpenAI Costs line item 为准；不可额外人为计次收费。
2. Code Interpreter 的可观测 call 数与付费 container session 数是不同口径。Hosted CI Auto container 可能被后续调用复用，Provider 公开的 Code Interpreter Usage API只给时间桶/Project `num_sessions`；因此不能仅用本地 CI 调用次数乘“每次调用价格”核算真实费用。
3. OpenAI Usage API 用于细化 token/request/session 数；Costs API 用于 Provider 汇总金额及账单 line item。二者均不足以恢复每个 BeeSmart Thread/Task/Skill 的实际账单金额。
4. 当前 Runtime 使用一个管理员配置的服务端 API Key，没有观察到每次 Responses 请求带入 Odoo 用户 ID、Thread ID、Task ID 或 Skill ID 的 Provider metadata。即使 Provider 汇总允许按 Provider User 分组，该值也不能未经映射认作 Odoo `res.users`。
5. 首期以本地逐 Response Usage 和生效价格形成 Odoo 用户/任务的 Local Estimate；公司级 Provider Actual/Costs 核对作为后续可选增强。若接入，按共同可用的 Organization/Project/API key/Model/Line item/UTC date 核对，将差额标为未分摊/待解释，不把 Provider 汇总按比例分配到用户或 Task。
6. 若组织无法提供专用 Project/API Key 或只读 Admin reporting key，可使用 OpenAI Dashboard CSV 导入做定期核对。自动 API 同步所需 Admin Key 权限、归属和密钥存储须先审批；当前模型推理 API Key 不自动复用为 Admin Key。

## 5. Analytics 工作台参考与布局

布局参照 OpenAI Platform Analytics 的真实 Usage/Spend 分区、日期范围、Filter、Metrics、Group by、线图/柱图、数据表、capability drill-down 和 CSV 导出；用户查看自己的数据，管理员切换 Organization-wide/User scope。OpenAI 以 UTC 展示且最近数据可能延迟；BeeSmart 的 AUBM 时间区域和预算周期仍需审批。

```text
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ BeeSmart Agent Analytics                       [Usage] [Spend] [Budgets]        [Export ▾] │
│ Period [This month ▾]  From [____] To [____]   Timezone [Pending decision]      [Refresh]  │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ Filters: [User*] [Model] [Thread] [Task] [Skill/Version] [Status]       (*Admin only)       │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ Responses     Input tokens     Cached input     Output tokens    Function Calls   Hosted CI │
│ [count]       [count]           [count]          [count]          [count]          [count]   │
│ Local Estimate: known subtotal / complete | partial    Pending items / rate missing        │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ Metric [Spend ▾]   Group by [Day ▾]   [Line] [Bar]   Include [Known] [Pending] [Unknown]    │
│                                                                                            │
│                           Odoo Graph View / chart                                          │
│ Daily active users | Tasks/user | Average task cost/time | Model cost | Cached ratio      │
│                                                                                            │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ [Usage Records] [Responses] [Budget Adjustments]                                            │
│ Date | User | Model | Thread | Task | Skill Version | State | Tokens | Functions | CI | Cost│
│ ... pageable Odoo List / Pivot drill-down; no prompt or response body in analytics          │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

`* User` filter and cross-user drill-down are visible only to the existing Odoo system administrator group (proposed; confirm). Ordinary users have a fixed “My usage / My budget” scope. The OWL action is a shell for global filters, KPIs and navigation; chart/table rendering should reuse Odoo Graph, Pivot, List, Search and `read_group`, not add a charting engine.

首期 Analytics 还应提供每日活跃用户、每用户任务数、平均任务费用/耗时、模型费用分布、Cached Input 比例、Skill 使用次数、Skill 关联任务费用及失败/中断任务的已知费用。Skill 关联费用是非加总维度；多 Skill Task 不可重复计入全局总费用，相关性也不能解释为因果效果。

首期 Analytics 按 OpenAI Usage 页面模式采用日期、Filters、Metrics、Group by、图表和明细 drill-down，但展示本地 Usage 与本地价格估算，不引入 Provider Actual/Reconciliation 依赖。后续如批准该增强，再增加 Provider scope 和对账差额。Skill 使用次数和关联费用为非加总维度；多 Skill Task 不重复计入全局费用，不能以相关性推断因果。

## 6. 能力差距分类

| 分类 | 差距 | 方案方向 |
|---|---|---|
| KEEP | Thread/Message/Conversation、Runtime Response loop、响应/工具脱敏日志、Knowledge Manifest、Odoo ORM、现有 Graph/Pivot/List、现有 Odoo 事务机制 | 兼容保留；不复制完整业务输入/输出到运营账本。 |
| IMPROVE | Usage null→0 丢失、Response-level Usage 不持久化、Status/Hosted CI 缺失、`run_id` 无 ORM 行、Usage Message 记录依赖主事务 | 在既有 Runtime 调用点写入轻量、独立提交 Usage Run/Response 台账；失败非阻断，未确认状态明确显示。 |
| ADD | 价目与历史生效版本、逐 Response 估算成本、月度预算及调整、AUBM ACL/Record Rules、OWL Analytics shell 和提醒记录 | 限于 `wd_agent` 模块及 Odoo 原生模型/视图，分 CC 建设。 |
| REVIEW | 后续 Provider Admin Key/CSV 对账途径、预算提醒渠道、预算不足的新任务策略、CC-03 跨用户运营数据管理员范围及留存期限 | 由用户决定，未批准前不实现对应假设。 |
| DEFER | 客户收费、开票、财务过账、provider 成本自动摊派到每个 Odoo user/Thread/Task、预算超额时自动中断 Runtime、单次任务硬额度、外部 BI/计费引擎 | 明确不纳入 AUBM。 |

## 7. 初始架构建议及后续批准结果

采用的首期最小设计基线：逐 Task 与逐 Response 分层留存；写入使用独立 Odoo 数据库 Cursor/事务，不提交主业务 Cursor；Thread/Message 仅保留逻辑 ID，避免关联对象事务可见性和删除级联；新台账事实由系统维护，禁止普通用户改写；既有日志继续用作诊断，不新建日志平台；价格以有效区间和不可变历史版本维护，每周核对官网价格，新增或切换模型时校验价格；每个 Response 按实际返回模型匹配有效价格。本地 Usage × 有效价格作为用户/任务成本估算，已知分项形成部分小计，缺价保留 rate_missing 并允许后补；Provider 公司级对账不作为首期依赖，预算新任务策略仍待用户决策。用户已批准 PD-AUBM-02/03/04/05 与 PD-AUBM-09，详见 [决策记录](../../implementation/CC-AUBM-02/Decision-Record.md)。

PD-AUBM-02/03/04/05 与 PD-AUBM-09 已批准，具体价格及消费口径见 [CC-AUBM-02 决策记录](../../implementation/CC-AUBM-02/Decision-Record.md)。PD-AUBM-01/08/10/11 随后于 2026-12-14 批准，CC-AUBM-03 现按批准的月预算新任务策略、80%/100% 站内提醒、`base.group_system` 跨用户管理与长期留存实施；决策细节见 [CC-AUBM-03 决策记录](../../implementation/CC-AUBM-03/Decision-Record.md)。Provider 对账 PD-AUBM-06/07 仍明确不属于本项目范围。此处源码差距仍代表本报告最初静态审查时的发现，后续实现状态见 CC-AUBM-03 IHR/ATR。

## 8. 审查边界

此次为源码与公开官方资料审查。未查询本地数据库中历史 `usage_json` 数量、当前配置 Project/API Key 的 Provider 权限/归属或真实账单，因此不报告历史金额、数据库规模、当前项目的结算币种或 API 可访问性。产品运行、Usage API/Costs API 请求、价格导入和代码更改均未发生。

## 9. 修订记录

| 版本 | 日期 | 变更 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-14 | 吸收设计评审：Thread/Message 生命周期风险、部分费用统计、首期范围、价格核验和新增 Analytics 指标。 | Frozen |
| v0.1.1 | 2026-12-14 | 补记 PD-AUBM-02/03/04/05 和 PD-AUBM-09 已批准；列明仍待用户决策的事项。 | Frozen |
| v0.1.2 | 2026-12-14 | 补记 CC-AUBM-03 的 PD-AUBM-01/08/10/11 已批准，指向正式决策记录并注明源码审查的历史时点。 | Frozen for implementation |
