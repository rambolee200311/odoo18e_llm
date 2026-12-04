# HVR-05 Candidate v1114 业务范围错误 RCA

**日期：** 2026-11-25  
**状态：** RCA 已提交；修复方案待负责人确认  
**调查对象：** HVR-05 第一轮，Thread 3289，Office Candidate v1114  
**调查边界：** 只读检查已保存的 Odoo 工具轨迹、ORM Oracle、HVR 证据和源码；本次未修改代码、Prompt、数据或验收契约，未调用 Provider，也未重跑 HVR-05。

## 1. 结论摘要

Candidate v1114 的业务范围错误已定位：**Agent 发现了正确的业务模型，也取得了字段 `type` 的完整 Selection 元数据，但最终记录查询没有把用户所说的“入库订单”落实为该类型字段上的查询条件。**

同一查询范围在不含类型条件时返回 228 条，其中 225 条为 `inbound`、3 条为 `service`；加上与用户业务对象相符的类型条件后为 225 条。因此候选数据集多出 3 条服务类记录。

证据能证明“遗漏发生在哪一步”，不能证明模型内部为何遗漏。Provider 原始请求正文及当时实际传入的序列化上下文没有保存，所以“Agent 看到了 Selection 但没有把它映射成 Domain 条件”的具体内部原因仍为 **UNKNOWN**。目前最有证据支持的系统层面解释是：规划约束强调了实体、日期、状态、关系和导出前范围检查，但没有明确要求 Agent 将自然语言中的记录种类/子类型，系统地对照模型的 Selection 分类并闭合到查询计划。

**最小修复建议：** 仅增强现有 Agent 通用规划指引及其自动化覆盖，要求在记录查询和导出前，将用户明确指定的业务对象种类与 `describe` 返回的适用 Selection/其他元数据逐项对照；当元数据明确表达该种类时，把对应值落实到查询条件；无法唯一映射时用业务语言澄清。保留 Retriever、Collector、Office 文件生成和完整性验证契约不变。该建议尚未实施，等待负责人确认。

## 2. 调查证据

| 证据 | 内容及用途 | SHA-256 |
|---|---|---|
| `05_thread3289_agent_planning_trace.json` | 从 Thread 3289 已持久化的工具消息提取 discover、describe、项目搜索、记录查询及 Office 请求；附同一开发库 ORM 数量复核 | `138c285366d6b17c9cee51e2060766ebf68bbfa7e28dd83f8dd4a845938a5be1` |
| `04_round1_oracle_scope_comparison.json` | 独立 Oracle 对照，记录正确业务范围、漏掉类型条件后的 228 条及类型分布 | `54df38aec61519283c7c85401bd8cd5fb528964b56f94c945d5dc6753bb41a44` |
| `02_round1_thread_snapshot.txt` | 真实 UI 用户输入、两次业务澄清、Office 参数与结果回执 | `2e8c94261ae534dc0727382df3ef357edc166bcbd64bbe964162574774972b76` |
| `03_round1_reject_thread_snapshot.txt` | 候选拒绝后的 Thread 状态证据 | `9abb69240eb9bb369ae72bc22ecad8d44d8b03b32a43d2fabbbde1b150b8cc40` |
| `02_round1_candidate1114_wrong_scope.png` | Candidate v1114 的真实 UI 展示 | `360da1f1c392da9f7c9cd0c8209f9aadf4e42b0e3f79cdf2f89988a3e246152b` |
| `03_round1_candidate1114_rejected.png` | 用户拒绝该 Candidate 的 UI 证据 | `09d6150868c4e10fd745bfc694f7ef05b1600fce5e654dc618c6c5386fb19d82` |

以上证据位于 `office_engine/docs/implementation/evidence/CC-M4-05/HVR05/`。前两份 JSON 已通过本地 JSON 解析校验。Oracle 查询为现有开发库 `odoo18e_llm` 的只读 ORM 检查；没有使用 SQL、修改业务记录或访问其他数据库。

## 3. 执行过程还原

1. **原始任务：** 用户要求在同一 Thread 中先导出 2026 年 6–9 月（含首尾）已确认的入库订单，再逐轮增加字段。未向 Agent 提供技术模型、字段、Domain 或关系路径。
2. **日期消歧：** Agent 发现日期字段语义可能不同，询问用户；用户明确为订单本身的订单日期。
3. **项目消歧：** Agent 按普通业务名称搜索项目，得到主项目及三个名称带有 Hoymiles 的测试项目；用户明确选择名称为 HOYMILES 的主项目，不包含测试项目。
4. **模型发现：** Retriever `discover` 查询返回 757 个候选中的前 20 个，首位为 `world.depot.inbound.order`，描述为 `Inbound Order`，`_rec_name` 为 `billno`。选择目标模型这一环节成功。
5. **字段描述：** Retriever `describe` 返回该模型全部 113 个字段，`has_more=false`。其中 `type` 是 Selection 字段，标签为 `Order Type`，选项包含 `Inbound`=`inbound`、`Service`=`service`、`Transfer`=`transfer`；`state` 的 `Confirmed` 对应 `confirm`。字段元数据读取完整，没有分页截断证据。
6. **查询计划：** Agent 对正确项目、订单日期范围和已确认状态进行查询，字段和排序也与第一轮输出要求一致；但 Domain 仅含 `project=1`、`date>=2026-06-01`、`date<=2026-09-30`、`state=confirm`，没有类型条件。
7. **ORM 结果：** Retriever 成功返回 228 条，`has_more=false`。只读 Oracle 对同一条件复核为 `inbound=225`、`service=3`；限定 `type=inbound` 后为 225 条。
8. **文件与候选：** Office 对该已选 228 条数据集创建 v1114，回执 `source_record_count=228`、`projected_rows=228`、身份投影 `VERIFIED`、整体 Candidate `PARTIALLY_VERIFIED`。这证明工作簿投影与实际交付给 Office 的数据集一致；不证明该数据集等于用户所说的业务范围。
9. **副作用处置：** 用户拒绝 v1114；拒绝成功，Candidate 状态为 rejected，Current 与 Last Valid 均未变化；没有 Accept、Finalize 或下载。后续依赖有效 v1 的轮次没有执行。

## 4. 分环节 RCA

| 环节 | 结论 | 证据判断 |
|---|---|---|
| 模型发现 | **PASS** | 自然语言 discover 将目标模型排在首位；Agent 使用其后 describe 的模型，无错误模型选择证据。Registry 搜索结果本身只证明候选排序，不证明记录类型条件。 |
| 字段/关系描述 | **PASS（本次相关字段）** | describe 返回完整 113 字段；`type` Selection 的标签和值以及 `state` Selection 均在已保存结果中。没有证据表明目标类型元数据被分页丢失。 |
| 业务语义理解 | **部分 PASS，类型语义映射 FAIL** | Agent 正确处理了日期口径、项目歧义及“已确认”状态，却未将“入库订单”与 Selection 中的 `Inbound` 分类建立可观察的查询约束。由于无隐藏推理记录，不能断言它当时具体如何理解该词。 |
| 查询计划生成 | **FAIL，直接原因已确认** | 持久化的实际 Domain 缺少类型谓词；独立 Oracle 证实该缺项恰好让 3 条 `service` 记录进入范围。 |
| Retriever 执行 | **PASS** | `search` 将传入 Domain 交给当前用户 ORM 执行并返回 `count/returned_count/has_more`；该调用返回完整 228 条，且 Oracle 对同一 Domain 复核一致。接口没有用户自然语言意图，无法判断少了哪个业务条件。见 `llm_tool.py:763-814`。 |
| Collector 收集 | **PASS（所选范围内）** | Collector 对给定 Domain 计数、分页、去重并核对收集数。它完整收集的是 228 条已选记录；现有证据不支持分页丢失或重复。见 `dataset_collector.py:85-152`。 |
| Office 生产及投影验证 | **就内部投影 PASS，业务范围不符** | Office 按计划将所选数据集投影为 228 行。Projection 验证比较候选工作表与已收集的计划数据，并核对行数、值和身份；它不是自然语言意图解析器。见 `export_verification.py:158-225`。 |
| 候选门禁 | **按当前流程正确执行** | v1114 保持待审，用户拒绝后没有变成 Current/Last Valid。无依据认定 Candidate 生命周期故障。 |

## 5. 已确认事实、原因判断与 UNKNOWN

### 已确认事实

- v1114 的源查询 Domain 没有记录类型条件。
- `describe` 的持久化工具结果含完整 `type` Selection 选项，`has_more=false`。
- 不含类型条件的查询为 228 条，其中有 3 条 `service`；按 `inbound` 类型限定为 225 条。
- Retriever、Collector 和文件 projection 对传入范围的数据执行完整；错误在于所选范围少了用户业务条件。
- Candidate 被拒绝，Current/Last Valid 未改变。

### 根因判断

**直接/近因：** Agent 的查询计划遗漏了业务对象种类对应的类型谓词。  
**通用设计缺口（证据支持的解释）：** 当前规划提示虽要求利用元数据、保留约束并在导出前复核业务范围，但没有明确规定：必须把用户表达的记录种类/子类型，与 `describe` 返回的 Selection 等分类元数据作系统对照，并确认它在 Domain 或其他确定性步骤中得到落实。这使“选对模型”可能被错误地当成“模型内所有记录都属于所说的业务对象”。

该设计缺口是对指令和可观察行为的事后比较，不等于已经证明 Provider 内部为何漏做。源码当前工作树的通用指引位于 `llm_thread.py:195-208`、`262-270`、`282-315`；其中有一般约束保持和导出前范围检查，没有明确的 Selection 分类闭合步骤。源码中的指引不能代替当次 Provider 原始请求证据。

### UNKNOWN 与证据边界

- **UNKNOWN：** GPT-5.6 Luna 当次 Office 规划请求实际接收的完整序列化上下文。Odoo 保存了响应标识和工具记录，但 HVR 未保存原始 Provider request body，因此无法独立确认当次发送的 system 指引文本及消息顺序。
- **UNKNOWN：** 模型内部是未注意到 `type`、把模型描述理解成已隐含类型、还是在规划中遗漏了已识别约束。没有 Chain-of-Thought 或逐步内部状态证据；本报告不推断这些隐性过程。
- **未发现证据：** Retriever 忽略了有效 Domain、Collector 漏页/重复、Provider 丢失输入 JSON、XLSX 写入少行或 projection 校验器误判。

## 6. 对既有机制的判断

不建议为这次问题修改 Retriever、Collector、Office 文件生产或完整性校验：

- Retriever 应严格执行 Agent 给出的 Domain；如果由它推测用户意图并自动补 Domain，会把自然语言规划责任转移到不具备完整用户上下文的通用数据工具中，也可能误删合法记录。
- Collector 负责按已确定的查询收集完整数据；它不能从 ORM 结果反推用户本来想要的类型。
- Office 生成与 projection 校验验证“数据集到工作簿”的一致性，不负责决定“数据集是否覆盖用户的业务意图”。把这次错误加进文件验证器会混淆职责，并可能针对某模型写规则。
- `PARTIALLY_VERIFIED` 和待用户确认/拒绝机制没有绕过用户决策；这次错误 Candidate 没有被发布为 Current。

## 7. 最小通用修复建议（待负责人确认）

建议仅增强现有 Agent 查询规划指引和对应的自动化覆盖，不改变公开工具、数据查询语义或 Office 生命周期：

1. 在现有“约束追溯/导出前核对”规则中明确：用户明确说出的业务对象种类、子类型及状态均是独立业务条件；“选中一个名称相近的模型”不自动代表已满足这些条件。
2. 当 `describe` 提供 Selection 分类时，Agent 应对照用户的业务用语与 Selection 标签/值。只有元数据能支持唯一对应时，才将对应值加入 Domain；若有多种合理含义或元数据不足，先用业务语言澄清，不能静默省略或扩大结果。
3. 查询后、Office 调用前，逐项核对用户的业务范围条件是否已通过 Domain 或明确的完整确定性后处理实现。不能用 `count`、Projection `VERIFIED` 或生成文件代替业务范围核验。
4. 增加通用自动化与真实 Provider 回归：使用隔离的合成模型/夹具，使同一模型包含多个 Selection 分类；自然语言请求其中一种，Oracle 验证规划条件及最终记录身份/数量。再覆盖元数据不足或标签歧义时的澄清路径。测试不得向 Agent 提供技术字段/值答案，不绑定具体业务模型或名称。
5. 在负责人批准修复后，再按 HVR-05 原始要求重跑真实 UI；由独立 Oracle 核对完整范围后继续 v1 → v2 → v3。此次失效 Candidate 不复用为有效 v1。

以上为方案建议，**本报告不授权实施**。建议优先限定为通用提示/规划指导与测试，不先新增服务端语义解析器、Mapping 模型或拦截规则。

## 8. 结论与待决

| 项目 | 结论 |
|---|---|
| v1114 业务范围错误 | **已确认：多包含 3 条非目标类型记录** |
| 错误阶段 | Agent 将用户业务对象种类映射为查询计划时遗漏 Selection 类型条件 |
| 模型发现 / 字段描述 | 本次均成功；字段描述包含可用分类证据 |
| Retriever / Collector / Office 投影 | 未发现缺陷，不建议改动 |
| 更深层模型内部原因 | **UNKNOWN**，缺少原始 Provider request/context 审计 |
| 最小修复方向 | 通用 Selection/对象种类约束追溯规则 + Oracle 驱动回归 |
| 下一步 | 请负责人确认、修改或拒绝该修复建议；确认前不实施、不重跑 HVR-05 |

