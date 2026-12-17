# TV02 — 用户请求重跑执行报告（2026-12-16）

## 执行信息

- 环境：本地非生产 Docker Odoo，`odoo18e_llm` / `127.0.0.1:8070`。
- 模块：`wd_agent 18.0.1.0.45`。
- 用户：`tv-private-skill-a`，UID 1344，普通用户，非 `base.group_system`。
- Knowledge Mode：Auto；配置模型：`gpt-6-luna`。
- Thread / Message / Run：41502 / 1731 / `9b8b337935444f1da11b48cfc3d018f4`。
- Manifest SHA256：`089e6a0ff9b87f6e1374292efb371139103863d9288a44c18c5aace45754c9a2`。
- 任务状态：failed；与旧 Thread 41499 / Action 1490 独立，旧记录保留。

任务原文：

> 请生成 Sunrise 项目当前库存明细的可打开列表，显示产品编码、产品名称、仓库、库位、批次、现存数量和预留数量；产品、仓库、库位与批次使用可读取的关联描述字段。

## 实际执行结果

浏览器最终显示“请求未完成（UserError）”，没有创建 Dataset、Action 或可打开列表。调用链在首次 Responses API 流中断；模型没有返回可核实的 Response 对象，Runtime 因而没有调用任何 Function。此结果**没有检验**本次库存查询的 ACL、Agent Read 字段投影、关联范围或批次交付。

服务端 `WD_AGENT_RUNTIME` 记录：

- 1 次 Responses 请求开始，`request_seq=1`；没有 `response_id`，没有实际返回模型 ID。
- 终止异常：`RemoteProtocolError` — `peer closed connection without sending complete message body (incomplete chunked read)`。
- 请求记录耗时 32,480 ms；独立 Usage Run `elapsed_ms=33,499`。
- 0 次 Function 调用，未生成业务结果；用户界面仅显示包装后的 `UserError`。
- Usage 状态为 `pending_verification`；Input、Cached Input、Output Tokens 均未知，Provider 最终 Usage 未取得。费用状态 `partial`，已知小计为 0 USD；这不是零费用结论。Hosted CI 未观察到调用；因 Responses 未完成，CI 会话用量亦没有 Provider 最终 Usage 可核实。

Runtime 事件中的 UTC `logged_at` 起止时间相差约 13 分钟，与 Usage Ledger 的单调时钟耗时约 33.5 秒不一致。现有证据无法区分系统时钟跳变、主机挂起/恢复或其他计时差异，故不推测根因；报告同时保留两种时长来源。

本次失败是 Responses HTTP 流的传输中断证据，不是业务权限拒绝证据。依当前验证纪律，先保留报告，不在本轮再次提交模型任务；没有切换模型、修改 Provider、源码、权限或 Worker 配置。

真实 UI 截图：[TV02 UserError](evidence/cc02-tv02-rerun-20261216-error.png)。

## 验收结论

- TV02 本次：**BLOCKED / NOT DELIVERED**，没有 Dataset、UI 列表、业务字段或数据范围可供验收。
- 不能将旧 Action 1490 的 41 行部分结果改写为本次重跑结果；旧 Run、权限拒绝及缺批次记录仍有效。
- 本次 API Usage 和费用待 Provider/Usage 后续证据核实，不报告虚构 Tokens 或费用。
