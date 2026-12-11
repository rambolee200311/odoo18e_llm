# TV04 Runtime 最小消减后执行报告

日期：2026-12-11（Asia/Shanghai）  
TV04 状态：**CLOSED — TECHNICAL PASS**（用户确认：2026-12-11）  
结果：**任务完成，CMR XLSX 已通过真实 Odoo UI 下载；业务内容待用户核验。**  
提交次数：**1 次**；模型：**GPT-6 Luna**；未重试、未切换模型、未修改产品或知识资产。

## 1. 验证任务与环境

- 本地测试 Odoo：`http://127.0.0.1:8070/odoo`，数据库沿用 `odoo18e_llm`。
- Odoo UI 用户：用户资料页标题标识为 `TV-PRIVATE-SKILL-B`，对应本次要求的测试用户 B。
- Thread：`30787`；Message：`961`；Run：`053edea8e1324b47917da7268da7b27c`。
- 知识模式：`Auto + Manual`。Composer 中仅手工勾选 Shared Skills 分组的 `My CMR`；未勾选本人 My CMR 或 Public Skills。
- 原始用户任务：`帮我生成出库订单 OO202611092750 的 CMR。`
- 上传文件名：`CMR_A4_Template.xlsx`。原始文件为 9,167 bytes，SHA-256 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`；上传时文件名与原文件一致。

任务提交时间为 2026-12-11 09:07:26.933 CST；Runtime `task_completed` 时间为 09:10:22.856 CST，总运行时间 175.698 秒。UI 最终显示生成的 `CMR_OO202611092750.xlsx` 附件卡片及 Download 操作。通过该 Download 操作下载到本机后，XLSX 为 10,899 bytes，SHA-256 `46f79b0f6591bf7e8bf383dcc2d4bf112efc43ccac5ddedd130c17f9187d0dff`。文件类型识别为 Excel 2007+，ZIP/XLSX 结构测试通过。该检查只验证文件可读及交付，不核对 CMR 业务内容、版面或二维码是否正确。

## 2. Knowledge Manifest

首个 Responses 请求前 Manifest 写入成功；五次请求的 Manifest、Knowledge Block 及 Instructions 哈希保持一致，没有证据缺失或解析警告。

- Manifest SHA-256：`a274ce5d0f8b8eb444275b5754fee72db5d297d215dcdaff0b8e25ad8fe340ca`
- Knowledge Block SHA-256：`ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`
- Instructions SHA-256：`a920daa8719663a201db6afc3a33844b0adf5d5f0f3b839d3fc7f46b183334a3`，30,629 字符。
- Shared Private Skill：`My CMR` v2，Version ID `921`，owner ID `1344`；该版本由 Composer 手工选择，并由别名 `CMR` 自动命中。
- 实际一并加载：Contact、Outbound Order、Project、Stock 四个 Mapping（均 v1）；Outbound Order Skill v1（自动别名命中，并被 My CMR 引用）；Stock Skill v1（被 My CMR 引用）。
- 未加载 Inbound Order、Package、Project Skill，也未加载用户 B 自己的同名 Private Skill。

实际 Manifest 完整内容见 [knowledge-manifest.json](knowledge-manifest.json)。

## 3. Responses 请求、Token 与时间

每个 Responses 请求均返回 HTTP 200 并有 `responses_request_completed` 终态；Runtime 最后记录 `task_completed`。实际请求参数中五次均未包含 `max_output_tokens`。本 Run 没有 `response.incomplete` 事件。

| # | Responses 耗时 | 输入 Token | 输出 Token | 缓存输入 Token | Function 调用 | Hosted CI 调用 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 23.929 秒 | 21,447 | 833 | 0 | 1 | 6 |
| 2 | 9.336 秒 | 17,157 | 400 | 15,609 | 5 | 0 |
| 3 | 8.961 秒 | 18,452 | 441 | 17,154 | 6 | 0 |
| 4 | 24.690 秒 | 26,376 | 1,349 | 18,449 | 2 | 6 |
| 5 | 99.996 秒 | 43,552 | 8,002 | 19,805 | 0 | 18 |
| **合计** | **166.912 秒** | **126,984** | **11,025** | **71,017** | **14** | **30** |

Runtime 总耗时为 **175.698 秒**，Function 本地执行累计 **358 ms**。另有 Conversations 创建 1 次、Files 上传 1 次、Hosted CI 输出文件读取 2 次、临时 OpenAI File 删除 1 次，相关 HTTP 请求均返回 HTTP 200。没有估算 API 费用。

## 4. Function Calling 调用链

14 次 Odoo Function 全部成功：`describe_model` 8 次，`search_records` 6 次。完整参数、完整原始返回和单次耗时保存在 [runtime-raw.log](runtime-raw.log) 与 [trace-events.json](trace-events.json)。

| # | 工具及参数摘要 | 返回摘要 | 耗时 |
|---:|---|---|---:|
| 1 | `describe_model(world.depot.outbound.order)`，发现订单字段 | 19 个字段 | 85 ms |
| 2 | `search_records(world.depot.outbound.order)`，订单号等于 `OO202611092750` | 1 条订单 | 103 ms |
| 3 | `describe_model(stock.warehouse)` | 4 个字段 | 6 ms |
| 4 | `describe_model(project.project)` | 4 个字段 | 9 ms |
| 5 | `describe_model(world.depot.outbound.order.product)` | 4 个字段 | 4 ms |
| 6 | `describe_model(world.depot.outbound.order.pack.info)` | 4 个字段 | 4 ms |
| 7 | `search_records(stock.warehouse)`，按订单仓库 ID 查询 | 1 条记录 | 24 ms |
| 8 | `search_records(world.depot.outbound.order.product)`，按订单关联查询 | 3 条产品行 | 60 ms |
| 9 | `search_records(world.depot.outbound.order.pack.info)`，按订单关联查询 | 1 条包装组 | 9 ms |
| 10 | `describe_model(world.depot.outbound.order.pack.product)` | 3 个字段 | 2 ms |
| 11 | `describe_model(res.partner)` | 11 个字段 | 1 ms |
| 12 | `describe_model(res.company)` | 2 个字段 | 9 ms |
| 13 | `search_records(res.partner)`，读取前序查询得到的 3 个联系人 ID | 3 条联系人 | 22 ms |
| 14 | `search_records(product.product)`，读取前序查询得到的 3 个产品 ID | 3 条产品 | 20 ms |

调用依次完成模型字段发现、订单查询、仓库/项目/产品行/包装关系发现与查询、联系人及产品资料读取。没有 Function 报错或模型参数重试；任务采用 Hosted Code Interpreter 文件生成路径，没有调用 View Generator 或本地 `execute_local_script`。

## 5. Hosted Code Interpreter 与文件交付链

共 30 次 Hosted Code Interpreter 调用：Responses 1、4、5 分别 6、6、18 次；全部状态为 `completed`。

- 首批调用列举 `/mnt/data`，确认附件已挂载，并读取 Spreadsheet Skill 与 API Quick Start 文档。
- 后续再次列举文件并重复读取相同文档；一次 `artifact_tool` 工作簿导入尝试没有产生可见输出。
- 第五次 Responses 中，CI 使用 `openpyxl.load_workbook` 读取原始 XLSX 工作簿结构，输出工作表、打印区域及 A4 单页设置；随后生成 `/mnt/data/CMR_OO202611092750.xlsx`，并调用 LibreOffice 导出及渲染 PDF。CI 输出报告生成文件及单页渲染结果。此处只记录执行输出，不据此判定业务字段、二维码或视觉内容正确。
- Runtime 随后从 Hosted CI 容器读取生成文件和图像输出，最终在 Odoo 对话中显示 XLSX 附件卡片。真实 UI 下载成功，证明文件交付链闭合。

本次不检查 CMR 中的地址、订单字段、Instructions、二维码内容或打印外观；这些结果由用户打开文件核验。

## 6. 调用效率与性能分析

- **继续请求原因：** 前四次 Responses 返回模型工具调用，Runtime 执行请求后继续同一 Conversation；第五次在 Hosted CI 完成模板读取、数据写入、渲染及文件输出后返回终态文本。没有因预算耗尽而被 Runtime 中止。
- **有效调用：** 14 次 Odoo 工具均为读取任务所需元数据或订单关联资料；CI 的工作簿读取、生成、输出及回传完成了文件交付。
- **重复/低效调用：** 30 次 CI 中，Spreadsheet Skill/API 文档被多次读取；前面多次目录/文件信息检查没有立即生成文件。模型最终仍成功，但重复检查延长了链路。
- **性能瓶颈：** 第五次 Responses 耗时 99.996 秒，占 Runtime 总耗时约 56.9%；本地 Odoo Function 总执行仅 358 ms，主要时间消耗在模型/Hosted CI 请求，而非 ORM。
- **可能更短的链路（事后分析）：** 首次确认模板挂载后读取 Spreadsheet 文档一次，完成业务数据查询与工作簿加工，再直接交付。该建议只用于解释调用效率，不构成 Runtime 强制路径或开发需求。

## 7. 与此前 TV04 对比及消减效果

### 最接近的 Auto + Manual / My CMR Run

对照 2026-12-10 的 Luna Auto + Manual Run（Thread 30681、Message 848，加载 My CMR v2）：6 次 Responses、11 次 Function、2 次 CI；输入/输出/缓存 Token 为 106,271 / 2,022 / 86,603；Runtime 52.184 秒。模型当时只检查目录和文件大小，没有读取工作簿，也没有交付文件。

| 指标 | 此前 Auto + Manual Run | 本次消减后 Run | 变化 |
|---|---:|---:|---:|
| Responses | 6 | 5 | -1 |
| Function Calling | 11 | 14 | +3 |
| Hosted CI | 2 | 30 | +28 |
| 输入 / 输出 / 缓存 Token | 106,271 / 2,022 / 86,603 | 126,984 / 11,025 / 71,017 | +20,713 / +9,003 / -15,586 |
| Runtime 时间 | 52.184 秒 | 175.698 秒 | +123.514 秒 |
| Odoo 中生成文件 | 否 | 是，可下载 | 已交付 |

两轮 Knowledge Block 哈希相同，但本轮做了更多 CI 工作，不能把成功单独归因于某一项 Runtime 变更。

### 先前达到 max_output_tokens 的 Manual + Inline Run

此前 Manual + Inline Run 为 6 次 Responses、16 次 Function、39 次 CI，输入/输出/缓存 Token 为 144,352 / 14,759 / 83,852，197.621 秒。CI 曾在其临时目录生成工作簿，但第六次 Responses 输出达到 12,000 Token 后不完整，文件未交付到 Odoo。本次为 Auto + Manual 且加载 Private My CMR，任务文本及知识条件不同，因此不是严格控制变量比较。

### 本次最小消减的实际效果与边界

1. **固定输出 Token 参数：** 五次实际 API 请求均未传 `max_output_tokens`，请求 5 输出 8,002 Token 后完整返回，Run 正常结束并交付文件。消减已在真实 Runtime 生效。
2. **因果边界：** 本次单个 Responses 输出均未超过旧的 12,000 Token 值；因此本 Run 不能证明同一任务必然会被旧限制截断。它证明当前不再强制发送该固定预算，并成功完成本轮，而不是单独证明删除预算是成功的唯一原因。
3. **`response.incomplete`：** 本 Run 没有不完整响应，故新处理分支未被实际触发；相关行为沿用此前 Runtime 最小消减实施报告及测试证据。
4. **64 KiB 本地脚本限制：** 本 Run 使用 Hosted Code Interpreter，未调用 Local Script Executor；所以本次没有验证该限制删除对本任务的直接影响。
5. **仍存在的问题：** 成功交付耗时约 176 秒；30 次 CI 中存在重复读取工具文档及重复检查。用户仍需核验 CMR 业务内容和格式。

## 8. 执行状态

- **技术交付：PASS** — 真实 Odoo UI 中生成 XLSX 附件；真实 Download 操作成功；文件结构可读。
- **Runtime：PASS** — 5/5 Responses 有完成记录，14/14 Function 成功，30/30 Hosted CI 完成，`task_completed` 持久化。
- **业务结果：待用户核验** — 本报告未做业务数据或版面正确性核对。
- **代码/知识/架构文档：未修改**；没有重试、没有模型切换，也没有运行代码测试。

## 9. 本 Run 证据

- [完整 Runtime 原始日志](runtime-raw.log)：逐次 Responses 请求/输出、Token、Function 参数与返回、CI 代码/输出、错误及 HTTP 状态。
- [结构化事件](trace-events.json)
- [实际 Knowledge Manifest](knowledge-manifest.json)
- [运行汇总](run-summary.json)
- [提交前 UI 快照](ui-before-submit.txt)；[最终 UI 快照](ui-final.txt)
- [提交前截图](tv04-runtime-reduction-before-submit.png)
- [最终交付截图](tv04-runtime-reduction-final.png)
- [生成文件](CMR_OO202611092750.xlsx)
- [用户任务文本](user-task.txt)

## 10. TV04 关闭判定（用户确认）

TV04 正式状态为 **CLOSED — TECHNICAL PASS**。本次关闭采用以下验收结论：

- Shared Private Skill 使用能力：**PASS**。
- Knowledge Manifest 及关联知识加载：**PASS**。
- Runtime 执行及文件生成能力：**PASS**。
- Odoo UI 文件交付及下载：**PASS**。
- CMR 具体业务内容及版面：**保留用户核验状态**，不作为本次技术验证关闭的阻断条件。

本次成功不单独归因于移除 `max_output_tokens`。实际请求未传该参数且任务成功，但本 Run 不能证明该变更是成功的唯一原因。重复 Hosted CI 调用和本次执行耗时仅作为后续效率观察项，不转化为当前开发需求。

此前失败、未完成和对照验证报告均作为历史证据保留，未覆盖或改写；本次关闭只更新 TV04 的当前技术验收状态，不更改历史 Run 的结果。Runtime 最小消减的影响边界及本次执行证据详见本报告第 7 节及上列原始证据链接。
