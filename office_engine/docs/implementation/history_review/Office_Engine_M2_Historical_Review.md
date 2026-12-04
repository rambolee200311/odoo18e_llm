# Office Engine M2 历史复盘

**状态：** 阶段历史复盘稿，供负责人审阅  
**资料边界：** 依据 M2 各 CC 版本、IHR/ATR/HVR/FR、TV、架构变更评估、ADR、路线后记及仓库可见 Git 记录整理。早期 M2 源代码历史在当前仓库 Git log 中不完整；文件中记录的旧 HEAD/提交不能都由当前可见历史独立验证。  
**时间口径：** M2 工作记录从 2026-10-23 延续至 2026-11-11。Route B 评估/冻结/实施交错，M3/M4 随后也与其重叠。自然日期只描述文件的日期跨度；实际开发工时、Agent 采样/运行时长及等待时间均为 **UNKNOWN**。

## 1. 阶段目标和两条技术路线

M2 原始目标是把 M1 的显式 Mapping Plan 和文件执行核心接成 AI 映射、澄清/确认、多轮编辑及文件交付流程。前段 Route A 以冻结 SRS、TDD v1.0/v1.1 和动态行补充为依据：LLM 产出受约束 Mapping，Odoo 本地服务校验并由本地 Office Core 生产内容。11-06 的 TDD v2.0.2/v2.0.3 与 Plan v2.0.2 属于 Candidate B 的设计/路线评估阶段，文件明示并未授权实施。11-10 ADR 正式选择 Route B，最终 M2 设计基线改为 TDD v2.1.0；Plan v2.0.2 及其补充条款并未被一份新的统一 Plan 完全替换，CC-09 还记录负责人豁免该 CC 的上游对齐前置门。Route B 由 LLM 理解并生成/编辑 Office 文件，Python 在 OpenAI Hosted Code Interpreter 中执行文件操作，Odoo 保留数据权限、Candidate/Current、验证、用户确认、附件和交付。

Route B 中 Hosted CI 的 Python 读写属于确定性程序执行；这不等于 LLM 将结构化业务数据逐值“搬运”或本地开发新的 Excel Writer。后续 M3 的 JSON handoff 实验揭示 `input_text` 不适合作为大型结构化数据的可靠文件交接，但当时 Route B 的文件内容生产责任仍然由 LLM + Hosted CI 承担。

## 2. 关键技术路线转折与日历时间

| 日期 | 历史事件 | 证据支持的结论 |
|---|---|---|
| 10-23 至 11-05 | Route A 的早期 M2 实施，包括 Usage、Session、Mapping Card、AI-to-M1、动态行和私有 Skill。 | 共 14 个自然日期（首尾包含），不是实际工作日/工时。路线有多轮组件交付，但完整真实 UI 业务闭环没有稳定通过。 |
| 11-06 | 《Architecture Change Impact Assessment》v0.1/v0.2 建议先 TV 比较本地操作与受控 LLM 文件编辑；明确不授权切换或编码，也指出冻结 SRS/TDD/Plan 的差异。CB-01/CB-02 等基础工作同日启动或推进。 | 路线风险开始被正式记录；评估期间已做 Adapter 和版本服务基础建设。不能把这一天说成路线已正式切换。 |
| 11-06 至 11-10 | 执行 Hosted CI 的隔离验证：真实模型处理一个简单 XLSX，填入三条联系人，第二轮增加地址列并保留之前内容；同时记录路线 C 与路线 D 的边界。 | TV 支持 Route B 的基本可行性，不证明复杂 Excel、大数据或完整 Odoo UI。 |
| 11-10 | 负责人冻结 `ADR-OFFICE-20261110-001 v1.0`，选择 Route B。 | 正式技术路线切换决策节点是 **11-10 ADR 冻结**，而非早期某次代码提交。此时约 18 个自然日期已从 M2 起始（10-23 至 11-10，首尾计）；这只是日历跨度。 |
| 11-10 至 11-11 | CB-07 Route B E2E、CB-08 集成准备、CB-09 无源工作簿创建和补充 HVR 集中完成。 | 从路线冻结至 11-11 的交付收尾跨 2 个自然日期；并不等同于“路线切换后只开发了两天”，CB-01/02 等 Route B 基础在冻结前已并行开展。 |

**前后耗时的可证范围：** 如果把“之前”定义为 M2 起始日至 ADR 冻结日前一日，Route A 的日历跨度为 10-23—11-09 共 18 个自然日；把“之后”定义为 ADR 冻结日至 M2 末次记录 11-11，Route B 冻结后跨 2 个自然日。Route B 的评估、TV 和若干基础设施在 11-06 已开始，故这不是纯粹的工作量分割。实际投入天数/工时无法从材料中得出，标为 **UNKNOWN**。依据：[Architecture Change Assessment v0.1](../ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.1.md)、[v0.2](../ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.2.md)、[Route B ADR v1.0](../../design/ADR-OFFICE-20261110-001_v1.0.md)、[TV](../../verification/TV_LLM_Native_Excel_Production.md)。

## 3. 按时间顺序逐 CC 复盘

### 3.1 Route A / 早期 M2

| CC | 原定目标和实施 | 结果、失败返工和后续影响 |
|---|---|---|
| M2-002 Provider Usage（10-23） | 扩展 OpenAI 非流式 usage/response ID 读取，新增 Usage ORM 记录与受限管理员/运维读取权限。只在 usage 记录侧局部使用 `sudo()`，业务 Thread 和数据仍按当前用户。 | SDK/mock 与 Odoo 测试通过，负责人关闭。属于后续 Provider 成本/请求观察基础。来源：[IHR](../IHR-M2-002_provider_usage.md)、[ATR](../ATR-M2-002.md)、[FR](../FR-M2-002_provider_usage.md)。 |
| M2-003 Mapping Session（10-23） | 新增 `office.mapping.session`，8 状态、revision、Thread/Message/Attachment 绑定、当前用户 ACL 和 owner/company 规则。 | 21 项 TransactionCase 通过；没有 UI，所以 HVR N/A。Implementation Plan 的 XML-RPC Gate 仍 OPEN，后续有负责人带保留事项关闭。属于 Route A 编排基础，部分状态/会话语义在 Route B 阶段继续作为版本服务上下文而非被整体抛弃。来源：[IHR](../IHR-M2-003_mapping_session.md)、[ATR](../ATR-M2-003.md)、[FR](../FR-M2-003_mapping_session.md)。 |
| M2-004 Owl Mapping Card（10-23） | Session 服务、RPC Controller 和 Discuss Owl 卡片展示/保存/确认/取消映射。 | 部分 UI HVR（显示、保存、确认、刷新、revision 冲突）完成；`HttpCase.browser_js` 跳过、取消/澄清/恢复等不全、Plan Gate 仍 OPEN。负责人批准 `FROZEN WITH OPEN ITEMS` 行政关闭。它是路线切换后留存的 Route A UI 资产，不是 Route B E2E 交付。来源：[IHR](../IHR-M2-004_owl_mapping_card.md)、[ATR](../ATR-M2-004.md)、[HVR](../HVR-M2-004_owl_mapping_card.md)、[FR](../FR-M2-004_owl_mapping_card.md)。 |
| M2-005 AI→M1 E2E（10-23 及后续） | 把 AI 映射、确定性校验、M1 Rendering、Usage 和 Owl 卡串起来；外发/数据策略最初仍默认拒绝，仅允许合成字段测试。 | FR 维持 `NOT SATISFIED / PARTIAL`：合成技术链有进展，但原定自然语言→真实 UI→确认→下载完整路径未完成。HVR 与自动化曾证明局部桥接，不证明真实 Provider/业务闭环。路线转变后这部分职责不再是通用文件生产主路径。来源：[IHR](../IHR-M2-005_ai_to_m1_end_to_end.md)、[ATR](../ATR-M2-005.md)、[HVR](../HVR-M2-005_ai_to_m1_end_to_end.md)、[FR](../FR-M2-005_ai_to_m1_end_to_end.md)。 |
| M2-005 Dynamic Rows | 将动态多行/集合映射纳入原 Mapping 模型。 | 提供受限行扩展，不是任意工作簿变更引擎。Route B 减少其作为通用内容生产必需路径的地位；该实现属于已投入资产，实际继续使用范围需依赖具体后续代码，不能推断已完全移除。来源：[动态行 CC](../CC-M2-005_dynamic_mapping_v1.0.0.md)、[IHR](../IHR-M2-005_dynamic_rows.md)、[ATR](../ATR-M2-005_dynamic_rows.md)、[HVR](../HVR-M2-005_dynamic_rows.md)。 |
| M2-006 Private Skill（10-23 起） | 基于成功 Mapping 保存/匹配并复用私有导出 Skill。 | 针对合成数据、临时字段基线完成 HVR 和定向测试；Provider 数据策略临时环境恢复默认，真实部署数据政策未批准。Route B 后 Skill 的后续活跃范围需要以最新产品调用证据确认，不能仅凭当时 HVR 说仍持续复用。来源：[IHR](../IHR-M2-006_private_skill.md)、[ATR](../ATR-M2-006_private_skill.md)、[HVR](../HVR-M2-006_private_skill.md)、[FR](../FR-M2-006_private_skill.md)。 |

### 3.2 路线评估与 Route B 组件

| CC / 时间 | 建立原因、方案和过程 | 验收事实与影响 |
|---|---|---|
| M2-B-01 Runtime Baseline Alignment（11-06） | 只读核对 workspace、Plan/TDD、runtime、测试和历史证据；不是产品功能 CC。v0.1 草案曾将线程 12063 根因、166+26 与 160 测试计数、运行模块身份和 Phase B/TDD 冲突列为证据任务，并明确不读 DB/不运行测试；该草案本身未授权执行。 | 后续 v0.2/IHR 记录 `COMPLETE WITH OPEN / UNVERIFIED ITEMS`；没有连接 ORM、运行测试或确认内存中代码与工作区一致。它没有消除 Runtime 不确定性，而是界定证据边界。来源：[CC v0.1 Draft](../CC-M2-B-01_Runtime_Baseline_Alignment_v0.1.md)、[IHR](../IHR-M2-B-01_Runtime_Baseline_Alignment.md)、[ATR](../ATR-M2-B-01_Runtime_Baseline_Alignment.md)、[CC v0.2](../CC-M2-B-01_Runtime_Baseline_Alignment_v0.2.md)。 |
| CB-01 Responses Provider Adapter（11-06） | 加入隔离 Responses Adapter，保留原 Chat Completions；首先 mock、合成 XLSX 和本地回读，之后负责人另行授权一次真实 Provider 合成测试。 | v0.2 初始冻结只准本地/Mock，禁止真实 Provider；ATR 因此保留“真实集成未跑”。11-06 负责人另给一次有界合成 Provider 授权，真实 Responses/CI 候选和独立回读成功后才补齐 Integration/Final Acceptance。它复用了上游已配置 SDK client 与 OpenAI API，不替代既有 Chat Completions；不能说初始 Mock 等于集成通过。来源：[CC v0.1](../CC-M2-CB-01_Responses_Provider_Adapter_v0.1.md)、[CC v0.2](../CC-M2-CB-01_Responses_Provider_Adapter_v0.2.md)、[IHR](../IHR-M2-CB-01.md)、[ATR](../ATR-M2-CB-01.md)。 |
| CB-02 Workbook Version/Artifact Service（11-06 至 11-08） | 版本、父子链、Candidate/Current/LastValid、SHA/附件绑定、原子 Accept、revision 和并发冲突处理。 | 初期测试有失败/错误；并发测试因环境约束一度 BLOCKED，负责人批准在现有开发库用两条独立连接和合成数据验证。最终按技术范围 FINAL ACCEPTED；生产留存策略、browser-backed RPC 等仍 OPEN。版本服务成为后续 M3/M4 核心复用资产。来源：[IHR](../IHR-M2-CB-02.md)、[ATR](../ATR-M2-CB-02.md)、[CC v0.3](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.3.md)、[并发 Amendment](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.3.1_Concurrency_Amendment.md)。 |
| CB-03 Workbook Validator（11-08 起） | 在 M1 `office_verify` 上增加 Candidate Expected Effect diff 与 typed Receipt，绑定源/候选字节、附件和版本，不推进 Current。 | 初期暴露 Expected Effect 预算、日期解析、夹具和报告问题；定向/全回归通过。它确实扩展了既有 verifier，但不是重新开发文件 Writer；复杂 Excel 公式/业务语义仍不由其计算。来源：[IHR](../IHR-M2-CB-03.md)、[ATR](../ATR-M2-CB-03.md)、[CC v0.2](../CC-M2-CB-03_Workbook_Validator_v0.2.md)。 |
| CB-04 Intent/Confirmation/Edit Orchestration（11-08 至 11-09） | 将当前 Thread、Session、父版本、附件 SHA、用户 Intent/Expected Effect 和确认绑定；仅通过正式 Accept 推进。 | 初次与中间自动化多次失败（flush、注册、重复参数、夹具等），修复后 222 项 Odoo 回归通过。Playwright/UI HVR 和真实 Provider 在该实施阶段没有完成，不能把自动化通过说成业务闭环。来源：[IHR](../IHR-M2-CB-04.md)、[ATR](../ATR-M2-CB-04.md)、[CC v0.2](../CC-M2-CB-04_Intent_Confirmation_Edit_Orchestration_v0.2.md)。 |
| CB-05 Retriever Integration（11-10） | 方案从独立 JSON Snapshot/Data Tool 提案，缩小为复用已注册 Retriever；中间版本先提出 `office.retrieve` 薄路由，随后 M2 v2.1.1 Tool Boundary Amendment 又规定 Route B 同时暴露既有 `odoo_record_retriever` 与 `office`、由 Agent 分别调用，不让 Office 代理 Retriever。 | CB-05 v0.2.2 的实现和自动化用户模拟确实执行了 `office.retrieve`，同一 Thread 两阶段读取联系人、两次 Candidate/Accept 和独立 XLSX 回读；最终 13 项 Odoo 测试通过。该证据证明当时薄路由被实现/测试，不证明它是后续 Route B 的最终工具边界。Provider 和真实浏览器 UI 未运行。来源：[CB-05 v0.1](../CC-M2-CB-05_Data_Tool_JSON_Refresh_v0.1.md)、[TDD v2.0.4 冻结补充](../../design/TDD_office_engine_m2_v2.0.4_CB05_Existing_Retriever_Integration_Change.md)、[CC v0.2.2](../CC-M2-CB-05_Existing_Retriever_Integration_v0.2.2.md)、[IHR](../IHR-M2-CB-05.md)、[ATR](../ATR-M2-CB-05.md)、[HVR 模拟](../HVR-M2-CB-05_Automated_User_Simulation.md)、[TDD v2.1.1 Tool Boundary](../../design/TDD_office_engine_m2_v2.1.1_CC07_ToolBoundary_Amendment.md)。 |
| CB-06 Finalize/Attachment Delivery（11-10） | 为已接受 Current 复用同一附件/SHA，发 Thread 附件卡并支持最终交付。 | UI Finalize 与附件卡通过，存储附件 bytes 可核对；内置浏览器未拿到真实下载文件/HTTP 结果，FR 保持部分/未完全验收。后来 Route B 真实下载证据在 CB-07/09 路径补齐，但不反写 CB-06 当时的 HVR 状态。来源：[IHR](../IHR-M2-CB-06.md)、[ATR](../ATR-M2-CB-06.md)、[HVR](../HVR-M2-CB-06.md)、[FR](../FR-M2-CB-06_Finalize_Attachment_Delivery.md)。 |
| CB-07 Route B E2E（11-10 至 11-11） | 将真实上传文件→Retriever→Responses/Hosted CI→Candidate→Accept/Finalize→附件下载贯通，并将 Validator 纳入真实文件结果。 | 首轮真实 UI Expected Effect 使用占位值，没形成 Candidate；`docProps/core.xml` 时间戳误拦截被修复。11-11 人工 UAT Thread 19293 有三轮联系人 XLSX（V1/V2/V3），逐轮 Accept/Finalize、旧单元格保留，并由下载 SHA 辅助核对；另一 HVR Thread 18804 有 V4/V5 连续编辑、Reject、Finalize 和浏览器下载。两条都是普通 XLSX 代表场景，候选验证等级仍 `PARTIALLY_VERIFIED`，不证明复杂文件能力。数据源使用原有 Retriever/ORM。来源：[IHR](../IHR-M2-CB-07.md)、[ATR](../ATR-M2-CB-07.md)、[HVR](../HVR-M2-CB-07.md)、[人工 UAT](../evidence/CB-M2-CB-07/HVR-RUN-010-8091-human-uat-20261111.md)、[Route B 简化 HVR](../evidence/CB-M2-CB-07/ROUTE-B-SIMPLIFICATION-HVR-REPORT-2026-11-11.md)、[FR](../FR-M2-CB-07.md)。 |
| CB-08 Readiness（11-11） | 针对真实 Provider 样式编辑、同 Thread 数据刷新和撤权后不复用旧数据进行集成验证。 | Provider 输出为真实文件，但 Accept 经相同 bytes 的 ReplayAdapter 分段回放；因此不是第二次真实 Provider 或完整 UI Agent HVR。新增 T2/T3 TransactionCase，无需改生产逻辑；有限验证证据进入 Final Acceptance，不是全面 ready 证明。来源：[IHR](../IHR-M2-CB-08.md)、[ATR](../ATR-M2-CB-08.md)、[HVR](../HVR-M2-CB-08.md)、[FR](../FR-M2-CB-08.md)。 |
| CB-09 Fileless Office Generation（11-11） | 用户批准在无源工作簿情况下由 Route B 新建 XLSX，复用同一 `office` Tool、Provider gate、版本、Candidate/Accept/Finalize 和附件交付。 | 初次 V2 被接受后 Finalize 无法解析 Current，最终通过 `_resolve_current` 修复并加回归；完整 240 项回归、真实 Thread 两轮创建/编辑、UI Accept/Finalize/下载 HTTP 200 与 XLSX 回读通过。验证等级仍 `PARTIALLY_VERIFIED`。这是经用户批准的范围扩展，不是未经授权业务限制。来源：[CC v0.1/v0.2](../CC-M2-CB-09_Fileless_Office_Generation_v0.2.md)、[IHR](../IHR-M2-CB-09.md)、[ATR](../ATR-M2-CB-09.md)、[HVR](../HVR-M2-CB-09.md)、[FR](../FR-M2-CB-09.md)。 |

#### CB-05 数据读取设计逐版演进及实际使用边界

| 日期 / 物理版本 | 当时方案及状态 | 实际事件、结果及事后界限 |
|---|---|---|
| 11-10，`Data Tool JSON Refresh v0.1` | 草案构想在 Office Tool 下新增 `refresh_data`，返回 typed JSON snapshot；内容包括 query/content fingerprint、full/incremental、身份、分页完整性、数据外发检查和候选来源追溯。状态为 DRAFT / NOT AUTHORIZED；要求了多项实施前 Owner Decision。 | 该版本没有实现/测试证据，不能说独立 Snapshot Tool 曾经上线。方案把问题从“取数交接”扩展到快照/一致性/外发/溯源契约，随后被简化；取消的条款不能反写成产品缺陷或历史功能。 |
| 11-10，TDD v2.0.4 Change + CC v0.2 | TDD Change 冻结但尚未授权编码；提出以唯一 `office` Tool 的 `retrieve` action 薄路由复用 Thread Retriever。v0.2 仍要求 Accepted Current 上下文，并写明从 `thread.tool_ids` 查 Retriever、以 `.execute()` 调用；保留 page 元数据和 ID。 | 这是从快照服务缩小到“现有 Retriever 薄路由”的候选方案，但当时仍把 Retriever 作为 Office 内部依赖，且把 Current 状态写成取数前提。不得将草案要求误当最终实现事实。 |
| 11-10，CC v0.2.1 | 根据评审，明确 `retrieve` 为只读查询，不因没有 Accepted Current 或版本变化而阻断；Retriever 绑定改为首选而非硬门禁；删除 snapshot/fingerprint/持久化来源要求，放宽集成证据层次，完整真人 UI/Provider HVR 转 CB-07。状态仍 DRAFT / NOT AUTHORIZED。 | 这一稿记录了必要的接口/职责收缩与验收边界调整，尚非实施授权。它没有规定对每个 Retriever 不绑定情形复制 ORM 查询，也要求先提供证据再裁定最小适配。 |
| 11-10，v0.2.2 冻结及首轮实施 | 冻结 CC 授权实现 `office(action="retrieve")`；其路由先于 Current 解析，使用 Thread 已绑定 Retriever 的 `.execute()`，不重写 ORM，也不使用 `sudo()`。 | 第一轮实现记录明确未有环境授权，故当轮未运行 DB/TransactionCase；后续获准在 `odoo18ce` 执行。首次测试遇到一个预期值问题（Document Revision fixture 初值被硬编码为 1），修正测试基线后，5 个 CC 方法 + 8 个 M1 Retriever 回归共 13 项通过。两阶段模拟用户 HVR 通过 Mock Candidate adapter，检查 V1→V2→V3、A-C 原值保留及 D 地址值；不是 Provider/浏览器/人工 HVR。IHR 首次回合与其 Runtime Addendum 时间/环境描述不同，后续补充是对前置状态的追加，不能合并成“首次直接运行成功”。 |
| 11-10，v2.0.4.1 HVR Amendment 草案 | 独立提出把 TDD/Plan 中真人 HVR 语句改成 Automated User Simulation；文件状态 DRAFT / NOT EFFECTIVE。 | 它不是 v0.2.2 生效的前置文件，也不能覆盖 v0.2.2 冻结契约。HVR 实际由 TransactionCase/Mock 完成，接受 API 经过正式 Office action，而非真实 Provider/UI；后者是证据等级限制。 |
| 11-10，M2 v2.1.1 Tool Boundary Amendment | 负责人要求 Route B 保留两个既有公开工具：Retriever 只读查询，Office 负责文件生命周期；从 TDD 中删除 `office.retrieve` 作为 Route B 查询入口。 | 这是边界再纠偏：既有 Retriever 不只是内部“被复用代码”，而是 Agent 可直接调用的独立工具；CB-05 的历史测试仍证明其适用 Thread 绑定路径曾工作，但不能证明后续 Route B 仍以 wrapper 为主要用法。后续 CB-07/CC-M4-02 的测试记录需按具体工具轨迹判断。 |

**冲突/评价分栏：** CB-05 IHR 的实施首轮写明“未获得环境授权、未运行 TransactionCase”，后续同一 IHR 的 Runtime Addendum 记录负责人授权后运行 `odoo18ce`、13 项通过；ATR/HVR/FR 与 Addendum 的后续测试相互印证。正确时间线是先未运行，后追加运行，非文档二选一。对“thin route 是否增加不必要职责”的评价只能说它后来被 Tool Boundary Amendment 移除出 Route B 契约；现有材料不证明它在生产中曾广泛使用，也不证明该窄路由形成了独立 ORM 查询重复建设。

#### CB-06～CB-09：文件交付、Route B 集成与无源创建的逐事件重演

本节依据两版 CB-06、CB-07/08/09 契约及对应 IHR/ATR/HVR/FR 逐份核对。表中“事实”是记录中的实施/运行记录；“当时判断”保留当时契约或报告用语；“事后评价”只评价证据能支持的范围；“负责人决策”与同期测试事实分开。

| 日期 / 物理记录 | 历史事实与当时判断 | 失败、修复和复测 | 负责人介入 / 事后评价 |
|---|---|---|---|
| 11-10，CB-06 v0.1 → v0.2 | v0.1 只读审计指出 Candidate B 尚缺 `office(action="finalize")`、Thread assistant 消息/附件卡片路由；虽已有 Version Service 的 `record_finalize_reference`，它只绑定引用，不会创建交付消息。v0.1 以冻结 TDD 为准，把 `PARTIALLY_VERIFIED` 正式交付资格列为阻断裁决项，并要求浏览器真实下载及 CB-05 联系人 V3 交付 HVR。v0.2 将单一 `office` 增加 `finalize`，接受通过现行服务有效 Accept 的 Current（含 PARTIAL），明确 Finalize 不重验、不升等。 | v0.2 实施后，6 项聚焦自动化通过；报告称 250 项 M2/M1 回归通过。真实 Discuss 工具调用、附件卡片、当前用户 ORM 字节 SHA 和 XLSX 回读通过；内置浏览器下载没有返回文件/HTTP 证据，CC-05 联系人 V3 的 Finalize HVR 未运行。FR 因此仍写 `HVR partial; not ready for Final Acceptance`，不能用后续 CB-07/09 的下载证据回写成 CB-06 当时已通过。 | v0.2 的 PARTIAL 交付规则是负责人裁决后的契约变化，不是验证器测试推出的业务事实。事后看，系统层已证明可交付和字节一致，但浏览器实际下载与联系人工作簿具体场景当时仍未证实。来源：[v0.1](../CC-M2-CB-06_Finalize_Attachment_Delivery_v0.1.md)、[v0.2](../CC-M2-CB-06_Finalize_Attachment_Delivery_v0.2.md)、[IHR](../IHR-M2-CB-06.md)、[ATR](../ATR-M2-CB-06.md)、[HVR](../HVR-M2-CB-06.md)、[FR](../FR-M2-CB-06_Finalize_Attachment_Delivery.md)。 |
| 11-10～11-11，CB-07 冻结契约与早期 HVR | v0.2 将 Route B 初始 Candidate、两种工具边界、真实 Responses/Hosted CI、多轮编辑、验证、Accept/Reject、Finalize/下载，以及原跨层回归合并进一个 CC。实现前还要求 TDD/ADR/Plan 版本同步。第一轮真实 UI Thread 18271 由 Agent 成功调用 Retriever 读取 3 条合成联系人；随后 `office(edit)` 因 `expected_effect_invalid` 被拒，Expected Effect 中出现全工作簿范围和占位工作表/单元格名，`operation_executed=false`，没有调用 Responses/CI，也没有 Candidate。 | 另一个独立问题是 Candidate 2354 的 `docProps/core.xml` `dcterms:modified` 时间戳差异被误判。历史文件离线重放显示 2353 因目标单元格未改变应保持 FAILED，2354 的 9 项目标单元格变化可 VERIFIED；修复只允许合法 modified 元数据变动，危险结构及未授权内容仍拒绝。修复后真实 UI 再试一次仍因 Agent 提交无效 Expected Effect 而停止，未产生 Candidate。该结果证明 Validator 修复不等于 Agent 输入问题已解决。 | 这是两类根因：验证器对元数据的误判是已确认的实现缺陷；Expected Effect 占位输入则是 Agent/接口契约无法衔接的实际阻断。二者不能合并成“Validator 不稳定”。来源：[CC v0.2](../CC-M2-CB-07_Route_B_End-to-End_Integration_v0.2.md) §3、§10、§16；[IHR](../IHR-M2-CB-07.md)；[ATR](../ATR-M2-CB-07.md)；[HVR](../HVR-M2-CB-07.md)。 |
| 11-11，CB-07 Route B 简化与关闭 | 一次真实 UI 复验显示 Provider 的只读 Inspection/Plan 路径并非正常 Office 调用链实际使用；同时精确 Expected Effect/Inspection ID 让模型承担了服务端可信来源和版本事实，且曾拦住有效工作簿。后续实现移除独立 `plan`/`inspect_workbook` 路径和 Agent 提交的 inspection/effect digest/SHA/revision；改为单次 `office(action="edit")`，由服务端绑定 Thread/Current 的字节、SHA、Revision，记录可观察 `actual_effects`。 | 首轮占位 Expectation 失败保留为失败证据。之后 Codex UI Thread 18804 完成 V4 新建国家 Lookup 表、V5 改表头、Reject、Finalize 与浏览器下载；独立 ZIP/openpyxl 回读通过。另有负责人在 Thread 19293 报告三轮姓名/电话/邮件、地址、国家编辑；ORM/文件回读核对 3096→3098 父链、每轮 Accept/Finalize、原内容保留和 SHA。工作簿仍为 PARTIALLY_VERIFIED。自动化最终 `tests.result=236`、0 failed/0 errors，但 `tests.stats=252+28` 与 236 不符，原因未解。 | 负责人批准关闭时把范围限定为“普通 XLSX 多轮编辑及交付”，而不要求全部复杂 Excel 特性；这是验收范围决策，不是全格式能力证明。简化去除了实际未用的检查链和过度精确的 Agent 参数，但保留 Candidate、权限、硬性文件安全、Accept/Reject、版本/SHA 和 Finalize。来源：[Route B 简化 HVR](../evidence/CB-M2-CB-07/ROUTE-B-SIMPLIFICATION-HVR-REPORT-2026-11-11.md)、[人工 UAT](../evidence/CB-M2-CB-07/HVR-RUN-010-8091-human-uat-20261111.md)、[FR](../FR-M2-CB-07.md)。 |
| 11-11，CB-08 定向补证 | CB-08 将 Implementation Plan 的 18 个映射项与 CC-07 既有证据逐项盘点；仅针对普通样式修改、同 Thread 重新查询是否取到数据新值、Record Rule 撤权后不复用旧读取结果补证。无意重开 CB-07。 | T1 真实 Responses/Hosted CI 产生了真实 Provider Candidate 3107；第一次读取脚本把跨工作簿 `StyleProxy` 对象直接比较，导致 Odoo Candidate 事务回滚。自动审查不批准第二次真实 Provider 请求，故把 SHA 完全相同的 Provider 输出通过 ReplayAdapter 进入新的 Candidate/Accept 事务，得到 3109。它是分段证据，不能叫同一次真实 Provider/UI HVR。T2/T3 为合成事务测试，验证二次读取能看见新值、撤权后返回空结果且没有 Provider/Candidate/Current 副作用。IHR 称无产品服务改动；最终 FR 建议 Final Acceptance，已读记录未见负责人关闭决定。 | 这次独立文件回读测试代码自身先有错误，后以语义合适的解析样式 ID 比较修正；产品文件结果的受控目标值/非目标值断言没有被放宽。它只补三条窄缺口，没有证明复杂 Excel 全保真，也不是 UI Agent 全链路。来源：[CC-08](../CC-M2-CB-08_Integrated_Regression_Release_Readiness_v0.1.md)、[IHR](../IHR-M2-CB-08.md)、[ATR](../ATR-M2-CB-08.md)、[HVR](../HVR-M2-CB-08.md)、[FR](../FR-M2-CB-08.md)。 |
| 11-11，CB-09 v0.1 → v0.2 与 fileless 两轮 HVR | v0.1 以只读审查发现现有 `edit`、Responses Adapter、Session、Candidate 来源都要求有输入 XLSX；`create`、直接 V1/Current 以及 Partial 交付与 SRS/TDD 的首次 Candidate→Accept 规则冲突，列为负责人裁决。v0.2 按负责人裁决新增同一 `office` Tool 的 `create` action；无源创建通过必要文件检查后直接登记 V1/Current 并交付，允许 PARTIAL 但披露未知范围；后续已有工作簿编辑仍走 Candidate→Accept/Reject。负责人明确豁免 SRS/TDD/Plan 对齐作为本 CC 实施前置条件，上游文件未同步。 | 合成文件less HVR 首轮因 Thread 未选中 `office` 而无工具调用；用户通过既有选择器启用后才成功，说明工具可见性是当时的实际前置。创建 V1、编辑为 V2 Candidate、Agent 正式接受后，Finalize 返回 `context_unavailable`。根因已定位 `_resolve_current()` 只允许 `initial` 版本，误拒合法 accepted `edit` 版本。最小修复允许 fileless Session 当前版本是受控 initial/edit/restore，同时保留根版本无伪造父链、后续版本必须有 parent 的检查；新增 1 项回归。随后完整回归记录 240 tests 通过。真实产品 HVR Thread 19915 又暴露无附件/无 Session 的 fileless 新请求在 Provider Schema 建立前未绑定 Office/Retriever；Agent 曾要求上传并返回 CSV 文本。通用请求激活/工具绑定修复后，同 Thread 真 Retriever + Provider 建立 5 产品工作簿并下载，数据字段逐项匹配，验证等级仍 PARTIAL；修改后仅有两项焦点 TransactionCase，240 项完整回归早于该工具绑定修改。 | 本案包含三个层次：负责人主动授权 fileless 能力并豁免设计基线对齐；实施缺陷一是 fileless V2 Current 解析；实施缺陷二是新 Thread 工具暴露。二者均有真实失败到最小修复/复测证据。业务能力 HVR 仅覆盖 5 条产品记录和简单 XLSX，不证明任意规模、复杂格式或 Service Validator 能证明业务完整性。来源：[CC v0.1](../CC-M2-CB-09_Fileless_Office_Generation_v0.1.md)、[v0.2](../CC-M2-CB-09_Fileless_Office_Generation_v0.2.md)、[IHR](../IHR-M2-CB-09.md)、[ATR](../ATR-M2-CB-09.md)、[HVR](../HVR-M2-CB-09.md)、[补充产品 HVR](../evidence/CB-M2-CB-09/HVR-products-discuss-20261111.md)、[FR](../FR-M2-CB-09.md)。 |

**同日先后顺序的边界：** 上述文件记录日期集中在 11-10/11-11；对没有时间戳的同日 CC 起草/冻结先后，本复盘按已知依赖关系排列，不推断精确小时顺序。尤其 CB-08 的“建议最终接受”不等于最终关闭；CB-09 FR 则明确记录负责人最终接受。CC 编号和状态标签不是实际运行证据。

#### CB-02 契约演进与验收返工（逐版复盘）

CB-02 不是一次写定后按原样通过的服务实现。以下按契约版本、集成状态和负责人决策分开记录；11 月 8 日 Amendment 是原 CB-02 技术范围接受后的后续窄扩展，不能倒写成 11 月 7 日验收失败。

| 日期 / 文档节点 | 当时目标、判断或决策 | 实际运行、问题和后续状态 |
|---|---|---|
| 11-06，v0.1 Draft | 定义从 M1 已验证首版起建立 V1→Vn 版本链：分离 Session/Proposal/Provider/Version 身份，保存真实附件 SHA、parent、状态、current/last-valid、并发 revision；明确不写文件内容、不调用 Provider、不替代 Validator。该版尚未冻结/授权编码，并把字段复用、版本模型、附件规则留给实现前差异审计。 | 是版本服务的契约起点，不是实现完成证据。草案指出当时 `office.mapping.session` 和 `office.document.request` 可供复用绑定与 SHA，但没有完整父链和双指针。来源：[CB-02 v0.1](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.1.md)。 |
| 11-06，v0.2 Draft | 只读差异审计后增加了分模型字段映射、V1 验证证明、typed `ValidationReceipt`、current/Document revision 分离、附件私有不可变、锁/幂等和并发数据库级测试；同时发现 v0.2 对历史版本恢复的建议与冻结 TDD §5.4 冲突，标为 BLOCKER，不自行改 TDD。 | 设计细节和证据要求显著增多；此时仍是 Pending Final Review，没有通过把风险隐藏在实现内来消解冲突。负责人后续选择按冻结 TDD 语义在 v0.3 纳入恢复版本。来源：[CB-02 v0.2](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.2.md)、[CB-02 v0.3](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.3.md)。 |
| 11-06，v0.3 冻结 | 负责人批准按 TDD 的恢复语义：旧版本只读，恢复生成新的 recovery candidate/version、重新验证、不沿用旧确认；按合同授权实施，原先版本设计前置中的 SRS 修订要求被负责人明确豁免。 | 冻结契约继续要求真实 ORM 权限、receipt 绑定、状态/指针原子性和并发竞态；CB-02 本身仍不包含 Provider、实际文件 Validator、UI Finalize。来源：[CB-02 v0.3](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.3.md)。 |
| 11-07，首次集成被环境与运行基线阻断 | IHR/ATR 记录 8091 页面 ORM 可读，但独立 PostgreSQL 连接无响应；Apps Upgrade 报 `model_office_workbook_version` 外部 ID 缺失，工作区新增模型未进入正在运行的 registry。 | 没有 TransactionCase/断言运行；不把 ORM 页面读取或失败升级算 PASS。之后获负责人授权用现有 `odoo18ce`、受控停止/重启 8091 完成升级，未新建 DB。来源：[IHR-006/ATR-RUN-004](../IHR-M2-CB-02.md)、[ATR-RUN-004/005](../ATR-M2-CB-02.md)。 |
| 11-07，首轮 TransactionCase 和两轮修复 | 起始完整运行 203 个测试方法，1 failed、19 errors。证据把错误拆成：18 个 CB-02 fixtures 试图让普通用户创建无 ACL 的联系人；M1 RenderBridge 和 Private Skill 两个 mock 未接受新增 `version_binding` 参数；另有 CB-02 定向剩余 3 errors：公司必填扩展字段、附件无可访问 Session 绑定、合法 `PARTIALLY_VERIFIED` 状态迁移不允许。 | 没有放宽生产 ACL；修复测试数据/双 M1 mock 及状态迁移。CB-02 定向 18 项由 0 failed/3 errors 复跑至 18/18；M1 两路径定向 23/23。完整 203 方法中 202 未跳过、1 个 browser-backed RPC 因缺 `websocket-client` skip，0 failed/errors。之后另做统计核对，说明 241 个 `tests.stats` 记录并非 241 个测试方法。来源：[ATR-RUN-005](../ATR-M2-CB-02.md)、[测试计数分析](../evidence/CB-M2-CB-02/test-count-analysis-20261107.md)。 |
| 11-07，并发验收条款修订 | 冻结 CC 原要求 disposable DB；负责人只授权 `odoo18ce`，不足以自动改条款。IHR-007 先保留 BLOCKED，审查现有 runner 后发现它把任意异常当成竞态败方，不能用来证明 one-winner/stale-loser。负责人随后批准 v0.3.1：允许非生产库专用唯一标记合成版本链；并发必须是独立 cursor/事务，只有明确 stale/revision 或 SerializationFailure 才可作为败方结果，异常清理不可能时准许保留合成链。 | 修正 runner 的异常分类、连接 PID、锁等待时限后，独立 backend PID 37490/37491 竞争；103 唯一成为 current，102 事务收到 SerializationFailure，重试时明确返回 `WORKBOOK_VERSION_STALE`。current/last-valid/revision、三版本附件绑定和 SHA 独立回读一致。保留合成链由负责人明确批准。来源：[v0.3.1 Amendment](../CC-M2-CB-02_Workbook_Version_Artifact_Service_v0.3.1_Concurrency_Amendment.md)、[ATR-RUN-006 / IHR-008](../ATR-M2-CB-02.md)、[并发证据](../evidence/CB-M2-CB-02/concurrency-run-20261107_authorized.log)。 |
| 11-08，Intent Binding Amendment | 原服务以版本、来源消息、权限、Effect/Receipt 等保证 Candidate 可接受，但依赖 CC-04 后续编排时暴露两项需要版本服务表达的事实：候选属于哪一轮真实用户意图，以及 Accept/Reject 的授权事实是否精确覆盖 Candidate Effect。负责人批准窄修订；保留 `source_message_id` 的首轮上传语义，新增每轮 `intent_message_id`、服务端 typed authorization/rejection、`verified → rejected`，不另建授权模型或第二套 Current。 | 这是 CB-04 依赖前的新增边界，不撤销原 CB-02 Final Accepted。Amendment 首次静态实现后因无已授权隔离 DB，Odoo Integration 为 BLOCKED；负责人随后授权在现有 `odoo18ce` 合成环境升级与测试。来源：[Amendment 冻结稿](../CC-M2-CB-02_Candidate_Acceptance_Intent_Binding_Amendment_v0.1_FROZEN.md)、[ATR §17–18](../ATR-M2-CB-02.md)。 |
| 11-08，Amendment 集成首轮与复测 | 初轮完整日志 214 个测试方法启动，0 failed / 11 errors。检查记录明确归因：6 个测试将异常元组传给 `assertRaises`；4 个 Review 判定依赖数据库与 Python 时钟比较；1 个 FAILED Candidate 用例没有提供 typed authorization，因此未抵达目标状态断言。 | 修复为 Candidate 创建时服务端 Thread message watermark（防止 Candidate 之前的旧消息授权）、异常类型断言和完整绑定的失败授权用例。定向 20 项通过；完整两模块运行 215 个方法，0 failed/0 errors，其中 1 个 browser-backed RPC 因缺依赖 skip，实际 214 个运行通过；更新后的 Amendment 并发 runner 也独立通过。原始失败日志保留。来源：[ATR Amendment §17–18](../ATR-M2-CB-02.md)、[IHR Amendment 记录](../IHR-M2-CB-02.md)、[首轮日志](../evidence/CB-M2-CB-02/cb02_amendment_transactioncase_20261108.log)、[定向日志](../evidence/CB-M2-CB-02/cb02_amendment_targeted_20261108.log)、[全量日志](../evidence/CB-M2-CB-02/cb02_amendment_full_20261108_retry1.log)。 |

**事后评价：** 该迭代同时包含必要的状态/字节一致性边界、因 Odoo 测试环境而产生的 fixture/runner 修复，以及后续编排暴露的意图/授权绑定扩展。不能把 11 月 8 日的 Amendment 当成原版本服务从未通过；也不能因为 Amendment 最终通过就抹掉其首轮 11 errors 和前置环境阻断。是否应在一开始将“用户意图与候选授权绑定”放入版本服务设计、还是由编排层负责，属于职责边界设计复盘；文件证明当时在 CB-04 依赖时才形成该需求，不能据此断定之前已明确需求而被漏做。

### 3.3 多轮修改失败与路由缺陷的逐轮证据

| 时间 / Thread 或测试 | 用户任务与实际观察 | 当时/后续根因判断 | 修复、复测和边界 |
|---|---|---|---|
| 10-28 Thread 4404 Native Chat | 真实 `gpt-5.6-luna` 通过 Odoo 原生聊天调用 Retriever、Office Context、Mapping Preview；合成 XLSX 的 `B1` 经 ORM 回读正确，界面显示预览附件。没有正式输出或 Finalize，负责人下载确认等待中。 | 数据外发字段基线最初拒绝 Retriever 的技术 `id`；经临时范围调整后，空域又被服务拒绝；早期调用还遇 `reasoning_effort` API 参数不兼容。真实 UI 文件选择器没上传成功，附件经已授权 ORM 方式挂载。 | 证明的是 Route A 单字段真实 Provider 到预览，不是文件上传、用户确认/正式交付或复杂业务任务通过。来源：[Thread 4404 HVR](../HVR-M2-NATIVE-CHAT-REAL-OPENAI-20261028.md)。 |
| 10-29 Thread 6306 | 通用两段 DOCX 联系人模板，经真实 Provider 自主调用 Retriever、prepare context、save preview；真实浏览器下载，两个段落回读与联系人名/邮箱一致。 | 初次请求在旧 Python 进程上因 `reasoning_effort` 参数不兼容返回 HTTP 400，重启后成功；只覆盖直接文本字段和预览。 | 是窄切片正向证据，没有正式 Accept/Finalize，也没有覆盖同日 Thread 5180 的多轮复杂编辑失败。来源：[Generic Office HVR](../HVR-M2-GENERIC-OFFICE-20261029.md)。 |
| 10-29 Thread 5180 | 多轮真实 UI：首轮有预览；第二轮要求地址使用 delivery 而非 invoice，但输出未实质改变且历史受先前尝试影响；后续“数量 ×2”没有进入工具参数；公式仍为 `D*E`；再要求添加净重/修改，最终为 `confirmation_required`，未 Finalize。 | 同期证据首先暴露跨轮意图/操作路由不稳定；后续 Postmortem 对具体 Router 实现追因，不能把整条失败只归为 LLM 能力。 | 该 HVR 作为业务完整链失败保留。后续 router fix 给澄清/问题只读路径、比较 Proposal 变化后再报告更新，并取消 B4/B7 硬编码；定向对话链 14 项、全 Addon 103 项回归通过。自动化回归通过是路由实现修复证据，不覆盖 Thread 5180 的所有业务任务。来源：[多轮 HVR](../HVR-M2-MULTI-TURN-CONVERSATION.md)、[Postmortem](../POSTMORTEM-M2-MAPPING-CONVERSATION-ROUTER.md)。 |
| 10-30 Thread 7501 与 Thread 7661 | 一次文件流首轮成功；同一 Thread 后续新增操作只触发上下文读取，未生成新预览；另一个 Thread 7661 是独立实验，不能和 7501 合并成一次连续通过。 | 失败现象是用户增量编辑没有形成有变化的 Candidate；“确认已更新”与实际文件版本必须分别核对。 | 对话路由修复后新增“Proposal 无变化不得报告已变更”约束。原记录的多轮验收仍 FAIL/未完成，不因局部后测通过而重写。来源：[M2 conversational HVR](../HVR-M2-CONVERSATIONAL-FLOW.md)、[M2 Generic Office HVR](../HVR-M2-GENERIC-OFFICE-20261029.md)。 |
| 11-03 至 11-05 | 文档/Office 编辑分阶段 TV 与 CB 讨论发现，受限 Mapping 合同和动态行可满足一部分表单映射，但不能自然覆盖用户要求的通用文件内容编辑；多份阶段 TV 的具体覆盖和状态见版本化报告。 | 11-06 的 Architecture Change Assessment 将差距提升为路线问题并要求比较，不是当时已经批准切换。 | 本次路线复盘只把 11-06 assessment 当作正式提出路线评估的可追溯节点。报告缺乏证据证明 AI 在更早时主动提出 Route B，归因仍 UNKNOWN。 |
| 11-10 至 11-11 CB-07 Route B 调用简化 | 初始候选流程另设 inspection/plan 请求，并要求模型给出精确 Expected Effect/版本字段；真实 HVR 与代码路径检查显示另一个只读 Provider 请求及 Inspection Schema 不在正常 Office 调用中被实际使用，严格 Expected Effect 还曾拦截合法文件。 | Route B E2E 将每轮改为单一 `office(action="edit")`；服务端从 Thread/Current 解析输入 bytes 和版本，记录 actual effects/risk facts；业务语义不完整则保留 `PARTIALLY_VERIFIED`，交给现有用户 Accept/Reject。 | 这是简化 Provider 调用和服务端可信绑定，不是取消用户确认。危险结构、权限、Candidate/Current、版本与 SHA 门禁保留；真实覆盖仍限普通 XLSX。来源：[Route B 简化 HVR](../evidence/CB-M2-CB-07/ROUTE-B-SIMPLIFICATION-HVR-REPORT-2026-11-11.md)。 |
| 11-11 Thread 19915 fileless create | 初始新建请求没有 Retriever/Office 工具调用，Agent 要求上传后转成 CSV 文本；后续绑定现有 Retriever+Office 后，真实 OpenAI Responses API + Hosted CI 生成五产品 XLSX V1，真实下载核对五行/字段、SHA、Current/LastValid、delivery。 | 根因定位为 Tool exposure/route activation：早期 `LLMThread.generate()` 只在附件或活跃 Office Session 存在时绑定 Office 工具；fileless create 没附件，Provider 请求因此缺少现有工具与 Office guidance。 | 增加通用请求识别后复用既有 `office(action="create")`。两项焦点自动化通过；修改前的 240 项全量回归不代表本次微调后的全量回归。HVR 仅证明五条产品档案和简单 XLSX 路径。来源：[CB-09 Thread HVR](../evidence/CB-M2-CB-09/HVR-products-discuss-20261111.md)。 |

**多轮失败与后补成功的边界：** 10-30 的 Thread 7661 追加记录显示，四轮原始指令中前三轮各产生新附件；第四轮“没有净重数据就留空”没有生成重复附件，系统回“当前预览无需变更”。之后额外纠正才触发 Proposal parser 的 `invalid_mapping_shape`，修复显式空值映射后生成最终附件；工作簿回读正确，但严格的“四轮每轮都能落实用户意图”的完整验收仍为 **FAIL**，不能用后补纠正覆盖。另一条当前浏览器 Thread 7501 第一轮产出附件，第二轮只返回 Context、没有新 Provider 总结/新附件，第三四轮未执行；它是独立主线程，不能与 Thread 7661 拼接成完整成功。证据：[10-30 HVR 追加记录](../HVR-M2-MULTI-TURN-CONVERSATION.md)、[Thread 7501 复测](../HVR-M2-MULTI-TURN-CONVERSATION.md)、[Router Postmortem](../POSTMORTEM-M2-MAPPING-CONVERSATION-ROUTER.md)。

**用户与系统责任的分离：** 用户在 Thread 5180 提供了业务修改要求；Agent/编排实现未将其稳定落实到新的工具输入和工作簿；之后 Postmortem 将一部分问题定位到 Router 的默认分支、无条件回复和固定单元格映射。用户要求修正“系统自己说已更新但数据没变”属于对实现错误的纠偏，不应被记为新增业务需求。Route B 决策则是更高层的技术路线裁决，不能由该次 HVR 单独推出。

## 4. 返工、复用与路线质量

### 4.1 可确认的复用

- Odoo 原生 ORM、ACL、Record Rules、`mail.thread`/附件、事务和 Discuss UI；没有另建数据库/文件系统权限框架。
- Odoo-LLM 线程、Provider、工具循环与消息上下文；M2 新增 Responses Adapter 以保持原 Chat Completions 兼容。
- OpenAI Responses API 与 Hosted Code Interpreter 承担文件执行；本地 Odoo 承担权限、状态、验证、版本与确认。
- M1 Core/Verifier、M2 Session/Version/Receipt 后续分别被 Route B/M3/M4 复用；CB-05 从独立 Data Tool 转向已有 Retriever 是直接复用纠偏。

### 4.2 重复投入与复杂度来源

证据显示 M2 不只是“一个 Excel 工具”：它在两条路线中先后构建了 Mapping Session/Card/Skill，再构建 Responses Adapter、Candidate Version Service、Validator、确认编排、数据检索接入、Finalize、真实 E2E 与无源创建。Route A 在正式 Route B 决策后不再承担通用文件内容生产主路径，Mapping/Card/动态行等资产因而存在部分沉没投入；这些组件不是严格意义上的重复实现，因为目标与状态责任不同，但其被后续继续使用的比例、维护成本和下线情况没有统一资产清单，量化程度 **UNKNOWN**。

工程复杂度由多阶段授权、开发库/Provider 门禁、历史版本一致性、Candidate 接受的并发安全、自动化/真实 UI 证据分层及连续编辑要求共同产生。另一方面，CB-02/03/04/06 被拆成多个相互依赖 CC；M1 与 M2 原有 Session/附件/验证基础也在新版本服务中重新建立绑定，这提高了可审查性但增加了文档、冻结/变更和跨 CC 追溯成本。不能由文件数量直接认定过度设计。

### 4.3 失败/返工与时间分析

- Mapping Router 的问题不是“LLM 幻觉”单因：普通文本默认走修改分支、疑问过期时重渲染、Proposal 未变化仍固定声称已更新。由服务端路由和事实回复依据缺陷引起，后记记载 14 项对话链回归和 103 项完整 Addon 运行通过。来源：[Router Postmortem](../POSTMORTEM-M2-MAPPING-CONVERSATION-ROUTER.md)。
- Route B 的真实 UI 第一次 Expected Effect 占位符被拒、Verifier 因 `docProps/core.xml` 时间戳误判、Fileless V2 Finalize Current 解析失败均有明确失败与修复链。它们是实现/契约适配缺陷，不能据此说 Hosted CI 路线本身不成立。
- 起始到末期跨度约 20 个自然日期；无法从 IHR/ATR 还原纯开发、TV、测试、审批等待的工时，所有分项工时 **UNKNOWN**。ADR 测得两轮 API/CI 调用和 token，不等于开发耗时。

## 5. AI 设计判断和人工路线纠偏

- **正向判断：** Adapter 隔离、Version Service、Candidate 与 Current 分离、typed Validation Receipt、正式用户 Accept、复用 Odoo 原生附件及真实 Hosted CI 路线都形成了可验证边界；CB-05 最终未扩成第二个公开 Retriever，展示了对既有工具复用的修正。
- **路线识别：** 路线受限的问题（`repeat_rows_not_renderable`、有限操作集不足以覆盖通用自然语言编辑）在 11-06 的变更评估和 11-10 ADR 中被作为路线级问题，而非只继续加映射规则。材料能证明评估/TV/批准顺序；不能证明 AI 在没有用户提示时主动提出路线替换，是否主动发起为 **UNKNOWN**。
- **先实施、后切换的风险：** M2-002～006 已产生的 Mapping Session/Card/Skill 资产在 Route B 成为主路径后范围下降，显示早期实现与技术路线评估的先后没有完全解耦。Route B Adapter/Version Service 又在正式 ADR 前后并行推进，令“已验证基础设施”与“已批准产品路线”边界复杂。现有记录不足以把这归咎单一角色；应作为流程观察。
- **人工决策：** 负责人在 11-10 冻结 Route B；CB-05 将独立 Data Tool 改为现有 Retriever；CB-09 明确批准无源新建工作簿；多项 OPEN/HVR 未完成状态按技术范围/保留项处置。数据库标识存在证据差异：M2 部分 IHR 记录写 `odoo18ce`，后续 M3/M4 用户指令明确限定使用现有开发库 `odoo18e_llm`。现有资料不能证明前者是后者的别名、迁移前名称或独立数据库，也不能据此推断期间发生过数据库迁移；实际关系 **UNKNOWN**。

### 5.1 历史事实、当时判断、事后评价与负责人补充事实

| 类别 | 本阶段可核实内容 | 证据边界 |
|---|---|---|
| 历史事实 | 10-29 Thread 5180 多轮编辑没有落实；CB-04/07/09 有各自自动化、Provider、UI、下载和验收状态；11-06 已有 Route B assessment/TV/部分基础实施；11-10 ADR 才正式冻结 Route B。 | 应按具体 Thread/CC 状态核对，不能拿后续成功覆盖更早失败。 |
| 当时判断 | 早期 M2 按显式 Mapping + 本地确定性写入推进；11-06 将有限 mapping 操作集不能覆盖通用文件编辑提升为路线待评估；11-10 ADR 以 Hosted CI 承担文件内容生成、Odoo 保持权限/候选/确认。 | 这些是不同日期的设计判断；11-06 是建议与比较阶段，不是切换授权。 |
| 事后评价 | Route A 先实施 Mapping/Card/Skill，正式比较前已投入；Route B 后这些资产退出通用文件生产主流程，但不能仅凭路由变更称之为无用或已删除。Route B 的 Adapter/版本/验证/确认也承担与本地 Writer 不同的职责。 | 没有全阶段组件调用/维护成本遥测，沉没成本与长期复用比率无法量化。 |
| 负责人补充事实/裁定 | 负责人冻结 Route B、将 CB-05 改为复用现有 Retriever、批准无源建表并维持 Candidate/Accept/Finalize；多轮 HVR 中对 Agent 的“无变化却声称已更新”作纠正。 | 审批/用户指令可能来自当前会话而非同期文件；按决策事实引用，不伪装成同期 ATR 或 AI 主动判断。 |

## 6. M2 实际状态

- **阶段成果：** Route B 简单 XLSX 真实 Provider 和 Odoo UI 多轮生成/编辑、Candidate/Accept/Finalize、真实下载已有证据；Fileless create 已被验证；M1 安全与文件组件保留。
- **不可泛化部分：** 不代表所有 Excel 特性、复杂公式/聚合、大规模数据、所有 Provider/业务用户权限和所有工作簿结构均通过。
- **早期未满足项：** M2-004/005 曾有 `FROZEN WITH OPEN ITEMS`、`NOT SATISFIED/PARTIAL`；后续 CB-07/09 的新验收证明新 Route B 指定范围，不改写这些历史 FR。
- **关键技术遗留：** 部分 HVR 只证明 UI Finalize/附件卡，浏览器下载未观察；测试汇总数字不一致、Provider 外发/账单等边界有明确 UNKNOWN；真实 Route B 验收等级经常保留 `PARTIALLY_VERIFIED`。

## 7. 证据索引

- [M2 SRS](../../requirement/SRS_office_engine_m2_ai_mapping.md)
- [M2-002 Provider Usage CC](../CC-M2-002_provider_usage.md) / [IHR](../IHR-M2-002_provider_usage.md) / [ATR](../ATR-M2-002.md) / [FR](../FR-M2-002_provider_usage.md)
- [M2-003 Mapping Session CC](../CC-M2-003_mapping_session.md) / [IHR](../IHR-M2-003_mapping_session.md) / [ATR](../ATR-M2-003.md) / [FR](../FR-M2-003_mapping_session.md)
- [M2-004 Mapping Card CC](../CC-M2-004_owl_mapping_card.md) / [IHR](../IHR-M2-004_owl_mapping_card.md) / [ATR](../ATR-M2-004.md) / [HVR](../HVR-M2-004_owl_mapping_card.md) / [FR](../FR-M2-004_owl_mapping_card.md)
- [M2-005 AI→M1 CC](../CC-M2-005_ai_to_m1_end_to_end.md) / [IHR](../IHR-M2-005_ai_to_m1_end_to_end.md) / [ATR](../ATR-M2-005.md) / [HVR](../HVR-M2-005_ai_to_m1_end_to_end.md) / [FR](../FR-M2-005_ai_to_m1_end_to_end.md)
- [M2-005 Dynamic Rows CC v0.2 Draft](../CC-M2-005_dynamic_mapping_v0.2_Draft.md) / [v1.0.0](../CC-M2-005_dynamic_mapping_v1.0.0.md) / [IHR](../IHR-M2-005_dynamic_rows.md) / [ATR](../ATR-M2-005_dynamic_rows.md) / [HVR](../HVR-M2-005_dynamic_rows.md)
- [M2-006 Private Skill CC](../CC-M2-006_private_skill.md) / [IHR](../IHR-M2-006_private_skill.md) / [ATR](../ATR-M2-006_private_skill.md) / [HVR](../HVR-M2-006_private_skill.md) / [FR](../FR-M2-006_private_skill.md)
- [M2 TDD v1.0](../../design/TDD_office_engine_m2.md)、[v1.1](../../design/TDD_office_engine_m2_v1.1.0.md)（Route A 冻结基线）
- [M2 TDD v0.1](../../design/TDD_office_engine_m2_v0.1.md)、[v2.0.0](../../design/TDD_office_engine_m2_v2.0.0.md)、[v2.0.1](../../design/TDD_office_engine_m2_v2.0.1.md) 与 [v2.0.2](../../design/TDD_office_engine_m2_v2.0.2.md) 及 v2.0.3 草案
- [M2 Candidate B TDD v2.0.2](../../design/TDD_office_engine_m2_v2.0.2.md)、[v2.0.3](../../design/TDD_office_engine_m2_v2.0.3.md)
- [M2 Route B TDD v2.1.0（最终冻结设计）](../../design/TDD_office_engine_m2_v2.1.0_LLM_Native.md)
- [M2 Plan v2.0.2（冻结计划及后续补充/豁免）](../IMPLEMENTATION_PLAN_office_engine_m2_v2.0.2.md)
- [Route Change Assessment v0.1](../ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.1.md)、[v0.2](../ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.2.md)
- [Route B ADR v1.0](../../design/ADR-OFFICE-20261110-001_v1.0.md)、[CC-07 Tool Boundary Amendment](../../design/ADR-OFFICE-20261110-001_v1.1_CC07_ToolBoundary_Amendment.md)
- [Route B 测试与交付报告索引：M2 CB-01～09 的 CC/IHR/ATR/HVR/FR](../CC-M2-CB-01_Responses_Provider_Adapter_v0.2.md)
- [M2 Architecture and Code Review](../M2_ARCHITECTURE_AND_CODE_REVIEW.md)
- [Mapping Conversation Router Postmortem](../POSTMORTEM-M2-MAPPING-CONVERSATION-ROUTER.md)
- **Git 可见性边界：** 当前仓库可见 `git log` 的 M1/M2 历史不完整；IHR 提及的旧 commit/hash 是归档记录，不据此声称已从本次可见 Git 对象独立验证。
- 全量物理文件与阅读覆盖见[清点说明](Office_Engine_Historical_Review_Coverage.md)、[Inventory CSV](Office_Engine_Physical_Document_Inventory.csv) 和 [Markdown 事件索引](Office_Engine_Document_Event_Index.csv)。
