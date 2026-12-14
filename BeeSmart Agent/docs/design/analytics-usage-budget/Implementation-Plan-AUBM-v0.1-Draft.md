# BeeSmart Agent AUBM — Implementation Plan v0.1

| 属性 | 内容 |
|---|---|
| 文档编号 | IP-AUBM |
| 版本 | v0.1 |
| 日期 | 2026-12-14 |
| 状态 | Frozen v0.1 计划；CC-AUBM-01/02/03 已于 2026-12-14 关闭。未完成运营和历史评审事项转入 BeeSmart Agent v1.0 产品发布验收 |
| 依据 | [SRS-AUBM](SRS-AUBM-v0.1-Draft.md)、[TDD-AUBM](TDD-AUBM-v0.1-Draft.md) |

## 1. 建设策略

将可追溯 Usage 台账、Pricing & Spend、Analytics/Budget 用户闭环拆成 3 个 CC。前两项以自动化及集成验证确认基础组件，完整业务 HVR 安排在 CC-03。Provider 公司级对账按用户范围明确排除。PD-AUBM-01/02/03/04/05/08/09/10/11 均已批准；CC-03 已授权实施。

顺序：CC-AUBM-01 Durable Usage Ledger → CC-AUBM-02 Pricing & Spend → CC-AUBM-03 Analytics, Budgets & Final Integration HVR。三项 CC 均已按批准范围关闭；Hosted CI 价格维护及补算、管理员 UI、全套历史测试失败分类和历史 PVT/TV/HVR 遗留评审转入 BeeSmart Agent v1.0 产品发布验收。Provider reconciliation is a separate post-launch option; no CC is defined until approved.

不安排 AWS/远程部署；按项目现有本地开发/集成环境治理执行。任何模块升级或测试前依仓库开发指南核实环境和共享 DB/Filestore 并发情况。

## 2. CC 分解

| CC | 范围 | 自动化/集成验证 | 用户验收 |
|---|---|---|---|
| CC-AUBM-01 | Usage Run/Response 持久化、Runtime 观测接线、nullable Usage/状态、Function/CI 统计语义、独立事务 | L1 单元 + L2 ORM/Runtime 集成：主事务回滚后仍可查 Usage；持久化故障不阻断任务；不调用真实模型 | 不安排完整 HVR |
| CC-AUBM-02 | 有效期价目、历史估算快照、逐 Response 与用户/Task 费用汇总、partial known subtotal | L1 算价/边界/幂等/缓存 Token 算价 + L2 Ledger 聚合和权限集成 | 不安排完整 HVR |
| CC-AUBM-03 | OWL Analytics shell + 原生 Graph/Pivot/List；My Usage/My Budget；管理员 Analytics、Spend、价目、预算；调整审计及已批准提醒 | L1/L2 ORM 权限、日期筛选、read_group 与 OWL/RPC 集成；逐 Response 最新快照去重、精确 Decimal 汇总、原始消费月份归属、Hosted CI 实际 Usage/费用证据 | 唯一完整业务 HVR；验证 Runtime 用量、部分/完整费用、预算操作、真实 Hosted CI 计价证据和普通用户/管理员范围 |

每个 CC 按现有项目流程形成自动化/集成结果及证据。组件 CC 的失败先定位为具体实现或环境问题，不因某个用户任务一次失败添加业务逻辑。

## 3. 关键依赖与决策顺序

| 决策/依赖 | 最晚确认阶段 | 未确认时的处理 |
|---|---|---|
| PD-AUBM-09 是否回填旧 Usage | 已于 2026-12-14 批准 | 不回填历史 Usage，从新 Ledger 启用后开始统计；不伪造逐 Response 数据。 |
| PD-AUBM-02 用户/Task 消费口径；PD-AUBM-03 USD 与精度；PD-AUBM-04 Amsterdam/UTC | 已于 2026-12-14 批准 | CC-02 按本地逐 Response Usage × 有效价格，部分已知金额计入消费，未知项保持待核实；不做汇率转换。 |
| PD-AUBM-05 价目来源/责任 | 已于 2026-12-14 批准 | 现有系统管理员手工维护；记录官网来源、核价时间和核价人，不新增自动服务或权限组。 |
| PD-AUBM-06/07 Provider 对账/Project | CC-03 | 用户明确排除；不构成 CC-03 依赖。 |
| PD-AUBM-10 管理员组 | 已于 2026-12-14 批准 | 复用 `base.group_system` 管理跨用户 Usage/Spend/预算/调整；普通用户仅看本人；不新增权限组。 |
| PD-AUBM-08 提醒 | 已于 2026-12-14 批准 | 80%/100% 站内提醒，每用户/月/阈值一次；历史补价不提示已结束月份。 |
| PD-AUBM-01 预算不足时新任务策略 | 已于 2026-12-14 批准 | 无预算不限制；已知消费 >= 月预算暂停新提交，运行中任务继续；未知费用不拒绝；管理员充值后余额 > 0 恢复；不设单任务上限。 |
| PD-AUBM-11 保留期限 | 已于 2026-12-14 批准 | 长期保留运营及审计记录，不新增自动删除。 |

## 4. 工作包与交付顺序

### CC-AUBM-01 — Durable Usage Ledger

1. 冻结字段与空值语义，确定 Usage Run/Response relation 和索引。
2. 实现 independent cursor 服务及 best-effort 写入，确保与 Runtime 主 Cursor 隔离。
3. 在现有 Runtime 最小接入：任务开始、Response 请求开始、Response 完成/Incomplete、任务结束；同步已有 Function/CI 可用计数和耗时，不改调用语义。
4. 自动化覆盖成功、失败、Incomplete、未返回 Usage、主事务回滚、独立写入失败、重复状态写入。
5. L2 集成确认 ORM 关联和用户访问域，整理日志与数据库字段映射。
6. 验证新 Thread 首次任务、已有 Thread 后续任务、pending Response 后模拟 Worker/process 终止及 Thread 删除；ledger 行在主事务回滚和 Thread 删除后仍保留。Thread/Message 用逻辑 ID，不依赖其外键或生命周期。

### CC-AUBM-02 — Pricing & Spend

1. 建立 USD effective-dated price rows；按 `Europe/Amsterdam` 选取生效日，数据库时间保持 UTC。
2. 从 Response nullable Usage 计算逐 Response Local Estimate，记录费率 revision、精确数量与未舍入金额；缺失项显式 pending/rate_missing。
3. 按 Response 计价并将已知价格行汇总为用户/Task 已知小计；Usage/价格未知的分项标记 partial，不清零已知费用。
4. 将已知部分金额保留在 User/Task 内部消费小计中；未知分项保持待核实。按已批准 PD-AUBM-01/08 实现月预算消费、受限新任务提交检查及非阻断提醒。
5. Hosted CI 依据已观察 container/session 引用跨 Response 去重；重复引用不重复收费。
6. 以自动化和 L2 集成确认费率历史、重算追加记录与费用聚合；不调用 Provider reporting API，不依赖 Provider 导入，不调用真实模型。

### CC-AUBM-03 — Analytics/Budget Final Integration

1. 先以 Odoo ORM ACL/Record Rules 自动化验证普通用户与管理员 scope。
2. 构建 OWL 页面壳，承载日期、过滤条件、指标、分组、KPI 与跳转；图表和明细使用原生 Odoo views。指标覆盖每日活跃用户、每用户任务数、平均费用/耗时、模型费用、Cached Input 比例、Skill 使用及失败/中断任务的已知费用。
3. 建立 My Usage/My Budget、管理员 Usage/Spend、价目、月预算与追加调整视图。
4. 按批准的提醒方案发送站内预算提示；提醒与 Runtime task 状态分离、写入失败不阻断执行。按 PD-AUBM-01 仅在新任务首次 Responses 请求前检查已知月消费，预算不够时拒绝本次新提交，不中止运行中任务。
5. 聚合费用时每个 Response 只纳入当前有效的最新费用快照一次；旧代次作为审计证据保留，不得重复求和。
6. Analytics 和预算消费从权威十进制金额计算，不按货币展示精度或浮点投影预舍入；预算剩余金额使用同一精确口径。
7. 缺价补算时沿用原始 Response 的 Europe/Amsterdam 消费日期/月，不以补算快照创建时间改变所属月份。
8. L2 集成验证服务端过滤、OWL/RPC、Graph/Pivot、空值/待核实/partial/rate_missing 展示、导出和权限；检查多个 Skill 关联同一 Task 时 Skill 维度费用不进入全局合计两次。
9. 最终 HVR 一次完整日常使用链路及管理员运营链路，包含真实 Hosted CI Response 的 Usage 字段、container 引用、去重归属、适用费用记录及未知费用状态。报告 Usage 完整性、已知/部分估算、失败/中断 Task 已知费用、预算记录和用户业务接受结果；Provider reconciliation 不属于首阶段 HVR。

## 5. 验收与证据

- 各 CC 记录自动化测试、定向集成结果、源码版本及环境。
- CC-01/02 主要通过 L1/L2 验证，不做不必要的真实模型任务。
- CC-03 的全流程 HVR 是唯一完整人工业务验收；普通用户和管理员分别验证权限范围。
- Usage/费用与任务状态分开报告；已知费用小计与费用完整度分别报告；待核实项不清零也不隐藏已知金额。Provider Actual 属于后续可选阶段。
- HVR 不设吞吐、节省比例、任务成功率或预算门禁阈值；业务口径、提醒体验由用户确认。
- 失败、未覆盖、环境限制和数据迟延保留真实状态，不重写历史证据。

## 6. 范围控制

复用 Runtime、Conversation、Thread/Message、Knowledge Manifest、事务外日志、Odoo ORM/Graph/Pivot/List。首阶段建设 Usage Ledger、有效价目、用户费用、预算及轻量 OWL 壳；OpenAI 官方 Usage/Costs reporting 作为后续可选增强。

不改 Security Policy 授权路径、模型路由、Prompt、Mapping、Skill 或工具语义；不建设独立 BI、日志平台、消息队列、规则引擎、用户级 Provider 账单分摊器、预算审批平台或通用计费引擎；不对单任务设上限，不在运行中止任务。仅实现已批准的月预算新提交策略，未知金额不触发拒绝。

## 7. 风险与回滚策略

- 独立事务增加 DB 写入和连接压力；先测量单 Run/Response 写频及耗时，检查连接关闭，确认失败时 Runtime 不受影响。
- Worker 被强杀时最后一条 Response 可能保持待核实；不能假称可恢复精确 Usage。后续可由 Provider 公共维度核对，但不要求首阶段完成。
- 仅实现获批的月预算新任务策略，不增加单任务限制、不估算或预留未知消费、不停止运行中任务；余额可为负，管理员追加后余额 > 0 才恢复提交。
- 每个 CC 可按批准范围回滚自身新模型/菜单；不得为回滚而删除已形成的历史 Usage/Provider 数据，按数据治理决策处理。

## 8. Negative Architecture Principles 对照 (NP-01–NP-33)

逐项依据 [NP v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 评审：

| ID | 计划符合性判断 |
|---|---|
| NP-01 | 符合；无本地任务规划器。 |
| NP-02 | 符合；不预设未知业务任务方案。 |
| NP-03 | 符合；不以代码替代 LLM 能力。 |
| NP-04 | 符合；仅追溯 Manifest，不重复知识查找。 |
| NP-05 | 符合；不扩充 Prompt。 |
| NP-06 | 符合；不建任务专属 Skill。 |
| NP-07 | 符合；不建知识管理功能。 |
| NP-08 | 符合；台账不复制完整业务数据。 |
| NP-09 | 符合；服务端分页，无固定行数截断。 |
| NP-10 | 符合；复用 Odoo ORM 和视图。 |
| NP-11 | 符合；运营账记录独立于业务临时数据。 |
| NP-12 | 符合；无新数据处理引擎。 |
| NP-13 | 符合；汇总基于 Usage facts，不让模型计算大批数据。 |
| NP-14 | 符合；不增加中间编排层。 |
| NP-15 | 符合；无业务结果门禁或验证器。 |
| NP-16 | 符合；技术 Usage 与业务判断分别验收。 |
| NP-17 | 符合；不限制隔离区内智能执行。 |
| NP-18 | 符合；只写 AUBM 运营模型，不写 ERP 业务数据。 |
| NP-19 | 符合；展示复用原生 Odoo 视图。 |
| NP-20 | 符合；不改变现有 Runtime 路径。 |
| NP-21 | 符合；失败按证据定位，不自动扩大需求。 |
| NP-22 | 符合；测试不转化为生产门禁。 |
| NP-23 | 符合；Usage/提醒写入失败不阻断任务。 |
| NP-24 | 符合；复用现有 Usage/logging/ORM，只补已证实缺口；Provider reconciliation 后置可选。 |
| NP-25 | 符合；完整人工 HVR 放最终集成 CC。 |
| NP-26 | 符合；仅覆盖用户要求的运营能力。 |
| NP-27 | 符合；架构复核不进入 Runtime。 |
| NP-28 | 符合；不混淆或修改 Function 契约。 |
| NP-29 | 符合；不依赖模型试错了解工具规则。 |
| NP-30 | 符合；不修改 Function 错误契约。 |
| NP-31 | 符合；不强制 Local Data Workspace 中转。 |
| NP-32 | 符合；先审查原生接口再归因。 |
| NP-33 | 符合；复用官方 API 和 Odoo 报表，只补实际缺口。 |

## 9. Revision history

| Version | Date | Change | Status |
|---|---|---|---|
| v0.1 | 2026-12-14 | Refined 3-CC plan: Pricing & Spend replaces Provider import; full HVR remains in CC-03. | Frozen |
