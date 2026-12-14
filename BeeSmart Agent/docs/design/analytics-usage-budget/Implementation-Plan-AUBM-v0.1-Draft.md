# BeeSmart Agent AUBM — Implementation Plan v0.1

| 属性 | 内容 |
|---|---|
| 文档编号 | IP-AUBM |
| 版本 | v0.1 |
| 日期 | 2026-12-14 |
| 状态 | Frozen v0.1 计划；AUBM 代码实施尚未授权 |
| 依据 | [SRS-AUBM](SRS-AUBM-v0.1-Draft.md)、[TDD-AUBM](TDD-AUBM-v0.1-Draft.md) |

## 1. 建设策略

将可追溯 Usage 台账、Pricing & Spend、Analytics/Budget 用户闭环拆成 3 个 CC。前两项先用自动化及集成验证确认基础组件，完整真实用户 HVR 仅安排在 CC-03。Provider 公司级对账作为上线后的可选增强，不阻塞第一阶段。各 CC 依赖逐项批准；本文件只是计划草案，不授权实现。未决产品决策在相关实现开始前由用户确认。

顺序：CC-AUBM-01 Durable Usage Ledger → CC-AUBM-02 Pricing & Spend → CC-AUBM-03 Analytics, Budgets & Final Integration HVR。Provider reconciliation is a separate post-launch option; no CC is defined until approved.

不安排 AWS/远程部署；按项目现有本地开发/集成环境治理执行。任何模块升级或测试前依仓库开发指南核实环境和共享 DB/Filestore 并发情况。

## 2. CC 分解

| CC | 范围 | 自动化/集成验证 | 用户验收 |
|---|---|---|---|
| CC-AUBM-01 | Usage Run/Response 持久化、Runtime 观测接线、nullable Usage/状态、Function/CI 统计语义、独立事务 | L1 单元 + L2 ORM/Runtime 集成：主事务回滚后仍可查 Usage；持久化故障不阻断任务；不调用真实模型 | 不安排完整 HVR |
| CC-AUBM-02 | 有效期价目、历史估算快照、逐 Response 与用户/Task 费用汇总、partial known subtotal | L1 算价/边界/幂等/缓存 Token 算价 + L2 Ledger 聚合和权限集成 | 不安排完整 HVR |
| CC-AUBM-03 | OWL Analytics shell + 原生 Graph/Pivot/List；My Usage/My Budget；管理员 Analytics、Spend、价目、预算；调整审计及已批准提醒 | L1/L2 ORM 权限、日期筛选、read_group 与 OWL/RPC 集成 | 唯一完整业务 HVR；验证 Runtime 用量、部分/完整费用、预算操作和普通用户/管理员范围 |

每个 CC 按现有项目流程形成自动化/集成结果及证据。组件 CC 的失败先定位为具体实现或环境问题，不因某个用户任务一次失败添加业务逻辑。

## 3. 关键依赖与决策顺序

| 决策/依赖 | 最晚确认阶段 | 未确认时的处理 |
|---|---|---|
| PD-AUBM-09 是否回填旧 Usage | CC-01 | 默认只记录新 Run；不伪造逐 Response 数据。 |
| PD-AUBM-02 预算消费口径、PD-03 币种、PD-04 时区 | CC-02 接口冻结前 | 保留原始 Usage；不定预算余额/换算口径。 |
| PD-AUBM-05 价目来源/责任 | CC-02 算价前 | 不载入虚构或未核实的当前价格。 |
| PD-AUBM-06 Provider 对账是否及何时启动、CSV/API 来源 | 首阶段发布后立项时 | 不阻塞 CC-01/02/03；首阶段不要求 Provider import/API 或 Admin Key。 |
| PD-AUBM-10 管理员组 | CC-03 ACL 冻结前 | 不发明权限组，不开放管理入口。 |
| PD-AUBM-08 提醒阈值、渠道和频率 | CC-03 通知实现前 | 提醒可后置，不自行确定参数。 |
| PD-AUBM-01 预算不足时新任务策略 | 任意 Runtime 接线前 | 不设门禁；运行中的任务从不终止。 |
| PD-AUBM-11 保留期限 | 上线前 | 遵循现有保留配置，不新增删除行为。 |

## 4. 工作包与交付顺序

### CC-AUBM-01 — Durable Usage Ledger

1. 冻结字段与空值语义，确定 Usage Run/Response relation 和索引。
2. 实现 independent cursor 服务及 best-effort 写入，确保与 Runtime 主 Cursor 隔离。
3. 在现有 Runtime 最小接入：任务开始、Response 请求开始、Response 完成/Incomplete、任务结束；同步已有 Function/CI 可用计数和耗时，不改调用语义。
4. 自动化覆盖成功、失败、Incomplete、未返回 Usage、主事务回滚、独立写入失败、重复状态写入。
5. L2 集成确认 ORM 关联和用户访问域，整理日志与数据库字段映射。
6. 验证新 Thread 首次任务、已有 Thread 后续任务、pending Response 后模拟 Worker/process 终止及 Thread 删除；ledger 行在主事务回滚和 Thread 删除后仍保留。Thread/Message 用逻辑 ID，不依赖其外键或生命周期。

### CC-AUBM-02 — Pricing & Spend

1. 在币种、价目来源和维护角色获批后建立 effective-dated price rows。
2. 从 Response nullable Usage 计算 Local Estimate，记录费率 revision 和数量；缺失项显式 pending/rate_missing。
3. 按 Response 计价并将已知价格行汇总为用户/Task 已知小计；Usage/价格未知的分项标记 partial，不清零已知费用。
4. 验证 Skill 关联费用是非加总分析维度，不重复计入公司总额。
5. 以自动化和 L2 集成确认费率历史与费用聚合；不调用 Provider reporting API，不依赖 Provider 导入。

### CC-AUBM-03 — Analytics/Budget Final Integration

1. 先以 Odoo ORM ACL/Record Rules 自动化验证普通用户与管理员 scope。
2. 构建 OWL 页面壳，承载日期、过滤条件、指标、分组、KPI 与跳转；图表和明细使用原生 Odoo views。指标覆盖每日活跃用户、每用户任务数、平均费用/耗时、模型费用、Cached Input 比例、Skill 使用及失败/中断任务的已知费用。
3. 建立 My Usage/My Budget、管理员 Usage/Spend、价目、月预算与追加调整视图。
4. 按批准的提醒方案发送预算提示；不与 Runtime task 成功或运行控制耦合。预算余额不足时的新任务策略须先获批准。
5. L2 集成验证服务端过滤、OWL/RPC、Graph/Pivot、空值/待核实/partial/rate_missing 展示、导出和权限；检查多个 Skill 关联同一 Task 时 Skill 维度费用不进入全局合计两次。
6. 最终 HVR 一次完整日常使用链路及管理员运营链路，报告 Usage 完整性、已知/部分估算、失败/中断 Task 已知费用、预算记录和用户业务接受结果；Provider reconciliation 不属于首阶段 HVR。

## 5. 验收与证据

- 各 CC 记录自动化测试、定向集成结果、源码版本及环境。
- CC-01/02 主要通过 L1/L2 验证，不做不必要的真实模型任务。
- CC-03 的全流程 HVR 是唯一完整人工业务验收；普通用户和管理员分别验证权限范围。
- Usage/费用与任务状态分开报告；已知费用小计与费用完整度分别报告；待核实项不清零也不隐藏已知金额。Provider Actual 属于后续可选阶段。
- HVR 不设吞吐、节省比例、任务成功率或预算门禁阈值；业务口径、提醒体验由用户确认。
- 失败、未覆盖、环境限制和数据迟延保留真实状态，不重写历史证据。

## 6. 范围控制

复用 Runtime、Conversation、Thread/Message、Knowledge Manifest、事务外日志、Odoo ORM/Graph/Pivot/List。首阶段建设 Usage Ledger、有效价目、用户费用、预算及轻量 OWL 壳；OpenAI 官方 Usage/Costs reporting 作为后续可选增强。

不改 Security Policy 授权路径、模型路由、Prompt、Mapping、Skill 或工具语义；不建设独立 BI、日志平台、消息队列、规则引擎、用户级 Provider 账单分摊器、预算审批平台或通用计费引擎；不对单任务设上限，不在运行中止任务。预算耗尽时是否暂停新 Task 仍待用户决策，未批准前不新增新任务门禁。

## 7. 风险与回滚策略

- 独立事务增加 DB 写入和连接压力；先测量单 Run/Response 写频及耗时，检查连接关闭，确认失败时 Runtime 不受影响。
- Worker 被强杀时最后一条 Response 可能保持待核实；不能假称可恢复精确 Usage。后续可由 Provider 公共维度核对，但不要求首阶段完成。
- 价格/预算策略未决时暂不推导余额，展示原始 Usage 和未定状态。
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
