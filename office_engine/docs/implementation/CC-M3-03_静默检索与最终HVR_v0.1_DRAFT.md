<!--
Template source: office_engine/docs/skill/odoo-project-workflow/references/templates/Coding/Coding_Contract模板.md
Template version/status: v1.0.0 Frozen
Template synchronization check: PASS (2026-11-16; --repo-root office_engine)
-->

# CC-M3-03 — Silent Retrieval + Final HVR v0.1

| 项目 | 内容 |
|---|---|
| CC | `CC-M3-03` |
| 版本 | v0.1 |
| 状态 | **DRAFT — 提交评审；未冻结，未授权实施** |
| 计划阶段 | M3 Implementation Plan v0.3 / CC-M3-03 |
| 技术基线 | M3 TDD v0.4（`TDD-M3-003`） |
| 计划基线 | Implementation Plan v0.3（`PLAN-M3-003`） |
| 前置 CC | CC-M3-01、CC-M3-02：均已验收、关闭并推送 |
| 目标模块 | `office_engine_m3`（下游 addon）；保持 M2/上游兼容边界 |
| 测试数据库 | 仅现有开发数据库 `odoo18e_llm`；禁止创建数据库或访问生产环境 |
| 评审门禁 | 本 Draft 不构成 Coding Authorization、Provider 外发授权、数据库操作授权或发布授权 |

> 本契约依据冻结 M3 TDD v0.4、Implementation Plan v0.3 起草，不改变其技术设计、CC 范围和验收标准。CC-M3-02 已正式关闭；其完整数据传递和 Candidate 生命周期作为本 CC 的前置能力。只有本 CC 经评审冻结并另行取得实施、Provider 与 HVR 所需授权后，才能开始实施和真实 UI 验收。

## 0. 文档治理与决策边界

- 本文是评审 Draft，不是冻结契约；不得据此编码、调用真实 Provider 或执行 HVR。
- TDD v0.4 与 Plan v0.3 是技术和阶段权威。本 CC 仅裁剪本轮实施边界，不重新设计 Silent Retrieval、Route B 或 M2 生命周期。
- 已知 TV 边界必须保持：GPT-5 非流式 Office 测试只是临时扩展、Mock tool calls 与真实 ORM 的有限证据；Bus 显式订阅、完整运行时路由和真实 Agent UI 尚未通过验证。普通流式分支的 generator 返回值续接问题未解决，不能宣称流式静默通过。
- 若未验证路径仍保持可见并排除在 Silent Retrieval 保证范围外，必须在自动化和 HVR 中验证并明确记录边界。若要把该路径列入静默保证，须先按冻结 Plan / TDD 关闭对应 OPEN-06 验证，不得在本 CC 中把失败或缺失证据改写成通过。
- 最终用户回复、必要澄清、真实失败、Office 操作、Candidate 及 Accept / Reject / Finalize 确认必须保持可见。任何消息是否隐藏不得由 LLM 自然语言文本决定。

## 1. 目标与背景

完成 Silent Retrieval 的消息生命周期与可见性验证，并在真实 Odoo UI 中走通用户从自然语言提出导出任务，到 Retriever 发现并读取数据、Office Engine 生成完整 XLSX Candidate、用户明确 Accept、Finalize 交付并独立检查下载文件的端到端链路。用户可见界面不应被成功 Retriever 探索和分页查询刷屏；内部消息、工具调用、结果、上下文与诊断仍须保留。

本轮静默保证仅覆盖自动化及最终 HVR 实际通过的路径。未通过或未验证的路径必须继续可见，不能用隐藏工具消息掩盖失败或妨碍工具续接。

## 2. 上游基线与追溯

| 来源 | 版本 / 状态 | 本 CC 追溯 |
|---|---|---|
| M3 TDD | v0.4 Frozen with Open Items / `TDD-M3-003` | §13、§14、§17；`T-M3-MSG-001/002/003`、`T-M3-PRIV-001`、`TEST-SILENT-001`–`005`、`TEST-HVR-001`、`TEST-REG-001` |
| M3 Implementation Plan | v0.3 Frozen with Open Items / `PLAN-M3-003` | §4 CC-M3-03、§5、§6–8；OPEN-06 按每个实际声称静默的路径验收 |
| CC-M3-01 | 已验收、关闭并推送 | Registry / Retriever 发现和查询能力的前置基线 |
| CC-M3-02 | 已验收、正式关闭并推送 | 完整分页、关联收集、Hosted CI handoff、XLSX 验证和 Candidate 生命周期 |
| M2 SRS / TDD | 已冻结基线 | 沿用 Route B、消息、文件、安全、版本、确认与交付语义；不得削弱 |
| M3 SRS / DDD | N/A | 沿用已记录的负责人决定，不在本 CC 新增业务含义 |

## 3. 本轮范围

### 3.1 范围内

1. 仅对成功的纯 `odoo_record_retriever` assistant/tool 消息实施并验证分类与静默：静默标记必须在首次 Bus 通知前生效；SSE 与 Discuss 历史按 TDD 约定隐藏成功内部消息。
2. 保留静默消息的原始 `mail.message`、`llm_role/body_json`、工具参数 / 结果 / 状态、tool events、LLM 后续上下文、执行状态和诊断信息；不删除记录，不截断上下文。
3. 覆盖 Odoo Bus 默认及显式订阅者，Discuss `_message_fetch()`、SSE `message_create/update` 与失败时恢复可见等路径。成功静默消息不得先经 Bus 暴露后再补标记。
4. 验证失败 / ACL 错误、成功零结果、澄清、最终回复、Office 操作及 Candidate/用户确认消息的可见边界。
5. 验证混合工具调用：assistant 消息只要包含 Retriever 以外工具，整条 assistant 消息保持可见；不得将其作为纯 Retriever 消息过滤。可以单独静默的成功 Retriever result 仍依 TDD 消息分类契约处理。
6. 验证流式边界。不得修改上游 `odoo-llm`。如流式续接仍未获下游可靠修复及完整回归，则保持该路径可见、明确排除在静默承诺外，并在 HVR 中测试该边界；不得隐藏 assistant tool-call 或以过滤掩盖未执行的工具。
7. 完成最终 HVR：真实 Provider、当前 Odoo UI / 内置浏览器、自然语言任务、真实自定义模型的合成数据、Retriever → Office → Hosted Code Interpreter → Candidate → 明确 Accept → Finalize → 下载文件独立复核。
8. 验证 148 条源记录身份恰好一次、指定字段与关系数据完整，核对文件可重新打开、Candidate / receipt / 下载文件 SHA 对应一致；保持 M2 既有验证等级语义。
9. 运行 M2 生命周期、安全、文件交付以及 CC-M3-01 旧 Retriever 调用相关的定向回归，维护 IHR、ATR、HVR 和 Final Report。

### 3.2 范围外

- 修改上游 `odoo-llm`、扩展新的公开 Tool、变更 Retriever 查询契约或修改 CC-M3-02 的数据收集 / handoff / Excel 内容生成。
- 新增本地 XLSX 内容生成器、报表计算引擎、Partial Candidate 或新的 Candidate 状态。
- 删除或重写历史 `mail.message` / 工具日志；隐藏失败、澄清、确认或混合 Office 消息。
- 静默承诺任何未经完整验证的流式或其他 Provider 路径。
- 访问生产数据库、创建新数据库、直接 SQL/RPC 操作业务数据、导入非授权真实客户数据。
- 合并、部署、发布或以本 CC 关闭授权代替项目后续发布批准。

## 4. 变更与保留要求

| ID | 要求 | 验收证据 |
|---|---|---|
| `CC-CHANGE-001` | 成功纯 Retriever 消息在创建 / 通知生命周期内分类；成功静默消息不进入用户可见 Discuss / SSE / Bus；标记不能晚于首次 notify | `TEST-SILENT-001`、`TEST-SILENT-004`、消息集成日志 |
| `CC-CHANGE-002` | 对默认与显式订阅、消息创建和更新、错误恢复完整验证 Bus / SSE / Discuss 可见性 | `TEST-SILENT-001/002/004` |
| `CC-CHANGE-003` | 错误、澄清、成功零结果、最终回答、Office 操作和确认流程按 TDD 保持可见 | `TEST-SILENT-002`、`TEST-HVR-001` |
| `CC-CHANGE-004` | 混合 assistant tool call 不整体隐藏；流式边界按已验证范围保证安全可见性，不改上游 | `TEST-SILENT-003/005`、实现审查 |
| `CC-CHANGE-005` | 真实 Agent UI 完成自然语言到 Excel 的完整用户确认链路，并独立复核下载文件中的 148 条身份、字段、关联和 SHA | `TEST-HVR-001`、`HVR-CC-M3-03` |
| `CC-CHANGE-006` | 保存可追溯的自动化、HVR、Provider 与 M2 / Retriever 回归证据；报告未通过项和实际范围 | ATR、HVR、IHR、Final Report |
| `CC-PRESERVE-001` | 保留原始消息、工具执行审计、LLM 上下文、状态及诊断；静默仅影响用户可见面 | `TEST-SILENT-001/002` |
| `CC-PRESERVE-002` | Office Candidate、Accept / Reject / Finalize、版本 / 文件完整性和用户确认语义保持 M2 原样 | `TEST-HVR-001`、`TEST-REG-001` |
| `CC-PRESERVE-003` | 业务读取遵守现有 ORM / ACL / Record Rules；不使用 `sudo()`；实现保持通用 | `TEST-SILENT-002`、`TEST-HVR-001`、代码审查 |
| `CC-PRESERVE-004` | 不修改上游 `odoo-llm`，不改变单一 Office Tool、Route B、完整数据传递和 LLM + Hosted CI 文件内容生成 | Diff 审查、`TEST-REG-001`、`TEST-HVR-001` |

## 5. 前置门禁与环境边界

实施前需确认 CC 本身已获评审冻结，并另行取得 Coding Authorization。自动化 Odoo 测试只使用现有开发数据库 `odoo18e_llm` 与合成 fixture，禁止新建数据库、生产访问或业务数据直连。真实 Provider / Hosted Code Interpreter 外发及真实 UI HVR 必须在执行前具备明确授权；不能沿用 CC-M3-02 Provider 授权推定本轮授权。

按冻结 Plan v0.3，CC-M3-01 / CC-M3-02 已关闭。OPEN-06 必须对每个本 CC 实际声称“静默”的路径取得对应证据。实施入口应记录：目标 Provider / 非流式或流式分支、Discuss / SSE / Bus 覆盖、显式订阅者范围、已排除路径及理由。没有证据的路径只能保持可见和排除，不能宣称全链路静默。若入口检查发现需要改变冻结 TDD 的设计，先暂停受影响范围并按项目流程修订上游，不在 CC 中改设计。

HVR 环境使用本会话可接管的 Odoo UI 与已登录的开发实例；场景须经 UI 页面完成业务操作。禁止以 `curl` 重定向、主页截图、标签页 URL、独立 mock 或命令行请求代替登录后 HVR。

## 6. 测试契约与证据状态

以下项目均为本 Draft 的计划验收项。当前本 CC 尚未实施，故原生状态为 `NOT RUN`、Workflow Evidence Status 为 `Missing`；此状态仅表示没有本 CC 的执行证据，不表示测试失败或已获豁免。不得将此前局部 TV 证据升级为完整通过。

| 测试 ID | 场景 / Given-When | 必须满足的结果 | 当前状态 |
|---|---|---|---|
| `TEST-SILENT-001` | 多次成功纯 Retriever 调用；检查 SSE、Discuss 历史、持久消息、context 和 tool events | 成功内部消息不出现在用户 SSE / Discuss；原始消息、工具参数 / 结果 / 状态、上下文和内部 tool events 全保留 | NOT RUN / Missing |
| `TEST-SILENT-002` | 同会话出现 ACL / 查询失败、成功零结果、必要澄清和最终回答 | 错误 / 澄清 / final 可见；零结果仍为成功语义；此前的成功静默消息不导致失败被隐藏 | NOT RUN / Missing |
| `TEST-SILENT-003` | 一个 assistant 消息同时包含 Retriever 与 Office 或其他非 Retriever 工具 | 含非 Retriever 调用的整条 assistant 消息可见；任何独立隐藏只依已验证的成功 Retriever result 分类；工具链可续接 | NOT RUN / Missing |
| `TEST-SILENT-004` | 默认与显式 Bus 订阅者；成功创建 / 更新、失败后转可见 | 成功消息在首次 `_notify_thread` / Bus fan-out 前即被拦截；无提前泄漏；失败时创建 / 更新可见通知 | NOT RUN / Missing |
| `TEST-SILENT-005` | 流式 tool call、generator return / continuation | 不隐藏工具续接消息、不掩盖工具未执行；若流式路径未有下游修复及完整回归，则通过可见边界验证，HVR 明确排除静默保证 | NOT RUN / Missing；既有 TV 已发现未解决的 generator return-value 问题 |
| `TEST-HVR-001` | 用户只用业务语言请求导出；真实 Agent UI 自主发现模型 / 字段 / 关系并执行完整交付 | 工具执行与用户可见消息满足边界；148 个 fixture identity 恰好一次，选定字段及请求的关联数据完整；Candidate SHA / receipt / 下载文件核对一致；用户明确 Accept 后 Finalize；下载 XLSX 可独立重开与读取 | NOT RUN / Missing |
| `TEST-REG-001` | M2 Route B、新建与编辑、Candidate / Current / Accept / Reject / Finalize、文件安全、旧 Retriever 调用 | 原有确认与版本门禁不变，定向 M2 / CC-M3-01 回归通过 | NOT RUN / Missing |

自动化测试至少覆盖 `TEST-SILENT-001`–`005`、`TEST-REG-001`；真实 UI HVR 不能由自动化、Mock Provider、单独 Hosted CI 请求或数据库测试替代。每项证据记录代码基线、测试方法、原始日志 / 摘要与原生状态。

## 7. 最终 HVR — `HVR-M3-03-001`

### 7.1 场景

在受控开发数据库中准备 148 条合成出库订单及对应产品明细，确保数据数量和身份由测试记录确定、可独立复核。用户只以自然语言提供业务名称、需要的业务字段和结果要求，不向 Agent 指定 `world.depot.outbound.order` 等技术模型名或字段技术名。Agent 应使用现有 Retriever 自主发现和查询，在 Office Engine 单一工具与 M2 Route B 下生成 Excel Candidate。

静默效果必须在真实 UI 中观察：成功 Retriever 的内部探索 / 分页不刷出多条业务聊天消息；最终结果、必要澄清、失败说明、Office 操作与 Accept 确认仍显示。已排除的流式路径保持可见，HVR 记录实际 Provider / 路由与范围，不推断其他路径。

Agent 展示 Candidate 后，测试人员通过页面检查并明确执行 Accept；再通过既有页面流程 Finalize、下载交付文件。下载文件用独立 XLSX 读取方法核对工作表和业务字段、148 个源 identity 的恰好一次覆盖、请求的父子关系数据、Candidate / receipt / 最终文件 SHA 一致性。记录 UI 可见内容、文件名、行数、身份及 SHA 摘要，不将业务数据或敏感 Provider 密钥写入报告。

### 7.2 HVR 通过标准

- 全链路在登录后的 Odoo UI 中真实完成；自然语言需求未包含模型 / 字段技术名；真实 Provider / Hosted CI 与实际 Retriever / Office 工具调用可追踪。
- 静默、可见、审计保留和工具续接分别符合 `TEST-SILENT-001`–`005`，包括按声明排除流式路径时的可见边界。
- XLSX 中有且只有预期 148 个源身份，所选业务字段和值正确；用户要求的关联数据完整且父子对应正确；文件可重新打开；Candidate receipt / 文件 SHA / Finalize 交付核对一致。
- 用户明确 Accept 前 Current 不提前推进；Finalize 仅交付已接受的同一 Candidate。M2 原验证等级不得被静默提升。
- 记录仅来自现有 `odoo18e_llm` 开发库的合成数据；本次无新建数据库、生产访问或未经授权的 Provider 外发。

任一项失败或缺证，HVR 不通过；保留原始失败证据，不能以截图或人工口头确认替代文件 / 身份校验。

## 8. 实施交付物与 Done Gate

1. 仅在 `office_engine_m3` 下游范围内修改必要实现与自动化测试；不修改 `odoo-llm`。具体代码文件在实施开始前核对现有扩展点并记录于 IHR。
2. 提交自动化测试结果、真实 Agent UI HVR、文件独立检查摘要、M2 / Retriever 回归、IHR、ATR 与 FR。
3. 逐项评估 `CC-CHANGE`、`CC-PRESERVE`、适用 TDD guardrails 及本 CC 测试。`SATISFIED` 必须绑定当前代码提交和原始证据。
4. 最终 Agent UI HVR 需为通过状态；不得用授权豁免把它标记为通过。如 HVR 失败或缺失，保持 CC 未关闭并报告阻塞。
5. 正式关闭前依项目流程完成 FR、负责人评审、精确范围提交与推送；本 Draft 及冻结基线不授权合并或发布。

## 9. 实施前必须复核的待决事项

| 项目 | Draft 处置 | 关闭证据 / 责任边界 |
|---|---|---|
| OPEN-06 / Bus 与运行时消息路径 | 进入实施前按实际声称静默的路径确认；未验证路径保持可见并排除，不扩大承诺 | `TEST-SILENT-001/004`、代码路径审查、HVR；不得把 TV 的部分 mock / ORM 结果写为完整通过 |
| 流式 generator 返回值续接 | 不修改上游；Draft 要求验证可见安全边界；只有下游真实修复并通过完整回归时才可纳入流式静默 | `TEST-SILENT-005` 与 HVR 路径记录；若变更冻结方案则返回 TDD 评审 |
| 浏览器、Provider 与 Hosted CI | 真实 HVR 实施前确认可用的当前 UI、测试 Provider、合成数据和独立外发授权 | HVR 环境记录；CC-M3-02 授权不自动适用于本 CC |
| 148 条最终数据来源与预期 | 只用可重复核对的合成 fixture；运行前记录身份集合与业务字段 / 关系预期 | HVR fixture 说明与独立文件读取记录 |

## 10. 冻结前评审问题

1. CC 是否准确限定为下游 Silent Retrieval + 最终 HVR，且没有改变冻结 TDD / Plan 的行为边界？
2. 用户可见边界、内部审计保留、混合工具与流式可见边界是否可直接测试？
3. `TEST-HVR-001` 是否能用合成 fixture 证明自然语言模型发现、148 条完整输出、关系、Accept / Finalize 与文件 SHA 一致性？
4. 本 Draft 的实施入口门禁是否正确承接 OPEN-06，并保持 Provider / HVR 单独授权？

## 11. Draft History

| 版本 | 日期 | 状态 | 变更 |
|---|---|---|---|
| v0.1 | 2026-11-16 | DRAFT | 基于 M3 TDD v0.4、Implementation Plan v0.3 起草；待负责人评审；未冻结、未实施 |

