# Office Engine 项目中期汇报（M1～M4）

**统计基准日：2026-11-25**  
**范围：** 当前工作区、可见 Git 历史及项目内 SRS、TDD、Implementation Plan、CC、IHR、ATR、HVR 和 Final Report。  
**结论口径：** 区分源码现状、已提交实现、CC 范围验收和最终业务验收；文件生成或组件测试通过不等同于业务目标通过。

## 1. 执行摘要

Office Engine 已从受控 Office 文件处理底座，发展为可从 Odoo 记录收集数据、调用 Hosted Code Interpreter 生成工作簿并走 Candidate/用户确认/版本交付的系统。M1～M3 已形成文件安全、数据读取和工作簿生命周期资产；M4 已关闭模型发现、任务规划、消息恢复和结果验证四个 CC。

**原始业务目标的最终验收仍未完成。** 当前真实 UI 证据显示：

- CC-M4-05 的 HVR-01～03 在 Administrator 路径有通过记录；身份范围及文件 PARTIALLY_VERIFIED 等级均有限制。
- HVR-04 中 Odoo UI 确实生成并下载了文件，但目标项目和日期条件没有落实：Oracle 为 0 条，输出却包含 7 条其他合成项目记录，故业务结果 **FAIL**。
- HVR-05 的版本 1113 曾出现 225 条源记录只输出 205 条。2026-11-25 独立 Hosted CI A/B 使用同一数据集复测，两组均输出完整 225 条；版本 1113 当次内部精确原因仍为 **UNKNOWN**。HVR-05 后续轮次暂停，不能据此判 HVR 通过。
- CC-M3-04 的报告记录 JSON 文件交付、228 条记录及第二轮产品明细路径通过，但因公开 Schema 增量偏离冻结 CC，最终报告仍为 **SUBMITTED FOR OWNER REVIEW**。

因此，目前可确认“组件可运行、部分真实任务通过”，不能确认“普通业务员仅用自然语言即可稳定完成正确的全流程任务”。

## 2. 统计方法与限制

1. 里程碑日期取自冻结计划、CC 关闭报告、IHR/ATR/HVR 和 Git commit 日期。日历跨度包含首尾日期，不等同投入天数。
2. Git 当前可见历史从 a83b5b7（2026-11-12）开始。M1 交付报告引用的历史代码基线 7ffb1c3 不在这段可见历史内；M1/M2 历史代码逐文件新增、修改、删除量无法从当前 Git 历史准确重建。
3. 当前工作区不是干净发布快照。报告撰写前 git status --short 有 **106 个已跟踪变更项、266 个未跟踪项**；git diff --shortstat 为 **1,890 insertions / 102 deletions**。其中包含工程文档/证据和 Python 改动，不能全部算作已验收或已发布的 M4 功能。本报告不提交 Git。
4. 项目没有连续工时表或 Agent 执行时间总账。除个别测试运行时、Provider 请求耗时外，实际开发工时和全流程 Agent 时间均无法准确汇总，标为 **UNKNOWN**。
5. 源码行数按当前 office_engine/ 下 7 个功能模块目录统计，排除 docs/、缓存及生成文件；Python 测试按 tests/ 路径或 test_*.py 识别。行数含注释和空行，是当前快照规模，不是净新增代码量。
6. office_engine/docs/ 还保存了共享工作流和 Global Search 历史资料；不将其所有文档行数错误归为 M1～M4。

## 3. 各阶段工作汇报

| 阶段 | 原定目标与边界 | 已实现的主要能力 | CC 与验收概况 | 记录的日历窗口 | 当前状态 |
|---|---|---|---|---|---|
| **M1** | 建立受控 Office 文件处理和 Odoo 附件底座；按显式 Mapping Plan 读写及独立校验，不负责自然语言选模或业务数据发现 | 纯 Python 文件核心、Office 结构/资源限制、候选写入、独立回读验证、Odoo 请求与私有附件封装、聊天附件拦截和错误提示 | 7 项编号工作：CC-001/002/003、004/005、Pre-Route Fix、006。001/002/003、Pre-Route Fix 按范围满足；004、005 的 FR 保留 NOT SATISFIED，虽经负责人行政关闭；006 按 MVP 范围关闭。M1 总交付 **PARTIAL** | 2026-10-20～10-22（至少 3 个日历日；代码更早基线未知） | 核心能力存在；M1 全范围、生产资源预算、部分格式/浏览器场景未完成 |
| **M2** | 从 Mapping 原型转向 LLM + Hosted Code Interpreter 生成/修改 Office 文件；Odoo 控制文件安全、Candidate、用户确认、版本和交付 | Responses Provider Adapter、单一 office 工具编排、工作簿 Candidate/Current/Accept/Reject/Finalize、SHA/版本服务、文件验证、无源文件创建、连续编辑和附件交付；M1 路径保留兼容 | 15 个编号工作项：M2-002～006 共 5 项、M2-B-01 基线只读审计 1 项、CB-01～09 共 9 项；多个 CB 是后续基线演进，不等于 15 个独立功能。状态混合：002/003/006 的实施追溯项 SATISFIED；004/005 保留 NOT SATISFIED/PARTIAL；B-01 为 COMPLETE WITH OPEN / UNVERIFIED；CB-01/02/03/05/07/09 有相应范围的接受/关闭记录；CB-04、06、08 的最终 UI/总体验收仍有 PARTIAL、NOT RUN 或待 Final Acceptance 边界 | 2026-10-23～11-11（20 个日历日；与后续阶段有设计/工作流延续） | 普通 XLSX 创建、编辑和确认链路已有真实 HVR；复杂 Office 特性仍有限定，整体不是所有 M2 契约全 PASS |
| **M3** | 让 Agent 从 Odoo Registry 发现模型/字段，完整查询及分页/关系收集，并把完整数据交给现有 Office Route B；保持权限与版本门禁 | 下游扩展 Retriever 的 Registry discover/describe/search、分页/稳定排序/结构化错误；确定性 Collector、关系数据批量收集、完整性 receipt；静默内部检索；Collector 数据交付 Hosted CI；当前追加的 dataset.json 文件挂载路线 | 冻结计划 CC-M3-01/02/03 均有负责人关闭记录；其后缺陷 CC-M3-04 已提交评审但尚未 CLOSED。M3-04 报告记载 Adapter 38/38、M3 84/84、M2 定向 28/28 和两轮 UI/Oracle 证据；但 source_field=null Schema 扩展偏离仍待负责人决定 | 2026-11-13～11-25（13 个日历日，含 M3-04 后续修复） | 核心 CC 已交付；M3-04 的契约偏离/关闭决定未完成 |
| **M4** | 提升 Agent 的意图理解、动态规划、工具协同、结果验证和失败恢复；最终以业务结果正确为准 | 通用 Registry 候选召回与 GPT 重排；当前任务约束继承及 Retriever 参数校验；最终消息持久化/静默边界/有界恢复；任务适配的明细、聚合和公式核验语义 | 5 个 CC：01～04 已分别于 11/19～11/22 获批关闭；CC-M4-05 未关闭。HVR-04 业务 FAIL；HVR-05 第一次输出缺行，A/B 复测未复现且精确根因 UNKNOWN，三轮 HVR 未完成 | 2026-11-18～11-25（8 个日历日；与 M3-04 并行） | 组件工作已推进，STD-03 最终用户业务验收未通过 |

### 3.1 M1 交付范围

**复用：** Odoo ORM、用户/附件权限、ir.attachment、事务和原生 filestore 生命周期；Python Office 文件生态。  
**自建：** 无状态 office_core、独立 office_verify、Odoo 请求/附件 wrapper、支持格式和资源边界控制、聊天拒绝/错误交互。

M1 Final Delivery Report 明确结论为 PARTIAL：DOCX/XLSX 仅限报告列明结构；.xls/.doc 保持拒绝；Queue Job 生产容量、原始 CC-004/005 要求、部分浏览器上传/下载未闭环。后续单个 XLSX/DOCX 样本成功没有改写原 FR 的失败状态。

### 3.2 M2 交付范围

**复用：** Odoo-LLM 的 Thread、Provider、Tool Calling、消息及附件；OpenAI Responses API 和 Hosted Code Interpreter。  
**自建：** Provider Adapter、Office Tool 服务端编排、工作簿版本/候选服务、文件完整性验证及确认门禁、同一 Thread 的编辑续接、下载附件交付。M2 没有另建本地通用 Excel 生成器：内容由 LLM + Hosted Code Interpreter 生成，本地负责边界和核验。

CB-07/09 提供了真实 Odoo UI、版本接受和下载证据；CB-09 证明 fileless XLSX 创建可进入既有生命周期。其工作簿验证等级仍保留 PARTIALLY_VERIFIED，复杂特性完整保真没有因此自动通过。

### 3.3 M3 交付范围

**复用：** 原 odoo_record_retriever、Odoo Registry/ORM/ACL/Record Rules、现有 office Route B 和 M2 Candidate 生命周期。  
**自建：** 通用 Registry 元数据发现、分页/批量关系收集、完整性核对、结构化错误、Silent Retrieval 下游扩展和 Collector→Hosted CI 数据 handoff。

CC-M3-03 曾把原生 Discuss EventSource GET 契约误改为 POST；自动化通过但真实 UI HVR 暴露 AI 消息无法发送。修复后补充了协议级测试。这是已证实的跨层回归及测试遗漏，不是 Odoo 或 Provider 的一般性问题。2026-11-25 新增的 M3-04 工作将 dataset 作为文件交付 Hosted CI；其关闭仍待评审，不应和原始 CC-M3-01～03 的关闭混为一谈。

### 3.4 M4 交付范围

M4 没有独立 office_engine_m4 addon；实现主要扩展 office_engine_m3 / office_engine_m2 及 Provider/消息链路。M4 复用 M3 Retriever/Collector、M2 Office/版本服务和真实 GPT-5.6 Luna；新增 discovery 候选检索与重排、意图约束提示和参数校验、失败可见性/有界恢复、输出结果验证契约。

CC-M4-01 的最终盲测记录：757 个 Registry 项，40/40 Retriever Top-5 命中、两次完整遍历均为 757/757 且分页顺序一致；Agent describe 选模通过。CC-M4-02 的真实 Provider 和隐藏 Oracle 验收覆盖组合条件、关系及多轮条件继承。CC-M4-04 以 8/8 强制项通过关闭，M3 75/75、M2 定向 28/28；这些是组件级能力，不等价于自然语言业务任务全通过。

## 4. 开发时间与资源消耗

| 阶段 | 日历窗口（含首尾） | 需求/设计 | 功能开发 | 自动化/集成测试 | 缺陷修复/返工 | 环境/工具调试 | HVR |
|---|---|---|---|---|---|---|---|
| M1 | 10/20～10/22，3 日 | SRS、TDD v0.4、Plan v0.5，日期可证 | Core、Verifier、Odoo wrapper 等；工时 UNKNOWN | 有分 CC 测试/TV，完整累计运行时 UNKNOWN | CC-004/005 缺口、误拦截修复及 spawn 处理有记录；工时 UNKNOWN | venv、macOS ARM64、Odoo/依赖和 Queue Job Spike；工时 UNKNOWN | XLSX 样本通过；DOCX 部分；全范围 PARTIAL |
| M2 | 10/23～11/11，20 日 | 多版 TDD/Plan、Route B 技术决策；精确工时 UNKNOWN | Adapter、版本生命周期、Office Tool、Candidate 与交付 | 有各 CC 运行记录；不能汇总成单一总运行时间 | CB05～09 对前序契约修正/收敛；每项工时 UNKNOWN | Provider/Hosted CI、Odoo HVR 与浏览器；总时长 UNKNOWN | CB-07/09 有成功闭环；仍有 HVR partial 与复杂文件范围限制 |
| M3 | 11/13～11/25，13 日 | TDD v0.4、Plan v0.3、CC 和兼容性 Addendum | Retriever、Collector、Silence、JSON 文件 handoff | CC-M4-04 报告引用 M3 75/75；M3-04 报告引用 84/84；各套基线不同，不能相加为独立测试总量 | GET→POST 回归及修复；input_text→文件 handoff 缺陷调查/修改；工时 UNKNOWN | Provider 兼容、真实 Hosted CI A/B、证据采集；累计时间 UNKNOWN | M3-03 已有 HVR；M3-04 报告记载两轮导出通过但等待评审 |
| M4 | 11/18～11/25，8 日 | TDD v0.2、Plan v0.1、4 份关闭 CC 和 CC-05 | M3 内的选模、规划、消息恢复、验证器扩展 | 757 模型/40 条盲测；M4-04 8/8；M4-05 定向回归 80 项等 | 多轮真实 Provider 失败重跑、HVR-02 修复；HVR-04 范围错误；HVR-05 225→205 复核；耗时均 UNKNOWN | AI Service、Session/CSRF、Provider 审计和浏览器链路；总时长 UNKNOWN | HVR-01～03 管理员路径有 PASS；HVR-04 FAIL；HVR-05 未完成 |

**时间核算限制：** 上表日历跨度是文档事件窗口，不是连续专职开发时间。按可见证据，项目记录至少从 2026-10-20 延续至 2026-11-25，36 个已流逝日（含首尾 37 个日期）；M3 与 M4 有重叠，阶段天数不可相加成项目工时。未发现完整的人工工时表、Agent 会话执行时长汇总或 Provider 账单总额，不能对“最大消耗占比”给出数字。M4-01 ATR 有单次指标示例：66 个 Thread 的 Agent p50/p95 为 17.372/26.869 秒，并记录一条超时；这不是 M4 总执行时间。版本 1113 A/B 的端到端运行分别约 49.419 秒和 66.570 秒，也只代表两次独立测试。

## 5. 代码资产汇总

### 5.1 当前源码快照（不含 docs/）

| 模块目录 | 职责 | 生产 Python 文件 / 行 | 测试 Python 文件 / 行 |
|---|---|---:|---:|
| office_core | M1 受控 Office 容器读写核心 | 7 / 2,866 | 3 / 1,712 |
| office_verify | 文件回读和结构/值验证 | 6 / 2,364 | 3 / 898 |
| office_mapping_verify | 显式 Mapping 及公式安全校验 | 6 / 1,478 | 2 / 1,272 |
| office_document_operations | Office 文档操作适配层 | 6 / 1,292 | 2 / 727 |
| office_engine_odoo | Odoo 请求、附件身份及 Thread 适配 | 8 / 1,505 | 3 / 1,111 |
| office_engine_m2 | Provider/Office 编排、映射/Skill、Candidate/Current、确认/交付 | 24 / 13,753 | 25 / 12,453 |
| office_engine_m3 | Retriever、Registry、Collector、handoff、静默消息、结果验证 | 19 / 4,092 | 5 / 3,835 |
| **合计** | **7 个模块；共用 M1/M2/M3 能力，M4 没有独立 addon** | **76 / 27,350** | **43 / 22,008** |

此外，7 个模块目录里有 **19 个非 Python 文件**（XML、CSV、JS/SCSS、manifest 及资源/数据文件）。M2 的 controllers/mapping_controller.py 是 Controller 入口；M3 的 controllers/llm_thread.py 扩展 Odoo-LLM Thread generate/EventSource 路径；前端可见资产包括 M1 错误消息 JS/SCSS。M2/M3 模型、服务及 Controller 清单见各模块 models/、services/、controllers/。

**核心模型及扩展点：** M1 增加 office.document.request，并继承 ir.attachment、llm.thread、mail.message；M2 增加 office.mapping.session、office.export.skill、office.llm.usage、office.workbook.version，并扩展 llm.thread、llm.tool；M3 沿用上述版本生命周期，扩展 llm.thread、llm.provider、llm.tool、mail.message 和 office.mapping.tool。主要服务为 M2 的 ai_orchestrator、edit_orchestrator、workbook_version_service、candidate_validator、finalize_confirmation、private_skill_service，以及 M3 的 dataset_collector、data_handoff、export_orchestrator、export_verification。M4 没有新增专属业务模型，主要复用及扩展 M3/M2 服务、Provider/Thread 路径。

### 5.2 Git 可见的阶段增量

下表只统计 Git 在 2026-11-12 初始可见基线后的模块 Python 文件变更，不含文档、Provider 证据、日志、二进制和当前工作树未提交变更。

| 阶段提交范围 | 新增 Python 文件 | 修改 Python 文件 | 删除 | 生产代码净行变化 | 测试净行变化 | Markdown 文档净行变化 |
|---|---:|---:|---:|---:|---:|---:|
| M3（CC-01～03 提交组） | 19 | 6 | 0 个净删除 | +2,379 行 | +1,784 行 | +3,209 行 |
| M4（CC-01～04 提交组，截至 11/22） | 5 | 15 | 0 个净删除 | +1,555 行 | +1,572 行 | +3,001 行 |
| M1/M2 | 无法由当前可见 Git 历史分阶段还原 |  |  | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** |

当前工作区尚有代码差异：报告撰写前的已跟踪 diff 统计为生产 Python **+771/-86 行**、测试 Python **+1,107/-16 行**；这些修改未提交，也未据此声明相应 CC 或发布基线重新验收。上述规模中包含当前注释维护和其他工作区改动，不应误标为 M4-05 已完成代码。

上表不把 JSON、日志、图片、XLSX、manifest、XML/CSV/JS/SCSS 等证据与资源当作 Python 代码行。它们的历史文件增删未按阶段可靠汇总；当前功能模块目录里可见 19 个此类非 Python 文件。M3/M4 文档行数来自对应提交中的 Markdown 文件变更，不是全部设计/验收材料的累计总量。

### 5.3 累计代码量解释

当前可准确给出的项目代码快照是 **27,350 行生产 Python + 22,008 行测试 Python**；它们是“现在有多少”，不是“从 M1 开始净新增多少”。M1/M2 先于当前 Git 可见根提交，且当前 dirty working tree 横跨许多文件，所以**全项目自项目启动以来新增/修改/删除总数无法可靠计算**。不以当前 LOC 冒充累计增量。

工程文档以 SRS/TDD/Plan、CC、IHR/ATR/HVR、RCA、TV、原始请求/响应和测试日志构成。现有 docs/ 混有共享模板/历史资料和大量验收证据；M3/M4 的 Git 历史中，M3 设计/验收文档改动净约 3,209 行，M4 约 3,001 行（不含二进制/非 Markdown 证据）。M1/M2 累计文档新增量同样受早期 Git 基线缺失影响。

## 6. 复用与自建边界

| 能力 | 复用的既有能力 | Office Engine 自建部分 |
|---|---|---|
| Odoo 数据访问 | Registry、ORM、ACL、Record Rules、事务、附件、mail.message、Bus/Discuss | Retriever Schema 扩展、Registry 发现、通用 Collector 和完整性 receipt |
| LLM 工具链 | Odoo-LLM Thread、Provider 注册、Tool Calling 与执行协议 | Office/Retriever 下游扩展、Provider Adapter 衔接和工具编排 |
| Excel 内容生成 | OpenAI Responses API + Hosted Code Interpreter 执行环境 | 传递数据文件/载体、请求组织、输出回收；没有另建本地 Excel 内容 Writer |
| 文件安全与验证 | Odoo 附件权限/存储、现有 Excel 文件格式和标准库生态 | M1 容器安全、Mapping 文件验证；M2 Candidate 文件完整性及 M4 任务适配结果核验 |
| 用户确认及下载 | Odoo UI、Thread、附件和权限机制 | Candidate/Current 版本、Accept/Reject/Finalize 门禁及最终附件绑定 |
| 对话与恢复 | Odoo-LLM 原生上下文、消息存储和 SSE/Discuss 机制 | Silent Retrieval 分类、下游消息修复/恢复约束；需保持原生路由契约 |

没有证据表明项目另写了 Hosted Code Interpreter 或本地通用 Excel 生成引擎。自建的主要理由是把 Odoo 当前用户允许的数据、文件、版本与确认状态，可靠地接到托管执行环境，并检查产物是否符合可客观证明的业务结果。

## 7. 开发效率复盘

### 为什么一个多月后仍未完成最终验收

1. **验收目标逐步从“生成文件”提高到“正确完成业务任务”。** M1 是显式 Mapping 的安全底座；M2 形成 LLM/CI 文件生命周期；M3 加入 Odoo 数据发现和完整交付；M4 要求 Agent 自主选模、继承条件、查关系和核验业务结果。每层可用不代表端到端满足最终目标。
2. **最终失败在业务范围，而非文件管道。** HVR-04 的 Candidate/Accept/Finalize/下载流程完成，但输出属于错误项目；这证明文件完整性、SHA 和成功下载不足以证明查询范围正确。
3. **数据交接曾成为真实技术瓶颈。** M3-04 A/B TV 显示完整 JSON 放进 input_text 不等价于让 Hosted CI 能从文件系统读取数据；dataset.json 挂载路线才有可复核的 228 行结果。最新 HVR-05 版本 1113 的缺行在 A/B 中未复现，原始执行代码未保留，因此精确根因仍 UNKNOWN。
4. **真实 Provider 的输出及跨层状态不可由组件测试代替。** 已有 CC 多次通过 ORM/Mock/Tool Execute，但真实 UI 揭示 POST/GET 协议回归、失败消息持久化和业务范围错误。
5. **业务语义会改变结果集合。** “订单日期”与“出库日期”、项目名称匹配边界、状态等如果未被 Agent 准确落实，会出现零结果后错误扩大范围。测试 Oracle 也曾把“含 Hoymiles 的测试项目”与用户指向的主项目范围混用，后续已更正为 FAIL。
6. **HVR 范围增加。** M4-05 冻结的 HVR-01～03 之外，负责人追加了出库订单 HVR-04 和入库订单三轮 HVR-05。这提高了实际覆盖，也扩大了最终关门条件，必须与冻结 CC 基线分开记账。

### 主要资源消耗和必要投入

- **必要基础：** 文件安全/ACL、Odoo 附件和事务边界、Candidate 与版本状态、确定性分页/关联收集、数据 handoff、独立 Oracle 和下载 SHA 验证。这些能力被 M2～M4 复用。
- **必要的可靠性修复：** GET/POST 原生契约测试、最终失败消息持久化、Tool 调用有界恢复、聚合差异与证据不足区分、输入 JSON 文件交付等均由具体证据触发。
- **可见返工：** M1 有 004/005 未满足项和阶段性关闭；M2 多轮 CB 重定版本契约并存在 HVR partial；M3-03 自动化未覆盖真实 SSE HTTP 方法；M4-01 首轮召回 18/40、后续完成重排验证；M4-05 HVR-02 曾因文件父子关联错联重做并修复；HVR-04 则在文件成功交付后才由隐藏 Oracle 发现业务对象范围错误。
- **流程成本：** M2 有 15 个编号工作项（含 1 个只读基线审计），M3/M4 又按阶段拆 CC。这些文档保留范围、证据和失败历史，降低错误宣布通过的风险；多轮版本、评审和重复回归也增加协作成本。记录不足以量化其中多少工时是必要治理成本、多少可由更早的协议层/端到端测试节省。
- **不能确认的资源：** 无按阶段工时、Agent token/调用总成本、Provider 账单和调试时长账本；不能对资源消耗占比给出数字。

### 是否重复实现既有能力

没有证据表明项目另写了 Hosted Code Interpreter 或本地通用 Excel 生成引擎。M1 有显式 Mapping 文件处理路径，M2 Route B 由 LLM/Hosted CI 生成通用内容，两者用途不同且保留兼容。M3 Collector 与完整性检查不替代 ORM；它把授权查询结果完整交接。M4 验证器核对明确的身份、字段、关系/聚合证据，不代替 LLM 作业务计划，也不负责生成工作簿。

可改进之处不是删除这些边界，而是避免对所有任务强制运行不必要的聚合/公式设施，并让真实 HTTP、Provider、UI 和 Oracle 证据尽早进入验收。

## 8. 可复用能力与当前风险

### 可复用资产

- **后续用户指令管理：** M2 Thread/版本关系及 M4 的“最新明确用户指令优先、未修改约束继续保留”可复用于其他会话型 Agent；当前没有完整的 M5 上下文分级系统。
- **Skill 生成与调用：** M2 office.export.skill、模板指纹、用户/公司边界及“成功交付后可保存”的规则可复用。Skill 命中仍要实时读取数据并走现有确认；不要把旧导出值固化成 Skill。
- **其他 Agent Tools：** M3 Registry describe、Retriever、Collector、分页与 JSON 文件 handoff 可用于其他需要 Odoo 数据的工具；M2 Candidate/Current/确认/附件生命周期可用于其他需要版本化文件输出的 Tool。
- **验证器：** 明细身份和值核对、父子关系核对、聚合 Oracle、VERIFIED/MISMATCH/INSUFFICIENT_EVIDENCE 可复用到其他结构化产物验证；只有能力证据覆盖的任务才能声明验证通过。

### 当前技术风险

- M4-05 HVR-04 已直接证明 Agent 可在用户明确业务范围无结果时，仍交付其他记录；这是 M4 自主查询边界的实际缺陷。
- HVR-05 225→205 精确历史原因仍 UNKNOWN；当前 A/B 证明原始与简化指令都可以完整输出，但不能解释版本 1113 的具体内部执行。
- M3-04 Schema 偏离尚待负责人处置；当前工作区未干净，未提交改动与关闭报告不能混为正式发布基线。
- M1 的生产资源/格式边界、M2 PARTIALLY_VERIFIED 文件语义及一些早期 CC 的未满足项仍存在。
- 用户验收主要使用 Administrator；这不证明普通用户的 ACL/Record Rules 端到端体验已覆盖。

## 9. 当前完成度与后续建议

不建议用单一百分比表示完成度：M1/M2/M3 的组件交付与 M4 的自主 Agent 业务验收是不同维度。按证据可作以下判断：

1. **文件生命周期底座：** 已有真实 UI 创建/编辑/Accept/Finalize/下载案例；能力范围和验证等级按各 HVR 报告限定。
2. **Odoo 数据检索与完整交付：** M3-01～03 完成；M3-04 文件化 handoff 有测试证据，但尚待负责人接受 Schema 偏离并关闭。
3. **Agent 自主完成业务任务：** M4-01～04 的组件/集成范围完成；M4-05 未关闭，HVR-04 FAIL，HVR-05 三轮验收未完成。
4. **全项目“自然语言 Odoo 记录→正确 Excel→多轮追加修改”的最终标准：** 当前 **NOT ACCEPTED / 未完成**。

### 建议的最小后续顺序

1. 先由负责人处置 CC-M3-04 已报告的 Schema 偏离，形成明确的接受/回退决定。
2. 针对 HVR-04 的实际缺陷，基于原始用户范围和 Oracle 修正通用查询规划/零结果停止行为；不得放宽条件或引入模型、字段专用规则。修复完成后重做同一业务任务及第二轮修改，并逐项核对记录身份和值。
3. 在保持已接受 TV 结论的前提下，决定何时恢复 HVR-05；恢复时重新从第一轮开始跑三轮真实 UI/Provider/用户确认，不把版本 1113 的 UNKNOWN 用新 A/B 结果覆盖。
4. 完成最终真实用户体验验收，并把任何 UI 发现的问题补成协议/集成自动化回归；然后再决定 CC-M4-05 是否可关闭。
5. 对后续 Agent/Skill 复用，先以接口和已验证行为复用 M2/M3 资产；不要把当前 M4 未通过的业务范围处理能力视作通用成熟能力。

## 10. 关键证据索引

- M1 最终交付：[M1 Final Delivery Report](office-engine-m1/M1-FINAL-DELIVERY-REPORT.md)、[M1 Implementation Plan v0.5](IMPLEMENTATION_PLAN_office_engine_m1_v0.5.md)、[M1 TDD v0.4](../design/TDD_office_engine_m1_v0.4.md)
- M2 设计与计划：[M2 TDD v2.1.0](../design/TDD_office_engine_m2_v2.1.0_LLM_Native.md)、[M2 CB-07 Final Report](FR-M2-CB-07.md)、[M2 CB-08 Readiness](FR-M2-CB-08.md)、[M2 CB-09 Final Report](FR-M2-CB-09.md)
- M3 设计与计划：[M3 TDD v0.4](../design/TDD_office_engine_m3_v0.4.md)、[M3 Plan v0.3](IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md)、[CC-M3-01 FR](FR-CC-M3-01_Retriever_Enhancement.md)、[CC-M3-04 FR](FR-CC-M3-04.md)
- M4 设计与计划：[M4 TDD v0.2](../design/TDD_office_engine_m4_v0.2.md)、[M4 Plan v0.1](IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md)、[CC-M4-01 FR](FR-CC-M4-01.md)、[CC-M4-02 FR](FR-CC-M4-02.md)、[CC-M4-03 FR](FR-CC-M4-03.md)、[CC-M4-04 FR](FR-CC-M4-04.md)
- M4 HVR/验收：[CC-M4-05 FR](FR-CC-M4-05.md)、[HVR-CC-M4-05](HVR-CC-M4-05.md)、[ATR-CC-M4-05](ATR-CC-M4-05.md)
- HVR-05 版本 1113 A/B：[A/B TV 报告](evidence/CC-M4-05/HVR04_05/rca_version_1113/AB_TV_Version1113_InstructionComparison_20261125.md)
- M3-04 自动化/HVR 证据目录：[evidence/CC-M3-04/](evidence/CC-M3-04/)
- Git 阶段可见提交：c921ff0、139d130、9d6918f（M3）；46ff8e9、7377404、2719bce、6e05fe4（M4）。M1/M2 先于当前可见基线，不能据这些提交作累计增量推算。

---

**汇报结论：** 项目已完成多层基础能力建设，许多组件有自动化和真实 UI 证据；但最终用户目标仍未被稳定证明。当前最关键的完成条件是让 Agent 忠实执行用户指定的数据范围，并在零结果或歧义时停止/澄清，而不是仅把生成流程跑到 Candidate 和下载。
