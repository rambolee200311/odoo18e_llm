# TV-PRIVATE-SKILL-01 — TV04 补充执行报告

日期：2026-12-10（UTC）  
结论：**日志能力验证通过；TV04 用户任务未完成（FAIL / 无 CMR 文件）。**  
处理：按用户要求停止，等待用户决定是否以 GPT-6 Sol 对照；本报告后不重提任务。

## 1. 结论摘要

已在真实 Responses API 请求中加入原生 `include: ["code_interpreter_call.outputs"]`。API 与当前运行镜像中的 OpenAI Python SDK 均支持该参数；本次 Runtime Trace 实际捕获了 Hosted Code Interpreter 的代码、`completed` 状态及 stdout。官方文档说明该 Include 项会在 Code Interpreter 调用项中返回 Python 执行输出，包括日志或图片。[Responses API Create](https://developers.openai.com/api/reference/resources/responses/methods/create)；[Responses API 类型定义](https://developers.openai.com/api/reference/typescript/resources/responses)

本次执行证据确认模板确实从 Odoo 附件传入 Hosted Code Interpreter：CI 的 `/mnt/data` 列表出现附件，第二次检查报告文件大小为 9,167 字节，CI 调用均为 `completed`，无 CI 错误。但模型没有读取工作簿内容；它只执行了目录列举和文件大小检查，之后仍回复“没有检测到上传的 Excel 模板”。因此，本次没有生成 CMR，未进行 OnlyOffice 预览或生成文件下载验收。

现有证据不支持“附件在 Odoo 到 Hosted CI 的传递链路丢失”这一工程缺陷结论。可复现的事实是模型在已获得文件存在证据后没有继续读取文件并错误地结束任务；将其分类为**模型执行问题**。实际工作簿读取能力没有被本次模型调用验证，因为模型从未尝试读取文件内容。

## 2. API、SDK 与最小日志变更

- OpenAI 官方 Responses API 文档将 `code_interpreter_call.outputs` 列为合法 `include` 值，用于返回 Code Interpreter Python 执行输出；响应类型包含代码、状态及 `outputs`（Logs/Image）。
- 本地 Docker Odoo 镜像当前安装 `openai==2.54.0`。SDK 的 `ResponseIncludable` 包含 `code_interpreter_call.outputs`；本次代码亦由真实 SDK 请求成功验证。
- 在 [agent_runtime.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:491>) 中，仅当请求包含 Code Interpreter 工具时增加该 Include 项。Runtime 原有 `responses_request_completed` Trace 已记录完整 Response `output`，因此 CI 的代码、状态、输出和错误信息进入既有 Trace，没有新增诊断组件或改变任务执行链路。
- 回归测试在 [test_runtime_knowledge.py](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/tests/test_runtime_knowledge.py:449>) 验证 CI 请求会带 Include 且 Trace 保存失败状态/错误输出；无 CI 的请求不带该参数。

### 定向自动化测试

在本地 Docker Odoo 的 `odoo18e_llm` 数据库执行两个定向用例：

```text
docker compose run --rm --no-deps odoo -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags '/wd_agent:TestWdAgentRuntimeKnowledge.test_code_interpreter_outputs_are_requested_and_captured_in_runtime_trace,/wd_agent:TestWdAgentRuntimeKnowledge.test_responses_request_uses_catalog_and_carries_stable_manifest_hash' \
  --stop-after-init --http-port=8092 --log-handler=odoo.tests:DEBUG
```

结果：**2 个测试，0 failed，0 error，退出码 0**。启动阶段仍打印已有 Registry 错误 `Model column.filter.field.info has no table`；该错误未使测试失败，本次未触碰无关模块。首个测试命令没有清晰的结果摘要，因此以相同用例及 Debug 测试日志再执行一次以取得明确退出码；没有因此重复 TV04 任务。

## 3. 执行环境与输入

| 项目 | 实际值 |
|---|---|
| Odoo | 本地 Docker Odoo，`http://127.0.0.1:8070`，数据库 `odoo18e_llm` |
| `limit_time_real` | 1800 秒；继承 TV04 CC Supplement 01 已确认配置 |
| 模型 | GPT-6 Luna (`gpt-6-luna`) |
| Odoo 用户 | 测试用户 B，UID 1345；Odoo Shell 只读核验 Message 848 的创建用户 |
| 模式 | Auto + Manual (`auto_plus_manual`) |
| Thread / Message / Run | `30681` / `848` / `ef87456e62de455e914743618b207f3b` |
| 提交 | 真实 Odoo UI，新 Thread，一次提交；无技术提示、无人工干预模型、无重试 |
| 固定任务 | `帮我生成出库订单 OO202611092750 的 CMR。` |

原始模板 `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx` 未修改，SHA-256 为 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`。因 IAB 直接选择 Downloads 路径未在 Composer 形成附件，将字节完全相同的临时副本从 `/private/tmp` 附加；实际 UI 文件名显示为 `CMR_A4_Template-TV04.xlsx`。原文件与副本 SHA-256 相同。用户消息附件为 Odoo `ir.attachment` ID `17846`，大小 9,167 字节，Odoo SHA-1 `eef11a4eee69f7c9263dc174eb821e181d745754`，关联用户消息 848、创建用户 1345。模型看到的是带 `-TV04` 后缀的文件名。

提交前曾尝试通过 Composer 移除该附件以恢复原文件名，Odoo UI 显示通用 “Oops!” 错误，附件仍保留且成功提交。没有尝试更改附件数据。此为预提交 UI 操作记录，不是第二次任务提交。

## 4. 实际 Knowledge Manifest

Manifest 写入成功，首个请求前已解析；Manifest 与知识内容块哈希在本 Run 内保持稳定。

- `manifest_sha256`: `45c6f1fca6c4f4a469686161e38f11bb9466aab3a0c0b19d6eb3ba49ad8bfa9c`
- `knowledge_block_sha256`: `ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`
- 手工选择：Shared Skills 下由用户 A 共享的 Private `My CMR` v2，Version ID 921，owner UID 1344。
- Auto 另选：Public `Outbound Order Skill` v1、Public `Stock Skill` v1。
- 实际加载 Mapping：Contact v1、Outbound Order v1、Project v1、Stock v1。
- Manifest 将 My CMR 标记为 manual 与 CMR 别名 auto 命中；Outbound Order Skill 由自动匹配及 Private Skill 引用加入，Stock Skill 由 Private Skill 引用加入。没有手工勾选 B 自己的同名 Skill，也没有手工勾选其他 Public Skill。

Manifest 及完整请求可见 [knowledge-manifest.json](knowledge-manifest.json) 与 [trace-events.json](trace-events.json)。

## 5. Responses 与工具调用

每次 Responses 请求均为 HTTP 200，并在 Runtime 中有完成事件。每个后续输入继承当前 Conversation、Instructions 及前序工具结果；请求完整输入、工具定义、原始输出和用量见 [runtime-raw.log](runtime-raw.log) / [trace-events.json](trace-events.json)。

| # | API 响应耗时 | 输入 Token | 输出 Token | 缓存输入 Token | 本轮 Function Calling / CI |
|---:|---:|---:|---:|---:|---|
| 1 | 11.800 s | 15,861 | 382 | 0 | `describe_model(world.depot.outbound.order)`；CI #1 检查 `/mnt/data` |
| 2 | 6.812 s | 16,702 | 213 | 15,609 | `search_records` 按订单号查询出库订单，返回 1 条 |
| 3 | 6.691 s | 17,181 | 240 | 16,699 | 4 次 `describe_model`：仓库、出库产品行、出库包装信息、包装产品行 |
| 4 | 6.776 s | 18,104 | 272 | 17,178 | 3 次 `search_records`：仓库、出库产品行、包装信息；1 次 `describe_model(res.partner)` |
| 5 | 7.839 s | 19,133 | 130 | 18,101 | `search_records(res.partner)`；CI #2 再检查 `/mnt/data` 及文件大小 |
| 6 | 9.916 s | 19,290 | 785 | 19,016 | 无工具调用；结束回复称模板不可用 |
| **合计** | **49.834 s API 耗时** | **106,271** | **2,022** | **86,603** | **6 次 Responses，11 次 Function Calling，2 次 Hosted CI 调用** |

Runtime `task_completed` 总耗时 **52.184 秒**；Function 工具累计执行 **251 ms**。OpenAI HTTP 请求还包括 1 次 Conversations 创建、1 次 Files 上传与 1 次 Files 删除，均 HTTP 200。当前 Runtime 会在清理流程删除临时 OpenAI File；日志中的 DELETE 路径 ID 为 `file-7nAgedCgDgL6wX8pGgWtrD`。Responses 请求日志将 `file_ids` 字段脱敏；CI 输出文件名与该 Files API 删除路径共同用于关联该 ID。

### Hosted Code Interpreter 实际运行内容与输出

**CI #1（Response 1）**

```python
import os
os.listdir('/mnt/data')
```

- status：`completed`
- stdout：`['file-7nAgedCgDgL6wX8pGgWtrD-CMR_A4_Template-TV04.xlsx']`
- error：无

**CI #2（Response 5）**

```python
import os
[(f, os.path.getsize('/mnt/data/'+f)) for f in os.listdir('/mnt/data')]
```

- status：`completed`
- stdout：`[('file-7nAgedCgDgL6wX8pGgWtrD-CMR_A4_Template-TV04.xlsx', 9167)]`
- error：无

没有任何 CI 代码调用 `open()`、`openpyxl.load_workbook()`、`pandas.read_excel()` 或其他方式读取工作簿内容；因此不能声称模型验证了 xlsx 内容解析。两次输出均显示文件已挂载、可列举且可读取文件元信息；模型最终却说未检测到模板。最终 UI 中用户原始消息附件仍可见，没有生成 CMR 文件或下载链接。

## 6. 调用效率与失败归因

- **Responses：** 6 次模型请求均取得终态，总输入 106,271 Token，其中缓存 86,603；静态 Instructions 字符数 30,629，每次请求哈希稳定。输入从 15,861 增至 19,290 Token，主要随工具结果和会话历史增长。
- **必要调用：** 订单字段发现与订单检索、包装/产品/仓库的关系元数据和记录读取，为 CMR 的订单数据准备提供了事实依据。模型通过真实业务用户 B 的 Runtime 查询订单数据；开发侧只读检查仅用于确认附件元数据，不代替用户权限读取业务记录。
- **重复/低价值调用：** 两次 CI 都只列目录/读取文件大小。第一次输出已明确文件存在，第二次只确认大小；后续没有基于这些输出读取工作簿。CI #2 的目录检查对文件内容读取无推进作用。
- **未发生：** 没有 Function 失败、没有 CI 错误、没有 `create_model_view` / `create_recordset_view` / `create_dataset_view`，没有 Python Worker 调用，也没有文件生成。
- **可能更短链路：** 模型在第一次看到 `/mnt/data` 中的附件后，直接加载并解析该 xlsx，再继续按任务组织 CMR 数据和生成文件。该判断只是对已观察链路的事后分析，不作为 Runtime 路径门禁。
- **失败分类：** 本次为模型未使用已发现附件而提前结束，属于模型执行问题；现有证据不足以认定工程附件传递缺陷。由于未尝试读取，Hosted CI 对该工作簿格式的解析支持程度仍未验证。文件名的 `-TV04` 后缀与原文件不同，是环境录入差异；它是否影响模型判断不能由 Trace 证明。
- **交付：** FAIL / 未生成 CMR。OnlyOffice 生成文件预览、下载以及业务内容均未验收，不做业务正确性核对。

### 与既有 TV04 对照

| 指标 | CC Supplement 01 TV04 | 本次补充 Run |
|---|---:|---:|
| Responses | 9 次完成 | 6 次完成 |
| Function Calling | 15 次，1 次失败 | 11 次，均完成 |
| Hosted CI | 7 次；当时 Trace 缺 stdout，无法确认文件挂载 | 2 次；stdout 确认文件名及 9,167 字节大小 |
| 输入 / 输出 / 缓存 Token | 170,553 / 2,968 / 144,203 | 106,271 / 2,022 / 86,603 |
| 总耗时 | 87.695 s | 52.184 s |
| 结果 | 未生成文件 | 未生成文件 |

早先 TV04 的 `第 6 次 Responses 无终态` 报告及 CC Supplement 01 历史结论保持不变。本次是后续新增 Run，不覆盖或改写既有证据。

## 7. 验收及等待事项

- 官方 API / SDK 支持 `include`：**PASS**。
- CI 输出写入现有 Runtime Trace：**PASS**；实际代码、状态、输出和错误字段可见。
- 自动化定向测试：**PASS（2/2）**。
- 用户 B、共享 My CMR v2、任务、模式、原始模板内容哈希及本地运行环境：**已按要求使用**；上传显示名存在 `-TV04` 后缀偏差，已如实记录。
- TV04 文件任务：**FAIL / 无文件交付**。
- 可复现的附件传递工程缺陷：**未发现**。
- 下一步：停止验证并等待用户决定是否用 GPT-6 Sol 对照；不自行触发。

## 8. 证据清单

- [原始 Runtime Trace](runtime-raw.log)
- [结构化 Trace Events](trace-events.json)
- [逐次请求、Function、Usage 摘要](run-summary.json)
- [Knowledge Manifest](knowledge-manifest.json)
- [提交前 UI 截图](before-submit.png)
- [最终 UI 截图](after-final.png)
- [最终 UI DOM 快照](ui-final.txt)
- [原始用户任务文本](user-task.txt)
- [定向测试日志](targeted-tests.log)

原始附件和历史运行证据保持不变；本次不提交 Git、不修改 Prompt、Mapping、Skill、Function Schema 或任务执行逻辑。
