# CC-M4-05 — 最终集成与真实 UI 验收 v0.2

**状态：FROZEN — 项目负责人于 2026-11-23 批准冻结并授权实施。**

## 0. 文档信息

| 项目 | 内容 |
|---|---|
| Coding Contract | CC-M4-05 — 最终集成与真实 UI 验收 |
| 版本 | v0.2 Frozen |
| 阶段 | Office Engine M4 阶段 5 |
| 上游计划 | `IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md`，FROZEN |
| 上游设计 | `TDD_office_engine_m4_v0.2.md`，FROZEN WITH OPEN ITEMS |
| 前置 CC | CC-M4-01～04；逐项以 IHR / ATR / FR 为准，CC-M4-04 已于 2026-11-22 CLOSED |
| 模块 | Office Engine M2 / M3 现有路线；必要时可兼容修复已证实的框架内部缺陷 |
| 目标环境 | 仅现有开发环境及 `odoo.conf` 指定的 `odoo18e_llm`；不新建数据库、不访问生产环境 |
| Provider / 模型 | OpenAI GPT-5.6 Luna，`gpt-5.6-luna` |
| 公开工具 | 现有 `odoo_record_retriever` 与 `office`；发送前须确认 UI 选择、Thread `tool_ids`，并尽可能保存实际 Provider 请求 Schema |
| 验收类型 | 三类真实 Odoo UI → Agent → Retriever / Office → Excel → 用户 Accept → Finalize 场景；普通业务用户 HVR |
| 实施授权 | 已批准按本 CC 实施及验证；仅限本文范围、目标开发数据库和既定验收门禁。不得扩大至生产、其他数据库或未经批准的架构变更。 |

## 1. 目标

验证普通业务员仅用自然语言表达业务目标后，Agent 能在不依赖技术答案的情况下理解意图、发现业务对象与关系、动态规划并协同现有工具，生成并核验 Excel，正确处理多轮修改或纠正，最终通过真实 Odoo UI 将正确结果交付给用户。

**最终验收以业务任务完成且独立核对结果正确为准。** Provider / Tool 调用成功、Retriever 返回数据、Candidate 文件存在、文件可打开或 Agent 自述成功，均不能单独判 PASS。

## 2. 上游基线与追溯

| 来源 | 本 CC 适用要求 |
|---|---|
| Office Agent Standard STD-01～03 | 可靠发现与交付；通用意图理解、动态规划、工具协同、自检与失败恢复；普通业务员只用自然语言得到可验证的正确结果。 |
| M4 TDD v0.2 §§2、5、10、12 | Agent 自主完成任务；保留 M2 Route B + Hosted Code Interpreter；真实 UI E2E 的 PASS 依据为业务结果；上游失败不得记作下游 PASS。 |
| M4 TDD v0.2 §§6～9、13、16 | 最终消息可见；安全恢复、权限、数据/文件完整性、版本和确认边界；只使用获准开发环境与隔离数据。 |
| M4 TDD v0.2 M4-TEST-01～09 | 工具、模型、条件、路由、消息、动态计划、自检、恢复及 M2/M3 兼容均在整条真实路径中取证。 |
| M4 TDD v0.2 TD-M4-007 | 区分验证器发现差异、Agent 理解回执、Agent 后续决策；Oracle 答案不进入 Agent 上下文。 |
| Implementation Plan v0.1 §4 阶段 5、§7～8 | 三类独立业务任务均须通过真实 UI / Agent；真实业务用户审阅 Candidate 并实际 Accept / Finalize；检查最终文件、Oracle 和相关回归。 |
| CC-M4-01～04 与各自 FR | 保留已完成的发现、规划、失败恢复、聚合/公式验证基线；中间 CC 证据不能替代最终 HVR。 |
| M2 / M3 冻结基线 | 保留 legacy Retriever、M2 fileless create 与 Route B、M3 export、Candidate / Current、Accept / Reject / Finalize、附件、版本 lineage、SHA 及权限语义。具体状态含义和转换时机以适用的冻结 M2 TDD 及已批准的版本化修订为准；本 CC 只记录实际行为并对照该基线。 |

本 CC 不重写上游需求、TDD 或计划；如实施证据要求改变冻结契约，先暂停受影响部分并提交上游变更评审。

## 3. 范围

### 3.1 范围内

1. 使用真实 Odoo UI、真实 Agent、已绑定的两个现有工具及真实 OpenAI GPT-5.6 Luna Provider 完成三类独立任务。
2. 普通业务用户不提供模型名、技术字段名、Domain、工具名、关系路径、Excel 坐标或 Hosted Code Interpreter 参数；Agent 从 Registry / `describe` / 合法只读查询证据中自行发现和验证。
3. 由独立测试 Oracle 核对每一任务的业务约束、源记录身份、字段值、关系、汇总结果、最终 XLSX、Candidate / Current / 版本和 SHA。Oracle 对 Agent 隐藏。
4. 在真实 UI 中审阅 Candidate、执行人工 Accept 与 Finalize；核对 Current、历史版本与用户可下载文件。
5. 记录 Silent Retrieval、最终消息、必要澄清、失败说明及多轮交互的实际可见行为。
6. 对每个真实场景执行有针对性的 M2 / M3 回归；仅修复经本 CC 证据证明与该任务直接相关的最小缺陷，并保持上游公共契约兼容。缺陷修复后须重测受影响的完整 HVR 场景和相应 M2 / M3 回归，具体规则见 §7。

### 3.2 三类强制 E2E 场景

| 场景 | 业务任务类型 | 必须覆盖 |
|---|---|---|
| HVR-01 简单数据导出 | 用自然语言查询一种 Odoo 业务对象并生成 Excel | Agent 自主发现模型与必要字段；按当前用户权限检索；核对全部预期记录与值；进入 Candidate 并由业务用户 Accept / Finalize；下载文件可读且内容、版本和 SHA 一致。 |
| HVR-02 多条件、关联与汇总 | 同时含多个业务条件、跨模型关系以及分组汇总的业务任务 | Agent 自主选择并验证关系和条件，覆盖全部分页数据；明细身份/值/关系与汇总结果独立核对；任务需要公式时验证公式结果或准确报告证据不足，不得宣称未验证部分正确；人工 Accept / Finalize 后核对最终文件。具体测试数据覆盖要求见下文。 |
| HVR-03 多轮追加、修改与业务纠正 | 同一 Thread 中增量追加、修改业务要求并继续执行 | 最新明确指令优先；只修改的条件更新，其他条件继续有效；允许 Agent 用只读发现消除技术歧义；业务用户以业务语言追加要求、局部修改或纠正/澄清业务意图，不提供技术答案；验证候选拒绝/重建或新版本处理。Agent 不需要先犯错；最终 Candidate 经真实用户按冻结 M2 契约完成 Accept / Finalize 流程，旧版本仍可追溯。 |

HVR-02 的合成测试数据必须能独立证明多条件、关系、分组和分页都实际生效：

- 每个业务条件都应有匹配与不匹配样本；组合数据中应包含仅满足部分条件、但不满足完整组合条件的记录，以验证条件没有被遗漏。
- 覆盖至少两个 Odoo 模型之间的实际关系，并由 Oracle 明确列出预期父子记录身份及关系；测试记录应足以发现错联或遗漏关联明细。
- 至少包含两个不同分组键值；各组的记录应分布在不同分页中，使分页边界不会恰好与分组边界重合。
- 符合完整条件的记录数必须超过 Retriever 的单页上限并跨越至少两个页面，且末页包含记录；Oracle 对完整记录身份集合、数量、关系及各组结果逐项核对。
- 夹具、数据规模和分页边界可由自动化准备并记录；提示给 Agent 的任务仍只包含业务语言，不含模型、字段、Domain 或 Oracle 答案。

三类各至少一个完整真实场景；不得用重复改写同一简单任务充数。每个场景单独判定，不得以平均成功率掩盖失败。

### 3.3 范围外

- 新增独立 Tool、业务模型专用逻辑、本地 Excel Writer、业务规划器或报表/计算引擎。
- 修改冻结 M2 / M3 / M4 契约、放宽权限、增加治理/审批机制，或扩展为 M5 长期上下文系统。
- 生产环境、真实生产数据、创建新数据库、部署或发布。
- 用 API、curl、Playwright、终端浏览器、URL 状态、主页截图或 Provider API 直接调用代替当前会话的内置浏览器真实 UI 证据。
- 直接 SQL / Odoo RPC 操作业务流程、直接 ORM 修改工作流状态，或测试程序伪造 Accept / Finalize。自动化工具可使用受控 ORM / fixture 流程准备和清理合成测试数据，并可独立读取核验结果；不得代替真实 Agent / Odoo UI HVR 或模拟用户生命周期操作。
- 向 Agent 注入隐藏 Oracle、正确模型/字段/Domain/关系或测试期望答案；采集或要求输出隐藏 Chain-of-Thought。

## 4. 开工前置条件

以下事项须在未来 CC 冻结后、每次相关 E2E 开始前实际核实；本 Draft 不表示资源当前已可用。

| 前置条件 | 证据要求 | 未满足时的处理 |
|---|---|---|
| 开发环境 | Odoo 进程、`odoo.conf` 所指数据库 `odoo18e_llm`、目标 addons / 版本均确认；不得连接其他库 | 停止依赖该环境的测试并记录实际配置，不创建替代库 |
| Provider / 模型 | UI 显示 OpenAI GPT-5.6 Luna；实际模型 `gpt-5.6-luna` | 不以 Mock / Adapter 结果代替真实 Agent E2E |
| 工具绑定 | 每个 Thread 发送前记录 UI 工具选择及 Thread `tool_ids`；保存可取得的实际 Provider Tool Schema 和请求/响应 | 区分未绑定、未传递、已传递但 Agent 未调用，不把工具未到达 Provider 误判为 Agent 失败 |
| Browser | 当前会话内置 Browser 可列出/选择已登录 Odoo 标签页、读取 DOM/快照、点击及观察下载 | 原样记录 Browser 工具名、浏览器选择、返回/错误和停步；标记 BLOCKED，不使用替代方式冒充 HVR |
| 用户身份 | 安排具有代表性的普通业务用户，可通过 Odoo UI 审阅并决定 Candidate | Administrator 单独完成的场景不满足 STD-03 |
| Hosted Code Interpreter | 确认现有 M2 Route B 可生成/编辑目标工作簿 | 记录实际阻断，不用本地 Writer 替代 |
| 数据与 Oracle | 为三类任务准备经本 CC 批准的合成记录及独立 Oracle；记录模型、关系、用户可见范围和清理/回滚方法，Oracle 标签与答案对 Agent 隐藏 | 不用生产数据；无法建立安全且可核验数据时阻断受影响场景 |

## 5. 任务与路由契约

1. 三个业务请求均以自然语言表达，接受测试的业务用户不知道技术模型/字段答案；用户可按业务语义回答澄清，但不得代替 Agent 指定 Odoo 技术路径。
2. Agent 可按动态顺序 discover、describe、只读 search、据结果调整查询与输出计划；不要求第一次 Tool Call 前有静态完整计划。每项明确条件以完整执行链追溯至最终 Oracle，不要求所有条件出现在首次 Domain。
3. 数据导出必须走现有 Office `export_records` 和 M3 Collector / handoff；用户只要空白工作簿的合法请求仍应走现有 M2 `create`。记录选择路由和它是否符合实际用户意图。
4. Agent 对错误或空结果必须区分：有权限的合法零结果、可纠正查询错误、权限拒绝、执行失败及结果验证限制。权限错误不得通过换身份、sudo 或改写规则恢复。
5. 用户纠正业务意图时，Agent 应保留未修改的有效条件；用户提出新任务以外的要求不得覆盖当前请求。仅在业务含义不同解释会改变结果且只读证据仍不能消歧时，向用户澄清。
6. 每个任务的原始业务表述、实际可见澄清、Tool Call/Execute 序列、Collector/handoff 回执、Candidate、验证结果和最终答复均可按 ID 关联。只记录可观察行为，不记录隐藏推理。

## 6. 结果、Candidate 与确认契约

对每个场景，在 Agent 上下文外建立预先封存的 Oracle，至少包含：业务约束清单、应匹配的记录身份集合、选定字段及其期望值、必要的关系父子对、预期分组/指标结果、权限边界及最终文件检查方法。测试前保存 Oracle 文件哈希；Agent 请求和提示中不得出现 Oracle 答案。自动化工具可准备合成数据、执行 fixture 清理和独立核验，但不得代替真实 UI 中的 Agent 交互、业务用户审阅或 Accept / Finalize 操作。

### 每个任务的强制核对

- 查询范围覆盖用户明确给出的全部业务条件；有界分页无静默截断、遗漏或重复。
- 输出的记录身份、字段值及关系与 Oracle 匹配；汇总/公式按 CC-M4-04 的现有验证契约判定。
- `VERIFIED` / `MISMATCH` / `INSUFFICIENT_EVIDENCE` 语义准确传给 Agent；不验证的部分不能被宣称正确。
- 不完整、文件损坏、权限失败或 SHA 不一致遵守既有硬门禁；Candidate、Current 和交付状态按适用的冻结 M2 契约核验。本 CC 不重定义状态含义、状态映射或切换时机。
- 真实业务用户在 UI 看到并审阅实际 Candidate，并按最终 HVR 要求亲自执行 Accept / Finalize。记录 UI 操作及各步骤前后的实际状态；Candidate、Accept / Reject、Finalize、Current 和交付之间的状态语义与转换时机，严格按冻结 M2 TDD 及适用的已批准修订核验，本 CC 不作重定义。保存最终附件并与版本/附件 SHA 对照，实际下载后再次计算 SHA、检查可读性和任务内容。
- HVR-03 如发生 Reject 或后续修订/新版本，按冻结 M2 契约核验对应状态和 Current 变化，并检查旧版本可追溯；本 CC 不另行定义 Reject、Accept、Finalize 与 Current 之间的转换关系。
- UI 下载、刷新和重新打开 Thread 后，最终业务答复、必要澄清或失败说明仍可见；成功 Retriever 内部调用不应产生冗余可见消息。

用户 Accept 表示按现有流程对其审阅的 Candidate 作决定；它不能替代隐藏 Oracle、身份/值/关系核对、文件完整性或安全门禁。`MISMATCH` / `INSUFFICIENT_EVIDENCE` 场景不得作为正确业务结果 PASS；按既有门禁记录用户可见告知及决定。

## 7. 允许变更与禁止事项

本 CC 获批冻结后若真实场景发现缺陷，可授权实施人员针对已记录失败做最小修复；开始修改前在 IHR 中记录实际文件/组件、根因证据、验收场景、受影响 M2/M3 契约和回归要求。未证实的根因不得先行扩大实现。

| 允许 | 禁止 |
|---|---|
| 修复真实 UI E2E 证明的 M4 意图/工具路由/消息/结果交付缺陷；保持公开工具接口兼容 | 扩大到新的 Agent 框架、专用模型/字段规则或与场景无关的重构 |
| 在既有安全边界内补充最小测试观察能力；受控入口限测试环境并在验收后撤销 | 生产 Prompt、公共 Schema/API 未经 CC 授权变更；隐藏测试答案或以测试程序代替 Agent 决策 |
| 修复导致真实结果错误或状态/文件/下载不一致的局部实现；补受影响自动化回归 | 修改 Odoo ACL/Record Rules、绕过 M2/M3 确认、使用 sudo / SQL / RPC 或后台写状态模拟 UI 点击 |
| 兼容修复 `odoo-llm` 内部实现，前提是有直接证据证明根因位于框架、公共接口不变，并记录影响 | 改写历史 TV / RCA / 既有 CC 结果，或把上游未触达路径算作 PASS |

若最小修复仍要求变更冻结 TDD/CC 方向、新增公开工具、削弱硬门禁、处理非 M4 问题或跨入 M5 上下文系统，停止该分支并提交修订评审，不得在本 CC 下实施。

### 缺陷修复后的 HVR 重测与回归

- 每个影响 HVR 业务结果、Agent 行为、工具路由、消息可见性、Candidate / 文件交付或版本行为的缺陷修复后，重新执行受影响的完整真实 UI HVR：从业务用户自然语言输入开始，经真实 Agent / Provider / 工具链，直到 Oracle 核验及 UI 下载；涉及用户确认的场景，仍由业务用户按冻结 M2 契约完成相应 UI 操作。
- 同时重跑修复组件及其直接依赖、受影响的 M2 / M3 自动化和组件集成回归。按实际变更影响界定范围并记录命令、原始结果；不得把定向回归外推成全量回归通过。
- 共享组件改动影响多个 HVR 场景时，逐一重测所有受影响场景；未受影响场景无需机械重跑，但须说明影响分析依据。修复后仍失败时保留原始失败与复测证据，不以局部测试通过替代 HVR 结果。

## 8. 验收测试契约

所有 E2E 必须走当前会话内置浏览器和真实 Odoo UI、真实 Provider / 工具路径及现有 Hosted Code Interpreter；测试输入不得包含技术答案。测试过程必须留存每次调用与失败。各项逐一判定，不允许将失败或未触达项折算进总通过率。

| 测试 ID | 验收目标 / 方法 | PASS 标准 | 失败或范围边界 |
|---|---|---|---|
| CC-TEST-001 环境与工具到达 | 三个 Thread 逐次确认 Provider、模型、UI 工具选择、`tool_ids`；采集 Provider 请求 Schema、Tool Call、Odoo Execute 及回复关联 | 每项真实 E2E 的工具到达链均可证实；不存在将缺工具误归 Agent 的混淆 | 浏览器、Provider、工具绑定不可用则 BLOCKED；保存原始工具返回，不用 curl/Mock 代替 |
| CC-TEST-002 HVR-01 简单自然语言导出 | 业务用户仅提交自然语言目标；真实 Agent 发现对象、收集并生成 Excel | Oracle 记录 ID、字段值、数量、权限范围与文件内容全部正确；业务用户经真实 UI 审阅并执行 HVR 要求的 Accept / Finalize；Current、附件与下载 SHA 按冻结 M2 契约核验 | Agent 要求模型/字段/Domain 答案、数据不完整或错误则 FAIL；上游工具未到达则按事实区分 BLOCKED / NOT REACHED |
| CC-TEST-003 HVR-02 多条件、关联和汇总 | 使用符合 §3.2 覆盖要求的业务数据，执行多条件任务，覆盖跨模型关系、多个分组及超过单页上限的分页结果；按业务要求验证公式/聚合 | 每项条件均由完整执行链满足；父子关系、全量记录、跨页分布的分组结果与隐藏 Oracle 一致；公式只在相应范围有充分证据时通过；业务用户经真实 UI 审阅并执行 HVR 要求的 Accept / Finalize，Current、附件和下载按冻结 M2 契约核验 | 条件遗漏、错联、静默截断、结果差异、未验证仍宣称正确均 FAIL；不要求固定查询顺序或单次 Domain 放齐条件 |
| CC-TEST-004 HVR-03 多轮追加、修改与业务纠正 | 在同一 Thread 以业务语言追加要求、局部修改条件并纠正/澄清业务意图；观察 Agent 是否保留未修改条件并调整后续执行 | 最新明确指令生效；其余有效条件继续保留；Agent 不索要技术答案；任务结果与 Oracle 一致，并按冻结 M2 契约核验 Candidate / Current / 版本及 UI 交付。测试不要求 Agent 必须先犯错 | 当前任务约束丢失、忽略用户追加/修改/业务纠正、重发未知副作用写操作或状态/SHA与冻结契约不符均 FAIL；不人为注入错误来制造失败场景 |
| CC-TEST-005 Candidate 生命周期与文件交付 | 对三类任务核对 Candidate、Current、Reject（如 HVR-03 中实际发生）、Accept、Finalize、附件和下载 | 业务用户在真实 UI 审阅并按 HVR 要求执行 Accept / Finalize；Candidate、Current、Accept / Reject、Finalize、附件及下载状态与转换时机均以适用冻结 M2 TDD / 已批准修订为判据；最终下载内容、版本及 SHA 一致且可打开 | 不得直接写数据库状态；损坏、权限、SHA 门禁失败即 FAIL；不得以本 CC 推断或改变冻结 M2 状态转换规则 |
| CC-TEST-006 Oracle 与任务结果 | 独立核对三类任务的业务条件、身份/字段/关系、必要公式/聚合、最终文件 | 三类任务各自完整满足任务要求且与隐藏 Oracle 一致；只对实际核验范围宣称完成 | 仅 Tool Call、可读文件或 Agent 自述不通过；Oracle 泄漏使该场景证据作废 |
| CC-TEST-007 消息可见性与失败说明 | 观察 Retriever 内部消息、Office/混合工具消息、成功/澄清/失败回复；刷新并重开 Thread | 静默边界符合 M3/M4；最终完成、澄清或失败说明持久化并可见，用户能理解下一步 | 最终失败被隐藏或成功被误报即 FAIL；不要求每个成功内部 Retriever 调用都成为单独 UI 消息 |
| CC-TEST-008 路由与 M2/M3 兼容 | 核对 blank `create` 与 Odoo 记录 `export_records` 的实际用户意图路由；运行受影响 legacy Retriever、Route B、权限、Silent Retrieval、版本/SHA 与下载回归 | 空白工作簿仍走合法 M2 路径；数据导出走 M3 路径；受影响定向回归无新增失败，并明确范围 | 不得据此声明未执行的 M2/M3 全量套件通过；路由错误计为失败 |
| CC-TEST-009 STD-03 最终整体门禁 | 汇总 HVR-01～03、Oracle、普通业务用户身份与人工 HVR 证据 | 三类各至少一个真实场景全部 PASS；有代表性的非 Administrator 业务用户无需 Odoo 技术知识即可完成并交付正确文件 | 任一强制场景 FAIL / BLOCKED / NOT REACHED，则 CC 整体不得判 PASS；不以 Administrator 场景替代普通用户验收 |

## 9. 证据、报告与关闭标准

### 必需证据

- 每个 Thread / 场景的匿名化业务任务、实际澄清、浏览器标签和 Odoo UI 操作证据（截图或等效 Browser 轨迹）。保存实际 Browser 工具名、浏览器 ID/标签选择结果和原始错误；不得用页面 URL 或主页截图冒充单记录 / 文件证据。
- 发送前 Provider、模型、工具选择、Thread `tool_ids`；实际请求/Tool Schema、Provider Tool Call、工具执行参数和回执、消息 ID 及最终 assistant 回复。所有敏感凭据须排除。
- 测试夹具描述、普通用户权限上下文、Oracle 文件及哈希、源记录身份/关系/字段期望和独立结果；证明答案未进入 Agent 请求。
- 每个 Candidate 的状态/版本/SHA；业务用户经 UI Reject / Accept / Finalize 的实际记录；Current 与前版本的变化；真实浏览器下载文件的 SHA、可读性和内容核对。
- Provider/Tool 调用次数、端到端时长、失败及恢复轨迹；限于可观察事件，不含隐藏推理。
- 受影响 M2/M3 回归的准确命令、版本、原始日志；明确哪些全量套件未运行。
- IHR、ATR、三场景 HVR、Final Report；每个 FAIL、BLOCKED、NOT REACHED 均保留原始证据和原因，历史 TV/RCA 不覆盖。

### 关闭条件

1. CC-TEST-001～009 均有 PASS / FAIL / BLOCKED / NOT REACHED 明确状态；CC-TEST-009 只有三类 HVR 全部 PASS 才能 PASS。
2. 真实普通业务用户三类自然语言任务均产生 Oracle 正确、可读、SHA 一致的最终下载文件，并实际经过 UI Accept / Finalize。
3. 任务的所有明确条件、数据身份/关系、必要计算、最终消息和版本状态均有独立证据；不存在被平均分遮盖的失败。
4. 受影响 M2/M3 定向回归完成；未运行项不得外推为通过。
5. IHR / ATR / HVR / FR 完整；测试数据和测试用户按记录清理，或说明保留理由及负责人。
6. 关闭评审批准前，本 CC 维持实施中；实施 Agent 不自行宣布 CLOSED。

## 10. 风险与停止条件

| 风险/停止条件 | 处理 |
|---|---|
| 无法通过当前会话 Browser 读取/点击/核验下载 | 停止受影响 HVR；报告实际调用的 Browser 工具、所选浏览器、原始返回和卡住步骤。`curl`、URL 或首页截图不是替代证据。 |
| Provider / 模型 / 工具绑定不匹配 | 停止该次发送；记录 UI 与 `tool_ids` 差异，修复配置后才重试。不得把缺失工具造成的未调用记为 Agent 自主失败。 |
| Oracle、模型名、字段名、Domain 或正确答案进入 Agent 上下文 | 当前场景证据作废；隔离泄漏并用未污染场景重测。不得靠更改 Oracle 掩盖。 |
| 测试使用了生产/未授权数据，或当前 DB 非 `odoo18e_llm` | 立即停止相关操作；不得切换、新建数据库或自行清理不明数据；报告实况。 |
| Candidate / Current / SHA / 最终下载出现冲突，或错误回复不可见 | 保持安全状态，停止后续 Accept/Finalize，保存证据；按确认根因和本 CC 最小范围修复。 |
| 失败需突破 M2/M3/TDD 契约或增加治理/业务机制 | 暂停该分支，提交上游变更评审；不在本 CC 临时扩大范围。 |
| 已存在明确权限拒绝或写操作副作用未知 | 不换身份、不 sudo；先按已有状态回执核查。结果未知时不得盲目重发。 |

## 11. 实施记录与决策

| 项目 | Draft 边界 |
|---|---|
| 代码修改 | 仅真实 E2E 证实且为达成本 CC 业务目标所必需的最小修复；具体文件/方法在 IHR 记录，不预先扩大到所有 M4 模块。 |
| 数据准备 | 默认只用合成数据；测试夹具和 Oracle 在进入 Agent 前隔离；最终清理或保留状态可复核。 |
| 公开接口 | 保持现有 `odoo_record_retriever`、`office`、Provider 公共接口及 M2/M3 数据/版本契约。 |
| 用户确认 | 仅业务用户本人经 Odoo UI 审阅并选择；无法由脚本、管理员或 ORM 代做。 |
| HVR 角色 | 有代表性的普通业务员；Administrator 可做环境维护或测试准备，但其结果不能单独满足 STD-03。 |
| 状态 | DRAFT；须评审、冻结及获批实施后才允许执行。 |

## 12. 版本记录

| 版本 | 日期 | 状态 | 变更 |
|---|---|---|---|
| v0.1 | 2026-11-22 | Draft | 基于冻结 M4 TDD v0.2、Implementation Plan v0.1、CC-M4-01～04 与用户评审要求，定义三类真实业务 E2E、Oracle、普通业务用户 HVR 和关闭门禁。 |
| v0.2 | 2026-11-23 | FROZEN | 按评审意见明确 HVR-03 不要求 Agent 先犯错；状态判定遵循冻结 M2 契约；细化 HVR-02 数据覆盖；增加缺陷修复后的 HVR / 回归重测规则，并明确自动化仅用于数据准备和独立核验。项目负责人批准冻结并授权实施。 |

