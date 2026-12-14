# CC-AUBM-02 — Pricing & Spend v0.1

| 属性 | 内容 |
|---|---|
| 状态 | Closed 2026-12-14；实施和验收按批准范围完成 |
| 依赖 | CC-AUBM-01 完成；PD-AUBM-02/03/04/05 获批 |
| 依据 | [SRS](SRS-AUBM-v0.1-Draft.md)、[TDD](TDD-AUBM-v0.1-Draft.md)、[Implementation Plan](Implementation-Plan-AUBM-v0.1-Draft.md) |

## 1. 目标

使用有效期价格把已知的本地 Response Usage 转成可追溯的用户及任务内部费用估算。逐行保留已知金额；未知 Hosted CI/session 或缺价项目单独标为待核实，不抹去已知小计，也不把小计显示为完整总额。

## 2. 范围

- 现有 Odoo 系统管理员维护 USD 价格版本及计量单位、生效日期、官网来源、核价时间和核价人；不新增权限组、自动爬价或 Cron。
- 价格负责人每周检查官网价格；新增或切换模型时核验该模型价格。提供来源链接、最近检查日期和检查人。
- 每次 Response 按 Provider 实际返回的模型、可观测计价条件、发生时间及有效价格版本计价。
- 调价新增价格版本，不覆盖已用历史价格。
- 每个估算保留 Response 时间、Usage 分项、有效价格版本和计算快照；历史价格不原地覆盖。
- 价格目录沿用现有 Odoo 系统管理员权限；管理员新增缺失价格后可从目录记录手工触发补算。
- Cached/uncached/cache-write/output 等只按官方及获批合同费率计算；缓存 Token 不重复收费。
- Hosted CI 依据本地观察到的 container/session 引用去重并计价；无引用时不能按 CI call 数推断 session。已观察到的引用即使调用计数缺失或为零，仍按引用归属去重。
- Function Calls 是用量统计，除非确认了独立的计费单位和价格，否则不据调用数收费。
- 将已知分项相加为已知小计，同时标记 task/Run 费用完整度；缺失分项不清零已知费用。
- 找不到适用价格时标记 rate_missing，保留 Usage 并允许管理员以后补价、追加补算记录；不阻断正在执行的任务。只有新的计价机制无法被现有价格字段表达时，才提出修改计价程序。
- 按已批准口径将已知费用汇总为 User 与 Task 内部消费；不实现预算额度、余额门禁或通知。归属使用本地 Runtime 发起身份和逻辑 ID。
- L1 算价/日期/币种/部分费用/幂等自动化，L2 数据聚合和权限集成测试。

## 3. 不在范围

Provider Usage/Costs 导入、API 同步及公司级 Provider 对账（作为未来可选增强，不阻塞本阶段）；客户计费、发票、财务过账或通用计费引擎；自行确定汇率、税或折扣；预算提醒/门禁和完整人工 HVR。

## 4. 已批准产品决策与实施边界

| 决策 | 已批准口径 |
|---|---|
| PD-AUBM-02 | 本地逐 Response Usage × 有效价格作为用户及 Task 内部消费依据；已知 partial 费用计入消费，未知部分保留 `pending` / `rate_missing`；Provider Actual 不作为依据。 |
| PD-AUBM-03 | 价格及费用统一 USD，不做汇率转换；逐 Response 金额保持计算精度，汇总前不按货币展示位数舍入。 |
| PD-AUBM-04 | 价格生效日、统计日期和月预算周期使用 `Europe/Amsterdam`；数据库时间使用 Odoo UTC 规范。 |
| PD-AUBM-05 | 现有 Odoo 系统管理员手工维护；每周核价并在新增/切换模型时核价；记录价格来源、核价时间和核价人；不增加权限组、爬价服务或 Cron。 |

本 CC 只实现价格版本、逐 Response 费用快照、已知小计、缺价补算及 Hosted CI session/container 去重。预算金额、余额、门禁、提醒、Provider 对账和 Analytics 工作台留在后续 CC；本 CC 不因其未实现而阻塞 Runtime。

## 5. 交付与验收

1. 价格有效区间边界、修订历史、计算精度和 partial 费用状态。
2. Known Usage/有效价格分项能产生已知费用小计；未知 Usage 或缺少价格只影响对应分项完整度。
3. 测试示例：若 Tokens 可算而 Hosted CI session 费用待核实，任务显示 Token 已知费用小计、Hosted CI pending、任务费用 partial；已知小计按获批口径纳入内部消费。
4. 以 Response 实际返回模型选价；模拟模型切换和计价条件变化，确认命中正确的有效版本。
5. 缓存 Token 分拆计价，避免将 Cached Input 在总 Input 上重复收费；未定义的工具费用不推算。
6. 历史估算引用所用价格版本，修改未来价格不改写既有快照；rate_missing 补价时保留原始未知记录并追加补算证据。
7. 价格周检元数据和新增/切换模型核价流程可由现有 Odoo 系统管理员执行；不要求新增后台自动爬价服务。
8. L1/L2 验证按产品口径测试；不调用 Provider Admin API，不导入 Provider 账单，不要求完整人工 HVR。

## 6. 后续 Provider Reconciliation（不属于本 CC）

Provider Usage/Costs 导入、CSV/API、分页、公司级核对、未分摊差额和独立 reporting 凭证管理列为后续可选增强。其独立实施范围、来源与凭证须在另行立项时确认，不作为本 CC 或首期 Analytics/Budget 的依赖。

## 7. Negative Architecture Principles 对照 (NP-01–NP-33)

依据 [NP v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 逐条审查：

| ID | 评审 |
|---|---|
| NP-01 | 符合：无本地任务规划器。 |
| NP-02 | 符合：只处理已定义用量与价格，不预设业务任务方案。 |
| NP-03 | 符合：确定性乘价不代替 LLM。 |
| NP-04 | 符合：无知识查找。 |
| NP-05 | 符合：不加 Prompt。 |
| NP-06 | 符合：不建 Skill。 |
| NP-07 | 符合：不建知识管理平台。 |
| NP-08 | 符合：不传完整业务数据。 |
| NP-09 | 符合：聚合完整 Usage，不设任意行数截断。 |
| NP-10 | 符合：价格与费用记录使用 Odoo ORM。 |
| NP-11 | 符合：价格/用量与业务临时数据分离。 |
| NP-12 | 符合：只做确定性计价，不建替代计算引擎。 |
| NP-13 | 符合：汇总在 Odoo 服务端完成。 |
| NP-14 | 符合：不加中间处理层。 |
| NP-15 | 符合：不验证业务结果。 |
| NP-16 | 符合：费用完整度不代表业务正确性。 |
| NP-17 | 符合：不限制模型执行。 |
| NP-18 | 符合：不修改 ERP 正式业务数据。 |
| NP-19 | 符合：查询由原生 Odoo 视图呈现。 |
| NP-20 | 符合：计价台账不改变 Runtime 路由。 |
| NP-21 | 符合：差异按证据分析，不自动扩展功能。 |
| NP-22 | 符合：没有生产任务调用门禁。 |
| NP-23 | 符合：估算错误不阻止用户任务。 |
| NP-24 | 符合：复用 Usage Ledger 和 ORM，未引入 Provider 对账依赖。 |
| NP-25 | 符合：完整 HVR 留到最终 CC。 |
| NP-26 | 符合：不开发财务计费或账单系统。 |
| NP-27 | 符合：价格决策不转成 Runtime 门禁。 |
| NP-28 | 符合：不修改 Function 契约。 |
| NP-29 | 符合：没有模型工具试错。 |
| NP-30 | 符合：不覆盖现有 Function 技术错误。 |
| NP-31 | 符合：不把业务数据物化到 Workspace。 |
| NP-32 | 符合：计价依据限于可核实的 Runtime Usage/价格来源。 |
| NP-33 | 符合：复用现有 Usage facts 与 Odoo ORM，不建设 Provider 数据仓库。 |

## 8. 版本记录

| 版本 | 日期 | 修订 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-14 | 纳入每周价格核验、响应实际模型选价、缺价补算和部分费用；Provider 对账转后续增强。 | Frozen |
| v0.1.1 | 2026-12-14 | 记录已批准的 USD、Amsterdam/UTC、部分费用消费和系统管理员手工维护决策；明确不包含预算/Analytics/Provider 对账。 | Frozen; implementation authorized |
| v0.1.2 | 2026-12-14 | 用户接受 ATR-RUN-008 9/9 定向 L1/L2 结果并批准关闭；历史失败及未验证项按验收报告保留，不追加测试或 HVR。 | Closed |
