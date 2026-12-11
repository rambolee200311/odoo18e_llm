# TV-PRIVATE-SKILL-01 — TV04 GPT-6 Sol 对照执行报告

**日期：** 2026-12-10（Trace 时间为 UTC）  
**状态：** **INVALID / WRONG MODEL；未完成 GPT-6 Sol 对照，也未交付 CMR**  
**任务处理：** 新建 Thread 并仅提交一次；Runtime 实际调用的是 GPT-6 Luna。发现后立即终止，不续跑、不重试。

## 1. 结论

本轮不能作为 Sol 与 Luna 的模型能力对照。虽已在 Odoo 测试数据库中尝试将 `wd_agent.model_id` 改为 `gpt-6-sol`，但常驻 Odoo Web worker 沿用进程内缓存值。Runtime 首条 `task_started` 和其后全部请求均记录 `model=gpt-6-luna`。我在错误确认之前提交了用户任务，属于执行失误；发现后停止当前 Run，避免继续以未授权模型运行。

Trace 截止时有 5 次 Responses 请求启动，前 4 次完成，第 5 次已发出 HTTP 200 请求但没有 Runtime 完成事件。14 次 Odoo Function 调用均成功。完成的 Responses 中捕获到 7 次 Hosted Code Interpreter 调用，均为 `completed`；它们列出了附件或读取了 Hosted CI 自带的 spreadsheet skill 文档，但没有读取 CMR 工作簿内容、没有生成文件。最终没有 CMR 下载件、OnlyOffice 预览或业务结果可供验收。

这次提交实际使用 Luna，因此不能据此评价 Sol，也不能与上一轮 Luna 的结果解释为模型差异。用户任务已实际提交过一次；本报告完成后停止，未经用户再次明确授权不创建新 Thread 重跑。

## 2. 配置错误根因

我通过另一个 Odoo Shell 进程将数据库参数尝试改为 `gpt-6-sol`，但提交任务前没有重启常驻 Odoo 服务。源码核查确认：

- `wd_agent/models/agent_runtime.py` 的 `run_turn` 在每次 Run 开始时从 `ir.config_parameter` 读取 `wd_agent.model_id`。
- Odoo `ir.config_parameter._get_param` 使用 `@ormcache('key')`。Shell 进程修改参数时清理的是该进程 Registry 的缓存，不会清除正在处理 UI 请求的另一 Odoo 进程的缓存。
- 因常驻 worker 缓存仍为 Luna，Runtime Trace 的 `task_started`、五个已启动请求均以 `gpt-6-luna` 运行。这是实际运行模型的直接证据。

因此，根因是**环境配置切换操作遗漏了常驻 Odoo 重启和生效确认**，不是 Sol 模型执行结果，也不是产品代码缺陷。此前中途说明曾将其简称为“配置缓存”；源码核查后，本报告明确缓存作用域为 Odoo 进程 Registry。

## 3. 执行条件核对

| 条件 | 实际情况 |
|---|---|
| Odoo 测试环境 | 本地 Docker Odoo，数据库 `odoo18e_llm`，UI `127.0.0.1:8070` |
| 用户 | 测试用户 B（UID 1345） |
| Thread | 新 Thread `30682` |
| 用户 Message | Message `854`；服务被终止后事务回滚，数据库中该 Message 不存在 |
| 请求模型 | **GPT-6 Luna**；不符合本轮 Sol 验证条件 |
| 选择模式 | Auto + Manual (`auto_plus_manual`) |
| 手工选择 | Shared Skills 中共享的 `My CMR`；Composer 截图显示已勾选 |
| 用户任务 | `帮我生成出库订单 OO202611092750 的 CMR。` |
| 模板 | Composer 中的 `CMR_A4_Template-TV04.xlsx`；内容与原模板 SHA-256 相同：`11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1` |
| 任务提交次数 | 一次；没有第二次任务提交 |
| 产品代码及知识资产 | 未修改 |

实际注入 Knowledge Manifest 已持久化：

- Manifest SHA-256：`cfddfaf56a2484e990c30055fdf13750eb9fb1ae742e31b58ee0953062b44b34`
- Knowledge Block SHA-256：`ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`
- Private Skill：共享的 `My CMR` v2，Version ID 921。
- 自动/关联 Skill：Outbound Order Skill v1、Stock Skill v1。
- Mapping：Contact v1、Outbound Order v1、Project v1、Stock v1。

这与本次配置中要求的 Skill 和知识选择相符；但模型条件不符，故整轮不具备 Sol 验收效力。

## 4. Responses 调用及 Token

| 请求 | 实际模型 | 状态 | 请求耗时 | 输入 Token | 输出 Token | 缓存输入 Token | 主要内容 |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | Luna | Runtime 完成 | 21.045 秒 | 21,337 | 715 | 15,609 | 首条回复承诺读取模板；列举附件；读取 Hosted CI spreadsheet skill/API 文档；调用 3 个 `describe_model` |
| 2 | Luna | Runtime 完成 | 7.370 秒 | 17,352 | 270 | 15,609 | 查询目标出库订单，返回 1 条 |
| 3 | Luna | Runtime 完成 | 11.734 秒 | 18,059 | 681 | 17,349 | 再列举挂载目录；查询仓库及 3 条产品行；发现包装、联系人和公司字段 |
| 4 | Luna | Runtime 完成 | 8.318 秒 | 19,507 | 590 | 17,874 | 查询仓库联系人、公司联系人、包装信息及订单关联记录 |
| 5 | Luna | 请求已启动；无 Runtime 终态 | 未知 | 未知 | 未知 | 未知 | Trace 截断；不能推断模型最终输出或工具选择 |
| **已完成请求小计** | **均为 Luna** | **4 完成 / 1 未终结** | **48.467 秒 API 累计** | **76,255** | **2,256** | **66,441** | 不含第 5 次请求未知用量 |

第 5 次 Responses 的 HTTP 客户端日志为 `POST /v1/responses — 200 OK`，随后因停止常驻服务，没有 `responses_request_completed`、`task_completed` 或 `task_terminated` Runtime 事件。Run 至少运行到 10:45:24.190 UTC（第 5 次请求启动）；精确终止时刻及本次完整总耗时没有可用 Runtime 终态，故不补算。

API 生命周期还包括 Conversations 创建及 Files 上传；对应 HTTP 请求均返回 200。请求 Trace 对上传文件 ID 做了脱敏。Hosted CI 的目录输出显示文件名 `file-H5mDrqW8sMtXQCvyzMze5m-CMR_A4_Template-TV04.xlsx`，确认文件进入 CI 挂载目录。

## 5. Function Calling 链路

共 **14 次 Odoo Function 调用，全部成功，无 Function 异常**。耗时合计约 **86 ms**。

| 请求 | 调用 | 参数/结果摘要 | 耗时 |
|---:|---|---|---:|
| 1 | `describe_model` ×3 | 出库订单 19 字段、出库产品行 4 字段、仓库 4 字段 | 10/0/0 ms |
| 2 | `search_records` ×1 | `world.depot.outbound.order`，以 `billno=OO202611092750` 查询，返回 1 条 | 24 ms |
| 3 | `search_records` ×2 | Warehouse ID 4 返回 1 条；目标订单产品行返回 3 条 | 6/22 ms |
| 3 | `describe_model` ×4 | 包装信息、包装内容、`res.partner`、`res.company` 元数据 | 0/0/0/9 ms |
| 4 | `search_records` ×4 | 仓库联系人 ID 13、Company 联系人 ID 1、订单包装信息、订单关联产品/包装 ID；分别返回 1、1、1、1 条 | 6/1/3/5 ms |
| **合计** | **14 次** | **7 次 describe_model；7 次 search_records** | **约 86 ms** |

没有 `export_records`、Local Data Workspace、Python Worker、View Function 或文件交付 Function 调用。完整参数、字段列表、Domain、每次结果及精确工具耗时保存在原始 Runtime Trace 中；报告不复制联系人电话、邮件等业务敏感值。

## 6. Hosted Code Interpreter 输出

前四个已完成的 Responses 包含 **7 次已完成 CI 调用**。完整代码和原始输出保留在 `runtime-raw.log`。执行摘要如下：

| CI | 代码行为 | 实际输出/状态 | 是否读取工作簿 |
|---:|---|---|---|
| 1 | `os.listdir('/mnt/data')` | 列出挂载的 `CMR_A4_Template-TV04.xlsx`；completed | 否 |
| 2 | 打开 `/home/oai/skills/spreadsheets/skill.md` | 无输出；路径大小写不匹配；completed | 否 |
| 3 | 列出 `/home/oai/skills` | `docx`、`pdfs`、`slides`、`spreadsheets`；completed | 否 |
| 4 | 列出 `/home/oai/skills/spreadsheets` | 能看到 `SKILL.md`、API Quick Start 等文件；completed | 否 |
| 5 | 读取 `SKILL.md` | 返回 spreadsheet skill 文本；completed | 否 |
| 6 | 读取 `API_QUICK_START.md` | 返回 spreadsheet API 文档文本；completed | 否 |
| 7 | `os.walk('/mnt/data')` | 再次列出同一个已挂载模板；completed | 否 |

第 5 次 Responses 未完成，因此后续可能的 CI 调用没有可见输出。已捕获的所有 CI 调用都没有尝试用 `openpyxl`、`pandas` 或其他读取器打开模板，也没有写出 CMR 文件。

## 7. 与上一轮 Luna TV04 对比

| 指标 | 上一轮有效 Luna 补充 Run | 本次无效 Run |
|---|---:|---:|
| 实际模型 | GPT-6 Luna | GPT-6 Luna（错误；不是 Sol） |
| Responses | 6 次全部完成 | 5 次启动，4 次完成，1 次无终态 |
| Function Calling | 11 次，全部完成 | 14 次，全部完成 |
| 捕获的 Hosted CI | 2 次，只检查目录/文件大小 | 7 次完成；列举模板并读取 CI 自带的 spreadsheet 文档，没有读模板 |
| 输入 / 输出 / 缓存 Token | 106,271 / 2,022 / 86,603 | 已完成部分 76,255 / 2,256 / 66,441，另有第 5 次未知 |
| API 请求耗时 | 49.834 秒；Run 总耗时 52.184 秒 | 已完成请求累计 48.467 秒；完整 Run 耗时未知 |
| 结果 | 未生成 CMR，模型错误称模板不可用 | Run 被中断；没有 CMR，也没有最终回复 |

两轮实际模型均为 Luna，因此只可比较已观察到的调用过程，**不能得出 Luna 与 Sol 的模型能力结论**。本次 CI 输出进一步证明上传文件可见，但模型仍把多次 CI 用于列目录、读取自带的通用 skill 文档，未在截断前读取工作簿。与上一轮一样，业务数据查询已开始，但尚未进入文件制作和交付。

## 8. 停止原因与恢复状态

发现 `task_started.model=gpt-6-luna` 后，我停止了该 Run，未继续其第 5 次请求链路。停止服务导致尚未提交的 Message `854` 事务回滚；新 Thread `30682` 保留为空 Thread。历史 Trace 和提交前/中断时 UI 证据已另存，本报告不覆盖此前 Luna Run 或其失败记录。

停止进程跳过了 Runtime `finally` 中原有的临时文件清理。我通过 CI 输出识别本 Run 文件 ID，并先核实 OpenAI Files API 元数据确为 `CMR_A4_Template-TV04.xlsx` / `user_data`，然后按原 Runtime 的清理方式删除该文件（DELETE HTTP 200、`deleted=true`）；记录见 [cleanup-record.json](cleanup-record.json)。本地原始模板未修改。之后将 `wd_agent.model_id` 恢复为 `gpt-6-luna`，重启 Odoo。恢复检查结果：`http://127.0.0.1:8070/web/login` 返回 HTTP 200；数据库参数读回 `gpt-6-luna`；容器状态为 Up。未修改产品代码、Prompt、Mapping、Skill、Function 契约或附件传递机制。

## 9. 证据索引

- [本次完整原始 Runtime Trace](runtime-raw.log)：包含请求输入/输出、Usage、Function 参数与结果、CI 代码/状态/输出。
- [提交前 Composer 截图](before-submit.png)：任务、Auto + Manual、共享 My CMR、上传文件名。
- [提交前 UI 快照](ui-before-submit.txt)。
- [停止时 UI 截图](after-interrupted.png)。
- [停止时 UI 快照](ui-interrupted.txt)。
- [本轮用户任务文本](user-task.txt)。
- [被中断 Run 的 OpenAI 临时文件清理记录](cleanup-record.json)。
- [上一轮有效 Luna 报告](../new-run-01/TV04-Supplemental-Execution-Report.md)。

## 10. 最终判定

- **GPT-6 Sol 对照：未执行成功 / INVALID。** 实际模型是 Luna。
- **CMR 生成：未完成，无交付文件。**
- **模型比较：无法形成结论。**
- **产品缺陷：未发现新工程证据；本次主要问题是验证环境切换漏掉 Odoo 进程重启，且没有在提交前从 Runtime 确认模型。**
- **后续动作：停止，等待用户决定是否重新授权一次正确的 Sol 验证。**
