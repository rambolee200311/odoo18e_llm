# PVT-10 执行报告：Knowledge 顶层 Instructions

**执行日期：** 2026-12-09
**环境：** 本机 Docker Odoo 18 CE，`odoo18e_llm`，`wd_agent 18.0.1.0.17`，真实 Codex in-app browser
**模型：** GPT-6 Luna (`gpt-6-luna`)
**知识模式：** All
**Thread：** 24533（四项任务均在同一 Thread）

## 执行结果

四项原始任务按顺序各提交一次。每项任务完成后，均点击其 Agent 返回的链接，并在真实浏览器新标签打开 List View：

| 任务 | Responses / Function Calls | Runtime | 实际交付链接 | 浏览器打开 |
|---|---:|---:|---|---|
| 1. 荷兰有效联系人 | 3 / 2 | 15.698 秒 | [List View 1213](http://127.0.0.1:8070/odoo/action-1213) | 是 |
| 2. 限定 Rotterdam | 2 / 1 | 9.128 秒 | [List View 1214](http://127.0.0.1:8070/odoo/action-1214) | 是 |
| 3. 增加电话、邮件、上级公司 | 3 / 2 | 12.773 秒 | [List View 1215](http://127.0.0.1:8070/odoo/action-1215) | 是 |
| 4. 改为德国、去掉城市条件并排序 | 2 / 1 | 8.902 秒 | [List View 1216](http://127.0.0.1:8070/odoo/action-1216) | 是 |
| **合计** | **10 / 6** | **46.501 秒** |  |  |

四轮 UI 中都显示 `Knowledge: all`。业务数据和字段值由用户确认；本次只验证任务是否执行、视图链接是否交付并能打开，没有做业务记录核对。第一轮工具参数包含 `country_code`，与原 PVT-10 第一轮未提交该字段不同；这只说明本次创建的 View 配置请求包含该字段，不构成业务验收结论。

## Responses 逐次调用链路

`input` 与 `instructions` 的完整原文、Function 参数与返回值、每次输出、Token、缓存 Token、耗时及 Manifest 均保存在 [runtime-trace.json](runtime-trace.json)。以下为每个请求的摘要；全部请求模型均为 GPT-6 Luna，Instructions 字符数均为 66,097，SHA-256 均为 `4957506d96e82f178d0ba90b08bc0a3200f42866a0cf4ec7984207116d5bbc2b`。

| 任务/请求 | 输入 Token | 缓存 Token | 输出 Token | API 耗时 | 模型输出 / Function Calling |
|---|---:|---:|---:|---:|---|
| 1 / R1 | 31,075 | 0 | 146 | 5.263 秒 | `describe_model(res.partner)`；查 Name、Active、地址、City、ZIP、Country、Country Code。工具 14 ms。 |
| 1 / R2 | 31,464 | 31,072 | 157 | 4.360 秒 | `create_model_view`；客户国家 Netherlands、active、原始请求字段、Name 升序。工具返回 `/odoo/action-1213`，52 ms。 |
| 1 / R3 | 31,711 | 31,461 | 43 | 3.803 秒 | 最终回复并返回 Action 1213 链接。 |
| 2 / R1 | 31,787 | 31,708 | 118 | 5.215 秒 | `create_model_view`；沿用 Netherlands/active/原字段，增加 City = Rotterdam。工具返回 Action 1214，39 ms。 |
| 2 / R2 | 31,995 | 31,784 | 24 | 3.800 秒 | 最终回复并返回 Action 1214 链接。 |
| 3 / R1 | 32,053 | 31,992 | 73 | 4.052 秒 | `describe_model(res.partner)`；查询新增 Phone、Email、Parent Company 字段。工具 1 ms。 |
| 3 / R2 | 32,228 | 32,050 | 94 | 4.477 秒 | `create_model_view`；保留 Netherlands/active/Rotterdam 及前序字段，添加 Phone、Email、Parent Company。工具返回 Action 1215，34 ms。 |
| 3 / R3 | 32,422 | 32,225 | 49 | 4.112 秒 | 最终回复并返回 Action 1215 链接。 |
| 4 / R1 | 32,513 | 32,419 | 117 | 5.288 秒 | `create_model_view`；国家 Germany、active，取消 Rotterdam，保留字段，按 City、Name 升序。工具返回 Action 1216，25 ms。 |
| 4 / R2 | 32,733 | 32,510 | 41 | 3.514 秒 | 最终回复并返回 Action 1216 链接。 |

Agent 最终回复分别为：

1. `[打开有效荷兰联系人 List View](/odoo/action-1213)`，称已展示名称、地址、城市、ZIP、国家名称及国家代码。
2. `[打开有效荷兰鹿特丹联系人 List View](/odoo/action-1214)`。
3. `[打开更新后的有效荷兰鹿特丹联系人 List View](/odoo/action-1215)`。
4. `[打开有效德国联系人 List View](/odoo/action-1216)`。

## Knowledge Manifest、Instructions 与 Conversation

本次四个 Run 的知识模式均为 `all`；每轮加载相同 11 个已发布版本，Knowledge Block SHA-256 均为 `3856bef6c3c65515bb7584a7f95b2af2da08e8b442488302fd8f35ff2eb781a4`：

| Knowledge | 版本 ID / 版本号 |
|---|---:|
| `mapping.contact` | 1 / v1 |
| `mapping.inbound_order` | 4 / v1 |
| `mapping.outbound_order` | 5 / v1 |
| `mapping.product` | 3 / v1 |
| `mapping.project` | 2 / v1 |
| `mapping.stock` | 6 / v1 |
| `skill.inbound_order` | 7 / v1 |
| `skill.outbound_order` | 8 / v1 |
| `skill.package` | 9 / v1 |
| `skill.project` | 10 / v1 |
| `skill.stock` | 11 / v1 |

Instructions 含静态 Runtime 指令和以上当前知识块；同一 Run 的所有 Responses/续调及四轮 All 模式请求均记录相同的实际 Instructions 哈希。每轮 Manifest SHA-256 独立变化（对应 Run/Message），见 `run-summary.json` 和 `runtime-trace.json`。

另使用只读 OpenAI `GET /v1/conversations/{id}/items` 检查同一 Conversation：HTTP 200，25 个 Items（4 user messages、4 assistant messages、5 reasoning、6 function calls、6 function outputs）；选定 Knowledge Block 的固定段首未出现在 Items 中。此只读 Items 请求不是 Responses 请求，不计入上面的 10 次 Responses。Conversation ID 由现有 Odoo Thread 持有；审计文件只保留其 SHA-256，不在报告里暴露原 ID。详见 [conversation-items-audit.json](conversation-items-audit.json)。

对 10 个 Runtime 请求载荷逐一做了离线一致性检查：实际 Instructions 字符串只有一个唯一值；静态指令与知识块拼接哈希和每轮 Manifest 的 Knowledge Block 哈希一致；Knowledge Block 未出现在任一 Responses `input`；Function Calling 续调复用同一 Instructions。详见 [trace-integrity-check.json](trace-integrity-check.json)。

## 与原 PVT-10 对照

| 指标 | 原 PVT-10 | 本次 | 变化 |
|---|---:|---:|---:|
| Responses 请求 | 11 | 10 | −9.1% |
| Function Calling | 7 | 6 | −14.3% |
| 输入 Token | 756,351 | 319,981 | −57.7% |
| 输出 Token | 632 | 862 | +36.4% |
| 缓存输入 Token | 637,287 | 287,221 | −54.9% |
| Runtime 累计耗时 | 45.267 秒 | 46.501 秒 | +2.7% |
| Responses API 请求耗时合计 | 42.795 秒 | 43.884 秒 | +2.5% |

原报告中每轮第一个 Response 输入 Token 为 `30,616 → 60,608 → 90,240 → 120,030`，相邻增长 `+29,992 / +29,632 / +29,790`。本次为 `31,075 → 31,787 → 32,053 → 32,513`，增长 `+712 / +266 / +460`。首尾增量由 89,414 降为 1,438（减少 98.4%）。

这说明旧方式把重复 Knowledge Block 留在 Conversation 历史中，而本次将其放在当前 Response 的顶层 Instructions 后，未随四轮 Conversation Items 逐轮累积。Knowledge 仍须每次请求重新作为 Instructions 提供，因此仍计入输入 Token；本次的输入增量主要随原生 Conversation 中新增用户、助手及工具 Items 缓慢增长。缓存 Token 可以减少重复前缀的处理成本，但不会让这些输入 Token 消失。

原 PVT-10 的逐轮输入 Token 合计为 756,351，本次为 319,981。总 Runtime/API 时间略高约 1.2 秒，故本次收益体现在 Token 和调用数，不是整体延迟降低。新旧两次是不同 Run，模型生成耗时存在波动，不能据此单独推断迁移 Instructions 导致了延迟变化。

## 调用链路效率分析

- **第一轮：** 一次 `describe_model(res.partner)` 发现本任务字段，随后一次 `create_model_view` 并最终回复；无 `res.country` 二次探索，无失败纠错。较原 Run 少一次模型元数据查询、一次 Responses 和一次 Function Call。
- **第二轮：** 直接对现有查询复用上下文并一次 `create_model_view`，不重复 `describe_model`。
- **第三轮：** 新增 Phone/Email/Parent Company 前调用一次 `describe_model`，随后一次 `create_model_view`。元数据查询与新字段有关；同一 Run 内无重复查询。
- **第四轮：** 沿用当前字段，直接一次 `create_model_view` 修改条件及排序。
- 每次 `create_model_view` 后再请求一次 Responses 是模型读取工具结果并作最终回复的正常 Function Calling 续调。没有技术错误、人工提示、任务重试或无效 Function 调用。
- View Generator 本地执行耗时 25–52 ms；`describe_model` 为 1–14 ms。Responses API 共耗时 43.884 秒，占 Runtime 总计约 94.4%，主要时间在模型/API 等待。本次没有本地业务数据加工或大数据传输。
- 从实际链路看，首轮和第三轮的字段发现调用有明确用途；第二、四轮没有重复探索。没有证据表明需要另加工具路由规则或运行时强制路径。

## 验收状态

- **技术集成：** PASS（四轮请求均携带同一知识 Instructions 哈希；Manifest、原生 Conversation 及 Function Calling 续调可追溯；四个 List View 链接均打开）。
- **业务验收：** 等待用户核对。未进行产品运行时或开发侧业务数据正确性检查。
- **需要用户确认：** 最终 List View 字段和业务结果是否符合四项任务。

证据目录还包括四轮任务截图、完整 Runtime JSONL、提取后的完整请求/响应 Trace、统计摘要及 UI 摘要。原 PVT-10 历史证据未修改。
