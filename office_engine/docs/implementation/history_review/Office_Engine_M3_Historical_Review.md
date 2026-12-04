# Office Engine M3 历史复盘

**状态：** 阶段历史复盘稿，供负责人审阅  
**时间口径：** M3 原三份 CC 集中在 2026-11-13—16；Hosted CI JSON 文件交付缺陷修复在 2026-11-25。阶段总跨度约 13 个自然日（10-13—25，首尾计），与 M4 同期实施。实际工时、Provider 等待时间和 Agent 执行时间均 **UNKNOWN**。  
**资料边界：** M3 TDD v0.4、Plan v0.3、CC/IHR/ATR/HVR/FR、TV/Spike、M3-04 补充实施及可见 Git commits；未修改任何原始状态。

## 1. 目标与架构边界

M3 的目标是在 M2 Route B 上接入自然语言 Odoo 记录导出，保证数据集分页完整、关系明细不漏、Retriever 内部成功探索不刷屏，并将完整数据可靠交给现有 LLM + Hosted Code Interpreter 生成 Excel。责任划分为：LLM 识别任务/字段/关系和输出意图；Retriever/Collector 按确定查询计划以当前用户 ORM 权限完整收集；Hosted CI 处理文件；Odoo 做客观数据/版本完整性和 Candidate 生命周期。M3 不引入本地业务规划器或 Excel Writer。

冻结基线是 M3 TDD v0.4 与 Implementation Plan v0.3；原 SRS 被负责人明确判定 N/A，未追加一份 M3 SRS。来源：[TDD](../../design/TDD_office_engine_m3_v0.4.md)、[Plan](../IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md)、[M3-02 前置 Spike](../evidence/CC-M3-02/IHR-CC-M3-02-Complete-Data-Office.md)。

## 2. 按 CC 时间顺序复盘

### 2.1 CC-M3-01 — Retriever Enhancement

**建立原因：** M4 之前的技术验证表明原有 `odoo_record_retriever` 公开工具缺少模型/字段 Registry 发现、可说明的分页、稳定排序、批量 `in/not in` 过滤和结构化错误。CC 将这些能力作为现有 Retriever 的下游扩展，而不是增加 Registry Tool。

**过程和验收：** 修订到中文/冻结 v0.2 后，核实旧 `search` 调用兼容，`discover / describe / search` 在单一工具内分发；Registry 元数据可发现（按负责人决策不受业务 ACL 限制），实际业务 `search` 仍用 ORM 当前用户权限。通过真实 OpenAI Tool Calling 验证 `in / not in` 数组参数和标量条件，同时有 TransactionCase/ORM 权限测试。最终 FR 记 SATISFIED/CLOSED；实现 commit `c921ff0`、文档关闭 commit `1b64e64` 可见于 Git 记录。

**影响：** M4-01 复用并继续扩展这一工具；M4-02 又发现 `search(query=...)` 的 operation 参数可能静默忽略及非搜索字段条件可能被 ORM 变成空谓词。后两项属于 M3 工具接口实现缺陷/契约缺口，不应追溯为 Registry Discovery 失败。证据：[CC v0.2](../CC-M3-01_Retriever_Enhancement_v0.2.md)、[IHR](../evidence/CC-M3-01/IHR-CC-M3-01-Retriever.md)、[ATR](../evidence/CC-M3-01/ATR-CC-M3-01-retriever.md)、[FR](../FR-CC-M3-01_Retriever_Enhancement.md)、commit `2719bceb`。

### 2.2 CC-M3-02 — 完整数据 → Office

**建立原因：** Retriever 单页上限不能成为最终 Excel 行数限制，且 LLM 不应在上下文中记忆、拼接多页记录。该 CC 设计确定性 Collector 自动分页、身份去重、批量关系读取、完整 handoff、候选文件验证和 M2 版本确认链。

**设计检查及停顿：** 实施前做 Hosted CI 文件输入/输出、Candidate 生命周期、全量数据交接等最小 Spike。另专门确认新建工作簿能否用最小空白 XLSX 作为源附件并复用 M2 Candidate→Accept→Finalize，而非创建 source-less Candidate。实施中发现 Route B 空工作簿的初始版本登记与 M2 既有 Candidate 生命周期接口不完全相容；负责人授权最简单的 M2 兼容修改，保持用户确认机制。

**失败、修正、最终结果：**

1. 首次 148 条 Provider XLSX 有 148 个身份，但多一个全空 `__office_parent_id` 辅助列，被初始投影契约拒绝。随后 2 次请求在 Provider response 前连接/超时，无可用 Candidate。失败被保留；没有因输出看似可读而降低缺失/错值校验。
2. 核实这列只是空辅助列，数据身份与字段完整；调整的是通用核验器对**无业务含义的空辅助列布局**要求，不放宽缺行、重行、身份错配或字段值检查。
3. Handoff 按真实 Collector 父子关系对构造确定性投影，避免 Hosted CI 自行重建父子关联。同期修复关系类型校验与 Candidate 摘要取值问题。
4. 自动化覆盖 148 条 `100+48`、251 条 `100+100+51`、关系类型、分页/计数漂移、资源门槛、并发 freshness、故障关闭、Candidate 生命周期。真实 Provider 两组数据逐行和独立 ORM Oracle 完全匹配；148 条跑过 Accept→Finalize、同 SHA；251 条完成候选文件核对。最终 M3 Export 20/20，选定 M2/M3 定向回归通过。负责人 11-16 关闭 CC。

**分类与影响：** Collector/身份/同一读视图是必要新增能力；blank XLSX 复用 M2、没有另造本地 Writer 是简化复用；首次投影拒绝空辅助列是过严的布局契约，修正为通用容错但保留内容完整性；早期超时为外部调用失败，具体低层根因未知。最终文件仍保留 M2 `PARTIALLY_VERIFIED` 级别，CC-02 本身不是完整 Agent UI HVR。证据：[冻结 CC](../CC-M3-02_完整数据至Office_v0.2.md)、[IHR](../evidence/CC-M3-02/IHR-CC-M3-02-Complete-Data-Office.md)、[ATR](../evidence/CC-M3-02/ATR-CC-M3-02-complete-data-office.md)、[FR](../evidence/CC-M3-02/FR-CC-M3-02_Complete_Data_Office.md)、[Preimplementation Spikes](../ATR-M3-02_Preimplementation_Spikes.md)。实现基线 commit `139d130`，关闭/推送记录见 CC-M3-02 IHR。

### 2.3 CC-M3-03 — Silent Retrieval + Final HVR

**建立原因：** 成功的内部模型探索、describe、search 与 Collector 协同不应在 Discuss 变成多条业务消息；但内部记录、工具执行回执、错误诊断、最终业务答复/澄清/失败仍应保留和可见。CC 同时要求一次真实 Agent UI 的完整导出 HVR。

**实施和 HVR：** 修复 `mail.message` 静默标记、Discuss/SSE/Bus 边界及消息时间点；保留错误消息上下文。Thread 677 真实 UI 使用自然语言请求、Agent 自主发现订单和明细模型、完成 148 张合成订单及 185 条明细，经过 Candidate 395、Accept、Finalize 和真实浏览器下载；Oracle 核对身份、字段、父子关联、SHA 均通过。M3 定向 42 项通过。

**后续发现和保留失败：** 附件上下文超过最近 25 条消息会丢失，后续通过 Provider 构上下文时取当前 Thread 最新有效附件，同时允许用户点名历史附件优先；测试覆盖 100+ 用户消息及指定历史附件。这是完成 Thread 任务连续性的最小补充，没有改最近 25 条机制。M2 全量回归有 13 failures/69 errors，67 个 OfficeCore worker pipe EOF 根因当时 UNKNOWN；依赖第二家公司的测试按本 CC 范围不适用。基于 M2 定向 12、M3 42 和 HVR 做范围化“未发现本 CC 引入回归”判断，不宣称 M2 全量通过。

**重要下游回归：** CC-M3-03 提交 `2719bceb` 在覆盖 Odoo 原生 Discuss EventSource Controller 时把 GET 路由限制成 POST。自动化回归通过，真实 UI HVR 后续发现 AI 消息发送失败/Lost connection。根因是破坏原生 HTTP 契约，自动化没覆盖真实协议层。M4-05 才做最小 GET 恢复和协议回归。此错误展示中间组件单测不能覆盖原生 route contract。证据：[M3-03 IHR](../evidence/CC-M3-03/IHR-CC-M3-03-Silent-Retrieval.md)、[ATR](../evidence/CC-M3-03/ATR-CC-M3-03-Silent-Retrieval.md)、[HVR](../evidence/CC-M3-03/HVR-M3-03-001.md)、commit `2719bceb`。

### 2.4 CC-M3-04 — Hosted CI JSON 文件交付缺陷修复（11-25）

**建立原因：** M4 HVR 曾观察到 Collector 完整 JSON 经 `input_text` 传给 Provider，但 Hosted CI 文件执行环境拿不到可靠的结构化数据输入，产生 228 条源记录→0 条 Excel 数据行。先审查设计依据，再由负责人授权隔离 A/B TV。

**TV 与实施：** 用相同 228 条 JSON/XLSX/模型对比：A 通过 `input_text` 传完整 JSON；B 将 `dataset.json` 作为文件并通过 `container.file_ids` 挂载给 Hosted CI。Shell TV 证明文件路线能生成全量指定列文件；用户接受 TV 结论。随后用户授权修改 M3 TDD并建立修复 CC。M3-04 把完整 dataset 文件化交付，并保留 Collector、数据结构、权限、版本和验证；适配器兼容旧 M2 调用无 supplemental files 的形状。M3 全模块 84 项、M2 定向 28 项及 Adapter 38 项通过；真实 HVR 在 Thread 3031 完成 228 个订单/382 个产品明细两轮 Excel，Oracle、下载 SHA、Accept/Finalize 通过。

**边界：** 这是 Route B 数据交接格式的缺陷修复，不是改用本地 Excel Writer，也没有证明原先由 LLM 在 Hosted CI 环境运行 Python“本身不可靠”。CC 最终 FR 仍 `SUBMITTED FOR OWNER REVIEW`，因为新增了 `source_field=null` 公开参数语义，偏离初版“无 Schema 变化”要求，须负责人裁决。HVR-04/05 是 M3-04 后的两个连续出库导出轮次，且项目/日期语义已由用户澄清；不能据此宣称原始自主规划无须澄清，也不能与 M4-05 的 HVR-04/HVR-05 状态混用。证据：[CC-M3-04](../CC-M3-04_JSON文件交付缺陷修复_v0.1_DRAFT.md)、[ATR](../ATR-CC-M3-04.md)、[IHR](../IHR-CC-M3-04.md)、[FR](../FR-CC-M3-04.md)、[HVR 04/05](../evidence/CC-M3-04/HVR-04-05_20261125.md)、[独立 JSON File Handoff TV](../../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)。

### 2.5 数据交接：TV、工程选择、实际缺陷和纠偏的分界

| 日期 / 阶段 | 原始证据与运行事实 | 当时判断 / 设计选择 | 后续回看 |
|---|---|---|---|
| 11-15 前置 Spike | Hosted CI 能打开 XLSX sentinel、Collector 对分页规模有相应组件样本、REPEATABLE READ 与输出核验有单独测试。Spike 没有将完整业务 JSON 同时走 `input_text` 和 `container.file_ids` 比较，也没有用 228 条记录贯通 Collector→Hosted CI。 | 这些结果回答了若干组件问题；当时没有证据证明完整结构化集合作为输入文本会自动出现在 Hosted CI 执行容器文件系统。 | 将这些 Spike 统称“已验证完整交接”是过度外推；它们通过不代表后来的大数据交接假设已被测试。来源：[前置 Spike ATR](../ATR-M3-02_Preimplementation_Spikes.md)。 |
| 11-15 至 11-16 CC-M3-02 实施 | 初版 Collector 将结构化结果放入给 Provider 的 `input_text` 指令 JSON；Hosted CI 收到空白 XLSX 技术载体。148 条数据首轮还出现空的 `__office_parent_id` 辅助列，严格输出投影因此拒绝；之后该布局缺陷作通用修正。 | 由于 M2 Adapter 已把普通文本作为模型上下文、XLSX 作为可挂载文件输入，实施选择沿用 `input_text` 放数据的现有输入形状，未先证实 CI Python 能直接读取整段业务 JSON。 | 空辅助列是独立的输出列契约问题，和 228→0 的数据交接问题不能混为一谈。148 行完整测试证明当时合成/样本链可跑，不证明任意较大 JSON 输入能在 CI 环境可靠读到。 |
| 11-25 M4 HVR 版本 938 失败 | 用户后来审查版本 938 的 Provider 输入、附件、CI 代码与结果；观测到 228 条 ORM 源记录而候选工作簿 0 行。具体版本 938 内部模型究竟如何解释/执行未被证据唯一定位，内部精确根因为 UNKNOWN。 | 初步失败不能被解释为输出验证器“误判”，也没有证据可说明是业务查询范围问题。用户要求先检查数据交付、文件读取和 CI 代码，不盲目重跑。 | 0 行差异表明应检查生成输入到执行环境的交接，而不是先降低 Oracle/完整性门禁。 |
| 11-25 独立 Shell A/B TV | 同一 228 条 JSON（38,336B）、1,512B 空白 XLSX、同一模型/参数：A 把完整 JSON 放入 `input_text`，Provider 请求没有把该 JSON 挂载为 CI 文件；CI 最终产物只有表头、0 条数据行。A 记 15,152 input + 2,315 output = 17,467 tokens，36.701 秒（含适配器清理）。B 经 Files API 上传 `dataset.json` 并通过 `container.file_ids` 挂载，CI Python 读取 JSON，产出 228 行、五列逐字段一致；B 为 5,390 tokens，Responses 25.681 秒，上传/下载后到下载完成约 29.922 秒（不含清理）。这些耗时口径不完全一致，不能直接作为性能优劣比较。请求、执行代码、输出及文件证据已脱敏归档。 | 负责人接受 A/B 结果，接受版本 1113 内部精确原因 UNKNOWN；随后授权仅为 M3 增加文件式 dataset handoff 缺陷修复，不授权转成本地 Excel Writer。 | 可确认旧交接契约没有把大型结构化 JSON 作为 Hosted CI 可读文件提供；不能反向断言模型在版本 938 内部的全部决策细节。A/B 独立 Shell TV 证明机制可行，之后还必须由实际 M3 UI HVR 验证完整链路。 |
| 11-25 CC-M3-04 HVR | Thread 3031 中 228 个订单/382 条产品明细，两轮导出保持一单一行；独立 Oracle、Candidate/Accept/Finalize、真实下载 SHA 通过。 | 该 HVR 验证了“完整 JSON 文件挂载→Hosted CI 读取→现有 M2 生命周期”的修复路线。 | 这是经用户对项目/日期含义澄清后的真实链路证据，不是无提示自主选字段/项目的证明；FR 仍提交评审，不能把文档状态提前写为关闭。 |

**区分五类判断：** (1) `input_text` 是 Provider 上下文，不自动等同于 CI 文件系统中的 `dataset.json`：由 A/B 实际请求形态支持；(2) 版本 938 具体生成代码为什么没重建行：仅有当前检查结果，根因 **UNKNOWN**；(3) 文件式交接如何工作：B TV 已实测；(4) 正式 M3 模块是否修复/业务完成：需依赖 CC-M3-04 实施与 Thread 3031 证据；(5) 是否关闭该 CC：由负责人评审，当前 FR 未批关闭。不能把这五项压缩成一个笼统的“模型出错”结论。

## 3. M3 返工分类和 AI 行为评价

| 分类 | 复盘结论 |
|---|---|
| 必要建设 | Registry 发现、分页收集、关系明细完整性、数据 handoff 完整性、静默可见性及附件上下文持续可用，是把 M2 文件编辑扩展成 Odoo 数据导出的必要能力。 |
| 计划内开发 | 单一 Retriever、Collector 与 M2 Candidate 生命周期复用；真实 HVR 和独立 Oracle；按当前用户 ORM 查询，未用 sudo 取业务数据。 |
| 设计返工 | M3-02 首版空辅助列布局要求过严；M3-03 将原生 EventSource route 契约改成 POST，是重要兼容失误；M3-04 `input_text`→文件 handoff 的实验发现一条此前未验证的关键数据交付假设。 |
| 实现缺陷修复 | M3-02 relations/type validation 和摘要值缺陷；M3-03 附件上下文截断；M3-04 Provider Adapter supplemental file 传递及 CC-05 后继交接。 |
| 重复建设 | 当前证据支持复用了 M2 Version Service/Office Tool、M1 `office_verify` 的理念和 Odoo-LLM Thread/Provider；没有证据证明另建了独立业务查询工具或本地 Excel Writer。M3 新建 Collector 和 handoff 是不同职责，不能简单称为重复。 |

AI 的强项是把完整数据量、父子身份、版本和权限转为确定性测试与 Oracle；M3-02 最终证据质量较强。薄弱点是 M3-03 对原生 GET/POST 外部契约回归不足，以及 M3-04 前没有先验证 `input_text` 是否可被 Hosted CI 文件执行直接消费。后续路线发现是由用户要求审查、独立 Shell TV 证明，而非现有记录能证明 AI 自发在 HVR 失败早期提出这一替代 handoff。对“主动性”结论应保留这一证据边界。

### 3.1 历史记录中的四类判断

| 类别 | M3 内容 | 记录口径 |
|---|---|---|
| 历史事实 | 148/251 完整数据运行、首轮空辅助列拒绝、Provider 超时、M3-03 EventSource GET→POST 回归、附件上下文超过 25 条消息丢失、版本 938 的 228→0、同数据集 A/B 输出 0/228、M3-04 Thread 3031 228/382 行/关联的 UI 与 SHA 证据。 | 以对应 CC/IHR/ATR/HVR/TV 为主；Thread/版本/样本不同的证据分开保存。 |
| 当时判断 | 11-15 单项前置 Spike 被用于说明若干组件可行；M3-02 先沿用 `input_text` 交接形状；M3-03 将静默属性接入 Discuss/SSE/Bus；版本 938 初始属于数据 handoff/执行失败调查对象。 | 当时选择不等同于已经证明其关键假设；尤其 `input_text` 与 CI 文件系统可见性未被前置 Spike 覆盖。 |
| 事后评价 | 对相同输入 A/B TV 证明数据作为 Provider 上下文不自动成为 CI 容器文件；这是 handoff 合约缺口。独立解决该缺口后，HVR 仍需要真实 UI/业务 Oracle；版本 938 的内部模型操作仍未唯一定位。 | 已确认机制级缺陷与未确认的单次执行根因并列存在，不互相替代。 |
| 负责人补充事实/裁定 | 负责人批准 M2 Candidate 生命周期兼容修改、批准 JSON 文件 handoff TV/缺陷修复、接受版本 1113 精确根因为 UNKNOWN；HVR 期间提供并确认业务项目/日期语义。 | 这些决定是责任人授权或业务语义输入，不是组件测试证据；经过澄清的 HVR 不表示此前 Agent 自主识别了该语义。 |

## 4. 阶段完成度与影响

- CC-M3-01/02/03 均关闭；M3-04 已完成代码/组件/HVR报告，但 FR 尚待负责人评审。
- 148/251 条结构化数据多页导出及 228/382 条 JSON 文件交接有真实 Provider 或 UI 数据 Oracle 证据；不同 CC 不要把“组件真实 Provider”与“Agent 自主业务 UI”混为一谈。
- M3 给 M4 提供了 Registry、Collector、数据 handoff、Candidate 生命周期和 silent retrieval 基础。M4 发现的主要失败集中在 Agent 自主任务规划和数据正确范围，而非简单分页/Collector 遗漏。
- 2026-11-25 M3 HVR 的 228/382 两轮通过，与 M4-05 HVR-04 Thread 2807 失败同时存在：两次 Thread 的用户语义澄清、路由/数据交接和验收边界不同，必须分开引用。

## 5. 日历跨度与未知工时

M3 原 CC 集中在 11-13 至 11-16；随后 11-25 追加文件交接修复。按完整记录区间为 13 个自然日期，和 M4 实施重叠。各 CC 独立编码时长、等待审批、Provider/CI 请求耗时和 HVR 人工时间没有可靠工时表，均 **UNKNOWN**；不能把日历跨度当 Agent 工作天数。

## 6. 证据索引

- [M3 TDD v0.1 Draft](../../design/TDD_office_engine_m3_v0.1_DRAFT.md)、[v0.2](../../design/TDD_office_engine_m3_v0.2.md)、[v0.3](../../design/TDD_office_engine_m3_v0.3.md)、[v0.4 冻结基线](../../design/TDD_office_engine_m3_v0.4.md)、[实施兼容性 Addendum](../../design/TDD_office_engine_m3_v0.4_Implementation_Compatibility_Addendum_20261116.md)、后续 [v0.5 Draft](../../design/TDD_office_engine_m3_v0.5_DRAFT.md) / [v0.6 Draft](../../design/TDD_office_engine_m3_v0.6_DRAFT.md)
- [M3 Plan v0.3](../IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md)
- CC 历史版本：[M3-01 v0.1 Draft](../CC-M3-01_Retriever_Enhancement_v0.1_DRAFT.md)、[v0.2 Draft](../CC-M3-01_Retriever_Enhancement_v0.2_DRAFT.md)、[v0.2](../CC-M3-01_Retriever_Enhancement_v0.2.md)；[M3-02 v0.1 Draft](../CC-M3-02_完整数据至Office_v0.1_DRAFT.md)、[v0.2](../CC-M3-02_完整数据至Office_v0.2.md)；[M3-03 v0.1 Draft](../CC-M3-03_静默检索与最终HVR_v0.1_DRAFT.md)、[v0.2 Draft](../CC-M3-03_静默检索与最终HVR_v0.2_DRAFT.md)、[v0.2](../CC-M3-03_静默检索与最终HVR_v0.2.md)；[M3-04 Draft](../CC-M3-04_JSON文件交付缺陷修复_v0.1_DRAFT.md)
- [CC-M3-01](../CC-M3-01_Retriever_Enhancement_v0.2.md) / [IHR](../evidence/CC-M3-01/IHR-CC-M3-01-Retriever.md) / [ATR](../evidence/CC-M3-01/ATR-CC-M3-01-retriever.md) / [FR](../FR-CC-M3-01_Retriever_Enhancement.md)
- [CC-M3-02](../CC-M3-02_完整数据至Office_v0.2.md) / [IHR](../evidence/CC-M3-02/IHR-CC-M3-02-Complete-Data-Office.md) / [ATR](../evidence/CC-M3-02/ATR-CC-M3-02-complete-data-office.md) / [FR](../evidence/CC-M3-02/FR-CC-M3-02_Complete_Data_Office.md)
- [CC-M3-03](../CC-M3-03_静默检索与最终HVR_v0.2.md) / [IHR](../evidence/CC-M3-03/IHR-CC-M3-03-Silent-Retrieval.md) / [ATR](../evidence/CC-M3-03/ATR-CC-M3-03-Silent-Retrieval.md) / [HVR](../evidence/CC-M3-03/HVR-M3-03-001.md)
- [CC-M3-04](../CC-M3-04_JSON文件交付缺陷修复_v0.1_DRAFT.md) / [IHR](../IHR-CC-M3-04.md) / [ATR](../ATR-CC-M3-04.md) / [FR](../FR-CC-M3-04.md) / [HVR](../evidence/CC-M3-04/HVR-04-05_20261125.md)
- [M3 JSON handoff TV](../../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)
- 全量物理文件与阅读覆盖见[清点说明](Office_Engine_Historical_Review_Coverage.md)、[Inventory CSV](Office_Engine_Physical_Document_Inventory.csv) 和 [Markdown 事件索引](Office_Engine_Document_Event_Index.csv)。
