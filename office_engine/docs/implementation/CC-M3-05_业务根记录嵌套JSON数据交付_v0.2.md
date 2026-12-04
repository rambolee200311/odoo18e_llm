# CC-M3-05 — 业务根记录嵌套 JSON 数据交付 v0.2

| 字段 | 值 |
|---|---|
| 状态 | CLOSED — 负责人已通过关闭评审；冻结基线 TDD v0.8 / Plan v0.4 保持不变 |
| 模块 | odoo18e_llm / office_engine_m3 |
| 目标 | 复用现有 Collector 获取权限内完整数据和显式关联，并唯一组装业务根记录中心嵌套 JSON；沿用现有 Route B 文件输入和 receipt，消除重复数据投影 |
| 日期 | 2026-11-27 |
| 冻结记录 | CC-M3-05-001 |
| 实施范围 | 本地 office_engine_m3 代码、相关测试、现有开发库 odoo18e_llm 上的合成数据验证，以及真实 Provider / Hosted CI 组件集成 |
| 排除范围 | 新数据库、生产环境、Git 提交 / 推送、UI HVR、M4 HVR、M2/M3 冻结契约之外的改造 |

本 CC 不改变两轮 A/B TV 的结论，不重跑技术路线 TV。业务 UI HVR 由 CC-M4-05 执行。

## 1. 目标与职责边界

负责人已批准以通用根记录中心嵌套 JSON 作为唯一 Provider 数据交付结构。实施只将该设计落实到现有 Tool Schema、Collector、Data Handoff、Responses Adapter 输入和既有 receipt。

| 组件 | 本 CC 职责 | 本 CC 不要求 |
|---|---|---|
| Agent | 决定 root、用户条件、输出字段、关系边、表格与计算计划；以关系元数据建立依赖 | 本地业务规划器不得代替 Agent 选择模型、字段、业务范围或关系 |
| Dataset Collector | 唯一执行当前用户 ORM 读取、完整分页、批量关联读取、身份 / pair 核对、嵌套组装、规范序列化并生成客观摘要 | 不解释业务语义，不推导未声明关系，不计算聚合，不生成或修补 XLSX |
| Data Handoff | 核对 Collector payload 长度及 SHA；把完全相同的 bytes 包装为 dataset.json 文件输入 | 不重复 ORM 读取、解析关系图、重新组装 / 序列化、制造 envelope、flat records / pairs 或完整副本 |
| Responses Adapter / Hosted CI | 继续使用现有 input_files、Files API 和 container.file_ids；Hosted CI 读取数据并创建 / 修改 XLSX | 不接触 Odoo 凭据、数据库或 ORM |
| 既有输出验证与 receipt | 保存客观获取、传递、文件和版本事实，沿用当前验证语义 | 不重新判断业务范围、重算业务结果或新增业务正确性门禁 |

## 2. 上游基线与决策

| 基线 | 状态与约束 |
|---|---|
| M3 TDD v0.8 / TDD-M3-005 | 当前冻结技术基线；继承的 OPEN 状态保持原义 |
| M3 Implementation Plan v0.4 / PLAN-M3-004 | 当前冻结计划；CC-M3-05 是唯一本计划本轮获准实施范围 |
| M2 SRS / TDD | 保持 Route B、文件安全、Candidate / Accept / Reject / Current / Finalize、版本与 SHA 既有契约 |
| CC-M3-01/02/03 | 已关闭，沿用既有报告；不在本 CC 重做其完整验收 |
| CC-M3-04 | 状态按其现行 Final Report 和授权记录，不由本 CC 改写 |
| A/B TV 两轮 | 已由负责人接受；原始输入、Hosted CI 代码、XLSX、Oracle、token 和时延证据保留于两份 TV 报告；不再开展对比试验 |
| CC-M4-05 | 负责真实 UI Agent 业务 HVR；本 CC 不执行 UI HVR |

两轮 A/B TV 共使用相同任务 / 数据集各执行三次。第一轮六次数据结果通过 Oracle；第二轮基于 225 个业务根记录和 4,547 条关系明细，A/B 六次均逐根记录通过 Oracle。B 路线在该样本中 JSON、平均输入 token 和 CI 调用数更低；端到端耗时样本仅三次且区间重叠，不能作为普遍性能保证。具体数字与限制以原 TV 报告为准。

## 3. 范围冻结

### 3.1 范围内

1. 在现有 office export_records collections 中表达唯一 key、parent_key、relation_field、relation_model、inverse_field、fields 和 order。
2. 支持 Many2one、One2many、Many2many 及多层混合关系；关系边按拓扑顺序显式声明，子边只能引用 root 或先前 edge。
3. Collector 在当前用户 ORM 环境下完整分页、批量读取、按真实身份核验并组装单份嵌套 JSON。
4. Handoff 复用现有 supplemental file 通道；只校验 Collector payload 的 bytes/SHA 并传递同一 payload，不产生数据副本。
5. 调整现有 receipt 的 root / edge 客观计数和 identity / pair digest 表达；复用现有字段及 schema，不新增业务模型、状态或验证类别。
6. 更新已有 Tool Schema 和 Agent 规划指引，说明关系边、直接父节点、字段依赖与适用场景。
7. 自动化测试、受影响 M2/M3 回归及真实 Provider / Hosted CI 组件集成；使用合成数据和独立 Oracle。
8. 更新 IHR、ATR、Final Report 和实际证据；提交负责人关闭评审。

### 3.2 范围外

- 新 Tool、action、业务模型、持久化关系模型或第二套生产数据交付路线。
- 本地 Excel Writer、业务规划器、公式 / 报表计算器或语义验证器。
- 修改 Retriever 的公开查询语义、用户查询范围、ACL / Record Rules、Route B、Candidate 生命周期、现有确认机制或其版本 SHA 契约。
- 根据显示名称猜配关联；静默截断；新增业务限制、审批、用户确认或完整性门禁。
- 重做 A/B TV、真实 UI HVR 或 M4 HVR。
- 修改上游 odoo-llm 公共接口，或混入本 CC 以外的工作区改动。

## 4. 精确数据计划与嵌套数据契约

本节与 TDD v0.8 §5.2 API-HANDOFF-001 对齐；TDD 是完整字段语义的唯一技术事实来源。

### 4.1 关系计划

collections 为有序 edge 数组。旧的一层计划不提供 parent_key 时仍以 root 为直接父节点。parent_key 缺失、null 或空字符串规范为 root；其他非字符串无效；非空值必须命中先前声明的 root / edge key。relation_field 必须是直接 parent model 的受支持关系字段；relation_model 必须与 Registry comodel 一致。One2many inverse_field 必须与 Registry inverse_name 一致，其他关系不接受 inverse_field。Collector 只校验并执行已提交计划，不自动补关系。

字段验证基于父边对应模型；表格 source 指向 root 或 edge，parent.<field> 指向当前 edge 的直接父节点所选字段。Collector 内部将后续 edge 查询必需的关系字段加入 ORM 查询，但不把未声明字段自动纳入对用户输出字段。

### 4.2 JSON payload

唯一数据文件的 UTF-8 内容为规范 JSON，schema_version 为 office.export.dataset.v2：

- 顶层包含 schema_version、root、relations、tables、verification_profile。
- root 包含 model、fields、record_count、records。
- 每个 root / relation 节点形状为 id、fields、relations；id 独立保存，不在 fields 中重复。
- Many2one 嵌套为单节点或 null；One2many / Many2many 为节点数组，空关系为 []。
- 顶层 relations 是与 collections 顺序一致的 edge metadata 数组，含 key、parent_key、relation_field、relation_type、relation_model、inverse_field、fields、record_count、pair_count；不含整批 flat records / pairs。
- Many2many child 如连接多个 parent，在每个实际 parent 的嵌套关系下保留该 edge；不得全局去重掉 parent-child 关系。
- Collector 的 canonical payload bytes 直接构成 dataset.json 文件内容。Data Handoff 不解析、变换或再次 JSON 编码。

edge record_count 是该 edge 的唯一 child identity 数；pair_count 是该 edge 唯一 parent-child identity pair 数。root identity digest 按稳定 root 查询顺序计算；edge identity digest 对 unique child IDs 排序后计算；edge pair digest 对 unique parent-child ID pairs 排序后计算。总 handoff record_count 采用 root_count 加每个 edge record_count 之和，不跨 edge 全局去重。计算方式与代码及 TDD v0.8 一致。

## 5. Receipt 与完整性边界

沿用 office.workbook.version.data_integrity_receipt_json 中的 office.data-handoff-receipt.v4：

- source 保存 query_sha256、root_count、collected_count、root identity_sha256、relation_pair_count、relations 总摘要、security_scope_sha256；每个 relations[key] 保存 parent_key、relation_field、relation_type、relation_model、record_count、pair_count、identity_sha256 和 pair_sha256。
- handoff 保存 profile、payload bytes/SHA、总 record_count、Provider 文件名、文件 bytes/SHA、payload_file_bytes_identical、Provider input SHA、指令 SHA 和指令字节数。
- workbook 沿用已有 verification profile、integrity_validation、task_computation、semantic_verification、task_verification_result、verified_scope、unverified_scope、expected_records、matched_records、projection。
- collection_window、freshness、candidate_version_id、output_sha256 继续沿用已有字段。

receipt 只证明已声明计划和当前用户权限范围内可客观核对的数据获取与交付事实，包括 root / edge identities、parent-child pairs、payload 与挂载文件 bytes/SHA 以及 Candidate 输出 SHA。它不证明业务范围或字段语义选择正确，不重算聚合或公式，不替代用户业务判断，也不证明 Accept 时源数据仍为最新。现有输出验证器的职责不因本 CC 扩大；不增加状态、业务规则或门禁。

## 6. 既有行为和安全约束

| 项 | 保持要求 |
|---|---|
| Office Tool | 单一 office Tool 与既有 export_records action |
| M2 Route B | 不带 M3 dataset 文件的原有 create / edit 调用形状和行为不变 |
| M2 生命周期 | Candidate、Accept、Reject、Current、Finalize、附件、版本、SHA 语义不变 |
| 权限 | root 与每层关系读取均由当前用户 ORM 执行；不使用 sudo |
| 收集 | 保持既有分页、稳定排序、资源界限及错误行为；不静默截断 |
| 新鲜度 | completeness 与 freshness 分开；不默认 Accept 前全量重查 |
| 内容生成 | Hosted Code Interpreter 仍生成或修改 Excel；不添加本地内容生成器 |

## 7. 允许变更文件

| 路径 | 允许变更 |
|---|---|
| office_engine_m3/models/llm_tool.py | 仅扩展现有 export_records collections Schema |
| office_engine_m3/models/llm_thread.py | 仅更新现有 Agent 规划指引和关系依赖说明 |
| office_engine_m3/services/dataset_collector.py | 显式关系图完整收集及嵌套 payload 组装 |
| office_engine_m3/services/data_handoff.py | payload 摘要核验及原样文件传递；移除重复 projection |
| office_engine_m3/services/export_orchestrator.py | 现有 collector / handoff / receipt 接线，不改生命周期 |
| office_engine_m3/tests/test_export.py 及必要测试 | 通用关系组合、receipt、回归与失败证据 |
| office_engine_m3/__manifest__.py | 若模块变更需要，递增现有模块版本 |
| 本 CC IHR / ATR / FR 和证据 | 记录实际验证结果 |

不得覆盖或整理无关改动。超出清单先提交范围影响，不扩展实现。

## 8. 强制测试与完成标准

下表保留 v0.1 已确定的 CC-TEST-001～011 验收范围；未执行项保持 NOT RUN，不可按设计或模拟结果记为通过。

| ID | 验收目标 | 通过条件 |
|---|---|---|
| CC-TEST-001 | Schema 与兼容性 | 旧一层调用等价；无效 parent / field / comodel / inverse / key / graph 在业务记录查询前按既有错误语义拒绝 |
| CC-TEST-002 | Many2one | 单对象按 ID 嵌套，空关系为 null，不用显示名称代替身份 |
| CC-TEST-003 | One2many | 按 Registry inverse 分组；覆盖空集合、多子项和正确父子身份 |
| CC-TEST-004 | Many2many | 所有父子关系边保留；共享 child 不因全局 ID 去重而丢失关联 |
| CC-TEST-005 | 多层混合 | 合成三层以上混合关系；只读取显式计划边 |
| CC-TEST-006 | 分页 / 批量 | root 与关系跨页完整；稳定排序、identity / edges 核对；不逐父 N+1 |
| CC-TEST-007 | 权限 | 普通测试用户各层 ORM 查询均不 sudo；不可见数据不被提权读取 |
| CC-TEST-008 | 单份 handoff | JSON 可解析；不附加 provider_projection 或 flat 镜像；共享关系保留；文件 bytes/SHA 与 Collector payload 完全一致 |
| CC-TEST-009 | 完整性故障 | 查询失败、身份 / 计数不符或摘要错误沿用既有失败处理，不创建完整 Candidate、不推进 Current |
| CC-TEST-010 | 真实 Provider 组件集成 | Hosted CI 实际读取合成 nested JSON 并生成 XLSX；独立 Oracle 核验本测试声明的 identities、字段、关系和任务结果；保存请求关联、CI 执行代码、token、调用数、耗时、XLSX SHA 和资源清理证据 |
| CC-TEST-011 | 受影响回归 | M2 Route B create/edit、旧 root-only / one-hop M3 export、文件传输和 Candidate 生命周期的受影响测试通过；准确列出运行和未运行项 |

Provider / 模型按 CC 授权使用；不得把 Oracle 结果注入 Agent。真实 Provider 组件集成通过不等于 Agent 自主规划通过，也不等于 UI HVR 通过。

## 9. 执行边界、报告及回滚

- 仅使用现有开发库 odoo18e_llm；不得新建数据库或访问生产环境。
- 合成业务数据通过 Odoo 测试事务回滚或可验证清理；真实 Provider 仅接收合成 payload。
- 完成自动化、受影响 M2/M3 回归及真实 Provider 组件集成后，更新 IHR、ATR、FR 和证据，提交负责人关闭评审。
- 单项失败不阻断独立测试；只修复本 CC 范围内已证实缺陷，并按影响面补测。
- 代码回滚停止写入 dataset.v2；不迁移、删除或重写历史 Candidate、附件、版本或 receipt。
- 本 CC 授权不包括 UI HVR、Git 操作、部署和发布。

## 10. 设计宪法自检

P01–P03：只实现已批准的数据交付结构，业务决定仍由用户控制。P04–P05：只保留现有安全、技术完整性和用户确认机制，不新增业务限制。P06：技术轨迹保存在工程证据而非业务答复。P07：本地确定性代码获取并结构化数据，Hosted CI 执行业务计算和 Excel 生产。P08–P09：采用两轮 A/B TV 支持且已批准的路线，不重复比较，组件集成仍按真实结果验收。

## 11. 版本历史

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-26 | Draft — 原则评审通过 | 首版草案；保留原文作为历史记录 |
| v0.2 | 2026-11-27 | CLOSED — 负责人批准关闭 | 对齐 TDD v0.8 / Plan v0.4；明确 Collector / Handoff 分工、parent_key、嵌套 JSON v2、receipt v4 与客观完整性边界；验收范围和测试 ID 保持不变；实施授权见 CC-M3-05-001；关闭批准见 CC-M3-05-002 |
