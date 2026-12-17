# TV03 — Sunrise 当前库存分组汇总执行报告

## 执行标识与提示词

- 环境：本地非生产 Odoo，odoo18e_llm / 8070，wd_agent 18.0.1.0.45。
- 用户：tv-private-skill-b（普通内部用户、非系统管理员）。
- Thread / Message / Run：41500 / 1727 / 18154f805b044a728d7286dc24e05874。
- 模型：gpt-6-luna；Knowledge Mode：Auto。
- Manifest SHA256：d8e1492bb977a849ca8cf3d413f61f32d2a94b3e76bbee17cc60f9816cf813fe。
- Manifest 编码：mapping.product、mapping.project、mapping.stock、skill.project、skill.stock。

任务原文：

> 请按产品编码和产品名称汇总 Sunrise 项目当前库存的现存数量与预留数量，并计算可用数量（现存数量减预留数量），生成一个可打开的列表视图。

## 结果

Agent 完整物化了 41 行 Sunrise 项目内部库位库存明细，随后尝试调用 execute_local_script 计算汇总。该 Function 返回 script_sandbox_unavailable；没有计算结果、汇总 Dataset 或 List View。Agent 最终明确报告未完成。Usage Ledger Run 的 completed 仅表示模型最终回答已完成，不代表业务任务交付成功。

失败码与事后只读检查一致：wd_agent.worker_image 参数为空。没有修复配置或重交任务。

## Responses 与 Usage

每个 Response 均为 completed，Usage 与本地费用快照完整。Hosted CI 未启用，0 次调用。

| # | Response ID | Input | Cached | Output | 耗时 ms | Functions | USD |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | resp_021f004d95154c1c006b2266131b14819498c473a642e6dd62 | 11,693 | 11,631 | 545 | 7,891 | 4 | 0.000396485 |
| 2 | resp_021f004d95154c1c006b22661af9b481948cee24b39cd804df | 12,779 | 11,690 | 109 | 4,228 | 1 | 0.00030745 |
| 3 | resp_021f004d95154c1c006b22661f491481948be8e789ba40ab1b | 12,968 | 12,776 | 214 | 5,111 | 1 | 0.000258685 |
| 4 | resp_021f004d95154c1c006b22662477a481948fa403e7c6a3816b | 13,231 | 12,965 | 689 | 8,889 | 1 | 0.000507325 |
| 5 | resp_021f004d95154c1c006b22662df9b4819491aaf460961f0fe7 | 14,169 | 13,228 | 859 | 10,155 | 1 | 0.00067933 |
| 6 | resp_021f004d95154c1c006b22663860948194bc8360c79bcb0ffa | 15,074 | 14,166 | 574 | 8,145 | 0 | 0.000542085 |
| 合计 | — | 79,914 | 76,456 | 2,990 | Runtime 47,062 | 8 | 0.00269136 |

注意：Response 3 的数据库实际 ID 请以 evidence/cc02-hvr-runtime-events.jsonl 为准；在报告文件里先以脱敏片段标记，避免误记。

## Function 调用顺序与异常

| Call 序号 | Response 序号 | Function | 结果 |
|---:|---:|---|---|
| 1 | 1 | search_records：project.project | 精确名称查询为 0 条，15 ms。 |
| 2–4 | 1 | describe_model：stock.quant、stock.quant.package、world.depot.inbound.order | 完成。 |
| 5 | 2 | search_records：project.project | 改用模糊名称后找到 1 条，12 ms。 |
| 6 | 3 | describe_model：world.depot.inbound.order.actual.pallet | object_agent_denied；无 active Agent Read grant，3 ms。 |
| 7 | 4 | search_records：stock.quant，local Dataset | 完成；物化 41 行，521 ms。 |
| 8 | 5 | execute_local_script | script_sandbox_unavailable，10 ms；脚本未运行。 |
| — | 6 | 最终回答 | 说明 Worker/Sandbox 不可用，没有声称生成汇总。 |

完整 Function Call ID、参数摘要和错误证据见 evidence/cc02-hvr-runtime-events.jsonl 及 evidence/cc02-hvr-function-failures.jsonl。

## 调用链分析

精确项目名称查询无结果后，Agent 在同一次任务中改用包含匹配并找到 Sunrise；随后查询模型关系及库存，完整物化了 41 行 Dataset。由于 Worker/Sandbox 不可用，必要的本地分组计算失败。Input 79,914，缓存 76,456（约 95.7%）；Runtime 47.062 s，Function 实耗 585 ms。费用为本地价格快照，不是 Provider 账单核对。任务没有重跑、配置没有改动。

## 验收结果

明细 Dataset：完成。分组汇总、可用数量计算、汇总 Dataset/List View：失败，未交付。按 CC-02 HVR 契约保留失败，不自行重跑。
