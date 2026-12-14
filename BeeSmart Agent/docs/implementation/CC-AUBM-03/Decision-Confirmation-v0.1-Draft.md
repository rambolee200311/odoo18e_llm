# CC-AUBM-03 — 剩余产品决策确认 v0.1 Draft

| 属性 | 内容 |
|---|---|
| 状态 | 已批准；请求原文保留。最终决策见 [Decision Record](Decision-Record.md) |
| 日期 | 2026-12-14 |
| 依据 | [SRS §11](../../design/analytics-usage-budget/SRS-AUBM-v0.1-Draft.md#11-待决产品决策)、[CC-AUBM-03](../../design/analytics-usage-budget/CC-AUBM-03-Analytics-Budgets-Final-HVR-v0.1-Draft.md#4-不在范围及待决项) |
| 已关闭前置 | CC-AUBM-01、CC-AUBM-02 已关闭；PD-AUBM-02/03/04/05/09 已批准 |

## 决策请求

请确认以下四项，以冻结 CC-AUBM-03 的预算、提醒、管理员访问和数据保留口径。建议值仅供评审，不视为已批准。

### PD-AUBM-01 — 月预算不足时新任务的提交策略

适用范围是用户的已知预算消费达到或超过当月额度时，新 Task 的提交行为；已开始的 Task 始终运行至结束，不新增单任务额度、运行中止或人工审批流程。

- **A（建议）：** 预算仅作管理和提示；允许提交新 Task，剩余额度可以为负。
- **B：** 当已知消费达到或超过额度时，拒绝新 Task 提交；管理员调整预算后恢复提交。
- **C：** 指定其他阈值或提交行为。

选择：`A / B / C（请说明）`

### PD-AUBM-08 — 预算提醒

SRS 草案建议预算使用达到 80% 和 100% 时通过 Odoo 站内提醒。

- **A（建议）：** 80% 与 100% 阈值，Odoo 站内提醒；每个用户每个预算月、每个阈值最多通知一次。超过 100% 的提醒不影响正在执行的任务。
- **B：** 不发送预算提醒。
- **C：** 指定阈值、渠道、重复频率及历史补价导致阈值变化时的提醒行为。

选择：`A / B / C（请说明）`

### PD-AUBM-10 — 跨用户运营数据管理范围

PD-AUBM-05 已批准现有 `base.group_system` 管理价格目录；此决策只覆盖跨用户 Usage/Spend 查询、预算维护与调整记录。

- **A（建议）：** 复用 `base.group_system` 查看全部用户 Usage/Spend，并维护全部用户月预算和调整记录；不新增权限组。
- **B：** 仅允许 `base.group_system` 查看全部 Usage/Spend，预算只能维护本人，或指定其他权限安排。
- **C：** 指定新权限组及其精确读写范围。

选择：`A / B / C（请说明）`

### PD-AUBM-11 — 运营数据保留

涵盖 Usage Run/Response、费用快照与分项、历史价格版本、预算和调整记录、提醒记录。

- **A（建议）：** 长期保留全部运营及审计记录，不自动删除；按项目数据治理流程处理用户停用/删除。
- **B：** 指定各类记录的保留年限及到期后的处理方式。

选择：`A / B（请说明年限和到期处理）`

## 已明确排除的决策范围

- Provider Usage/Costs 导入及公司级对账（PD-AUBM-06）和 Provider Project 选择（PD-AUBM-07）不属于 CC-AUBM-03；按用户明确要求不建设 Provider 对账系统，不需为本 CC 批准这些事项。
- 本地消费口径、USD 精度、`Europe/Amsterdam`/UTC、人工维护价格和不回填旧 Usage 已分别按 PD-AUBM-02/03/04/05/09 批准，不在此重复确认。

## 获批的最终集成验证要求

以下验证范围已由用户明确批准，纳入 CC-AUBM-03；它们不是额外的产品策略决策：

1. 同一 Response 只汇总当前最新费用快照一次；保留的旧代次不重复计入 Analytics 或预算。
2. Analytics 和预算消费使用权威精确十进制金额；不得先按货币展示位数舍入，也不得把浮点展示投影作为预算金额来源。
3. 历史 `rate_missing` 补算沿用原始 Response 的 `Europe/Amsterdam` 消费日期/月，不按补算时间重新归月。
4. 用真实 Hosted CI Response 验证返回的 Usage、容器引用和费用记录；相同容器引用仅计价一次。缺失容器引用或有效费率时，保留已知费用并将未知部分明确标记为 pending/rate_missing，不能按 Function/CI 调用次数推算 session。
5. 在本地 Docker Odoo 完成自动化、集成验证和最终完整业务 HVR。使用 Odoo ORM、原生 List/Form/Graph/Pivot，OWL 负责工作台组合及交互。

## 实施边界

决定获批后按 [CC-AUBM-03 冻结契约](../../design/analytics-usage-budget/CC-AUBM-03-Analytics-Budgets-Final-HVR-v0.1-Draft.md)实施。不建设独立 BI 引擎、预算审批平台或 Provider 对账系统；不扩大到其他项目或环境。最终 HVR 结果与每项真实模型调用链路按现有验收要求记录，失败和未验证事项如实保留。
