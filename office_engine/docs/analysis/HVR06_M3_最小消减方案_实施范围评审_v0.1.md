# HVR-06 / M3 本地验证最小消减方案

| 项目 | 内容 |
|---|---|
| 状态 | **实施范围评审稿；未授权编码** |
| 日期 | 2026-12-01 |
| 输入 | 用户批准的 M2/M3 验证路线复审方向、TV-HVR06-REL-MODEL-01 及既有 HVR-06 Oracle |
| 目标 | 降低 M3 输出布局和本地业务结果验证对交付的阻塞，同时保留必要的技术与安全保障 |
| 交付边界 | 仅提出最小实施范围；不改代码、Tool Schema、Prompt、TDD、Plan、业务数据或 HVR 结果 |

## 1. 负责人已批准的决策

1. 原 CC-M3-07 当前实施路线正式撤回；历史冻结文档保留，不得据此编码。
2. 批准消减 M3 非必要的本地业务验证机制：强制隐藏身份列、业务投影硬门禁、Collector 非必要的输出布局约束。
3. 必须继续保留 Odoo ACL / Record Rules、不使用 `sudo()`、声明数据源的完整分页与关系组装、handoff 文件字节完整性、输出文件有效性、附件权限、SHA、版本管理及用户确认。
4. Hosted CI audit 与 indeterminate 持久化暂缓，不作为 HVR-06 前置条件；本方案不创建对应工程项。
5. HVR-06 的业务任务、正确独立 Oracle 和最终验收标准保持原样。HVR 通过依据是 Agent 完成业务结果，不是本地验证器拒绝候选文件。

本次 TV 已完成，参见 [关系元数据表达与模型能力对照 TV](../verification/TV_HVR06_关系元数据与模型能力对照_20261201.md)。它没有支持更改 Retriever Schema 或更换模型作为当前修复；它也没有证明真实 Odoo Agent 已能完成 HVR-06。

## 2. 问题边界与设计证据

当前 `office` JSON Schema 已将 `tables`、`verification_profile` 定义为可空字段，但同时把它们列为必需属性；现有 Agent 指引又要求实际提交完整表计划与 profile。Collector 因而仍会拒绝 null，并根据表名、列来源、聚合配置验证输出布局。相应数据获取本身由 `source_query.fields` 和 `collections` 中的根字段、Domain、关系边、字段选择和排序驱动。代码位置：

- `office_engine/office_engine_m3/services/dataset_collector.py`：单根必填条件约第 192–195 行；表与列布局核验约第 311–379 行；多根必填条件约第 416–419 行。
- `office_engine/office_engine_m3/services/dataset_collector.py`：数据收集从规范化的根查询与 collection edge 出发，分页及完整性核对后序列化 roots envelope，约第 767–890 行。
- `office_engine/office_engine_m3/services/export_verification.py`：直接投影要求隐藏身份列并核对身份、行数及选择字段值，约第 267–328、331–375 行；`verify_export_workbook` 按 profile 执行业务投影/聚合检查，约第 675–806 行。
- `office_engine/office_engine_m3/services/export_orchestrator.py`：`ValidationError` 目前被转为 `export_integrity_failed` 并将 Candidate 置为 failed，约第 492–505 行。
- `office_engine/office_engine_m3/models/llm_tool.py`：`tables`、`verification_profile` 是 required-but-nullable 属性；可继续要求 Provider 按 strict schema 传键，但 export 请求可把两者设为 null。字段结构本身无需新增或重命名。
- `office_engine/office_engine_m3/models/llm_thread.py`：当前指引要求把所有 worksheet/聚合映射为 `tables` 并指定 profile；最小修改是删除这类“必须先完成本地输出计划”的要求，不追加新的规划规则。
- `office_engine/office_engine_m3/models/office_action.py`：保持显式 `action` 分发，包括原有 M2 `edit` 路由；`action=edit` 仍传 schema 所需的 null export 属性，不得改道。

这些业务输出检查可以发现错误候选，但不是所有结果都以相同方式阻断：`verify_export_workbook` 的 `MISMATCH` / `INSUFFICIENT_EVIDENCE` 会返回仍可审阅的 Candidate 及提示；直接投影中缺失隐藏身份列、行数或字段值不匹配等路径会抛出 `ValidationError`，再由 `export_orchestrator` 将版本置为 `failed`。本次最小范围重点是移除后者对交付的硬否决，不把所有差异状态错误描述成当前均不可接受。

这类业务输出检查不能修正 HVR-06 的关系计划遗漏。HVR-06 Thread 4340/v1474 的关系集合不完整，是上游 Agent 计划问题；独立多根 TV 在正确输入下三次生成业务结果并通过 Oracle。这两个事实说明：数据采集/交接完整性与最终业务输出正确性必须由不同证据回答。

## 3. 拟议最小实施范围

### 3.1 保留的硬性保障

| 能力 | 处理 |
|---|---|
| 当前 Odoo 用户身份、ACL、Record Rules、字段访问及公司隔离 | 原样保留，不使用 `sudo()` |
| Retriever 输出的模型、字段、Domain、排序、关系边和反向字段是否合法 | 保留。它们决定实际查询能否安全执行，不是 Excel 输出格式校验 |
| 对 Agent 已声明的根与关系计划执行数据读取 | 保留。Collector 不推断用户自然语言中的缺失关系 |
| 分页一致性、每页推进、根记录计数与身份摘要、关系记录/父子配对摘要 | 保留。仅证明已声明计划的数据获取与组装完整 |
| canonical nested JSON 文件字节、大小、SHA、Provider 文件引用及交付绑定 | 保留。内容必须与本地收集结果一致 |
| 生成文件类型、包结构、可读性、既有资源限制及附件权限 | 保留现有技术有效性检查；不得用业务列/行布局替代文件有效性判断 |
| 输入/输出 SHA、Candidate/Current 版本绑定、接受/拒绝、Finalize 和用户确认 | 保持 M2 原有生命周期与校验 |
| 显式 Office `action` 路由 | 保留；对 `action=edit` 的 HVR-04 回归继续有效 |

### 3.2 移出运行时不可绕过 Candidate 门禁的业务检查

1. XLSX 不必包含 `__office_root_key`、`__office_node_key`、`__office_record_id` 或 `__office_parent_id`。来源身份继续保留在 Collector 数据与现有 receipt 中供传输完整性诊断，不要求 Hosted CI 将内部身份列复制到工作簿。
2. 本地程序不再要求工作簿严格复现 Collector 输出字段、列顺序、每类记录行数或业务值；不因这些差异将 XLSX 判为无效文件并阻断 Candidate。
3. 本地程序不重新计算业务聚合，也不以公式结果、汇总值或语义转换结果是否等于本地 Oracle 决定 Candidate 能否交用户审阅。
4. `VERIFIED / MISMATCH / INSUFFICIENT_EVIDENCE` 这类业务结果判断不作为该导出路径的强制交付状态机。若现有报告或日志保留诊断内容，不得把“本地不能证明业务正确”表述为“文件无效”或拒绝用户确认。
5. Candidate 仅表示有一个通过既有安全和文件有效性检查、可交用户审阅的版本；不得据 Candidate 创建或文件可读宣称业务任务已正确完成。业务正确性由 Agent 自检及用户实际查看决定；开发 HVR 仍由独立 Oracle 验收。

该变化不会让 HVR-06 自动通过：若 Agent 漏掉必要关系并生成不正确工作簿，独立 Oracle 仍判 HVR 失败。调整仅避免服务端把业务正确性裁定权从用户/最终任务验收中拿走。

### 3.3 降低 Collector 的输出布局耦合

- 保留 `source_query` 或 `sources[]`、`collections`、字段选择、Domain、稳定排序和关系计划，因为它们直接决定要取得哪些数据。
- 现有 `tables` 与 `verification_profile` 不再是收集数据或生成 reviewable Candidate 的必填条件，也不再用于本地业务结果硬否决。
- 不改变现有 Tool Schema 的 key、类型、required 列表或 Strict Provider 契约：`tables` 与 `verification_profile` 仍是 required-but-nullable。`export_records` 可将二者设为 null；旧请求传入现有对象时继续解析。非 export 操作仍按 schema 传 null，并以显式 `action` 决定路由。
- 不要求 Agent 提交输出布局计划。若旧调用传入 `tables` / profile，可为 Hosted CI 保留为可选呈现提示，但不要求每个输出都先映射成表列，也不允许其不一致导致合法数据查询无法收集或 Candidate 不可审阅。
- 现有 `dataset.json` envelope 的版本和键集合不变；缺少布局计划时沿用既有 `tables`、`verification_profile` 键并写 null，不新增第二种 handoff 格式。
- Agent 指引只做减法：删除“每个 worksheet 必须有本地 table plan”“必须选 verification_profile”及依赖这些内容才能调用 Office 的要求；不叠加新的关系规划 Prompt，不触及数据依赖探索指引。
- 不新增 Tool、数据模型、字段族、聚合执行器、输出规划器或第二条 Handoff。既有嵌套 `dataset.json` 与 `container.file_ids` 文件交付方式不变。

实施时需先核对当前 Hosted CI instruction 如何使用 `tables` / `verification_profile`：若其目前被作为必填控制信息，应最小调整为“由用户任务指令决定工作簿布局”；不要构造新的报告 Schema。历史调用兼容与 HVR-04 显式 `edit` 路由必须回归。

## 4. 不在本次范围内

- 不修复或掩盖 Agent 关系探索规划缺口；不追加关系规划 Prompt，不新增业务模型/别名映射、关系遍历器或本地业务规划器。仅允许删除输出布局/profile 的强制指引。
- 不改变 `odoo_record_retriever` 的 Schema、执行语义或数据权限。
- 不修改 Collector 的分页、关系组装、嵌套 JSON 与 handoff 文件路线；不把数据完整性保障减弱为模型自述。
- 不修改 M2 文件校验、Candidate / Accept / Reject / Current / Finalize、SHA、确认、下载路径或 M2 原有技术安全保障。
- 不建设 Hosted CI audit、indeterminate 状态持久化、独立审计机制或本地 Excel Writer。
- 不改 HVR-06 用户要求、正确 Oracle、结果行数/字段/公式要求或最终人工验收标准；不重跑已完成的路线 TV。

## 5. 后续实施验收建议

若本范围评审通过，建议把实现压缩为一个有界的兼容性变更包。验收集中在边界差异，不增加新的业务验证机制：

1. 合法根查询和多层关系计划，在 `tables` / `verification_profile` 为 null 的情况下，仍使用当前用户权限完整分页并生成相同 roots 数据内容；既有 envelope 键集合不变。Oracle 对根/关系数量、身份集合、父子配对和 handoff SHA 做组件级核对。
2. 含辅助身份列、缺少辅助身份列、输出行数/业务值与独立 Oracle 不同但 XLSX 技术上有效的文件，都可进入同一 Candidate 审阅流程；任何场景都不自动标记 HVR PASS。
3. 空文件、损坏的 XLSX、越过既有文件/资源边界、权限错误、SHA/附件绑定不一致仍按现有技术机制阻止交付。
4. 带旧 `tables` / `verification_profile` 的单根与多根调用保持兼容；显式 `action=edit` 始终走 M2 edit 路由，不能被缺省或额外可空参数改写。
5. Candidate → Accept/Reject → Current → Finalize 状态与用户权限保持原契约；不会自动 Accept 或推进 Current。
6. 运行受影响的 M2/M3 定向回归；HVR-06 仍需使用真实 UI、真实 Provider 和同一正确 Oracle完成最终业务验收。业务错的候选仍为 HVR FAIL，即使系统允许用户审阅。

## 6. 风险及明确限制

- 移除本地业务差异硬门禁后，错误的 Agent 计划可能生成可审阅但不正确的工作簿。这是用户审阅路径的责任边界调整，不是业务正确性保证；Agent 及 HVR 仍必须对结果负责。
- 增强本地业务验证不会修复遗漏的查询关系，且当前正是避免把业务判定器继续扩大的原因。
- TV 证明当前 `fields[]` 格式在小型合成任务中能工作，不足以证明实际 Odoo Thread 稳定完成关系探索；该问题只能由正式 HVR 的业务结果揭示。
- `tables` / `verification_profile` 由必填降为可选后，旧 Hosted CI 指令与新请求需要一条最小兼容分支；实现设计不得借此改写多根数据 envelope。

## 7. 设计宪法核对

| 原则 | 本范围的约束 |
|---|---|
| P01 | 使有效结果可以进入用户审阅；HVR仍要求业务任务真正正确 |
| P02 | 以当前用户明确任务和范围为准，不以本地布局偏好替代 |
| P03 | 用户保留最终业务判断权；M2 用户确认机制原样保留 |
| P04 | 只保留权限、数据交接、文件有效性和版本确认所需硬约束 |
| P05 | 移除仅为本地业务正确性偏好设置的不可绕过门禁 |
| P06 | 日志保持工程可追溯，业务答复不输出内部验证器调试细节 |
| P07 | Collector确定性取数；Hosted CI的Python继续负责工作簿生成；不研究新本地 Writer |
| P08 | 元数据/模型TV已完成；不增加未被TV证明有效的格式或规划组件 |
| P09 | 结果不支持关系图格式或更换模型为既定修复；继续依赖实际业务结果而非路线自证 |

## 8. 评审请求

请审阅并确认以下实施边界：

1. `tables` 与 `verification_profile` 只从 Collector 的强制输出规划门槛降为可选、非阻断提示；`source_query` / `sources[]` 和 `collections` 继续完整、严格地驱动数据采集。
2. 去除 M3 本地业务投影/聚合验证对 Candidate 的硬否决；保留 XLSX 技术有效性、权限、安全、SHA、数据采集/交接完整性与 M2 生命周期。
3. 不改模型、Retriever Schema、Collector 数据结构和 HVR 标准；不追加关系规划 Prompt。仅删除现有指引中强制本地输出布局/profile 计划的要求。关系规划能力缺口留在 HVR-06 实际业务验收中观察。
4. Hosted CI audit 与 indeterminate 持久化继续暂缓。

本文件是实施范围评审稿，不构成 CC、不授权编码，也不宣称 HVR-06 通过。评审批准后再起草最小实施契约。

## 9. 依据

- [路线复审报告](HVR06_M2_M3_路线复审报告_20261201.md)
- [关系元数据表达与模型能力对照 TV](../verification/TV_HVR06_关系元数据与模型能力对照_20261201.md)
- [真实 Odoo Provider 关系探索 A/B](../verification/TV_M4_Relationship_Exploration_AB_20261201.md)
- [正确 HVR-06 多根嵌套 JSON Oracle TV](../verification/TV_MultiRoot_Nested_JSON_HVR06_20261127.md)
- `office_engine/office_engine_m3/services/dataset_collector.py`
- `office_engine/office_engine_m3/services/export_verification.py`
- `office_engine/office_engine_m3/services/export_orchestrator.py`
- `office_engine/office_engine_m3/models/office_action.py`
- `office_engine/office_engine_m2/services/workbook_version_service.py`
