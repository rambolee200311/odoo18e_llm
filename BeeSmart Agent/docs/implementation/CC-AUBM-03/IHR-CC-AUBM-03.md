# IHR-CC-AUBM-03 — Analytics, Budgets & Final HVR

| 属性 | 内容 |
|---|---|
| CC | CC-AUBM-03 Analytics, Budgets & Final HVR |
| 日期 | 2026-12-14 |
| 状态 | Closed 2026-12-14；用户接受已记录限制及转入 v1.0 产品发布验收的事项 |
| 决策依据 | [已批准产品决策](Decision-Record.md)；[冻结 CC 契约](../../design/analytics-usage-budget/CC-AUBM-03-Analytics-Budgets-Final-HVR-v0.1-Draft.md) |
| 验证依据 | [ATR](ATR-CC-AUBM-03.md)、[HVR](HVR-CC-AUBM-03.md)、[最终验收报告](Final-Acceptance-Report.md) |

## 1. 实施结果

在既有 BeeSmart Agent Usage Ledger、Pricing/Spend、Odoo ORM 及报表能力之上完成 CC-AUBM-03。OWL 只负责 Analytics 工作台筛选、KPI、图表组合与导航；Usage、费用、预算和访问范围由既有 ORM/ACL/Record Rules 承载；明细继续使用原生 Odoo List、Form、Graph、Pivot。未新增独立 BI、计费或预算审批系统，也未改变 Runtime/模型策略。

模块版本为 `18.0.1.0.39`。更新内容详见 [定向 ATR](ATR-CC-AUBM-03.md) 和 [源代码 diff](../../../wd_agent)。

## 2. 交付内容

- **Analytics 工作台：** 支持 Amsterdam 日期范围、模型、Thread、Task、Task/Usage 状态、Skill/Version 筛选；提供 Usage/Spend/Budgets 面板、指标卡、Known Spend 图表，以及原生明细视图入口。普通用户固定为本人数据；`base.group_system` 管理员可跨用户查询。
- **指标与精度：** Usage 汇总 Responses、Token、Function、Hosted CI、耗时和任务状态；费用使用最新逐 Response 快照且每个 Response 仅计一次。ORM 汇总使用精确 Decimal 字符串，不以 Float 投影或货币显示舍入作为消费来源。Skill 费用维度不参与公司总额重复加总。
- **预算：** 使用 Europe/Amsterdam 月界；无预算用户不受限。已配置预算时，已知消费达到/超过月额度会暂停新任务提交，运行中任务不终止；已知 partial 费用计入消费，未知/缺价不拒绝任务，余额可为负。管理员追加后剩余金额大于 0 时恢复提交。
- **提醒：** 80%/100% Odoo 站内提醒按用户、预算月、阈值幂等；提醒错误不阻断 Runtime；历史补价不会对结束月份发实时提醒。
- **管理和保留：** 复用 `base.group_system` 管理全体 Usage、Spend、价格、月预算及调整记录；普通用户仅访问自己的运营记录。Usage、费用快照、历史价格、预算、调整与提醒记录无自动删除机制。
- **响应缓存拆分修正：** CC-AUBM-03 真实 Usage 集成发现 CC-AUBM-02 原有公式只扣除 Cached Read，非零 Cache Write 又被额外加在完整 Input 之上。现按 `uncached = input - cached - cache_write` 计价；输入分类缺失时不推算 uncached，分类矛盾时将该拆分留为 pending。原费用快照保留，以新 `calculation_correction` 代次更正，不回写历史。

## 3. 决策与范围

按 PD-AUBM-01/02/03/04/05/08/09/10/11 实施；决策正文见 [Decision Record](Decision-Record.md)。Provider Usage/Costs 对账、预算审批、客户收费、自动核价/爬价、自动删除以及单任务资源上限均未实施。未修改 Mapping、Skill、Prompt、模型策略或 Agent Security 架构。

## 4. 环境与变更边界

- 本地 Docker Odoo：`127.0.0.1:8070`；数据库：`odoo18e_llm`；模块：`wd_agent 18.0.1.0.39`。
- 通过本地 Docker one-shot 升级及定向测试更新模块；测试完成后恢复常驻 Odoo 8070。
- 未操作 AWS、8091 或 8069。
- 真实 HVR 仅使用合成 CSV；无客户/联系人/财务业务数据上传到模型。
- 未临时授予或更改 Odoo 用户权限组。普通用户 UI 与管理员 ACL/ORM 分别验证；管理员完整工作台 UI 登录没有单独验证，见 HVR 限制。

## 5. 已知事项

1. 实际 Hosted CI 返回 1 个唯一容器 session、3 次 Hosted CI 调用，但当前本地价格目录没有适用 Hosted CI 价格。模型 Token 已知费用保留，session 费用标为 `rate_missing`，总成本状态为 partial；没有按调用数或猜测时长估价。
2. 初代费用计算错误曾使 80% 和 100% 提醒在 2026-12-14 03:41:49 UTC 发送。更正后的消费低于阈值；已发送通知作为历史审计记录保留且不撤回，也没有因更正再次发送。相关异常在 [真实任务报告](HVR-Real-Model-Task-01.md) 中列明。
3. 用户于 2026-12-14 批准关闭 CC-AUBM-03，接受 ATR-RUN-015、真实模型 HVR、历史错误费用快照/提醒记录及 Hosted CI `rate_missing`；不改写原始运行事实。
4. Hosted CI 有效价格维护与补算、管理员真实 UI、全量回归 3 Fail / 9 Error 分类及历史 PVT/TV/HVR 遗留评审转入 BeeSmart Agent v1.0 产品发布验收，不作为重新打开本 CC 或追加 HVR 的条件。

