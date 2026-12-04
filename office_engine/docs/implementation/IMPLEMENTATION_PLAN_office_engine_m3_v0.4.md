# Office Engine M3 Implementation Plan v0.4

| 项目 | 内容 |
|---|---|
| 文档编号 | PLAN-OFFICE-ENGINE-M3 |
| 版本 | v0.4 |
| 状态 | FROZEN WITH OPEN ITEMS |
| 基线 | M3 TDD v0.8（TDD-M3-005）；M2 冻结业务及技术基线继续有效 |
| 冻结记录 | PLAN-M3-004 |
| 项目 | odoo18e_llm / office_engine |
| 日期 | 2026-11-27 |
| 实施授权 | 仅 CC-M3-05 获准实施；本计划本身不授权其他 CC、Provider 调用、数据库操作、Git 或发布 |

## 1. 修订目的

v0.4 是对 v0.3 冻结计划的版本化增补，不覆盖历史版本，也不改变已关闭 CC 的结论。它纳入负责人已批准的根记录中心嵌套 JSON 数据交付决策，明确 Collector、Data Handoff、Hosted Code Interpreter 和既有 receipt 的分工，并把 CC-M3-05 列为当前独立实施范围。

本次不增加新技术路线、不重跑 A/B TV、不增加业务限制或校验门禁。两轮 A/B TV 的结论与样本限制保留在原始报告中。

## 2. 项目目标与边界

M3 让用户以自然语言请求 Odoo 数据导出，并通过 M2 Route B 取得任务适配的 Excel Candidate。Agent 理解业务意图，决定模型、字段、业务范围、显式关联关系及输出计划。确定性程序只在当前用户权限下读取和完整分页、批量读取已声明关联、组装数据并核对客观获取与交付事实。Hosted Code Interpreter 负责 Excel 内容生成、修改、业务计算、汇总和语义分析。

继续复用现有 Retriever、单一 Office Tool、M2 Route B、Responses Adapter、Candidate / Accept / Reject / Current / Finalize 生命周期和现有版本 SHA 机制。不得开发本地 Excel Writer、业务规划器、报表引擎或业务计算器；不新增 Tool、数据模型或并行生产交付路线。

### 2.1 CC-M3-05职责边界

| 组件 | 负责事项 | 不负责事项 |
|---|---|---|
| Agent | 理解任务并提交 root 查询、显式关系边、字段及输出表计划；按新发现的信息动态调整 | 本地程序不得代替 Agent 规划业务条件或补全未声明关系 |
| Dataset Collector | 唯一执行 Odoo ORM 读取、分页、批量关联读取、权限内身份 / parent-child pair 核对、嵌套节点组装、canonical JSON 序列化和源数据摘要 | 不做业务规划、名称匹配、聚合、公式计算或 Excel 生成 |
| Data Handoff | 校验 Collector payload 字节长度和 SHA；以完全相同字节构造唯一 dataset.json 文件输入 | 不读取 ORM、不遍历 / 重组关系、不创建 envelope、不生成 flat mirror、不重新序列化 payload |
| Responses Adapter / Hosted Code Interpreter | 沿用 input_files → Files API → container.file_ids；由 Hosted CI 读取数据并生成或修改 XLSX | 不访问 Odoo 凭据、ORM、数据库或本地路径 |
| 既有输出验证及 receipt | 记录可客观核对的数据获取、关系身份、交付字节、工作簿文件及 Candidate 版本事实；沿用现有验证等级 | 不判断用户业务范围是否正确、不重新计算业务结果、不新增业务正确性门禁 |

Collector 和 Handoff 不得各自保存一份数据组装结果。Collector payload 就是挂载文件的原始内容；receipt 是紧凑摘要，不是业务数据副本。

## 3. 多层关系计划与 JSON 契约

权威接口定义见 M3 TDD v0.8 §5.2 API-HANDOFF-001。CC-M3-05 按以下契约实施：

- 复用现有 office export_records collections 数组，不增加公开工具或 action。
- 每条关系边含唯一 key、可选 parent_key、relation_field、relation_model、inverse_field、fields 和 order。
- parent_key 缺省、null 或空字符串按 root 处理。非空值须引用已先行声明的 root 或关系边；边按拓扑顺序声明。无效引用、字段、关系类型、comodel 或 One2many inverse 在业务记录查询前按现有错误方式拒绝。
- 支持 Many2one、One2many、Many2many 及其多层组合。只读取 Agent 明确声明的边，不自动递归扩展。
- 每个嵌套节点为 id、fields、relations；id 不重复放进 fields。Many2one 使用节点或 null，x2many 使用数组或空数组。
- 顶层 relations 是按计划顺序排列的边描述数组，记录字段、父边、关系类型、模型、选取字段、唯一 child identity 数及唯一 parent-child pair 数；不保留整批平铺 records / pairs。
- 多个父记录共享同一 child 时，每条实际父子关系都保留；嵌套子边通过直接父节点的身份关联。
- Odoo 查询始终使用当前用户 ORM 环境，不使用 sudo。仅 Collector 执行查询和组装；Data Handoff 原样传递单一 UTF-8 canonical JSON bytes。

文件格式版本为 office.export.dataset.v2。持久化沿用现有 office.workbook.version.data_integrity_receipt_json，receipt 格式为 office.data-handoff-receipt.v4；不得新增模型、状态或完整性类别。

## 4. 客观完整性范围

CC-M3-05 的完整性核对限于可由系统直接证明的事实：

1. root ORM count 与实际读取数量、唯一记录 ID、分页终止及排序；
2. 每个已声明关系 edge 的可见 child identities、唯一 parent-child pairs、Many2one / inverse 关系值与收集结果一致；
3. nested JSON 的 root / edge 计数和摘要与 Collector 读取集一致；
4. Handoff payload 长度 / SHA 与 dataset.json 实际传递字节相同；
5. Provider 输出文件、Candidate 文件、既有 SHA 与版本绑定按原契约一致。

source receipt 的 root identity 摘要按稳定 root 排序保存；每条 edge 摘要分别保存唯一 child identity 和排序后的唯一 parent-child pairs。handoff record_count 沿用 root_count 加各 edge record_count 之和，按边计数，不做跨 edge 全局去重。

上述事实不证明 Agent 选对业务模型、业务条件或字段含义，不证明 Excel 汇总 / 公式 / 语义结果正确，也不证明 Accept 时源数据仍是最新。源数据新鲜度与获取完整性继续分别记录。不得借本 CC 扩大输出验证器对业务语义的判断职责或新增阻断；沿用当前 Candidate、验证状态和用户确认机制。

## 5. CC-M3-05执行计划与验收

CC-M3-05 v0.2 冻结并获负责人实施授权。只使用已配置开发环境数据库 odoo18e_llm，不新建数据库、不访问生产环境。合成记录通过事务回滚或受控清理；真实 Provider 组件集成只提交合成数据。CC 不做 UI HVR；最终自然语言业务验收归 CC-M4-05。

| 顺序 | 工作 | 验收依据 |
|---|---|---|
| 1 | 更新同一 Office Tool collection Schema 和规划指引 | 旧 root-only 调用兼容；多层边明确声明；schema / Tool 执行校验 |
| 2 | 扩展 Collector，对显式混合关系图批量读取并组装 dataset.v2 | root 与每 edge identities / pairs / values 对照独立 ORM Oracle；无未声明关系读取；权限不提升 |
| 3 | 精简 Handoff，原样挂载 canonical payload | payload 与唯一 dataset.json 字节、长度、SHA 一致；不再生成完整重复 projection |
| 4 | 复用并更新现有 receipt | root 与 edge 客观 counts / digests、handoff SHA、Candidate 输出 SHA 和原验证等级一致 |
| 5 | 真实 Provider / Hosted CI 组件集成 | 合成多层混合 JSON 由 CI 实际读取并生成 XLSX；Oracle 核验声明范围内的身份 / 字段 / 关系及测试任务结果；记录请求关联、CI 执行代码、Token、调用数、耗时、输出 SHA 和清理结果 |
| 6 | 受影响回归与报告 | M2 Route B create/edit、M3 root-only / one-hop 和 Candidate 生命周期的相关回归；按实际运行范围更新 IHR、ATR、Final Report |

强制用例仍按 CC-M3-05 v0.2 中 CC-TEST-001～011 判定。失败项保留原始证据；仅修复本 CC 内确认的缺陷并复测受影响范围。Provider 组件集成 PASS 不代表 Agent 自主规划或 HVR PASS。

## 6. 阶段状态与依赖

| CC | 状态 | 说明 |
|---|---|---|
| CC-M3-01 Retriever Enhancement | CLOSED | 按其最终报告和关闭记录；不在本 CC 重做 |
| CC-M3-02 Complete Data → Office | CLOSED | 按其最终报告和关闭记录；本 CC 不重跑已通过用例 |
| CC-M3-03 Silent Retrieval + Final HVR | CLOSED | 按其最终报告和关闭记录 |
| CC-M3-04 JSON file handoff defect fix | 负责人评审状态以该 CC 的当前 FR 为准 | 本计划不自行改写其关闭状态或历史证据 |
| CC-M3-05 嵌套 JSON 数据交付 | FROZEN；实施授权已记录；验收执行中 | 本 CC 以自动化和真实 Provider 组件集成为准；不另建 CC |
| CC-M4-05 最终集成与 UI HVR | 后续业务验收 | 包括需要真实 UI 的端到端 HVR；不由本 CC 代验 |

TDD v0.8 继承的其他 OPEN 项维持原状态。它们不自动成为 CC-M3-05 的新增范围；本 CC 仅按已冻结的关系图、文件交付和验收契约完成工作。

## 7. 环境、安全与回滚

- 测试前核实 Odoo 进程及配置只指向现有开发库 odoo18e_llm；禁止创建数据库和连接生产环境。
- 业务查询与关系读取不使用 sudo，遵守当前用户 ACL / Record Rules。
- Provider 组件测试只使用合成记录和合成数据文件；不得将真实业务记录加入 Provider 测试。
- 不写日志或长期保存完整业务 payload；证据按 CC 规定脱敏并记录摘要。
- 回滚仅恢复本 CC 代码以停止写入 dataset.v2；不修改历史 Candidate、附件、版本、receipt 或 M2 行为。
- 不执行 Git 提交、推送、部署或发布，除非后续另有明确指令。

## 8. 完成与追溯

CC-M3-05 的完成条件：CC-TEST-001～011 均有实际状态和证据；强制自动化、受影响回归和真实 Provider 组件集成满足冻结契约；IHR、ATR、Final Report 与原始证据一致；提交负责人关闭评审。Agent 真实 UI 业务验收继续由 CC-M4-05 承担。

追溯：M3 TDD v0.8 §§5.2、6.1～6.4、14.3、18；CC-M3-05 v0.2 CC-CHANGE-001～005、CC-PRESERVE-001～007；A/B 证据见 TV_Data_Handoff_AB_20261126.md 与 TV_Data_Handoff_AB_20261126_Round2.md。未直接覆盖的旧测试仍按各自原始状态记录。

## 9. 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.3 | 2026-11-13 | FROZEN WITH OPEN ITEMS | 原始三 CC 计划，历史文件保留 |
| v0.4 | 2026-11-27 | FROZEN WITH OPEN ITEMS | 基于冻结 TDD v0.8，记录 CC 状态与 CC-M3-05 嵌套 JSON 范围、职责、receipt 和实施授权；不改变已关闭 CC 结论 |
