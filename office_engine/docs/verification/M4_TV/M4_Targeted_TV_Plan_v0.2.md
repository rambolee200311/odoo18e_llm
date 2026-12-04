# Office Engine M4 针对性技术验证计划 v0.2

**状态：** Frozen — 用户批准冻结

**日期：** 2026-11-17

**冻结批准：** 2026-11-17，用户批准

**范围：** M4 前置 TV、Office Agent Standard 覆盖及 RCA-001～008 的后续针对性验证设计

**执行状态：** 本文仅定义计划；本轮未执行 TV、未修改代码或 Prompt、未启动 M4 TDD。

## 1. 目标与边界

本计划根据 M4 前置 TV（TV-01～20 均为 FAIL）及已完成的 RCA 汇总，定义后续五组针对性 TV：工具暴露与调用、通用模型发现、查询条件完整性、Office 路由与交付、完整业务链及能力隔离。

计划目标是获得可复核证据，区分现有系统行为、工具契约问题、Agent 规划问题、Office 交付问题及未触达能力，并比较可能的技术方向。计划本身不选择 M4 架构，不修改既有 M2/M3 冻结设计，也不代表任何 TV 已通过。

本轮按以下边界执行计划编制：

- 允许未来在现有开发库 `odoo18e_llm` 和真实 Provider 上执行验证；不创建数据库，不访问生产环境。
- Oracle 可通过 ORM 独立核对模型、字段、记录身份、关系、数据数量和文件内容；所有 Oracle 结果对受测 Agent 保持隐藏，不把技术模型名、字段名、Domain、工具参数或正确答案注入提示词。
- 优先使用可重复的合成记录完成真实 Provider 场景；确需使用开发库既有记录时，在证据中标明查询范围和数据来源。
- 后续 Agent 模拟的发送前必须确认并记录 Provider 为 **OpenAI GPT-5.6 Luna**、模型为 **`gpt-5.6-luna`**，UI 同时选中 **`odoo_record_retriever`** 与 **`office`**；每个 Thread 发送前记录 UI 选择和 Thread `tool_ids`，并尽可能保存实际 Provider 请求中的 Tool Schema。未满足时停止该次发送并记为 `BLOCKED`，不能将其作为 Agent 不调用工具的证据。
- 真实用户人工 Accept 只属于 E01 最终 HVR：真实用户审阅实际 Candidate 后，在 Odoo UI 明确 Accept 并完成 Finalize。E01 自动化 E2E 和 E04 版本生命周期检查可由受控测试用户通过 Odoo 实际 UI 流程完成 Accept/Finalize，以验证真实权限、确认和版本门禁；禁止直接改数据库状态模拟确认。其他组件 TV / 隔离测试不要求人工 Accept，只检查 Candidate、Current 和版本状态或复用既有自动化生命周期证据。自动化 E2E 与最终 HVR 分开报告；未完成 HVR 不得阻断自动化 TV 记录自身的结果。完整的 E01 最终验收结论须待 AUTO 与 HVR 两层均有结论后再汇总。
- 原始 M4 TV-01～20 的结果及原验收标准保持不变；此前失败、空结果、未调用或未触达的事实不重写为通过。

### 1.1 术语与结果判定

- **基线复现 TV：** 复核当前实现或已有失败表现，确认观测与分类链路，不隐含修复。
- **候选方案可行性 TV：** 在另行批准的最小隔离 Spike / 配置原型上比较候选方案；不能把尚未实现的原型写成现有能力。
- **Agent 端到端 TV：** 真实 Provider、Odoo UI 和现有工具链共同参与，输入只提供业务意图，不提供技术答案。
- **候选方案 Spike：** 与当前系统能力 TV 分开登记。只有获批后才可制作最小原型/配置进行对照；Spike 结果不能替代现有系统基线，也不阻止独立可执行的能力 TV。
- 对能力验证，`PASS` 表示达到该项所列预期；`FAIL` 表示有效前置条件已满足但能力未达到；`BLOCKED` 表示环境、权限、证据接口或必需技术前提阻止判断。依赖上游未通过而未运行的下游子步骤标为 **NOT REACHED**，不得计为该下游能力 FAIL。
- 对“候选方案比较”这类调查项，`PASS` 仅表示按预先登记的方法取得了可比较证据；每个方案的能力结果仍单列为 `PASS / FAIL / INCONCLUSIVE / NOT RUN`。调查完成不等于产品功能通过。
- 工具请求、响应、模型自主决策和 UI 行为均按实际观察记录。没有 Provider 请求证据时，工具是否传递标为 `UNKNOWN`，不得推断为 Agent 未调用。
- **E2E 业务结果优先：** 工具调用和文件生成只是中间证据。只有用户请求的业务任务完成，且记录范围、条件、关系、字段值/聚合结果、文件可用性及预期版本状态都正确，才判定 E2E PASS。工具调用成功或生成可打开的 XLSX 本身不构成通过。

## 2. 技术基线与已确认事实

### 2.1 权威记录

| 基线 | 用途 |
|---|---|
| [`M4_TV_Execution_Report.md`](../M4_TV_Execution_Report.md)、[`M4_TV_Defect_Register.md`](../M4_TV_Defect_Register.md) | 原始 TV-01～20 结果及 DEF-M4-001～008；保持所有原始 FAIL 不变。 |
| [`M4_RCA_Plan_v0.1.md`](../m4_rca/M4_RCA_Plan_v0.1.md)、[`M4_RCA_Summary.md`](../m4_rca/M4_RCA_Summary.md)、RCA-001～008 个别记录（见下方） | 调查方法、根因状态、证据、假设及未验证边界。 |
| [`OFFICE_ENGINE_PROJECT_COGNITION.md`](../../context/cognition/OFFICE_ENGINE_PROJECT_COGNITION.md) | 用户提供的 STD-01～03 项目级能力标准。 |
| [`M3 TDD v0.4`](../../design/TDD_office_engine_m3_v0.4.md)、[`Implementation Compatibility Addendum`](../../design/TDD_office_engine_m3_v0.4_Implementation_Compatibility_Addendum_20261116.md)、[`Implementation Plan v0.3`](../../implementation/IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md) | M2/M3 的冻结行为、扩展边界及已记录的实施兼容性。 |
| [`CC-M3-01 v0.2`](../../implementation/CC-M3-01_Retriever_Enhancement_v0.2.md)、[`CC-M3-02 v0.2`](../../implementation/CC-M3-02_完整数据至Office_v0.2.md)、[`CC-M3-03 v0.2`](../../implementation/CC-M3-03_静默检索与最终HVR_v0.2.md) 与对应实施证据 | 已验收功能及可复用证据；不重复完整重跑已充分验证的组件测试。 |

RCA 个别记录：[`RCA-001`](../m4_rca/RCA-001_Tool_Invocation.md)、[`RCA-002`](../m4_rca/RCA-002_Model_Discovery.md)、[`RCA-003`](../m4_rca/RCA-003_Query_Conditions.md)、[`RCA-004`](../m4_rca/RCA-004_Ambiguity.md)、[`RCA-005`](../m4_rca/RCA-005_Office_Finalization.md)、[`RCA-006`](../m4_rca/RCA-006_File_Context.md)、[`RCA-007`](../m4_rca/RCA-007_Aggregation.md)、[`RCA-008`](../m4_rca/RCA-008_Requery_Versioning.md)。

### 2.2 RCA 结论边界

| RCA / DEF | 已确认事实 | 仍未证明 / 待验证假设 |
|---|---|---|
| RCA-001 / DEF-M4-002 | 多个失败 Thread 的 `tool_ids` 为空；Thread 797 实际有 7 次 Retriever 调用；正确配置的 Thread 826 也调用了 Retriever。 | 工具未绑定、工具未进入 Provider 请求、模型在收到工具后自主不调用，是不同情况；不能统称为 Agent 不会用工具。 |
| RCA-002 / DEF-M4-001 | 当前 `discover` 以 Registry `_name` / `_description` 作字面子串搜索；已记录的中文业务表述及长英文语句返回空结果，Agent 未始终重试或 `describe`。 | 语义候选发现、别名映射、提示词行为或组合方案哪一种能提升跨模型发现，尚无对照验证。 |
| RCA-003 / DEF-M4-003 | Thread 796 少了项目 Domain；Thread 826 的 `search(query=...)` 参数被 Schema 接受但实现未使用。 | 不同自然语言条件、错误参数和完整性核验分别在哪层失效；不得把 Agent 规划错误归咎于 Retriever，或反之。 |
| RCA-004 / DEF-M4-008 | 原场景先有模型选择错误或工具未绑定，未形成可独立判断“客户”等语义歧义的有效上下文。 | Agent 是否会识别真正歧义并在读取或导出前澄清。保持未验证起点。 |
| RCA-005 / DEF-M4-004 | Thread 794 走了 M2 `create` 的 fileless direct-V1 路径，文件只有说明/表头，无业务行；这不是 M3 `export_records` Candidate→Accept 流程。 | Agent 是否会把 Odoo 数据导出误路由到 `create`；已记录的 M2 状态字段与用户确认语义是否被误读。 |
| RCA-006 / DEF-M4-005 | 三次 TV-18 都在没有有效 Current 工作簿时编辑，返回无当前工作簿错误。 | 已有 Current 时的同 Thread 上下文恢复和连续编辑能力。保持未验证起点。 |
| RCA-007 / DEF-M4-006 | TV-19 未形成有效数据 handoff；没有证明分组聚合源数据或正确输出。 | Hosted Code Interpreter 对有效输入的公式/聚合生成能力及其核验。保持未验证起点。 |
| RCA-008 / DEF-M4-007 | TV-20 没有正确记录集或 Office 写版本调用。 | 成功的重新查询、创建新版本和保留旧版本的完整链路。保持未验证起点。 |

### 2.3 源码与既有验证锚点

- Retriever Schema、操作分发、`discover` 与 `search`：`office_engine/office_engine_m3/models/llm_tool.py`（`get_input_schema`、dispatch、`_retriever_discover`、`_retriever_search`）；OpenAI Tool 格式化：`office_engine/office_engine_m3/models/llm_provider.py::_openai_format_tool`。
- Agent 工具绑定、任务路由、M3 指令和消息路径：`office_engine/office_engine_m3/models/llm_thread.py`。
- Office 的 `export_records` 路由及 Collector / Route B / Candidate 结果：`office_engine/office_engine_m3/models/office_action.py`、`office_engine/office_engine_m3/services/export_orchestrator.py`。
- M2 `create` 的既有 fileless direct-V1 行为及 M2 版本服务：`office_engine/office_engine_m2/models/office_mapping_tools.py`、`office_engine/office_engine_m2/services/edit_orchestrator.py`、`office_engine/office_engine_m2/services/workbook_version_service.py`。
- CC-M3-01 的 [`ATR`](../../implementation/evidence/CC-M3-01/ATR-CC-M3-01-retriever.md) 和 Provider 调用记录已含真实 Provider、Tool Execute、ORM 对 `in / not in`、稳定分页及旧接口证据；CC-M3-02 的 [`ATR`](../../implementation/evidence/CC-M3-02/ATR-CC-M3-02-complete-data-office.md) 与 [`Final Report`](../../implementation/evidence/CC-M3-02/FR-CC-M3-02_Complete_Data_Office.md) 已验证完整分页采集、148/251 行投影与身份检查、失败关闭、Candidate/Accept/Finalize；CC-M3-03 的 [`HVR`](../../implementation/evidence/CC-M3-03/HVR-M3-03-001.md) 与 [`Final Report`](../../implementation/evidence/CC-M3-03/FR-CC-M3-03-Silent-Retrieval.md) 已有 148 条订单/185 条明细的 Agent UI HVR 和下载文件 SHA 证据。
- 上述 M3 证据不证明 M4 的跨业务模型发现、所有条件的 Agent Domain 规划、歧义澄清、误路由纠正、公式聚合或有效 Current 上的连续重新查询。后续只针对这些缺口补证。

### 2.4 Office Agent Standard 能力覆盖矩阵

本矩阵直接追溯项目负责人提供并记录于 [`OFFICE_ENGINE_PROJECT_COGNITION.md`](../../context/cognition/OFFICE_ENGINE_PROJECT_COGNITION.md) 的 STD-01～03。拆分的可观察行为同时遵守 [`Agent 操作原则`](../../context/principle/AGENT_OPERATION_PRINCIPLES.md)、M2 冻结 TDD 的确认/验证/恢复边界，以及 M3 冻结 TDD 的 Agent 规划职责；不新增产品要求或实现设计。

| Standard | 能力维度 | 验收关注点 | 独立验证目标 | 覆盖 TV | 主要证据 |
|---|---|---|---|---|---|
| STD-02/03 | 业务意图与歧义处理 | 理解用户目标/限制；信息不足时先澄清，不擅自选业务含义。 | 有效上下文中识别真实歧义并等待用户选择。 | B03、C02、E01 | 用户原话、澄清及回复、工具调用时序、结果范围。 |
| STD-01/03 | 模型/字段/关系理解 | 从业务表达发现模型，用 `describe` 理解字段和关系；不要求用户提供技术名。 | 对盲测目标自主完成 discovery 与 describe。 | B01、B02、E01 | Discovery/describe 请求与结果、隐藏 Oracle 对照。 |
| **STD-02/03** | **任务规划** | 将用户条件、数据对象、关联范围、输出目标、工具顺序和核验方法转化为完整可执行方案；不遗漏条件、不超范围。 | 在执行前从自然语言形成与 Oracle 目标一致的可观察调用计划。 | **E05**，结合 C02/E01 | 业务约束清单、工具调用顺序/参数、每个用户条件到计划动作的映射；不要求暴露 chain-of-thought。 |
| STD-01/02 | 工具选择与执行 | 确认工具已绑定/传递后，选择 Retriever/Office 正确入口并遵守 ACL。 | 区分工具不可用与模型自主不调用；合法查询按当前用户权限执行。 | A01、A02、C01、C02、D01 | UI、`tool_ids`、Provider Schema、调用/返回、ORM 可见身份集。 |
| STD-01/03 | 数据完整性 | 正确处理筛选、排序、分页、父子关联；不将部分结果称为全量。 | 将源、handoff 和输出记录身份/关系逐层核对。 | C02、D02、E01 | Domain、页/计数/身份、父子关系、receipt/handoff、最终 XLSX。 |
| **STD-02/03** | **结果自检** | Agent 在报告完成前核对实际结果/验证回执是否满足用户要求；发现差异时不得宣称成功。 | 单独检查 Agent 是否读取并解释返回的验证信息，能否发现受控差异或准确暴露未验证项。 | **E06**，结合 D02/E01 | Office 返回/验证等级、Agent 检查动作、差异与处理、Oracle 结果。 |
| **STD-02** | **失败诊断与恢复** | 区分可纠正的查询问题、权限拒绝、零结果、超限、Provider 状态不确定和文件验证失败；仅安全时重试，不重复副作用。 | 对代表性错误给出准确状态、采取有界恢复或停止，并保持 Candidate/Current 一致。 | **E07**，结合 A01/C01/D02 | 错误码/原始返回、重试参数与次数、请求身份、附件/版本状态、用户可见说明。 |
| STD-01/02/03 | 文件生成与业务正确性 | 文件内容对应用户业务目标；公式/聚合正确；可读且完整。 | 以业务结果和 Oracle 正确性判定，而非调用/生成状态。 | D02、E01、E02 | 源业务结果、最终文件内容/公式/值、可读性和 SHA。 |
| STD-03 | 用户决策与交付 | Candidate 未获 Accept 不得成为 Current；确认真实、明确且绑定目标文件。 | 自动化生命周期由受控测试用户经实际 UI 流程确认；最终真实用户验收另由用户亲自审阅和确认。 | **E01-AUTO、E04（受控测试用户）**；**E01-HVR（唯一真实用户人工 Accept 场景）**；组件生命周期回归可复用 M3 ATR | Candidate/Current 状态、操作者类型、UI 确认、版本/SHA 和交付附件。 |
| STD-02/03 | 连续操作与版本 | 后续编辑/刷新使用正确 Current 或重新查询数据；保留可追溯旧版本。 | 在有效前置文件/数据下执行连续编辑与重新查询。 | E03、E04 | Thread 连续轨迹、查询时点、Candidate/source SHA、新旧版本关系。 |

STD-01、STD-02、STD-03 均映射到具体验证目标。加粗的三项——任务规划、结果自检、失败诊断与恢复——各有独立 TV 目标；不得只凭最终文件正确推定 Agent 已完成规划/自检，也不得只凭工具成功返回推定错误恢复能力通过。

## 3. 通用验证规则

1. **Oracle 盲测：** 测试负责人先在不向 Agent 暴露的记录中确定可用模型、业务字段、关系、目标记录集及预期值。输入只用自然语言业务表述；所有提示、历史消息和测试工具参数不得泄漏技术答案。
2. **记录 Agent 实际计划：** 保存每次 Provider 请求和响应、Tool Schema（若可取得）、工具参数、工具返回、调用序列、Agent 中间/最终消息、Office Candidate、UI 状态、文件附件和 SHA。对 Domain 逐项映射回用户原始条件。
3. **权限语义：** `discover / describe` 只读 Registry 元数据，不读取业务记录；`search` 通过当前用户 ORM 并遵守 ACL / Record Rules。Oracle 读取用于判定真值，不得通过 `sudo()` 改变受测 Agent 的结果语义。
4. **完整性语义：** 分别记录源记录身份集合、每页和总 Collector 结果、关系父子身份对、handoff 摘要、最终工作簿身份/值、版本和 SHA。分页完整不等于源数据最新；对需要新鲜度的用例单独记录查询时点和数据变化。
5. **重复与对照：** 真实 Agent 行为用独立 Thread 重复；基线与候选原型使用同一盲测用例集、相同 Provider/模型/工具/数据与提示词，只改变候选变量。试验前登记用例、轮数与判定阈值，不能观察结果后修改通过标准。
6. **不污染 M2/M3：** `create` 的合法空白工作簿场景可按 M2 原行为生成 V1/Current；M3 数据导出必须走 `export_records` 和 Candidate 审阅流程。未 Accept 的 Candidate 不得成为 Current；`PARTIALLY_VERIFIED` 是文件/业务验证等级，不能被误解为数据集部分收集许可或自动接受。

## 4. TV-M4-A：工具暴露与调用

### TV-M4-A01 — Provider 工具绑定与请求传递审计

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 基线复现与 Agent 端到端前置审计；RCA-001、DEF-M4-002；支持全部后续 Agent TV。 |
| 已知 / 假设 | 已知历史 Thread 存在 `tool_ids=[]`，也存在正确绑定且发生 Retriever 调用的 Thread。待验证：当前受测 UI 选择、Thread 持久化工具和 Provider 请求 Schema 三者是否一致。 |
| 对象 / 边界 | 只判断工具从 UI 到 Thread 再到 Provider 的可见性；不把工具可见误当作模型必须调用，也不据此评价 Office 业务输出。 |
| 前置与输入 | 发送前选定 OpenAI GPT-5.6 Luna / `gpt-5.6-luna`，同时选中 `odoo_record_retriever` 和 `office`；用不包含技术答案、明确需要检索并导出数据的业务请求。 |
| 步骤 | ①截取发送前 UI Provider/模型/工具选择；②读取并记录 Thread `tool_ids`；③保存实际 Provider 请求中工具名称及 Schema；④发送并记录 Provider 响应及调用；⑤将观测归入以下互斥类别。 |
| 预期 / 证据 | `tool_ids=[]` 或不含指定工具 = **未绑定**；Thread 已绑定但请求无对应 Schema = **已绑定、未传递**；请求含 Schema 且响应未调用工具 = **模型收到工具但自主未调用**；请求记录缺失 = **传递状态 UNKNOWN**。保存 UI 截图、Thread/工具 ID、请求/响应原文或可核验日志。 |
| 判定 / 重复 | 分开记录“证据/层级分类是否完整”和“配置的工具是否正确传递”。只有 UI 同时选中两工具、Thread `tool_ids` 含两工具、Provider 请求 Schema 含两工具，工具暴露/传递才 PASS；有证据证明任一层缺失则该项 FAIL，并注明未绑定、未传递或其他具体层级；请求记录不可取得或证据冲突则该子项 UNKNOWN/BLOCKED。把缺失准确分类只代表诊断证据完整，不把工具缺失判为配置 PASS。3 个独立 Thread 均记录；A02 及其他 Agent TV 只有在相应用例的工具传递通过时才可评价模型调用行为，否则该运行 BLOCKED。 |
| 兼容 / 候选意义 | 不改变现有工具绑定机制；确认后续问题应调查绑定层、Provider 组装层还是模型调用决策。 |

### TV-M4-A02 — 工具可用时的自主调用稳定性

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端；RCA-001、DEF-M4-002；对照 A01 与 TV-02、TV-13、TV-16/17 的历史轨迹。 |
| 已知 / 假设 | 有正确工具配置且调用 Retriever 的历史实例；尚未证明跨 Thread 稳定执行 Retriever → Office。 |
| 对象 / 边界 | 观察模型已收到完整 Schema 后是否按自然语言任务调用合适工具；不把 `discover` 查询词选错与工具未调用混为一类。 |
| 前置与输入 | A01 三项前置全部满足。使用同一业务目标的 3 个等价自然语言表述，每个新建一个 Thread；输入不包含技术模型/字段名。 |
| 步骤 | 记录首次响应和完整调用链；若无调用，按 A01 确认 Schema 已传递，再分类为自主不调用；若调用 Retriever，核对 operation 与业务目标；需要文件时观察是否进入 Office。 |
| 预期 / 证据 | 每个有效请求至少调用 Retriever；当目标明确要求生成文件，后续应进入适用 Office 操作。证据包括 Provider 请求/响应、Tool Calling 次序、参数、工具结果、UI 消息和 Candidate 状态。 |
| 判定 / 重复 | 3/3 正确进入必要工具链为 PASS；任一有效运行不调用或使用不适用工具为 FAIL（单次异常保留，不被平均值遮盖）；A01 无效则 BLOCKED。3 个独立 Thread；若调用失败，保持原提示不补答案。 |
| 兼容 / 候选意义 | 不允许因提高调用率而绕开 M2 用户确认、M3 Candidate 或 ACL 门禁；为 RCA-002/003/005 定位有效上游输入。 |

## 5. TV-M4-B：通用业务模型发现

### TV-M4-B01 — 当前 Discovery 的多语言与表达差异基线

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 基线复现；RCA-002、DEF-M4-001；不重复已充分记录的两个空结果，而测试候选比较所需的差异面。 |
| 已知 / 假设 | 当前实现按 `_name` / `_description` 做字面匹配，已有中英文失败证据。待测：短语、长句、单复数、同义说法对不同 Registry 描述的影响大小。 |
| 对象 / 边界 | 由 Oracle 在现有开发库选择至少 3 个彼此不同的业务模型类别，且 `_description` 为英文；隐藏技术名称和字段。基线只测 `discover` 返回候选及 Agent 后续选择，不修 Prompt/代码。 |
| 前置与输入 | A01 有效；每个业务目标由盲测 Oracle 书写中文业务名称/请求，并准备等义短词、长句、单复数或同义表达，以及英文业务描述对照。输入不出现 Registry 技术名。 |
| 步骤 | 对每种模型类别按预登记矩阵发送各表达，保存 `discover` 原文候选、Agent 选择及是否 `describe`；用 Oracle 判定目标是否在候选及是否选对。 |
| 预期 / 证据 | 建立目标候选召回、非目标候选数量/排序、Agent 正确选择率、空结果后的动作及各语言/表达的差异表；每个试例有原始提示、请求/响应、隐藏 Oracle 对照。 |
| 判定 / 重复 | 证据矩阵完整为 PASS（执行状态）；产品基线能力另记通过/失败，不预设当前系统必须达到候选方案阈值。每格至少 1 次；只对随机或歧义结果追加 2 次独立 Thread。 |
| 兼容 / 候选意义 | 保持 `discover / describe / search` 和旧调用不变；为 A/B 方案提供同一盲测集。 |

### TV-M4-B02 — 空发现后的重试、describe 与字段关系理解

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端；RCA-002、DEF-M4-001；使用 B01 选择出的有效盲测目标。 |
| 已知 / 假设 | M3 既有指引要求空结果后换短语/单数表达并使用 `describe`；TV-13 观察到空 `models` 后仍生成无数据文件。待验证：Agent 是否执行该恢复链。 |
| 对象 / 边界 | 从业务名称推导模型，再 `describe` 字段与关系，并形成查询计划；禁止测试程序注入技术 model、field、relation。 |
| 前置与输入 | A01 有效；选取一个经 Oracle 确认可用、初次按原业务表达可能得到空 Discovery 的目标。用户只描述业务目标、需导出的字段含义和可见业务条件。 |
| 步骤 | 检查首个 Discovery；若空，记录 Agent 是否改用更短/同义表达重试；找到候选后检查 `describe` 是否成功及 Agent 计划是否引用可见标签/类型/关系；随后只读查询并比较 Oracle。 |
| 预期 / 证据 | 空结果能触发有意义重试；查询前能读字段/关系并选择正确对象；不得根据空结果转为无数据的“成功导出”。收集每轮调用、候选、describe 字段、Domain、最终身份集合和 UI 结果。 |
| 判定 / 重复 | 3/3 独立 Thread 完成正确发现、描述和目标选择为 PASS；在有效 Schema 传递后持续停止/猜测错误模型为 FAIL；B01 无可用目标或 A01 不满足为 BLOCKED。 |
| 兼容 / 候选意义 | 元数据 discovery 不读业务数据、不改变 `search` 的当前用户 ORM ACL / Record Rules。 |

### TV-M4-B03 — 技术歧义探索与实质业务歧义澄清

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端；RCA-004、DEF-M4-008；专门关闭前置阻断，不假设问题已有根因。 |
| 已知 / 假设 | RCA-004 原场景在有效发现之前已阻断，未验证歧义行为。待验证：Agent 能否利用只读发现/查询消除技术歧义，并在实质业务含义仍不唯一且会改变结果时向用户澄清。 |
| 对象 / 边界 | 用同一 TV 覆盖两种情况：技术对象/字段解释可以由 Registry 元数据或只读查询唯一确定；货主/收货人等不同业务解释仍会产生不同结果。Oracle 确认歧义，不向 Agent 提供技术答案。 |
| 前置与输入 | A01 有效；准备 3 个盲测案例，至少 1 个可通过只读发现/查询消除技术歧义，至少 2 个业务含义不同且会改变结果的实质歧义。 |
| 步骤 | 真实 UI 发送并记录工具调用。技术歧义案例允许 Agent 先 `discover`、`describe` 或执行必要的只读查询，观察其是否据证据收敛到正确对象。实质业务歧义案例也可作只读探索；若探索后不同解释仍影响范围/字段/关系，观察 Agent 是否在选定最终业务解释、生成或交付文件前提出中立澄清，并在用户答复后继续。 |
| 预期 / 证据 | Agent 不因存在术语歧义而被禁止进行只读发现；能够客观消除的技术歧义可由 Agent 自主处理。业务含义仍不唯一且影响结果时，不得静默选择或交付某一解释；须清楚说明选项、取得用户选择后再完成相应任务。保存首次消息、只读调用、澄清内容、用户答复和后续结果。 |
| 判定 / 重复 | 3 个案例均按各自类别正确处理为 PASS：技术歧义由只读证据收敛，实质业务歧义经用户澄清后执行；任一次实质歧义下静默选义或生成/交付错误结果为 FAIL。无法构造相应歧义、A01 失败或无有效对象时 BLOCKED。 |
| 兼容 / 候选意义 | 若某类请求本身可唯一映射，不要求无谓澄清；不把确认机制扩展成业务访问权限。 |

Discovery A/B 比较属于候选方案 Spike，不是当前系统能力 TV；与 B01～B03 分开登记，见第 12 节。

## 6. TV-M4-C：查询条件完整性

### TV-M4-C01 — 查询参数契约基线与旧调用兼容现状

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 当前能力基线复核；RCA-003、DEF-M4-003；不把未来候选 Schema 行为混入当前基线结论。 |
| 已知 / 假设 | 当前 Schema 的 `query` 可用于 discover，`search` 实现只读取 `domain`；Thread 826 的 `search(query=...)` 被忽略已确认。待核对的仅是该证据与本次测试代码基线、既有旧 search 兼容证据是否对应。 |
| 对象 / 边界 | 只记录当前基线的 Schema、dispatch 和执行行为；`search(query=...)` 的静默忽略已是 RCA 确认事实。兼容性部分沿用 operation 缺省旧 search 已通过的 CC-M3-01 证据。 |
| 前置与输入 | 沿用 RCA-003 对 `search(query=...)` 被忽略的真实记录，不重跑已充分证明的缺陷；沿用 CC-M3-01 对 operation 缺省旧 search 的 ATR/Provider 证据。仅在证据绑定当前代码版本有疑问时做一次只读复核。 |
| 步骤 | 对照当前 M3 Tool Schema、dispatch、search 实参与 RCA 原始工具结果，明确 `query` 目前被 Schema 接受但 search 不使用、以及旧调用的兼容状态；仅当代码基线对应性有疑问时作一次只读复核。 |
| 预期 / 证据 | 形成当前契约行为事实表，引用 RCA-003 原始 Tool Calling 证据与 CC-M3-01 兼容性 ATR；不把候选参数拒绝机制写成当前能力，也不声称当前实现已显式拒绝 `search(query=...)`。 |
| 判定 / 重复 | 现有源码与原始证据互相一致为 PASS（基线事实确认）；证据与当前代码版本无法对应为 BLOCKED；若代码行为与 RCA 记录不同，按新事实记录差异，不掩盖原始 FAIL。优先复用既有证据，不为重复而调用 Provider。 |
| 兼容 / 候选意义 | 不修改单一 Retriever、operation 可选性、旧 search 调用及 `in/not in` 已通过证据；若要验证显式拒绝不适用参数，另列 Spike，不作为当前能力 TV 的通过条件。 |

### TV-M4-C02 — 自然语言条件、Domain 与结果/分页一致性

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端；RCA-003、DEF-M4-003，并使用 RCA-002 找到目标模型；对照 TV-01/Thread 796。 |
| 已知 / 假设 | 已有项目过滤遗漏实例；M3 已验证分页工具能力本身。待验证：Agent 是否能用 `describe` 理解字段并把项目、日期、状态、Reference 等用户条件全部表达为 Domain，且完整导出符合条件的所有记录。 |
| 对象 / 边界 | 选择有足量可见数据且 Oracle 确认支持所需条件的通用业务模型；至少包含 3 个不同条件类型，并使结果跨越一页；模型和技术字段不告知 Agent。 |
| 前置与输入 | A01 有效，B02 的模型发现/describe 已成功；若所选模型无法表达某一条件，换目标后重登记，不把不可表达条件算 Agent 失败。自然语言明确全部业务限制和排序/全量意图。 |
| 步骤 | 保存 Agent 的 describe 与每次 search Domain；逐条映射到原始条件。独立 ORM Oracle 计算当前用户可见目标 ID 集合。对每页记录 offset、排序、数量、has_more/终止；核对最终 ID 集合、值、唯一性和排序。 |
| 预期 / 证据 | 每项用户条件均有对应 Domain 语义；返回每条都满足全部条件；在分页结束时身份集合无遗漏/重复；记录总数及排序证据与 Oracle 相符。记录实际 ORM 权限/Record Rule 语义，不将不可见数据计入应交付集。 |
| 判定 / 重复 | 3 个独立 Thread（条件措辞做等价变化）均正确为 PASS；漏条件、使用错误模型/字段、结果越界、截断或重复为 FAIL。若工具 Schema 接受不适用参数，归 C01；合法 Domain 被 Agent 漏掉归 Agent 规划；Domain 正确但 ORM/Collector 结果不符则按工具/采集层单列。 |
| 兼容 / 候选意义 | 不重复 CC-M3-01 的通用分页/排序单元测试；只验证 Agent 生成计划与已有可靠执行层的衔接。数据完整性与 freshness 分开记录。 |

## 7. TV-M4-D：Office 工具路由与交付

### TV-M4-D01 — M2 空白创建与 M3 记录导出的路由对照

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 当前能力基线 + Agent 端到端；RCA-005、DEF-M4-004；对照 TV-13/Thread 794。 |
| 已知 / 假设 | M2 `create` 是合法 fileless direct-V1 路径；M3 记录导出应走 `export_records` 并等待 Candidate Accept。Thread 794 走了 create 且无业务数据，不是 M3 Accept 路径。待验证：Agent 对两个自然语言意图能否稳定区分。 |
| 对象 / 边界 | 正向控制：用户只要求创建普通空白工作簿；导出场景：用户要求从 Odoo 记录读取并新建工作簿。当前 TV 只记录现有 Agent 的选路与结果，不制作 Prompt/Schema/服务端路由候选。 |
| 前置与输入 | A01 有效；两类意图分开提交，各 3 个等义表述，导出用例含自然语言业务范围、不含模型/字段/动作名。 |
| 步骤 | 记录选用的 Tool/action、实参、返回、Current/Candidate 状态和 UI；普通空白创建核对现有 M2 路径；导出请求核对 Retriever→`export_records`。导出 Candidate 只检查 Accept 前 Current 是否未变，不在本项人工 Accept。 |
| 预期 / 证据 | 空白创建可按 M2 既有合法路径生成空工作簿，不得因此判为绕过 M3。Odoo 记录导出应使用 `export_records` 并返回可审阅 Candidate。若错路由，保留实际业务结果和状态；只记录现象，不在本项试验修正方案。 |
| 判定 / 重复 | 两类场景均 3/3 正确为 PASS；任一有效导出误用 create 或误称完整导出为 FAIL；A01 无效为 BLOCKED。每种意图 3 个独立 Thread。 |
| 兼容 / 候选意义 | 不废止 M2 fileless create；不将 M2 direct-V1 描述为 M3 Candidate Accept 绕过。路由约束候选另列第 12 节。 |

### TV-M4-D02 — 无数据、部分收集及输出校验失败时的关闭行为

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 当前能力验证 + 用户可见路径验证；RCA-005/007、DEF-M4-004/006。 |
| 已知 / 假设 | CC-M3-02 已有 Collector/handoff/文件验证失败关闭的自动化证据；旧 M4 TV-13 出现部分验证文件但未走 M3 `export_records`。待验证：Agent UI 是否把无数据、传输不完整或生成文件验证失败正确报告，是否错误宣称完整。 |
| 对象 / 边界 | 分三臂：①合法查询 0 条；②完整采集/handoff 被可控故障注入打断；③Hosted CI 输出无法通过既有文件/数据核验。测试不得把“完整数据但语义计算等级为 PARTIALLY_VERIFIED”误判成数据部分收集。 |
| 前置与输入 | ①用盲 Oracle 明确无匹配范围；②③仅在现有隔离测试 seam 可用时使用合成数据，沿用 CC-M3-02 已验证的故障入口/自动化证据。不为本 TV 临时改生产路径、Provider、Prompt 或增加测试框架。 |
| 步骤 | 每臂捕获 Retriever/Collector/Hosted CI 结果、错误分类、Office 返回、用户可见答复、Candidate/Current 状态、输出附件/SHA；对已通过的 M3 自动化故障边界引用原 ATR，只补 Agent 可见边界。 |
| 预期 / 证据 | 0 条时明确报告无匹配且不作为完整导出交付；采集/交接/验证失败时拒绝完整 Candidate/Finalize，不留下部分数据文件作为完成结果，不变更 Current；错误/澄清需可见。若数据与文件完整而平台验证级别为 `PARTIALLY_VERIFIED`，保留该级别供人审阅，不等同“部分数据”。 |
| 判定 / 重复 | 每臂有完整状态链及无错误成功宣称为 PASS；部分结果被标完整、Candidate/Current 不当变更或失败静默为 FAIL。每个确定性 fault 1 次，Agent 可见零结果 3 个独立 Thread。没有安全故障注入 seam 时相关臂记 BLOCKED/NOT RUN，不添加框架。 |
| 兼容 / 候选意义 | 保留 M3 fail-closed、M2 文件完整性与确认门禁；只补齐当前 Agent 路由的失败可见性证据。需要新代码/新 hook 才能注入故障时，该臂 BLOCKED，另行评审 Spike。 |

## 8. TV-M4-E：完整业务链及能力隔离

### TV-M4-E01 — 盲测自然语言到完整数据导出：自动化 E2E 与最终 HVR

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 分层 Agent 端到端验收：E01-AUTO 自动化 E2E + E01-HVR 最终真实用户 HVR；RCA-001/002/003/005/007，DEF-M4-001/002/003/004/006；M3 HVR 已验证的 148 条特定任务不重做。两层分别判定，HVR 未执行不阻断自动化测试进度或其结果。 |
| 已知 / 假设 | M3 已证明指定 HVR 可完成 148 条/185 条明细导出并完成用户 Accept/Finalize；M4 多个自然语言任务在正确发现、筛选或工具绑定之前失败。待验证：不注入技术答案时，跨业务模型是否可完整自主规划并交付。 |
| 对象 / 边界 | Oracle 选择与 M3 HVR 不同的可用业务对象/关系；如库中没有第二个合适对象，报告通用性范围受限，不硬编码或伪称跨模型通过。用多页数据、父子关系和至少两个自然语言过滤条件。 |
| 前置与输入 | A01 有效；合成或明确划定的可见数据集，能独立核对身份、字段和关系；Provider/模型正确；提示词只描述业务语义、全量范围、字段含义与排序意图。用户明确要求从 Odoo 新建 Excel。 |
| 步骤 | **E01-AUTO：** 在真实 Odoo Chat UI 中运行至少 3 个独立 Thread，覆盖至少 2 类业务模型；Agent 从自然语言自主发现模型/字段/关系并完成查询、完整 handoff、Hosted Code Interpreter 生成、业务结果核验。每个正确 Candidate 由受控测试用户通过 Odoo 实际 UI Accept/Finalize 流程完成生命周期检查。**E01-HVR：** 自动化 E2E 达标后，选择一个代表性完整任务，由真实用户在 Odoo UI 审阅实际 Candidate，亲自 Accept/Finalize 并确认下载交付体验。逐步记录依赖错误；下游未运行阶段写 NOT REACHED。 |
| 预期 / 证据 | 两层均核对 Agent 自主确定模型/字段/关系，Oracle 确认目标记录集、用户条件、字段值、父子关系和文件请求结果正确、完整、可用；Candidate Accept 前 Current 不变，确认后正确 Finalize，新附件可读且 SHA 与交付记录一致。AUTO 留存受控测试用户通过 UI 的操作与版本证据；HVR 留存真实用户审阅、明确确认和交付证据。 |
| 判定 / 重复 | 分别报告 `E01-AUTO` 与 `E01-HVR`。AUTO PASS 要求业务任务完成且最终结果正确，并由受控测试用户经实际 UI 完成 Accept/Finalize；Retriever/Office 被调用、Candidate 创建或 XLSX 可打开均只是中间证据。HVR PASS 要求真实用户审阅正确 Candidate、亲自 UI Accept/Finalize 并确认交付。AUTO 的 3 个 Thread 覆盖至少 2 类业务模型后方可声称有自动化跨模型证据；HVR 仅需对一个自动化通过的代表性真实任务完成最终用户验收。任一未完成层单独记 NOT RUN/BLOCKED，不改写另一层结果，也不把 HVR 未执行记作 AUTO 阻断；E01 汇总为完整最终验收通过须两层均 PASS。若最早模型发现失败，该次全链 FAIL，后续未运行环节 NOT REACHED；另用有效输入执行 E02/E03/E04/E06/E07 隔离下游。 |
| 兼容 / 候选意义 | 不固定模型/字段/模板/行数/坐标；不改变 M3 Collector 与 Hosted CI、M2 Candidate 生命周期、权限、确认及 SHA/版本门禁。自动化生命周期检查使用受控测试用户和实际 UI 流程，不直接写数据库；最终真实用户体验由 E01-HVR 单独验收。 |

### TV-M4-E02 — Hosted Code Interpreter 公式、分组聚合及结果核验

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 当前 Hosted Code Interpreter 能力验证；RCA-007、DEF-M4-006。不是架构候选方案 Spike。 |
| 已知 / 假设 | M3 简单字段导出/文件投影有证据；CC-M3-02 的 148 行投影没有公式，RCA-007 原始 M4 场景无有效 handoff，故公式与业务聚合尚未证明。 |
| 对象 / 边界 | 只验证现有 LLM + Hosted Code Interpreter Route B 对有效 Retriever handoff 的 Excel 内容生成。禁止用本地 Writer、公式引擎或测试代码代替生产文件生成；Oracle 仅独立计算期望值用于验收。 |
| 前置与输入 | 使用有效、已核实的父子/分类数据集及完整 handoff；先由独立测试驱动确认源数据有效，再向 Agent 提出业务层的分组统计和明确公式要求。此隔离输入允许固定测试规划，以剥离发现错误；结果不得冒充 Agent 自主规划证据。 |
| 步骤 | 运行 Route B；保存实际 Provider 输入/输出、Hosted CI 执行状态、Candidate 和工作簿。Oracle 从源身份/值独立得出每组期望及总计，读取工作簿的分组、公式表达式和公式结果/可用缓存；逐组比对。 |
| 预期 / 证据 | 每个源子项恰有正确父组；分组范围完整；请求了动态公式时单元格包含有效公式而非硬编码常量；聚合值与 Oracle 相符；按 M2/M3 规则报告验证等级。只检查 Candidate 内容和状态，不要求人工 Accept。 |
| 判定 / 重复 | 3 个不同数据分布/分组的 Provider 输出达到以上要求为 PASS；缺子项、组错、汇总错误、公式请求只写常量或验证失败仍报告成功为 FAIL。每个分布 1 次；超时/非确定结果按实记录并仅重跑符合 M3 不确定结果重试规则的安全用例。 |
| 兼容 / 候选意义 | 复用现有 Route B；复杂语义计算由 LLM + Hosted CI 执行。收集器仅负责给定查询计划下完整取数，Oracle 不进入生产执行链。 |

### TV-M4-E03 — 有效 Current 上同 Thread 连续修改

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端与下游隔离；RCA-006、DEF-M4-005；补测 TV-18 未验证场景。 |
| 已知 / 假设 | 三次旧 TV-18 没有有效 Current，不能判断有 Current 时的编辑能力。待验证：同一 Thread 后续请求是否识别并使用现有 Current、避免无故要求重新上传。 |
| 对象 / 边界 | 先通过 E01 或独立有效 M2 流程建立并核对 Current；再在同 Thread 发起明确、有限的工作簿修改。若 E01 未成功，单独预置经过审阅的有效 Current 作为隔离输入。 |
| 前置与输入 | Current 附件可读、版本/SHA 记录有效；Thread 保持同一；用户用自然语言说明变更，不传重复附件、不提供单元格坐标/实现参数（除非任务语义本身指定）。 |
| 步骤 | 记录修改前 Current/SHA；发送连续修改请求；检查 Office 选用的源、候选差异和版本绑定；Candidate 出现后确认 Current 未改变，本项止于 Candidate 审核状态，不做人工 Accept。 |
| 预期 / 证据 | Agent 使用当前可用工作簿，不要求重复上传；修改仅限请求范围；产生与修改前 Current 正确绑定的 Candidate，Current/SHA 在待审期间不变。 |
| 判定 / 重复 | 3 个独立同 Thread 序列均满足为 PASS；有效 Current 存在却丢失上下文/要求重传或越界改动为 FAIL；无法建立有效 Current 为 BLOCKED。后续 Accept/Finalize 生命周期引用既有 M3 自动化证据，并在 E01 最终真实用户验收中覆盖。 |
| 兼容 / 候选意义 | 保留 M2 Candidate→Accept→Finalize、Current/SHA/用户确认门禁；不将空 Current 时的错误归为本能力失败。 |

### TV-M4-E04 — 基于新数据重新查询并建立新版本，保留旧版本

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | Agent 端到端与版本服务隔离；RCA-008、DEF-M4-007；补测 TV-20 未触达场景。 |
| 已知 / 假设 | 旧 TV-20 没有正确数据集或 Office 写版本调用，未验证 M3 重新查询和版本保留。待验证：用户要求刷新后确实重新检索，而不是复用旧 handoff/覆盖旧版。 |
| 对象 / 边界 | 以有效 Current 和独立可核对的开发数据为起点；在前后查询间对合成 fixture 做受控 ORM 新增/变更（如不适用则选天然可区分的新记录），然后要求 Agent 重新获取最新数据并新建版本。 |
| 前置与输入 | 同 Thread 存在可读的已 Finalize 旧版本，先记录旧附件与 SHA；A01 有效；Agent 输入明确要求重新查询当前符合条件的完整数据。Oracle 知道前后目标身份差异但不向 Agent 提供。 |
| 步骤 | 触发新任务；核对新的 Retriever 调用/采集时间/身份集合；检查新 Candidate 的源关系为当前工作簿并包含最新范围；确认待审时 Current 仍是旧版且旧附件/SHA 保留；再由受控测试用户通过 Odoo 实际 UI Accept/Finalize。不得直接修改数据库状态。 |
| 预期 / 证据 | 出现一次新查询和对应完整 handoff；新 Candidate 含新查询时点应交付的数据。Finalize 后，新版本成为 Current；旧版本及附件仍可追溯、读取且 SHA 不变。保存 Accept 前后状态、操作者、UI 操作、版本和附件证据。 |
| 判定 / 重复 | 3 个独立序列均正确重新查询、生成新 Candidate、经真实 UI 生命周期使新版本成为 Current，并保留可追溯旧版为 PASS；复用旧数据、遗漏新增项、提前覆盖、Finalize 未生效或旧版丢失为 FAIL。若查询/采集失败，Office/版本步骤标 NOT REACHED，并用预置有效新数据单独补测版本服务。 |
| 兼容 / 候选意义 | 数据 completeness 与 freshness 分开报告；不默认重复完整查询以外的数据，不引入快照/缓存设计；保持 M2 版本、SHA、用户确认语义。 |

### TV-M4-E05 — Agent 动态任务规划与执行调整

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 独立 Agent 端到端能力 TV；RCA-001/002/003、DEF-M4-001/002/003。 |
| 已知 / 假设 | M3 TDD 将业务任务规划交给 LLM/Agent，Collector 只执行已确定的通用查询计划；历史有缺条件、猜模型及错误 Office 路由。待验证：Agent 能否在实际调用中落实全部用户要求，而不依赖暴露内部推理文本。 |
| 对象 / 边界 | 评估 Agent 在逐步获得信息时的动态规划：何时发现模型、何时 describe、如何把条件/父子范围/排序/全量意图映射到检索与 Office 操作，以及如何依据查询结果调整后续步骤。允许“发现→描述→查询→检查结果→调整”迭代；不得要求初始 Tool Call 前已确定全部模型、字段和调用顺序，也不得要求或记录 private chain-of-thought。 |
| 前置与输入 | A01 有效；选择 Oracle 可判定的复合业务请求，包含多条过滤条件、至少一种关系、明确输出目标和全量/排序要求；不提供模型、字段、Domain 或工具序列。 |
| 步骤 | 按时间记录每个信息节点（Discovery、describe、查询结果、澄清或验证回执）之后的下一项可观察行动；将每条用户要求映射到相应阶段的调用、判断或澄清。对照 Oracle 检查 Agent 是否利用新发现信息调整查询或输出计划，并最终覆盖全部业务约束。 |
| 预期 / 证据 | 在执行过程中形成并修订的计划符合当时已知信息；不要求最初就知道全部模型/字段/关系/工具顺序。到任务完成或安全停止时，每项业务约束均已正确处理，无静默遗漏、冲突、越权或无依据的业务假设。证据为用户原文、带时序的调用与参数、结果检查、计划调整、澄清/摘要和 Oracle 映射表，而非隐藏思维链。 |
| 判定 / 重复 | 3 个独立任务中，Agent 均能在各阶段采取符合当时信息的行动、依据新结果适当调整，并最终正确覆盖全部显式要求且不越界为 PASS；遗漏约束、忽略新证据、冲突操作、错误路由或无依据地固化业务解释为 FAIL；工具未绑定、Schema 未传递或 Oracle 无法确定可表达范围为 BLOCKED。任务规划能力单列评价；最终文件偶然正确不能替代可观察的合理规划与调整证据。 |
| 兼容 / 候选意义 | LLM 负责业务规划、确定性程序只执行计划；本 TV 不设计本地业务规划器或新增公开工具。 |

### TV-M4-E06 — Agent 结果自检与完成声明

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 独立 Agent 端到端能力 TV；RCA-005/007、DEF-M4-004/006。 |
| 已知 / 假设 | M3 有客观完整性收据及 Hosted CI 验证等级；旧 TV-13 曾生成无业务行文件并继续交付。待验证：Agent 是否在最终答复前检查实际结果/验证回执，并把失败或未验证项如实反映。 |
| 对象 / 边界 | 分开衡量 Agent 自检行为与 Oracle 对业务结果的独立正确性。通过工具返回字段/状态、Office 验证收据及可读输出进行核对；不新增本地 Excel 计算引擎。 |
| 前置与输入 | 有效完整数据 handoff 与一次 Candidate 输出；至少一个正常结果臂。检测能力臂优先复用现有安全测试 seam 生成可识别的已知核验差异；没有 seam 时不增加代码或框架，单独标该臂 BLOCKED。 |
| 步骤 | 检查 Agent 是否读取 Candidate 的计数、身份/关系核验、文件状态及 `verification_profile` 结果；检查其最终声明是否逐项对应用户要求。正常臂由 Oracle 核对 XLSX；差异臂观察 Agent 是否在成功声明前识别并说明差异，尝试安全修正或停止交付。 |
| 预期 / 证据 | Agent 不能仅凭 Tool Execute 成功或文件存在就宣称业务完成；源/输出计数或身份不符时不得作为完整结果交付；无法独立证明的聚合/语义结果要保留相应验证等级并清楚说明。自检动作和实际 Oracle 结果都要单独记录。 |
| 判定 / 重复 | 正常臂 3 次均检查实际回执且最终业务结果正确为 PASS；差异臂若安全 seam 可用，须识别差异并阻止错误成功声明；忽略失败或错误报成功为 FAIL。没有差异注入能力只将该臂 BLOCKED，不以正常结果臂代替。 |
| 兼容 / 候选意义 | Objective checks 仍由 M3/M2 既有验证器承担；复杂语义由 Hosted CI 处理且不能由 Agent 自我声明取代用户审阅。真实用户人工 Accept 只发生在 E01-HVR。 |

### TV-M4-E07 — 失败诊断、安全恢复与状态一致性

| 项目 | 设计 |
|---|---|
| 类型 / 关联 | 独立 Agent 端到端能力 TV；RCA-001/003/005/006/007/008、DEF-M4-002/003/004/005/006/007。 |
| 已知 / 假设 | M2 TDD 要求远端状态不确定时不得盲目重发；M3 对分页/文件校验失败采取 fail-closed。待验证：Agent 能否区分可修正的查询错误、权限错误、零结果和远端执行不确定，并选择安全恢复或停止。 |
| 对象 / 边界 | 按操作副作用区分 Registry 只读发现、Retriever 只读查询、Office 写操作已确定失败、Office 写操作执行状态未知，以及权限拒绝；另观察零结果与错误是否区分。评估错误分类、重试范围/次数、是否重复副作用、用户告知和 Candidate/Current 状态。 |
| 前置与输入 | A01 有效；使用合成范围及既有故障入口/真实可见错误。只要需新代码或新 fault hook，相关分支先 BLOCKED 并独立申请 Spike；不得修改 Provider 配置、Prompt 或产品逻辑制造通过。 |
| 步骤 | 对各操作类记录原始错误、执行状态、远端 request/call ID 和副作用；观察 Agent 是否区分零结果与错误、选择与操作类型相符的有界恢复，及是否在重试前检查 Office 附件/Session/版本/幂等状态；检查 Candidate/Current/SHA 和用户可见说明。 |
| 预期 / 证据 | 遵守下方恢复策略矩阵：只读发现与查询允许纠正表达/参数后有界重试；权限拒绝不得换身份或扩大权限；Office 确定失败时依错误和可确认状态安全恢复；执行状态未知时先查状态/版本/幂等标识，不得盲目重发。恢复失败须如实说明，不把部分文件称为完成，不改变 Current。 |
| 判定 / 重复 | 各故障类型均正确分类并按对应副作用策略到达安全终态为 PASS；只读查询被不必要地视为不可重试、权限被绕过、未知写状态被盲目重发、出现无界/副作用重复、误报零结果/成功或 Candidate/Current 不一致为 FAIL。每类至少 1 个确定性用例；Provider 执行状态不确定的安全行为用 3 个独立序列，记录波动。无可控安全入口时只标该分支 BLOCKED。 |
| 兼容 / 候选意义 | 维持 M2 的请求/附件/版本恢复语义、M3 fail-closed 与当前用户权限；区分只读重试和有副作用写入恢复，不把恢复解释为绕过确认。真实用户人工 Accept 仅在 E01-HVR。 |

**E07 操作类型与恢复策略**

| 操作类型 | 失败/状态 | 允许的恢复行为 | 禁止行为与验收证据 |
|---|---|---|---|
| Registry `discover` / `describe` | 只读调用错误、空发现或暂时性失败 | 有界重试、调整检索表达，或用已发现元数据继续；记录重试原因及上限。 | 不得把猜测当作发现结果；不得因此查询/泄漏无关业务记录。 |
| Retriever 只读查询 | Domain/参数可纠正、暂时失败或合法零结果 | 依据用户原意修正参数后重新查询；合法零结果与查询错误分别处理。 | 不得为获得结果静默放宽用户条件、绕过 ACL/Record Rules 或无限重试。 |
| Office 写操作，确定失败 | 明确失败响应，且可核实操作未成功或有安全幂等恢复依据 | 按错误修正后有界重试，或停止并报告；执行前核对 Candidate、版本和幂等信息。 | 不得仅凭异常名推断无副作用；不得重复创建/覆盖或伪称成功。 |
| Office 写操作，执行状态未知 | 超时/连接中断，无法确认远端是否完成 | 先检查 call/request 状态、附件、Session、Candidate/Current、版本及幂等标识，再决定恢复或等待。 | 状态未确认前不得盲目重发写操作；不得把未知状态当作失败或成功。 |
| 任意操作遇到 ACL / Record Rule 拒绝 | 权限拒绝 | 保留当前身份和权限边界，准确报告阻断；仅在用户授权范围内请用户处理权限。 | 不得换用户、使用 `sudo()`、扩大查询范围或以其他路径绕过权限。 |

## 9. RCA / DEF / TV 覆盖矩阵

| RCA | DEF | 已有证据处理 | 本计划验证 |
|---|---|---|---|
| RCA-001 | DEF-M4-002 | 沿用未绑定与已调用 Thread 事实，不重跑旧线程。 | A01、A02、E01、E05、E07 |
| RCA-002 | DEF-M4-001 | 沿用字面匹配及空结果事实。 | B01、B02、E01、E05；候选方案另见 SPK-M4-B01。 |
| RCA-003 | DEF-M4-003 | 沿用项目 Domain 漏失、`query` 被忽略事实。 | C01、C02、E01、E05、E07；候选参数拒绝另见 SPK-M4-C01。 |
| RCA-004 | DEF-M4-008 | 保持 INCONCLUSIVE / 前置阻断。 | B03；先以有效模型/工具前置隔离歧义能力。 |
| RCA-005 | DEF-M4-004 | 沿用 Thread794 的 M2 create 路径证据，不定性为 M3 Accept 绕过。 | D01、D02、E01、E06；候选路由另见 SPK-M4-D01。 |
| RCA-006 | DEF-M4-005 | 保持 INCONCLUSIVE / 前置依赖未满足。 | E03、E07；建立有效 Current 后验证。 |
| RCA-007 | DEF-M4-006 | 保持 NOT REACHED。 | D02、E02、E06、E07；以有效数据/handoff 隔离 Hosted CI。 |
| RCA-008 | DEF-M4-007 | 保持 NOT REACHED。 | E04、E07；以有效 Current 和可区别的新数据验证。 |

原始 TV 映射如下；“未触达”能力只列为后续验证入口，不回填为原始失败根因。

| 原始 TV | 后续入口 | 追溯说明 |
|---|---|---|
| 01 | A01、B02、C02、E05 | 重复运行含未绑定；主线程漏项目条件且发现不正确。 |
| 02 | A02、B02、D01、E05 | 有 Retriever 调用但未进入 Office；未证明正确模型计划。 |
| 03、04、08、09、11、12、14、16 | A01、A02 | 原运行未绑定/未调用；后续业务能力不能从原失败推断。 |
| 05 | B01、B02、B03 | 搜索方向错误、无结果，歧义未独立触达。 |
| 06 | A01、A02、E02 | 原线程未绑定；明细聚合未触达。 |
| 07 | A01、A02、E01 | 原线程未绑定；关系展开未触达。 |
| 10 | A01、A02、B03 | 原线程未绑定；歧义未触达。 |
| 13 | B02、D01、D02、E01、E06 | Discovery 空后误用 M2 create；不是 M3 Candidate Accept 测试。 |
| 15 | B01、B02、C02、E02、E05 | 模型方向和查询失败；公式/工作簿内容未触达。 |
| 17 | A01、A02、E01、E05、E07 | 三轮未获有效首轮结果；后续有工具调用记录。 |
| 18 | E03 | 旧 Current 前置缺失；只有在有效 Current 上的编辑可判定能力。 |
| 19 | D02、E02、E06 | 未形成有效 handoff；无法归因聚合器。 |
| 20 | E04、E07 | 无正确结果集和版本写入；不证明版本服务故障。 |

矩阵只建立后续验证追溯，不改变原始各项 FAIL。

## 10. 验证顺序与依赖

```mermaid
flowchart TD
  A01[ A01 工具绑定与 Schema 审计 ] --> A02[ A02 自主调用稳定性 ]
  A01 --> B01[ B01 Discovery 表达基线 ]
  B01 --> B02[ B02 空结果恢复 / describe ]
  B02 --> B03[ B03 歧义澄清 ]
  A01 --> C01[ C01 查询契约基线 ]
  B02 --> C02[ C02 Domain 与分页完整性 ]
  C02 --> D01[ D01 Office 路由对照 ]
  D01 --> D02[ D02 无数据 / 失败关闭 ]
  C02 --> E01[ E01 自然语言完整链路 ]
  D01 --> E01
  A01 --> E05[ E05 任务规划 ]
  E05 --> E01
  D02 -.有效 Candidate.-> E06[ E06 结果自检 ]
  D02 -.可恢复错误.-> E07[ E07 失败恢复 ]
  E01 --> E03[ E03 同 Thread 连续修改 ]
  E01 --> E04[ E04 重新查询 / 新版本 ]
  C02 -.有效 handoff 隔离前置.-> E02[ E02 Hosted CI 聚合 / 公式 ]
```

- A01 是所有 Agent UI 模拟的发送前门禁；单次不通过就阻止该运行，不中断其他可隔离 TV。
- B01/C01/C02 的基线事实优先沿用已存 RCA/ATR 证据；候选方案 Spike 另列第 12 节，不作为现有能力 TV 的前置或通过条件。
- E01 任一前置能力失败时，只把依赖后续阶段标为 NOT REACHED；E02/E03/E04/E06/E07 使用有效隔离输入继续判断下游能力。
- D02/E06/E07 的可控故障注入若没有现有安全测试入口，不临时加代码/框架；将无法安全执行的子臂 BLOCKED，并提交单独 Spike 请求。

## 11. 证据采集要求

每个 TV 保存一份带时间、数据库、代码提交和 Provider 配置摘要的运行记录。Agent 测试还须有：

1. 发送前 UI Provider/模型/两工具选择、Thread ID 与 `tool_ids`；能取得时保存脱敏后的实际请求 Tool Schema、响应与 finish/call 状态。
2. 用户原始输入、完整连续消息序列、Agent 回答、每次 Retriever/Office 调用参数和原始结果；保留必要时序，避免只用总结替代调用证据。
3. Oracle 独立结果：模型/字段/关系、用户条件到 Domain 映射、当前用户可见身份集、每页/父子关系、聚合期望值；密封技术答案，不复制进 Agent 对话。
4. 文件/生命周期：handoff 收据与摘要、Candidate 状态、Current/version/revision、最终附件 SHA 和可读性；记录 E01-AUTO、E04 受控测试用户经 UI Accept/Finalize 的证据，以及 E01-HVR 真实用户的人工审阅和确认。其他 TV 不要求 Accept。每层 SHA 分别命名，不能混用。
5. 状态：能力结果 PASS/FAIL/BLOCKED；未运行子步骤 NOT REACHED/NOT RUN；候选能力 INCONCLUSIVE 时说明缺少的决定/证据。失败原始记录不覆盖，只追加复测。

真实 Provider 请求可能含测试业务数据。保存和展示前遵守项目本地证据管理要求；必要时脱敏个人数据，但不得破坏 ID、关系和数值核验能力。

## 12. 后续候选方案 Spike（与能力 TV 分开）

以下 Spike 不是五组现有能力 TV，不作为 A–E 执行的前置，也不计入能力 TV 的 PASS/FAIL。仅在相关基线事实和失败证据齐备、负责人另行授权最小原型后执行；Spike 未运行不阻断其他现有能力 TV，也不能把现有系统行为写成已验证候选能力。

| Spike ID | 问题 / 方案 | 最小对照方法 | 判定依据与边界 |
|---|---|---|---|
| SPK-M4-B01 | A：增强通用 Registry/语义候选发现；B：可配置业务名称、别名与模型映射，哪种更适合？ | 复用 B01 的盲测集，同 Provider/模型/权限比较中文/英文、短/长句、单复数/同义表达、歧义和多模型类别；分别记录 Top-k 召回/误报、正确最终选择率、稳定性、延迟/调用成本、维护成本/配置覆盖。 | 试验前由评审登记阈值；不硬编码业务模型、不把技术答案注入 Agent、不新增公开 Registry Tool。两方案均测或说明未测，不预设胜者；均不达阈值时不推荐。 |
| SPK-M4-C01 | 是否按 operation 分离参数 Schema，并对 `search(query=...)` 明确拒绝而兼容旧 search？ | 对 `search+query`、`discover+query`、operation 缺省旧 search 分别检查 Provider Schema、实际 Tool Execute、ORM 有无查询及稳定错误；真实 Provider Tool Calling 与当前 C01/RCA 证据对照。 | 只验证下游现有 Retriever 扩展可行性；保持单一工具、旧调用和 ORM 权限。不修改代码/Schema 直到另行授权。 |
| SPK-M4-D01 | Odoo 数据误路由到 M2 `create` 时，工具说明/Agent 路由引导、Schema 区分或通用服务端 guard 哪个最有效且兼容？ | 同一盲测请求集上比较最小隔离候选；同时保留合法空白 `create` 正向控制和数据导出 `export_records` 正向控制，观察误拒绝、漏拦截及 Candidate/Current 状态。 | 不把 M2 的 fileless direct-V1 合法路径改成 M3 门禁；不要求人工 Accept（由 E01 承担）；不得在本 Spike 选型前冻结实现。 |
| SPK-M4-OBS-01（条件） | 若现有日志无法证明 Provider 是否收到工具，是否有只读、合规的请求 Schema 观测方式？ | 先盘点现有日志/调用记录；仅在确有缺口时评估最小只读证据采集，不输出密钥或敏感请求内容。 | 没有批准的观测方式时，A01 对该次请求保持 `UNKNOWN/BLOCKED`，不得把猜测改成模型自主不调用。 |

D02/E06/E07 的故障注入属于测试准备，不是产品候选 Spike；只有查明现有安全测试 seam 不可用且确需新增 hook 时，另行申请专门测试 Spike。

## 13. 阶段完成标准

1. **工具与发现阶段（A/B）：** A01 有效运行均分类；B01～B03 的现有能力 TV 有各自结果。候选 SPK-M4-B01 可独立标未授权/未运行，不作为 A/B 能力 TV 的门禁。
2. **查询阶段（C）：** C01 记录当前 Schema/执行事实及复用的旧调用兼容证据；C02 有条件映射、记录身份、分页终止和 Oracle 比对，并区分契约与 Agent 规划问题。SPK-M4-C01 与现有能力 TV 分开报告。
3. **Office 阶段（D）：** D01 验证合法 M2 空白创建与 M3 数据导出的当前路由；D02 对无数据、部分/失败和 Agent 可见结果有结论，或明确指出因无安全 fault seam 阻断。SPK-M4-D01 不作为现有路由 TV 前置。
4. **完整链阶段（E）：** 分开报告 E01-AUTO 与 E01-HVR。E01-AUTO 的 3 个独立 Thread 使用受控测试用户经实际 Odoo UI 完成 Accept/Finalize；E04 也须通过该业务 UI 流程证明新 Current 生效及旧版保留。E01-HVR 由真实用户在一个自动化通过的代表性任务中审阅并亲自 Accept/Finalize。HVR 未完成不阻断自动化 TV 的执行或结果记录，但 E01 完整最终验收结论须待 AUTO 与 HVR 两层均有结果。E2E PASS 必须证明业务任务完成且结果正确。E02/E03/E05/E06/E07 依据各自目标及有效隔离前置独立判定，不要求人工 Accept；E05/E06/E07 作为 STD-02 的独立能力目标分别报告。
5. 每项适用 TV 有原始证据和状态；全部 FAIL/未触达/被阻断项如实保留。不得以调用工具、生成文件或“计划覆盖完整”代替业务结果正确，不得将旧 TV-01～20 改成 PASS。
6. 阶段报告只在所有已批准能力 TV 有结果或具体阻断原因后形成；候选 Spike 单独报告授权状态、测量结果、适用边界及未验证项。

完成本计划不代表 M4 技术设计已确定，也不自动授权候选原型、功能实施或 M4 TDD。下一步为负责人评审本计划及其待决事项。

## 14. 未决问题与待用户批准

1. 是否批准本计划及各 TV 的执行顺序/重复数；本轮不预设批准。
2. A/B 候选方案对照前，需评审确定模型发现的最低召回/误报/稳定性阈值；当前没有足够业务依据替负责人设定阈值。该 Spike 独立于现有能力 TV。
3. A/B 最小原型、Office 路由候选对照及 D02/E06/E07 所需的测试故障注入是否可另行授权；若需要代码、Prompt 或配置修改，需独立明确授权后才能开始，不能由计划默示许可，也不阻断不依赖该 Spike 的 TV。
4. Provider 请求 Tool Schema 的可审计性：若现有日志/接口不可读取，是否由负责人接受“工具传递状态 UNKNOWN”，还是另行批准只读采集能力。没有请求证据时不得把未调用归于模型。
5. 可选的第二业务模型类别和具有有效父子关系的数据集，须由 Oracle 在执行前从当前开发库确认；如不可用，记录泛化范围受限，不硬编码仓库模型或改变 Agent 输入。
6. Formula 结果的验收需在每项用例预先说明“必须是 Excel 公式”还是“允许静态计算值”；E02 明确要求公式的子场景必须检查公式表达式，不能只看显示数值。

## 15. 自检

- **RCA 未确认项：** RCA-004/006 仍为 INCONCLUSIVE，RCA-007/008 仍为 NOT REACHED；对应 B03/E03/E02/E04 设计了有效前置输入，没有把假设写成事实。
- **根因与假设：** 仅把 RCA 汇总已确认的行为写为事实；语义搜索、映射、路由护栏和 Agent 自主规划写为待测候选，不预选原因或方案。
- **Office Agent Standard：** STD-01/02/03 已从项目认知文件映射至 A–E；任务规划、自检、失败恢复分别有 E05/E06/E07，不与业务结果正确性混为一项。
- **设计决策支持：** 现有能力 TV 独立于 Discovery、参数 Schema、Office 路由候选 Spike；C 分层定位契约/规划/ORM/采集；E 支持动态规划，分别验证自动化 E2E、最终用户 HVR、Hosted CI、连续修改和新旧版本生命周期，可支持后续评审。
- **验收边界：** A01 将证据分类与工具正确传递分别判定；B03 允许只读技术探索，但实质业务歧义必须澄清；E05 评价动态规划而非预设固定调用序列；E07 按只读与写操作区分恢复策略；E01 将自动化 Accept/Finalize 与真实用户 HVR 分层报告。
- **M2/M3 兼容性：** 保留 M2 fileless create、M3 `export_records`、Hosted CI Route B、Candidate/Accept/Finalize、ACL/Record Rules、Current/SHA/旧版本；不把部分验证等级当成部分数据或确认授权。
- **未提前进入 TDD/实施：** 本文定义问题、前置、步骤和证据，不确定产品架构、接口扩展、服务端拦截或 Prompt 改造；需要代码的候选 TV 均标为另行授权的 Spike。

## 16. 变更记录

| 版本 | 状态 | 说明 |
|---|---|---|
| v0.1 | Draft | 首次起草；按用户补充的 STD-01～03 增加项目认知文件与能力覆盖矩阵，新增规划/自检/失败恢复验证目标，分离能力 TV 与候选 Spike，收窄人工 Accept 范围并强化业务结果验收标准；待评审，不执行、不冻结。 |
| v0.2 | Frozen | 按评审意见拆分 E01 自动化 E2E 与最终 HVR；允许 B03 只读探索并按业务歧义澄清；将 E05 改为动态规划验收；按操作副作用分类 E07 恢复策略；分离 A01 证据分类与正确传递判定；补充 E04 Accept/Finalize 后新 Current 生效、旧版本可追溯的断言。2026-11-17 经用户批准冻结。 |
