# TV01 — 出库订单单模型 Dataset 执行报告

## 执行标识与提示词

- 环境：本地非生产 Odoo，odoo18e_llm / 8070，wd_agent 18.0.1.0.45。
- 用户：tv-private-skill-b（普通内部用户、非系统管理员）。
- Thread / Message / Run：41498 / 1723 / f06897eee9bf449282f50cfa149d2b4c。
- 模型：gpt-6-luna；Knowledge Mode：Auto。
- Manifest SHA256：14351ff5d76d0005bdf4628b6d05432aac74c41e81b8c557d466b5ad9dcb47a4。
- Manifest 编码：mapping.outbound_order、mapping.project、skill.outbound_order、skill.project。

任务原文：

> 请列出项目名称包含 Hoymiles、订单日期为 2026 年 9 月的出库订单，生成可打开的列表视图，包含订单号、订单日期、Reference、关联出库单号和出库日期。

## 交付

创建 Dataset Action 1489（/odoo/action-1489）、View 4047，模型 wd.agent.result.row。只读查询确认 Header row_count=248，结果表实际 248 行。日期范围为 2026-09-01（含）至 2026-10-01（不含），项目名称包含 Hoymiles。

实际 Schema：订单号、订单日期、Reference、出库日期（源字段 o_date）。普通用户浏览器打开了结果列表。关联出库单号没有交付；o_date 不等于关联 picking 的完成日期。本 TV 部分通过。

## Responses 与 Usage

每个 Response 均为 completed，Usage 与本地价格快照完整。Hosted CI 未启用，0 次调用。

| # | Response ID | Input | Cached | Output | 耗时 ms | Functions | USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | resp_0f5245c5a1c481d2006b2265649df08190a3f5f3e7b03988dd | 8,465 | 0 | 138 | 5,443 | 1 | 0.00112705 |
| 2 | resp_0f5245c5a1c481d2006b226569446481908e37da1b631e87d4 | 8,791 | 8,462 | 212 | 4,933 | 2 | 0.00023167 |
| 3 | resp_0f5245c5a1c481d2006b22656f041c81909a380b072c1b8cb6 | 9,177 | 8,788 | 394 | 6,358 | 1 | 0.00033343 |
| 4 | resp_0f5245c5a1c481d2006b226574f2a48190bc035f34fcfc4615 | 9,615 | 9,174 | 455 | 5,772 | 1 | 0.00037429 |
| 5 | resp_0f5245c5a1c481d2006b22657adda48190a7e109ccbbca8d00 | 10,320 | 9,612 | 215 | 4,280 | 1 | 0.000292045 |
| 6 | resp_0f5245c5a1c481d2006b22657f47fc8190aaa1c4b0357c4718 | 10,579 | 10,317 | 172 | 3,973 | 1 | 0.000221845 |
| 7 | resp_0f5245c5a1c481d2006b22658377f481908097fdf2d4702ed9 | 10,899 | 10,576 | 275 | 4,734 | 0 | 0.00028356 |
| 合计 | — | 67,846 | 56,929 | 1,861 | Runtime 38,907 | 7 | 0.00286389 |

## Function 调用顺序与异常

| Call 序号 | Response 序号 | Function | 结果 |
|---:|---:|---|---|
| 1 | 1 | describe_model：world.depot.outbound.order | 完成，检查 billno/date/reference/project/picking_Out。 |
| 2–3 | 2 | describe_model：world.depot.outbound.order；stock.picking | 完成，检查 o_date 和 Picking name/date 字段。 |
| 4 | 3 | search_records，local 投影包含 picking_Out | business_data_access_denied；源字段读取检查遇到 AccessError，113 ms。 |
| 5 | 4 | search_records，local Dataset 投影 | 完成；后续 Dataset 核对为 248 行，87 ms。 |
| 6 | 5 | search_records，缩减字段投影 | 再次 business_data_access_denied，26 ms；底层具体拒绝字段日志未确定。 |
| 7 | 6 | create_dataset_view | 完成，创建 Action 1489 / View 4047。 |
| — | 7 | 最终回答 | 说明关联出库单号未加入。 |

Function call_id、响应关联、参数摘要、错误层级和返回摘要均在 evidence/cc02-hvr-runtime-events.jsonl 与 cc02-hvr-function-failures.jsonl 中。

## 调用链分析

Agent 检查字段后先尝试关系投影；第一次投影明确请求 picking_Out 并遭到源数据读取拒绝。随后在同一 Run 内缩减字段后再次尝试，但仍被拒绝。之后成功完整物化其余字段，创建 Dataset View。两次权限拒绝没有返回部分 Dataset。总 Function 耗时由 Usage Ledger 记录为 383 ms，Provider Responses 用时占主要部分。输入 67,846 token，缓存 56,929（约 83.9%）。精确费用是本地定价快照，不是 Provider 账单核对。

## 验收结果

Dataset、列表 Action、248 行完整物化、普通用户 UI 打开：通过。关联出库单号列：未交付。任务不重跑。
