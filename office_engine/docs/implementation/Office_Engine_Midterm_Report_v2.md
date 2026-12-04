# Office Engine M1–M4 项目中期报告（历史复盘版）

**版本：** v2.0 Draft  
**统计基准日：** 2026-11-25  
**状态：** 阶段综合稿，待负责人审阅；四份阶段历史复盘仍为初稿  
**范围：** Office Engine M1–M4 的设计、实施、测试、HVR、路线变化、复用和未完成事项。  
**重要限制：** 本报告基于已完成的阶段复盘稿、组件使用追踪、物理文档盘点、专项审计及其引用的原始记录综合整理。物理清单中仍有 1,076 份文本/源记录未逐项语义核读，108 份二进制仅核对元数据；因此本报告不声称是全部历史文件的最终审计结论。证据不足之处标为 UNKNOWN。

## 1. 执行摘要

Office Engine 已形成一条可运行并被多个阶段复用的技术链：Odoo 当前用户权限下读取记录，经 Retriever/Collector 完整收集数据，把数据和工作簿交给 OpenAI Hosted Code Interpreter 处理，再通过 Candidate、用户确认、版本服务和 Odoo 附件交付。M1 的本地 Office Core 和验证能力仍留在仓库，承担受控文件处理及兼容路径；Route B 之后，通用工作簿内容生成转为 LLM + Hosted Code Interpreter。

项目**尚未证明**普通业务员只用自然语言即可稳定完成正确的 Odoo 数据导出和连续编辑。组件通过与业务任务通过不是同一结论：

- M1 最终状态为 **PARTIAL**：Core、回读验证、附件事务等局部交付有证据；CC-004/005 原验收仍为 `NOT SATISFIED`，CC-006 按 MVP 范围关闭没有改变这一状态。
- M2 在 2026-11-10 正式选择 Route B。普通 XLSX 创建、修改、Candidate/确认/下载有真实 UI 样例；若干多轮 HVR 曾失败，复杂格式与普遍文件保真没有被证明。
- M3-01～03 有负责人关闭记录。M3-04 的 JSON 文件交接已在 228 单/382 明细真实链路中验证，但其公开 Schema 偏离仍待负责人裁定，不能写成已关闭。
- M4-01～04 按各自范围关闭。M4-05 仍未关闭：HVR-01/03 和修复后的 HVR-02 有 Administrator UI 路径记录，但 HVR-02 的系统验证等级仍是 `PARTIALLY_VERIFIED`；HVR-04 曾交付其他项目记录。按后来确认的日期口径，独立 M3-04 Thread 3031 有 228/382 两轮通过记录，但没有正式替代或关闭 M4-05 HVR-04。HVR-05 的 225→205 缺行被完整性门禁挡住；独立 A/B 均可输出 225 行，但 Version 1113 的内部精确原因保留 UNKNOWN，三轮 HVR 未完成。

因此，当前最稳妥的总判断是：**文件生命周期、数据发现/收集及部分 Agent 任务能力已建立；最终自然语言业务交付标准仍未验收通过。** 不用一个百分比概括不同层级的完成度。

## 2. 证据口径和资料覆盖

本报告按以下顺序判断：冻结设计和 CC 界定“当时要求什么”；IHR/ATR/HVR/FR、原始请求/响应、Oracle 和实际下载文件说明“实际发生什么”；Git 用于确认可见的提交变化；负责人后续指令单独标为“负责人补充事实/裁定”，不回写成当时已知的事实。

阶段复盘引用的证据分为四类：

1. **历史事实：** 同期源码、工具轨迹、测试输出、Provider 记录、工作簿/下载 SHA、Oracle 和正式报告能够支持的执行结果。
2. **当时判断：** 当时 IHR/ATR/FR 对故障、根因和状态的判断。后续若被复核，应并列保留，不静默覆盖原记录。
3. **事后评价：** 阶段复盘对路线、职责边界和返工影响的分析，不能冒充同期 ADR 或负责人原话。
4. **负责人补充事实：** 后续明确的业务口径、授权或纠偏，按其实际发生时间和适用线程记载。

物理盘点快照基于当前工作区 SHA，不是不可变归档。当前盘点为 1,665 个物理文件、其中 Office Engine 1,562 个；用于事件重演的原始记录 265 份，54 份全文通读、211 份核读了事件相关内容但未证明全文通读；另有 1,076 份文本/源记录待逐项核读。新增本报告后，清单总量相应加一。详情见[历史复盘覆盖说明](history_review/Office_Engine_Historical_Review_Coverage.md)及[物理文档清单](history_review/Office_Engine_Physical_Document_Inventory.csv)。

四份阶段复盘的结论仍是**初稿**。本报告是基于这些初稿的综合，不以此宣称全量文档审阅已完成；M1/M2 早期 Git 历史尤其无法从当前可见 Git 对象完整还原。

## 3. 阶段与 CC 状态总览

| 阶段 | 原定职责 | 已有实际交付 | CC / 验收状态 | 日历记录窗口 | 尚未证明或未完成 |
|---|---|---|---|---|---|
| **M1** | 受控 Office 文件处理底座、回读验证和 Odoo 附件接入；不负责自然语言选模 | `office_core`、`office_verify`、Odoo 请求/附件适配、错误反馈和受限文件路径 | CC-001/002/003、Pre-Route Fix 按各自范围有通过记录；CC-004/005 FR 为 `NOT SATISFIED`；CC-006 按 Chat Adapter MVP 关闭。M1 总体 **PARTIAL** | 10-20～10-22；M1 TV 可追溯至 10-19 | 原 CC-004/005 的完整成功路径、完整格式和生产资源边界；M1 关闭状态不能等同 SRS 全部满足 |
| **M2** | 从 Mapping 路线演进到 LLM + Hosted CI 的 Office 创建/编辑，并接入 Candidate、确认、版本与下载 | Responses Adapter、单一 Office Tool 编排、工作簿版本服务、Candidate/Current、SHA、确认和附件交付；保留 Route A 兼容路径 | 15 个编号工作项（含基线审计与 CB 系列）；状态混合。CB-07/09 有真实 UI 证据，部分早期需求仍为 `PARTIAL`/`NOT SATISFIED`，CB-08 曾为 readiness 而非最终验收 | 10-23～11-11 | 复杂 Office 特性、普遍文件语义保真和全部多轮任务未通过；早期 Git 不足以重建净代码增量 |
| **M3** | 通用 Odoo Registry 发现、完整分页/关系收集、静默检索并把数据可靠交给现有 Office 路线 | 单一 Retriever 扩展、Collector、JSON 文件 handoff、完整性核对、Silence 和版本生命周期复用 | M3-01/02/03 有正式关闭记录；M3-04 的实现和 HVR 已提交评审，因公开 Schema 偏离待裁定 | 11-13～11-25，与 M4 重叠 | M3-04 的偏离接受/关闭决定；不同规模和任务形态仍需按证据限定，不外推为无限容量 |
| **M4** | 自主意图理解、动态规划、工具协同、结果验证、失败恢复和真实业务交付 | Registry 候选发现/重排、查询规划约束、消息和恢复边界、任务适配 Excel 核验 | M4-01～04 按各自范围经负责人批准关闭；M4-05 未关闭 | 11-18～11-25，与 M3-04 重叠 | HVR-04 最新业务范围闭环未完成；HVR-05 三轮未完成；最终业务标准未通过 |

### 3.1 各阶段技术边界与实际复用

- **M1：** 自建受限 Python Core、Office 回读验证和 Odoo wrapper；复用 Odoo ORM、权限、事务、附件与 filestore。M1 文件生产路径曾是真实工程路线，但没有证据证明它先与 Hosted CI 做了代表性业务规模的公平对照。
- **M2：** Route A 本地 Mapping/Office Core 生产路线先有实际实现；之后正式转为 Route B，由 LLM + Hosted CI 生成/修改文件，本地负责权限、文件、版本、确认与核验。不是另建 Hosted CI，也没有证据表明新增了本地通用 Excel Writer。
- **M3：** 复用 Odoo Registry/ORM/ACL、既有 `odoo_record_retriever`、M2 Office Tool 及 Candidate 生命周期；新增通用元数据发现、分页/关系收集、完整性核对和 handoff。完整业务 JSON 从 `input_text` 改为挂载 `dataset.json`，有独立 A/B TV 支持。
- **M4：** 没有独立业务模型或单独 M4 addon。主要扩展 M3 Retriever/Collector、M2 文件/版本服务、Provider 和 Discuss 消息链，增加选模排序、条件继承/规划约束、消息失败恢复边界与验证回执语义。

## 4. 按时间顺序的关键路线与业务事件

| 时间 | 记录支持的事件 | 结果及后续影响 |
|---|---|---|
| **10-19** | M1 前置 TV 对受限 Office 输入、旧格式/转换、模板和资源限制作合成验证；整体报告为 partial/inconclusive | 证明若干 XLSX 检查可行，不等于 M1/Odoo/Provider 端到端路线通过。没有证据表明当时比较了本地 Core 与 Hosted CI 的真实业务替代路线 |
| **10-20～10-22** | M1 Core、验证器、附件事务、Odoo 路径、Provider 路由与 Chat Adapter 分 CC 实施；多轮测试和 spawn remediation | Core/验证/附件基础形成；M1 完整成功文件链未闭环，原 FR 中的失败保留，MVP 关闭范围与总体 PARTIAL 分开记录 |
| **10-23～11-05** | M2 依冻结设计先实施 Route A：Mapping Session/Card、AI→M1、动态行、私有 Skill 等；其间出现多轮交互没有落实增量修改的真实 UI 失败 | Route A 有真实组件/局部线程证据，但多轮完整业务交付不稳定。不能把之后的局部修复描述成原 HVR 全部成功 |
| **11-06** | 首次正式提出 M2 路线变更评估；文件明确 Route B 尚未验证，不是实施授权。Route B 的 Provider/版本基础工作同期开始 | 路线风险被正式提出，但“提案日”不是“决策日”。文档没有证明 AI 在更早阶段主动提出该路线；主动识别责任仍需结合当时记录审视 |
| **11-06～11-10** | 进行 Route B 最小 TV 和影响评估；11-10 简单 XLSX 两轮真实 Hosted CI 验证后，负责人冻结 ADR 选择 Route B | 正式切换节点是 11-10 ADR，不是 11-06。路线前有 18 个 M2 日历日期；冻结后至末次关闭日还有 1 个后续日历日期（若含决策日，则 11-10～11-11 两个日期）。这是日历区间，不是工时 |
| **11-10～11-11** | CB-07 简化普通 Route B 调用，删除未进入有效主流程的额外 Inspect/Plan 路径；CB-09 明确支持无源文件创建并修复 V2 当前版本解析与新 Thread 工具绑定 | 简单 XLSX 和五条产品样例有真实 UI/下载记录；历史多轮失败没有被这些窄样例覆盖。文件式生产主链成熟，但大批数据 handoff 当时尚未验证 |
| **11-13～11-16** | M3-01/02/03 实施 Retriever、Collector、静默消息及完整数据 handoff | 148/251 订单类合成验证和 Candidate 生命周期有证据；辅助列严格布局误拒绝后经 Oracle 确认为多余空辅助列，调整布局核验而保留遗漏/重复/值错误检查；负责人批准 M3-02 关闭 |
| **11-18～11-22** | M4 针对性 TV、TDD、M4-01～04 实施；逐步区分召回、选模、查询契约、Agent 规划、消息事务、验证器职责 | 多个组件/受控真实 Provider 能力有通过记录；同时保留 7 项 targeted TV FAIL 的整体事实。CC 范围 PASS 不能覆盖原始 20 项 FAIL 或最终 E2E |
| **11-23～11-25** | M4-05 管理员 UI HVR、消息/SSE、输出验证修复；追加出库 HVR-04 和入库 HVR-05；M3-04 另行完成 JSON 文件交付修复与 228/382 两轮任务证据 | HVR-04 暴露零结果后错误扩大业务范围；用户多次纠正项目和日期业务语义。独立 Thread 的 M3-04 `date` 结果不能无记录自动替代 M4-05 HVR。HVR-05 缺行被完整性校验拦下；A/B 未重现但历史根因仍 UNKNOWN |

更细的逐 CC 事件重演及证据链分别见[M1](history_review/Office_Engine_M1_Historical_Review.md)、[M2](history_review/Office_Engine_M2_Historical_Review.md)、[M3](history_review/Office_Engine_M3_Historical_Review.md)、[M4](history_review/Office_Engine_M4_Historical_Review.md)。

### 4.1 M4 各 CC 结果边界

| CC | 已取得的证据 | 结论边界 |
|---|---|---|
| **M4-01 业务对象发现** | 完整 Registry 757 个模型；最终盲测 Top-5 召回 40/40；两次遍历均完整且分页次序稳定；Agent describe 选模、指定歧义及负向样例有分别记录 | CC 范围通过；不代表任意业务表达或全行业都能正确选模。此前低召回、分页不稳定的失败仍保留在 ATR |
| **M4-02 意图理解与规划** | 真实 Provider、普通用户合成 ORM 数据和独立 Oracle 覆盖组合条件、关系查询及当前用户后续指令；修正静默忽略查询参数/不可搜索字段 Domain 和规划中使用错误关系值、错误后删条件等问题 | CC 场景通过；不等同 HVR-04 后续目标/日期语义场景通过 |
| **M4-03 消息与失败恢复** | 非流式路径、受控工具错误、消息和安全停止边界有自动化/真实 Provider 证据；不因工具中间错误隐藏最终失败说明 | CC 按范围关闭；Thread 866 历史答复丢失的具体边界仍 UNKNOWN，流式 generator 续接不在已验证通过范围 |
| **M4-04 Excel 结果验证** | 负责人确认报告中的强制项 8/8 PASS；同时报告 M3 定向回归 75/75、M2 定向 28/28。明细身份/值/关系、聚合 Oracle、必要的隔离公式重算及 `VERIFIED` / `MISMATCH` / `INSUFFICIENT_EVIDENCE` 回执有验证 | 仅限冻结 CC 的组件范围；未证明任意公式、任意业务计算或完整真实 UI 导出 |
| **M4-05 最终集成 HVR** | HVR-01/03 与修复后的 HVR-02 有 Administrator UI、Oracle、版本/下载证据；HVR-02 系统回执仍 `PARTIALLY_VERIFIED`。HVR-04 业务范围失败；HVR-05 未完成 | 未关闭。Administrator 路径不能外推为普通业务用户的权限矩阵通过；见第 6.2 节分开记录 HVR 线程 |

M4 原始前置 TV 的 20/20 FAIL 保持为历史结果。后续针对性 TV 结案数据为 10 PASS、7 FAIL、0 BLOCKED；解除测试设施 BLOCKED 后得到后续复测结果，并没有把原始失败改写成通过。状态和细分证据见[M4 历史复盘](history_review/Office_Engine_M4_Historical_Review.md)。

## 5. M2 本地生产路线转向 Hosted CI 的复盘

### 5.1 决策发生节点

- M2 从 10-23 起按 Route A 开发本地 Mapping/Office Core 生产方案。
- 11-06 首次建立 Route B 架构变更评估；当时文档明确新路线未被验证、未获实施批准。
- 11-06～11-09 为提案、影响评估及 TV 准备，不应算作正式切换后的开发。
- 11-10 完成简单 XLSX 的两轮真实 Provider/Hosted CI TV，负责人冻结 ADR，**此日是正式路线选择节点**。
- 11-11 完成 Route B 集成收尾工作及 CB-07/09 负责人关闭记录。

从 10-23 至 11-09（含首尾）为 18 个日历日期；11-10 决策后到 11-11 关闭日为 1 个后续日历日期，若把决策日纳入后续区间则为 2 个日历日期。不能把这些数字说成开发工时或连续工作日。

### 5.2 效率与路线选择评价

Route B 不是没有验证依据：简单 XLSX 创建/两轮修改和后续真实 UI 下载证明其可用于开放式 Office 编辑。但最初 TV 的数据集很小，没有证明结构化 Odoo 导出的大规模逐行交付是最简单、最可靠的路线；该关键数据交接假设到 M3 才通过 `input_text` 与 `dataset.json` 对比识别。项目后续证明 Hosted CI 文件式交接在 228 条样本上可行，但没有开展确定性本地投影 Writer 与 Hosted CI 写入之间的等规模对照。

Route A 的工作不应简单计为浪费：Odoo 附件、权限、版本、SHA、Candidate、确认等资产被 Route B/M3/M4 持续使用；`office_core`/Mapping 部分路径保留兼容或特定用途。但 Mapping Card、动态 Mapping 和私有 Skill 离开 Route B 通用内容生成主路径后，后续持续使用证据不足，故状态是“退出主流程/后续使用 UNKNOWN”，不是“已废弃”，也不能只以代码仍存在称其持续复用。

按 P09 的技术路线持续审查要求，现有证据足以提出路线适用范围问题，但不足以授权或替负责人作出路线替换决定。本报告不启动新路线实验，也不建议以此报告自动重构。

## 6. 关键业务验收与失败边界

### 6.1 M3 JSON handoff 独立 TV

2026-11-25 使用同一 228 条订单 JSON 和空白 XLSX 比较两种交付路径：A 将完整 JSON 放入 `input_text`，CI 生成仅有表头、0 条数据行；B 将 `dataset.json` 与空白 XLSX 通过 `container.file_ids` 挂入 CI，得到 228 条正确数据行。A 记录 17,467 tokens、约 36.701 秒（含 Adapter 清理）；B 记录 5,390 tokens，Provider/Responses 25.681 秒，端到下载约 29.922 秒（不同计时边界，不宜当作严格耗时 A/B）。实际请求、CI 代码、输出、XLSX 和独立字段核对存于[TV 报告](../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)。这证明所测文件交接路径可行，不解释另一个 Version 938 历史候选为何为 0 行，也不证明任意规模和任务都可成功。

### 6.2 HVR 编号和状态不可跨 CC 合并

| 记录 | 实际证据 | 当前口径 |
|---|---|---|
| **CC-M3-04 / HVR-04、05 / Thread 3031** | 经用户澄清使用 Order Date（`date`），228 单、每单一行；第二轮仍 228 行并正确关联 382 条明细。两轮有候选、用户 Accept/Finalize、下载 SHA 和独立 Oracle | 业务 HVR 证据 PASS（限已澄清业务口径）；CC-M3-04 因 `source_field=null`/`semantic_transform` 公开 Schema 偏离仍待负责人评审，不是 CLOSED |
| **CC-M4-05 / HVR-04 / Thread 2730** | 首轮用户明确项目和日期约束后，Agent 等值查询 0 条，随后扩大到名称包含，生成合成项目 7 行；未完成正确两轮交付 | **FAIL**。用户项目链接、订单记录、匹配与日期纠偏不抹除失败。错误 Candidate 未 Accept |
| **CC-M4-05 / HVR-04 / Thread 2807** | 完成两轮 UI、Candidate、Accept、Finalize 和下载，但 7 行全属测试子项目；按原 Outbound Date 条件主项目 Oracle 为 0 行 | 生命周期证据保留，**业务结果 FAIL**；曾经按子串夹具得到的 PASS 已由 IHR-021 更正 |
| **CC-M4-05 / 修订 HVR-04 / Thread 3287** | Agent 开始澄清日期业务含义，但之后问及技术字段/事件选择并停留在未完成状态；无候选、Oracle、Accept/Finalize 或下载 | **NOT VERIFIED / INCOMPLETE**。不能覆盖旧 FAIL。Thread 3287 状态以专项审计核对的记录为准 |
| **CC-M4-05 / HVR-05 / Thread 3288、Version 1113** | Collector 225 条源记录，Candidate 205 个唯一身份，缺 20、无额外/重复；门禁拒绝交付。独立 CI A/B 两条指令路径均输出 225 行及正确字段；原 1113 CI 执行代码未保存 | 原始缺行失败保留，版本内部原因 **UNKNOWN**；三轮入库订单真实 UI 验收没有完成，不能以独立 A/B 代替 HVR PASS |

此处“PASS”只对应明确列出的 CC/Thread 和业务口径。统一口径及证据路径另见[设计与效率专项审计 §9](Office_Engine_Design_Efficiency_Audit.md)。

## 7. 代码资产、效率与资源消耗

### 7.1 当前源码和可见 Git 资产

下列统计沿用既有中期报告的 2026-11-25 源码快照口径，未在本次重新统计；当前工作区有未提交变更，应视为开发快照而不是已验收版本。

| 分类 | 既有统计 | 解释 |
|---|---:|---|
| 生产 Python | 76 个文件 / 27,350 行 | 7 个 Office 功能模块目录；行数含注释、空行，不代表项目累计净新增 |
| 自动化测试 Python | 43 个文件 / 22,008 行 | 文件按测试路径/命名识别，行数同为当前快照规模 |
| 模块内非 Python 文件 | 19 个 | XML、CSV、JS/SCSS、manifest 与资源文件 |
| Git 可见 M3（11-12 之后提交组） | 新增 19、修改 6 个 Python；生产净 +2,379 行，测试净 +1,784 行，Markdown 净 +3,209 行 | 不含工作区未提交内容；不能覆盖整个 M3-04 最新变化 |
| Git 可见 M4（截至 11-22） | 新增 5、修改 15 个 Python；生产净 +1,555 行，测试净 +1,572 行，Markdown 净 +3,001 行 | 有边界的提交组统计，不等于 M4 全阶段累计 |
| M1/M2 自项目开始以来净增量 | **UNKNOWN** | 当前可见 Git 根基线晚于 M1/M2，无法可靠分阶段重建 |

各模块职责与统计明细见[上一版中期报告 §5](Office_Engine_Midterm_Report.md)。本报告不把旧快照行数当成当前提交差异或开发效率指标，也不以代码量直接判定过度设计。

### 7.2 时间和资源

| 阶段 | 文档可证自然日期跨度 | 实际人工工时 | Agent 执行时间总计 | 可量化的局部运行数据 |
|---|---:|---|---|---|
| M1 | 10-20～10-22，共 3 个日期；另有 10-19 TV | UNKNOWN | UNKNOWN | 多轮测试运行记录存在，未汇总全阶段耗时 |
| M2 | 10-23～11-11，共 20 个日期 | UNKNOWN | UNKNOWN | Route B 小样本 TV 和 CB 运行记录存在，未形成总账 |
| M3 | 11-13～11-25，共 13 个日期 | UNKNOWN | UNKNOWN | JSON A/B 单次 CI/端到下载时长已记录，但不是阶段执行时间 |
| M4 | 11-18～11-25，共 8 个日期 | UNKNOWN | UNKNOWN | M4-01 有 p50/p95 测量；Provider/CI 单次运行不构成阶段总耗时 |

M3 与 M4 时间重叠，阶段日期不能相加为总项目投入。项目记录从 2026-10-19 的 TV 至 2026-11-25 的 HVR/TV，跨 38 个日历日期（含首尾）；如只按正式 M1 实施记录 10-20 起算，则是 37 个日历日期。两种口径都不是开发工时。未发现连续工时表、完整 Agent 执行时间总账或统一 Provider 账单。

### 7.3 为什么中期仍未完成最终验收

1. 目标层层增加了“结果正确”的要求：从文件 Core，到普通工作簿生成、多轮修改、Odoo 数据完整获取，再到 Agent 自主解释业务范围。组件成功不能替代 Oracle 对业务对象、过滤条件和最终表格的核对。
2. M2 的路线决策在一轮 Route A 交互/组件工作之后才正式冻结。Route A 并非全无复用价值，但部分文件生产专用交互退出 Route B 主流程，产生维护和文档对齐成本。
3. M2 Route B 的初始 TV 只证明简单工作簿，不覆盖大规模 Odoo 数据交接；该交接失败到 M3 才通过独立 JSON 文件 TV 定位。
4. 自动化测试曾遗漏原生 HTTP EventSource 的 GET 契约；真实 UI 发现 `2719bceb` 把 GET 误改 POST，需修复并增加协议级回归。这是具体测试覆盖缺口，不能归咎环境。
5. M4 的 HVR-04 是明确业务范围失败：Agent 在结果为零后擅自扩大范围。数据文件和生命周期正常，不代表任务正确。最终修复路径截至 Thread 3287 尚无闭环结果证据。
6. HVR-05 首次候选缺 20 行，完整性门禁有效地阻止了错误交付，但候选生成内部原因没有被保留；复测 A/B 未重现。调查质量守住了 UNKNOWN，没有以相关性替代根因。
7. HVR 范围后来从基础 HVR-01～03 扩展到出库、入库任务；新增 HVR 需单独状态和证据，不应反过来改写原 CC 冻结验收。

必要建设包括 Odoo 权限/附件、Candidate/版本和用户确认、Registry/ORM Collector、数据 handoff、独立 Oracle 与消息协议回归。返工有明确证据的部分包括 M2 路线重定、M3 GET/POST 回归、M4 规划/范围错误修复及 Hosted CI 数据 handoff 缺陷。具体哪项返工各耗多少时间，以及是否能提前避免，记录不足，不能作量化结论。

## 8. 人工介入类型和设计原则审视

人工介入按性质分开记录，避免把正常业务选择写成 AI 错误，或把 AI 技术失败转嫁给用户：

| 类型 | 项目事实 | 评价边界 |
|---|---|---|
| 正常业务决策 | 用户确认 Route B、fileless create、项目名称范围、出库/订单日期含义及字段业务口径 | 这些决定由负责人作出；Agent 应用业务语言询问，不应索要技术字段答案 |
| 技术路线纠偏 | M2 11-06 提出 Route B 评估、11-10 由负责人冻结；M3 输入文件交付 TV 后负责人授权相应修复 | 路线选择权属于负责人；AI 的主动提出时点和对替代路线评估的充分性见当时文件，部分历史动机仍 UNKNOWN |
| 设计原则纠偏 | 用户逐步明确不加未经授权的企业治理需求、保留用户业务决定权、修正 Hosted CI Python 的 P07 含义，并加入 P09 | 后续宪法不能倒推成早期阶段已知的约束；按版本和时间追溯 |
| AI 规划/实现错误纠偏 | HVR-04 项目范围被扩大、日期语义混淆；用户给出项目页/订单记录并纠正名称匹配与日期范围；多个阶段也由负责人纠正不准确的状态/接口结论 | 这是系统未自主完成任务所产生的额外人工介入，不属于普通用户应承担的技术规划工作 |
| 工具/环境执行纠偏 | 浏览器接管入口反复失败、Session/CSRF、8091 服务和 Provider 连接检查 | 部分有客观运行证据，部分历史根因 UNKNOWN；对本地环境可自行处理的问题重复要求负责人代做属于 Agent 执行效率问题 |

项目设计宪法 v1.1 的 P01–P09 与专项审计逐条审查结论可见[《设计与效率专项审计》§8](Office_Engine_Design_Efficiency_Audit.md)。综合看：M2/M3 文件与安全生命周期及用户确认符合许多边界；HVR-04 历史行为违反用户明确范围优先；最终消息和 SSE 历史缺陷暴露跨层测试不足；P07/P08 下“已确定数据集的确定性投影应如何写文件”仍缺同等代表性 A/B，不能仅凭 Hosted CI 对一般文件编辑有效即认为路线问题已关闭。当前证据不足以用本报告要求重构。

| 宪法原则 | 本报告采用的阶段性判断 | 依据/边界 |
|---|---|---|
| P01 完成用户任务优先 | 组件成果明显，整体业务目标仍未完成 | M4-05 HVR-04/05，见第 6 节 |
| P02 当前明确指令优先 | 有历史违反证据，修复后尚无完整 HVR 证明 | HVR-04 零结果后扩大范围；Thread 3287 未到最终结果 |
| P03 用户拥有最终业务决策权 | M2/M3 Candidate 与 Accept 保留用户选择；错误/技术化解释曾削弱知情决策 | 对用户输出曾泄露字段技术名；见专项审计 §6 |
| P04 风险防控适度 | 多数文件/权限检查有技术依据；部分早期验证契约曾误拦截；尚无完整成本-风险逐项账 | M2 CB-07 和 M4-04 记录；不能仅因存在即认定所有门禁合理 |
| P05 不擅自新增业务硬门禁 | HVR-04 擅自扩大数据范围是反例；安全与客观完整性门禁另行判断 | 区分用户可承担风险与不可伪报数据完整性 |
| P06 技术过程对业务用户静默透明 | 有 Silent Retrieval 资产，但历史 UI/消息边界有缺陷 | 字段名暴露、Thread 866 和 GET/POST 回归 |
| P07 确定性任务用确定性程序 | CI 内 Python 属确定性执行；但确定数据集后的行投影路线比较仍缺 | 不把 Hosted CI 等同“LLM 搬运”，也不据此提出本地 Writer 实施 |
| P08 最简单且经真实 TV 验证 | M2/M3 的多条主链有真实 TV；初始路线 TV 未覆盖大规模 Odoo 投影 | 228 条 JSON 文件交接 TV 证明后续一条路径，不证明另一条最简单 |
| P09 持续审查技术路线 | 已加入宪法；应以核心业务结果与代表性 TV 继续评价，不自动否定或冻结现有路线 | Version 1113 根因 UNKNOWN 已按负责人决定保留，不因一次失败擅自改变架构 |

## 9. 复用资产与主流程退出项

| 组件 | 证据支持的状态 | 后续可复用范围 / 限制 |
|---|---|---|
| Odoo ORM、Registry、ACL/Record Rules、附件、事务、Discuss | M1～M4 实际复用 | 复用不绕过当前用户权限；框架原生 GET/事务通知契约仍需协议级测试 |
| Odoo-LLM Thread、Provider、Tool Calling | M2～M4 实际复用 | 需区分 Thread 工具绑定、请求构造和 Provider 接收证据 |
| `office_core` / Mapping Card / Mapping Skill | M1/M2 曾作为实际实现路线；Route B 后不再是通用 Office 内容生产主流程 | 可作为受控 Mapping/兼容路径；M3/M4 持续使用程度 UNKNOWN，不能因代码仍在称活跃 |
| `office_verify` / Candidate 验证基础 | 实际持续扩展 | 支持可证明的文件/数据/版本检查；不能单独判断业务范围或任意公式语义 |
| M2 Candidate/Current/Accept/Reject/Finalize/版本/SHA | M2 建立，M3/M4 多次真实复用 | 状态机语义以冻结 M2 契约为准；最终 Accept 保留用户决策权 |
| Responses Adapter + Hosted Code Interpreter | Route B 后成为主文件处理路径 | CI 中 Python 读写是确定性执行；能力范围仍需按代表性规模与实际 HVR 限定 |
| `odoo_record_retriever` / M3 Collector | M3 起实际使用并被 M4 复用 | 用 ORM 当前用户权限；Agent 的查询范围正确性还须独立业务 Oracle |
| JSON 文件 handoff | 228 行 A/B 和 M3-04 真实业务路径有证据 | 文件挂载胜过所测 `input_text` 整体搬运；HVR-05 Version 1113 的缺行仍 UNKNOWN |
| Silent Retrieval 与原生消息链 | M3 起实际使用 | 中间技术过程与最终失败答复要分开；HVR 发现的 GET/POST 回归已补协议测试，但历史 Thread 866 根因仍 UNKNOWN |
| LibreOffice 隔离重算 | M4 公式核验辅助路径 | 可选验证工具，不是普通 Office 任务必需依赖或文件生产器 |

更细的跨阶段执行记录及证据见[组件使用追踪](history_review/Office_Engine_Component_Usage_Trace.md)。

## 10. 当前状态与建议

### 10.1 实际完成度

- M1：底座已交付，但 M1 总体历史验收为 PARTIAL。
- M2：Route B 普通 XLSX 与版本生命周期有真实样例；部分历史多轮验收失败和有限验证范围仍须保留。
- M3：CC-M3-01～03 关闭；CC-M3-04 数据文件交接实际验证通过，但报告待负责人裁定公开 Schema 偏离。
- M4：CC-M4-01～04 局部目标关闭；M4-05 仍未关闭。失败的 HVR-04 和未完成 HVR-05 直接阻止把最终自然语言业务能力写成已验收。
- **STD-03 最终用户标准：未证实/未验收通过。** 至少存在 HVR-04 真实业务范围失败和 HVR-05 未完成；不能从 HVR-01～03、M3-04 或组件回归外推。

### 10.2 建议的最小后续动作

1. 负责人先确认 CC-M3-04 的公开 Schema 偏离处理结论，并明确 M3-04 Thread 3031 的 HVR 能否作为已改变业务口径后的 M4-05 HVR-04 补充证据；不得自动跨 CC 改状态。
2. 依据当前最新 M4-05 轨迹完成修复后的 HVR-04：普通业务语言澄清歧义，保持项目/日期范围，不向用户泄露或要求技术字段；跑完真实数据 Oracle、两轮编辑、Candidate/Accept/Finalize、下载与 SHA。Thread 3287 只证明未完成的修复尝试，不计 PASS。
3. 是否恢复 HVR-05 由负责人决定；恢复时从 v1 开始完成三轮真实 UI、同一 Thread、Oracle、确认、下载和 SHA。Version 1113 的 UNKNOWN 继续保留。
4. HVR 发现的跨层缺陷补充协议/组件自动化回归；中间 CC 不重复已经 PASS 的 M2/M3 全回归。
5. 阶段历史复盘按物理覆盖清单继续核读原始文本/源文件；最终专项审计及正式中期结论应在四份阶段稿经负责人审阅后再定稿。

以上是证据导向的后续建议，不构成新的 CC、路线实验、产品改造或验收授权。

## 11. 主要证据索引

### 阶段历史与覆盖

- [M1 历史复盘初稿](history_review/Office_Engine_M1_Historical_Review.md)
- [M2 历史复盘初稿](history_review/Office_Engine_M2_Historical_Review.md)
- [M3 历史复盘初稿](history_review/Office_Engine_M3_Historical_Review.md)
- [M4 历史复盘初稿](history_review/Office_Engine_M4_Historical_Review.md)
- [组件实际使用追踪](history_review/Office_Engine_Component_Usage_Trace.md)
- [物理文档盘点及阅读覆盖](history_review/Office_Engine_Historical_Review_Coverage.md)
- [物理文档 Inventory](history_review/Office_Engine_Physical_Document_Inventory.csv)
- [文档事件索引](history_review/Office_Engine_Document_Event_Index.csv)

### 路线、设计与专项审计

- [M2 Route B 架构影响评估 v0.1](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.1.md) / [v0.2](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.2.md)
- [M2 Route B ADR](../design/ADR-OFFICE-20261110-001_v1.0.md)
- [M2 Route B TV](../verification/TV_LLM_Native_Excel_Production.md)
- [M3 Hosted CI JSON 文件交接 TV](../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)
- [M3 TDD v0.4](../design/TDD_office_engine_m3_v0.4.md) / [M3 Plan v0.3](IMPLEMENTATION_PLAN_office_engine_m3_v0.3.md)
- [M4 TDD v0.2](../design/TDD_office_engine_m4_v0.2.md) / [M4 Plan v0.1](IMPLEMENTATION_PLAN_office_engine_m4_v0.1.md)
- [设计宪法 v1.1](../skill/Office_Engine_Design_Constitution_v1.1.md)
- [设计质量与开发效率专项审计](Office_Engine_Design_Efficiency_Audit.md)

### 最终验收

- [CC-M3-04 FR](FR-CC-M3-04.md)、[ATR](ATR-CC-M3-04.md)、[Thread 3031 HVR/Oracle](evidence/CC-M3-04/HVR-04-05_20261125.md)
- [CC-M4-05 FR](FR-CC-M4-05.md)、[IHR](IHR-CC-M4-05.md)、[ATR](ATR-CC-M4-05.md)、[HVR](HVR-CC-M4-05.md)
- [CC-M4-05 HVR-04/05 追加范围](CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)
- [Version 1113 RCA 与 A/B TV 目录](evidence/CC-M4-05/HVR04_05/rca_version_1113/)

---

**综合结论：** M1～M4 已积累可复用的 Odoo 文件生命周期、记录查询、数据交接和任务验证资产；M2 路线切换与 M4 范围失败说明，技术链跑通仍不足以证明用户业务任务完成。当前最重要的未完成项不是再证明 Excel 可生成，而是让 Agent 严格保留用户明确的业务范围，在必要时用业务语言澄清，并以独立 Oracle 证明最终数据正确。阶段复盘覆盖尚未完成，CC-M4-05 和 CC-M3-04 也仍有明确的负责人评审事项；本报告保持 Draft，不作阶段关闭或项目最终验收裁决。
