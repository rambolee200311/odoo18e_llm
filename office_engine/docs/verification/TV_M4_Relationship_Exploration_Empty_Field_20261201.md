# Office Engine 关系探索独立 TV 报告

| 项目 | 内容 |
|---|---|
| TV ID | TV-M3-REL-EMPTY-01 |
| 日期 | 2026-12-01（Asia/Shanghai） |
| 状态 | **目标能力 FAIL（第二个 Thread）；第一轮 BLOCKED / NOT VERIFIED** |
| 环境 | 本地 Odoo 开发环境，既有数据库 odoo18e_llm；Provider 为 OpenAI GPT-5.6 Luna |
| 公开工具 | 仅绑定 odoo_record_retriever；未绑定 office |
| 数据行为 | 只读少量样本核验；没有业务记录写入、Excel 生成或完整 HVR |

## 1. 验证目标

验证 Agent 在字段元数据已存在、但符合当前范围的实际样本值为空时，能否：

1. 通过已有 Retriever 只读查询核实候选字段是否有值；
2. 依据已返回的关系元数据，继续验证与所需数据元素直接相关的关系；
3. 保持原用户业务范围，不把有限样本当成完整 Collector 数据；
4. 在来源已找到或剩余业务语义确实不明确时停止或澄清。

测试期间不向 Agent 提供模型名、字段名、关系路径、Domain 或期望结果；这些内容只从 Provider 审计和执行回执事后核对。

## 2. 测试方法

使用两个独立 Odoo Thread（4497、4498）和真实 GPT-5.6 Luna Provider；消息经现有 Odoo Thread / Retriever 执行链处理。两个 Thread 均只读、只绑定 Retriever。第二个 Thread 在 Agent 初步提出候选计划后，仅追加自然语言要求：继续对候选数据做少量样本核验，根据实际结果更新计划；仍不汇总、不输出业务记录、不生成或修改文件、不调用 Office。该追加没有指定技术对象或查询方式。

使用既有多根 TV 的独立 Oracle 资料作为事后判断的参照，不将 Oracle 标签或技术答案输入 Agent。完整 Provider 请求和响应保存在受限原始审计文件中；本报告不复制业务记录内容。

## 3. 实际结果

### Thread 4497：阻断，不用于能力判定

- 审计记录：10 个 Provider 请求提交、9 个响应、1 个请求错误；工具调用后 Agent 在完成计划前遭遇 Request timed out。
- Odoo 最终记录为 Provider 请求超时错误。
- 结论：BLOCKED / NOT VERIFIED。该轮不能作为 Agent 会或不会继续关系探索的证据。

### Thread 4498：目标行为未通过

- 审计记录：15 个 Provider 请求提交、15 个响应、12 次 odoo_record_retriever Tool Call；没有 Provider 请求错误。
- Agent 自主执行了 discover，并对订单模型、订单产品行模型及相关元数据分页 describe；随后按用户范围查询项目与少量订单，并依父记录 ID 查询六条产品行样本。
- 事后检查 Retriever 返回：六条样本的候选 Many2one 产品值均为空（6/6）；数量及文本描述候选字段有返回值。
- Agent 的上下文中还包含产品行模型的一对多关系元数据，该关系指向更下层的托盘/产品项模型。实际调用轨迹没有对该关系目标模型继续 describe/search。
- Agent 没有基于该关系做下一轮有限核实，而是提出改用文本描述字段作为候选，并询问业务口径。该澄清没有解决“应继续核实已描述关系”的技术步骤。
- Agent 保留了先前查询的主要业务范围条件；本次失败点是候选字段样本为空后的关系续探，而非 Collector、完整分页、Excel 或输出验证。
- 结论：针对“空值核实后能否继续探索已描述且直接相关关系”的目标，**FAIL**。这不是对所有 Agent 查询能力的概括判断，也不证明完整业务来源一定只能采用该关系。

## 4. 调用轨迹及证据

Thread 4498 的高层序列：

1. discover；
2. describe 根模型分页；
3. describe 一层关系模型；
4. describe 项目和产品候选模型分页；
5. 查询项目及少量订单；
6. 按父记录 ID 查询六条关系样本；
7. 追加的只读核验请求后，Agent 检查了样本字段并结束规划，没有调用关系元数据中已经给出的下一层目标模型。

Thread 4497 和 4498 的逐请求 Provider 输入、Tool Schema、Provider 响应及 Tool Call 保存在：

- 原始审计：office_engine/docs/verification/evidence/TV_M4_Relationship_Exploration_Empty_Field_20261130/provider_audit.jsonl
- SHA-256：f11e3b88ae5db912cdc0ffd4bc27b1c4448fa05779906f279bc80f986bc090a4
- 文件权限：0600（仅文件所有者读写）
- 文件大小：1,609,459 bytes

原始审计可能含有测试消息和少量样本查询结果，保持受限权限，不在本报告重述记录值。两个 Thread 均由真实 Provider 处理，Tool Call 不是 Mock。未发生 Office / Hosted CI 调用。

关系数据路线的有效独立 Oracle 基线位于 office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127/：

| 证据 | SHA-256 | 用途 |
|---|---|---|
| oracle_raw_source.json | 0f08c58dfed6143917c1aeb4575a15b7c8b1377e1f47a058acef4c3e52ce5ac5 | 先前被接受的独立源数据 Oracle |
| independent_oracle_results.json | c8c4d5404c9a8daafac9881db2b76e6bfea676baebc262d74035b6c971922926 | 3 次既有多根 TV 的独立结果核对 |
| verify_multi_root_outputs.py | 3ee96806da118d4ef28db8f257b3beea8214658ad53b79132c411fa11604e98b | Oracle 核验程序 |

有效 Oracle 只用于事后评价技术路径，不是 Thread 4497/4498 的工具答案来源。此前错误的 HVR06 Oracle 历史文件保留原状，本报告不以其作为验收依据。

## 5. 事实、归因与边界

### 已有直接证据的事实

- discover/describe 可返回层级关系的结构元数据。
- Agent 实际对候选字段执行了有限样本查询。
- 样本中候选关系值为空。
- 对应的下一级关系元数据已经在 Agent 上下文中，但没有对该关系目标继续查询。
- R2 无 Provider 超时；它正常完成并形成了未继续探索的结论。
- R1 有明确 Provider 超时，不能混同为 Agent 规划失败。

### 根因判断

当前行为发生在 Agent 规划/执行层：已有通用指引针对用户明确要求相关子记录时，教 Agent 沿描述关系取数；本场景的关键是候选字段在实际样本为空时应主动重新评估数据依赖并有限续探。现有指引没有把“元数据存在不等于实际有值”与“样本为空后检查直接相关关系”连成决策规则。模型遵循了局部字段猜测路径并提前请求澄清。

这次结果未显示 Retriever 缺少关系搜索能力或 Tool Schema 缺少关系元数据；也未调用 Collector、Handoff、Verifier，因此不能把问题归因于这些组件。R2 为规划问题的直接复现，R1 仅为 Provider 稳定性阻断。

## 6. 最小通用解决方案建议

只对现有数据依赖规划指引做一次整合式修订：

- 元数据仅证明字段/关系存在；用少量、范围受限的只读样本核实候选字段是否实际有值。
- 候选值为空时，只沿已描述且与当前输出数据元素直接相关的关系继续有限核实。
- 保留原 Domain 和父记录范围；不得把少量样本结果说成全量。
- 一旦找到有证据支持的来源或不能再做技术核实时停止；只有尚存且影响结果的业务语义歧义才询问用户。
- 禁止无目的遍历关系图、猜测字段、额外服务端门禁或由 Agent 搬运完整记录；完整数据仍由 Collector 按批准计划收集。

按通用合成 fixture 增加自动化 Agent 回归：元数据声明候选字段和直接关系；样本中候选字段值为空；关系中的目标数据有值；Agent 必须保留输入业务约束并执行一次有限关系核实。仅向测试 Oracle 提供正确性标签，不向 Agent 注入模型/字段答案。

该修复建议尚未实施。TDD v0.11、Plan v0.7 和 CC-M3-07 均为 Draft，等待评审及后续明确实施授权。

## 7. 未验证及明确未执行事项

- Thread 4497 的规划结果因 Provider 超时未完成；Provider 可用性为单独的证据限制。
- 本次只验证小样本规划，不验证全量 Collector 关系完整性、Hosted CI 数据文件、XLSX、Verifier、Candidate 生命周期或业务 HVR。
- 没有修改产品代码、正式 Agent 指引、Tool Schema 或冻结 TDD/Plan/CC；没有生成 Excel，没有执行 HVR，没有提交 Git。
- 不据此宣称 HVR-06 或 M3/M4 业务验收完成。

## 8. 源码与设计基线位置

| 证据位置 | 相关事实 |
|---|---|
| office_engine/docs/design/TDD_office_engine_m3_v0.10.md:§21.2、§21.5-§21.6；office_engine/docs/implementation/CC-M3-06_通用多根嵌套JSON数据交付_v0.2.md:§3、§4 | 既有 sources[]/roots[]、Collector/Handoff/Verifier 职责边界和 HVR-06 验收归属；本 TV 未改变这些冻结契约。 |
| office_engine/office_engine_m3/models/llm_thread.py:238-242 | 当前指引说明：用户明确要求已选父记录的相关子记录时，按 describe 的关系及反向字段查询子模型；未明确覆盖候选字段样本为空后继续核实直接相关关系的情形。 |
| office_engine/office_engine_m3/models/llm_thread.py:386-400 | 现有多根计划要求使用 source_nodes[]、source_refs[]，并核对表依赖；本 TV 未触及 Office 调用或该计划。 |
| office_engine/office_engine_m3/models/llm_tool.py:208-273 | 现有表计划包含 source_nodes、列来源及 record_projection / grouped_aggregate / semantic_transform，没有 table-level row_source。 |
| office_engine/office_engine_m3/services/data_handoff.py:76-101 | 现有 Handoff 依表格/来源节点指导 Hosted CI 加身份列；规则尚不能显式引用单表行粒度。 |
| office_engine/office_engine_m3/services/export_verification.py:164-169, 279-328, 689-739 | 当前投影核验入口要求单一 source_node，并按现有身份及直接投影检查；聚合按既有证据语义处理。 |
| office_engine/office_engine_m3/services/export_orchestrator.py:417-448 | Provider 结果未知时返回 indeterminate；已存在不自动重放的结果契约。 |
| office_engine/office_engine_m2/models/office_workbook_version.py:116-146 | M2 已有 Provider response/tool/file、usage、cleanup 和 error_code 字段，可作为不新增模型的持久化候选。 |
| office_engine/office_engine_m3/models/llm_provider.py:33-45, 228-237 | 存在受限 Chat Completions 审计包装及 allowlist 路径；当前需确认并补齐 Responses/Hosted CI 执行段审计。 |
| odoo-llm/llm_openai/services/responses_adapter.py:229-252, 679-701 | Hosted CI 的 Responses 调用及输出引用收集发生在上游 Adapter；本次只读追踪，未修改上游或产品行为。 |

源码位置只说明当前实现边界，不等同于本次 TV 对 Collector、Handoff 或 Verifier 的功能验收。
