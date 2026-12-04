# v1474 后续设计评审方案：表级行粒度、执行证据与 Oracle 更正

**状态：** Draft — 待负责人评审
**日期：** 2026-11-30
**范围：** 设计审查与最小方案；本轮未修改产品代码、Prompt、Tool Schema、验证器、Collector、Handoff 实现、数据库或历史验收记录，未调用 Provider、未执行 HVR。

## 1. 结论摘要

1. **HVR-06 Oracle 应以 2026-11-27 已通过的多根 TV 独立 Oracle 为基线。** 本轮 `oracle_expected.json` 的入库产品层取值错误，不能用于 HVR-06 产品维度核验。该历史文件及 v1474 的失败记录保留原样；本报告记录其不再作为正确验收 Oracle 的更正结论。
2. **表级行身份是当前契约缺口。** `source_nodes` 表示表使用的数据节点，`source_refs` 表示列的字段来源；二者都没有声明“一行对应哪个源节点”。建议只在现有多根 table 计划增加 `row_source`，不改变 `sources[]`、`roots[]`、Collector 或 JSON 文件结构。
3. **Handoff 按 table 解释行身份。** `row_source` 非空且表是直接记录投影时，要求 Hosted CI 写入隐藏复合身份列；聚合或非直接追溯结果不产生伪身份。
4. **Verifier 限定为客观来源身份与直接字段投影。** 它从 `row_source` 对应节点核对行数、复合身份和可直接追溯的字段值；不执行 join 规划、业务聚合、公式计算或语义判断。跨根聚合继续沿用 `INSUFFICIENT_EVIDENCE`，不在本地重算。
5. **关系探索指引不是没有发送。** Provider 审计显示修订后的指引及两个工具确实进入 GPT-5.6 Luna 请求。但模型看到父行存在 `product_id` 元数据后，未继续 describe 该父行的下一层子关系，也未对该关系做只读数据检查。当前指引所说的“字段缺失”没有区分字段定义存在但实际值为空的情形；无需再叠加一段 Prompt。
6. **CI 运行代码未进入本轮现有审计记录。** 现有受限审计记录 Agent 的 Chat Completions 请求/响应；Hosted CI 走独立 Responses 请求，当前 Adapter 只汇总 CI call ID 等信息。建议把 CI 请求和每次执行代码、状态及受限输出作为事件写入同一受限 JSONL 审计机制。
7. **`indeterminate` 未持久化是明确的状态记录缺口。** 当前版本已保持 `verifying`、无 Candidate、Current 不变并禁止自动重放；但返回的清理状态、可用 Provider ID 与错误类别没有写回版本。最小修复可复用现有版本字段，不新增状态或模型。

## 2. HVR-06 Oracle 更正

### 2.1 正确的验收基线

HVR-06 应引用已通过的独立 Oracle：

| 核验项 | 正确预期 |
|---|---:|
| 入库订单 | 225 |
| 出库订单 | 619 |
| 入库产品明细 | 354 |
| 出库产品明细 | 1,174 |
| 月份 × 产品汇总行 | 285 |
| 月度入库单数（2026-06 至 2026-09） | 101、46、38、40 |
| 月度出库单数（2026-06 至 2026-09） | 143、184、127、165 |

来源：`office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127/oracle_raw_source.json`（SHA-256 `0f08c58dfed6143917c1aeb4575a15b7c8b1377e1f47a058acef4c3e52ce5ac5`）、`independent_oracle_results.json`（SHA-256 `c8c4d5404c9a8daafac9881db2b76e6bfea676baebc262d74035b6c971922926`）及 `verify_multi_root_outputs.py`（SHA-256 `3ee96806da118d4ef28db8f257b3beea8214658ad53b79132c411fa11604e98b`）。三次独立 Provider / Hosted CI 运行均核对了 354 条入库明细、1,174 条出库明细、285 个汇总组和每月订单数；结果为 3/3 PASS。

上述源快照与 v1474 对应开发库的记录身份和值已在 `RCA_v1474_20261130.md` 中比对一致。它可以作为本次 HVR 的业务 Oracle；真实 UI 运行仍需核对实际 Candidate 和下载文件，不能把 TV 的 PASS 当成本轮 HVR 已通过。

### 2.2 本轮错误 Oracle 的边界

`HVR06_14_new_thread/oracle_expected.json`（SHA-256 `adba9847f289df48b45b5dcad4609b16fba12555871d94d9473eca7215bcec06`）从入库产品父行读取直接 `product_id`，没有沿其子级产品明细读取产品身份，因而得到 252 个汇总行及空产品身份。这与模型中实际产品层级不符，不能作为 HVR-06 产品级正确性标准。此前 RCA 与执行记录仍完整保留，文件不覆盖、不改写；后续 HVR 结果应明确引用上节的正确 TV Oracle，并把旧文件标注为历史错误口径，不得继续拿 252 行判定。

v1474 的 Candidate 仍是实际业务结果失败：缺少入库产品子级关系，产品编码/名称缺失，产品月汇总也不正确。纠正 Oracle 不改变 v1474 的失败结论。

## 3. 表级行粒度的最小契约调整

### 3.1 现状与缺口

冻结 TDD v0.10 §21.2 / §21.4 已分别定义 `source_nodes[]`、`source_refs[]` 和“仅对可逐行追溯的投影行写复合身份”的原则；CC-M3-06 v0.2 也明确聚合行不加身份、不构造虚假身份。但 Tool Schema 没有单独的 table 行身份来源字段：

- `office_engine/office_engine_m3/models/llm_tool.py:207-276` 的多根 table 只有 `name`、`source`、`source_nodes`、`columns`。
- `source_nodes` 说明被表使用的数据依赖；`source_refs` 指出每列引用哪个根/关系节点的字段。
- `office_engine/office_engine_m3/services/export_verification.py:164-168` 却把 `source_nodes` 当作行来源并要求其长度恰为 1；`267-320` 再以首个节点生成预期行和身份。
- 对每列当前读取 `source_refs[0]`（`export_verification.py:305-310`），因而没有独立契约说明多来源列应如何逐行验证。

v1474 明细表引用订单根、产品行和产品节点，且同一工作簿还含聚合表。整体 `verification_profile=grouped_aggregate` 不能表达每一张表不同的行粒度；`source_nodes` 也不能兼作行来源。Hosted CI 因而收到不够明确的身份列适用条件，Verifier 随后也无法从多依赖节点中确定应按哪一层还原行。

### 3.2 建议的 Tool Schema

在多根 table 增加一个可空字段 `row_source`，形状为 `{root_key, node_key}`：

```json
{
  "name": "入库订单明细",
  "source": null,
  "source_nodes": [
    {"root_key": "inbound", "node_key": "root"},
    {"root_key": "inbound", "node_key": "product_lines"},
    {"root_key": "inbound", "node_key": "products"}
  ],
  "row_source": {"root_key": "inbound", "node_key": "product_lines"},
  "columns": []
}
```

这里 `row_source` 仅示意契约形状，不代表对 HVR-06 的技术提示或固定计划。属性语义：

- `source_nodes[]`：本表依赖哪些已收集节点。
- 每列 `source_refs[]`：该列直接引用哪些已选节点字段。
- `row_source`：直接投影时，每个输出数据行对应的唯一源记录节点。
- `row_source` 必须引用 `source_nodes[]` 中已有节点。关系节点的行身份同时绑定其 Collector 父子边及即时 parent identity。
- `row_source=null`：例如跨根聚合、语义结果或不能逐行对应某个原始记录的输出；不得构造隐藏身份。
- 一张表出现 `aggregate_operation` 时，不设置 `row_source`；明细表即使与聚合表同处一个 `grouped_aggregate` 工作簿，也按自己的 `row_source` 处理。
- 沿用现有严格 Tool Schema 风格，新 nullable 属性如何纳入 Provider `required` 列表，应与当前 `additionalProperties=false` / 所有属性显式要求的模式一致；执行层对旧直调缺字段视为 null，确保旧调用兼容。显式 `action=edit` 路由仍仅由 `action` 决定。

`row_source` 是结构性声明，不是服务端对业务模型、字段、范围或行数正确性的判断。它不扩展 Collector 的数据读取职责，也不替用户决定输出粒度；Agent 仍依据用户任务和当前已有的元数据规划。

### 3.3 Handoff 调整

`office_engine/office_engine_m3/services/data_handoff.py:76-95` 目前将复合身份规则写成“顶层 `record_projection` 且表仅对应一个来源节点”。建议只替换该条件：

1. 遍历每张表；`row_source` 非空且为直接记录投影时，从该节点为该行写隐藏 `__office_root_key`、`__office_node_key`、`__office_record_id`；关系节点另写 `__office_parent_id`。
2. `row_source=null` 的聚合/语义结果不写这些身份列；不从表依赖、汇总键或行号伪造来源身份。
3. 身份列不作为可见业务列。`source_nodes` / `source_refs` 继续表示依赖和字段来源，不转作 join 指令。
4. 保持 legacy 单根 `__office_record_id` 与可选 parent identity 契约不变。仅修改 instruction 对 table 身份规则的说明及现有请求摘要，不改变 `dataset.json` 内容、SHA、挂载通道或 Collector。

### 3.4 Verifier 调整边界

`export_verification.py` 仅把投影行核对的锚点从 `source_nodes[0]` 改为 table 的 `row_source`，功能限于：

- 根据 `row_source` 对应 envelope 节点重建源行序列，核对候选行数及 `(root_key, node_key, model, record_id, immediate_parent_id)` 复合身份。
- 对每个**单一、直接、可确定地映射到该行的 source_ref**，比对 XLSX 单元格与 Collector 原始选中值。引用行来源节点、其确定的祖先字段或沿已声明关系可唯一关联的目标字段时，只沿现有关系边定位数据，不推断关系、不新增查询。
- 对多个来源合成的列、聚合列、由一对多子节点压成单值的列及语义计算列，不在本地重算；该列或表按现有 `INSUFFICIENT_EVIDENCE` 语义报告不可独立证明。不要仅因“无法验证聚合”就断言文件错误。
- 仍检查身份缺失/错配、缺行/多行、字段投影不符；跨根汇总表不强制身份，保持既有文件 / Candidate / 用户确认边界。

这不是本地报表引擎：不实现业务分组、求和、去重、跨根 join、公式解释或 Excel 生成。Verifier 的直接字段比较是来源投影核对，不是对用户业务计算结果的复算。

## 4. 为什么既有关系探索指引没有改变本次关系计划

### 4.1 可由调用证据确认的事实

- Thread 4340 审计记录 `provider_audit.jsonl`（SHA-256 `242c89b23e4ba81253dd08535001ba08f86d57e16d42cacd40a2826129362ab2`）确认 Provider 是 `gpt-5.6-luna`，工具绑定 `odoo_record_retriever` 与 `office`。
- Provider 的 system messages 中实际包含“当前模型层级字段缺失时继续查看相关关系”“describe 关系目标模型”和“每个输出字段都要追溯到 root / collection 数据依赖”等已修订指引。故不是“Prompt 没有进入 Provider 请求”。
- Agent 对入库订单、入库产品父行执行了 describe。父行的实际 Registry 描述中已有 One2many `inbound_order_product_pallet_ids`，目标模型为 `world.depot.inbound.order.products.pallet`；但该目标模型未出现在 describe 调用列表中。
- 检索记录显示 Agent 没有对该父行的 `product_id` 值做只读结果检查，也未搜索下一层目标模型。最终 plan 继续选择父行 `product_id`，没有声明其子级集合边。ORM 后验核对确认本范围 354 个父行的直接 `product_id` 全空，而实际产品信息存在于下一层明细。

### 4.2 根因判断与限制

**已确认的执行机制：** 指引覆盖了“目标字段/关系在元数据中不存在”的情形；本次父行的 `product_id` 在 Schema 中确实存在，Agent 把“字段存在”当成已满足数据依赖，没有验证这个关系在所选记录中是否有值。Registry `describe` 返回结构和关系，不返回生产记录中的填充率或数据值。调用轨迹证明了计划遗漏，但无法证明模型内部的单一心理原因；不得把推断包装成 Provider 的内部思维事实。

这属于 Agent 对元数据和实际关系值的利用不足，与 Tool Schema/Handoff 的表级行身份缺口是两条相关但独立的问题。新增 `row_source` 能消除“依赖节点=行节点”的契约混淆，**不会单独保证 Agent 选到业务数据真正所在的更深关系层**。

### 4.3 建议的处置

- 本方案不再增加 Prompt 段落，不修改 Retriever、Collector 或业务数据。
- 保留已有关系指引。后续真实 HVR / 受控自动化观测应核对 Agent 是否在字段定义存在但所选值为空时，调用现有 Retriever 做有界只读核实并继续相关 describe；Oracle 作为隐藏验收，不向 Agent 暴露。
- 不因这一条历史样例增加服务端“字段非空率”门禁，不自动扩展 Agent 的查询计划，不遍历无关关系。若在契约调整后仍反复出现计划缺失，再基于实际 Provider 调用链评审独立的通用方案。

## 5. Hosted CI 执行证据与现有审计复用

当前 `office_engine/office_engine_m3/models/llm_provider.py:16-108` 的受限 JSONL 记录 SDK Chat request / response；`_AuditedOpenAIClient` 只包装 `client.chat.completions`（约 145-166 行），不包装 Responses。Office 导出通过 M2 `_provider_dependencies()` 得到真实 OpenAI SDK client，再由 `odoo-llm/llm_openai/services/responses_adapter.py:239` 调用 `responses.create()`。该 Adapter 的 `_collect_output_refs()`（约 679-701 行）保留 CI call ID / container / 文件引用，不保留每次 `code_interpreter_call` 的代码和 outputs。因此 v1474 的高层 receipt 有 CI call IDs，但没有执行 Python 代码或 stdout，无法还原哪次迭代写了哪些行/身份列。

CC-M3-06 组件集成证据已证明 Responses API 原始 `output` 中可取得每次 CI 执行的 `id/status/code/outputs`（见 `provider_component_run_01/hosted_ci/execution_01.json`）。建议在**现有受限 Provider 审计 JSONL** 加入 Responses/CI 事件，不建新模型或审计平台：

1. 复用现有开发库门槛、Thread allowlist、绝对文件路径、`OFFICE_M4_TV_OBSERVABILITY` 开关和文件 `0600` 权限；只对显式批准的开发 Thread 启用。
2. 记录 Chat tool call 与 Office request digest、Provider Responses request/response ID 的关联，以及每个 CI call 的顺序、call ID、状态、代码 SHA / 受限执行代码、输出类型/状态和受限文本输出。
3. 不记录 API Key、Authorization Header、整个 dataset.json 或 Candidate 文件字节；对 stdout/outputs 设长度上限并过滤凭据。若输出内容是业务记录回显，保留其摘要或哈希而不复制记录正文。
4. 保存 Provider response 后再正常清理远端资源；本地证据采集在清理之前完成。审计写入失败不能改变 Provider/Office 行为，但应在 ATR 中标记 CI 代码证据缺失。

这是测试观测补充，不改变真实 Provider 请求参数、Hosted CI 任务、候选文件或产品用户可见行为。

## 6. `indeterminate` 最小持久化方案

### 6.1 当前行为

`export_orchestrator.py:415-425` 对调用异常返回 `provider_outcome_unknown`；`426-451` 对 Adapter 返回 `operation_status=indeterminate` 也直接返回。两条分支都没有把运行时结果写回 Workbook Version。

Version 已有以下字段：`provider_response_id`、`provider_tool_call_id`、`provider_file_id`、`provider_usage_json`、`provider_cleanup_state`、`error_code`；登记尝试时版本已进入 `verifying` 且 `provider_cleanup_state=pending`。当前测试 `test_indeterminate_provider_attempt_is_not_silently_replayed`（`office_engine/office_engine_m3/tests/test_export.py:1627-1689`）证明后续调用不再发出第二次 Provider 请求，Session Current / last valid / revision 不变。

### 6.2 建议

在现有 Workbook Version service 增加一个仅由内部调用的安全更新操作，或扩展现有记录函数；只写入已知且经现有 `_safe_metadata` / `_safe_usage` 清洗的数据：

- `error_code = provider_outcome_unknown` 或现有规范化 Provider 错误类别；
- 已取得时保存 Provider response ID、CI call ID、file ID、usage；未知字段保持空；
- 将 `provider_cleanup_state` 写为实际 Adapter 结果映射值（completed→complete、cleanup_pending/unknown→pending，其他按现有定义）；
- 状态继续为 `verifying`，无 Candidate 时不得创建 output attachment / output SHA，不推进 Current / last valid，不改 `delivery_state=not_finalized`。

若 Adapter 调用直接抛异常而无结果对象，只持久化安全错误类别和清理 `pending`；不能猜测远端清理完成。后续调用仍使用当前“verifying 且无输出 → 返回 indeterminate，不自动重放”路径。该方案不新增版本状态、模型、独立错误码体系或自动恢复框架。

## 7. 建议验收矩阵（待批准后纳入后续 CC）

| 范围 | 测试重点 | 通过证据 |
|---|---|---|
| Oracle 更正 | 同一 HVR 使用 11-27 独立 Oracle；旧错 Oracle 保留 | HVR 记录引用正确 SHA、行数/身份和逐字段核验结果 |
| Tool Schema / 兼容 | `row_source` 与 `source_nodes/source_refs` 分离；旧单根、缺字段历史直调、显式 edit 均兼容 | Provider 实际 Schema、Tool Execute、ORM 集成断言；edit 不触发 Collector |
| 行身份生成 | 混合工作簿 detail 表有 `row_source`，aggregate 表为 null | Hosted CI 输入指令及输出 XLSX 隐藏身份列核对 |
| Verifier 投影 | root/关系节点 row source、多依赖节点、ancestor 字段、单一 M2O 目标字段、重复 ID、错 parent、漏行/多行/错值 | 记录身份及直接字段投影客观比对 |
| 聚合边界 | 跨根聚合没有身份列，不由本地重算 | 结果仍为现有 `INSUFFICIENT_EVIDENCE` 语义；TV/HVR 独立 Oracle 验业务值 |
| 关系发现行为 | 字段元数据存在但记录值缺失、目标位于相关下一层的通用合成模型 | Provider request audit / Retriever describe+bounded search 轨迹 / 隐藏 Oracle；不固定业务模型名或字段答案 |
| Hosted CI 观测 | 一个 Responses 请求含多个 CI call，代码成功、报错及超时路径 | 同一 allowlisted audit JSONL 可关联请求、call、代码摘要、状态及受限 outputs |
| indeterminate | 返回 indeterminate、抛连接异常、cleanup complete/pending/unknown | version 记录实际可得字段；verifying、无输出/sha、Current 不动且不得自动重放 |

## 8. 边界、风险与下一步

### 保持不变

- 不修改 Collector、sources[] / roots[]、嵌套 JSON 或文件挂载架构。
- 不改数据权限、M2/M3 Candidate 与确认生命周期。
- 不引入本地 Excel Writer、业务规划器、跨根计算器、新 Tool、新模型、Prompt 堆叠或业务专用规则。
- Verifier 不计算业务聚合，也不替代独立 Oracle 和真实 UI HVR。
- 不修改本轮 HVR-06 原始记录；真实 HVR 尚未通过。

### 风险与待评审决定

1. 是否采纳 table 字段名 `row_source` 及其 nullable Provider Schema 兼容形式。
2. 是否接受仅对可确定的一对一/祖先关系字段作直接投影核对；无法唯一关联的字段保持 `INSUFFICIENT_EVIDENCE`。
3. Hosted CI `code` 可能含局部数据字面量；现有 allowlist/0600 之外，审计输出还需受限长度及敏感内容规则。是否在审计失效时仍运行真实用户请求，应沿用现有“观测缺失如实记为缺证据”，不改业务行为。
4. Version 现有 `error_code`/provider metadata 足以持久化 unknown summary；实际写入应经现有受控 Workbook Version service，不直接绕开其内部写入保护。

**建议评审路径：** 先批准或调整本方案；之后才版本化更新 M3 TDD / Implementation Plan 并定义实施 CC。当前报告本身不构成冻结设计或实施授权。完成方案评审前，保持 Collector/JSON 路径、Prompt 与生产代码不变。
