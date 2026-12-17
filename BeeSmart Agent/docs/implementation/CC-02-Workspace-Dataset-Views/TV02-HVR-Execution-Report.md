# TV02 — Sunrise 当前库存关联投影执行报告

## 执行标识与提示词

- 环境：本地非生产 Odoo，odoo18e_llm / 8070，wd_agent 18.0.1.0.45。
- 用户：tv-private-skill-b（普通内部用户、非系统管理员）。
- Thread / Message / Run：41499 / 1725 / 81abd51e441f4e609acb59b23b2214d6。
- 模型：gpt-6-luna；Knowledge Mode：Auto。
- Manifest SHA256：d63d4904a5e415e4c14a52b8bfc2f7fcf4d7c7da159093f0d2acd873eebdb7f9。
- Manifest 编码：mapping.product、mapping.project、mapping.stock、skill.project、skill.stock。

任务原文：

> 请生成 Sunrise 项目当前库存明细的可打开列表，显示产品编码、产品名称、仓库、库位、批次、现存数量和预留数量；产品、仓库、库位与批次使用可读取的关联描述字段。

## 交付

创建只读 Dataset Action 1490（/odoo/action-1490）、View 4049，固定模型 wd.agent.result.row。Header 和实际结果表均为 41 行。B 用户浏览器显示 1–41 / 41，六列为产品编码、产品名称、仓库、库位、现存数量、预留数量。

批次列缺失：stock.lot read 被当前 Odoo check_access 拒绝。world.depot.inbound.order.actual.pallet 没有 active Agent Read grant，因而只沿当前可读 inbound_order 项目关联筛选；无法验证仅通过实际托盘关联可追溯的库存是否包含。Agent 在最终消息指出这些限制。本 TV 部分交付。

## Responses 与 Usage

每个 Response 均为 completed；Usage 和本地费用快照完整。Hosted CI 未启用，0 次调用。

| # | Response ID | Input | Cached | Output | 耗时 ms | Functions | USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | resp_04d63d41a8fdef63006b2265c02bd88195a2af1878d03f90d9 | 11,704 | 0 | 700 | 9,815 | 4 | 0.001812925 |
| 2 | resp_04d63d41a8fdef63006b2265c9e6a881959446fd12a66a89fe | 12,945 | 11,701 | 1,281 | 13,700 | 1 | 0.000912935 |
| 3 | resp_04d63d41a8fdef63006b2265d7b93881959b8dcfe99e7e5fcf | 14,280 | 12,942 | 134 | 4,398 | 1 | 0.000363595 |
| 4 | resp_04d63d41a8fdef63006b2265dc4bd88195a7a2ea129f47a7c7 | 14,461 | 14,277 | 800 | 9,914 | 1 | 0.000565695 |
| 5 | resp_04d63d41a8fdef63006b2265e66be881958f1948c18a979ca7 | 15,591 | 14,458 | 123 | 3,979 | 1 | 0.00034763 |
| 6 | resp_04d63d41a8fdef63006b2265ea80c881959f6c70e24b73da31 | 15,861 | 15,588 | 430 | 7,340 | 0 | 0.00040493 |
| 合计 | — | 84,842 | 68,966 | 3,468 | Runtime 50,682 | 8 | 0.00440771 |

## Function 调用顺序与异常

| Call 序号 | Response 序号 | Function | 结果 |
|---:|---:|---|---|
| 1 | 1 | search_records：project.project | 完成，候选 1 条，21 ms。 |
| 2–3 | 1 | describe_model：stock.quant / stock.quant.package | 完成，描述可读库存字段和关联。 |
| 4 | 1 | describe_model：world.depot.inbound.order.actual.pallet | object_agent_denied：无 active Agent Read grant，1 ms。 |
| 5 | 2 | search_records：stock.quant，含 lot_id 投影 | relation_access_denied：stock.lot read 被拒，13 ms。 |
| 6 | 3 | describe_model：stock.lot | odoo_model_access_denied：当前用户 Odoo check_access(read) 拒绝，6 ms。 |
| 7 | 4 | search_records：local Dataset 投影 | 完成，41 行，181 ms。 |
| 8 | 5 | create_dataset_view | 完成，Action 1490 / View 4049，27 ms。 |
| — | 6 | 最终回答 | 报告缺少批次与项目关联范围限制。 |

完整 Function Call ID、参数摘要和拒绝条件见两份 evidence JSONL。

## 调用链分析

本次 8 次 Function 中 3 次权限检查按当前 Odoo ACL/Agent Read 正常拒绝，模型移除不可读的 lot 字段后为允许范围创建完整 Dataset。没有绕过权限或补充授权。Input 84,842，缓存 68,966（约 81.3%），总 Runtime 50.682 s，Function 实耗 262 ms。精确费用为本地有效价格快照，不代表 Provider 账单。

## 验收结果

Dataset-only 交付、41 行物化和只读 UI 打开：通过。批次字段、实际托盘关系及完整业务库存范围：未通过/无法验证。任务不重跑。
