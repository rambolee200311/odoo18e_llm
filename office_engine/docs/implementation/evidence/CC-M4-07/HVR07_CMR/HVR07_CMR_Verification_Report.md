# HVR-07 CMR 验证报告

**执行日期：** 2026-12-03  
**环境：** 本地开发库 `odoo18e_llm`  
**结论：** **FAIL / 未完成**。真实 Agent 请求已执行，但没有搜索业务记录、没有生成 Candidate，Hosted Code Interpreter 与文件 Oracle 未触达。未重试 Provider，未修改产品代码。

## 1. 本轮模型与任务

- Agent 模型标识：`gpt-6-luna`，`reasoning_effort=none`。Thread 中的 Provider 显示名称仍是 `OpenAI GPT-5.6 Luna`；本次模型标识以实际配置及 Provider 审计为准。
- Thread：5724；用户：Administrator（uid 2）；工具绑定：`odoo_record_retriever`、`office`。
- 首次 Provider 请求上下文实际载入 Inbound Order 与 Outbound Order 两份 Mapping（均为 v1.1）；Outbound 相关，Inbound 对本任务看起来无关，为什么同时载入仅凭本次上下文记录无法确定。没有手工向 Agent 追加技术答案。
- 用户任务：对订单 `OO202611092750` 使用上传的 CMR 模板填写英文 CMR；没有向 Agent 提供模型、字段、关联路径或单元格映射。
- 原始模板 SHA-256：`11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`。
- 本地 ORM 只读 Oracle 选择的是已确认、卡车运输、包含三条产品明细且有收货地址的代表单据。Agent 收到订单编号和业务任务；Oracle 字段值保留在权限为当前用户可读写的 `oracle_source.json`，未注入 Provider 请求。

## 2. 模板基线检查

输入模板为 9,167 字节、单工作表 `CMR`，内容区域 `A1:X48`。原文件配置为 A4 纵向（paper size 9）、一页宽/一页高、打印区域 `A1:X48`，保留模板的栏目、合并单元格与边框。使用 LibreOffice 从原始空白模板生成 PDF，并以 `template_preview.png` 检查，空白模板在一页中完整显示。

这是**输入模板基线检查**，不能证明生成文件保留了版式；本轮没有生成文件，因此候选工作簿的版式和打印结果未验证。

## 3. 实际执行轨迹

| 阶段 | 实际观察 | 证据 / 结果 |
|---|---|---|
| Provider | 14 个请求、14 个响应、0 个 Provider 错误 | `provider_sdk_audit.jsonl`、`run_manifest.json` |
| Token | 输入 294,584；输出 2,984；缓存输入 244,480；推理 0；合计 297,568 | Provider 审计汇总 |
| Retriever | 11 次，全部为 `describe`；0 次 `search`。不过 Agent 随后在 Office `export_records` 请求中提交了包含根查询、关联 collections 和输出表的 Collector 计划，故没有 `search` 不等于没有规划业务查询 | `agent_run_trace.json`、`first_request_context.json` |
| Office 第一次调用 | Agent 提交 `action=export_records`、`workbook_source=current`，并提交订单 Domain、关系 collections 和表格计划。工具回执为 `error`：`This upload has no accepted, versioned workbook.` | 消息 577243–577244；ORM 读取的原始回执见 `office_tool_receipts.json` |
| Office 第二次调用 | Agent 提交 `action=create`、`workbook_source=current`，没有查询、collections 或表格计划。工具回执为 `blocked`，`error_code=office_context_unavailable`、`operation_status=creation_context_unavailable`、`operation_executed=false`：当前 Thread 不能用于无源工作簿创建 | 消息 577245–577246；`office_tool_receipts.json` |
| Agent 最终答复 | 明确表示没有取得订单数据、没有生成候选文件 | 消息 577247；`agent_run_trace.json` |
| Collector / Hosted CI | 未调用 | 无收集回执、无 Hosted CI Provider usage |
| Candidate / 文件 Oracle | Candidate 0；没有输出 XLSX，无法运行逐栏业务 Oracle、SHA 对照或候选版式检查 | `run_manifest.json`、`agent_run_trace.json` |
| UI / 下载 | 未使用浏览器；没有 Candidate，也没有可下载文件 | `ui_hvr=false`、`ui_download_observed=false` |

生成调用耗时 42.067 秒，包含 Thread 创建的端到端时间 42.209 秒。Hosted CI 调用数和 Token 为 0/未发生；API 账单金额遥测不可用，费用为 UNKNOWN。

## 4. 根因与责任边界

### 已确认的直接失败原因

1. Agent 完成了模型与关系元数据探索，并在第一次 Office 调用中提交了以订单编号为条件的根查询、关联 collections 以及 CMR 输出计划。实际数据读取交由该计划中的 Collector 执行，而不是 Retriever `search`。由于 Office 调用在进入 Collector 前被拒绝，订单与关联业务数据没有被读取。
2. Agent 将“读取 Odoo 数据并填入刚上传的模板”路由为 `export_records + workbook_source=current`。此 Thread 的 XLSX 是私有初始附件，并非已接受的版本化 Current；工具返回 `This upload has no accepted, versioned workbook.`。源码中，`execute_export_records()` 在调用 `collect_export_dataset()` 之前先执行 `_resolve_current()`（`office_engine_m3/services/export_orchestrator.py:363-378`），所以第一次失败没有进入 Collector。
3. 随后 Agent 将任务改路由为 `create`，仍传入 export-only 的 `workbook_source=current`，但没有查询或输出计划。这是无源新建，不会保留上传模板；工具返回 `office_context_unavailable` 且 `operation_executed=false`。

### 现有组件边界

- M2 编辑路径能够解析当前 Thread 上传的私有 XLSX 作为初始来源：`_resolve_initial_source()`（`office_engine_m2/services/edit_orchestrator.py:257-302`），`execute_candidate_edit()` 使用该来源，并可将同一用户任务中已成功的 Retriever 结果附入编辑请求（`edit_orchestrator.py:738-748, 819-823`）。本轮 Agent 没有执行 Retriever `search`，也没有改走 `edit`，因此该路径没有被尝试。
- M3 `export_records` 提供 Collector 完整收集能力，但工作簿来源只有 `new` 或 `current`；`current` 需要已接受的 Current，而 `new` 创建空白载体（`office_engine_m3/services/export_orchestrator.py:344-385`）。因此，当前 Collector 路径没有直接把“刚上传、尚未版本化的原始模板”作为输入工作簿的入口。这是现有工作流能力边界，与本轮未触达 Hosted CI 的事实一致。

### 对 Agent 选择的可能影响，尚不能认定为唯一根因

首个请求的实际 System Context 同时含有 M2 与 M3 Office 指引。Tool Schema 将 `export_records` 描述为读取 Odoo、`edit` 描述为“不读取 Odoo 的工作簿修改”（`office_engine_m3/models/llm_tool.py:96-101`）；M3 指引也把 `edit` 与无 Odoo reads、`export_records` 与 Odoo 数据并列（`office_engine_m3/models/llm_thread.py:330-342`）。M2 指引一方面规定 Odoo-based workbook 用 `export_records`、不查询 Odoo 的编辑用 `edit`，另一方面又说明当前任务 Retriever 成功结果会附给 Office 编辑（`office_engine_m2/models/llm_thread.py:524-537`）。这会使“读 Odoo 数据 + 修改新上传模板”的动作选择存在表述冲突。

该表述可能促成 Agent 选择 `export_records`，但单次运行不能证明其因果关系。可以确定的是，Agent 的 Collector 计划被初始附件/Current 契约挡在执行前，随后也没有尝试 `edit` 恢复。当前 M3 export 流程没有直接以未版本化初始上传为工作簿来源的路径：`current` 要求已接受版本，`new` 使用空白载体；M2 edit 可处理原始上传和 Retriever 结果，却不调用 Collector。因此本任务要求的“Collector 完整收集 + 原上传 CMR 模板”组合在现有工具路线中没有直接可用的单步流程。Retriever、Collector 执行逻辑、Hosted CI、SHA 和文件校验器本身没有被本轮成功调用，不能据此判定它们故障。

## 5. HVR-07 验收矩阵

| 验收项 | 状态 | 说明 |
|---|---|---|
| GPT-6 Luna Agent 执行 | PASS（请求层） | 实际模型标识 `gpt-6-luna`，14 次 Provider 请求均有响应；不代表业务任务通过 |
| 自主发现并读取业务数据 | FAIL | 做了元数据描述，但 0 次业务记录查询 |
| Collector 完整收集 | NOT REACHED | Office export 在 Collector 前被拒绝 |
| Hosted CI 生成 CMR | NOT REACHED | 无 Hosted CI 调用 |
| 业务 Oracle | NOT RUN | 没有 Candidate XLSX |
| 原模板版式基线 | PASS（仅源模板） | 原始空白模板打印预览完整；不等于候选版式通过 |
| Candidate、Accept、Finalize、交付 | NOT REACHED | Candidate 数量为 0 |
| 真实 UI 下载 | NOT RUN | 没有文件可供下载 |

**整体判定：FAIL / 未完成。** 本次没有降低验收标准，也没有把工具请求成功或模板预览当作业务通过。

## 6. HVR-06 收尾记录

按负责人指示复用已由独立 Oracle 通过的 Candidate v1873，没有重新生成文件。Thread 5721 中经现有 Agent/Office 流程执行 `接受` 后状态为 `accepted_current`，再执行 `确认并生成正式文件` 后状态为 `finalized`。验证结果等级保持 `PARTIALLY_VERIFIED`。最终附件 ID 17353，73,473 字节；最终附件 SHA 与 Candidate SHA 一致：`8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004`。

上述是 Shell 驱动的真实 Agent/Office 确认及附件交付结果；本次没有实际浏览器下载事件，因此 UI 下载体验仍未验证。执行及 SHA 证据见 `../HVR06_closeout_20261203/closeout_result.json` 和同目录 Candidate/Final 文件。

## 7. 可复核证据

- `run_hvr07_agent.py`：单次真实 Agent 执行脚本及受限 Provider 审计设置。
- `first_request_context.json`：首个请求的工具 Schema、任务及 Thread 工具绑定。
- `provider_sdk_audit.jsonl`：脱敏 Provider SDK 请求/响应审计。
- `agent_run_trace.json`：持久化消息、Tool Call、结果摘要、Token、耗时和候选列表。
- `office_tool_receipts.json`：由 Odoo ORM 读取并保存的两次 Office 原始回执字段。
- `oracle_source.json`、`selection_oracle.json`：仅供验收核对的只读 ORM 来源证据；未提供给 Agent。
- `CMR_A4_Template.xlsx`、`template_structure.json`、`layout/CMR_A4_Template.pdf`、`layout/template_preview.png`：模板副本、结构与源模板打印预览。
- `read_tool_receipts.py`：只读 Odoo ORM 回执导出脚本，不修改数据库。

没有 Candidate/输出工作簿，也没有 Hosted CI 执行证据。本报告不申请 CC-M4-07 关闭；HVR-07 的后续处理等待负责人决定。
