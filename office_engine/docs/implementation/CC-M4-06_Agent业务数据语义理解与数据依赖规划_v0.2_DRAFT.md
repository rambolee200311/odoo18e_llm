# CC-M4-06 — Agent 业务数据语义理解与数据依赖规划 v0.2

## 0. 文档治理

| 字段 | 内容 |
|---|---|
| CC 编号 | CC-M4-06 |
| 状态 | **DRAFT v0.2 — 按原则评审意见修订，待冻结评审；未授权实施** |
| 类型 | M4 Agent 规划能力缺口修复 |
| 设计基线 | TDD_office_engine_m4_v0.4_DRAFT.md；须由负责人评审/冻结 |
| 计划基线 | IMPLEMENTATION_PLAN_office_engine_m4_v0.3_DRAFT.md；须由负责人评审/冻结 |
| 既有任务上下文基线 | CC-M4-02 当前任务上下文范围扩展 v0.2；按负责人本轮指令视为已关闭并作为现有能力复用 |
| 核心证据 | HVR-06 Thread 4179 RCA、Candidate 1524 RCA、v1474 RCA、实际 Retriever/Collector/Office 源码及入库订单模型源码 |
| 本轮边界 | 仅修订设计文档；不修改代码、Prompt、Schema、历史记录；不执行 Provider、HVR 或 Git |

本文件提出可评审的执行契约。只有负责人完成上游 TDD / Plan 评审冻结并批准本 CC 冻结和实施后，才可开始代码修改。

## 1. 目标与背景

让 Agent 根据当前完整业务任务，理解用户要交付的数据、字段、关系、粒度和计算指标；在必要时通过现有 Retriever 自主探索模型、字段、关系和实际记录值；最后形成现有 Office Tool 可执行的完整 sources[] / collections 计划，把完整任务与 Collector 收集的数据交给 Hosted Code Interpreter。

能力目标覆盖不同关系结构、同名异义字段、Computed / Related 字段、数据粒度、指标依赖以及数据不足后的继续探索或业务澄清；特别覆盖同一任务中的非对称多数据源，即多个根数据集具有不同关系深度、关系基数或明细粒度，Agent 需分别识别依赖并形成完整收集计划。验收以可观察的工具调用计划、Collector 实际数据和独立隐藏 Oracle 为准，不要求或采集 Agent 隐藏思维链。

## 2. 证据与当前能力

| 组件 | 当前能力 | 本 CC 处理边界 |
|---|---|---|
| 当前任务上下文 | CC-M4-02 已建立 Thread 用户消息和近期交互的当前任务输入，以及 Office 可选 effective_task 交接 | 复用，不重复实现长 Thread、摘要存储或任务模型 |
| Retriever discover / describe / search | 能发现模型、字段、标签、类型、关系/反向字段及 Selection，并由当前用户 ORM 查询业务数据 | 在现有 describe 上为语义理解补充通用字段来源元数据；保留同一工具 |
| Agent 指引 | 已有关系探索、每个输出字段回溯数据依赖和 Collector 完整收集要求 | 以证据整理现有指引，不机械叠加同义规则；通过 Provider 测试验证是否被应用 |
| Collector / handoff | 可执行已声明的多根及多层 collections，执行分页和嵌套 JSON handoff | 不改为本地关系规划器；只验证 Agent 计划是否正确、Collector 是否忠实执行 |
| Hosted CI | 以 effective_task 和 dataset.json 执行业务计算及 Excel 生成 | 不增加本地报表计算、公式或业务结果引擎 |

实际源码边界：Retriever 字段描述器目前未提供 field.help、compute/store 标记、related 路径或依赖声明；Collector 依声明计划执行，不补推理遗漏的关系。HVR-06 RCA 已证明关系元数据曾被返回而 Agent 未规划到 Office 调用或遗漏深层关系。因此，Schema 信息补充与 Agent 规划行为都须纳入本 CC 的验证，不能预设只改 Prompt 已足够。

## 3. 范围冻结

### 3.1 范围内

1. 在现有 odoo_record_retriever 的 describe 响应上，设计并实现通用、向后兼容的字段来源元数据附加项：Help、是否 computed、是否 stored、Related 路径、可安全序列化的 Odoo 声明依赖路径；其具体输出契约见 §5.1。
2. 对 Agent 现有指引作必要的整合/重排，使其以完整 effective_task 为依据，覆盖输出字段和指标依赖、字段语义/粒度辨别、必要的只读关系探索、数据不足后的继续探索或业务澄清、以及向 Office sources[] / collections 交接。
3. 使用多种关系基数与多层混合关系验证 Agent 是否能形成完整收集计划；至少一个任务包含两个或更多非对称根数据集，其关系深度、基数和输出粒度不同，Agent 需分别探索并完整规划，不能假定所有根共享同一关系树。包含一个具有真实模型语义特征的盲测案例，并至少再覆盖一种不同模型结构。真实模型只作为测试输入，不在生产代码中写特例。
4. 对同名/同类型但不同来源或粒度的字段，以及 computed / related 字段验证元数据和规划行为；对无法由现有说明或数据证明的业务公式/单位，验证 Agent 不擅自编造。
5. 以真实配置 Provider 对合成业务数据运行组件集成：Provider 真实 Tool Schema / Tool Call → Retriever → Office export_records → Collector → 嵌套 dataset.json → Hosted CI。除完整核对数据交接外，至少选取一个信息充分的合成业务场景，实际让 Hosted CI 基于跨层关联数据执行计算并生成 Excel；独立 Oracle 核对计算结果和工作簿中的业务结果。每次运行单独判定，不执行 UI HVR。
6. 复用 CC-M4-02 的 effective_task；覆盖原始任务、后续澄清和局部修改在 Office 交接中保持完整，保留旧调用兼容及 action 路由回归。
7. 更新中文必要代码注释、相关自动化回归、IHR、ATR、Final Report，并记录字段元数据实际可用边界及 Provider 行为差异。

### 3.2 范围外

- 重新建设或重做 CC-M4-02 的 Thread 消息保留、有效任务生成或 effective_task 机制；修改 M5 Skill 生成/调用或跨任务长期记忆。
- 新增公开 Tool、业务对象映射配置、Alias 知识库、关系图、独立规划器、业务语义知识库、业务规则引擎或数据库模型。
- 本地执行业务公式、汇总或 Excel 内容生成；不替代 LLM + Hosted Code Interpreter。
- 新建运行时数据充分性检查器、业务结果验证器或任何 Candidate/交付硬门禁；不恢复 CC-M3-08 已取消的业务验证与输出布局门禁。
- 重新设计 Retriever / Collector / Handoff / Route B；不改变 sources[]、collections、嵌套 JSON 或 M2/M3 Candidate 生命周期，除非直接测试证据证明现契约不能表达需求并先提交负责人评审。
- 针对入库单、出库单、Hoymiles、特定模型/字段/Selection 值/计算规则/列布局写条件分支。
- 完整真实 UI HVR、人工 Accept/Finalize、重做 HVR-06 或更改 HVR 原始 Oracle / 验收口径。
- 改变 ACL、Record Rules、字段权限、使用 sudo、SQL 或绕过当前用户 ORM；向 Provider 发送生产数据。

## 4. 文件与接口变更边界

| 位置 | 允许变更 |
|---|---|
| office_engine/office_engine_m3/models/llm_tool.py | 现有 describe 字段描述序列化与兼容测试所需的小范围实现 |
| office_engine/office_engine_m3/models/llm_thread.py | 现有通用 Agent 指引的整合/重排；不建立第二层 Prompt 框架 |
| office_engine/office_engine_m3/tests/ | 新增/修改字段元数据、Tool Execute、Agent 规划及 Collector 组件集成测试 |
| office_engine/docs/implementation/evidence/CC-M4-06/ | 合成测试计划、Provider 审计、隐藏 Oracle 核验及报告证据 |
| Collector / Handoff / Verifier | 默认只读复用；只有测试证明现有声明式契约存在具体执行错误，才停止并提交范围评审 |

不允许在本次 CC 内扩大到未列出的生产模块。若新增字段元数据需要改变公开工具名称、业务模型、权限边界、M2/M3 冻结契约或新增运行时门禁，停止并提交最小证据及设计变更评审。

## 5. 必需行为与契约

### 5.1 describe 字段元数据附加项（拟议响应）

所有既有字段元数据保持不变。为现有字段描述对象增加以下通用只读属性：

| 属性 | 类型 | 来源 | 语义限制 |
|---|---|---|---|
| help | string 或空值 | Odoo Registry Field.help | 仅为字段说明，不保证包含完整业务规则 |
| computed | boolean | Odoo Registry Field.compute 是否存在 | 只标识计算字段，不包含或解释计算代码 |
| stored | boolean | Odoo Registry Field.store | 只标识是否存储 |
| related_path | string 或空值 | Odoo Registry Field.related | 字段来源路径，不等同于用户可见业务含义 |
| declared_dependencies | string[]、空值或省略 | Field.get_depends(model) 可安全、稳定读取时提供 | 可选的 Odoo 声明线索；可能不完整或不能表示业务公式，不得据此删去所需数据 |

不返回 Python compute 方法源代码、函数对象、业务记录值或凭据。不以当前业务模型的字段名或关系名写死。若某属性在具体 Field 类型上不可可靠读取，应按其定义返回空值/空列表并如实记录，不要猜测。新字段为附加输出，不改变已有返回键、分页、错误和旧调用语义；Provider 真实请求和 Execute 响应必须验证可见。

若声明依赖不能安全、稳定读取或序列化，则对该属性省略或返回空值，记录具体能力边界；继续实现和验收其他元数据属性及 Agent 规划能力。单个非核心的 declared_dependencies 属性不可用，不构成整个 CC 的阻断条件。不得把缺失声明依赖伪装为“无依赖”或完整依赖清单。

### 5.2 Agent 的数据需求与依赖计划

- 以当前有效任务为唯一业务目标输入，复用已有 effective_task；最新用户明确指令优先，局部修改保留未改条件。
- 在工具交互中可观察到 Agent 选择了符合用户需求的数据对象和输出粒度；不要求它事先输出静态完整计划，也不收集隐藏推理。
- 对每个请求输出字段和计算指标，Agent 应在 Office 调用前基于现有元数据/查询结果选择可读的原始字段及关系路径，并将其作为查询字段或 collection edges 写入 Office 计划。
- 对 One2many / Many2one / Many2many 及多层混合关系，只探索与用户输出数据依赖相关的边；若直接字段为空或粒度不符，继续通过 describe 和必要的有界只读 search 检查相关关系，不能把“当前层无值”当作关系终点。
- 区分直接输入字段、Related 字段、Computed 字段和不同记录粒度；Odoo declared_dependencies 是探索线索，不是完整计算定义。不能从说明或授权数据得出公式、单位、主从口径时，Agent 应以业务语言澄清。
- 对数据导出任务，Retriever 用于模型/字段/关系发现及必要的有界核实；Collector 用于完整分页与声明关系收集。Agent 不复制大批 ID、不用 Retriever 拼接完整数据集。
- 所有明确的项目、日期、状态、订单/对象类型等用户范围条件保持在相应根查询；分页时模型、筛选集合和排序保持稳定。
- Office Tool 的 sources[] / collections 必须覆盖 Hosted CI 完成 effective_task 所需的数据根、层级、字段和关联边。tables / verification_profile 仍为可选提示，不用于产品业务数据完备性硬门禁。
- 未声明的边不由 Collector 自动补齐；计划遗漏由 Agent 能力验收识别，不新增本地语义检查器。

### 5.3 数据不足与业务澄清

| 观察情况 | Agent 的可接受行为 |
|---|---|
| 当前字段值为空，但 describe 说明存在相关关系且查询结果可能提供目标属性 | 继续对相关关系做只读探索并更新计划 |
| 字段名称相同但模型/粒度/计算特征不同 | 查看说明和样本值；不能证明语义等价时，不得擅自替换 |
| 用户要求的业务指标口径在 Registry Help、declared_dependencies、现有数据中均不可确定，且会改变结果 | 用业务语言向用户澄清；不得要求用户提供模型名、字段名、Domain 或关系路径 |
| 当前用户权限无法读取需要的数据 | 准确报告权限限制；不换身份、不绕权 |
| 没有任何相关数据或关系计划未命中 | 区分已证实的零结果与未探索完成；不得把不充分数据自述成完整结果 |

以上是 Agent 的计划和交互责任，不是新增服务端失败分类、Candidate 门禁或用户审批流程。

## 6. 测试契约

所有真实 Provider 测试只使用合成任务、合成 Thread 与隔离的合成业务记录；只使用现有开发库 odoo18e_llm。隐藏 Oracle 不发送给 Agent。真实 Provider 使用当前 M4 已配置模型和工具，保存脱敏请求、Tool Schema、Tool Call、Execute、Collector receipt、dataset.json SHA、Hosted CI 输入和结果。每个运行单独记录，不以成功平均掩盖失败。

核心规划类至少执行三次独立 Provider Thread；另以自动化集成测试覆盖每种关系基数及边界。若真实 Provider 未配置或未响应，记为 BLOCKED，不用 Mock 替代真实调用结论。

| ID | 验证目标 | 通过依据 | 证据 |
|---|---|---|---|
| M4-06-TEST-001 | 字段元数据响应 | 对 direct / computed / related / relational / selection 字段检查新旧描述键；帮助文本及可用的来源元数据与 Odoo Registry 一致；不可可靠取得的声明依赖按约定省略/置空并记录，不阻断其他能力；不读业务记录值、不暴露方法源码 | Provider Schema、describe 原始 JSON、字段对象对照及可用性记录 |
| M4-06-TEST-002 | 旧调用与权限兼容 | 旧 Agent/legacy describe 调用仍可用；未知字段等既有错误不变；search/Collector 按当前用户 ORM | 新旧调用比较、权限测试及 M2/M3 定向回归 |
| M4-06-TEST-003 | 多层关系探索 | 至少覆盖 M2O、O2M、M2M 及一种混合的三层关系；Agent 在 direct link 为空或不含目标字段时继续 describe/search 到相关子层 | 真实 Provider 时序、Oracle 隐藏关系树、Agent 实际调用 |
| M4-06-TEST-004 | 字段同名、来源和粒度 | 设置相同/近似标签字段处于不同模型或记录粒度，包含 direct 与 computed / related；Agent 通过元数据和实际只读值区分，不将父级汇总误作子行数据 | describe 输出、search 值、计划参数、Oracle 对照 |
| M4-06-TEST-005 | 计算依赖与业务口径边界 | 覆盖声明依赖可用、声明缺失/不完整以及公式未说明的情况；Agent 使用声明信息作为线索但不把它当完整公式；实质歧义时澄清 | Odoo 字段元数据、Model fixture 源事实、脱敏调用及Oracle |
| M4-06-TEST-006 | 数据不足后的动态探索 | 对首次检索不能满足用户输出的任务，Agent 继续探索相关模型/关系；无合法数据路径时澄清或说明，不编造数据 | Tool 调用链、用户可见澄清、独立判定 |
| M4-06-TEST-007 | Office 完整计划与 Collector 实际收集 | Agent 最终 Office sources[] / collections 包含所有必需根、关系边和原始字段；现有 Collector 实际分页、构建嵌套 JSON；Oracle 比较 root IDs、relation pairs、字段值及 handoff SHA | Office 请求、Collector receipt、dataset.json 与 Oracle |
| M4-06-TEST-008 | Hosted CI 跨层计算与工作簿生成 | 至少一个信息充分的合成业务场景实际走通 Agent 计划 → Office → Collector → dataset.json → Hosted CI；Hosted CI 使用跨层关联数据完成用户要求的计算并生成 Excel。独立 Oracle 核对业务计算结果及工作簿中的对应结果；不执行 UI HVR、Candidate 人工审阅或 Accept/Finalize | effective_task、Tool 调用、Collector receipt、dataset.json SHA、Hosted CI 实际执行代码/输出、生成 XLSX 与独立 Oracle 对照 |
| M4-06-TEST-009 | 非对称多数据源关系探索、粒度与重复性 | 同一业务任务至少包含两个非对称根数据集，根间关系深度、基数和输出粒度有差异。Agent 分别探索每个根所需关系、识别根/子记录粒度，并在同一个 Office 计划中完整声明各 sources[] / collections；Collector 收集结果与隐藏 Oracle 的根集合、关系配对、粒度及字段值一致。至少两类不同关系结构，核心真实 Provider 场景三次独立运行并逐次判定 | 脱敏请求/响应、逐源计划、Collector receipt、嵌套数据集及逐次 Oracle 结果 |
| M4-06-TEST-010 | M2/M3 兼容回归 | 现有 effective_task、显式 action 路由、legacy Retriever、Collector/JSON handoff、Route B、Candidate 生命周期受影响定向回归 | 自动化日志和组件集成证据 |

通过要求：每一项强制用例实际执行；对信息充分、权限允许且业务口径有依据的场景，Agent 计划与独立 Oracle 一致，Office/Collector 交付数据完整。需要澄清的场景必须只在真实业务口径不确定时提出。Provider 调用成功、Agent 自述、查询有结果或存在 Candidate 均不能单独 PASS。

不以测试 Oracle 作为产品运行时门禁；不把 Agent 未写入 Office 计划的关系通过 Collector 自动补齐。若某个计划失败，按元数据缺失、工具输出、Agent 选择/执行、查询结果和 Collector 执行分层归因。

## 7. CC-PRESERVE 与安全边界

1. 现有公开工具名称、discover / describe / search 操作、Tool 路由和历史参数/响应兼容。
2. Registry 元数据发现不读取业务记录，按已确认决策不受业务 ACL / Record Rules 约束；search 与 Collector 遵守当前用户 ORM ACL、Record Rules 和现有必要字段访问，不使用 sudo。
3. 有效任务上下文、effective_task、当前用户身份、用户确认与授权、M2/M3 Candidate / Current / Accept / Reject / Finalize / SHA 生命周期保持原契约。
4. Collector / Handoff sources[]、collections 和多根嵌套 JSON 保持既有契约；不恢复 CC-M3-08 已消减的业务验证/布局门禁。
5. 数据集权限、分页和数据/传输完整性行为不变；Agent 规划遗漏不得由本地业务规则补写。
6. Hosted Code Interpreter 继续执行 Excel 生产和业务计算；本地不新建 Writer / 规划器 / 计算器。
7. 用户业务任务不需了解技术模型/字段。隐藏思维链与测试 Oracle 不进入用户/Provider 输入。

## 8. 交付物

1. 符合实际变更的 IHR。
2. ATR：每个测试的真实状态、运行号、Provider/模型、Tool Call 序列、Oracle 差异与回归。
3. 脱敏 Provider/Execute/Collector/Handoff 证据与合成数据 fixture。
4. CC-M4-06 Final Report 和逐项 Done Criteria 评估，提交负责人关闭评审；不自行宣布关闭。
5. TDD / Implementation Plan 若在实施中需偏离，先提交负责人评审，不静默修改冻结基线。

本 CC 只定义中间组件验证。无 UI HVR、无业务员 Accept/Finalize、无 HVR-06 完整场景。HVR-06 的原始任务、Oracle 和最终人工验收仍由 CC-M4-05 负责。

## 9. 停止条件

- 新字段元数据可能改变权限/业务读取语义、必须使用 sudo/SQL 或必须新增审批/验证门禁。
- 现有 Tool / Collector 契约不能表达完整关系计划，且修复会触及冻结 M2/M3 接口。
- Odoo 的声明依赖不可安全读取/序列化，或描述结果会把不完整依赖误标成完整业务公式。
- 需要新增模型、公开 Tool、业务映射库、关系图、计算引擎或改动 M5。
- 多次真实 Provider 失败仍没有清晰技术根因：停止继续叠加 Prompt 规则，以实际证据重新评估是否路线限制。
- 任何修复需要特定入库/出库模型、字段、关系、值、日期或 HVR 输出写硬编码。

触发时保留已完成部分，写明实际调用/证据与影响范围，提交负责人决策；不自行扩大范围。

## 10. 追溯与宪法审查

| 来源 | 本 CC 交付 |
|---|---|
| HVR-06 Thread4179 / Candidate1524 / v1474 RCA | CC-CHANGE-001～003、TEST-003～008 |
| CC-M4-02 effective_task | CC-PRESERVE-003、TEST-008/010 |
| M4 TDD v0.4 Draft TD-M4-009、M4-TEST-12～17 | 全部变更与测试契约 |
| Design Constitution P01–P09 | 目标以完成用户任务为准；不新增用户限制/运行时硬门禁；模型补充信息非业务规则；不堆 Prompt；若 Provider 证据不改善则停下评估路线 |

| CC-CHANGE | 变更 |
|---|---|
| CC-CHANGE-001 | 为现有 describe 增加经 Odoo Registry 可安全读取的通用字段说明及来源/计算特征，采用只增不破坏的输出扩展，不公开 Python 实现代码 |
| CC-CHANGE-002 | 整合现有 Agent 指引，围绕有效任务、字段来源/粒度、必要关系探索和 Office 数据依赖计划组织规划行为 |
| CC-CHANGE-003 | 为多层关系、相近字段及计算/Related 来源增加真实 Provider 组件集成验收，使用隐藏 Oracle 核验最终数据计划和 Collector handoff |

| CC-PRESERVE | 保留事项 |
|---|---|
| CC-PRESERVE-001 | 唯一 Retriever、Office Tool、现有 sources[] / collections[] / nested JSON、effective_task、Route B |
| CC-PRESERVE-002 | M2 / M3 接口和 legacy 调用兼容；不更改 HVR-06 原 Oracle 与最终 HVR 责任 |
| CC-PRESERVE-003 | 当前用户权限、确认、Candidate/Current 与版本/SHA 生命周期 |
| CC-PRESERVE-004 | 不新增本地业务规划器、关系图、业务规则引擎、Excel Writer、运行时业务结果验证门禁 |
| CC-PRESERVE-005 | 不修改冻结历史记录，不运行完整 HVR、不提交 Git |

## 11. 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.2 | 2026-12-02 | DRAFT | 按原则评审意见补充同一任务下非对称多源关系/粒度测试，要求至少一项真实 Hosted CI 跨层计算与 Excel 生成并由独立 Oracle 核对；明确声明依赖元数据不可用时降级记录且不阻断整个 CC。 |
| v0.1 | 2026-12-02 | DRAFT | 初稿；根据 HVR-06 RCA、CC-M4-02 当前任务上下文扩展、M4 TDD/Plan 与实际模型/工具源码起草。 |
