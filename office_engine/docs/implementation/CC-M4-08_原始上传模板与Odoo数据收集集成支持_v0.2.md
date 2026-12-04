# CC-M4-08 — 原始上传模板与 Odoo 数据收集的集成支持 v0.2

**状态：** **CLOSED — 负责人接受组件验收并批准关闭，2026-12-03。冻结技术基线仍为 v0.2。**  
**阶段：** M4 Office Route B / M3 Collector 集成  
**实施授权：** 负责人批准 v0.2 冻结并授权实施、必要自动化回归、一次真实 Provider + Hosted CI 组件集成及随后在 CC-M4-05 内继续 HVR-07。优先使用 GPT-6 Luna，必要时改用 GPT-6 Sol。不得提交 Git。  
**依据：** Office Engine Design Constitution v1.1；冻结 M3 TDD v0.12、M3 Implementation Plan v0.8、M4 TDD v0.6、M4 Implementation Plan v0.5；CC-M3-06 v0.2；CC-M4-05 v0.2；HVR-07 Thread 5724 实际执行记录。

| 版本 | 状态 | 变更 |
|---|---|---|
| v0.1 | 历史 Draft | 定义未版本化上传模板与 M3 完整数据导出的集成方向。 |
| v0.2 | FROZEN — 负责人批准并授权实施，2026-12-03 | 确定 `workbook_source="upload"`，复用 M2 原始上传解析与 initial Candidate；统一 M2/M3 Tool Schema 和 Prompt 的动作/来源语义；合并 Provider + Hosted CI 组件集成验收；同步版本化更新 TDD 与 Plan。 |

## 1. 背景与问题证据

HVR-07 的业务任务是读取 Odoo 出库订单并填写用户上传的 CMR XLSX 模板。Thread 5724 的实际轨迹确认：Agent 已提交订单查询、关联 collections 与输出计划，但第一次 `office` 调用以 `action=export_records, workbook_source=current` 进入工具后，因上传件还不是已接受、已版本化的 Current 而被拒绝；Collector 未运行。Agent 随后改用 `action=create`，没有传入数据计划，也无法继续使用上传模板。最终没有 Collector 数据、Hosted Code Interpreter 调用、Candidate 或输出文件。

这是工作簿来源和数据收集入口之间的能力断层，不是已证实的 Retriever、Collector、Hosted CI 或 CMR 字段映射故障。

| 已确认事实 | 证据位置 |
|---|---|
| `export_records` 当前只接受 `workbook_source` 为 `new` 或 `current`；`current` 在 Collector 前解析已接受的 Current。 | `office_engine/office_engine_m3/services/export_orchestrator.py`：`execute_export_records()` 中来源校验、`_resolve_current()` 与 `collect_export_dataset()` 的顺序。 |
| `new` 使用空白载体并建立 fileless Session，不能保留原上传模板。 | 同上，`workbook_source == "new"` 分支；`create_fileless_session()`。 |
| M2 编辑路径能解析 Thread 中未版本化的私有 XLSX 上传，并以该上传作为初始 Candidate 的输入；首个 Candidate 记录输入附件及 SHA，不自动 Accept。 | `office_engine/office_engine_m2/services/edit_orchestrator.py`：`_resolve_initial_source()`、`_initial_session()`；`office_engine/office_engine_m2/services/workbook_version_service.py`：`register_initial_candidate()`。 |
| M2 `edit` 可处理原始上传并消费同轮 Retriever 结果，但不执行 M3 Collector 的完整分页数据集收集；完整 Odoo 数据计划由 `export_records` 执行。 | `office_engine/office_engine_m2/services/edit_orchestrator.py`：`execute_candidate_edit()` 与 `_authorized_retriever_context()`；与 M3 `execute_export_records()` 对照。 |
| 该轮 14 次 Provider 请求有响应；Agent 两次 Office 调用均未成功进入 Candidate 生成，Hosted CI 和业务结果 Oracle 未触达。 | `office_engine/docs/implementation/evidence/CC-M4-07/HVR07_CMR/HVR07_CMR_Verification_Report.md` 及同目录 `provider_sdk_audit.jsonl`、`agent_run_trace.json`、`office_tool_receipts.json`。 |

Agent 将任务路由至 `export_records/current` 是实际观察；Schema / 指引将 `export_records` 描述为 Odoo 数据任务、`edit` 描述为不读取 Odoo 的工作簿编辑，可能增加混合任务的路由歧义，但单次运行不足以确认这是唯一原因。实现应提供明确的上传模板来源表达，不依赖 Agent 猜测或服务端依据可空参数推断路由。

## 2. 目标与成功结果

让 Agent 能在一次现有 `office` 工具调用中明确表达：使用当前 Thread 中授权的原始 XLSX 上传作为输入模板，同时按已规划的 Odoo 查询与关系计划调用 M3 Collector，之后把模板与完整数据分别交给 Hosted Code Interpreter，生成基于模板的 Candidate。

该能力适用于任意受支持的 XLSX 模板与 Odoo 模型，不包含 CMR 专用逻辑。Collector 仍负责完整数据读取、分页及关系组装；Hosted CI 仍负责业务计算与 Excel 生产。本地不新增 Excel Writer 或业务结果计算器。

## 3. 范围与职责

### 3.1 本 CC 范围

1. 扩展现有 `office` / `export_records` 契约，使 Agent 可明确选择“新建空白载体”“已接受的当前工作簿”或“Thread 中未版本化的原始上传模板”。`action` 仍唯一决定工具分发。
2. 将原始上传模板输入 M3 Collector → Handoff → Hosted CI 路径，并确保 Provider 实际获得原模板和完整数据文件。
3. 将生成文件登记为源于该上传模板的首个 M2 Candidate，保留输入附件、输入 SHA、输出附件和输出 SHA 的版本关联，并复用现有验证、用户 Accept/Reject、Current 与 Finalize 行为。
4. 统一 M2/M3 Tool Schema 与 Agent Prompt 对 `edit`、`export_records` 和工作簿来源的语义，删除互相矛盾的“无 Odoo 读取 / 无需上传”表述；显式 `action` 仍是唯一分发依据。
5. 合并 Hosted CI 文件生成与 Provider 链路验收，以一次真实 Provider + Hosted CI 集成同时覆盖 Schema、原始模板、Collector、文件 handoff、输出 Candidate 和 SHA。
6. 完成必要自动化与定向 M2/M3 回归，记录 IHR、ATR、Final Report。

### 3.2 职责边界

| 组件 | 职责 |
|---|---|
| Agent | 理解当前有效业务任务；确定 Odoo 查询、关联收集及输出计划；选择上传模板来源。 |
| Retriever | 按当前用户权限进行必要的模型发现、描述及只读核实。 |
| Collector | 依据 Agent 提交的计划完整收集、分页并组装关系数据。 |
| Office Handoff | 以独立文件交付原始模板与 `dataset.json`，保留各自身份和 SHA；不重复把完整业务数据塞入 `input_text`。 |
| Hosted Code Interpreter | 读取原模板及数据集，按任务生成/修改 Excel。 |
| M2 版本服务 | 将结果登记为基于原始上传的 initial Candidate；继续使用现有用户确认、Current 和 Finalize 契约。 |

### 3.3 不在范围内

- 新增公开 Tool、业务 ORM 模型、独立编排器、业务规划器、关系图引擎、Excel Writer 或本地业务计算引擎。
- 修改 Collector 的查询执行、分页、关系组装语义；修改嵌套 JSON 数据结构或多根 `sources[]` / `roots[]` 契约。
- 新增业务结果验证器、隐藏身份列、输出布局强制规则或其他运行时业务门禁；保留既有客观文件、安全、权限、SHA 与版本机制。
- CMR、特定模型/字段、模板坐标或业务规则专用代码；修改 Mapping 内容或 HVR-06 业务口径。
- 改变 Candidate、Accept/Reject、Current、Finalize 的状态语义及确认时机；取消用户确认或自动接受。
- M5/M6 规划、长期上下文架构、生产环境改造、SRS 修订及无关 TDD/Plan 改写。
- 在本 CC 内执行完整真实 UI HVR。HVR-07 复验仍归属 CC-M4-05 最终验收，不以本 CC 的组件级 PASS 冒充业务 HVR PASS。

## 4. 接口与处理契约

### 4.1 `office` 请求

在现有 `action=export_records` 请求中固定使用 `workbook_source="upload"` 表示原始上传模板。现有 `new` 与 `current` 语义保持不变；该来源不再由 Agent 或执行层另行猜测。

- `workbook_source="upload"` 表示复用 M2 `_resolve_initial_source()` / `_initial_session()` 解析当前 Thread 中当前用户可读的最新有效私有 XLSX 上传；不新建附件选择机制。它不是已接受的 Current。
- 上传来源只能用于显式 `action=export_records`。执行层不得从 `source_query`、`sources`、`tables` 或其他可空参数推断或改写 `action`。
- 旧调用保持兼容：已有 `new` / `current` 请求行为不变；非 `export_records` 动作传入 null 的既有行为不变；`action=edit` 即使收到可空 export 参数仍路由至 M2 edit。不得通过新增必填业务条件破坏旧调用。
- 找不到当前用户可访问的有效 XLSX 上传时，按现有工具错误返回；不得退化为空白新建，也不得把其他用户或 Thread 的附件作为来源。

### 4.2 数据与文件交接

1. 在开始 Provider 文件生成前解析并读取授权上传，保留原始字节、文件名/MIME 与 SHA；按现有附件权限检查执行，不使用 `sudo()`。
2. 执行 Agent 给出的 Collector 计划。单根/多根查询及嵌套关联继续遵循 CC-M3-06 的现有契约。
3. Hosted CI 输入中应能区分原始 XLSX 模板与 `dataset.json`：模板作为工作簿输入文件，数据作为独立数据文件；指令只引用必要文件和当前 `effective_task`。不得把完整 JSON 再复制进自然语言请求。
4. 记录 Provider 实际收到的输入文件标识及请求/响应关联；报告原始模板 SHA、handoff SHA、Candidate 输出 SHA。若 Provider 处理失败或执行状态不明确，遵守当前 M2/M3 的既有失败/indeterminate 处理，不自动产生 Current。

### 4.3 Candidate 与生命周期

- 对原始上传生成的第一份输出，复用 M2 已有初始上传 Session / `register_initial_candidate()` 的语义：Candidate 是 `initial`，无 Accepted Parent，`input_attachment_id` 与 `input_sha256` 指向原始上传；不得登记为 fileless create，也不得伪造已接受的版本。
- Candidate 的输出附件与 SHA 按现有版本服务存储和核对。现有 Candidate 文件有效性检查继续执行，不增加业务结果判断。
- 后续 Accept / Reject、Current 建立、Finalize 和下载完全遵循冻结 M2 契约。生成 Candidate 不等于已接受或正式交付。
- 如实施中发现现有 Session / initial Candidate 服务不能承载该调用组合，应在实施记录中指出最小适配点并保持状态契约不变；不得另建并行版本生命周期。

## 5. 验收范围与判定

本 CC 的测试目标是证明集成路径可用、输入和结果文件身份可追溯、既有行为兼容；不以 Agent 在某个真实业务任务中的语义正确率替代组件验收。

| ID | 验收项 | 通过依据 |
|---|---|---|
| M408-001 | Tool Schema 与明确路由 | `upload` 仅由显式 `action=export_records` 使用；`new/current` 行为和历史请求兼容；`action=edit` 不被 nullable export 参数改路由。 |
| M408-002 | 上传来源解析 | 同 Thread、当前用户的未版本化私有 XLSX 被选中，原始字节与 SHA 一致；缺失、不可读或非 XLSX 情况返回明确结果，不误用其他来源。 |
| M408-003 | Collector 与 Handoff | 使用合成 Odoo 数据实际经过 Collector；原始模板作为 Hosted CI workbook input，`dataset.json` 作为独立挂载文件；文件内容 / SHA 与本地 Handoff 回执一致，完整数据未重复内嵌于 `input_text`。该项通过自动化和执行轨迹验证，不单独重复真实 Provider 集成调用。 |
| M408-004 | 真实 Provider + Hosted CI 组件集成（合并原 M408-004 / M408-008） | 以一次真实调用覆盖实际 Provider Tool Schema、原始模板 + `dataset.json` 输入、Collector、Files API / `container.file_ids` handoff、Hosted CI 读取及 XLSX 输出、initial Candidate 登记、输入输出附件与 SHA。使用隔离合成 Odoo 数据和普通 XLSX 模板；完整保存请求、响应、文件引用、CI 执行证据、Candidate 与 SHA。测试不提供模型路径或字段答案，不要求本地计算业务结果。 |
| M408-005 | Candidate / 输入输出关联 | 输出作为 initial Candidate 登记，绑定正确输入附件及 SHA、输出附件及 SHA；生成过程不提前 Accept、Finalize 或改变 Current。 |
| M408-006 | 安全失败行为 | 上传来源不可用、Collector 失败、Provider/CI 失败、结果文件无效等受控场景下，不误用空白文件、不产生可接受的伪结果、不改变现有 Current；使用现有错误和文件状态语义，不新增门禁类别。 |
| M408-007 | M2/M3 兼容回归 | 覆盖 M2 原始上传 edit、fileless create、M3 export `new/current`、多根数据交付、Candidate 生命周期及 HVR-04 显式 edit 路由回归；不得重复不受影响的全量测试。 |

每项单独记录 `PASS / FAIL / BLOCKED / NOT REACHED`。Provider 请求构造成功不等于 Hosted CI 已收到文件；Tool Call 成功不等于 Candidate 已写入；Candidate 成功不等于业务 HVR 通过。未实际触达的环节标 `NOT REACHED`。

### 5.1 后续 HVR-07 复验

在本 CC 组件验收完成后，按 CC-M4-05 原有 HVR-07 使用模板 `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx` 重跑真实 UI 场景。保持已登记的 HVR-07 原始业务任务和验收标准不变，不向 Agent 注入 CMR 栏目映射、模型字段或数据答案。需要通过独立 Oracle、模板版式检查、Candidate/用户确认/Finalize/下载核验，才能将 HVR-07 判为 PASS。该复验属于 CC-M4-05 最终集成验收，不是本 CC 的组件级关闭条件，也不得改写 Thread 5724 历史 FAIL。

## 6. 变更范围与交付记录

允许的产品改动限于：M3 `office` Schema 对上传来源的表达、`export_records` 对原上传的来源解析及 M2 Session/initial Candidate 接入、M2/M3 Tool Schema 与 Prompt 的语义对齐、Hosted CI 文件 handoff 的必要衔接，以及对应测试。不得修改普通 Retriever/Collector 逻辑或扩大到一般编辑路由。

交付记录应包括：

- IHR：实施文件、调用链及与冻结设计的偏差。
- ATR：M408-001～007 的实际结果、精确受影响回归及每项证据位置。
- Final Report：输入模板 SHA、Collector/handoff 数据文件 SHA、Provider/Hosted CI 调用数与 Token（可取得时）、Candidate 输入/输出 SHA、生命周期状态及未完成项。
- 保留 Thread 5724 的原始失败证据，不改写历史验收结论。

本 v0.2 已冻结并授权 CC 范围内实施及组件验收，不授权扩大到 CMR 专用逻辑、M5/M6 或其他 CC。组件验收后立即继续 CC-M4-05 的原始 HVR-07；完整 HVR 结果不以本 CC 组件测试替代。不得提交 Git。

## 7. 设计宪法检查

| 原则 | 本 CC 的落实 |
|---|---|
| P01–P03 | 支持用户要求的“使用上传模板并结合 Odoo 数据”任务；保留用户对最终 Candidate 的业务决策权。 |
| P04–P05 | 复用现有文件权限、客观文件有效性与版本完整性；不增加业务语义验证或未经授权的交付门禁。 |
| P06 | Collector、文件 handoff 和 Provider 诊断对业务用户保持静默；只呈现必要进度、澄清、结果或失败。 |
| P07 | 结构化查询与关系数据由 Collector 确定性获取；业务计算及 Excel 写入继续交给 Hosted CI。 |
| P08 | 本 CC 依据 HVR-07 实际调用证据形成最小集成契约，不重复已完成的数据交付路线 TV。 |
| P09 | 若实现组合仍无法完成原始业务目标，应依据实际 Provider 输入/输出和组件回执重新判断路线或边界，不以不断增加局部校验代替分析。 |

## 8. 冻结与版本同步

M3 TDD v0.12、M3 Implementation Plan v0.8、M4 TDD v0.6、M4 Implementation Plan v0.5 同步记录本 CC。v0.1 作为历史 Draft 保留，不覆盖。M2 核心生命周期和 M2 TDD 冻结契约不变。

### 负责人关闭记录

2026-12-03，负责人接受 CC-M4-08 组件验收结果并批准关闭。关闭范围限于本 v0.2 的 M408-001～007、定向自动化回归及一次真实 GPT-6 Luna / Hosted CI 组件集成；按提交的 IHR、ATR 和 Final Report 记录结果。HVR-07 属于 CC-M4-05 的独立业务验收，仍为 FAIL：当前运行用户读取 `world.depot.outbound.order.pack.product` 被 ACL 拒绝，未生成 CMR Candidate。关闭 CC-M4-08 不代表 HVR-07 通过，也不改变其原始任务及验收标准。权限修正须由负责人另行确认；本次未改 ACL、未使用 `sudo()` 绕过。

