# CC-M4-07 / 原始 HVR-06：Odoo Shell 真实 Agent 执行记录

**日期：** 2026-12-03  
**环境：** 本地开发库 `odoo18e_llm`  
**Thread：** `llm.thread` 5520（Administrator ORM 用户 id 2）  
**Provider / Model：** OpenAI GPT-5.6 Luna / `gpt-5.6-luna`  
**结论：** **FAIL — Agent 未完成业务任务；没有调用 Office/Collector/Hosted CI，没有 Candidate 或文件。**  
**真实 UI HVR：** NOT COMPLETED，独立记录，不作为本次 Shell Agent 执行的阻断。

## 执行范围

按负责人的最新指令，停止一切登录、密码及会话处理；用 Odoo Shell 创建真实 Thread，通过现有 Office Engine Agent/Provider 链路执行原始 HVR-06。未修改产品代码、Tool Schema、Mapping 或业务数据，未重跑已通过的自动化测试。

Agent 收到原始自然语言任务：统计 HOYMILES 主项目 2026 年 6—9 月按订单日期已确认的入库与出库业务，排除服务订单和测试项目；输出月度产品汇总、入库明细、出库明细及每月订单数，结余为入库数量减出库数量，统计产品数量而非托盘数量。输入同时包含既有澄清：只统计 HOYMILES 主项目，不纳入其他名称含 HOYMILES 的项目，也不扩大范围；日期按订单日期理解。

Agent 询问入库产品数量口径后，回复只复述任务已有的“产品数量、不统计托盘数量”，没有提供模型、字段、关系路径或数量答案。随后另发一次中性的继续指令，要求根据现有信息完成或说明未完成；仍未给出技术答案。

## 实际调用链与结果

1. 新建 Thread 5520，配置 Provider、模型并通过现有 `_office_bind_tools()` 绑定 Office 相关工具。Provider 实际收到的 Tool Schema 是 `odoo_record_retriever` 与 `office` 两项，符合 Route B 现有路径。
2. 原始请求的真实 SDK 记录中加载了四份相关 Mapping：Inbound Order、Outbound Order、Project、Stock，均为 v1.1；Contact 未加载。入库 Mapping 关于父/子产品粒度及产品数量计算的内容确实出现在 Provider 请求中。完整受限审计见 `provider_sdk_audit.jsonl`。
3. Agent 自主执行 Registry Discovery（Registry 757 个模型，返回 100 个并标明 `has_more=true`），描述入库、出库、项目、产品及入库子层模型；随后精确搜索 HOYMILES 项目，得到 1 条。Agent 没有继续读取 Discovery 后续页，但已找到任务对象并开始只读数据探索。
4. Agent 搜索得到入库订单 225 条。出库搜索返回 500 条，`count=619`、`has_more=true`、`next_offset=500`；Agent 没有继续取剩余 119 条，也没有发起出库分页的后续查询。
5. Agent 曾尝试按已查到的入库订单 ID 查询入库产品行；Provider 工具参数的 Domain 多出字符串 `fieldsAndOrder?`，Retriever 原样返回 `INVALID_QUERY: domain[1] must be a logic token ('|', '&', '!') or a 3-item term [field, operator, value]; got string.` Agent 没有基于这个工具错误再纠正或继续。
6. Agent 最终以“无法确定统一产品数量来源”为由停止。实际请求已包含明确的 Inbound Mapping，说明父行数量由托盘子产品数量乘父行托盘数汇总、父层产品字段可为空且产品可能在子层。Agent 没有把该已提供知识转成完整关联收集计划。这里只确认可观察到的行为，不推断其内部推理。
7. 没有 `office` Tool Call，因此未进入 `sources[]/collections` 数据收集计划、Collector、nested JSON/Handoff、Hosted Code Interpreter 或 Excel 生产。没有 Candidate、附件、SHA、Accept、Finalize、Current 切换或下载。Agent 的失败答复没有报告 Retriever 的 `INVALID_QUERY`，而将阻断描述成尚缺业务事实。

## Oracle 基线与结果判断

使用 Administrator 的 Odoo ORM 只读复核，未把 Oracle 条件或结果提供给 Agent。当前基线与既有 Oracle 一致：

| 范围 | Oracle 记录数 | Agent 取得情况 |
|---|---:|---|
| 入库订单（产品订单） | 225 | 查询 225 条 |
| 入库父产品行 | 354 | 未完成关联行读取 |
| 入库子产品行（含产品） | 354 | 未收集 |
| 出库订单 | 619 | 取得前 500 条；未翻页 |
| 出库产品行 | 1,174 | 未收集 |

逐月订单基线、查询条件和只读 Oracle 方法见 `oracle_scope_counts.json`。由于没有生成工作簿，逐行/逐月业务结果与文件 SHA 核验 **NOT RUN**，不宣称业务结果正确。

## 运行指标

- Agent 工具调用：12 次 Retriever；11 次查询/描述返回成功，1 次返回 `INVALID_QUERY`；Office 调用 0 次。
- OpenAI SDK 请求：16 次（含 1 次独立 Registry 语义重排请求）；Provider 原始审计累计 870,369 prompt tokens、2,129 completion tokens、872,498 total tokens。
- Odoo `office.llm.usage`：15 条成功回执，合计 850,999 prompt、2,107 completion、853,106 total tokens。两种统计口径的差额 19,392 tokens 是单独的 Registry 重排请求，不应重复计入 Agent 回执。
- Hosted CI：0 次、0 tokens；Collector：0；Candidate：0。
- 三次 `generate()` 的进程内执行耗时合计约 90.7 秒；不含 Shell 启动、Oracle 复核和报告整理时间。
- Provider 原始审计 SHA-256：`03e64565d1bde9974a85f62a8644e21c0a3ed77890105f26294a6423f6e85cce`，大小 3,603,183 字节。审计文件为权限 `0600`，不含 API 凭据。

## 能力结果与边界

| 验收环节 | 状态 | 证据结论 |
|---|---|---|
| 真实 Thread / Provider / Tool Schema | PASS | SDK 审计关联 Thread 5520；模型与实际工具 Schema 如上。 |
| Mapping 选择及实际加载 | PASS | 四份相关 Mapping v1.1 出现在实际 Provider 请求中。 |
| Agent 模型发现与部分元数据探索 | PARTIAL | 发现并选择相关模型、描述字段/关系、定位项目；Discovery 和出库搜索均未完整分页。 |
| Agent 完整数据依赖计划 | FAIL | 没形成完整父子关联及两个根数据的收集计划；一次关联查询参数被拒绝且未恢复。 |
| Collector / Hosted CI / Candidate | NOT REACHED | Agent 在进入 Office 前停止。 |
| 独立 Oracle 文件核验 | NOT RUN | 没有候选 Excel。 |
| Accept / Finalize / 下载 | NOT REACHED | 没有 Candidate。 |
| 真实 UI HVR | NOT COMPLETED | 按本次授权与后端 Shell 执行分开记录；本报告不进行 UI 或认证操作。 |

本次已证明“Mapping 加载”本身通过，但真实业务结果未达成。主要可观察缺口是：Agent 没有利用已送达的 Mapping 完成所需关联计划、没有完成分页，并且没有纠正明确的查询错误。没有证据表明 Collector、Hosted CI 或 Candidate 服务存在本次缺陷，因为它们没有被调用。未修改代码，不自行扩展本 CC 的整改范围。

## 证据文件

- `agent_thread_trace.json`：初始任务、实际消息及首轮调用轨迹。
- `agent_followup_trace.json`：针对产品数量口径的业务澄清与 Agent 回复。
- `continuation_trace.json`：不含技术答案的继续指令及工具失败后的最终回复。
- `provider_sdk_audit.jsonl`：真实 OpenAI SDK 请求/响应、工具 Schema、工具调用和 Token usage。
- `provider_request_summary.json`：Provider 请求与工具结果摘要。
- `run_manifest.json`：Thread、工具调用、用量、Candidate 状态和 SHA 汇总。
- `oracle_scope_counts.json`：独立 ORM Oracle 当前数量基线。

