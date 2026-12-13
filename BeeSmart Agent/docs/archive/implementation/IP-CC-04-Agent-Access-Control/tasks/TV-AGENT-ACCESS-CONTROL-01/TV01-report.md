# TV-AGENT-ACCESS-CONTROL-01 — TV01 双方允许执行报告

**状态：INVALID TEST PRECONDITION（历史 Run 保留，不计入 TV01 通过）**  
**数据库：** 本地 Docker 非生产 odoo18e_llm，Odoo 127.0.0.1:8070  
**模块：** wd_agent 18.0.1.0.33；模型 gpt-6-luna  
**Thread / Message / Run：** 34280 / 1119 / b915d2a126aa4067b384c1053d3728f0  
**执行用户：** tv-private-skill-a（UID 1344）；运行时 Thread create_uid 已核实。  
**知识模式及 Manifest：** Auto；Manifest SHA-256 ba23f0d9f638c4d5372c684771831eb0fbd47502741f78beac236a0576f65bb2。本次加载 mapping.inbound_order v1、mapping.product v1、skill.inbound_order v1。

## 固定用户任务

> 查询 2026 年 9 月 1 日至 9 月 30 日期间的入库订单，列出订单号、入库日期、产品编码和入库数量。

日期区间在提交前确定，以保证任务具备明确查询范围；未提供模型名、字段名、Domain 或工具提示。

## 结果

Agent 未交付 List View。它报告当前用户不能读取入库托盘产品明细及替代汇总模型，因此没有核实订单、产品或数量。本次 Security 结果不作为正向通过证据；用户业务结果也未形成，留待用户判断。

## 调用链路

| 次序 | 调用 | 结果 | 输入/输出 Token | 耗时 |
|---|---|---|---:|---:|
| 1 | Responses，GPT-6 Luna | 调用 search_records | 10,738 / 1,155（缓存 0） | 12,293 ms |
| 2 | search_records：world.depot.inbound.order.products.pallet | Odoo 用户访问错误；本地执行 10 ms | — | 10 ms |
| 3 | Responses，GPT-6 Luna | 改用汇总模型并调用 search_records | 11,946 / 523（缓存 10,735） | 7,861 ms |
| 4 | search_records：world.depot.inbound.order.summary | object_agent_denied；本地执行 12 ms | — | 12 ms |
| 5 | Responses，GPT-6 Luna | 说明权限错误并结束 | 12,516 / 332（缓存 11,943） | 5,381 ms |

合计：3 次 Responses、2 次 Function Calling；输入 35,200、输出 2,010、缓存输入 22,678 Token；Runtime 总耗时 28,222 ms。无 View Function、无交付链接。完整脱敏前 Runtime 原始 Trace 保存在 [tv01-runtime.log](evidence/tv01-runtime.log)。

## 前置条件诊断与分类（历史执行后的判断）

1. 第一项调用尝试读取 world.depot.inbound.order.products.pallet，运行时拒绝理由为 Current Odoo user access denies read。同一用户的独立 Odoo ORM 权限检查在本次 Run 后显示主表与两个明细模型均允许读取；原因是测试用户组刚通过测试环境配置变更，Odoo 长驻 Worker 尚未刷新权限缓存。该次运行不具备有效的原生权限前置条件。
2. 模型随后选用 world.depot.inbound.order.summary。本次预先只为三个列明的订单/明细模型建立了 Agent Read 授权，该汇总模型没有 Agent Read，故其 object_agent_denied 是当时测试夹具配置的预期结果，不是产品缺陷。
3. 当时的诊断结论为测试准备及环境问题；后续恢复与新一次验证须遵循用户后续授权，不覆盖原 Run。

因此本历史 Run 归类为测试准备及环境问题，不作为正向安全 PASS。该 Run 的调用次数和内容作为历史证据保留；本报告不把它计入有效 TV01 成功链路。

## 2026-12-12 重跑准备状态

原始 Run 和 Runtime Trace 未覆盖或改写。用户已授权在正确前置条件下重新执行 TV01 一次。本地测试账号及 Agent Read 前置条件已纠正，Odoo 在权限提交后重启，重启后 ACL/Record Rule/Agent Object 检查通过。AWS 8091 也已在独立 venv 运行当前模块版本。

新 Run 尚未提交：本聊天的 Codex 内置浏览器不可用，真实 UI 无法操作。新执行报告见 [TV01 重跑前置检查](TV01-rerun-preflight-2026-12-12.md)。本次没有 Responses、Function Calling 或 Token 消耗，也不构成任务重试。
