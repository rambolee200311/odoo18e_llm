# CC-M4-05 最终集成与真实 UI 验收报告

**状态：提交关闭评审；未由实施方自行关闭**
**基线：CC-M4-05 v0.2 Frozen**
**日期：2026-11-24**

## 1. 评审摘要

本轮完成 HVR-02 的精确 RCA、通用最小修复、M3 自动化回归和真实 Odoo UI 复验。修复后 HVR-02 在 Thread 2655 生成 Candidate v889；148 笔报价、296 条商品明细、296 个父子关系对以及 12 个客户/商品汇总组均通过独立 Oracle。经 Odoo UI Accept、Finalize 并点击下载后，最终文件 SHA 与 Candidate 和 Finalize 回执一致。

HVR-01、HVR-03 先前有效的 Administrator UI / Oracle / Accept / Finalize / 下载证据继续保留。历史失败候选、调用记录及 session/provider 失败记录没有覆盖。

负责人追加的 HVR-04 首次执行 Thread 2730 失败，历史记录保留。Thread 2807 完成了真实 UI 两轮请求、Candidate、Accept、Finalize 和下载，但输出的 7 行全来自合成 project ID 29。此前 HVR-04 已确认使用 `o_date`（Outbound Date），project ID 1 对应日期范围为 0 条；用户后来贴出的 `date`（Order Date）查询结果为 228 单/382 明细，仅作为字段对照，不改变 HVR 验收条件。按原 HVR 条件，零结果不应生成文件；7 行合成输出使业务结果 FAIL。原先以子串测试项目 Oracle 得出 PASS 的结论撤回并更正。其他部分状态与 Administrator 执行偏差仍待评审。

此报告提交负责人关闭评审。Administrator 身份按负责人明确指示使用，原冻结 CC 不作修改；由负责人对记录的执行偏差及下列 `PARTIAL` 范围作最终处置。

## 2. HVR-02 根因、修复与证据

原失败候选 v844（SHA-256 `ee6b185ec8623ebbd7e53c6045568eae03691f4ddf5dd96497c8d8622a8ba131`）有 296 个物理明细行，但 `报价商品明细` 缺少必须的 `__office_parent_id` 和 `__office_record_id`。首个可定位业务差异为 `报价商品明细!B4`：S00002 文件值为 Customer Red，Oracle 为 Customer Blue。全量比较有 264 个明细行实例不匹配、132 个订单的明细值不匹配；`客户商品汇总` 的 12/12 汇总组均不匹配。

Collector 返回的 148 个父记录、296 条明细和 296 个关系对完整。已确认的设计根因是旧数据交接将父记录、子记录和关系对分开交给 Hosted Code Interpreter，并要求其重建父子行；交接没有提供按已验证关系对展开的确定性字段投影视图和逐工作表身份列契约。Provider 生成的错误文件被验证器正确拒绝。可读响应已返回 7,024 output tokens，并有候选工作簿；不符合 token 截断表现。Provider 内部产生错联的具体推理过程没有证据，不作臆测。

另外的真实恢复调用确认 Agent 计划曾把 One2many 字段同时放进根查询字段和 collection，或在存在聚合列时使用错误的 `semantic_transform` profile。此类计划被现有工具门禁拒绝，属于独立的计划生成/错误后纠正问题。

最小修复在 M3 数据交接中依据 Collector 的精确 `(parent_id, record_id)` 关系对构造 `provider_projection`，并要求 Hosted Code Interpreter 直接按投影及 worksheet identity contract 写入工作簿；通用 Agent 指引明确 collection 字段位置和聚合 profile；验证器只改进错误定位，继续严格检查身份、值、关系和汇总，不放宽门禁。没有新增公开工具、Schema、业务模型规则或本地 Excel 内容 Writer。

完整调用、数据和差异详见：

- [HVR-02 修复后真实 UI 轨迹](evidence/CC-M4-05/HVR02_postfix_ui_trace_20261124.md)
- [v844 差异机器报告](evidence/CC-M4-05/HVR02_postfix_failed_v844_diff_analysis.json)
- [失败候选 v844](evidence/CC-M4-05/HVR02_postfix_failed_candidate_v844.xlsx)

## 3. 修复后 HVR-02 结果

| 项目 | 实际结果 |
|---|---|
| Provider / 模型 | OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；UI 发送前选中 `odoo_record_retriever` 与 `office` |
| 输出预算 | `odoo.conf` 配置 16,384；M2 Orchestrator 从配置构造 Adapter limits，Responses API 调用使用该值。原始 wire 请求体未持久化，故不声称独立审计了本次 HTTP 报文；真实 response usage 4,548 output tokens 且文件生成成功 |
| 查询和 handoff | 148 个根记录、296 个关联记录、296 个父子对；handoff SHA-256 `33f3bbac35f1cc708d918fc32c17e8da8328871c114098bd8fc702f0a132f797` |
| 工作簿 Oracle | 296 行明细、148 个报价身份、296 个明细身份/父子关系对、12 个汇总组全部匹配；两个工作表身份和可见值通过；隐藏辅助身份列保持隐藏 |
| Candidate / Accept / Finalize | Candidate version 889、状态 `partially_verified`；UI Accept 后 Current / Last Valid 均为 889；UI Finalize 返回 delivered，附件 13098，消息 506420 |
| 文件完整性 | Candidate 和最终 UI 下载均 SHA-256 `c39b9f8ec009eef8a8e3871ceba2cdc62ed889a3a6fdae50dbe0ccfc6a233e1`，19,214 bytes；XLSX 可读并经独立 Oracle 核验 |
| 业务副作用 | 没有修改任何报价记录 |

Candidate 和最终下载各自的 Oracle 报告均为 `PASS`。M2 回执的整体 `PARTIALLY_VERIFIED` 等级继续保留；本报告仅声称所列 Oracle 核验范围通过。

## 4. 自动化回归与兼容范围

最终修复后的 `ATR-RUN-018` 在现有开发数据库 `odoo18e_llm` 完成 M3 全模块测试，日志结果为 **0 failed、0 error(s) of 80 tests**。同一修复链还保留 ATR-RUN-013～017 的中间回归结果，没有删除中间失败或迭代证据。

本轮最终源码改动限于 `office_engine_m3`；M2 自动化套件没有因 M3 变更重复运行。M2 的 Candidate→Accept→Finalize→下载契约由 HVR-02 真实 UI 流程实际经过；此前 M2 定向 19/28 项结果仍按原报告的运行范围保留，不外推为本轮全量 M2 回归。

## 5. HVR 与 CC 测试状态

| 项目 | 状态 | 证据边界 |
|---|---|---|
| HVR-01 / CC-TEST-002 | PASS（Administrator UI 范围） | 15/15 订单及字段经 Oracle；Candidate、Accept、Finalize 和下载 SHA 一致 |
| HVR-02 / CC-TEST-003 | PASS（修复后 Administrator UI 范围） | 148/296/296 完整；296 行和 12 组聚合经 Oracle；v889 Accept / Finalize / 下载 SHA 一致 |
| HVR-03 / CC-TEST-004 | PASS（Administrator UI 范围） | 同线程修改保留其他条件；15 订单、30 明细、10 汇总组经 Oracle；Accept / Finalize / 下载 SHA 一致 |
| HVR-04（负责人追加） | FAIL（Thread 2807 范围错误） | 原验收条件 `o_date` 下 project ID 1 为 0 条，Agent 不应生成文件；实际下载 7 行合成 project ID 29。用户后来贴出的 `date` 查询得到 228 单/382 明细，仅作字段对照，不变更原 HVR 条件。Thread 2730 首次 FAIL 保留 |
| CC-TEST-005 | PASS（本轮实际生命周期范围） | HVR-02 v889 按真实 UI Candidate→Accept→Finalize→下载执行；总验证等级未被提升 |
| CC-TEST-006 | HVR-01～03 既有范围 PASS；HVR-04 FAIL | Thread 2807 原 Oracle 验证了错误的名称包含测试集；最新精确 project/`o_date` ORM 对照证明文件与目标范围不符，详见 HVR04 范围复核报告 |
| CC-TEST-007 | PARTIAL | 当前 Thread 可见最终成功和失败说明；本轮没有重新独立完成所有刷新/重开 Thread 断言 |
| CC-TEST-008 | PARTIAL（受影响自动化范围通过） | M3 最终 80 项通过；既有 M2 定向结果保留；本轮未重新走空白 M2 `create` 完整 UI 场景，也不声称 M2 全套通过 |
| CC-TEST-001 | PARTIAL | UI 工具选择、Provider response/request IDs 和 Tool 回执关联可追溯；原始 Provider HTTP 请求体未持久化，不能声称完整 wire Schema 审计 |
| CC-TEST-009 | 继续提交负责人关闭评审 | HVR-04 目标业务 FAIL：Thread 2807 产出不属于目标项目的数据；Thread 2730 首次 FAIL 保留。CC-TEST-001/007 等既有部分状态、Administrator 执行范围和验证器 `PARTIALLY_VERIFIED` 边界仍待负责人评审；冻结 CC 不变，CC 不关闭 |

前述 `PARTIAL` 和执行偏差均如实提交；不会以单个成功场景或 Agent 自述替代 Oracle，也不会由实施 Agent 自行宣布 CC CLOSED。

## 6. 交付文档与证据

- IHR：[`IHR-CC-M4-05.md`](IHR-CC-M4-05.md)，保留 IHR-019 首次失败，追加 IHR-020 Thread 2807 复测。
- ATR：[`ATR-CC-M4-05.md`](ATR-CC-M4-05.md)，保留首次 Thread 2730 失败证据，追加 Thread 2807 生命周期、Oracle 和 SHA 证据。
- HVR：[`HVR-CC-M4-05.md`](HVR-CC-M4-05.md)，保留 HVR-01～03 与 Thread 2730 历史结果，记录 Thread 2807 最新复测。
- HVR-04：原始 Thread 2807 轨迹和下载件见 `evidence/CC-M4-05/HVR04/HVR04_rerun_thread2807_20261124.md`；目标范围更正见 `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md`。两者、IHR-021、ATR §12、本报告 §9 同步记录；原始调用和 SHA 保留。
- 冻结 CC `CC-M4-05 v0.2` 未修改；未执行 Git 提交或推送。
- 合成 HVR 数据继续保留在开发库 `odoo18e_llm`，用于复现实测的 148/296/12 Oracle 场景；本轮未创建新数据库、未清理或改写这些合成记录，也未改动真实报价。之前准备的辅助用户记录按既有夹具记录保留，未在本轮使用。

## 7. 提交负责人裁决

请评审 HVR-02 根因与修复、M3 回归、既有 HVR-01/02/03 结果、HVR-04 的目标范围 FAIL、Thread 2730 历史失败及 Thread 2807 的范围错误，并决定如何处置 Administrator 执行范围、Office `PARTIALLY_VERIFIED` 和 CC-TEST-001/007 的部分证据状态。收到负责人关闭决定前，CC 状态保持“提交关闭评审”，本报告不宣称整体通过。

## 8. HVR-04 首次执行：Thread 2730（历史 FAIL，负责人追加）

| 验收步骤 | 实际结果 |
|---|---|
| 环境与连续对话 | Administrator 在真实 Odoo UI / Thread 2730 使用 OpenAI GPT-5.6 Luna。两轮均以用户原文发送；未向 Agent 提供模型、字段、关系或 Domain。首轮进入 Provider。第二轮早期发送被 Odoo 登录会话的 dbfilter 问题重定向；在 UI 重新登录后，同一轮请求成功进入 Provider。 |
| 意图与模型发现 | Agent 由 Registry 返回正确的出库订单模型并 describe 了订单字段、项目关系及两个不同日期语义。日期解释会实质改变结果，应先澄清；Agent 没有澄清。 |
| 首轮查询 | 首次对项目名做等值搜索返回 0 条，随后 Agent 将条件扩宽为 `ilike Hoymiles`。命中 7 条，Oracle 确认为同名片段包含在合成子项目 `M4TV-20261117-7F2A Hoymiles Europe`，而非项目 `HOYMILES`。精确项目下按 Order Date 查询得到 228 单 / 382 明细；按 Outbound Date 查询为 0。故 7 条不满足用户目标。 |
| 第一份 Candidate | Office 创建 Candidate v890；回执记录一张工作表和 7 个 projected rows。内部 projection 检查 `VERIFIED` 仅表示与 Agent 指定查询一致，整体为 `PARTIALLY_VERIFIED`。Candidate SHA 为回执值；没有真实浏览器下载或独立检查 XLSX 字节。 |
| 第二轮关系和编辑 | Agent describe 了订单明细与产品模型，构造了关联明细计划；随后 Office `edit` 请求使用 `workbook_source=current`，服务端返回 `A current Office workbook upload is unavailable.`，未生成第二 Candidate。Agent 最终说明 Current 不存在，并向业务用户展示技术字段名。 |
| Candidate 生命周期 | Candidate v890 没有被接受，session 的 Current / Last Valid 仍为空。因 Oracle 已证明项目范围不正确，不通过 Accept 让错误文件成为 Current。未执行 Finalize 或下载。 |
| 业务结果 | 不满足一单一行的可核验交付、第二轮保留条件/行数/原字段、产品明细值核对，也没有完成两轮 Candidate→Accept→Finalize→下载。 |

**失败定位：** 首轮是 M4 Agent 的项目实体消歧/查询约束保持失败；同时日期词义不唯一但未澄清。Retriever 的实际搜索与其输入 Domain 一致，现有证据不支持把根因归到 Retriever 执行。Office 对 7 行查询生成了待审核候选，但该回执不能证明业务范围正确。第二轮未进入工作簿写入或结果验证阶段；无 Current 时 Office 正确阻止编辑。会话重定向是可恢复的 Odoo session/dbfilter 环境问题，不是第二轮最终失败原因。

**首次执行结论：FAIL（Thread 2730，历史结果）。** 此处只记录第一次失败，不代表 Thread 2807 的复测结果；不覆盖该次错误范围、未 Accept 和未完成第二轮的证据。Thread 2807 复测见第 9 节。

## 9. HVR-04 Thread 2807 执行与范围复核

| 验收步骤 | 实际结果 |
|---|---|
| 原始 UI 运行 | 真实 Odoo UI，同一 Thread 2807，OpenAI GPT-5.6 Luna。执行时按名称包含 Hoymiles 与 Outbound Date 检索，未向 Agent 提供技术模型名、字段名、Domain 或关系路径；命中的测试数据来自开发库合成 HVR 记录。UI 流程和原始输入证据保留，但该运行没有按项目 ID 1 的精确目标核验。 |
| 最新 ORM 范围 | 用户明确指向项目 ID 1 `HOYMILES`，并给出 `o_date` 区间。`project` 是 Many2one，按项目名称 `=ilike 'hoymiles'` 找到的精确项目只有 ID 1；此项目该区间 ORM 返回 0 条。若采用名称包含 `ilike`，则有 7 条，但全部来自合成 project ID 29。 |
| 首轮文件 | Candidate 936 和真实下载文件有 7 行，身份 `[3559,3568,3577,3565,3574,3562,3571]` 全部是 project ID 29。下载件 SHA-256 为 `9f0724dad4784200cf4634e1002927c82117b6e021fda6fff0e245fe83444eea`。下载件与宽泛 contains Oracle 对齐只证明合成测试范围正确，不证明目标项目范围正确。 |
| 同 Thread 第二轮 | Candidate 937 保留上述错误范围的 7 行并追加 16 条合成产品名称/数量；按该合成 fixture Oracle 可对齐。Candidate 和最终下载 SHA-256 为 `62363ce4d2b5f2827e188fa0648f2777cd2a6dcd1dde646798873f1bb4539f7c`。这些行不能作为 HOYMILES 实际业务记录交付。 |
| 收货字段 | 7 条 ORM 记录的 `delivery_street`、`delivery_city`、`delivery_zip` 全为 False，工作簿收货地址、城市、邮编均为空。文件可读且 SHA 与实际 Downloads 文件相同，但内容是合成测试数据，且地址列为空。 |
| Accept / Finalize / 下载 | Candidate 936/937 确实分别经过 UI Accept、Finalize 和真实下载；这是生命周期步骤成功，不改变业务范围错误。Office 工具等级保持 `PARTIALLY_VERIFIED`，有可见 `__office_record_id` 辅助列。 |
| 判定 | **HVR-04 业务 FAIL。** 原验收条件 `o_date` 的结果为 0 条，正确行为应停止并报告无记录；Thread 2807 却输出 7 行合成 project ID 29。用户后来提供的 `date` 查询结果为 228 单/382 明细，仅作日期字段对照，不改变 HVR 条件。原先据此宣布 PASS 的结论撤回。Thread 2730 历史 FAIL 仍保留。CC-TEST-001/007 等状态及 CC 整体关闭决定仍待负责人评审。 |
| 证据 | `evidence/CC-M4-05/HVR04/HVR04_scope_recheck_20261124.md`；原运行轨迹 `HVR04_rerun_thread2807_20261124.md`；三份 Oracle JSON、XLSX 下载件与 `20261124_rerun/16`～`24` UI 证据。SHA 清单见 ATR §12。 |

## 10. HVR-05 第一轮真实 UI 验收追加（2026-11-25）

HVR-05 在新 Thread 3289 启动，Administrator UI 显示 OpenAI GPT-5.6 Luna / `gpt-5.6-luna` 与 Tools (2)：`odoo_record_retriever`、`office`。Agent 自主发现并向用户询问日期口径和项目歧义；用户只作业务澄清。Agent 随后用正确项目、日期、状态和字段生成 Candidate v1114，共 228 个投影行。独立 Odoo ORM Oracle 核对同一项目/日期/状态范围为 225 条真正入库订单；宽域中还有 3 条 service 类型记录，Agent 的查询没有区分它们，故数据集业务范围错误。候选虽有 `projection_verification=VERIFIED`，总体等级为 `PARTIALLY_VERIFIED`，不得据此视为符合用户业务任务。

负责人拒绝 v1114；精确“拒绝”经 Office 返回 `candidate_rejected`。没有 Accept、Finalize、下载或 Current 变更。因没有正确 v1，HVR-05 第二、三轮标记 NOT REACHED。直接失败原因已证实为遗漏“入库订单”子类型条件；Agent 漏掉该条件的更深层原因 UNKNOWN。HVR-05 第一轮判 FAIL，本次不改代码、Prompt、冻结 CC 或验收标准。详细轨迹与摘要见 IHR-022、HVR-CC-M4-05 §10、ATR-CC-M4-05 §13。CC-M4-05 不关闭。

## 11. HVR-05 修复后状态（2026-11-26）

按获批 RCA 最小方向更新 Office Schema 和 Agent 的通用数据依赖规划指引，并增加多轮新增关联字段自动回归；`office_engine_m3` 的 86 项测试最终 0 failed、0 errors。Thread 3307 的第二轮真实 Provider 规划了 224 条 Many2one 关联记录/父子对；真实 UI Accept、Finalize 和下载完成。v1187 下载件的 225 个身份、第一轮四个原有字段及新增完成状态/日期均与 v1 和独立 ORM Oracle 对齐。Office 自身验证等级仍为 PARTIALLY_VERIFIED / INSUFFICIENT_EVIDENCE，独立 Oracle 才是这些业务值的核验依据。文件的完成日期标题与用户原措辞存在文字差异，已记录于 ATR/IHR/HVR。

第三轮新增“目标货位”请求已在同一 Thread 发出，Agent 发现单据级位置和明细行级位置业务口径不唯一，正在等待负责人选择；尚未查询或生成候选。故 **HVR-05 整体未完成，CC-M4-05 不关闭**。第一轮旧失败记录不覆盖；第二轮的实际证据和当前第三轮待澄清状态见 `IHR-023`、`ATR-CC-M4-05 §14`、`HVR-CC-M4-05 §11` 及 `evidence/CC-M4-05/HVR05/`。

## 12. 后续负责人决定及 HVR-04 / HVR-06 结果（2026-11-27）

### HVR-05

负责人接受 HVR-05 第三轮并批准关闭 HVR-05。目标位置数据、v1285 文件和生命周期核验引用本报告既有 HVR-05 证据。标题 Target Location 与中文“目标货位”不一致，按负责人决定作为非阻断缺陷记录。该关闭范围只针对 HVR-05，不代表 CC-M4-05 整体关闭。

### HVR-04

HVR-04 第二轮隐藏业务列的直接原因是实际 XLSX 第6列 hidden=true；Hosted Code Interpreter 远端执行代码未保存，不能判定该属性由哪一具体语句写入。Agent 显式 action=edit 但参数同时包含空导出字段时，历史运行时返回 export_records 拒绝；当前源码以显式 action 分派，Agent/Schema 指引已说明纯工作簿编辑不需重新检索或 tables plan。修正后真实 UI 通过 edit 创建 v1324；248个订单身份、全部单元格与 v1290 完全相同，产品明细列可见，内部身份列仍隐藏。Candidate 与 UI 下载 SHA 为 f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e。经 UI Accept、Finalize、下载和独立 Oracle 核验，HVR-04 补测 PASS。历史路由失败当时的运行时快照缺失，是否旧 worker/模块实例未加载不能确认；这一未知不影响现有 v1324 文件验收，但应保留为 RCA 限制。

ATR-RUN-019 M3 回归为90 tests、0 failed、0 errors。详细 RCA：evidence/CC-M4-05/HVR04/HVR04_108_root_cause_and_fix_20261127.md。

### HVR-06

HVR-06 Thread 3784 首个 Candidate v1325 不满足任务：只有出库订单、出库明细及非月度产品汇总，缺入库订单明细及月度双向汇总/订单数；已在 Odoo UI 拒绝。Agent 后续宣称入库443、出库1,546，与独立 ORM Oracle 不符。Oracle 对主项目、订单日期2026-06-01至2026-09-30、已确认范围得到入库基础228（225 inbound、3 service）和出库基础619（619 outbound）；产品明细分别354及1,174。

之后 Retriever 明细查询出现 INVALID_QUERY。Agent说明其工具参数字段名被生成为 fields [，但持久化消息没有原始 Provider 参数，故精确根因为 UNKNOWN。没有取得关联数据或生成满足要求的文件，没有 Accept、Finalize 或下载。HVR-06 当前判 FAIL / 未完成；不将 v1325 的存在或读取成功当作业务完成。

证据：evidence/CC-M4-05/HVR06_05_scope_oracle_20261127.md 及 HVR06_02～04。CC-M4-05 保持开放，不在本报告中自行关闭。



## 13. HVR-04 / HVR-05 收尾及 HVR-06 续测结论（2026-11-27）

### HVR-04

补测通过。Thread 3666 的 v1324 经过真实 UI Accept、Finalize 和下载；下载件 SHA `f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e`。独立 Oracle 核对248个订单身份及所有单元格与来源一致，新增产品明细描述列可见，身份辅助列仍隐藏。HVR-04 详细根因及证据见 HVR §16、IHR-027 和 ATR §18。

### HVR-05

负责人已接受第三轮并批准关闭 HVR-05。v1285 数据和生命周期证据沿用既有报告；`Target Location` 与中文标签不同按非阻断缺陷记录。该决定不代表 CC-M4-05 整体关闭。

### HVR-06

Thread 3786 的 Administrator UI 根订单查询返回入库225张、出库619张；出库完整分页500+119。两次实际 Office 计划被拒绝：第一次输出字段/数据源未与关系计划匹配；第二次把不存在的出库关系挂到入库根。最后“改用空白新建”轮次只有 discover，没有完整 search 与 Office 调用，最终没有 XLSX。

RCA 已确认 export_records 仅支持一个根查询及其真实关系边；只读 Registry/ORM 覆盖检查没有找到覆盖完整目标集合的共同根（stock.picking 仅覆盖224/225入库和616/619出库）。M2 fileless create 虽可附加同轮 Retriever 输出，却会直接建立 Current；M3 指引及 T-M3-VERSION-001 禁止它用于 Odoo 导出，因此本轮未绕过 Candidate 生命周期。Retriever 根记录结果准确；明细、汇总、文件、业务 Oracle、Candidate/Accept/Finalize/下载均未完成。无证据表明 Provider 或验证器故障。

**HVR-06：FAIL / 未完成。CC-M4-05 仍开放，不宣称关闭。** 完整证据：`evidence/CC-M4-05/HVR06_09_multi_root_export_root_cause_20261127.md`、`HVR06_07_thread3786_tool_trace_20261127.json`、`HVR06_08_common_root_coverage_20261127.json`、UI 快照及截图。后续若要求完成该业务任务，需负责人先裁决是否将通用多根数据计划/同一 Candidate 生命周期支持纳入后续设计与 CC；本轮没有实施该架构变更。


## 14. CC-M3-06 关闭后 HVR-06 Thread 4179 续测（2026-11-27）

负责人已批准 CC-M3-06 关闭；其多根嵌套交付组件验收保持 CLOSED。本次真实 Odoo UI / Administrator / GPT-5.6 Luna 续测使用 Thread 4179，目标业务范围为 HOYMILES 主项目、2026年6—9月订单日期、已确认入库/出库、不含服务与测试项目、按产品数量。

Agent 的根查询正确：225张入库、619张出库。随后入库父级产品查询返回354条，但父记录的直接产品关联为空；ORM Oracle 证明其下一层另有354条实际产品明细且都有产品关联。Agent未调用该子级查询。出库第一次分页因各页父订单 ID 集合大小不同（617/627/627）而返回1,200行、26重复、缺7多7；范围重试各页集合继续变化（626/627/628），最终1,173唯一行相对Oracle 1,174行缺2、多1，并包含一个范围外订单。工具调用摘要、数据身份统计及 Oracle 见 `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_tool_trace_20261127.json`。

Agent未发起 Office Tool Call，没有进入多根 Collector/Handoff、Hosted CI、Excel生成、Candidate、Accept、Finalize或下载。最终 UI 回复明确三张表未生成。故 **HVR-06 FAIL / 未完成，CC-M4-05 保持 OPEN**；本次没有 Excel 文件可作业务结果 Oracle。此结果确认了 Agent 的关系数据依赖规划与分页参数稳定性问题，但不能归因于未被调用的 CC-M3-06 Handoff 实现。详见 `evidence/CC-M4-05/HVR06/HVR06_12_thread4179_execution_20261127.md`，UI 截图 SHA-256 `8c960c1075cd15ad15948322906c4fb06cd08401738b6d1564a45a3a8fa6324f`。

最终 UI 答复还直接向业务用户展示技术模型名、字段名与关联名称，并将父级产品字段为空解释为没有真实产品数据；Oracle 显示实际产品记录存在于更深一层。该交互边界偏差单独记录，不作为本轮未生成文件的根因。
