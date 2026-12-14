# CC-AUBM-03 — Analytics, Budgets & Final HVR v0.1

| 属性 | 内容 |
|---|---|
| 状态 | Closed 2026-12-14；冻结契约及批准的验收结果归档 |
| 依赖 | CC-AUBM-01/02 已关闭；PD-AUBM-01/02/03/04/05/08/09/10/11 已批准；PD-AUBM-06/07 Provider 对账范围排除 |
| 依据 | [SRS](SRS-AUBM-v0.1-Draft.md)、[TDD](TDD-AUBM-v0.1-Draft.md)、[Implementation Plan](Implementation-Plan-AUBM-v0.1-Draft.md) |

## 1. 目标

使用 OWL 组合界面把用户自己的 Usage、估算费用和月预算，以及管理员的跨用户 Analytics、价格和预算管理呈现在 BeeSmart Agent 中。使用 Odoo 原生 Graph/Pivot/List/Search/Form。此 CC 承担完整端到端 HVR；此前 CC 只做自动化/集成验证。Provider 对账不属于第一阶段。

## 2. 工作台布局

页面从上到下：Usage / Spend / Budgets 导航；日期范围与明确时区；普通用户固定为本人范围、管理员可筛用户；Model、Thread、Task、Skill/Version、Status；Usage 指标卡；Local Estimate 的已知小计与费用完整度；Budget、Known Consumed、Remaining 和提醒状态；Metric/Group by/Line/Bar 图表区；Usage/Responses/Budget Adjustments 原生 Odoo List/Pivot drill-down。Provider Actual 仅在后续增强获批后再增加。

Analytics 指标含每日活跃用户数、每用户任务数、平均任务费用及平均耗时、模型费用分布、Cached Input 比例、Skill 使用次数、失败/中断 Task 的已知费用。Skill 关联任务费用用作非加总的探索维度；若一个 Task 加载多个 Skill，每个 Skill 的关联值可重复反映同一 Task，但不得将 Skill 分组金额相加成公司总费用，也不得解释成 Skill 的因果效果。

布局和 OpenAI Platform 的实际 Usage/Spend 控件依据见 [SRS §5](SRS-AUBM-v0.1-Draft.md#5-analytics-工作台布局草案) 与[官方 Usage/Spend 说明](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs)。OWL 仅负责全局筛选、KPI 和导航，所有数据由 ORM ACL/Record Rules 服务端约束。界面不显示 Prompt/输出全文、Function 参数结果或业务行数据。

## 3. 范围

- Usage/Spend OWL 工作台与原生 Graph/Pivot/List drill-down。
- 普通用户 My Usage / My Budget；管理员全局查询、价目和预算维护及调整历史。
- 显示 Usage unknown、已知费用小计、费用完整度、rate_missing 和预算提醒。
- 月预算、追加/调整 append-only 历史和经批准的提醒阈值/渠道/频率。
- ACL/Record Rules、跨公司数据域、导出范围自动化及集成验证。
- 最终 HVR：在本地 Docker Odoo 环境使用有代表性的普通用户和管理员完成实际 Runtime 用量到工作台展示、价格估算、预算调整和提醒展示，并验证真实 Hosted CI 用量及费用记录。Security、Technical Delivery、Usage/Cost Accuracy、Business Acceptance 分别记录；不要求 Provider 对账。

## 4. 冻结的运行与运营策略

未设置月预算不限制消费。已设置预算时，当前 Amsterdam 月份的已知消费达到或超过额度则暂停提交新任务；只有管理员追加后余额大于 0 才恢复。运行中任务继续执行并可形成负余额；未知费用/`rate_missing` 不拒绝新任务；不增加单任务 Token、费用、耗时、Response 或 Function 次数限制。预算达到已知消费的 80%/100% 时发送每用户每月每阈值最多一次的 Odoo 站内提醒；历史补价不向已结束预算月份发送实时提醒。`base.group_system` 管理全部用户运营数据和预算；普通用户仅查看本人。运营与审计记录长期保留，不自动删除。

不建设专用图表/BI 引擎、预算审批工作流或客户计费。Provider reconciliation 与 Project 级账单核对明确排除，PD-AUBM-06/07 不作为 CC-03 依赖。其余计价、USD、Amsterdam/UTC 与价格维护口径见已批准的 PD-AUBM-02/03/04/05/09。

## 5. 交付与验收

1. L1/L2 验证用户/管理员数据域、直接 RPC 不能扩权、统计筛选及 ORM read_group、导出、状态显示。
2. L1/L2 验证 DAU/任务数包含失败和 Incomplete Run、平均完整任务费用的分母、partial Run 已知小计另列、Cached Input 比例只用已知 Token，以及模型费用、Skill 使用和多 Skill 非加总费用的聚合口径。
3. 最终 HVR 验证普通用户可见本人范围、管理员可见获批全局范围；完整可用筛选、图表、列表 drill-down；按批准的费率/时区展示金额。
4. 预算调整产生可审计历史；提醒按已批准规则运行且不阻断 Runtime。
5. Skill 关联费用不参与全局费用求和；多个 Skill 关联同一 Task 时不重复计入公司总费用。
6. 技术/权限通过不等于业务成本口径被接受；业务接受由用户判断。未决或不可提供数据明确列为 deferred。
7. 按已批准 PD-AUBM-01/08/10/11 验证：只有配置预算且权威已知消费达到/超过额度才暂停新的任务提交；运行中任务继续；未知费用不拒绝；提醒、权限和长期留存符合决策记录。
8. 不设预定节省、性能或任务成功阈值，不重做 CC-01/02 已通过的组件用例。

## 6. 关闭记录

用户于 2026-12-14 批准关闭 CC-AUBM-03，接受 ATR-RUN-015 的 18/18 定向结果和真实模型 HVR；接受并保留测试阶段错误计价的原始/修正快照及历史提醒偏差；接受 Hosted CI `rate_missing`，不虚构费用。不追加独立 HVR。Hosted CI 有效价格维护及历史补算、管理员实际 UI、完整模块回归 ATR-RUN-012 的 3 Fail / 9 Error 分类，以及历史 PVT、TV、HVR 遗留事项转入 BeeSmart Agent v1.0 产品发布验收。

| 版本 | 日期 | 变更 | 状态 |
|---|---|---|---|
| v0.1.1 | 2026-12-14 | 记录用户批准关闭和接受限制；冻结范围、实施结果及原始证据不变。 | Closed |
9. 最终集成必须验证同一 Response 的历史费用快照不得重复汇总；Analytics 与预算消费按权威精确金额计算；历史缺价补算仍归属原始 Response 的消费月份；真实 Hosted CI Usage/费用依据观察到的容器引用去重计价，未知分项明确标记。
10. HVR 在本地 Docker Odoo 执行；完成普通用户与管理员运营流程，真实模型请求逐项留存执行报告和 Responses/Function/Token/缓存/Hosted CI/耗时/可核实费用调用链路。

## 6. Negative Architecture Principles 对照 (NP-01–NP-33)

依据 [NP v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 逐条审查：

| ID | 评审 |
|---|---|
| NP-01 | 符合：无本地任务规划器。 |
| NP-02 | 符合：Analytics 不预设业务任务方案。 |
| NP-03 | 符合：界面不补偿模型推理。 |
| NP-04 | 符合：Manifest 只提供筛选引用，不重复找知识。 |
| NP-05 | 符合：不使用 Prompt 替代业务知识。 |
| NP-06 | 符合：不建任务专属 Skill。 |
| NP-07 | 符合：不建设知识平台。 |
| NP-08 | 符合：界面不复制完整业务数据集。 |
| NP-09 | 符合：原生报表分页，不设记录数上限。 |
| NP-10 | 符合：复用 ORM/Graph/Pivot/List。 |
| NP-11 | 符合：Analytics 与业务临时数据分开。 |
| NP-12 | 符合：无数据处理引擎。 |
| NP-13 | 符合：聚合服务端完成，不由 LLM 处理大规模计算。 |
| NP-14 | 符合：不新增中间层。 |
| NP-15 | 符合：不判断任务业务结果。 |
| NP-16 | 符合：技术指标和用户业务接受独立记录。 |
| NP-17 | 符合：不限制隔离执行。 |
| NP-18 | 符合：只读取运营记录，不写入 ERP 业务记录。 |
| NP-19 | 符合：复用原生视图，只添加轻量 OWL 组合层。 |
| NP-20 | 符合：展示任何现有任务链路，不强制执行方式。 |
| NP-21 | 符合：业务任务个例失败不自动扩展功能。 |
| NP-22 | 符合：HVR 检查项不会成为生产任务门禁。 |
| NP-23 | 符合：分析/告警失败不阻断任务。 |
| NP-24 | 符合：复用既有 Runtime、Usage 数据和原生视图。 |
| NP-25 | 符合：完整人工 HVR 只在最终整合 CC。 |
| NP-26 | 符合：无独立 BI 或财务范围扩张。 |
| NP-27 | 符合：治理原则不进入 Runtime。 |
| NP-28 | 符合：不改变 Function 语义。 |
| NP-29 | 符合：不要求模型通过试错使用管理界面。 |
| NP-30 | 符合：不改变既有工具错误反馈。 |
| NP-31 | 符合：无需 Local Data Workspace 中转。 |
| NP-32 | 符合：HVR 故障按实际原生 API/数据证据分类。 |
| NP-33 | 符合：优先 Odoo 原生 Graph/Pivot/List，不重造报表引擎。 |

## 7. 版本记录

| 版本 | 日期 | 修订 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-14 | 吸收评审：扩展运营指标并明确 Skill 费用非加总与预算决策待批。 | Frozen |
| v0.1.1 | 2026-12-14 | 纳入用户批准的最终集成检查：Response 快照去重、精确金额、历史补价月份归属、真实 Hosted CI Usage/费用；列明剩余产品决策。 | Superseded by v0.1.2 |
| v0.1.2 | 2026-12-14 | 记录 PD-AUBM-01/08/10/11 的最终批准结果，冻结全部 CC-AUBM-03 产品口径并授权实施与本地 Docker HVR。 | Frozen; implementation authorized |
