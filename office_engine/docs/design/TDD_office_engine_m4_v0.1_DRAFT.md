<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Designing/TDD模板.md
Template version/status: v1.0.0 Frozen; template-sync check: PASS (2026-11-18)
This is a project TDD Draft; it is not frozen and does not authorize implementation.
-->

# Office Engine M4 技术设计说明书 v0.1

| 项目 | 内容 |
|---|---|
| 文档编号 | TDD-OFFICE-ENGINE-M4 |
| 版本 | v0.1 |
| 状态 | **Draft — 待评审；不得作为实施基线** |
| 项目 | `odoo18e_llm` / `office_engine` |
| 编写日期 | 2026-11-18 |
| 技术负责人 | 待项目负责人确认 |
| 设计对象 | Office Agent Standard 的 M4 自主 Agent 能力及本轮 M4 TV 暴露的技术边界 |
| 业务需求基线 | `SRS_office_document_automation_v1.1.0.md` Frozen；M4 范围对齐问题见 §0.3 / TD-M4-001 |
| 技术基线 | M2 TDD v2.1.0 + 已批准修订；M3 TDD v0.4 Frozen with Open Items + 2026-11-16 Implementation Compatibility Addendum |
| 证据基线 | M4 Targeted TV Plan v0.2、Execution Report v0.1、Retest 2026-11-18、RCA-001～008；M4 TV Closure Record 2026-11-18 |

> 本文由用户授权起草。M4 TV 关闭表示证据收集阶段结束，不代表 TV 全部通过。本文保持 Draft，未授权代码、Prompt、Schema 或数据库变更，未创建 CC，未提交 Git。

## 0 文档说明

### 0.1 定位

本文在现有 M2/M3 Office Engine 上，为 Office Agent Standard 中的 M4 自主行为提出技术边界、候选架构和验证契约。STD-01～03 及用户自然语言业务结果验收原则以 [Office Engine 项目认知](../context/cognition/OFFICE_ENGINE_PROJECT_COGNITION.md) 为能力标准输入；冻结 SRS 仍是业务需求唯一权威。工具调用、XLSX 生成或单个成功 HVR 都不单独证明 Agent 已达到整体标准。

M4 的设计目标是：Agent 对自然语言任务完成业务意图理解、模型/字段/关系发现、动态计划、工具协同、结果核验及安全失败恢复；由既有 Odoo / M3 / M2 确定性服务执行权限、数据完整性交付、文件/版本安全和用户确认。不得用本地业务规划器、Excel Writer 或报表计算引擎替代 Agent 与 Hosted Code Interpreter。

### 0.2 权威基线与证据状态

| 输入 | 状态 | 本稿用法 |
|---|---|---|
| Office Agent Standard STD-01～03 | 项目认知输入；不是 SRS/TDD 冻结文档 | 定义 M4 自主能力评价维度和最终业务任务完成标准。 |
| SRS `SRS_office_document_automation_v1.1.0.md` | Frozen | 约束业务范围、数据权限、文件处理和阶段语义；不得被本稿静默改写。 |
| M2 TDD v2.1.0、已批准工具边界修订及 fileless-create as-built amendment | Frozen / approved | 保留既有 `office` / Retriever 边界、Hosted CI 文件流、M2 空白工作簿合法路径和确认行为。 |
| M3 TDD v0.4 + Addendum | Frozen with open items / owner-authorized compatibility addendum | 保留 `odoo_record_retriever`、`office.export_records`、当前用户 ORM、Collector/handoff 完整性、Route B、Candidate 生命周期、Silent Retrieval 与实现兼容范围。 |
| M3 Implementation Plan v0.3、CC-M3-01/02/03 v0.2 及 ATR/HVR/FR | 历史冻结计划和实施证据 | 复用已验证组件能力，不能替代 M4 Agent 自主能力验证。 |
| M4 Targeted TV v0.2、执行报告 v0.1、Retest 2026-11-18 | 本轮 TV 基线 | 每个设计结论仅在相应 TV 实际覆盖范围内成立；失败不被改写。 |
| RCA-001～008 | RCA 汇总及个别记录 | 作为根因状态与假设来源；RCA-004/006/007/008 未验证边界原样保留。 |

### 0.3 M4 范围与 SRS 对齐问题（OPEN）

冻结的 SRS v1.1.0 §2.1、§5.4 将 M4 定义为企业安全字段白名单治理与审计追溯，包含 FR-M4-001、FR-M4-002，并将 OPEN-OFFICE-09/10/15 留给 M4 设计前决策。Office Agent Standard 与本轮 M4 TV 的 M4 目标是 Agent 自主理解、规划、工具协同、执行验证和失败恢复。两者可能共存，但现有冻结材料未证明它们已统一为一个 M4 范围，也没有批准拆分或重新分期。

本 Draft 依用户当前授权，详细讨论 M4 TV 覆盖的 Agent 能力；不会取消、缩减或重定义 SRS 中的企业治理/审计需求。是否将治理与 Agent 能力纳入同一 TDD、如何追溯 FR-M4-001/002 及 OPEN-OFFICE-09/10/15，列为 **TD-M4-001**，在 TDD 冻结前由业务负责人决定。当前只允许 Draft；范围对齐前不得冻结 TDD 或据此创建实施 CC。

### 0.4 设计原则及不回答事项

| 强制边界 | 技术含义 |
|---|---|
| LLM 负责业务理解和动态规划 | Agent 自主选模型、字段、关系、过滤条件、排序及输出规划；可根据发现和结果调整下一步。初始无需知道完整流程，不暴露或要求隐藏思维链。 |
| 确定性执行器不做业务规划 | Retriever / Collector 执行 Agent 给定的通用计划，做 ORM 权限检查、分页、关联收集及客观完整性校验；不得硬编码模型或业务词规则来代替计划。 |
| Office 内容沿用 M2 Route B | LLM + Hosted Code Interpreter 创建/编辑 XLSX、公式和聚合；本地代码不生成或修补业务工作簿内容。 |
| 正确业务结果优先 | E2E 必须核对业务约束、记录身份/值/关系、公式或聚合、文件可读性及最终交付状态；Tool Call 成功或文件存在不构成通过。 |
| 确认与版本门禁不变 | Candidate、Current、Accept、Reject、Finalize、版本 lineage 与 SHA 校验沿用 M2/M3；Accept 前不得推进 Current。 |
| 安全和通用性 | 不 sudo、不绕过 ACL/Record Rules/字段白名单；不针对具体模型、字段、术语、业务规则或模板硬编码。 |

### 0.5 状态措辞

“必须/不得”只对本 Draft 已明确的技术护栏表达设计意图；未获评审冻结前不构成实施授权。`OPEN` 表示决策或证据未关闭；`FAIL` 保留实际 TV 结果；`NOT VERIFIED` 不等于失败或通过。冻结后如有技术偏离，按项目模板走授权及反向 TDD 版本流程。

## 1 技术上下文

### 1.1 现有能力与关键代码锚点

以下为源码定位及 M2/M3 证据所支持的能力边界，不代表 M4 目标已经实现：

| 层 | 现有职责 / 代码锚点 | M4 设计边界 |
|---|---|---|
| Retriever Schema / dispatch | `office_engine/office_engine_m3/models/llm_tool.py`：`get_input_schema()`、`execute()`、`_retriever_discover()`、`_retriever_describe()`；现有操作为 `discover / describe / search`。 | 仍为唯一公开记录检索工具；M4 关注 Agent 是否正确理解并调用，不新增 Registry Tool。 |
| Thread 指令与路由 | `office_engine/office_engine_m3/models/llm_thread.py`：Discovery/Describe 指令、M2/M3 意图路由、静默消息分类。 | 当前指令包含短语 Discovery 和 `export_records` 引导，但 B01/B03/C02/A02 的失败说明仅靠已有提示不构成能力保证。根因未证实前不预选 Prompt 修正或硬拦截。 |
| Office action | `office_engine/office_engine_m3/models/office_action.py`：既有 `office` action 扩展 `export_records`。 | 普通空白工作簿继续支持 M2 `create`；Odoo 数据导出由 M3 `export_records` 进入 Candidate。 |
| 收集、交接和 Candidate | `office_engine/office_engine_m3/services/dataset_collector.py`、`export_orchestrator.py`。 | 复用 Collector 自动分页、关系收集、handoff、fail-closed、Route B 输出验证和现有 Candidate 生命周期；不以 LLM 上下文拼接分页数据。 |
| M2 内容生成/版本服务 | `office_engine/office_engine_m2/services/edit_orchestrator.py`、`workbook_version_service.py` 及 Route B Provider Adapter。 | 保持 LLM + Hosted CI；版本/SHA/附件与用户确认继续由既有服务控制。 |
| Provider 请求审计 | 下游 `llm_provider.py` 的 SDK 请求提交边界；复测审计证据在 `docs/verification/M4_TV/evidence/retest_20261118/`。 | A01 证明本地 SDK 提交负载和响应可关联，不证明 Provider 服务端独立收件日志。生产采集范围、脱敏和保留需经安全/隐私决策。 |

### 1.2 标准与现有 TV 结论的工程含义

TV 最终结果为 PASS 10、FAIL 7、BLOCKED 0（BLOCKED 代表四项曾阻塞事项已取得可判定结果；不代表全矩阵覆盖）。PASS 的上限和失败情况见 [M4 TV 关闭记录](../verification/M4_TV/M4_TV_Closure_Record_20261118.md)。必须保留的关键边界：

- 可复用：旧工具调用兼容、发现后 describe 的有限成功样例、M2 空白创建/M3 记录导出路由对照、3 条 E01 成功业务链及最终 HVR、E03 连续编辑、E04 新版本保留、E05 动态计划样例。
- 已证实缺口：发现表达稳定性/模型选择、业务条件与查询计划完整性、E02 公式/聚合未形成候选、只读查询恢复失败，以及 handoff 错误最终消息未进入 Odoo UI。
- 证据有限：A01 只证明 SDK 边界；E06 只证明一次受控身份差异经验证器检测后 Agent 正确停止；E01 的测试身份为 Administrator。不能据此声称 Provider 服务端审计、普遍自检或普通低权限用户能力已充分验证。
- 未验证根因：RCA-004/006/007/008 的原始结论保留；D02 handoff 消息丢失原因 UNKNOWN。不得将多个症状合并成一个已确认根因。

## 2 目标架构与职责

### 2.1 逻辑链路

```mermaid
flowchart LR
  U[用户自然语言任务] --> A[LLM Agent：理解、澄清、动态计划]
  A --> R[唯一 Retriever：discover / describe / search]
  R --> O[当前用户 ORM：ACL / Record Rules / 字段准入]
  O --> C[Collector：确定性分页、关系批量收集、完整性回执]
  C --> X[Office export_records]
  X --> H[现有 M2 Route B / Hosted Code Interpreter]
  H --> V[客观文件与任务适配核验]
  V --> K[Candidate：Current 不变]
  K -->|用户明确 Accept| F[Finalize：新 Current 和下载附件]
  R -.成功内部检索静默、保留审计.-> M[Discuss / Bus / SSE]
  X -.必要错误、澄清、候选及确认可见.-> M
  F --> U
```

### 2.2 组件责任

| 组件 | 必须负责 | 明确不得负责 |
|---|---|---|
| Agent / LLM | 意图理解；选择 Registry 候选；`describe` 字段/关系；构造查询计划；保留所有用户约束；根据结果动态修订；规划输出；阅读验证回执并作正确后续决策。 | 访问数据库、伪造数据、静默放宽条件、绕过权限、把工具成功等同业务完成、输出隐藏思维链。 |
| `odoo_record_retriever` | `discover/describe` 提供通用 Registry 元数据；`search` 通过当前用户 ORM 读业务记录并报告结构化成功/错误。 | 增加独立 Registry/Batch Tool；给 Agent 授予业务数据权限；替 Agent 决定业务含义。 |
| Collector / handoff | 执行已确定计划；分页、稳定排序、批量关系取数、计数/身份/关联核对、资源上限与错误关闭；把完整数据交给 Route B。 | 按业务词推断模型/字段；在上下文依赖 LLM 记忆中交付全量数据；编写 Excel、公式或本地报表。 |
| Hosted CI / M2 Route B | 根据自然语言任务与完整数据生成/编辑工作簿、公式和复杂聚合；返回实际 XLSX。 | 改写 Odoo 业务记录或绕过 Candidate/版本服务。 |
| Objective verifier | 检查文件格式/可读性、计划字段/身份/关系/数量、数据集与 handoff 及输出覆盖、SHA/版本状态；依据任务类型判定可客观证明的完整性。 | 在本地生成 Excel 内容；实现复杂报表/语义计算；把无法证明的公式结果标作已验证。 |
| Odoo 生命周期/UI | 权限、附件授权、Candidate/Current、Accept/Reject/Finalize、最终下载及用户可见必要消息。 | 在失败时静默成功；在用户确认前推进 Current。 |

### 2.3 M2/M3 行为保留

1. 唯一公开工具仍为 `odoo_record_retriever` 与 `office`。不新增公开 Discovery、批量读取、报表或导出工具。
2. 空白 XLSX 创建继续走现有 M2 `create` fileless 合法场景；从 Odoo 取数导出继续用 M3 `export_records`。D01 通过是兼容证据，不授权新增 server-side 误路由拦截。
3. 新建导出可以使用 M3 已验证的空白 XLSX carrier 适配 Route B；它只是技术输入载体，不参与业务内容生成。现有 Current 编辑继续绑定输入 SHA。
4. Collector/handoff/输出验证失败时不形成可接受的完整 Candidate；Candidate 未 Accept 不改变 Current；Reject 不推进版本；Finalize 交付同一已接受 SHA。
5. 不删除 Tool Call、mail.message、Provider 执行记录或诊断信息以达成静默；用户可见性只过滤内部成功 Retriever 消息。最终结果、澄清、失败、Office 候选和确认链条正常可见。

## 3 模型与数据持久化

### 3.1 初稿决策

M4 Agent 能力不需要新增业务数据模型。首选在已有 Thread、Retriever、Office Tool、M2/M3 版本和审计设施上完成通用扩展。是否为企业治理 SRS 要求新增策略/审计模型，取决于 §0.3 范围对齐及 OPEN-OFFICE-09/10/15；本 Draft 不在没有评审的情况下定义字段或角色。

### 3.2 运行期状态

| 数据 | 所属边界 | 生命周期 / 限制 |
|---|---|---|
| 用户任务与 Agent 消息 | Odoo Thread / `mail.message` | 原有 Thread；静默成功检索仍在内部上下文/持久审计中。 |
| Tool schemas / Tool calls / results | Provider Adapter 与 Odoo Tool 消息 | 按请求/Thread/Tool Call ID 关联；不得记录凭据。 |
| 查询计划与 Collector receipt | 单次 `export_records` 执行及现有版本 receipt | 只持久化现有设计所需的摘要、计数、digest、权限范围/时间信息；不另存全量业务数据。 |
| Candidate / Current / 附件 SHA | M2/M3 版本服务 | 按既有生命周期保持可追溯；M4 不建第二套版本系统。 |

## 4 Tool / Provider 契约

### 4.1 唯一 Retriever 协议

沿用当前 Retriever Schema：`operation = discover | describe | search`，并兼容没有 operation 的历史 search 调用。当前 `search(query=...)` 被 Schema 接受但查询执行不使用该参数，已由 C01 确认；Draft 提议对 operation 不适用的参数作显式结构化拒绝，避免静默忽略。该提议不得破坏 `operation` 缺省旧调用；具体 JSON Schema / Provider / Tool Execute / ORM 三层兼容测试需在 CC 验收中完成。

`discover`/`describe` 的元数据可按已批准 M3 决策读取 Registry 定义，不检查业务记录 ACL/Record Rules，也不带出业务记录值；`search` 严格使用当前用户 ORM 权限，不 `sudo()`。字段值在提交给 Agent/Hosted CI 前仍受冻结 SRS 与 M2 白名单以及当前用户字段权限约束。模型发现成功不授予记录访问权限。

### 4.2 Office Tool 路由契约

| 用户意图 | 预期动作 | 生命周期 |
|---|---|---|
| 创建一个普通空白工作簿 | 现有 M2 `office(action="create")` | 沿用合法 fileless M2 路径。 |
| 从 Odoo 记录新建或导出工作簿 | 现有 M3 `office(action="export_records")` | Retriever → Collector/handoff → Route B → Candidate → 用户决策。 |
| 编辑当前工作簿 | 现有 M2/M3 编辑路径 | 绑定 Accepted Current 附件和 SHA；输出为 Candidate。 |

D01 现有 Agent 选择 3/3 正确，但 M4 回归须保留两类控制输入。任何路由防护方案（Prompt、Schema 或服务端验证）需要新的对照证据，不在本 Draft 中先选一种。

### 4.3 Query Plan 约束

Agent 按用户目标决定 `model/domain/fields/order/collections/output intent`。计划必须覆盖每条明确业务条件；发现字段/关系信息不足时先 `describe`，仍存在会改变结果的业务歧义时澄清。只读元数据或查询可用于消除技术歧义，不应被禁止；不得在不同业务解释影响结果时擅自选义。执行器只验证 Schema、关系合法性、用户权限及资源限制，不猜测用户意图或补加业务条件。

Draft 不改变 M3 对自动分页、稳定排序、`in/not in`、结构化错误、全量 handoff 和完整性核对的设计。具体 Provider Schema 上的数组兼容和 `search(query)` 输入拒绝结果按实施验收证据确认；不得把本地 schema 单测冒充真实 Provider 证据。

## 5 核心行为

### 5.1 自主发现、理解与动态规划

1. Agent 从用户业务语言生成可复核的候选搜索表达，调用 Registry Discovery。
2. 空结果或候选不足时可有界调整表达、`describe` 已发现候选或继续只读检索；不把模型名、字段答案预先写入 Agent 测试输入。
3. `describe` 之后选择字段/关系，并建立覆盖用户条件的查询计划。
4. 执行期间可根据新信息动态调整；验收比较实际阶段行动是否符合当时证据，不要求首个 Tool Call 前形成完整静态计划，也不采集隐藏思维链。
5. 业务歧义只有在不同解释影响最终数据/结果且只读证据不能消解时才要求用户澄清。不得用技术细节问题转嫁 Agent 工作。

现有字面 discover 在中英、短长词上有失败证据。候选方向包括增强通用 Registry 候选召回/语义排序，或可配置 Business Object Mapping（名称/别名到模型映射）；本稿不预选其一，也不允许模型特例硬编码。SPK-M4-DISCOVERY-01 是 TDD 冻结前的最小方案比较项。

### 5.2 查询条件、数据范围与完整性

- 查询计划与用户要求建立独立条件追溯表：每条条件应对应到字段/关系 Domain 或明确澄清；不允许静默漏条件或扩大范围。
- Collector 对已批准计划自动分页并批量读取关系；按现有 M3 receipt 核对 source count/identity、relation pairs、handoff digest 和 task profile 对应的输出覆盖。
- “全部记录”以调用者权限下查询时点的可见集合为源集；ACL、Record Rules、白名单和字段权限保持有效。零结果与查询失败分开。
- 数据完整性与数据新鲜度分开；不默认 Accept 前重查全部数据。记录采集窗口/读视图和 receipt 所定义的 freshness 范围；发生分页失败、超限、传递损坏或输出核验失败时，不得作为完整结果交付。
- 对聚合任务，确定性层只核实输入数据/传递/文件与已选择验证契约；复杂聚合由 Hosted CI 生成，不开发本地计算引擎。如何验证公式计算结果、缓存值与动态公式是 OPEN TD-M4-004，须先做可行性 Spike 才能冻结该部分设计。

### 5.3 Excel 输出与任务适配的结果验证

验证分三类，不以“文件能打开”代替业务正确：

| 类型 | 客观验证边界 | 暂不宣称 |
|---|---|---|
| 记录投影 / 明细导出 | 输出身份唯一、行数与源集一致、字段值与授权源匹配、关系父子对齐、计划列非空值正确、文件结构/可读性/附件 SHA 一致。额外空白辅助列按 M3 Addendum 规则处理。 | 不要求不影响内容的列布局精确相同；不放宽缺行、重复、错值/错关系检查。 |
| 公式 / 分组聚合 | Agent/Hosted CI 按任务生成公式或计算；需有预先确定的、适用于该任务的独立验证方法和可观察结果。 | 现有 E02 三次均失败，不能声称公式重算或统计正确。不能由工具文本或未计算公式本身证明结果。 |
| 语义转换 / 总结 | 说明使用的数据范围、执行状态及平台可证明范围；需要适当独立 Oracle 或人工业务确认。 | 不把模型自评视为独立验证，不夸大 `PARTIALLY_VERIFIED`。 |

最终 Agent 答复应将任务要求逐项对应到验证收据及未验证部分。若有任何要求未完成、来源不确定或实际输出与请求冲突，报告失败/需要澄清，不得宣称全部完成。

### 5.4 Candidate 生命周期

复用 M2/M3 单一版本链：

`Query Plan → Complete Collection/Handoff → Route B XLSX → Objective Verification → Candidate → User Accept/Reject → Finalize or Keep Current`

Candidate 创建前，Collector 和文件必须通过适用的硬性完整性检查。Accept 前 Current 不变；Reject 不推进 Current；Accept 后仅现有版本服务可推进 Current；Finalize 交付对应已接受附件和相同 SHA。Agent 无法用自然语言答复、工具调用成功、测试 Oracle 或直接状态写入替代用户确认。M4 自动化可由受控测试用户通过实际 Odoo UI 走真实状态流程；最终 HVR 由真实用户审阅并决定。

## 6 Silent Retrieval 与用户可见性

### 6.1 可见性规则

| 消息/事件 | Discuss/UI | SSE / Bus | 内部上下文与审计 |
|---|---|---|---|
| 成功的内部 discover/describe/search Tool Call/Execute | 默认不显示为独立冗余业务答复 | 不得在后续“静默”分类前抢先广播；按已验证 M3 过滤边界执行 | 保留原始 mail.message、参数、结果、Tool Call ID、状态和诊断。 |
| 包含非 Retriever Tool Call 的混合 assistant 消息 | 不得按“含 Retriever”整体隐藏；保留非 Retriever 行为与必要文本。 | 按消息/调用分类过滤，不对整条 assistant 批量丢弃。 | 保留全部。 |
| 最终业务答复、澄清、权限拒绝、查询/Collector/handoff/Office 错误 | 必须显示且与实际状态一致。 | 失败及重要状态变化要可靠传达到 Odoo UI，并能在刷新/重开后读取。 | 保留。 |
| Candidate/Accept/Reject/Finalize | 按 M2/M3 现有交互显示；确认与结果不可静默化。 | 保留交互状态及回执。 | 保留完整版本/附件审计。 |

### 6.2 当前失败与技术边界

Retest 的 D02 Collector 中断能准确显示失败；handoff 中断时 Provider 生成了准确最终说明，但 Odoo Thread/UI 持久消息链没有显示它。直接原因 UNKNOWN。TDD 要求下游实施在真实消息生命周期中找到丢失边界，并证明错误/最终答复不会被静默规则丢弃；不得先验归因为上游 generator 或 Silent Retrieval。对该特定失败路径增加持久化后刷新/重开的回归测试。需要适用的消息时序 Spike（SPK-M4-MESSAGE-01）作为冻结前门禁。

原 M3 对 GPT-5 非流式路径已验证范围保持；流式路径续接不在本轮要求修复。流式验证只证明不泄露静默检索、也不吞掉可见错误/完成答复；若缺少有效 generator 续接能力，标记该路径限制，不在本 TDD 假报通过。Bus / SSE 验收只覆盖本项目本轮实际运行路径及冻结 M3 的可见性要求。

## 7 状态、并发与重试

### 7.1 业务版本状态

M4 不新增 Candidate 状态或 Current 别名。版本与附件状态映射以 M2 TDD / M3 TDD v0.4 和 2026-11-16 Addendum 为 SSOT；本稿只给出行为不变量：执行失败不产生完整 Candidate；状态不确定时不重复副作用；Accept/Finalize 只能走既有服务。

### 7.2 按操作副作用的恢复策略

| 操作类别 | 允许策略 | 禁止策略 |
|---|---|---|
| Registry discover/describe | 有界调整表达或重试；使用已知信息继续；如业务意义仍影响结果则澄清。 | 无限重复、把猜测当 Registry 结果、扩张到无关模型/数据。 |
| Retriever 只读搜索 | 基于原业务意图纠正 Domain/字段并有界重查；区分合法零结果、非法查询和权限拒绝。 | 静默放宽过滤条件、绕过 ACL/Record Rules、把错误报成零结果。 |
| Office 写操作且确定失败 | 根据错误和状态安全修正/有界重试，先核对 Candidate、附件、版本及幂等标识。 | 仅凭异常文本断定没有副作用，重复创建/覆盖。 |
| Office 写操作执行状态未知 | 先查询 request/call、Session、附件、Candidate/Current、版本和幂等状态，再决定等待、恢复或向用户说明。 | 未确认前盲目重发。 |
| 任一操作权限拒绝 | 保留身份及权限，准确说明所需业务权限并停止。 | 切换身份、sudo、改变路径来绕权。 |

当前 E07 对非法只读查询恢复有失败样本；M4 必须验证只读纠正能力，同时保留有副作用操作的 M2 安全边界。用户约束不可为提高“成功率”而静默改变。

## 8 安全与权限

1. Registry `discover/describe` 仅返回通用模型/字段元数据（技术名、说明、类型、Selection、关联）；不读业务值、不授予访问权、不按业务 ACL/Record Rules 限制元数据发现。此边界沿用负责人已确定的 M3 决策。
2. Retriever `search` 与 Collector 按当前用户 ORM 上下文执行，遵守 ACL、Record Rules、字段访问与公司上下文；禁止 `sudo()`、直连 SQL 和直接 Odoo RPC 读取业务数据。
3. 冻结 SRS 的安全字段白名单与当前用户权限同时适用：Registry 字段结构可见不表示字段值可读取或发送给 Provider。M4 企业白名单治理本身受 §0.3 待决范围约束。
4. 工具参数、用户文本、附件内容和 Hosted CI 文件皆不可信。只允许 Schema 规定的通用查询及文件动作；不执行 Agent 生成代码访问 Odoo 数据库。
5. Provider 请求审计不得含 API Key/Authorization。请求中可能含业务数据；生产保留范围、脱敏、访问角色、保留期限须与 SRS OPEN-OFFICE-15 的决策对齐。测试审计文件仅属开发验证证据。
6. 附件下载及历史版本仍按现有 Odoo Thread、附件、版本授权重新校验；不以可见 ID 作为授权。

## 9 错误与用户答复

| 结果 | Agent 行为 | 交付状态 |
|---|---|---|
| Registry 无候选 | 有界更换用户表达中的短语/describe 已知候选；仍无可验证对象则说明未找到并向用户询问业务含义。 | 不查询猜测对象，不生成声称完整的 Candidate。 |
| 查询参数/Domain 无效 | 读取结构化错误，按原条件纠正后可有界重试；无法纠正时说明具体业务条件未完成。 | 不把异常映射成 0 条。 |
| 合法零结果 | 明确报告没有匹配数据，确认是否需用户调整业务范围。 | 不生成“完整数据导出”空文件，除非用户任务本身要求空白模板。 |
| ACL / Record Rule 拒绝 | 准确报告当前权限无法读取；必要时让有权用户处理。 | 不切换身份或继续扩展数据。 |
| Collector/handoff/输出完整性失败 | 报告失败阶段和可确认状态，保留诊断；不展示内部成功信息替代结果。 | 不产出可接受的完整 Candidate；Current 不变。 |
| 聚合/语义核验不足 | 明示平台验证等级与尚未证实的内容；不能只凭 Agent 自评。 | 可审阅候选是否继续由适用的现有人工门禁决定；不可标“完全验证”。 |
| 写操作结果未知 | 先检查状态，无法判定则说明待确认并停止重发。 | 不重复副作用，不推进 Current。 |

结构化错误码的具体 SSOT 沿用 M3 Retriever / Office 契约；本 Draft 未发明新的错误码。实现不得把 `MODEL_NOT_FOUND`、非法 Domain、权限拒绝与零结果互相折叠。

## 10 UI 与用户验收

- 正常自然语言任务不要求用户输入模型名、技术字段名、Domain、工具名、Excel 坐标或 Hosted CI 参数。
- Agent 可以请求业务澄清，但问题须聚焦会改变结果的业务含义；技术歧义可先用只读 Registry / 搜索处理。
- 用户能够看到完成、失败、澄清和待确认状态。最终 Candidate 清楚关联来源任务；用户在 UI 中明确 Accept/Reject 后才触发生命周期转移。
- 最终 E2E PASS 的充分条件是：用户业务目标实际完成，所有明确条件、身份/值/关系、必要公式/聚合、文件可读性、版本与交付状态均正确且有证据。仅有 Tool Call、Collector 收齐、XLSX 文件或 HVR 感觉良好都不充分。
- 真正的最终 HVR 由真实用户在 Odoo UI 审查并确认下载体验；用户的确认语义与执行账号须分开记录。自动化测试可用受控测试用户经 UI 执行，不得通过直接 ORM 状态写入模拟 Accept。

## 11 可观测性与审计

### 11.1 关联键

可验证链应至少能关联 `database/environment`, `thread_id`, `mail.message_id`, `provider request/response ID`（若有）、Provider Tool Call ID、Tool Execute message、Office operation/version ID、Candidate/Current ID、attachment ID 与 SHA。缺失 Provider server-side ID 时记录为不可得，不造关联。

### 11.2 记录边界

审计链区分：UI 工具选择、Thread `tool_ids`、实际 SDK 请求 Schema、Provider 返回 Tool Call、Odoo Tool Execute、Assistant 最终答复、Candidate/Accept/Finalize、最终附件。它们互不替代。生产原始请求体留存需完成 SRS 审计/隐私要求的审批；默认应优先结构化 schema hash、操作名、调用 ID、必要脱敏参数/结果和状态。

## 12 验收设计

所有测试方案须隐藏 Oracle 的模型名、字段、Domain、ID 集、正确结果和值。Agent 只收到业务用户原始表达、必要业务澄清和真实工具回执。测试程序不得替 Agent 填计划或替 Agent 判读 verifier 回执。

| ID / 范围 | 验收证据 | 通过要件 / 边界 |
|---|---|---|
| M4-TEST-01 工具暴露 | UI Provider/model/tool selection、Thread `tool_ids`、SDK 请求 Schema、Provider response、Tool Call 与 Execute 对照。 | 区分未绑定、未传递、已传递但 Agent 未调用；只能声称 SDK 提交边界，除非有供应商独立证据。 |
| M4-TEST-02 发现与歧义 | 多语言短词/长句/同义表达、多模型候选；动态澄清链。 | 不提供技术答案，按候选方案对照；不能将失败消失或手工提示算 Agent 自主发现。 |
| M4-TEST-03 条件与分页 | 每个自然语言约束→计划→Domain 对照；Oracle 可见 ID/关系/值；分页终止和输出对照。 | 所有条件正确且全量/去重/关联完整；区分 Agent 计划错与执行器执行错。 |
| M4-TEST-04 路由及失败可见性 | 空白 `create` vs 数据 `export_records`；0 结果、Collector、handoff、输出校验失败；刷新后 UI 可见消息。 | 不破坏 M2 合法 create；失败 fail-closed、Current 不变且报告可见。 |
| M4-TEST-05 端到端业务结果 | 至少覆盖任务意图、模型发现、关联、多页、业务输出、文件/SHA、Candidate；错误路径标 NOT REACHED，另用有效输入独立验证下游。 | 业务任务正确完成才 PASS；按既定方案由受控 UI 用户自动验证生命周期，最终代表场景由真实用户 HVR。 |
| M4-TEST-06 动态计划 | 多步骤任务的时序行为、结果利用、约束覆盖；不记录隐藏推理。 | 每一阶段行动与当时已知证据一致，能基于结果改变下一步；最终正确覆盖用户约束。 |
| M4-TEST-07 自检与完成声明 | verifier 回执、Agent 可见输入、最终声明、Candidate/Current 状态；检测器和 Agent 判定分开。 | 独立断言“验证器检测差异”“Agent 理解差异”“Agent 决策正确”三环；测试 Oracle 不注入 Agent。 |
| M4-TEST-08 失败恢复 | discovery/search 只读错误、0 结果、ACL 拒绝、Office 明确失败及结果未知。 | 只读操作允许有限纠正重查；权限不绕过；未知写状态先查后决策；无重复副作用。 |
| M4-TEST-09 M2/M3 回归 | 原 Candidate/Current、accept/reject/finalize、SHA、silent retrieval、Route B、M2 blank create 与 legacy retriever。 | 维持已冻结契约；针对性 12 M2/42 M3 等既有证据按变更影响选回归，不把历史 PASS 延展到未测试代码。 |
| M4-TEST-10 SRS 治理范围 | FR-M4-001/002 与 OPEN-OFFICE-09/10/15 追溯。 | **待范围/设计决策关闭后补充**；此版没有覆盖其完整架构验收，不能据此宣布 SRS M4 通过。 |

真实 Provider E2E 使用已批准的 GPT-5.6 Luna / `gpt-5.6-luna` 与两个既有工具；实际测试环境、数据、身份和 Oracle 隔离要求应在实施授权前确认。不得修改冻结 M4 TV 原始结果或为通过而修改 Prompt。

## 13 失败注入与环境

只在开发测试环境使用合成数据与窄范围隔离注入。故障注入必须能准确证明 Agent 实际收到错误；Oracle 正确答案对 Agent 隐藏。错误注入不得改变正常产品路径、持久业务记录或普通用户可用功能；每轮结束撤销开关并复核 Current/附件状态。没有安全 seam 时标为 BLOCKED / NOT RUN，先评审最小 Spike，不新增不必要通用框架。

2026-11-18 Retest 的测试 hooks 位于未提交的本地变更中，属于复测所用隔离设施，不等同于生产产品能力。后续实施不得未经授权将其当作长期产品功能启用；报告基线和当前工作树须在 CC 开始前重新核对。

## 14 技术风险与 OPEN 决策

| ID | 类型 | 事项与证据 | 关闭条件 / 阶段 |
|---|---|---|---|
| TD-M4-001 | 范围门禁 | 冻结 SRS M4 是白名单治理/审计；当前 TV/Standard 是自主 Agent。 | 业务负责人决定一份 TDD 的完整覆盖/追溯或拆分方案；在决定前不得冻结/实施。 |
| TD-M4-002 | 前置 Spike | discover 字面匹配及 Agent 跨表达发现失败；候选是通用 Registry 召回/语义发现与可配置业务对象映射。 | 设计最小盲测、比较准确率/召回、误候选/歧义、配置维护及跨模型通用性；不硬编码样例。冻名前须定选型依据。 |
| TD-M4-003 | 前置 Spike | D02 handoff 出错后 Provider 答复未进入 UI；丢失具体位置 UNKNOWN。 | 沿真实 mail.message/SSE/Bus/Discuss 路径追踪，证明失败信息持久化和刷新可见；确认下游最小修复边界。 |
| TD-M4-004 | 前置 Spike | E02 的 3 个真实 Provider 候选均被投影完整性校验拒绝，未验证公式值正确性。 | 对公式/分组聚合的生成和独立验证做最小可行性比较；坚持 Hosted CI 生成、禁止本地报表计算引擎。必要时澄清可支持任务/验证边界，但不得降低冻结业务验收。 |
| TD-M4-005 | 设计/验收要求 | C01 发现 `search(query=...)` 静默忽略，C02 有业务条件遗漏。 | operation-specific 输入校验契约明确拒绝不适用参数；真实 Provider Schema、Tool Execute、ORM 与旧调用兼容全层测试。 |
| TD-M4-006 | 验收要求 | A02 不稳定，E07 的只读查询修正失败；根因不完全确定。 | 采用隐藏 Oracle 的等价任务与各类只读错误复测；比较 Agent 输出计划和执行层结果，失败不做平均掩盖。 |
| TD-M4-007 | 验收要求 | E06 仅一个身份差异分支通过。 | 增加多种已知差异回归并分别核对检测器、Agent 理解、Agent 决策；不将测试正确答案暴露给 Agent。 |
| TD-M4-008 | SRS 门禁 | OPEN-OFFICE-09/10/15 涉及权限角色、白名单管理/版本及审计保留/访问审批。 | 与 TD-M4-001 一并决定并按 SRS 追溯；不能以 Standard TV 替代。 |

## 15 风险登记

| 风险 | 影响 | 控制 |
|---|---|---|
| 只用 Prompt 引导可能无法稳定发现业务对象 | B01/A02/B03 样例失败 | 不预选 Prompt；先比较通用 Registry 检索与业务对象配置候选。 |
| 结构化 Schema 不足以表达任务含义，或 Agent 遗漏过滤项 | C02 业务结果错误/漏项 | 显式追溯用户条件到查询计划；用 ORM Oracle 独立核对；接口契约失败与 Agent 计划失败分层。 |
| Provider 输出公式/聚合与 M3 identity 投影契约不一致 | E02 无可审核 Candidate | 先完成公式生成/验证 Spike；不放宽缺失/重复/错数据验证，不造本地 Excel 引擎。 |
| Silent Retrieval 的错误恢复消息未持久化 | 用户无法得知任务失败，可能误认为成功 | 修复前置门禁指向实际消息生命周期；UI refresh/reopen 用例必须通过。 |
| 将单次 HVR 或 Administrator 成功推广为通用业务能力 | 对低权限用户或其他模型过度承诺 | 按身份/模型/业务结果记录覆盖范围；最终 STD-03 需要代表性真实用户场景。 |
| Provider 请求观察含敏感业务数据 | 隐私/凭证泄漏 | 无凭证记录；最小字段、脱敏、访问与保留策略需和 SRS OPEN-OFFICE-15 对齐。 |

## 16 实施 Guardrails（拟议，不冻结）

- **M4-T-001** 维持唯一 Retriever 与 Office Tool；不得增加公开 Registry 或批量读取 Tool。
- **M4-T-002** Agent 负责模型/字段/关系/查询/输出意图规划；执行器不做本地业务语义推断。
- **M4-T-003** 所有业务读取遵守当前用户 ORM ACL、Record Rules、字段权限及冻结 SRS 白名单；禁止 `sudo()`、SQL/RPC 绕过。
- **M4-T-004** 保留 M2 Route B 与 Hosted CI 作为 Excel/公式/聚合内容生成路径；不创建本地 writer/报表计算引擎。
- **M4-T-005** 失败、部分收集、未知写状态不能被声明为成功；Candidate、Current 和 SHA 按 M2/M3 既有门禁变更。
- **M4-T-006** 静默成功 Retriever 不可提前经 Bus/SSE 暴露，也不可删掉审计；最终答复、澄清、失败和用户确认必须可见。
- **M4-T-007** 最终任务 PASS 以业务正确结果为准，不以工具或 XLSX 存在为准。
- **M4-T-008** 不针对某一模型、字段、模板、测试词或坐标硬编码；候选映射必须可配置且受审计/权限控制（若经范围裁决纳入）。

## 17 追溯矩阵

| 来源 | 本稿对应设计 | TV 证据 / 待补 |
|---|---|---|
| STD-01 可靠数据发现与交付 | §2、§4、§5.2–5.3、§8 | B01/B02/C01/C02/D02/E01/E02；B01/C02/D02/E02 保留失败。 |
| STD-02 意图、计划、协同、自检、恢复 | §4–9、§12 | A01/A02/B03/E05/E06/E07；A01 限定 SDK，A02/E07 FAIL，E06 仅单差异分支。 |
| STD-03 普通业务用户自然语言到正确结果 | §5、§10、§12 | E01-AUTO/HVR 代表性通过；身份覆盖有限，需最终真实用户场景验收。 |
| Frozen SRS FR-M4-001/002 | §0.3、§8、§12 M4-TEST-10、TD-M4-008 | 尚无企业治理/审计完整技术设计和 TV 映射，必须解决范围和开放项。 |
| M2/M3 Candidate 与版本语义 | §2.3、§5.4、§7、§12 | D01/E01/E03/E04 通过范围；需变更影响导出的定向回归。 |
| M3 Silent Retrieval 与错误可见性 | §6、§9、§12 M4-TEST-04 | D02 handoff 错误答复未显示；原因 UNKNOWN，前置 Spike。 |
| M3 数据交接完整性 | §2、§5.2–5.3、§13 | E01/E04 有通过证据；E02 失败；继续沿用 M3 ATR / Addendum，不重复将 Collector 组件问题归给 Agent。 |

## 18 待评审问题与冻结前条件

1. TD-M4-001：M4 Autonomous Agent Standard 与冻结 SRS M4 企业治理/审计的范围与追溯关系。
2. TD-M4-002：通用 Registry Discovery 候选方案最小比较结果。
3. TD-M4-003：handoff 错误答复丢失的消息生命周期定位与下游可行修复边界。
4. TD-M4-004：Hosted CI 公式/聚合结果生成和独立验证的最小 Spike；明确不引入本地 Excel 计算器。
5. TD-M4-005：查询参数契约的精确 operation-specific Schema 和旧接口兼容定义。
6. TD-M4-008：SRS 安全白名单与审计开放项的技术设计范围及审计数据策略。
7. 冻结 TDD 前明确技术环境版本/测试身份/数据 Oracle 规则；实施 Plan 前再基于冻结设计确认 CC 分区、实际资源和验收环境。

这些问题阻断 TDD 冻结或相关设计，不阻断本 Draft 起草。任何后续实现仍需 TDD 正式评审/冻结、适用的 Implementation Plan 门禁和单独实施授权。

## 附录 A 术语

| 术语 | 含义 |
|---|---|
| Agent 自主能力 | 在不提供技术答案的情况下，依据自然语言目标自行规划、执行、验证和恢复的可观察行为。 |
| Oracle | 测试人员基于 Odoo ORM 和独立文件核对得到的正确性基准；必须对受测 Agent 隐藏。 |
| SDK 提交边界 | 应用向 Provider SDK 提交请求并收到 Provider 响应的观察点，不等同 Provider 内部服务端日志。 |
| Dynamic planning | Agent 可在获取工具结果后修订后续动作，不要求预生成完整静态计划。 |

## 附录 B 技术决策登记

| 编号 | 决策 | 状态 |
|---|---|---|
| TD-M4-001 | SRS M4 企业治理与 Office Agent Standard 自主能力的范围关系 | OPEN — 业务负责人裁决。 |
| TD-M4-002 | Registry Discovery 的通用候选方案 | OPEN — 最小 Spike 后选型。 |
| TD-M4-003 | D02 handoff 失败最终答复在 Odoo UI 丢失的修复边界 | OPEN — 最小消息链路 Spike。 |
| TD-M4-004 | Hosted CI 公式/聚合结果独立验证方案 | OPEN — 最小可行性 Spike。 |
| TD-M4-005 | Operation-specific 参数拒绝与旧 Retriever Schema 兼容 | PROPOSED — 需接口评审及实际 Provider/ORM 兼容证据。 |
| TD-M4-006 | Agent 查询条件映射、只读错误恢复的通用规划/反馈契约 | PROPOSED — 不预设 Prompt 或服务端拦截。 |
| TD-M4-007 | 自检三环（验证器检测、Agent 理解、Agent 决策） | PROPOSED — 按测试验收拆分。 |
| TD-M4-008 | SRS 白名单/审计 OPEN-OFFICE-09/10/15 设计 | OPEN — 先与 TD-M4-001 对齐。 |

## 附录 C 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-18 | Draft | 用户批准关闭 M4 TV 证据阶段并授权起草；引用真实 TV/RCA 与 M2/M3 冻结基线；保留失败、未知项和 SRS 范围冲突。 |
