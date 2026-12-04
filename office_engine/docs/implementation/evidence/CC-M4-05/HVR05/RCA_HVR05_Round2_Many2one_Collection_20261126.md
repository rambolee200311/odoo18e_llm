# HVR-05 第二轮关联数据未收集 RCA

**日期：** 2026-11-26  
**范围：** 只读分析 HVR-05 Thread 3307 第二轮；不修改代码、Prompt、测试或业务数据。  
**结论状态：** RCA 已定位到查询计划未声明关联集合；Exact Retriever `describe` 返回值和 v2 XLSX 单元格内容未从现有可访问证据中确认。

## 1. 结论摘要

第二轮的直接原因是 Agent 在两次 `office(action="export_records")` 调用中都把 `collections` 设为空。根记录查询虽然包含 Many2one 字段 `stock_picking_id`，但没有声明从该关联模型读取“是否完成入库”和“入库单生效日期”所需的属性。Collector 按明确传入的计划执行，因此只收集到 225 条根记录，关联记录数和父子对数均为 0；数据交接层随后忠实地把空关系集交给 Hosted Code Interpreter。

分类结论：

- **Retriever / Collector 能力：** 当前契约支持 Many2one 关联记录收集，未发现本次零关联数由执行器不支持造成。
- **工具描述缺口：** Office Schema 没有解释 `collections` 的字段语义；系统指引泛称发现的关系/子字段，但针对关系的操作说明主要举 One2many / Many2many 明细场景，没有明确要求读取 Many2one 目标记录属性时也声明集合。这是促成遗漏的通用说明缺口。
- **Agent 规划执行：** 已确认的业务口径没有转成可执行的关系数据计划，是本次直接的计划遗漏。
- **数据交接：** 未发现收集后丢数据的证据。输入数据 SHA 与 v1 相同是“当前工作簿”文件 SHA 的预期行为；完整数据 handoff 使用单独摘要。
- **Candidate 验证：** `INSUFFICIENT_EVIDENCE` 没有误报为通过，属于保守结果。现有机制没有把“语义转换列必须有关系数据来源”作为 Candidate 前置条件；本次证据不足以将其定性为验证器错误。

## 2. 第二轮执行时间线与调用证据

HVR-05 冻结的第二轮任务要求在 v1 上增加两列：

> 是否完成入库；入库单生效日期。

Agent 随后澄清这两个概念指关联入库单据的状态及完成日期，用户选择业务口径 B。其后 Agent 的可见总结也准确复述为“关联入库单据状态为已完成”和“入库单据的完成日期”。这证明业务语义已确认，但不能单凭复述证明相关数据已经查到。

Thread 3307 中的执行记录显示，第二轮有两次 Office 导出尝试：

| 项目 | 第一次尝试 | 第二次尝试 |
|---|---|---|
| 工具消息 | 521116 | 521120 |
| `workbook_source` | `current` | `current` |
| 根模型 | `world.depot.inbound.order` | `world.depot.inbound.order` |
| 根查询 | 项目 ID 1、订单日期 2026-06-01 至 2026-09-30、确认状态及入库类型 | 同左 |
| 根查询记录数 | 225 | 225 |
| `source_query.fields` | `billno`、`reference`、`date`、`pallets`、`project`、`stock_picking_id` | `billno`、`reference`、`date`、`pallets`、`stock_picking_id` |
| `collections` | `[]` | `[]` |
| 两个新输出列 | 都把 `source_field` 指向 `stock_picking_id` | 都把 `source_field` 设为 `null`，使用 `semantic_transform` |
| 工具结果 | Provider 超时；未得到可用 XLSX Candidate | Candidate v1117；投影验证 `INSUFFICIENT_EVIDENCE`，Candidate 总状态 `PARTIALLY_VERIFIED` |
| 关联记录 / 关系对 | 0 / 0 | 0 / 0 |
| Collector handoff SHA-256 | `9f2a6e984a912651c372db2652dca41695a9813c466d26cd5aa88ef2e561fbad` | `abd95e8884c1365a80a4768182655e1cb7fd535e472291174a77d35998867737` |
| `provider_input_sha256` | `970aaa90c223f64066d0bee8e1f7d76ea367db21a390a32c2036cf0afe3e1224` | `970aaa90c223f64066d0bee8e1f7d76ea367db21a390a32c2036cf0afe3e1224` |
| Candidate XLSX SHA-256 | 无可用候选 | `7721bfdf8004306a32c8c366da329a754b946ee2815cf8106a4f8b892d0d1e4c` |
| Current | 1115 未变化 | 1115 未变化；v1117 未 Accept / Finalize |

第一次调用把两个业务值直接映射到 Many2one 字段本身。该字段作为根模型读值只提供关联标识/显示值，不代表已读取关联单据的状态及完成日期。第一次 Provider 请求超时，没有形成可用候选。

重试把新列改为计算列，但没有补充 `collections`。因此计划从“将关系字段误当作目标值”变成“让 Hosted Code Interpreter 计算两个值”，却没有把计算所需的关联状态、日期字段或对应记录交付给它。v1117 存在并不代表这两个列有源数据绑定或已验证。

可复核的运行证据：

- [`HVR05_09_round2_first_timeout.png`](HVR05_09_round2_first_timeout.png)：第一次调用及 Provider 超时结果。
- [`HVR05_10_round2_candidate.png`](HVR05_10_round2_candidate.png)：第二次 Office 调用结果、Candidate v1117、验证状态及 Agent 对新列的说明。
- Thread 3307 的两条 Office Tool 调用记录（消息 521116、521120）包含上述参数和回执。Retriever 子调用的持久化消息只保留了工具消息壳；完整 operation 参数与每次返回的 Registry 字段内容未在本次可访问证据文件中留存，因此不推断其精确 `describe` 调用序列或字段结果。
- 在用户选择业务口径 B 后、第一次 Office 调用前后，可见 5 条 Retriever 工具消息（521106、521108、521110、521112、521114）。由于每条持久化消息没有保留参数/结果，无法确认这 5 条分别是 `discover`、根模型 `describe`、关联模型 `describe` 或 `search`；具体序列为 **UNKNOWN**。

## 3. 关联读取能力与零计数根因

### 3.1 Many2one 目标属性读取在现有契约内可行

`office_engine_m3/services/dataset_collector.py::_validate_plan()` 接受 `many2one`、`one2many`、`many2many` 三类直接关系（当前工作树第 230–260 行）。对 Many2one，Collector 可从根行关系值提取 ID，按关联 ID 分块读取目标模型声明的字段，并核对根记录与目标记录的关系对（第 390–459 行）。因此，用一个 Many2one 集合请求目标模型的普通字段，不需要增加新工具或关系引擎。

相关的 Office 请求结构由 `LLMTool.get_input_schema()` 声明：每个集合包含 `key`、`relation_field`、`relation_model`、`inverse_field`、`fields`、`order`（`office_engine_m3/models/llm_tool.py` 第 108–123 行）。Many2one 可用 `inverse_field=null`；其关联字段仍由当前用户 ORM 读取并受现有权限限制。

### 3.2 为什么本次收集数为 0

`office_action.py` 将缺省/空集合传为 `collections or []`（第 53–62 行）。`collect_export_dataset()` 仅对计划中的集合逐项执行查询（`dataset_collector.py` 第 381–390 行）；集合列表为空时，`relations` 保持空对象、`relation_total` 保持 0，关系查询循环不运行。故本次 `source_relation_record_count=0` 与 `source_relation_pair_count=0` 是计划输入的确定性结果，不是分页、ORM 关联或 handoff 在中途丢失数据。

根字段列表虽包含 `stock_picking_id`，这只让根记录携带 Many2one 的关联值；要读取目标记录的状态和日期字段，必须再对目标模型执行读取。`collections=[]` 时没有这一步。

## 4. Agent 获得了什么信息，说明哪里不足

### 已能确认

1. Retriever `describe` 的通用输出支持返回字段标签、字段类型、Selection 定义及关联模型；Many2one 会带 `relation=<comodel>`（`llm_tool.py` 第 731–761、864–880 行）。
2. 第二轮 Office 参数包含 `stock_picking_id`，表明该 Many2one 至少进入了 Agent 的输出计划。
3. Agent 通过业务澄清确认了状态与日期所指的流程事件，并准确复述了用户选择。
4. 现有系统指引要求先使用 `describe`，并要求 Office 提供 `collections`；所以工具发现和数据收集在架构上并非不存在。

### 不能确认

现存 Thread 证据未保留 Retriever 每次调用的完整 operation 参数和返回 payload。因此无法证明 Agent 是否对 `stock_picking_id` 的目标模型执行过 `describe`，也无法证明它是否看到了目标模型中对应状态/日期字段的实际标签与技术字段名。对此标记 **UNKNOWN**，不以 Provider 最终答复反推元数据已完整送达。

### 已确认的描述缺口

- Office Schema 对 `collections` 只列属性名，没有字段级说明、Many2one 示例或“从关联模型取属性”的使用语义。
- Agent 指引要求提供 `collections (the discovered relation and child fields)`，并说明 Collector 会做关系收集；但具体规则集中在 One2many / Many2many 的明细表情形。它没有明确写出：用户只要根记录一行，却要输出 Many2one 目标记录的状态/日期等属性时，也应声明该关系集合、列出要取的目标字段，并在根输出行中依据父子关系使用这些数据。
- 第二轮重新导出当前工作簿，属 M4-05 的范围；但工具指引未明确“局部新增字段仍需重新规划并收集新增字段的数据依赖，不能仅靠当前工作簿或计算列声明”。

因此更准确的解释是：工具可提供相关数据，但模型没有完成“已确认业务字段 → 目标模型元数据 → Many2one 集合 → 输出列数据源”的规划闭环；工具描述的 M2O 语义不显式是促成因素。现有证据不支持把失败归为 Collector 不支持 Many2one。

## 5. 数据交付与 SHA 判断

Handoff Builder 将 Collector 的 `root` 与 `relations` 结构投影到 `dataset.json`；它不会根据 `source_query.fields` 自动补查关系模型（`data_handoff.py` 第 73–126、163–167 行）。所以本次文件交付的关系集合为空，是上游 Collector 收集结果为空的延续，不是 handoff 过程丢失了已收集关系。

两次 `provider_input_sha256` 与 v1 的 SHA 一致是预期结果：`workbook_source="current"` 时，Orchestrator 读取当前接受的工作簿字节，并把该工作簿 SHA 作为 `provider_input_sha256`（`export_orchestrator.py` 第 302–307 行）；Provider 的输入中另外挂载 `dataset.json` 文件（第 352–364 行）。收集数据的摘要独立记录为 `handoff_sha256` / `provider_dataset_file_sha256`（`_write_integrity_receipt`，第 90–112 行）。

本次第二次尝试的 `provider_input_sha256` 与 v1 文件 SHA 相同，说明它继续以 v1 为编辑输入；这**不表示** Dataset 与 v1 工作簿相同。实际 handoff SHA 为 `abd95e…`，且其关系记录/关系对计数为 0。故 SHA 相同不是“关联数据没传过去”的根因；空 `collections` 才是。

## 6. Candidate 验证判断

`semantic_transform` 的现有验证行为是：没有可独立验证的转换规则时返回 `INSUFFICIENT_EVIDENCE`，原因是当前请求未表达独立可验证的转换规则（`export_verification.py` 第 529–535 行）。v1117 没有被错误标成 `VERIFIED`；回执保留 `PARTIALLY_VERIFIED`，并未推进 Current。

这属于**正确的保守判定**，不是“错误地拒绝一个有证据的结果”。但它不会自行推导每个计算列必须关联到哪一个输入集合；当前契约允许在 `semantic_transform` 下用 `source_field=null`。因此，计划即使缺了必要关系数据，候选仍可能生成并以证据不足状态供审阅。此处的改进方向应先让 Agent/Tool 计划完整表达依赖，并准确呈现未验证状态；本 RCA 不建议增加新校验器或新的不可绕过门禁。

由于未下载或读取 v2 XLSX，本 RCA **不判断**两列实际内容是空白、错误、部分正确或正确；单元格内容为 **UNKNOWN**。第二轮不满足可验证完成条件，Candidate 未 Accept / Finalize；第三轮未到达。

## 7. M3 / M4 测试覆盖情况

| 测试资产 | 已覆盖 | 未覆盖 / 边界 |
|---|---|---|
| M3 Collector `test_many2many_and_one2many_relations_are_batch_collected_with_parent_pairs`（`test_export.py` 第 497–560 行） | 同一组件测试中明确声明 `user_id → res.users` 的 Many2one collection，读取目标记录 `name`，并验证两个父记录的关系对；同用例还覆盖 Many2many、One2many。 | Agent 未通过真实 Provider 自主选择 Many2one 集合；未测试关联记录状态/日期字段用于根表派生列。 |
| M3 148 父记录 / 产品明细 HVR（`CC-M3-03_静默检索与最终HVR_v0.2.md` 第 119–139 行） | 真实 UI Agent 自主发现模型及 One2many 产品明细关联，输出父订单和明细数据。 | 单轮导出和明细行表，不是当前工作簿上多轮追加 Many2one 派生列。 |
| M4-02 CC-TEST-003/004（`CC-M4-02_意图理解与任务规划_v0.2.md` 第 144–157 行） | 自动化/Provider 测试覆盖多条件、跨模型关系查询、元数据驱动动态规划和 Oracle。 | CC 明确不做 UI HVR / Office 文件写入；不能证明 Agent 会把多轮新增输出字段转为 Office collection 计划。 |
| M4-04 `test_many2one_display_name_collision_is_not_claimed_as_verified`（`test_export.py` 第 1900 行起） | 验证 Many2one 显示值碰撞不能被误当成不同关系身份或错误地声明聚合已验证。 | 这是验证/身份语义测试，不检验读取 Many2one 目标记录属性。 |
| M4-05 HVR-05（追加范围文档第 57–76 行） | 首次明确要求在 v1 上新增来自关联入库单据的两列，并在后续 v3 继续关联查询。 | 此次第二轮已触发，但关系集合为 0、Candidate 为证据不足；因此该端到端场景尚未通过，不能用组件测试替代。 |

结论：M3/M4 测试并非完全没有 Many2one 能力覆盖；已有的是 Collector/身份等**组件级覆盖**。缺失的是最关键的 **Agent 规划 + `export_records` + 当前工作簿多轮编辑 + Many2one 属性数据收集 + Oracle** 端到端场景。HVR-05 正好暴露该覆盖缺口。

## 8. 根因分类表

| 类别 | 判断 | 依据 |
|---|---|---|
| Agent 规划遗漏 | **已确认，直接原因** | 两次真实 Office 调用 `collections=[]`；新增列第一次指向关系字段，第二次只是计算列；关系计数/关系对始终为 0。 |
| Retriever / Collector 能力缺陷 | **本次未证实** | Collector 明确接受 Many2one，并以目标 ID 批量读取关联模型字段；自动化有 Many2one relation pair 断言。 |
| 工具描述缺陷 | **已确认的促成缺口** | Schema 没有 collection 字段说明；Prompt 未明确 M2O 目标属性取值须建立 collection，关系指引偏向 x2many 明细。 |
| 数据交付缺陷 | **未证实** | 交付层投影的是 Collector 已收集数据；空关系集源自空计划。handoff SHA 独立变化，Provider 也成功返回了 v1117。 |
| 验证机制缺陷 | **未发现错误判定** | 候选被标为 `INSUFFICIENT_EVIDENCE`，而不是 VERIFIED；未声称结果正确。缺少的是 Agent 对输入依赖的计划表达，不是验证器误算。 |
| 实际 XLSX 两列值 | **UNKNOWN** | 为遵守浏览器安全限制，没有通过其他途径获取或读取 Candidate v1117 文件。 |

## 9. 最小通用修复建议（仅建议，未实施）

1. **补足现有 Office Tool Schema 描述**：在 `collections` / `relation_field` / `relation_model` / `fields` 上说明，集合可表示所有受支持的直接关系；当输出需要 Many2one 目标记录的属性而非仅显示名时，必须显式收集目标模型及所需字段。注明 Many2one 的 `inverse_field` 应为空。
2. **补足现有 Agent 规划指引**：对用户要求的每个输出列，先识别其数据来源是根字段、关联记录字段还是计算结果。若来自关联记录，即使最终每个根记录仍只占一行，也须先通过 `describe` 确认关系目标字段，再在 `collections` 声明关系和目标字段；计算列必须能指向实际已交付的数据集。新轮次只增加输出列时，仍要为新增列补齐所需数据依赖，并保留当前工作簿的既有列和记录范围。
3. **增加针对性自动化 / Agent 回归**：以任意合成根记录及 Many2one 目标记录构造多轮任务，检查 Agent Office 参数含相应 collection、Collector 关系数与 Oracle 相符、每个根 identity 仍唯一、原有字段值保持、派生值与目标记录字段一致。测试应区分 Agent 未发 collection、Collector 执行失败和 Provider 文件输出错误。
4. **保持现有验证及权限边界**：不增加专用工具、关系模型或业务规则；不让 Collector 自动猜测未请求字段；不绕过 ACL / Record Rules；不把 `INSUFFICIENT_EVIDENCE` 改为通过，也不新增本次未授权的硬阻断。

## 10. 证据限制与来源

- 运行事实：Thread 3307，Office Tool 调用消息 521116 / 521120；Candidate v1117；第二轮截图 `HVR05_09_round2_first_timeout.png`、`HVR05_10_round2_candidate.png`。
- 已在对话执行记录中确认两次 Office 请求均为 `collections=[]`。目前落盘截图对请求参数/回执有部分可见内容，但未包含完整 Retriever tool args/results；本报告对精确元数据返回内容标 `UNKNOWN`。
- 源码位置按当前工作树行号记录。该工作树存在其他未提交文件变更；本次 RCA 未修改代码，也未单独证明当前工作树每一行在 HVR 执行瞬间均已加载。因此，运行参数/计数以 Thread 回执为准，静态能力契约以所列源码为依据。
- 未通过浏览器安全边界读取或另行获取 v2 Candidate；未使用人工下载作为其他 RCA 项目的前置条件。

## 11. 获批修复后的复测补充（2026-11-26）

负责人批准按本 RCA 的最小方向修复：扩充现有 Office Tool Schema 和 Agent 数据依赖规划指引，并增加多轮新增关联字段回归；不新增工具、模型、校验门禁或业务专用逻辑，不改 Collector / Office 验证实现。

### 实施与自动化回归

- `office_engine_m3/models/llm_tool.py`：为现有 `collections` 及关联参数说明用途和适用范围。Many2one 目标属性须通过 collection 指定 `relation_field`、`relation_model`、`fields`，而不是把关系 ID/显示值当成目标属性。
- `office_engine_m3/models/llm_thread.py`：为每次 `export_records` 加入通用数据依赖核对。当前轮新增列也必须追溯其原始字段和关联数据；仍保持根记录一行时，表格仍可用 root source，相关数据通过 collections 提供。
- `office_engine_m3/tests/test_silent_retrieval.py`：新增多轮新增关联字段上下文回归，并断言 Schema/规划指引不硬编码业务模型。
- 模块版本为 `18.0.7.0.21`。`office_engine_m3` 自动化套件最终结果为 **0 failed、0 errors，86 tests**。日志：`HVR05_00_regression_m3_86tests.log`，SHA-256 `62aeecb4df2a617af0a32fa87034d5f44c2ff950d491c97c251bd9c1fa34910e`。

### 真实 Provider 第二轮复测

Thread 3307 中的最终真实 Office 调用为 `call_TjpjD3UbO6Ockb8PaLZs67wl`。此前两次尝试仍为 `collections=[]`；载入版本 `18.0.7.0.21` 后，Provider 自主构造了 Many2one collection：关联订单上的入库单，读取其状态与完成日期；主表仍是一单一行。Tool 回执显示 225 条 root 记录、224 条关联记录及 224 组 parent relation pair，正好对应 ORM Oracle 的 225 个订单中 1 个没有关联入库单。

该调用保留第一轮范围：HOYMILES 项目、2026-06-01 至 2026-09-30、已确认、入库单；Domain 还明确包含 `type=inbound`。Provider 输入 SHA 与第一版已下载工作簿 SHA 相同：`970aaa90c223f64066d0bee8e1f7d76ea367db21a390a32c2036cf0afe3e1224`；候选版本 1187 的 source count 为 225。Independent ORM Oracle 仍为 225 条，record ID 集合摘要为 `27b106efe9f4fa8fea4aa0139120415cb4475dd125d309b4a437b0e7481623d0`。订单范围没有发生变化。

Odoo UI 对候选 v1187 执行 Accept（`call_EjSr0coynykOzJHERDFvb4p1`）及 Finalize（`call_EPMOePEejtzLxIFJiFUiuvr8`），随后使用附件卡片的原生 Download 控件取得 XLSX；没有通过 ORM 或替代地址读取文件。候选 SHA 与实际下载 SHA 一致：`14eb1fe33010ef2ff7ba601a6f01ee9a4fca7f2b43a64b9467544fab58404629`。工作簿为 225 行、225 个唯一 identity；与 v1 对照，订单编号、Ref、订单日期、托盘数量四列逐行完全相同，ID 无缺漏、重复或新增。独立 ORM Oracle 进一步核对：四个基础字段 0 差异；关联完成状态为 217“是”及 8“否”，与 217 个 done 和 8 个非 done / 缺失关联一致；217 个完成日期均与 `date_done` 日期匹配。

实际文件表头写为“入库单完成日期”，而原任务措辞为“入库单生效日期”；数据值对应用户后续确认的完成日期口径。该标签差异保留记录，不将其隐去。Office 自身仍返回 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`（理由为 `semantic_transform` 无独立验证规则）；这没有被改成 VERIFIED。实际下载件已由独立 ORM Oracle 完成上述逐项核对。

证据：`HVR05_11_round2_candidate1187_result.png`、`HVR05_11_round2_thread3307_snapshot.txt`、`HVR05_12_round2_finalized_downloaded.png`、`HVR05_12_round2_finalized_thread3307_snapshot.txt`、`HVR05_12_round2_v1187_download.xlsx`、`HVR05_12_round2_oracle_comparison.json`。

### 第三轮进度

2026-11-26 14:49（UI 本地时间），同一 Thread 3307 发出第三轮新增“目标货位”的用户请求。Agent 识别出“入库单级目标位置”和“入库明细行目标位置”两种不同业务口径并请求澄清；尚未调用 Retriever 或 Office。此项等待负责人业务选择，因此第三轮尚未执行，不能将 HVR-05 整体标记完成。澄清现场见 `HVR05_13_round3_business_clarification.png` 和 `HVR05_13_round3_thread3307_pending.txt`。

