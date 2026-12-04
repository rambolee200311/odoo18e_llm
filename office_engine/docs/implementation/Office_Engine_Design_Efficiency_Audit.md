# Office Engine M1–M4 设计质量与开发效率专项审计

| 项目 | 内容 |
|---|---|
| 审计日期 | 2026-11-25 |
| 审计范围 | M1–M4 设计与实现证据；重点复核 M2 本地 Excel 生产转向 Hosted Code Interpreter 的决策时点 |
| 审计基线 | 用户提供的 Office Engine Design Constitution v1.0；现有 SRS、TV、TDD、Plan、CC、IHR、ATR、HVR、FR、源码 |
| 状态 | 专项审计报告；不改变任何历史验收状态、冻结设计或业务规则 |
| 关联中期报告 | [Office Engine M1–M4 中期报告](Office_Engine_Midterm_Report.md) |

## 1. 审计结论

项目已建立可复用的 Odoo 文件安全、数据查询、Office Candidate/版本生命周期及 Hosted Code Interpreter 文件处理能力；M2/M3 的主要技术路线均有真实 Provider 或 UI 证据。当前不足不在于“没有任何可用组件”，而在于最终普通业务用户场景仍未稳定满足业务范围和数据完整性要求。

审计发现的重点：

1. **M2 路线切换发生得晚。** 初始 M2 路线是本地 Mapping/Office Core 生产文件。2026-11-06 首次提出 Route B 变更评估；2026-11-10 Route B TV 完成并冻结 ADR；11-11 完成 CB-07/09 范围内收尾。从 M2 首份实施工作记录 10-23 算，到路线正式冻结前共有 18 个日历日期；正式冻结后到 M2 最后记录的关闭日只有 1 个后续日历日期。此为日历跨度，不是工时。
2. **P07 与现行 M2/M3 设计存在需要裁定的冲突。** 对任意 Office 文件的开放式编辑，LLM + Hosted Code Interpreter 有其适用性；但当模型、字段、数据集和输出列已确定时，逐行导出是确定性工作。当前路线仍把数据文件交给 Hosted Code Interpreter 写入 Excel。现有 TV 验证了这条路线能工作，却没有对“同一确定性行投影由程序直接写文件”的最小替代方案作对照。不得据此直接重构；应先由负责人裁定 P07 与既有冻结路线如何衔接。
3. **曾发生明确的用户范围违反。** CC-M4-05 HVR-04 的 Thread 2730/2807 在查询无结果后扩大项目名范围，最终导出的是其他合成项目记录。文件、Candidate、Accept、Finalize、下载可以成功，业务目标仍然失败。最新源码提示已改为自然名称默认 contains 匹配、零结果不得扩大范围；但 2026-11-25 新 Thread 3287 尚停在日期澄清/流式等待，没有完成修复后业务验收。
4. **测试方法有实质改善，也有晚发现问题的代价。** M3 EventSource GET→POST 回归由真实 UI HVR 才发现；M4-05 也在最终 HVR 才发现查询范围错误。说明组件测试充分不等于 HTTP 协议、Provider、UI 和业务 Oracle 均已验证。
5. **编号与状态必须按完整 CC 区分。** CC-M3-04/HVR-04、05 是 Thread 3031 的两轮出库导出，记录为 PASS；CC-M4-05/HVR-04、05 是独立追加场景，前者旧执行 FAIL、修订场景未完成，后者 225→205 缺行后暂停。它们不能互相覆盖。
6. **P01–P08 逐项审查见第 8 节。** 当前较明确的风险是 P02、P06 的历史行为偏差，以及 P07/P08 的设计证据不足；安全、权限和文件完整性硬约束有明确依据，不应与普通业务风险混为一谈。

## 2. 证据边界与方法

本报告对照当前可见工作区中的代码和项目记录。中期报告记录工作区并非干净快照；因此，源码引用表示“检查时工作树状态”，不能自动证明 11-25 某个运行实例加载了完全相同版本。真实运行结论以对应 IHR/ATR/HVR、Provider 请求/响应、Oracle 和下载文件证据为准。

没有开发工时台账、完整 Agent 执行时长总账或统一 Provider 费用账单。本报告只统计文件记录可确定的日历日期，不将日历跨度推算为人工工时或实际投入。

权威材料：

- [项目设计宪法 v1.0](../skill/Office_Engine_Design_Constitution_v1.0.md)
- [Office AI Agent 决策边界](../AGENTS.md)
- [Office Engine 项目认知及 STD-01～03](../context/cognition/OFFICE_ENGINE_PROJECT_COGNITION.md)
- [Odoo Engineering Guidelines](../context/cognition/Odoo_Engineering_Guidelines.md)

## 3. 技术路线与 TV 充分性

| 路线/能力 | 已有 TV 与执行证据 | 充分范围 | 仍未证明 |
|---|---|---|---|
| M1 本地 Office Core / Mapping | M1 TV、FR 与 M1 最终交付报告；支持格式、结构读写、验证和失败限制均有记录 | 对明确 Mapping 计划下的受控 XLSX 操作及 M1 职责边界有证据 | 不证明任意 Excel 文件或自然语言报表均受支持；M1 总交付仍为 PARTIAL |
| M2 Route B：LLM + Hosted Code Interpreter | 11-10 [TV_LLM_Native_Excel_Production](../verification/TV_LLM_Native_Excel_Production.md) 比较 Route A/B/C；Route B 两轮真实 XLSX 输入/输出及回读通过。后续 [CB-07](FR-M2-CB-07.md)、[CB-09](FR-M2-CB-09.md) 有真实 UI、版本与下载证据 | 已证明 GPT-5.6 Luna 可创建/修改普通工作簿，并可纳入 Candidate/确认/下载链路 | 首轮 TV 只有 3 条联系人记录，不能证明大批数据投影、任意复杂工作簿特性；确定性数据导出与本地写文件没有做公平对照 |
| M3 Registry / Retriever | M3 Registry Discovery TV、CC-M3-01 真实 Provider Schema/Tool 调用、全量 Registry 盲测；M3-04 JSON 文件 handoff TV 用 228 条订单/真实 Provider 作 A/B | Registry 规模、发现/排序、查询分页及 JSON 文件挂载交接都有较强组件/数据规模证据 | M3-04 新增的 computed column Schema 语义没有在冻结契约内；虽然两轮业务 HVR 通过，公开 Schema 偏离仍待负责人裁定 |
| M4 Agent 发现与规划 | [Discovery Spike](../verification/M4_TV/SPK-M4-DISCOVERY-01_Report.md)、CC-M4-01/02 盲测及隐藏 Oracle；完整 Registry 与查询执行记录 | 在给定盲测集内，候选召回、describe 选模、条件规划等具备可复核证据 | 盲测集结果不等于所有行业、语言或业务语义均可靠；错误范围的 HVR-04 仍是直接反例 |
| M4 消息/恢复与结果验证 | [消息 Spike](../verification/M4_TV/SPK-M4-MESSAGE-01_Report.md)、[聚合 Spike](../verification/M4_TV/SPK-M4-AGGREGATION-01_Report.md)、CC-M4-03/04 ATR | 有确定性故障注入、消息状态边界、输出校验结果语义和定向回归证据 | Thread 866 历史丢失根因仍 UNKNOWN；M4-04 的真实 Provider 测试是 Agent 理解回执，不等于所有公式/聚合都已通过真实文件 E2E |
| 最终真实业务链 | CC-M4-05 HVR-01～03 有 Administrator 场景记录；HVR-02 修复后 148 主记录、296 明细和 12 组 Oracle 通过 | 证明部分任务可以完成真实 UI→Provider→Retriever→Excel→Accept/Finalize/下载 | HVR-04 业务范围失败；HVR-05 未完成；因此 STD-03 尚未达成 |

**路线判断：** Route B 的技术可行性已被真实文件和 UI 证据证明，作为通用 Office 编辑路线有依据。其证据尚不足以说明它是结构化记录导出的最简单路线。按 P07，应区分“自然语言决定查询计划”与“已确定计划后的确定性数据投影”；后者值得比较最小代码写入和 Hosted CI 两条路径。该问题需要设计裁定，不是本审计授权实施本地 Writer。

## 4. M2 路线切换时间线：本地生产 → LLM/Hosted CI

### 4.1 决策节点

- **2026-10-23：M2 最早可核实的实施工作窗口开始。** CC-M2-005 的起草记录为 10-23；中期报告把 M2 阶段窗口记为 10-23～11-11。
- **2026-11-06：首次正式提出路线变更评估。** [M2 Architecture Change Impact Assessment v0.1](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.1.md) 明确当时冻结方案是本地 Mapping/Canonical Operations，Route B 尚未验证、不得切换或实施。
- **2026-11-06：v0.2 评审基线冻结。** [v0.2](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.2.md) 仍写明路线能力未验证，不等于实施授权。
- **2026-11-10：正式技术路线决策。** [Route B TV](../verification/TV_LLM_Native_Excel_Production.md) 得到简单 XLSX 两轮真实生成/修改证据；[ADR-OFFICE-20261110-001](../design/ADR-OFFICE-20261110-001_v1.0.md) 当日冻结 Route B。正式节点是 ADR 冻结，不是 11-06 的提案。
- **2026-11-11：M2 末段集成验收收尾。** CC-M2-CB-07 和 CB-09 的负责人关闭记录在 11-11；范围限于普通 XLSX 及已有生命周期，不声称复杂 Office 全功能完成。

### 4.2 日历日核算

| 区间 | 日历日期数（首尾计入） | 含义 |
|---|---:|---|
| 10-23～11-05 | 14 | 首个 M2 工作记录日至正式提出 Route B 变更前；主要处于本地 Mapping 路线工作阶段 |
| 11-06～11-09 | 4 | 路线变更提案、影响评估与验证准备；尚未冻结新路线 |
| 11-10 | 1 | TV 与正式 ADR 冻结日 |
| 11-11 | 1 | 正式冻结后的末段集成/关闭日期 |
| **M2 总窗口 10-23～11-11** | **20** | 20 个日历日期；从起始日期到结束日期的经过时间为 19 天 |

因此，**Route B 正式冻结前有 18 个日历日期，冻结后到 M2 最后记录的关闭日有 1 个后续日历日期**（若把决策日也计入“之后的阶段窗口”，则 11-10～11-11 共 2 个日历日期）。路线变更首次提出至正式冻结覆盖 5 个日期（11-06～11-10）；提案后至 M2 收尾覆盖 6 个日期（11-06～11-11）。

上述数字是文档中的日历窗口，不是 18 天连续工作、不是 18 人日，也不能据此计算路线变更耗时。实际工时与 Agent 执行时长均 UNKNOWN。它能说明的是：**路线决策相对于 M2 阶段偏晚，且实现/HVR 收尾集中在正式冻结后的很短窗口。**

### 4.3 效率影响与是否属于无效投入

**可确认的返工/转向：** 10-23 起已建立 Mapping Session、Owl Mapping Card、AI→M1 及 Proposal/Canonical Operations 相关工作；11-06 的架构评估明确计划转向开放式 Hosted CI 文件编辑。M2-004/005 记录中多个浏览器/全链路验收项为 NOT SATISFIED、PARTIAL 或经负责人带未通过项关闭，说明本地 Mapping 作为唯一通用路线没有按原始端到端目标完整交付。

**不应简单叫作浪费：** M1 Mapping、结构安全、office_core/office_verify 继续作为显式/受控兼容路径存在；版本、附件、确认、Provider Adapter、Candidate、SHA 和交付服务被 Route B 复用。M2 TDD v2.1 明确把 Mapping 标记为兼容路径，而非通用文件生产前置。已有安全与版本资产不是与 Hosted CI 重复实现同一职责。

**效率问题：**

1. 对最终业务目标而言，路线决策晚于一轮 Mapping 产品/交互实现；这造成部分路由、工具及 HVR 产物不再是 Route B 主流程，增加维护和文档对齐负担。
2. 路线 TV 在 11-10 只覆盖简单联系人工作簿和 3 条记录。它足以证明 Hosted CI 能生成/修改 XLSX，不足以证明大规模记录导出最优；大数据交接验证后来在 M3 才完成。
3. 11-10 到 11-11 的正式路线冻结和收尾窗口很短。不能据此说实现只用了 1 天；源码和 Provider Adapter 可能已有前置工作，现有证据没有连续工时记录。
4. M2 有多个 CC/CB 版本及多次重基线。它增加追溯和评审成本，但记录中也保留了失败、豁免和兼容边界。工作项数量或 LOC 本身不能证明产品过度设计。
5. [M2 Architecture & Code Review](M2_ARCHITECTURE_AND_CODE_REVIEW.md) 记录了 M2 重载上游响应处理方法、复制部分原生处理逻辑的升级风险；这是比“文件多/代码多”更具体的复杂度证据。应当优先评估是否有稳定下游扩展点，但本审计不改代码。

## 5. 风险控制、硬门禁和用户决策权

| 机制 | 审计判断 | 依据与处置 |
|---|---|---|
| ACL、Record Rules、公司隔离、当前用户 ORM | 必要硬约束，符合 P04/P05 | [Agent 决策边界](../AGENTS.md) §四明确不得绕过；M3/M4 TDD 保持当前用户 ORM，不使用 sudo |
| 文件路径/MIME/资源限制、SHA/字节和附件身份、版本并发 | 有客观安全/技术依据 | 文件损坏、权限失败、SHA/版本绑定不一致不是普通业务取舍；允许明确报错并停止危险交付 |
| 源记录缺失/重复时不得宣称“完整导出” | 作为“不得错误宣称完整”的门禁有依据 | 它限制的是完整结果声明；若任务可安全重定义为部分结果，系统应清楚解释事实并允许用户决定后续业务范围，不应把内部实现偏好包装成用户不可选的业务禁令 |
| PARTIALLY_VERIFIED 工作簿接受 | 有反证证明不会自动变成硬阻断 | M2-CB-09 HVR 允许用户接受并 Finalize，同时保留 PARTIALLY_VERIFIED 等级；用户接受不伪造验证事实，验证器也未取代业务决定 |
| Expected Effect / Candidate 校验 | 有必要性，但曾有过度阻断 | M2-CB-07 初次真实 UI 请求因 Expected Effect 结构不能规范化而没有 Candidate；后续修复后普通 XLSX HVR 通过。这个案例说明内部接口表达不足会阻断合法任务，必须把“无法表达”与“业务风险不准用户承担”区分 |
| M4 HVR-04 的范围改变 | 明确违反 P02/P05 的历史行为 | Thread 2730/2807 的原验收范围无记录时，Agent 从项目等值查询 0 条扩大到 contains，导出 project ID 29 的 7 条合成记录。Retriever 按传入 Domain 正常返回；失误在 Agent 自主改变业务范围，不是 Retriever 或文件校验器 |
| 用户最终 Accept/Reject | 设计上保留用户业务权 | M2/M3 生命周期将 Candidate 交给用户，用户可拒绝、接受或要求修订；安全/权限、损坏、结构完整性等硬约束仍不可由接受绕过。两者应持续区分 |

**审计判断：** 未发现足够证据证明当前普遍策略把所有普通业务风险都变成不可绕过门禁；相反，部分验证等级允许用户在知情后接受。但 HVR-04 已直接证明 Agent 曾擅自扩大业务范围。对每项硬门禁仍应按 P04/P05 逐项追溯来源、风险、替代方案和批准记录，不因“已实现”而自动合理化。

## 6. 用户指令、通用工具和交互边界

### 6.1 指令优先级与业务决策权

项目认知和 office/docs/AGENTS.md 已把意图理解交给 Agent、授权查询交给 Retriever、文件/版本/安全交给 Odoo，并保留用户确认。M4 当前工作树中的 llm_thread.py 已明确要求普通业务名称默认 ilike、精确匹配用 =ilike、多实体歧义用业务语言澄清、零结果不得擅自扩大范围（约 282–320 行）。

但这属于代码/提示约束证据，不是修复后完整 HVR 证据。11-25 Thread 3287 已正确提出日期业务澄清，但之后再次把字段技术名/技术事件选择摆给用户，并停在 AI thinking/发送控件不可用的状态；新范围未完成查询或文件验收。因此“提示已修”不能计作 HVR 已通过。

### 6.2 通用工具的业务中立性和职责边界

已确认架构大体业务中立：

- Agent 负责识别模型、字段、关系与输出计划。
- Retriever/Collector 执行通用 ORM 查询、分页、关系收集和数据完整性检查。
- Office/Hosted CI 生成或编辑工作簿。
- Odoo 负责 ACL、文件和版本身份、候选状态、确认及交付。

依据为项目认知 §3、M3/M4 TDD 和通用 Tool Schema。未发现 CC-M4-01/02 在产品实现中写入 Hoymiles 或 WMS 模型专用规则的证据。测试夹具包含特定业务样例，不等于产品硬编码。

重要例外不是工具“模型专用”，而是 Agent 可能给通用工具传入了业务范围错误的 Domain；通用 Retriever 按契约执行错误计划也会产生结构上完整的文件。故“通用工具 + 完整性校验”不能替代业务计划的正确性。

### 6.3 内部技术过程与业务交互

设计上已明确成功内部 Retriever 调用可以静默、审计留存；业务用户应看到必要进度、业务澄清、结果和无法自行解决的失败，不应承担模型名、字段名、Domain、Tool Call 等技术排查。

实际偏差包括：

- CC-M3-03 覆盖 Discuss EventSource 时把原生 GET 路由限制为 POST，自动化内部测试未发现，真实 UI HVR 才发现用户无法发送；后续修复并补协议级回归。
- M4 Thread 2730 的最终解释向业务用户展示技术字段名。
- M4-03 的 Thread 866 最终消息丢失问题经过故障注入修复，但 Thread 866 的历史具体丢失边界保留 UNKNOWN。
- 11-25 Thread 3287 的最后状态是 Provider/UI 流未结束和 Send 不可用；当前记录不足以判定根因属于 Provider、服务端还是浏览器会话。

这些属于技术失效或用户体验边界，不是正常业务澄清。

## 7. 人工介入记录分类

| 介入类型 | 例子及依据 | 审计分类 |
|---|---|---|
| 日期业务含义选择 | “2026 年 9 月”可能对应订单日期或实际出库/操作日期；M4 HVR 规定会改变结果集时应询问 | 正常业务决策。用户选择日期语义是其权利 |
| 项目实体范围确认 | 主项目、相关子项目/名称包含范围会改变查询集合；CC-M4-05 范围追加允许按普通业务语言询问 | 正常业务决策；问句不应要求用户提供模型或关系路径 |
| Candidate Accept/Reject | 用户审阅工作簿风险并按既有流程作决定 | 正常业务决策；不等于验证器可把 INSUFFICIENT_EVIDENCE 伪记为通过 |
| 用户指出项目页面/订单记录、询问大小写/等值搜索 | HVR-04 中 Agent 曾未正确找到主项目并错误放宽结果范围 | AI 选模/检索规划错误后的人工纠偏，不应转嫁给普通用户 |
| 用户给出 date 等技术字段或 ORM Domain 来更正查询 | 该信息改变了当前验收采用的日期口径，也暴露 Agent 未能从业务语言自行识别字段 | 业务选择本身可由用户决定；必须给技术字段/Domain 则属于 Agent/系统能力不足导致的额外技术介入 |
| 要求多次接管浏览器、重新登录或处理 Session/CSRF | IHR-CC-M4-05 保存了 Browser runtime 未定义、Session 过期及重新接管记录；后续项目 AGENTS 已授权本地开发环境自行恢复 | 环境问题可有真实阻塞，但重复要求用户代做自主可处理步骤是执行工具发现/Agent 工作流失误；不能归为正常业务审批 |
| 225→205 缺行后要求 RCA/A-B | Thread 3288 的 Candidate 被完整性校验拒绝，真实 HVR 不交付；之后独立 CI A/B 均输出 225 条，历史精确根因 UNKNOWN | 测试故障及原因调查，不是业务决策；用户要求保留 UNKNOWN 是正确的证据边界 |

## 8. 设计宪法 P01–P08 审查矩阵

| 原则 | 结论 | 证据与审计判断 |
|---|---|---|
| **P01 完成用户任务是首要目标** | **部分符合；整体目标未达成** | M2 CB-07/09、M3-04 有真实任务通过；M4-05 HVR-04 旧范围实际交付错误项目记录，HVR-05 尚未完成。技术链成功不能替代业务完成 |
| **P02 用户明确指令优先** | **历史违反；修复待真实复测** | M4 HVR-04 记录 Agent 在零结果后扩大查询范围，违反用户范围约束。当前工作树 prompt 已要求保持范围、自然名称 contains 和零结果不扩域，但 Thread 3287 未到结果阶段 |
| **P03 用户拥有最终业务决策权** | **设计大体符合；实际信息质量曾不足** | Candidate/Accept/Reject 保留用户决定，PARTIALLY_VERIFIED 可被接受而不改变事实；但用户收到错误范围输出或技术字段错误信息时，无法作出充分知情的业务决定 |
| **P04 风险防控必要、适度、可论证** | **部分符合** | ACL/Record Rules、文件损坏、SHA、版本、源身份缺失等有客观依据；Expected Effect 早期表达/校验失配曾阻断合法普通任务并后续修复。当前没有逐项成本/风险矩阵，不能断言所有门禁均满足必要性审查 |
| **P05 不得未经授权新增业务限制/硬门禁** | **范围变更行为有违反；系统门禁总体未见普遍越权证据** | HVR-04 查询无结果后把用户指定主项目改为名称子串集合属于未经授权扩大范围。反之，缺权限/文件损坏/明知数据不完整而拒绝声称完整，属于安全或客观完整性边界；用户 Accept 也未被普遍禁止 |
| **P06 内部技术过程默认对用户静默透明** | **部分符合；有明确历史偏差** | Silent Retrieval 设计、最终回复与失败可见边界及工程审计记录存在；Thread 2730 泄露字段技术名、Thread866 最终消息丢失问题与 M3 GET/POST 回归表明仍有实际缺陷。后两类修复不等于所有当前 UI 消息链已验收 |
| **P07 确定性任务优先由确定性程序完成** | **与当前冻结路线存在重大待裁定冲突** | Collector/ORM/分页是确定性程序；但确定了源记录与列后仍把完整 JSON 交给 Hosted CI 逐行写表。M2 Route B 和 M3/M4 TDD 明确不建本地 Excel Writer；未找到“本地确定性导出 vs Hosted CI”代表规模 A/B TV。任意 Excel 编辑适用性不能自动证明纯行投影也应走同一路线 |
| **P08 简单且经过最小 TV 的路径优先** | **部分符合** | M2 Route B 做过真实 TV，M3 JSON handoff 做过 228 行真实 Provider A/B，M4 有 Registry/消息/聚合 Spike；但 M2 Route B 初次 TV 是 3 条联系人的简单文件，未比较 P07 指向的确定性导出替代路径。应裁定这一核心假设，不要直接因而全面重构 |

## 9. HVR-04、HVR-05 与 CC-M3-04 的统一验收口径

| 记录 | 最新可核实状态 | 统一判定 |
|---|---|---|
| **CC-M3-04 / HVR-04 + HVR-05 / Thread 3031** | 2026-11-25 报告记载 228 张订单、每单一行、五列 Oracle 一致；同 Thread 第二轮保持 228 行和原五列，新增 382 条明细正确拼接；两轮均有 Candidate、UI Accept、Finalize、浏览器下载、SHA 和 Oracle。该测试按用户先前业务澄清使用 date / Order Date；报告明确不代表 Agent 自主消除全部歧义 | **HVR 证据 PASS（限定已澄清的业务口径）；CC-M3-04 仍 SUBMITTED FOR OWNER REVIEW，不是 CLOSED。**原因：source_field=null / semantic_transform 是对公开 office Schema 的兼容扩展，和冻结 CC 不修改公开 Schema 的字面条款不一致；需负责人决定是否接受偏离 |
| **CC-M4-05 / HVR-04 / Thread 2730、2807** | Thread 2730 首次失败；Thread 2807 完成 UI、Candidate、Accept、Finalize、下载，但查询的 7 行来自合成 project ID 29。原冻结验收口径下，主项目/Outbound Date 结果为 0，却交付 7 行；此前按宽泛子串夹具得出的 PASS 已撤回 | **历史业务 FAIL 保留。** UI 和版本生命周期成功不能抵消数据集错误 |
| **CC-M4-05 / 修订 HVR-04 / Thread 3287** | 11-25 新 Thread 的截图显示工具选择 GPT-5.6 Luna、2 tools；Agent 提出日期业务澄清，用户回答实际出库日期与主项目范围；随后 Agent 又询问两个技术字段对应事件，页面停在 AI thinking/发送控件不可用；没有 Candidate、Oracle、Accept/Finalize 或下载 | **NOT VERIFIED / INCOMPLETE。** 新标准需允许业务澄清，但没有完成真实业务任务；不能把澄清本身当成 HVR PASS，也不能覆盖旧 FAIL |
| **CC-M4-05 / HVR-05 / Thread 3288** | 首轮 JSON 有 225 条源记录，Candidate 1113 只有 205 行，完整性门禁拒绝交付。真实 Hosted CI A/B 用同一 dataset、空白 XLSX 和同一模型/参数，两组均写出 225 行且逐身份/字段一致；版本 1113 内部执行原因 UNKNOWN。两轮后续修改未执行 | **HVR-05 暂停/未完成；A/B 仅是 CI 独立技术复测，不构成 HVR PASS。**不得改成“版本 1113 根因已确认”，也不得用 A/B 结果覆盖 225→205 历史失败 |

### 9.1 编号统一建议

后续项目记录必须使用完整前缀和 Thread 标识：  
**CC-M3-04/HVR-04、05/Thread3031**；  
**CC-M4-05/HVR-04/Thread2730、2807、3287**；  
**CC-M4-05/HVR-05/Thread3288**。  
只写 HVR-04 或 HVR-05 会造成跨 CC 误读。

## 10. M2 复用、重复建设与工程复杂度判断

### 已有证据支持的复用

- 复用 Odoo 原生 ORM、ACL/Record Rules、附件、mail.message、事务和 Discuss UI。
- 复用 Odoo-LLM 的 Thread、Provider、Tool Calling、工具执行循环。
- 复用 OpenAI Responses API、Hosted Code Interpreter 和文件返回机制。
- 复用 M2 Candidate、Current、版本、SHA、Accept/Reject/Finalize 和下载生命周期。
- M3/M4 在 M2 上扩展 Retriever/Collector/handoff 和 Agent 行为；未另建第二个 Provider 服务或本地通用 Excel Writer。

这些工作对应框架未提供的 Office 业务生命周期，并非重复实现 OpenAI 或 Odoo 已有的文件编辑/数据权限功能。

### 可证实的复杂度与效率风险

1. **路线并存：**M1 Mapping/office_core 与 M2 Route B 同时保留。前者是显式、受限、可复用的兼容路径；后者是通用内容编辑主路径。并存有兼容成本，但不能仅因两个路径都写 XLSX 就定性重复。应避免新需求无意扩张两套功能的共同范围。
2. **路线决策偏晚：**M2 前 14 个日历日期已投入本地 Mapping/交互工作，11-06 才正式提出路线转变，11-10 冻结 Route B。部分上层产品路径后来成为兼容功能，产生了可见的架构和文档重基线成本。
3. **上游响应处理复制：**M2 架构审查记录 _generate_assistant_response() 复制部分 Odoo-LLM 原生处理的升级风险。应以其真实调用边界验证是否可通过稳定扩展点减少复制；目前没有证据证明可无风险删除。
4. **过度分解的证据有限：**M2 有 15 个编号工作项，但其中包含 9 个连续 CB 基线演进，不等于 15 个独立功能。CC/文档版本较多表明协调和追溯负担，不能单凭数量或 LOC 认定过度设计。
5. **确定性导出路径未比较：**这是目前最有理由进行的小范围方案验证。与其再叠加 prompt、validator 或 handoff 补偿，不如先比较本地确定性逐行投影与现有 Route B 在同一数据集上的正确性、资源、文件兼容和维护成本；不在本轮实现任何一方。
6. **测试过晚发现跨层问题：**GET/POST 协议问题和业务查询范围问题分别由真实 UI HVR发现。以后在阶段早期即保留协议级测试、Provider 请求/回执观测和小型业务 Oracle 用例，可以减少末端返工。

## 11. 面向后续的最小裁定与工作建议

本审计不触发重构。建议先做有限裁定：

1. **P07/P08 路线裁定（高优先级）：**明确 M2 Route B 是只服务开放式 Office 编辑，还是也强制服务已确定的结构化逐行导出。若要保留现状，记录为何 Hosted CI 对纯确定性行投影优于程序直接交付；若证据不足，只批准最小对照 TV，不预先批准本地 Writer 实施。
2. **修订 HVR-04 的业务标准复验：**在 Thread 3287 的日期澄清后，用业务语言完成剩余歧义；如果 Agent 继续索要技术字段或无法继续，应按真实结果记 FAIL/BLOCKED，并保留截图，不输入字段答案替代 Agent。只有完成正确数据集、两轮文件、Oracle、生命周期和下载才算 PASS。
3. **HVR-05 保留两层结论：**版本 1113 225→205 是已发生的 HVR 失败；独立 A/B 证明现有 CI 路线在复测条件下能完整输出 225 条、历史根因仍 UNKNOWN。只有按追加验收完成 v1/v2/v3 UI 链及 Oracle 后才可判 HVR 通过。
4. **CC-M3-04 由负责人裁定 Schema 偏离：**实际 HVR 和组件证据可保留 PASS；CC 状态继续 SUBMITTED FOR OWNER REVIEW，直到负责人明确接受或要求处置 source_field=null 偏离。
5. **门禁审查清单：**对新增/既有硬门禁记录来源、应用边界、客观性、是否可提示后由用户决定及批准人。安全/权限和损坏文件门禁不因 P05 而撤销；普通业务风险不得借内部实现偏好自动阻断。
6. **控制工程流程成本：**不按 CC 数量或 LOC 做减法；在已有实施授权内合并重复文档/测试入口，保留清晰的 CC 追溯。M2 Route B 的协议、Provider、数据规模和 UI 证据要分别记账，避免一个 PASS 被外推到不同层。
7. **中期报告时间数保持 UNKNOWN：**当前可报告 M2 的 20 日历日期、路线变更时间线和分层测试数据；不得推算个人工时、AI token、总 Provider 费用或“节省百分比”。

## 12. 主要证据目录

- M1/M2 交付与统计：[中期报告](Office_Engine_Midterm_Report.md)、[M2 架构与代码审查](M2_ARCHITECTURE_AND_CODE_REVIEW.md)、[M2 Mapping 聊天路由复盘](POSTMORTEM-M2-MAPPING-CONVERSATION-ROUTER.md)
- Route B 变更与 TV：[M2 Architecture Change Assessment v0.1](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.1.md)、[v0.2](ARCHITECTURE_CHANGE_IMPACT_ASSESSMENT_M2_v0.2.md)、[Route B ADR](../design/ADR-OFFICE-20261110-001_v1.0.md)、[Route B TV](../verification/TV_LLM_Native_Excel_Production.md)
- M3 数据链：[M3 TDD v0.4](../design/TDD_office_engine_m3_v0.4.md)、[M3-04 FR](FR-CC-M3-04.md)、[M3-04 ATR](ATR-CC-M3-04.md)、[真实两轮 HVR/Oracle](evidence/CC-M3-04/HVR-04-05_20261125.md)、[JSON handoff TV](../verification/m3_tv/TV_Hosted_Code_Interpreter_JSON_File_Handoff_20261125.md)
- M4 技术验证：[M4 TDD v0.2](../design/TDD_office_engine_m4_v0.2.md)、[针对性 TV 计划](../verification/M4_TV/M4_Targeted_TV_Plan_v0.2.md)、[Discovery Spike](../verification/M4_TV/SPK-M4-DISCOVERY-01_Report.md)、[Message Spike](../verification/M4_TV/SPK-M4-MESSAGE-01_Report.md)、[Aggregation Spike](../verification/M4_TV/SPK-M4-AGGREGATION-01_Report.md)
- M4 最终验收：[冻结 CC-M4-05](CC-M4-05_最终集成与真实UI验收_v0.2.md)、[范围追加](CC-M4-05_追加验收范围_HVR04_HVR05_20261125.md)、[FR](FR-CC-M4-05.md)、[ATR](ATR-CC-M4-05.md)、[IHR](IHR-CC-M4-05.md)、[HVR](HVR-CC-M4-05.md)、[版本 1113 A/B TV](evidence/CC-M4-05/HVR04_05/rca_version_1113/AB_TV_Version1113_InstructionComparison_20261125.md)

## 13. 范围声明

本报告只增加审计发现和证据索引，不改变产品代码、M1–M4 SRS/TDD/Implementation Plan/CC、业务规则、历史 HVR 状态或用户确认门禁。除用户明确要求将宪法纳入项目 Skill 外，不进行额外设计/实施修改。
