# TV-PRIVATE-SKILL-01 / TV04 — ATR（CC Supplement 01）

日期：2026-12-10  
**验证结果：Odoo 环境配置 PASS；TV04 用户任务 FAIL（未生成 CMR 文件）。**  
关联文件：[补充契约](../CC-Supplement-01.md) · [IHR](../IHR-CC-Supplement-01.md) · [原 TV04 诊断报告](../TV04-Diagnostic-Report.md)

## 1. 验证条件

- 用户：测试用户 B；通过真实 Odoo 登录表单进入。只手工选择 Shared Skills 分组中的 A 所共享 `My CMR` Private Skill；B 自己的同名 Skill 和其他 Public Skills 均未手工勾选。
- 模式：Auto + Manual。实际自动选择结果及关联 Mapping 以本次 Manifest 为准。
- 模型：GPT-6 Luna（Runtime Trace：`gpt-6-luna`）。
- Thread：`30677`；Message：`836`；Run：`742fcb92b83a41e885c823583d609922`。
- 固定用户任务：`帮我生成出库订单 OO202611092750 的 CMR。`
- 附件：`CMR_A4_Template.xlsx`，从 `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx` 通过真实 UI 上传。
- 提交：一次；未附加技术提示、未人工干预模型工具选择、未重试。
- Odoo Docker 服务有效 `limit_time_real=1800`，任务期间服务保持运行；其他产品、知识及 OnlyOffice 配置未变。

## 2. 结果

Runtime 于 **2026-12-10 09:54:28.898 UTC** 记录 `task_completed`，总耗时 **87.695 秒**。9 次 Responses 请求均有完成事件；用户消息及助手最终回复在真实 UI 中显示，未复现原 Run 的未提交消息现象。

Agent 最终答复称本轮未检测到可访问的 Excel 模板，请用户重新上传，因此无法生成 CMR。UI 中用户消息仍显示 `CMR_A4_Template.xlsx` 附件，助手消息下没有生成的 Excel 附件或下载链接。故本次用户任务未完成，结果为 **FAIL / 无文件交付**；未打开业务结果作正确性核验。

OnlyOffice 预览和下载只对生成文件验收。本次没有生成文件，因此两项均为 **N/A（未验证）**，并非功能失败。原始输入附件卡片仍显示 Odoo 的 Preview / Download 操作；本轮未额外点击，以免把输入附件预览误作生成文件验收。

界面证据：[提交前状态](before-submit.jpg) · [发送后状态](after-submit.jpg) · [最终对话](after-final.jpg) · [最终 DOM 快照](ui-final.txt)

## 3. 任务执行链路

### 3.1 Responses 请求

| # | 请求耗时 | 输入 / 输出 / 缓存 Token | 本次模型输出及后续动作 |
|---:|---:|---:|---|
| 1 | 7.690 s | 15,626 / 257 / 0 | 自动生成语义标题；调用 `describe_model` 查看 `world.depot.outbound.order` 的 16 个字段。 |
| 2 | 6.810 s | 16,447 / 211 / 15,609 | `search_records` 按订单号查询出库订单，返回 1 条。 |
| 3 | 20.212 s | 22,494 / 540 / 16,444 | 执行 6 次 Hosted Code Interpreter 调用；并行描述 5 个模型：出库产品行、出库托盘组、托盘产品行、仓库、项目。 |
| 4 | 10.688 s | 18,291 / 186 / 16,903 | 查询该订单产品明细，返回 3 条。 |
| 5 | 5.170 s | 18,713 / 65 / 18,288 | 查询该订单的托盘组，返回 1 条。 |
| 6 | 10.540 s | 19,003 / 455 / 18,710 | 再次检查 Hosted Code Interpreter 的 `/mnt/data`；查询订单关联字段失败，收到 `tool_failed` / `ValueError`。 |
| 7 | 6.007 s | 19,367 / 203 / 18,857 | 查询仓库 ID 4、项目 ID 1，并描述 `res.partner` 的 10 个字段。 |
| 8 | 6.029 s | 20,031 / 162 / 19,364 | 查询 3 条联系人记录及公司 ID 1。 |
| 9 | 10.780 s | 20,581 / 889 / 20,028 | 返回最终答复：声称模板不可访问；无后续 Function、无文件交付。 |
| **合计** | **83.926 s 请求耗时** | **170,553 / 2,968 / 144,203** | Runtime 总耗时 87.695 s。 |

Runtime 累计用量：输入 **170,553**、输出 **2,968**、缓存输入 **144,203 Token**（约占输入 84.5%）。API 费用未从实际计费数据取得，故不估算。

### 3.2 Function Calling

共 **15 次**（14 成功、1 失败），本地工具累计执行 **276 ms**。完整参数、原始返回及逐次耗时均保存在 [完整 Runtime Trace](runtime-raw.log)；下表保留可读摘要。

| # | 请求序号 | Function | 参数与结果摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | `world.depot.outbound.order`，16 字段描述成功。 | 14 ms |
| 2 | 2 | `search_records` | `billno = OO202611092750`，返回 1 条订单。 | 101 ms |
| 3 | 3 | `describe_model` | `world.depot.outbound.order.product`，5 字段描述成功。 | 10 ms |
| 4 | 3 | `describe_model` | `world.depot.outbound.order.pack.info`，4 字段描述成功。 | 3 ms |
| 5 | 3 | `describe_model` | `world.depot.outbound.order.pack.product`，3 字段描述成功。 | 2 ms |
| 6 | 3 | `describe_model` | `stock.warehouse`，5 字段描述成功。 | 3 ms |
| 7 | 3 | `describe_model` | `project.project`，4 字段描述成功。 | 9 ms |
| 8 | 4 | `search_records` | 产品行按关联订单号筛选，返回 3 条。 | 42 ms |
| 9 | 5 | `search_records` | 托盘组按关联订单号筛选，返回 1 条。 | 24 ms |
| 10 | 6 | `search_records` | 在出库订单上读取 `project.company_id.name`、仓库和项目联系人路径；失败：`ValueError`，工具对模型返回通用 `tool_failed`。未修改或诊断此工程错误。 | 6 ms |
| 11 | 7 | `search_records` | `stock.warehouse` ID 4，返回 1 条。 | 19 ms |
| 12 | 7 | `search_records` | `project.project` ID 1，返回 1 条。 | 15 ms |
| 13 | 7 | `describe_model` | `res.partner`，10 字段描述成功。 | 10 ms |
| 14 | 8 | `search_records` | `res.partner` IDs 13、624、1646，返回 3 条。 | 13 ms |
| 15 | 8 | `search_records` | `res.company` ID 1，返回 1 条。 | 5 ms |

### 3.3 Hosted Code Interpreter 与模板传递证据

- 本 Run 有 **7 次** Hosted Code Interpreter 调用，Trace 中均记录为 `completed`：Request 3 六次、Request 6 一次。
- 可见脚本包括两次检查 `/mnt/data`，以及读取 Hosted Code Interpreter 内置 spreadsheet Skill 文件；Request 6 还检查 `/mnt/data` 下的递归文件列表。
- 首个 Responses 用户文本包含“User-provided files are mounted in the Hosted Code Interpreter container”提示；其 Code Interpreter 工具配置每次带有 10 个 `file_ids`。HTTPX 日志还记录 2 次 `POST /v1/files` 返回 200。**这只证明有文件上传 API 请求成功，不证明其中包含目标模板或 Hosted Code Interpreter 已能按文件名读取它。**
- Runtime 完整 Trace 没有单独记录这些 Code Interpreter 调用的 stdout 或文件名到 `file_id` 映射；模型最终表示模板不可访问。因此，当前证据无法确定文件在上传、Conversation 到 Hosted CI 挂载、路径发现或模型解释的哪一步丢失/未识别。未修改附件链路，也未再做独立文件传递实验。

## 4. Knowledge Manifest

- 选择模式：`auto_plus_manual`；Manifest 写入成功，任务请求日志记录 `knowledge_manifest_persisted=true`。
- Manifest SHA-256：`61d308115befe6122bc6a2733180d6a27982746e8a1d8d4c34aecde03950150e`
- Knowledge Block SHA-256：`ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`
- 实际加载：Private `My CMR` v2（版本记录 921，Owner 1344，手工选择并被 CMR 别名自动匹配）；Public Outbound Order Skill v1（版本记录 8）；Public Stock Skill v1（版本记录 11）；Contact、Outbound Order、Project、Stock Mapping（版本记录分别为 1、5、2、6，均为 v1）。
- 自动选择也加入了 Outbound Order Skill 及其引用，并从 Private CMR Skill 加载关联 Mapping；没有把全部 Mapping / Skill 注入上下文。

完整清单：[knowledge-manifest.json](knowledge-manifest.json)。

## 5. 与 TV02 及原 TV04 对比

| 指标 | TV02：A / Manual | 原 TV04：B / Auto + Manual | 本次 TV04：B / Auto + Manual |
|---|---:|---:|---:|
| Responses | 8/8 完成 | 6 次启动，5 次完成；第 6 次无终态 | 9/9 完成 |
| Function Calling | 17（15 成功、2 失败） | 13（已完成调用均成功） | 15（14 成功、1 失败） |
| Hosted CI 调用 | 7 | 10 | 7 |
| 输入 / 输出 / 缓存 Token | 155,876 / 7,755 / 126,669 | 已完成请求部分合计 99,224 / 2,239 / 83,316；未终结请求用量未知 | 170,553 / 2,968 / 144,203 |
| Runtime 时间 | 119.575 s | 未完成；已完成 Responses 请求合计 64.689 s | 87.695 s |
| 用户消息持久化 | 是 | 否，未提交事务关闭后消息不存在 | 是，消息及最终答复显示在 Thread |
| CMR 文件交付 | 成功生成；OnlyOffice 预览成功；下载未独立确认 | 未完成，无文件 | 未生成；助手要求重新上传模板 |

TV02/原 TV04 数值及结论沿用历史报告，不改写。与 TV02 比，本次少 2 次 Function、少 32 次模型秒数，但输入 Token 多 9.4%；输出 Token 较少。与原 TV04 相比，本次产生了完整 Runtime 终态和持久化消息，但没有完成文件任务。

将实时时限设为 1800 后，本 Run 在 87.695 秒完成，未重现原 Run 的无终态/消息回滚现象。但它在 120 秒内结束，且任务内容以模板不可访问告终；因此该单次对照**不能证明**原 Run 中断必由 120 秒时限触发，也不能证明模板传递问题得到解决。它只证明本次进程实际运行 1800 配置并完成了任务生命周期。

## 6. 调用链路效率及问题分类

- **必要调用：** 首次发现订单字段、读取订单本身、产品行和托盘组、获取联系人与公司相关数据，均服务于生成任务；工具执行累计仅 276 ms。
- **探索较碎：** Request 3 同时探索了多个相关模型并运行 6 次 Hosted CI 检查；Request 7/8 再分别查询仓库、项目、联系人及公司。它们增加了 Requests 和输入 Token，然而模型仍未完成模板处理。
- **无效/失败调用：** 第 10 个 Function 因关联字段路径抛出 `ValueError`；之后模型改用分步读取并拿到记录。Hosted CI 先后检查 `/mnt/data`，但模型最终仍判断模板不可访问；Trace 缺 stdout，不能判断两次目录检查是否返回相同结果。
- **性能瓶颈：** 83.926 秒耗在 9 次 Responses（约占 Run 的 95.7%）；最长 Request 3 为 20.212 秒。ORM/元数据工具时间远低于模型及 Hosted CI 链路。最大瓶颈不是 `limit_time_real` 的实际等待，而是任务链路未能识别模板。
- **可能更短的链路：** 依据已有 Mapping/Skill 直接读订单、产品行和仓库关联信息，减少分散的模型描述与二次关联读取；失败的关系字段路径可由工具明确反馈支持的访问方式。当前 CC 未授权修改这些产品能力，所以这里只作事后分析，不转成运行路径门禁。
- **本轮明确的能力结果：** Odoo HTTP 实时时限没有终止 Run；文件生成路径没有完成。文件具体不可见原因仍未由此次受限实验定位。

## 7. 证据与文件

- [完整 Runtime 原始日志](runtime-raw.log)：含逐次请求完整输入/输出、Usage、函数参数与结果、异常及 HTTPX 事件。记录中 opaque `encrypted_content` 是 API 返回的加密内容；凭据扫描没有在普通字段发现 API Key，也没有发现本次临时密码。
- [结构化逐次摘要](runtime-summary.json)
- [本次 Knowledge Manifest](knowledge-manifest.json)
- [原始用户任务](tv04-user-task.txt)
- [最终 UI 快照](ui-final.txt)
- [执行前日志时间标记](log-start-utc.txt)
- [环境实施记录](../IHR-CC-Supplement-01.md)
- [原始失败及诊断证据](../TV04-Diagnostic-Report.md)（保持原样）

## 8. 验收状态

- CC 补充环境实施：**PASS**（Docker Odoo 实际有效值 1800，服务重启及本地 HTTP 可用）。
- Runtime 生命周期与证据：**PASS**（9/9 Responses 完成，`task_completed`，Message 836 显示在 Thread，Manifest 有效）。
- TV04 用户任务：**FAIL / 未交付**（无 CMR 文件）。
- OnlyOffice 预览、生成附件下载：**N/A**（本轮没有生成文件）。
- 业务内容验收：**未通过开发方核对；由用户判断**。开发方不检查业务结果正确性。
- 后续重试：**本 CC 不执行**；按用户规范保留结果并等待评审。
