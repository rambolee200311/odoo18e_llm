# BeeSmart Agent Analytics, Usage & Budget Management — SRS v0.1

| 属性 | 内容 |
|---|---|
| 文档编号 | SRS-AUBM |
| 版本 | v0.1 |
| 日期 | 2026-12-14 |
| 产品 | BeeSmart Agent / `wd_agent` |
| 状态 | Frozen v0.1（v0.1.3 实施澄清）；PD-AUBM-01/02/03/04/05/08/09/10/11 均于 2026-12-14 批准 |
| 基线 | BeeSmart Agent SRS v1.0 Frozen；ERP Agent Security Policy v1.4 |

## 1. 产品目标

在 BeeSmart Agent 内建设企业内部 AI 用量、费用、预算和运营分析能力。普通用户查看自己的 Responses/Token/Function/Hosted CI 使用量、估算费用及月预算；管理员查看全部用户数据、有效价目和预算调整。Provider 公司账单核对作为后续可选增强。

计费和预算用于企业内部成本核算和用量提醒，不涉及客户收费、发票、会计过账或财务核算。Usage 事实与业务任务结果分离：任务成功、失败、Incomplete、超时、Worker 终止或主事务回滚都不决定已经取得的 Usage 是否保存。

## 2. 范围

### 2.1 纳入

- 每次用户 Task/Runtime Run 与每个 Responses 请求的持久 Usage 记录：状态、模型、时间、耗时、Input、Cached Input、Output、可用的其他 Provider Token 明细、Function Calls、Hosted CI Calls/Sessions、用户及 Thread/Task/Response 关联。
- 无最终 Provider Usage 的请求以待核实状态保存；未知计数和价格不置为零。
- 使用有效日期价目，根据实际已知 Usage 计算可追溯的内部成本估算；历史价目和已生成的费用快照可追溯。
- 第一阶段以本地逐 Response Usage × 有效价格计算 Odoo 用户/任务的内部费用。OpenAI Organization Usage/Costs 导入与 Provider 公司成本核对作为上线后的可选增强，不是 Analytics、Pricing 或 Budget 的上线依赖；不虚构单个 Thread/Task/Odoo User 的实际 Provider 费用。
- Analytics/Usage/Spend OWL 图形化工作台，支持日期、用户、模型、Thread、Task、Skill/版本筛选与统计；用户只能看自己，管理员可查看全部用户。
- 月度用户预算、消费口径、剩余额、追加/调整历史和预算提醒；有预算且已知月消费达到/超过额度时暂停新任务提交，运行中的任务继续执行；未知费用不触发拒绝。
- Odoo 原生 List、Form、Graph、Pivot、Search、ORM/read_group、ACL/Record Rules；OWL 只承担组合工作台交互。

### 2.2 不纳入

- 单个 Task 的 Token、费用、Response 或 Function 次数上限。
- 执行过程中因预算达到/超出额度而取消、终止或限制当前 Task。
- 超出已批准策略的单任务限额、运行中止或基于未知费用的预算门禁。
- 客户 Charge、财务开票、会计凭证、应收应付或通用计费引擎。
- 不能由 Provider 明细支持的用户/Thread/Task/Skill 实际账单摊派。
- 独立日志、告警、任务编排、图表、数据仓库或 BI 平台。
- 改变 Agent Runtime 工具选择/执行架构、Prompt、Mapping、Skill、模型策略或 Agent Security 授权路径。

## 3. 设计原则与术语

| 术语 | 定义 |
|---|---|
| Task / Run | 一次由 Odoo 用户提交的 Agent 用户任务，在现有 Runtime 中由一个 `run_id` 标识；同一 Task 可有多个 Responses 和工具调用。 |
| Response Request | 同一 Run 中一笔 Responses API 请求。Response Usage 是逐请求事实；不能只存 Run 聚合值。 |
| Usage Ledger | Odoo 内按 Task/Response 保存的运行及消费事实；与 Runtime 主业务事务独立提交。 |
| Local Attributed Estimate | 用本地逐 Response Usage、Tool 计量及生效价目计算后分配给 Odoo User 的内部估算成本。 |
| Provider Actual Spend | OpenAI Usage/Costs reporting 或 CSV 返回的 Provider 汇总 Usage/Cost，按其实际可提供的日桶/项目/模型/API Key/line item 分组。 |
| Pending Verification | 任务/请求已开始或发生外部调用，但尚未取得/保存最终 Usage；未知计数/金额不能解释为 0。已知费用行仍保留并汇总为已知小计。 |
| Effective Price | 带 `valid_from`/`valid_to`、币种、计价单位和来源的历史价目版本；被使用的行不原地改写。 |

每个价格/计量分项分别标记 known、pending 或 rate_missing。任务/Run 显示已知费用小计和费用完整度（complete/partial/pending）；某一个 CI session 或 Token 分项未知，不抹掉其他已知分项。未核实部分继续显示待核实，已知小计不得伪装成完整任务总额。Provider 日账单如未来接入，单独标记 provider_actual，不混入本地估算。

## 4. 功能需求

### 4.1 Usage 捕获

| ID | 需求 |
|---|---|
| FR-AUBM-01 | 每个 Task 开始时建立可独立提交的 Usage Run 记录，至少含 `run_id`、发起用户、公司、逻辑 Thread ID、逻辑 User Message ID、开始时间、模型配置、Knowledge Manifest ID/哈希及 Task 类型（正常任务/Create Skill 等）。Thread/Message ID 不以外键约束 Usage Run；Run 关联不能依赖最终 Assistant Message 是否成功保存。 |
| FR-AUBM-02 | 每次 Responses 调用在发起前保存 Response Request 行；完成、Incomplete、失败或中断时分别记录 Response ID、实际模型、Provider 状态、耗时、Usage 获取状态及 Usage 原值。请求顺序唯一、重试/重复事件可幂等处理。 |
| FR-AUBM-03 | 对 Provider 返回的 Usage 记录 Input、Cached Input、Output 和其实际返回的其他可计价 token 分类（如 cache write/reasoning）；实际没有提供的值存为 null/unknown，不自行推算或混成 0。Cached Input 与 Cache Write Input 均是 Input 总数的组成部分。仅在 Input、Cached Input、Cache Write Input 均已知且分类总数不超过 Input 时，才按 `uncached = Input - Cached - Cache Write` 拆分计价；任何已知分类都不得在完整 Input 之外重复相加。分类缺失或矛盾时，保留可独立计算的分项，并将不能确定的分项标记 pending。 |
| FR-AUBM-04 | 记录每个 Response 产生的 Function Call 数及已知成功/失败数；记录 Hosted Code Interpreter call 数和可取得的 container/session ID、memory tier、时长等。区分 CI call count 与 container session count。未取得某指标时显示未知/待核实。 |
| FR-AUBM-05 | 保存 Runtime/HTTP 总耗时及逐 Response 请求耗时。已完成任务的最终状态不能覆盖单次 Response 的失败/Incomplete 状态。 |
| FR-AUBM-06 | Task 状态与 Usage 完整状态分开。任务失败不删除已知 Response Usage；任务成功不等于价格已知。没有终态 Usage 的请求必须呈现 Pending Verification。 |
| FR-AUBM-07 | Usage 数据写入不得依赖 Agent 主请求 Cursor 的提交；主事务回滚时已写入的 Usage Run/Response 仍存在。Usage 保存失败必须走现有诊断回退并继续业务任务，不能成为 Runtime 门禁；记录缺口不得伪标成功。 |
| FR-AUBM-08 | Usage Run 可按 Odoo User、逻辑 Thread ID、Task、Model、Response、Manifest Knowledge Document/Version 查询。Thread/Message 删除不级联删除 Usage；只有目标记录存在且用户有权限时才提供跳转。Skill/Mapping 仅以 Manifest 已解析的 ID/code/version/hash 关联，不复制知识正文、Prompt、业务行、附件内容或模型对话全文。 |

### 4.2 Spend 与价格历史

| ID | 需求 |
|---|---|
| FR-AUBM-09 | 现有 Odoo 系统管理员可维护有效日期 USD 价格项，至少覆盖模型输入、缓存输入、输出及当前可表达的 Hosted Tool 计价项。价格配置含 Provider、实际返回的 model、计价条件、usage type、unit、rate、currency、有效起止日、官方来源链接、核价时间与核价人。价格责任人每周检查一次官网价格；新增或切换模型时检查对应价格。 |
| FR-AUBM-10 | Provider 调价或价格来源变化时新增价格版本，不覆盖历史价格。每个 Response 按实际返回模型及适用计价条件，在其发生时间匹配有效版本；成本快照保存价格 revision/source 和计价数量。 |
| FR-AUBM-11 | 按每个独立计价分项计算费用；已知 Usage 与有效价格的分项应生成可追溯金额并汇总为已知小计。其他分项缺 Usage/价格时标记 pending/rate_missing，且在任务级标明费用为 partial，不得将未知视为 0，也不得因此隐藏已知小计或把小计标成完整总额。 |
| FR-AUBM-12 | Function Calls 单独计为用量统计；只有现有价格结构能表达且存在适用有效价格时才计价。Hosted CI 按有证据的计价 session/container 数量及有效价格计算；不能以 CI call 数推断 session。 |
| FR-AUBM-13 | 第一阶段 Local Attributed Estimate 依逐 Response Usage 与生效价格归属发起 Odoo User、Thread 与 Task。Provider Actual Spend 导入、同步和共同维度核对为后续可选增强，不阻塞第一阶段发布。 |
| FR-AUBM-14 | 若后续 Provider Costs 只提供日级汇总，只可按日/Project/Model/API Key/Line Item 等实际支持的维度核对；不得把汇总差额虚构分摊到 Odoo user、Thread、Task 或 Skill。不能匹配的差额标记为未分摊。 |
| FR-AUBM-28 | 对每个 Response 使用 Provider 实际返回的模型及可观测计价条件选取价格。找不到有效价格时标记 rate_missing，保留原始 Usage，允许后续新增价格版本并补算；缺价不得阻断任务。只有出现现有价格结构无法表达的新计价机制时，才需评估修改计价程序。 |

### 4.3 Analytics、Usage 与 Spend 工作台

| ID | 需求 |
|---|---|
| FR-AUBM-15 | Analytics 工作台支持日期范围与时区标识，以及 User、Model、Thread、Task、Skill/Version、Status 等筛选；实际可用字段不可用时显示不可用，不显示为零。 |
| FR-AUBM-16 | Usage 指标至少含 Responses、Input Tokens、Cached Input Tokens、Output Tokens、Function Calls、Hosted CI Calls/Sessions、运行耗时和 Task/Response 状态；明确标注任务/Provider 使用状态和 Pending Verification。 |
| FR-AUBM-17 | 第一阶段 Spend 视图展示 Local Estimate 已知小计、费用完整度、Pending/Rate Missing；支持日/月走势、模型、用户、Task、Skill 等分析维度。每个 Response 仅汇总当前最新费用快照一次；保留历史快照作审计，不重复计入总额。Analytics 金额聚合使用权威十进制费用值，不按展示精度或浮点投影预舍入。Provider Actual 与未分摊差额仅在后续对账增强获批后加入。 |
| FR-AUBM-18 | 提供分页 Usage Run/Response List、原生 Graph/Pivot/Search/Form drill-down 及受权限控制的 CSV 导出；默认不显示 Task Prompt、Assistant 回复全文、Function 参数/结果或业务记录。 |
| FR-AUBM-19 | OWL 图形工作台采用 OpenAI Platform Usage/Spend 的日期、Filters、Metrics、Group by、line/bar chart、capability/table drill-down 模式；复用 Odoo 原生 View 和 ORM，不建设独立 Chart/BI 引擎。 |
| FR-AUBM-27 | Analytics 至少支持每日活跃用户数、每用户任务数、平均任务费用/耗时、模型费用分布、Cached Input 比例、Skill 使用次数、Skill 关联任务费用，以及失败/中断任务的已知费用。每日活跃按所选日期内至少启动一个 Run 的唯一用户计数，不按任务成功筛选；任务数也含失败/Incomplete。平均完整任务费用只取费用完整的 Run，partial Run 另显已知小计和数量，标明分母；Cached Input 比例只按已知 Token 数计算。费用由 Usage Ledger 聚合；Skill 关联费用属于非加总分析维度，同一任务含多个 Skill 时不得重复计入公司总费用，也不得据此推断因果或效率提升。 |

### 4.4 Budgets

| ID | 需求 |
|---|---|
| FR-AUBM-20 | 管理员可按 Odoo User 和月份设置 USD 月预算；用户可查看本人额度、已知已用金额、剩余、费用完整度、待核实分项与提醒。预算按本地逐 Response Usage × 有效价格计算；已知 partial 小计计入预算已用，未核实分项另外标记。金额累计保持权威十进制精度。月周期使用 Europe/Amsterdam；历史缺价补算仍归属原始 Response 的本地消费月份，而非补算时间所在月份；数据库时间按 Odoo UTC 规范存储。未配置预算时不限制消费。 |
| FR-AUBM-21 | 预算基数变更/追加/调整必须留下独立历史行，包含金额变动、原因、操作者、时间、币种及关联预算；不覆盖或删除先前调整。当前额度由初始额度与追加/调整历史准确计算。 |
| FR-AUBM-22 | 已批准在已知月消费达到月预算的 80% 和 100% 时通过 Odoo 站内提醒；每个用户每个预算月每个阈值最多提醒一次。历史补价不得触发已结束预算月份的实时提醒；提醒不影响正在执行的任务。 |
| FR-AUBM-23 | 未设置月预算的用户不受预算门禁限制。已设置预算的用户在当前 Europe/Amsterdam 月份的权威已知消费达到或超过预算时，暂停新任务提交；已开始任务继续执行，实际支出可使余额为负。仅未知费用或 `rate_missing` 不拒绝任务。管理员追加预算后，只有剩余金额大于 0 时才恢复提交。此为唯一经批准的预算运行时限制，不引入单任务 Token、费用、耗时、Response 或 Function 调用次数限制。 |

### 4.5 权限与可见性

| ID | 需求 |
|---|---|
| FR-AUBM-24 | 普通用户只读自己作为发起人的 Usage、估算费用和预算；不能读取他人使用记录、预算、Provider credential、价格维护或调整审计。 |
| FR-AUBM-25 | `base.group_system` 管理员可查看所有用户 Usage/Spend/预算并维护所有月预算及调整。Usage 事实只追加或由系统更新状态，不通过 UI 手工改删以掩盖历史。Provider 对账管理入口属于后续可选增强。 |
| FR-AUBM-26 | AUBM 沿用 Odoo ORM ACL/Record Rules 和现有管理员组；跨用户 Usage/Spend、预算及调整管理均复用 `base.group_system`，不新增权限组。Usage、费用快照、历史价格、预算、调整及提醒记录长期保留，不新增自动删除机制。 |

## 5. Analytics 工作台布局草案

```text
┌ BeeSmart Agent Analytics ────────────────────────────────────────────────────────────────┐
│ Usage   Spend   Budgets                 [本月 ▾] [开始日]—[结束日] [时区 ▾] [CSV ▾]     │
│ Filters: [User*] [Model] [Thread] [Task] [Skill/Version] [Task/Usage State] [Clear]      │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Responses    Input Tokens    Cached Input    Output Tokens    Function Calls    Hosted CI│
│    n          n / pending      n / pending      n / pending          n          calls/sessions│
│ Local Estimate: known subtotal / complete | partial    Pending items / rate missing        │
│ Monthly Budget: limit     Known consumed: amount    Remaining: amount    Alert state        │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Chart metric [Spend ▾]   Group by [Day ▾]   [Line] [Bar]   [Usage] [Spend] [Responses]  │
│                         Odoo Graph view / trend chart                                    │
│ Daily active users | Tasks/user | Average task cost/time | Model cost | Cached ratio      │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Usage Records | Response Requests | Budget Adjustments                                    │
│ Date | User | Model | Thread | Task | Skill | State | Tokens | Functions | CI | Cost ... │
│ Odoo List/Pivot with click-through to permitted Thread/Message; no prompt/output content  │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

普通用户隐藏或锁定 User 筛选；管理员可按用户筛选。若用户筛选值无权访问，应呈现无权限或不可用状态，不代表零 Usage。屏幕示意是设计草图，最终 Odoo native View 的具体间距、颜色和图表样式由实现阶段按现有 BeeSmart UI 组件定稿。

首期工作台不展示 Provider Actual/Provider Reconciliation 模块；如后续获批对账增强，再加入公司级 Provider 数据和未分摊差额。Skill 使用次数与 Skill 关联任务费用可按 Skill 筛选，但属于非加总维度：同一 Task 关联多个 Skill 时，关联金额不能累计到公司总费用，也不能据此断言 Skill 导致效率或成本变化。

## 6. 非功能需求

- **可靠性：** Usage 写入与任务主事务分离；任何单一诊断写入错误不得中断 Agent。
- **生命周期隔离：** Thread/Message 事务可见性、回滚或后续删除均不得删除已提交 Usage Run/Response；原对象已不存在时仍可按逻辑 ID 查看运营事实。
- **准确性：** 原始 Response 使用量保留 Nullable/Provider-defined 语义；估算和真实 Provider Cost 始终分开，历史 Price Revision 可审计。
- **隐私：** 不在 Usage 台账复制 Prompt、模型完整输出、业务行、Function 参数全文、文件正文或知识 Markdown。
- **安全：** 使用 Odoo ACL/Record Rules；所有用户范围过滤在服务端执行；工作台 JS 不接受用户指定任意 res.users ID 作为唯一控制。
- **性能：** 基于 Task/Response/日期/用户/模型等索引；图表通过 Odoo `read_group`/Graph/Pivot；表格分页；不能为图表全量读取业务或 Usage 明细到浏览器。
- **审计：** Price 有官方来源、核价日期/人员、有效日期及修订；Budget/Adjustments 有操作者和时间；Usage 事实不可由普通界面更改。Provider import 审计仅适用于未来增强。
- **可诊断：** Pending Verification 的原因/最后事件/Provider reference 在授权范围内可追踪；证据不存在时不虚构。
- **无任务门禁：** 不设置单任务 Token、费用、Function/Response 次数上限；不因预算超额停止运行中 Task。

## 7. 主要验收原则

- L1 验证 nullable Usage、费用算术、有效期边界、币种和未知/零区分、幂等性。
- L2 验证 Odoo ACL/Record Rules、独立 Cursor 提交、Thread/Message 生命周期隔离、主事务回滚隔离、Graph/Pivot/OWL 数据接口。Provider import/API pagination 属于其未来独立验证。
- 中间 CC 以自动化及必要集成测试为主，不要求普通用户验收尚未完成的独立组件。
- 完整 OWL + Odoo + Runtime + Usage + Price + Budget UI/真实任务 HVR 放在最终集成 CC。
- HVR 逐条区分 Technical Delivery、Usage Accuracy、Security 和 Business Acceptance；实际业务结果由用户判断。

## 8. 现状与限制

本 SRS 基于当前源码静态审查。现有历史 `usage_json` 仅支持任务聚合；无法从其中还原全部 Response、Function 或 CI 细节。Worker 被强杀的旧任务可能仅有 Runtime 日志或无终态 Usage。历史账目不能回填为精确逐 Response 数据，也不得将历史 unknown 记作零。

OpenAI Costs 的日级/Provider 维度数据不带 BeeSmart Task/Thread/Skill，Provider Actual Spend 无法精确落到单个 Odoo User。Local User attribution 是根据当前 Odoo 发起用户进行的内部估算；聚合 Provider 成本无法伪装成用户级实际账单。

## 9. 架构治理一致性

上位依据：

- [架构设计思想 v1.2](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)
- [建设与验证指南 v1.1](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)
- [负向架构设计原则 v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)
- [Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md)

初步结论：符合。Usage 是真实产品需求且已具备运行时来源；复用现有 Runtime/ORM/日志与 Odoo 原生视图；OpenAI Admin reporting API 作为可选后续增强。建议的额外 Odoo Usage/Response 持久模型只解决业务事务回滚外持久化与查询，不另建监控平台/账单引擎。Budget gate、Provider User ID 补写、PII/Prompts 收集、业务任务成功验证均不纳入。本 SRS §9 的 NP-01–NP-33 全表逐条审查见 [TDD 逐项审查表](TDD-AUBM-v0.1-Draft.md)；不适用项明确标识，不构成运行时门禁。

## 10. 需求依据

- [源码审查与差距分析](Source-Review-and-Gap-Analysis-AUBM-v0.1-Draft.md)
- [OpenAI Platform Usage/Spend](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)
- [OpenAI Usage Completions API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/completions)
- [OpenAI Code Interpreter Sessions Usage API](https://developers.openai.com/api/reference/cli/resources/admin/subresources/organization/subresources/usage/methods/code_interpreter_sessions)
- [OpenAI Costs API](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/costs)
- [Responses API Reference](https://developers.openai.com/api/reference/cli/resources/responses/methods/create)
- [OpenAI API Pricing](https://platform.openai.com/pricing/)

## 11. 产品决策记录

下表记录产品决策状态。仅标为 Approved 的决策可作为实施依据；其他事项仍未批准。Provider 对账是第一阶段之外的可选增强。

| ID | 决策 | 决策内容和状态 | 影响 |
|---|---|---|---|
| PD-AUBM-01 | 预算余额不足时新任务策略 | **Approved 2026-12-14：** 未设置月预算不限制消费；已设置预算时，当前 Europe/Amsterdam 月份的权威已知消费达到或超过额度就暂停提交新任务。运行中任务继续执行，实际余额可为负；只有管理员追加后余额大于 0 才恢复。未知费用或 `rate_missing` 不拒绝任务。不增加单任务 Token、费用、耗时、Response 或 Function 次数限制。 | 在新任务进入 Responses Runtime 前读取预算和当前已知消费；不预留运行中成本，不中止已开始任务。 |
| PD-AUBM-02 | 用户消费口径 | **Approved 2026-12-14：** 本地逐 Response Usage × 有效价格是用户及 Task 内部消费依据；已知 partial 费用计入预算消费；未知分项保留 pending/rate_missing。Provider Actual 不作为用户消费依据。 | 费用、预算余额、部分费用的呈现与计算。 |
| PD-AUBM-03 | 计费与预算币种 | **Approved 2026-12-14：** 价格、费用及预算统一 USD，首期不做汇率转换；逐 Response 费用保留足够计算精度，不按货币展示精度预先舍入后再汇总。 | Price、Budget、计算精度与报告币种。 |
| PD-AUBM-04 | 月度预算和日期过滤时区 | **Approved 2026-12-14：** Europe/Amsterdam 用于价格生效日、统计日期及月度预算周期；数据库时间沿用 Odoo UTC 存储规范。 | 日/月边界、Usage 归属日期、价格有效区间。 |
| PD-AUBM-05 | 价格维护及官网核价频率 | **Approved 2026-12-14：** 现有 Odoo 系统管理员手工维护；每周核价，新增或切换模型时核价；保留来源、核价时间和核价人；不新增权限组、爬价服务或 Cron。Provider 调价新增价格版本，不覆盖历史。 | Rate Catalog、核价元数据、历史版本及管理员职责。 |
| PD-AUBM-06 | Provider 对账接入及阶段 | 建议首阶段不接入；后续优先支持 Dashboard CSV，再评估 API。尚未批准；不以 Provider Actual 为第一阶段上线依赖。 | 后续核对来源、凭证、同步方式。 |
| PD-AUBM-07 | Provider Project | 建议 BeeSmart Agent 使用独立 OpenAI Project；尚未批准。共享 Project 下不虚构未分摊金额的用户归属。 | 后续公司成本核对范围。 |
| PD-AUBM-08 | 预算提醒 | **Approved 2026-12-14：** 已知预算消费达到 80% 和 100% 时发送 Odoo 站内提醒；每用户、预算月、阈值最多一次。历史补价不触发已结束预算月实时提醒。 | 持久化提醒幂等记录并通过 Odoo 站内通知送达；提醒写入/发送失败不得影响 Runtime。 |
| PD-AUBM-09 | 历史使用量回填 | **Approved 2026-12-14：** 不回填历史 Usage，从新 Ledger 启用后开始统计；旧数据不能重建逐 Response 详情。 | 数据迁移与历史展示。 |
| PD-AUBM-10 | 管理员权限 | **Approved 2026-12-14：** 复用 `base.group_system` 管理全部用户 Usage、Spend、月预算及调整记录；普通用户仅查看自己的运营数据；不新增权限组。 | ACL、菜单、跨用户操作。 |
| PD-AUBM-11 | 数据保留 | **Approved 2026-12-14：** 长期保留 Usage、费用快照、历史价格、预算及调整记录；不新增自动删除机制，遵循企业数据治理要求。 | 不新增自动清理/过期删除机制；已有显式 Odoo 管理功能按权限执行。 |

## 12. 版本记录

| 版本 | 日期 | 变更 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-14 | 初稿并吸收设计评审：明确部分费用小计、Provider 对账后置、Analytics 指标、价格核验规则与未批准的决策建议。 | Frozen |
| v0.1.1 | 2026-12-14 | 记录 PD-AUBM-02/03/04/05/09 用户批准结果；增加 USD 精度和 Amsterdam/UTC 时间口径。其余待决项保留。 | Frozen |
| v0.1.2 | 2026-12-14 | 记录 PD-AUBM-01/08/10/11 批准结果，冻结 AUBM 完整产品决策；唯一预算门禁限定为超额后暂停新任务提交。 | Frozen; implementation authorized |
| v0.1.3 | 2026-12-14 | CC-AUBM-03 集成审查明确 Responses Cache Write Input 属于 Input 总量的组成部分；补充精确拆分与未知分类处理规则，纠正 CC-AUBM-02 原始公式未覆盖非零 Cache Write 的边界。 | Frozen implementation clarification; see CC-AUBM-03 IHR/ATR |
