# TV-PRIVATE-SKILL-01 — TV04 Manual + Inline Skill 对照执行报告

日期：2026-12-10（UTC）  
结论：**Hosted CI 成功发现并读取原始工作簿，在 CI 本地生成了 CMR Excel 并渲染为单页 PDF；BeeSmart Agent Run 因 Responses 输出达到 `max_output_tokens` 而未完成，文件没有交付到 Odoo 对话。**  
本轮用户任务状态：**INCOMPLETE / 未交付**。未重试，未修改产品代码或知识资产。

## 1. 执行结论

本轮按批准条件使用 GPT-6 Luna、新 Thread、Manual 模式，只选择 Public `Outbound Order Skill` 与 `Stock Skill`，没有选择任何 Private Skill。My CMR v2 的完整任务要求被直接写入用户任务。提交前 UI 证据显示上述两个 Public Skill 已勾选，两个同名 Private Skill 均未勾选。任务只提交一次。

本轮相较此前“模板不可见”的 Luna Run，Hosted CI 不仅看到挂载文件，还读取了 `.xlsx` 内的 OOXML 工作簿及工作表内容。最后一次 Responses 中，CI 使用 Python `zipfile`、`xml.etree.ElementTree`、`qrcode` 等读取模板、写入 CMR 工作簿和二维码；日志显示生成 `/mnt/data/CMR_OO202611092750.xlsx`（11,634 bytes），LibreOffice 渲染结果为 1 页，并执行了文本及单元格检查。

但是第 6 次 Responses 达到 `max_output_tokens`（输出 12,000 tokens）后没有返回完整终态。Runtime 以 `UserError: 模型响应未完成: max_output_tokens。` 结束 Run。Odoo UI 只显示“请求未完成（UserError）”，没有生成附件卡片或可下载链接。生成的文件只在 Hosted CI 临时目录中有执行证据，未交付给 Odoo 用户，因此不能算作任务完成或业务验收通过。

本轮没有独立核对 CMR 业务字段是否正确。CI 中的单页渲染及文本检查属于模型执行链路的技术输出，不代表业务数据正确性验收。

## 2. 执行环境与输入

| 项目 | 实际值 |
|---|---|
| Odoo 环境 | 本地 Docker 测试实例，`http://127.0.0.1:8070`，数据库 `odoo18e_llm` |
| Odoo 用户 | 测试用户 B，UID 1345 |
| 模型 | GPT-6 Luna（Runtime `gpt-6-luna`） |
| Thread / Message / Run | `30683` / `855` / `a8edb155c27e4e7884562f9ff090e289` |
| 知识选择模式 | Manual |
| 手工选择 | Public Outbound Order Skill、Public Stock Skill |
| 未选择 | 所有 Private Skill，包括 My CMR |
| 提交 | 真实 Odoo UI，新 Thread，单次提交；无中途人工干预或用户级重试 |
| 开始至终止 | 197.621 秒（2026-12-10 10:57:01.917–11:00:19.538 UTC） |
| 原始模板 | `CMR_A4_Template.xlsx`；SHA-256 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1` |

固定任务文本保存在 [user-task.txt](user-task.txt)。

## 3. 实际 Knowledge Manifest

Manifest 在首个 Responses 请求前解析并记录成功。完整内容见 [knowledge-manifest.json](knowledge-manifest.json)，完整事件见结构化 Trace。

| 类型 | 知识 | 版本 | 来源 |
|---|---|---:|---|
| Mapping | `mapping.outbound_order` | v1 | `skill.outbound_order` 关联 |
| Mapping | `mapping.stock` | v1 | `skill.stock` 关联 |
| Skill | `skill.outbound_order` | v1 | Composer 手工选择 |
| Skill | `skill.stock` | v1 | Composer 手工选择 |

没有加载 `My CMR` Private Skill。My CMR v2 的操作要求来自本轮用户消息。

- Manifest SHA-256：`5513fe4106b0775ae3a0ae7becc352190dd6264c3ebc536da3009d6f61ff237b`
- Knowledge Block SHA-256：`1c948c733a45ce195f717d284c2728e32608bbb57df44cf3c1bd0df344b1cc03`
- Instructions SHA-256：`bb5468ddc7648c083b1b5998cbaf5463f8a6abe1000a6c9661e39f4485b3c648`
- Instructions 长度：28,009 字符

相较此前加载 Private My CMR v2 的 Luna Run，本轮公共知识只包含 Outbound Order 与 Stock 的两个 Mapping 和两个 Skill。该 Manifest 差异符合本次批准的 Manual 选择方式，不构成提交前阻断条件。

## 4. Responses 与 Token

前五次 Responses 完成；第六次 API 请求返回 HTTP 200，但响应状态因达到输出上限而不完整。Token 汇总包含第六次未完成响应的已计量用量。

| # | 结果 | API 耗时 | 输入 Token | 输出 Token | 缓存输入 Token | Function 调用 | Hosted CI 调用 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | completed | 7.091 s | 14,793 | 171 | 0 | 1 | 0 |
| 2 | completed | 15.289 s | 17,674 | 344 | 14,776 | 1 | 4 |
| 3 | completed | 7.727 s | 16,364 | 368 | 15,699 | 5 | 0 |
| 4 | completed | 21.788 s | 23,345 | 754 | 16,361 | 5 | 7 |
| 5 | completed | 22.802 s | 25,200 | 1,122 | 17,581 | 4 | 7 |
| 6 | incomplete: `max_output_tokens` | 120.080 s | 46,976 | 12,000 | 19,435 | 0 | 21 |
| **合计** | **6 次请求；5 次完成、1 次不完整** | **194.777 s API 累计** | **144,352** | **14,759** | **83,852** | **16** | **39** |

Runtime 总耗时为 **197.621 秒**。Responses API 每次请求的输入、输出及完整用量保存在 [runtime-raw.log](runtime-raw.log) 和 [trace-events.json](trace-events.json)。

## 5. Function Calling 链路

16 次 Odoo Function Calling 全部成功完成：`describe_model` 8 次、`search_records` 8 次，工具执行累计 222 ms。没有 Function 错误。

| Responses | 工具调用摘要 | 结果摘要 |
|---:|---|---|
| 1 | `describe_model(world.depot.outbound.order)` | 探索出库订单模型字段及关系 |
| 2 | `search_records(world.depot.outbound.order)`，按订单号查询 | 命中 1 条订单 |
| 3 | 5 次 `describe_model`：订单、仓库、出库产品行、包装组、包装产品行 | 获取发货仓库、货物与包装关系字段 |
| 4 | 3 次 `search_records`：仓库、产品行、包装组；2 次 `describe_model`：联系人、公司 | 分别返回 1 个仓库、3 条订单产品行、1 个包装组 |
| 5 | 4 次 `search_records`：联系人、公司、卸货公司、包装产品行 | 前三项各命中 1 条；包装产品明细查询返回 0 条（不是工具错误） |
| 6 | 无 Odoo Function | 模型转入模板内容读取、工作簿生成及输出检查；响应最终未完成 |

逐次 Function 名称、参数、返回值及耗时均保留在原始 Trace。没有调用 View Generator；该任务采用 Office 文件生成链路。

## 6. Hosted Code Interpreter 执行证据

共观察到 **39 次 Hosted CI 调用，39 次均返回 `completed` 状态**。分布为 R2 四次、R4 七次、R5 七次、R6 二十一次。关键阶段如下：

1. R2、R4、R5 重复检查 `/mnt/data` 并浏览 Hosted CI 的 Spreadsheet Skill/API 文档。目录输出显示文件 `file-Y8b5q4nch7q2HJLiekNwqm-CMR_A4_Template.xlsx` 已挂载。若按是否推进任务衡量，前几轮主要是文件发现和重复查阅文档，没有读取工作簿内容。
2. R6 尝试 `artifact_tool` 导入后，改用 `zipfile` 与 XML 解析读取模板中的工作簿、工作表、共享字符串、样式和合并单元格信息。因此本次有实际工作簿内容读取证据，不再是只有目录/文件大小检查。
3. R6 的 Python 代码在 Hosted CI 目录生成 `CMR_OO202611092750.xlsx`，输出记录大小为 **11,634 bytes**，并加入 Loading Reference 二维码。
4. CI 使用 LibreOffice 转 PDF，日志报告 **1 页**，并对导出的文本和生成单元格进行程序检查；随后展示渲染图像。上述属于 CI 内的加工及自检输出，不是用户业务验收。
5. 此后第六次 Responses 未能完成。UI 未出现生成文件的附件卡片或下载链接。OpenAI 临时上传文件 ID `file-Y8b5q4nch7q2HJLiekNwqm` 于 11:00:21 UTC 被 Runtime 删除（DELETE HTTP 200）；原始 Odoo 附件仍在对话中。

## 7. 执行效率与失败归因

- **实际完成的子能力：** Hosted CI 找到附件、读取工作簿结构及内容、编写并执行生成代码、在 CI 内生成 XLSX，并以 LibreOffice 渲染成单页 PDF。
- **未完成的产品交付：** Run 没有终态成功回复，Odoo 没有生成附件记录和可下载链接；因此用户任务仍为 INCOMPLETE。
- **终止原因：** 第六次 Responses 的输出达到 `max_output_tokens`，Runtime 将不完整响应映射为 `UserError` 并终止 Run。没有证据表明本次失败由业务权限拒绝、模板未传入或 CI 执行失败导致。
- **必要调用：** 订单检索及订单、仓库、产品行、包装、联系人和公司字段探索，为本地生成脚本准备业务数据。
- **重复或低效调用：** 39 次 CI 中有多次重复列举附件及阅读相同 Spreadsheet Skill/API 文档；R5 包装产品查询返回 0 条，但请求本身成功。第六次请求持续进行了工作簿解包、XML 检查、脚本生成、LibreOffice 渲染和输出检查，期间消耗 12,000 输出 Token，最终未留下可供用户下载的 Odoo 附件。
- **可能更短链路（事后观察）：** 在确认挂载文件后读取工作簿一次，完成业务数据填充并将结果文件交回 Odoo，然后直接结束任务。此为诊断性分析，不是对 Runtime 的强制路径要求。
- **问题分类：** 本轮证明文件传递与 Hosted CI 工作簿读取、生成能力可用；Run 失败表现为模型响应未完成并触发 Runtime 错误。当前证据不能证明存在附件传递工程缺陷，也不构成修改产品代码的授权。

## 8. 与此前 Luna TV04 的对照

对照基线为 [new-run-01 执行报告](../new-run-01/TV04-Supplemental-Execution-Report.md)：该轮使用 Auto + Manual 并加载 My CMR v2，6 次 Responses、11 次 Function、2 次 CI，106,271 输入 / 2,022 输出 / 86,603 缓存 Token，总耗时 52.184 秒；模型只列出附件但没有读取工作簿，也未生成文件。

| 指标 | 此前 Luna Run（加载 My CMR v2） | 本次 Manual + 用户指令内含 My CMR 要求 |
|---|---:|---:|
| Responses | 6，均完成 | 6，5 完成、1 不完整 |
| Function Calling | 11 | 16 |
| Hosted CI | 2；仅目录/大小检查 | 39；读取工作簿、生成 XLSX、渲染 PDF |
| 输入 / 输出 / 缓存 Token | 106,271 / 2,022 / 86,603 | 144,352 / 14,759 / 83,852 |
| Runtime 总耗时 | 52.184 s | 197.621 s |
| 用户可下载 CMR | 无 | 无；文件仅在 Hosted CI 生成记录中 |

两轮的知识选择模式及知识内容不同，且本次任务指令显著更完整，不能将结果差异单独归因于 Manual 模式、Private Skill 是否加载或模型能力变化。可确认的差异是：本轮 CI 走到了实际工作簿读取和文件生成阶段，但响应未结束、交付链路未闭合。

## 9. 证据与状态

- [执行前 UI 截图](before-submit.png)；[执行前 UI 文本快照](ui-before-submit.txt)
- [执行后 UI 截图](after-final.png)；[执行后 UI 文本快照](ui-final.txt)
- [完整用户任务](user-task.txt)
- [原始 Runtime Trace](runtime-raw.log)
- [结构化 Runtime 事件](trace-events.json)
- [Runtime 执行摘要](run-summary.json)
- [实际 Knowledge Manifest](knowledge-manifest.json)

**最终状态：** Hosted CI 文件发现、工作簿读取和内部 CMR 生成能力有执行证据；Odoo 用户侧文件交付失败；TV04 用户任务 **INCOMPLETE / 未交付**。保留本轮失败证据，停止于本报告，不重试。
