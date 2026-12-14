# CC-AUBM-02 — Approved Product Decision Record

| 属性 | 内容 |
|---|---|
| 状态 | Approved 2026-12-14; implementation authorized |
| 决策人 | Product owner (user approval in project conversation) |
| 适用范围 | CC-AUBM-02 Pricing & Spend; downstream references use the same decisions |
| 依据 | [SRS](../../design/analytics-usage-budget/SRS-AUBM-v0.1-Draft.md#11-待决产品决策)、[TDD](../../design/analytics-usage-budget/TDD-AUBM-v0.1-Draft.md)、[CC](../../design/analytics-usage-budget/CC-AUBM-02-Pricing-and-Spend-v0.1-Draft.md) |

## Approved decisions

| ID | Approved decision | Implementation consequence |
|---|---|---|
| PD-AUBM-02 | 本地逐 Response Usage × 有效价格作为用户及 Task 的内部消费依据。已知 partial 费用计入消费；未知分项保留 `pending` / `rate_missing`。 | 每个 Response 保存费用分项和状态；Run/Task 小计只累加已知金额，同时保留完整度状态。Provider Actual 不作为用户/Task 消费依据。 |
| PD-AUBM-03 | 价格、费用及预算统一使用 USD，首期不做汇率转换。逐 Response 费用保留足够计算精度，不得先按货币展示精度舍入再汇总。 | 使用十进制计算及未舍入金额快照；仅展示层可按 USD 货币精度格式化。 |
| PD-AUBM-04 | 使用 `Europe/Amsterdam` 作为价格生效日、统计日期及月度预算周期的业务时区；数据库时间沿用 Odoo UTC 存储规范。 | UTC Response 时间换算为 Amsterdam 日期后匹配价格生效区间；不改变数据库时间存储。 |
| PD-AUBM-05 | 现有 Odoo 系统管理员手工维护价格；每周核价，新增或切换模型时核价。保留价格来源、核价时间及核价人，不新增权限组、自动爬价服务或 Cron。 | 价格记录使用 `base.group_system` ACL；价格版本包含来源、核价时间、核价人；无自动抓取或计划任务。 |

## Preserved constraints

- Provider 调价新增版本，不覆盖已用历史价格及费用计算依据。
- 每次 Response 使用实际返回模型和适用计价条件。
- 无适用价格时记录 `rate_missing`，保留 Usage，后续可追加补算且不阻断任务。
- 已知费用部分继续计入消费小计；未知部分不假设为零。
- Cached Input 从 Input 总数中拆分，不重复计费。
- Hosted CI 使用已观测 container/session 引用去重，不按 Function/CI call 数推断计价 session。
- CC-AUBM-02 不实施预算额度门禁、Provider 对账、Analytics 工作台或真实模型验证。

## Approval history

2026-12-14: 用户批准 PD-AUBM-02、PD-AUBM-03、PD-AUBM-04 和 PD-AUBM-05，并授权依据冻结的 CC-AUBM-02 开始实施。此前的决策请求由本记录取代；历史请求文件名和待批状态不再作为当前决策依据。
