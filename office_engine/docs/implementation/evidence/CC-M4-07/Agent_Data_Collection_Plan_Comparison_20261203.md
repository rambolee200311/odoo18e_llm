# Agent 数据收集计划能力专项验证报告

**日期：** 2026-12-03  
**数据库：** `odoo18e_llm`  
**验证方式：** Odoo Shell → 现有 `llm.thread.generate()` Agent 调用链 → Retriever / Office / Collector / Hosted Code Interpreter  
**状态：** 已完成一次真实模型对照；不修改产品代码、不新增 CC、不操作 UI、不重复自动化回归。

## 1. 结论摘要

Office Tool 的现有 `sources[]`、`collections[]` 和 `tables[]` **能够表达多根及三层关系计划**。Thread 5717 中 GPT-5.6 Luna 的两个初始请求分别触发了计划格式错误；随后它形成的有效计划漏掉已在 Mapping 中给出的入库托盘子级关系，独立 Oracle 判为 FAIL。

使用相同任务、用户范围澄清、System Prompt、四份 Mapping、Provider Tool Schema 和工具选择，GPT-5.6 Sol 在一次计划结构错误后自行修正，提交了包含入库托盘子级及其产品关系的三层计划。Collector 收到 844 条根记录、2,048 条关系记录；Candidate SHA 与附件一致，独立 Oracle 对三张工作表及全部核对项判为 **PASS**。

本次结果表明：

- 第三层关系遗漏不是 Collector 或 Tool 无法表达、执行该关系的能力缺陷；同一 Tool Schema 下 Sol 成功表达并收集了该关系。
- Thread 5717 的最终计划遗漏关系，属于 Agent 没有把已知业务依赖落实到计划中的执行缺陷。更深层的模型内部原因不可观测，标记为 **UNKNOWN**。
- Tool Schema 确有易误用之处：单根参数与多根参数在 JSON Schema 中没有形成互斥分支，且全部作为顶层必填 nullable 参数；运行时才拒绝混用。关系边、表格节点和来源字段又分属不同数组，计划表达需要同时维护多个 key。
- 一次 Sol 成功不足以证明稳定性或模型总体优劣。本轮不据此改默认模型，也不提出新增本地规划器、Prompt 规则、验证门禁或组件。

## 2. 验证设计与变量控制

GPT-5.6 Sol 在新 Thread 5721 中通过真实 Provider 和现有 Agent 工具链执行。Provider 调用前脚本逐项比对 Thread 5717 首次请求快照，确认：

- 原始 HVR-06 用户任务逐字一致。
- 已确认的项目范围澄清逐字一致。
- System Prompt 与四份已加载 Mapping 完全一致。
- `odoo_record_retriever`、`office` 工具选择及其 Provider Tool Schema 完全一致。
- 本轮没有向 Agent 输入模型路径、字段、关系、查询条件或 Oracle 答案。

唯一预定变量为模型：`gpt-5.6-luna` 对照 `gpt-5.6-sol`。两者各只有一次真实任务样本，不足以作统计性结论。Thread 5717 因前两次 Office 参数错误还收到过一句不包含技术答案的继续指令；Thread 5721 在同一次 `generate()` 调用内自行恢复。因此工具调用、Token 和耗时用于描述此次轨迹，不作为严格单变量性能实验。

Thread 5721 使用 Odoo Shell，不是 UI HVR。Candidate 保持待确认状态，没有 Accept、Finalize 或切换 Current。

## 3. Tool Schema 和调用契约

现有接口有三层计划表达：

1. **根查询**：单根旧格式在顶层 `source_query` 中给出 `model/domain/fields/order`；多根格式在 `sources[]` 每个元素中给出唯一 `key`、根查询及该根的 `collections`。
2. **关系收集图**：每条 `collections[]` 边有 `key/parent_key/relation_field/relation_model/inverse_field/fields/order`。子边通过 `parent_key` 指向先前边，因而可以表达任意多层路径；One2many / Many2many 关系不放进普通 `fields`，而作为独立边声明。
3. **输出依赖**：`tables[]` 描述输出表；多根输出通过 `source_nodes[]` 与列的 `source_refs[]` 引用 root/node/field，并用 `aggregate_operation` 描述计算目标。

源码与运行时 Provider Schema 的核对结果：

- `llm_tool.py` 为 Office Tool 生成 `source_query`、`collections`、`sources`、`tables` 等参数。它提示 One2many / Many2many 应声明为 collection edge、子边使用前序 `parent_key`；多根描述也说明使用 `sources` 替代顶层单根参数。见 [llm_tool.py](../../../../../office_engine/office_engine_m3/models/llm_tool.py#L96-L289)。
- Provider Schema 将单根与多根相关顶层参数全部列为 required，但允许 nullable；Schema 没有以互斥分支约束 `source_query/collections` 与 `sources` 不得同时赋值。
- Collector 运行时才检查单根与多根不得混用，并检查 root key 唯一；关系边则按前序 key 解析父模型、关系字段及目标模型。见 [dataset_collector.py](../../../../../office_engine/office_engine_m3/services/dataset_collector.py#L373-L425) 及 [关系字段校验](../../../../../office_engine/office_engine_m3/services/dataset_collector.py#L204-L353)。

因此，表达能力足够，但一份请求要正确维护根查询、关系树、表格节点引用和列依赖。跨层字段依赖不是工具能从 `tables` 自动推导的；Agent 必须先把它完整写入 `collections`。

## 4. Thread 5717：失败轨迹

Thread 5717 使用 GPT-5.6 Luna。实际审计显示：Agent 先查询/描述相关模型和字段，后提交 Office 计划。

### 4.1 前两份计划错误

1. 第一份请求同时填写顶层单根 `source_query/collections` 和多根 `sources`。Provider Schema 接受了该形状，运行时返回 `export_plan_or_integrity_invalid: Use either the legacy single-root request or sources, not both.`
2. 第二份请求的 `sources` 重复了 `inbound`、`outbound` root key，运行时返回 `Each source must have a unique valid key.`

这两项是可观察到的计划序列化错误。第一项同时暴露了 Schema 未表达互斥关系的问题；第二项是 Agent 重复生成 root，不是 Collector 无法查询。两条错误都被工具返回给 Agent。

### 4.2 最终计划与漏项

收到一般性继续指令后，Luna 提交了可执行计划，但入库关系图只有：

`入库订单 → inbound_order_product_ids → 父产品行 → product_id → 产品`

它没有声明已加载的 `inbound_order_product_pallet_ids` 子关系及子行产品关系。Inbound Mapping 在当次 Provider 上下文中已明确给出该关系、父行产品可为空的事实及子行数量计算口径。最终计划字段未收集托盘子行产品。

Collector 正常执行该计划：总根记录 844（入库 225、出库 619），关系记录 1,618，关系对 2,702。Candidate 1872 的独立 Oracle 为 **FAIL**：入库明细 354 行，但产品身份为空；月度汇总预期 285 行，Candidate 252 行，缺 142、多 109。出库明细和月度订单数符合 Oracle。详见 [Prompt 精简执行报告](HVR06_prompt_trim_20261203/HVR06_Prompt_Trim_Execution_Report.md)、[Thread 5717 执行轨迹](HVR06_prompt_trim_20261203/continuation_trace.json) 和 [原 Oracle 结果](HVR06_prompt_trim_20261203/independent_oracle_result.json)。

## 5. GPT-5.6 Sol：真实对照结果

已配置的 `gpt-5.6-sol` 通过同一 OpenAI Provider 的现有 Chat Completions Agent 路径运行。首次 Office 计划将 `inbound_order_product_ids` 同时放在根 `source_query.fields` 和 collection 边中。Tool 返回明确错误，要求将 One2many 留在 collection。Sol 随后在同一 Agent 调用中修正，没有追加用户提示。

修正后的计划为：

- 入库根：项目、日期、状态及订单类型 Domain；订单字段包含 `id/billno/reference/date/project/state/type`。
- 入库边：根订单 → `inbound_order_product_ids` 父产品行；父行 → `product_id` 产品；父行 → `inbound_order_product_pallet_ids` 托盘子行；托盘子行 → `product_id` 产品。
- 出库边：根订单 → `outbound_order_product_ids` 产品行；产品行 → `product_id` 产品。
- 表格计划分别将月度汇总、入库明细、出库明细的列依赖关联到这些来源节点。

这包含了 Thread 5717 漏掉的第三层入库分支。Collector 返回 844 条根记录、2,048 条关系记录。Candidate 1873 为 `partially_verified`，文件 73,473 bytes，实际附件 SHA 与 Candidate SHA 一致：`8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004`。

独立 Oracle 使用此前保存的 ORM 快照 `TV_MultiRoot_HVR06_20261127/oracle_raw_source.json`，未提供给 Provider 或 Hosted CI。核对结果 **PASS**：225 入库订单、619 出库订单、354 入库产品明细、1,174 出库产品明细、285 月度产品汇总；四个月的入/出库订单数分别为 101/143、46/184、38/127、40/165；字段值、数量、排序、汇总和重复身份检查均一致。完整核对结果见 [Sol 独立 Oracle 结果](HVR06_model_compare_20261203_gpt56_sol/independent_oracle_result.json)。

## 6. 两模型实测对比

| 指标 | Thread 5717：GPT-5.6 Luna | Thread 5721：GPT-5.6 Sol |
|---|---:|---:|
| Prompt / Mapping / Provider Tool Schema | 精简后基线 | 与 5717 首次请求完全一致 |
| Retriever 调用 | 14 | 10 |
| Office 调用 | 3：两次格式错误，后续生成 Candidate | 2：一次字段位置错误，随后修正并生成 Candidate |
| Agent Provider 请求 | 11 | 5 |
| Agent Provider Token | 250,825 | 114,087 |
| Hosted Code Interpreter Token | 44,462 | 21,674 |
| `thread.generate()` 实测累计时间 | 136.603 秒（49.358 + 87.245；不含两次调用间等待） | 158.77 秒 |
| Collector 根 / 关系记录 | 844 / 1,618 | 844 / 2,048 |
| Candidate | v1872，`partially_verified` | v1873，`partially_verified` |
| 独立 Oracle | **FAIL**：入库产品身份与月度汇总不完整 | **PASS**：全部规定数据与汇总一致 |

Sol 本次 Agent Token 和 Hosted CI Token 均较少，但 `generate()` 实测时间比 Luna 轨迹长约 22 秒。两次调用的续接次数、Provider 响应时间和执行轨迹不同；不能将 Token 或耗时差异归因于模型本身，也不能用一轮结果推导稳定成功率。

## 7. 模型兼容性边界

配置中虽有 GPT-5.5 Pro，但实际调用返回 HTTP 404：`This is not a chat model ... /v1/chat/completions`。该尝试只有一次 Provider 请求，没有模型响应、Agent Tool Call 或 Token，故未计入能力比较。原始记录见 [GPT-5.5 Pro Provider 审计](HVR06_model_compare_20261203_gpt55_pro/provider_sdk_audit.jsonl)。

本轮选用 GPT-5.6 Sol 作为 Luna 的同系列较强对照变体；它已由本次完整工具任务证明可通过现有路由运行。没有切换 API 路由或修改配置。开发库模型清单还包含 GPT-6.1-Sol / Terra，但本轮没有调用它们，因此其现有路由兼容性与相对能力等级标记为 **UNKNOWN**；不能据本报告声称 Sol 是所有已登记模型中能力最强者。

## 8. 根因判断

| 现象 | 判断 | 证据边界 |
|---|---|---|
| 单根参数与 `sources` 同时出现 | Tool Schema 的互斥表达不足，且 Agent 使用错误 | Provider Schema 可接受该形状；运行时拒绝。责任是混合原因。 |
| 多根 root key 重复 | Agent 计划格式错误；唯一性只在运行时拒绝 | 错误已返回 Agent；单次重试后仍需后续继续指令。 |
| Luna 最终计划漏掉入库托盘子关系 | Agent 数据依赖/关系规划遗漏 | Mapping 已包含关系；Collector 按计划运行。隐含推理原因 **UNKNOWN**。 |
| Sol 同 Schema 下完成三层关系并通过 Oracle | 现有 Tool 能力充足；较强模型在该样本能形成完整计划 | 单次模型对照，不能证明重复稳定性。 |
| Retriever 错误是否阻断后续执行 | 本次未发现通用执行链提前终止 | Sol 在有效的 Tool 错误后继续调用并完成；不代表覆盖所有错误。 |

## 9. 最小改进建议

1. **不增加本地关系规划器、验证器、Prompt 规则或业务特例。** 本次已证明当前 Collector 可以执行三层关系计划，独立 Oracle 也证实业务数据完整。
2. 若负责人决定后续优化 Tool 易用性，可仅评估把旧式单根与 `sources` 多根在 Provider Schema 中表示为互斥形式，并明确 root/edge key 唯一要求；需先确认 Provider 所支持的严格 JSON Schema 子集及旧调用兼容性。本轮不修改 Schema。
3. 对模型选择只保留观察结论：GPT-5.6 Sol 在本次任务中完成度更高，但 N=1，不能据此切换默认模型。若将来需要决策，应在其他代表性任务上按相同 Prompt、Mapping、Schema 和 Oracle 做少量对照，而不是重复 HVR-06。

## 10. 交付边界与证据

- 本轮没有修改产品代码、Prompt、Mapping、Tool Schema、业务记录或冻结文档；没有新建 CC，也没有重跑自动化回归。
- GPT-5.6 Sol 通过 Odoo Shell 执行真实 Provider / Retriever / Office / Collector / Hosted CI 链路；业务结果已由独立 Oracle 核验，但没有完成 UI 审核、Accept、Finalize 或下载。
- 本轮主要证据：
  - [Thread 5717 提示词精简及失败报告](HVR06_prompt_trim_20261203/HVR06_Prompt_Trim_Execution_Report.md)
  - [GPT-5.6 Sol 首次请求上下文快照](HVR06_model_compare_20261203_gpt56_sol/first_request_context_snapshot.json)
  - [GPT-5.6 Sol Agent 与 Tool 轨迹](HVR06_model_compare_20261203_gpt56_sol/agent_run_trace.json)
  - [GPT-5.6 Sol 原始 Provider 审计](HVR06_model_compare_20261203_gpt56_sol/provider_sdk_audit.jsonl)
  - [GPT-5.6 Sol Candidate XLSX](HVR06_model_compare_20261203_gpt56_sol/candidate.xlsx)
  - [GPT-5.6 Sol 独立 Oracle 结果](HVR06_model_compare_20261203_gpt56_sol/independent_oracle_result.json)
  - [GPT-5.6 Sol 执行摘要](HVR06_model_compare_20261203_gpt56_sol/run_manifest.json)

主要证据 SHA-256：

| 文件 | SHA-256 |
|---|---|
| GPT-5.6 Sol 首次请求上下文 | `3b5a4dd2edb39bcc158156a84cd2b00522f7161aba853fb6dd2b049430544bc1` |
| GPT-5.6 Sol Agent 轨迹 | `6b667a4f839a38e0fe8872d407ab99be4f7157afb47971ba067751fdb214d700` |
| GPT-5.6 Sol Provider 审计 | `6da8061a27870fefcbe13ef75abff142fe303bb3cd6a66f156ea70d3b1562058` |
| Candidate 1873 XLSX | `8c372672324637c1b35211ecd0d1e47bb17162635579da6b4534f439b6b1d004` |
| Sol 独立 Oracle 结果 | `09fcb48c7f5638ce842003c2ad74925868fab4ca44474d992bcf9acc1f0fa66a` |
| GPT-5.5 Pro 失败请求审计 | `b3358d3b77f34bc4079787276db10a90a97d91c9f9ffc7cd1bda862723517ec9` |

**提交结论：** 本次实证支持“Thread 5717 漏项主要发生在 Agent 计划形成，而不是 Collector 无法表达/执行第三层关系”；也确认当前 Schema 有造成格式错误的可用性缺口。GPT-5.6 Sol 在单次任务中成功补足关系并通过独立 Oracle。是否开展轻量 Schema 改进或调整后续模型选型，留待负责人决定。
