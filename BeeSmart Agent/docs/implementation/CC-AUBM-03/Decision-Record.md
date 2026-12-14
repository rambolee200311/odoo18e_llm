# CC-AUBM-03 — 产品决策记录

| 属性 | 内容 |
|---|---|
| 状态 | Closed 2026-12-14; user accepted final HVR and recorded limitations |
| 日期 | 2026-12-14 |
| 范围 | PD-AUBM-01、08、10、11 |
| 授权 | 用户已批准在本地 Docker Odoo 完成实现、L1/L2、最终完整业务 HVR |

## PD-AUBM-01 — 月预算与新任务提交

**选择 B，已批准。**

- 未设置当前月预算的用户不受消费限制。
- 已设置月预算时，当前 Europe/Amsterdam 预算月的权威已知消费达到或超过额度，暂停提交新任务。
- 运行中的任务继续执行；已知消费可使余额为负数。
- 管理员追加预算后，剩余金额大于 0 时恢复新任务提交。
- 未知费用、`pending_usage` 或 `rate_missing` 不触发任务拒绝；已知 partial 金额继续计入消费。
- 不设置单任务 Token、费用、耗时、Response 或 Function 次数限制，不增加运行中止或审批流程。

## PD-AUBM-08 — 预算提醒

**选择 A，已批准。**

- 80% 与 100% 已知预算消费阈值发送 Odoo 站内提醒。
- 每个用户、每个预算月、每个阈值最多提醒一次。
- 历史补价不得触发已结束预算月份的实时提醒。
- 提醒记录与通知发送失败不得阻断任务。

## PD-AUBM-10 — 跨用户运营数据管理

**选择 A，已批准。**

- 复用现有 `base.group_system` 查看和管理全部用户 Usage、Spend、月预算及预算调整记录。
- 普通用户只能查看自己的运营数据。
- 不新增权限组或替代授权机制。

## PD-AUBM-11 — 数据保留

**选择 A，已批准。**

- 长期保留 Usage、费用快照、历史价格、预算及调整记录。
- 不新增自动删除机制；继续遵循企业数据治理要求。

## 固定集成验收要求

按批准范围完成本地 Docker Odoo 的 L1/L2 与完整业务 HVR，并分别记录 Security、Technical Delivery、Usage/Cost Accuracy、Business Acceptance：

1. 每个 Response 仅汇总其最新费用快照一次。
2. Analytics 与预算使用权威精确金额口径。
3. 历史 `rate_missing` 补算保留原始消费月份。
4. 真实 Hosted CI 费用按已观察容器引用去重；未知费用明确标记。
5. 每项真实模型任务记录完整 Responses、Function Calling、Token/缓存、Hosted CI、耗时、Usage/费用和执行状态链路。

Provider Usage/Costs 导入及对账仍明确排除。不得扩大到独立 BI、预算审批平台、客户收费、自动删档或其他运行时限制。

## 决策依据

- [SRS-AUBM v0.1 §11](../../design/analytics-usage-budget/SRS-AUBM-v0.1-Draft.md#11-产品决策记录)
- [TDD-AUBM v0.1](../../design/analytics-usage-budget/TDD-AUBM-v0.1-Draft.md)
- [CC-AUBM-03 v0.1](../../design/analytics-usage-budget/CC-AUBM-03-Analytics-Budgets-Final-HVR-v0.1-Draft.md)
- 用户于 2026-12-14 批准的 PD-AUBM-01/08/10/11 决策。
