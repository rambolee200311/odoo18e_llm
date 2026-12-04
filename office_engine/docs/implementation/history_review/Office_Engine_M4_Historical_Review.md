# Office Engine M4 历史复盘

**状态：** 阶段历史复盘稿，供负责人审阅  
**时间口径：** M4 技术验证、TDD 与实施从 2026-11-18 至 2026-11-25，跨度 8 个自然日期；与 M3-04 同期。实际开发工时、人工评审等待、Provider/CI 执行时长汇总均 **UNKNOWN**。  
**范围边界：** 本报告只整理既有证据，不关闭 CC、不重写 TDD/Plan/HVR，也不把某个 CC 局部 PASS 当成 STD-03 整体通过。

## 1. 起因、范围裁定与 M4 技术验证

原 M4 前置 TV 的 20 项均记录 FAIL，暴露自然语言模型发现、约束规划、工具协同、聚合验证、失败恢复和最终消息可见问题。随后针对性 TV 五组覆盖这些问题；原始 TV-01～20 的失败没有被改写。11-18 复测解除 4 个测试基础设施 BLOCKED 后，取得组件/Agent结果：A01 Provider SDK 请求观测通过，A02 调用稳定性失败；D02 Collector 失败分支可安全停止，但 handoff 最终错误说明没有显示；E06 对受控验证差异回执的理解通过。整体针对性计划关闭记录是 10 PASS、7 FAIL、0 BLOCKED；这不是整体能力通过。

另一项设计起点是冻结 SRS 中 M4 与 Office Agent Standard 的范围不完全一致。负责人明确要求删去未经授权的企业级白名单治理、审计治理和预设 M5；M4 TDD v0.2 据此聚焦自主 Agent 能力，并经批准冻结。Implementation Plan v0.1 中文拆为 5 个 CC。依据：[原始 TV 执行报告](../../verification/M4_TV_Execution_Report.md)、[针对性 TV 计划 v0.2](../../verification/M4_TV/M4_Targeted_TV_Plan_v0.2.md)、[TV 复测](../../verification/M4_TV/M4_TV_Retest_20261118.md)、[关闭记录](../../verification/M4_TV/M4_TV_Closure_Record_20261118.md)、[范围对齐报告](../../verification/M4_TV/M4_SRS_Scope_Alignment_Report.md)、[M4 TDD v0.2](../../design/TDD_office_engine_m4_v0.2.md)、[Plan v0.1](../IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md)。

## 1.1 人工设计纠偏的时间线与证据类别

本表只把已有文档版本、复测记录和负责人在当前项目对话中的明确要求分开引用。对于没有可独立核实的日历时间，不用事件叙事顺序伪装精确日期。

| 顺序 / 日期证据 | 负责人指出或裁定 | 设计/实现随后如何变化 | 分类与界限 |
|---|---|---|---|
| M4 前置 TV 后、Targeted TV Plan v0.2 修订前 | 指出 E2E 不能只以工具调用/文件生成成功为准，需按最终业务结果和 Oracle 验收；加入 Office Agent Standard 对自主理解、规划、执行和自然语言交付的约束。 | 针对性 TV 保留五组结构，补能力矩阵、任务规划/自检/恢复目标，并将成功条件改成业务任务完成且结果正确。 | 这是验收原则/产品目标的设计纠偏，不是某个产品实现缺陷的证据。来源：[TV Plan v0.2](../../verification/M4_TV/M4_Targeted_TV_Plan_v0.2.md)、[Office Agent Standard v1.0](../../skill/Office_Engine_Design_Constitution_v1.0.md)。 |
| TDD v0.1→v0.2 技术决策阶段 | 负责人明确移除企业级白名单治理、审计治理、预设 M5；后续又要求将 Hosted CI 内的 Python 读写理解为确定性程序执行，不等同于 LLM 直接搬运数据；提出技术路线持续接受真实业务结果检验（P09）。 | TDD 范围对齐后以自主 Agent 为当前 M4；ACL、Record Rules、已有文件/用户确认保留；不增加新的治理/审批系统。报告仍保留授权前后设计文本的历史差异。 | 是业务范围与价值原则裁定；不是现有系统曾实现企业治理的证据。P09 是后加原则，不能反投射为 M1-M3 当时已遵守的规则。来源：[冻结 M4 TDD v0.2](../../design/TDD_office_engine_m4_v0.2.md)、[设计宪法 v1.0](../../skill/Office_Engine_Design_Constitution_v1.0.md)、[宪法 v1.1](../../skill/Office_Engine_Design_Constitution_v1.1.md)。 |
| CC-M4-01 冻结前 | 要求将 Retriever Top-5 召回与 Agent 最终选模分开验收；技术歧义可通过只读 discover/describe 消除；不以无基线的 p95 硬门槛冻结；随后分别授权 Registry embedding 元数据和隔离 GPT 候选重排请求。 | CC v0.2 把召回、重排、Agent describe、歧义及分页稳定性拆开。复测采用稳定完整 Registry 排序与语义重排，不新增公开工具；请求审计排除 Thread 历史和 Oracle 标签。 | 这是量测边界与数据外发授权纠偏；测试失败仍按 18/40、30/40 等实测记录，不以批准替代验证。来源：[CC-M4-01 v0.2](../CC-M4-01_通用业务对象发现_v0.2.md)、[ATR](../ATR-CC-M4-01.md)。 |
| CC-M4-02 冻结前至真实 Provider RCA | 评审要求“信息充分且可执行的任务必须完成”，不能因 Agent 报未完成就判 PASS；约束以整条合法执行链及 Oracle 核对；用真实 ORM 合成数据证明查询，而不是只看 Tool Call 参数；不得把元数据猜测当字段事实。 | CC v0.2 按这些约束修改。实施中再发现 `search(query=...)` 静默忽略及不可搜索字段 Domain 问题；随后真实 Provider 关系查询显示 Agent 把显示名当关系 ID、遇错后放宽条件。通过最小查询契约修正与通用检索指引复测。 | 前半是测试判定/设计原则纠偏，后半有组件契约与 Agent 规划两类实际缺陷，不应合并归因。来源：[CC-M4-02 v0.2](../CC-M4-02_意图理解与任务规划_v0.2.md)、[RCA-009](../../verification/m4_rca/RCA-009_CC-M4-02_Relation_Query_Planning.md)。 |
| CC-M4-03 冻结前 | 要求区分中间 Retriever 错误与最终失败消息；不手工 `cr.commit()`，Bus/SSE 通知须尊重 Odoo 事务边界；未知副作用要按具体操作状态检查；历史 Thread 866 根因不得用新注入测试冒充已查明。 | v0.2 将消息可靠性、Agent 恢复、Office 副作用状态分层；保留 Thread 866 根因 UNKNOWN、Thread 1995 未知远端状态；限制同一操作纠正次数。 | 这是对实现边界与历史证据强度的设计纠偏；非对 Agent 结果/业务数据能力的直接验收。来源：[CC-M4-03 v0.2](../CC-M4-03_最终消息与失败恢复_v0.2.md)、[ATR](../ATR-CC-M4-03.md)、[FR](../FR-CC-M4-03.md)。 |
| CC-M4-04 冻结前 | 指出验证器不能变成第二个业务解释器/Excel 计算引擎；LibreOffice 重算应是可选；必须区分已验证、明确不匹配、证据不足；不得自动替用户作业务 Accept 决定；先检查现有接口是否足够，不无理由扩 Tool Schema。 | v0.2 限定为任务适配客观验证，定义三态语义，公式只在隔离副本必要重算；组件 CC 8/8 PASS，但真实 CI 文件生成与 UI 用户确认留至 M4-05。 | 这是架构边界纠偏；PASS 的是组件级验证范围，不意味着最终 Agent 任务已全通过。来源：[CC-M4-04 v0.2](../CC-M4-04_Excel结果验证_v0.2.md)、[ATR](../ATR-CC-M4-04.md)、[负责人关闭评审记录](../FR-CC-M4-04.md)。 |
| CC-M4-05 HVR-04/05 期间 | 负责人明确 Hoymiles 项目页面/订单记录；指出业务名查询需不区分大小写包含匹配，并明确出库日期字段不能混同；之后指定以 `date` 为查询日期定义重跑。另一条 HVR-05 出库/入库任务中，负责人确认入库订单范围与目标货位语义；版本 1113 的 225→205 现象先要求 RCA/A-B，后接受内部精确原因 UNKNOWN。 | 通用自然语言名称规划被要求使用 `ilike`，明确精确名称才 `=ilike`；唯一标识/状态按语义决定。M3-04 Thread 3031 的 228/382 HVR 是单独 CC/Thread，不能无审批自动改写 M4-05 FR。1113 TV 两路径均可得225，具体 v1113 过滤根因仍 UNKNOWN，没有据此改架构或降低验收。 | 其中项目/日期/匹配语义是负责人提供或确认的业务事实；对范围错误、日期字段混淆的指出属于对 AI 规划/结果错误的人工纠偏，不是新增业务范围。来源：[HVR-04/05追加范围](../CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)、[M4-05 HVR/IHR/FR](../HVR-CC-M4-05.md)、[M3-04 HVR](../evidence/CC-M3-04/HVR-04-05_20261125.md)、[1113 A/B TV证据](../evidence/CC-M4-05/HVR04_05/rca_version_1113)。 |

**需要保留的事实类型：** 用户在对话中提供的项目链接、日期定义、允许本地开发环境使用 Administrator/临时密码等是“负责人补充事实/授权”，它们不一定写入当时的 ADR 或执行报告。实现缺陷与测试失败则必须引用相应 ATR/HVR/RCA。报告对这些来源分别标注，不将后续口头指示伪装成同期书面设计记录。

## 2. 按 CC 逐项还原

### 2.1 CC-M4-01 — 通用业务对象发现（11-18 至 11-19）

**目标：** 提高完整 Odoo Registry 中中文/英文、短长表达与同义词的模型候选召回，并区分 Retriever 漏召回与 Agent 选错；保持单一 `odoo_record_retriever`、Schema 和业务数据 ACL。

**历史版本与结果：** 冻结 CC v0.2 后，首轮全 Registry 盲测 Top-5 只有 18/40，完整 Provider 分页两遍规模/顺序不一致（67 与 66 个候选），不符合 40/40 验收。若只加 GPT 重排有限的 50 项候选，Provider 实验最高候选覆盖 34/40、GPT 首选 30/40；模型也只有 12/40 返回完整五项列表，因此这条孤立方案没有直接进入产品。随后实施路径改为对完整 Registry 757 个模型元数据（技术名、描述、`_rec_name`）做相关性排序并交 GPT-5.6 Luna 重排；首次结果顺序保存于当前 Thread 的隐藏 `mail.message`，后续分页与双遍历复用，不靠多次 Provider 结果恰好一致。最终 Top-5 40/40，分页两遍皆 757/757、无遗漏/重复且逐页顺序一致；Agent 40 个明确目标最终均 describe 正确，技术歧义 4/4、业务歧义 4/4、负向 6/6。真实 SDK 审计证明重排请求仅 `[system,user]`，无 Thread 历史、工具或 Oracle 标签；负责人事先分别授权 Registry 元数据发给 embedding 及候选元数据隔离重排。

**质量评价：** AI 保留早期 18/40 和分页失败，不以“Agent 最后选对”遮盖 Retriever 召回缺口；失败实验让路线选择基于完整 Registry 而非只改 Prompt。代价包括每次 full ranking 的 Provider 延迟和 Thread 隐藏排序快照；无硬性 p95 门槛，实测 Agent p50/p95 约 17.4/26.9 秒。它没有新增公开工具/数据模型。仓库级 Python 注释补充任务虽有覆盖数，但后续语义审计仍发现 1,087 处模板化 Docstring；不能以机械 AST 覆盖称注释质量全面通过。

证据：[CC v0.2](../CC-M4-01_通用业务对象发现_v0.2.md)、[IHR](../IHR-CC-M4-01.md)、[ATR](../ATR-CC-M4-01.md)、[FR v0.3](../FR-CC-M4-01.md)、[最终实施报告](../CC-M4-01_实施验收报告_v0.3.md)、[盲测与分页 evidence](../evidence/CC-M4-01)。负责人 11-19 批准关闭。

### 2.2 CC-M4-02 — 意图理解与任务规划（11-19 至 11-20）

**目标：** 使 Agent 保留最新用户任务与未修改约束，按发现/描述/搜索证据选择模型、字段和关联；同时修复 `search(query=...)` 被接受却不使用的问题。

**早期实施和修订：** v0.1 经用户评审改成 v0.2：明确可执行任务必须完成，不能通过“我没做”算 PASS；约束以整条执行链和独立 Oracle 验证，不强迫所有条件进入一次 Domain；使用普通权限用户 ORM 合成业务父子记录。实现先修复 operation 专属参数校验，再触及 ORM Domain 精确性：Odoo 对 non-stored 且无 `search` 方法的字段会把 Domain 叶子转为空谓词，因此通用验证按 `field.store or field.search` 判定，保留合法计算字段/related field 的自定义 search。

**Agent 真实失败和修正：** 初期真实 Provider 请求中，Agent 将关系显示名/文本片段当 Many2one ID，查询合法但返回 0；另一轨迹在 `INVALID_QUERY` 后删掉条件做宽查询，或未执行目标 search 就报告 0。RCA 核对了 describe 分页未拿全、错误外键取值来源、工具错误与零结果语义。后续以通用指引要求完成 describe、用 `rec_name` 搜索解析 ID、保留原始条件、完整候选集才允许结果后筛选；`INVALID_QUERY` 后不能静默删除条件。真实 Provider/普通用户合成 ORM/隐藏 Oracle 的后续复杂查询和层级澄清用例通过，早期 FAIL 保留；“客户总数”样例因 Oracle 口径不明确判 NOT SCORABLE，不当作功能通过或失败。组件定向/全 M3/M2 Retriever 回归通过，CC 于 11-20 关闭；本 CC 不执行 UI HVR。

**复盘判断：** 不只是 Prompt 失败，Retriever 的搜索字段静默忽略属于组件契约缺陷；而 Domain 修正之后，关系 ID 推断和错误恢复仍属于 Agent 规划行为。改动用现有 Retriever 与元数据，没有加新公开工具或规划模型。证据：[CC v0.2](../CC-M4-02_意图理解与任务规划_v0.2.md)、[IHR](../IHR-CC-M4-02.md)、[ATR](../ATR-CC-M4-02.md)、[FR](../FR-CC-M4-02.md)、[RCA-009](../../verification/m4_rca/RCA-009_CC-M4-02_Relation_Query_Planning.md)。负责人授权使用现有开发库 `odoo18e_llm`；不创建数据库。

### 2.3 CC-M4-03 — 最终消息与失败恢复（11-20 至 11-21）

**目标：** 分清静默内部工具过程与最终业务答复；在 Odoo 事务持久化、Bus/SSE/Discuss 发布、用户刷新之间保留消息一致性；遇到错误时做有界纠正，写操作状态未知不得盲重试。

**过程：** 负责人审查后将 v0.1 修到 v0.2，明确不在业务方法手工 `cr.commit()`；区分中间 Retriever 错误与最终失败消息；未知副作用按相关操作状态核验而非强行应用 Office 全套字段。自动化和真实 Provider 受控错误注入覆盖 `INVALID_QUERY`、`FIELD_NOT_FOUND`，Agent 保留原业务条件并有限纠正；两次相同错误后停止。Thread 1995 / Version 556 / Session 566 有一次 Office 调用，无 Current 变化；远端 Hosted CI response/tool/file 和清理状态均 UNKNOWN，按安全策略不重发、不清理。Thread 866 的历史最终消息究竟在哪边界丢失也保留 UNKNOWN，不用新的可控故障注入冒充历史根因已查明。

**结果：** Silent Retrieval 当前非流式消息路径、受控 handoff 失败和自动化回归通过；流式路径的 generator 续接未修复/未验证。CC 11-21 经负责人批准关闭。它解决的是消息/恢复边界，不代表 Agent 一般业务意图正确；Thread 1993 的错误模型/零结果属于 M4-02。证据：[CC v0.2](../CC-M4-03_最终消息与失败恢复_v0.2.md)、[IHR](../IHR-CC-M4-03.md)、[ATR](../ATR-CC-M4-03.md)、[FR](../FR-CC-M4-03.md)、[Thread 866/1995 evidence](../evidence/CC-M4-03)。

### 2.4 CC-M4-04 — Excel 结果验证（11-21 至 11-22）

**目标与评审：** 验证器应检验可独立证明的数据和文件完整性，但不应成为第二个业务规划器、聚合计算器或 Excel 引擎。负责人修订 CC v0.1 为 v0.2：可分 `VERIFIED / MISMATCH / INSUFFICIENT_EVIDENCE`；LibreOffice 是可选隔离重算，不是所有 Excel 编辑必需；验证失败/证据不足不自动取代用户决定，但现有文件损坏、权限、SHA 等硬边界依原规则。

**实际覆盖：** 逐记录投影检查身份/值/关系；明细+汇总、纯聚合以明确的分组键/指标/已声明规则与独立 Oracle 核对；必要时在副本重算公式并保持原 SHA；错误注入能阻断 Candidate/Current 推进。8/8 CC 强制测试通过，M3 自动化 75/75，M2 定向 28/28。真实 Provider 仅验证 Agent 能理解三态回执；没有完成 Hosted CI 真实 Excel 生成、业务用户确认/下载，因此留给 M4-05。聚合范围仍有限，不能宣称通用任意公式计算。负责人 11-22 批准关闭。证据：[CC v0.2](../CC-M4-04_Excel结果验证_v0.2.md)、[IHR](../IHR-CC-M4-04.md)、[ATR](../ATR-CC-M4-04.md)、[FR](../FR-CC-M4-04.md)。

### 2.5 CC-M4-05 — 最终集成和真实 UI HVR（11-22 至 11-25，仍未关闭）

**目标：** 真实 Odoo UI、Provider、Retriever、Collector、Hosted CI、Office 候选、人工确认、Finalize、下载与业务 Oracle 完整闭环；不是单次 Tool Call 或生成文件就算通过。

**已经证明的部分：** HVR-01 与 HVR-03 在 Administrator UI 下通过 Oracle、Accept/Finalize、下载 SHA；HVR-02 初次 Candidate v844 的关系明细错联/身份列缺失被精确定位，根因是 Collector 仅把父、子、关系分开交给 Hosted CI 并要求其重建关联。最小修复由 Collector 形成确定 `(parent_id, record_id)` projection，Agent 通用计划指引按 root/collection contract 区分，验证器保持严格。Thread 2655 Candidate v889 的 148 个报价、296 明細/父子对、12 汇总组和最终下载通过 Oracle，SHA 一致；M3 80 项、M2 定向 28 项通过。之前 Lost connection、Session/CSRF、输出预算等测试问题分别处理；GET/EventSource 路由真实协议回归补齐。证据：[FR](../FR-CC-M4-05.md)、[ATR](../ATR-CC-M4-05.md)、[HVR](../HVR-CC-M4-05.md)、[v844 diff / v889 UI trace](../evidence/CC-M4-05)。

**原始业务任务的验收记录存在口径未同步：** M4-05 HVR-04 Thread 2730 和 2807 的正式 IHR/FR 按 `Outbound Date` (`o_date`) 及 project ID 1 核验，目标范围为 0 条；Thread 2807 却按名称包含查询导出合成子项目 ID 29 的 7 条，故当时保存的 M4-05 FR 判业务 FAIL。期间用户明确指出项目页面/记录，并纠正名称查询应使用不区分大小写的包含匹配；用户也指出 `date` 与 `o_date` 是不同日期字段。随后用户明确要求改变日期字段定义并重跑 HVR。现存 M4-05 IHR-021/FR 仍将 `date` 的 228 单/382 明细作为对照，未同步这条后续指令；随后 CC-M3-04 的 Thread 3031 则明确按用户确认的 `date`（Order Date）完成 228/382 两轮、Oracle、真实下载及 Accept/Finalize。两份证据分别属于不同 CC/Thread，且业务澄清和文件交接条件不同。故历史上可以确认的是：原 `o_date` 运行失败；后续 `date` 口径在 M3-04 验收样例通过；是否将后者登记为满足经用户变更后的 M4-05 HVR-04，当前正式 CC 记录没有裁定，状态映射 **UNKNOWN / 待负责人复核**。本复盘不静默改写任一 FR。

**HVR-05 入库订单任务：** 新增验收要求是 2026 年 6–9 月已确认的 Hoymiles 入库订单三轮文件操作。版本 1113 出现 225 条源→205 条工作簿数据行。针对同样本做的 Hosted CI A/B TV 显示给模型相同 JSON/XLSX/模型的 A 原始指令与 B 明确逐行写入指令均可以得到 225 条，但版本 1113 内部具体为何过滤 20 条未能证实；负责人接受 TV 结论、保留 **UNKNOWN**，并明确不调整架构/指令/验证器。完整三轮、Candidate/Accept/Finalize/真实下载验收没有完成，故 HVR-05 不是 PASS。来源：[追加验收范围](../CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)、[1113 Provider 指令](../evidence/CC-M4-05/HVR04_05/rca_version_1113/provider_instruction_1113.txt)、[A/B TV 与结果](../evidence/CC-M4-05/HVR04_05/rca_version_1113)、[用户确认记录](../FR-CC-M4-05.md)。

### 2.6 HVR-04 / HVR-05 逐事件核对：业务纠偏与技术证据分开

| 顺序 / 日期 | 可核实的事件与结果 | 负责人介入 / 当时判断 | 复盘边界 |
|---|---|---|---|
| 11-24，Thread 2730 首轮 | Agent 找到出库订单模型，但项目等值搜索为 0 后放宽到名称包含，实际取到合成子项目 ID 29 的 7 单并生成 Candidate v890；Oracle 当时对主项目/日期口径为 228 单、382 明细（Order Date）或 0 单（Outbound Date）。未完成第二轮，也未 Accept / Finalize / 下载。 | 负责人提供项目页面和具体订单作为业务定位证据，指出大小写精确匹配/等值匹配不适用，并要求根据业务语义采用不区分大小写包含；也明确“Outbound Date”。 | 这是 Agent 对业务范围及日期含义处理不充分的人工纠偏；自然语言任务通过工具获得一次文件，不等于范围正确。证据：[IHR-019](../IHR-CC-M4-05.md)、[HVR-04 UI 轨迹](../evidence/CC-M4-05/HVR04/HVR04_ui_trace_20261124.md)。 |
| 11-24，Thread 2807 重测 | Agent 按包含名称和 `o_date` 生成 7 行文件；两轮均有 Candidate、Accept、Finalize 和真实下载，文件结构/哈希可核对。最初 Oracle 按当时宽泛匹配的合成项目范围判通过。 | 负责人随后根据项目 ID 1 的页面/订单和日期语义要求复核；IHR-021 发现 7 行全部属于测试子项目 ID 29，而 ID 1 按 `o_date` 的 2026-09 范围为 0 行，且用户举例的订单 272 的 `date` 为 2025-10-20、`o_date` 为空。 | IHR-020 原先对 7 行业务结果的通过判断被 IHR-021 更正；生命周期真实操作保留，但原 HVR-04 业务 Oracle 不一致，不能记 PASS。工具使用 `ilike` 符合后续用户指定的名称匹配策略，并不自动证明项目范围正确。证据：[IHR-020/021](../IHR-CC-M4-05.md)、[scope recheck](../evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md)。 |
| 11-24，字段口径变更要求 | 用户明确要求把日期字段定义改为 `date` 并重跑；只读 ORM 对照为项目 ID 1 的 `date` 2026-09 共 228 单、382 明细，与 `o_date` 0 单不同。 | 这是负责人对业务口径的明确变更/澄清，不是 Agent 从模型元数据自行推断出的同义字段。 | M3-04 Thread 3031 后续按 `date`（Order Date）且经业务澄清完成 228/382 的两轮 UI/Oracle/下载验收；但该记录属于独立 CC、Thread 与修复路径。当前 M4-05 IHR/FR 未把这项独立 HVR 正式映射为 M4-05 HVR-04 完成，归属仍待负责人裁定。证据：[M3-04 HVR](../evidence/CC-M3-04/HVR-04-05_20261125.md)、[M4 HVR 附加范围](../CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)。 |
| 11-25，Version 1113 | HVR-05 第一轮 Collector 交付 225 条；候选 XLSX 有 205 个唯一身份，缺 20、无多余/重复、已输出字段无误；`export_integrity_failed` 阻止接受和交付，后续两轮未执行。 | 负责人要求先暂停盲目重试并审查文件、CI 执行、缺失身份特征；Ref 长度统计显示相关性，但报告不把相关性说成过滤根因。 | 已确认遗漏发生在 Provider/Hosted CI 候选生成边界；该次 CI Python 未保存，内部具体机制 UNKNOWN。证据：[Version 1113 RCA](../evidence/CC-M4-05/HVR04_05/rca_version_1113/RCA_Version1113_225-to-205_20261125.md)。 |
| 11-25，独立 A/B TV 与用户裁定 | 相同 225 条 JSON、空白 XLSX、模型和其余逻辑参数下，A 原始指令与 B 简化逐行指令都生成 225 条；两组字段/身份/顺序一致。A 11 次 CI 调用、30,742 tokens、49.419 秒；B 16 次、14,804 tokens、66.570 秒（总耗时口径含上传、请求、下载、清理）。 | 用户接受结论，确认版本 1113 精确根因保留 UNKNOWN，并要求不修改架构、指令、校验器或业务规则。 | 复测不能证明 1113 当次具体代码根因，也不构成 Hosted CI 普遍可靠性结论或 HVR-05 PASS；三轮真实 UI 验收仍未完成。证据：[A/B TV](../evidence/CC-M4-05/HVR04_05/rca_version_1113/AB_TV_Version1113_InstructionComparison_20261125.md)、[用户接受记录](../FR-CC-M4-05.md)。 |

## 3. M4 技术质量、复用和人工介入

- **正向能力：** M4-01 将模型召回和 Agent 选模分开量测；M4-02 将 ORM 搜索语义和 Agent 查询计划分开定位；M4-03 保留线程/副作用 UNKNOWN；M4-04 限定验证器边界；这些显示问题归因逐步从“总体失败”细分到可行动层级。
- **未经用户授权的需求被及时删除：** 用户撤销企业级白名单、独立审计治理和预设 M5 后，TDD 范围随之收紧；现有 ACL、Record Rules、必要文件与确认机制保留。这一调整避免把先前材料中的治理愿望自动升级为产品范围。
- **依赖条件较强：** M4-01 在明确授权 Registry 元数据外发后通过；M4-02/03 依赖 GPT-5.6 Luna 和正确绑定 Retriever/Office；CC-05 用 Administrator 完成验证，不代表低权限业务用户授权矩阵完整通过。
- **人工纠偏：** 用户指出 `ilike` 而非大小写精确/等值匹配、明确项目页面、指出 Order Date 与 Outbound Date 是不同业务字段；用户还允许本地 Administrator/testing credentials 的自主恢复。对业务含义的解释必须和用户答复分开记，不应由系统用泛化匹配扩大结果。
- **HVR 责任线：** 文件完整性门禁验证结果是否保留 Collector 的数据；业务范围是否正确要另由 Agent 约束追溯和 Oracle 证明。Thread 2807 有合法文件与生命周期，但 Oracle 发现查询集错误，是“文件正确交付错误数据”，不能归因于文件验证器误判。

## 4. M4 结论和待审

- M4-01 至 M4-04 均按各自 CC 经负责人批准关闭；各自用例范围有限，不能替代最终业务任务。
- M4-05 当前 FR 是提交关闭评审/未关闭。HVR-01/03 PASS、修复后 HVR-02 PASS；其保存的 HVR-04 原 `o_date` 口径为 FAIL；HVR-05 的 225→205 内部原因 UNKNOWN 且三轮验收未完成。
- 负责人随后明确要求改为 `date` 并重跑；M3-04 Thread 3031 已有对应的 228/382 两轮业务结果证据，但 M4-05 FR/IHR 未同步登记该口径变化。不能把不同 CC 的记录自动合并，也不能忽略后续明确用户指令；复盘需由负责人决定是否对 M4-05 的 HVR-04 状态作正式追加/更正，并区分“原自主执行”与“经业务澄清后的执行”。
- 最终业务目标 STD-03 要求普通业务员用自然语言完成可验证业务任务。现有 HVR 有成功代表例，也有业务范围错而生命周期成功的反例；因此不能据工具/文件子系统完成度推定 STD-03 已达成。
- M4 时段 8 个自然日期，不是 8 天实际工作；真实工时与 Agent 时间未知。

## 5. 证据索引

- [M4 原始 20 项 TV 执行报告](../../verification/M4_TV_Execution_Report.md)、[缺陷登记](../../verification/M4_TV_Defect_Register.md)
- [M4 20 项根因汇总/计划/复测](../../verification/M4_TV/M4_TV_Closure_Record_20261118.md)；[SRS scope](../../verification/M4_TV/M4_SRS_Scope_Alignment_Report.md)
- [TDD v0.1 Draft](../../design/TDD_office_engine_m4_v0.1_DRAFT.md)、[冻结 TDD v0.2](../../design/TDD_office_engine_m4_v0.2.md)、[Implementation Plan v0.1](../IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md)
- [针对性 TV 计划 v0.2](../../verification/M4_TV/M4_Targeted_TV_Plan_v0.2.md)、[Spikes](../../verification/M4_TV/SPK-M4-DISCOVERY-01_Report.md)、[消息 Spike](../../verification/M4_TV/SPK-M4-MESSAGE-01_Report.md)、[聚合 Spike](../../verification/M4_TV/SPK-M4-AGGREGATION-01_Report.md)
- CC-M4-01～04：分别见本目录 `CC-M4-0x`、`IHR/ATR/FR-CC-M4-0x`。
- CC 草稿/版本链：[M4-01 v0.1 Draft](../CC-M4-01_通用业务对象发现_v0.1_DRAFT.md)、[v0.2](../CC-M4-01_通用业务对象发现_v0.2.md)；[M4-02 v0.1 Draft](../CC-M4-02_意图理解与任务规划_v0.1_DRAFT.md)、[v0.2](../CC-M4-02_意图理解与任务规划_v0.2.md)；[M4-03 v0.1 Draft](../CC-M4-03_最终消息与失败恢复_v0.1_DRAFT.md)、[v0.2 Draft](../CC-M4-03_最终消息与失败恢复_v0.2_DRAFT.md)、[v0.2](../CC-M4-03_最终消息与失败恢复_v0.2.md)；[M4-04 v0.1 Draft](../CC-M4-04_Excel结果验证_v0.1_DRAFT.md)、[v0.2 Draft](../CC-M4-04_Excel结果验证_v0.2_DRAFT.md)、[v0.2](../CC-M4-04_Excel结果验证_v0.2.md)；[M4-05 v0.1 Draft](../CC-M4-05_最终集成与真实UI验收_v0.1_DRAFT.md)、[v0.2 Draft](../CC-M4-05_最终集成与真实UI验收_v0.2_DRAFT.md)、[v0.2](../CC-M4-05_最终集成与真实UI验收_v0.2.md)
- [CC-M4-05 FR](../FR-CC-M4-05.md)、[ATR](../ATR-CC-M4-05.md)、[HVR](../HVR-CC-M4-05.md)、[HVR-04/05 additions](../CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)
- [M3-04 228/382 HVR](../evidence/CC-M3-04/HVR-04-05_20261125.md) — 独立 CC/Thread，供比较，不覆盖 M4-05 历史状态。
- 全量物理文件与阅读覆盖见[清点说明](Office_Engine_Historical_Review_Coverage.md)、[Inventory CSV](Office_Engine_Physical_Document_Inventory.csv) 和 [Markdown 事件索引](Office_Engine_Document_Event_Index.csv)。
