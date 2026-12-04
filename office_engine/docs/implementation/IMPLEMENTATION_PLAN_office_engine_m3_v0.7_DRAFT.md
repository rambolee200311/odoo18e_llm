# Office Engine M3 Implementation Plan v0.7（Draft）

| 项目 | 内容 |
|---|---|
| 文档编号 | PLAN-OFFICE-ENGINE-M3 |
| 版本 | v0.7 |
| 状态 | DRAFT — 待负责人评审；不授权实施 |
| 基线 | M3 TDD v0.11 Draft（以 v0.10 Frozen 为历史基线）；M2 冻结业务及技术基线继续有效 |
| 冻结记录 | PLAN-M3-005；历史 v0.4 / PLAN-M3-004 保留 |
| 项目 | odoo18e_llm / office_engine |
| 日期 | 2026-12-01 |
| 实施授权 | 本 v0.7 为 Draft，不授权新实施；CC-M3-06 已关闭，其他授权只按原记录有效 |

> 本 Draft 保留 v0.6 计划正文及其历史授权记录；CC-M3-06 已关闭，其旧授权不构成当前待实施工作。本轮 §12 仅为 CC-M3-07 后续实施计划提案，不授权执行。

## 1. 修订目的

v0.6 是基于冻结 Plan v0.4 / TDD v0.8 的版本化更新，不覆盖历史版本或 CC-M3-05 关闭记录。它将冻结的 TDD v0.10 与 CC-M3-06 v0.2 纳入计划基线，并依据负责人已批准、经三次独立 Provider / Hosted CI / Oracle TV 支持的多根路线，授权 CC-M3-06 在冻结范围内实施。

不重跑已接受的同路线 TV，不新增业务限制或验证门禁。本 v0.6 为 FROZEN WITH OPEN ITEMS；实施仅限 CC-M3-06 v0.2，HVR-06 仍由 CC-M4-05 验收。

## 2. 项目目标与边界

M3 让用户以自然语言请求 Odoo 数据导出，并通过 M2 Route B 取得任务适配的 Excel Candidate。Agent 理解业务意图，决定模型、字段、业务范围、显式关联关系及输出计划。确定性程序只在当前用户权限下读取和完整分页、批量读取已声明关联、组装数据并核对客观获取与交付事实。Hosted Code Interpreter 负责 Excel 内容生成、修改、业务计算、汇总和语义分析。

继续复用现有 Retriever、单一 Office Tool、M2 Route B、Responses Adapter、Candidate / Accept / Reject / Current / Finalize 生命周期和现有版本 SHA 机制。CC-M3-06 只扩展该链路处理多根输入和来源身份，不新增 Tool、Odoo 业务模型、并行 Collector 或 Provider 数据文件路线。不得开发本地 Excel Writer、业务规划器、报表引擎或业务计算器。

### 2.1 CC-M3-05职责边界（已关闭的历史范围）

| 组件 | 负责事项 | 不负责事项 |
|---|---|---|
| Agent | 理解任务并提交 root 查询、显式关系边、字段及输出表计划；按新发现的信息动态调整 | 本地程序不得代替 Agent 规划业务条件或补全未声明关系 |
| Dataset Collector | 唯一执行 Odoo ORM 读取、分页、批量关联读取、权限内身份 / parent-child pair 核对、嵌套节点组装、canonical JSON 序列化和源数据摘要 | 不做业务规划、名称匹配、聚合、公式计算或 Excel 生成 |
| Data Handoff | 校验 Collector payload 字节长度和 SHA；以完全相同字节构造唯一 dataset.json 文件输入 | 不读取 ORM、不遍历 / 重组关系、不创建 envelope、不生成 flat mirror、不重新序列化 payload |
| Responses Adapter / Hosted Code Interpreter | 沿用 input_files → Files API → container.file_ids；由 Hosted CI 读取数据并生成或修改 XLSX | 不访问 Odoo 凭据、ORM、数据库或本地路径 |
| 既有输出验证及 receipt | 记录可客观核对的数据获取、关系身份、交付字节、工作簿文件及 Candidate 版本事实；沿用现有验证等级 | 不判断用户业务范围是否正确、不重新计算业务结果、不新增业务正确性门禁 |

Collector 和 Handoff 不得各自保存一份数据组装结果。Collector payload 就是挂载文件的原始内容；receipt 是紧凑摘要，不是业务数据副本。

以下 §3–§5 记录 v0.4 / CC-M3-05 的单根基线和已关闭范围，不代表重新实施授权。CC-M3-06 的冻结多根契约见 §10；遇到单根/多根契约表述差异时，§10 与冻结 TDD v0.10 §21 优先。

## 3. 多层关系计划与 JSON 契约

以下为 TDD v0.8 §5.2 / API-HANDOFF-001 中已关闭的 CC-M3-05 单根接口历史契约；新多根契约以本计划 §10 和 TDD v0.9 §21 为准。CC-M3-05 按以下契约实施：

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

## 5. CC-M3-05执行计划与验收（历史关闭范围）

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
| CC-M3-05 嵌套 JSON 数据交付 | CLOSED（负责人批准，FR-CC-M3-05） | 保留其单根嵌套 JSON 交付结论；不重开、不改写历史验收 |
| CC-M3-06 通用多根嵌套 JSON 数据交付 | FROZEN / 实施授权 | 实施 sources[] Tool 请求、roots[] envelope、receipt v5、仅适用于投影行的复合来源身份和总预算；自动化与真实 Provider 组件集成；HVR-06 留在 CC-M4-05 |
| CC-M4-05 最终集成与 UI HVR | 后续业务验收 | 包括需要真实 UI 的端到端 HVR；不由本 CC 代验 |

TDD v0.10 继承的既有 OPEN 项按各自证据状态维持，不因本 Plan 改变。CC-M3-05 已按 FR 关闭；CC-M3-06 是当前唯一获授权的 M3 实施范围。

## 7. 环境、安全与回滚

- 测试前核实 Odoo 进程及配置只指向现有开发库 odoo18e_llm；禁止创建数据库和连接生产环境。
- 业务查询与关系读取不使用 sudo，遵守当前用户 ACL / Record Rules。
- Provider 组件测试只使用合成记录和合成数据文件；不得将真实业务记录加入 Provider 测试。
- 不写日志或长期保存完整业务 payload；证据按 CC 规定脱敏并记录摘要。
- CC-M3-06 的回滚按冻结 CC 停止接收多根计划，并恢复上一冻结版本的单根输入契约；不保留并行处理实现，不修改既有 Candidate、附件、版本、receipt 或 M2 行为。
- 不执行 Git 提交、推送、部署或发布，除非后续另有明确指令。

## 8. 完成与追溯

CC-M3-05 的完成条件是已关闭范围的历史记录，关闭事实见 FR-CC-M3-05，不重新验收。CC-M3-06 的完成条件见冻结 v0.2：sources[] / roots[] 契约与旧单根兼容、独立分页与多层关系收集、单份 handoff、receipt v5 与 v4 读取兼容、projection 行复合身份、累计资源预算、显式 action 路由回归、自动化及真实 Provider / Hosted CI 组件集成均记录实际证据；更新 IHR、ATR、Final Report 后提交负责人验收。HVR-06 真实 UI 业务验收继续由 CC-M4-05 承担。

追溯：M3 TDD v0.8 §§5.2、6.1～6.4、14.3、18；CC-M3-05 v0.2 CC-CHANGE-001～005、CC-PRESERVE-001～007；A/B 证据见 TV_Data_Handoff_AB_20261126.md 与 TV_Data_Handoff_AB_20261126_Round2.md。未直接覆盖的旧测试仍按各自原始状态记录。

## 9. 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.3 | 2026-11-13 | FROZEN WITH OPEN ITEMS | 原始三 CC 计划，历史文件保留 |
| v0.4 | 2026-11-27 | FROZEN WITH OPEN ITEMS | 冻结历史基线；基于 TDD v0.8 和 CC-M3-05 单根嵌套 JSON 范围 |


## 10 CC-M3-06 多根数据交付计划（冻结）

### 10.1 实施目标与职责

本节适用于已冻结并获准实施的 CC-M3-06，取代前述 CC-M3-05 历史章节中任何将单根格式表述为当前多根接口的内容；它不改写 CC-M3-05 关闭记录。

在一个 export_records Tool 调用中提交多根计划；Tool 请求使用 sources[]，Provider Tool Schema 的 required 属性兼容细节以冻结 TDD v0.10 §21.2 / CC-M3-06 v0.2 §4 为准：旧请求使用 source_query 对象、原 collections、sources=null；多根请求使用 source_query=null、collections=[]、至少两个 sources。每根独立 ORM 查询、稳定分页及声明关系图收集。复用同一 Dataset Collector 作为唯一数据读取、关系组装及序列化组件，旧 source_query/collections 请求先规范化为一个 root plan，再进入同一处理链。Collector 只负责数据和关系结构；Hosted CI 负责跨根计算、分析和 Excel 生产。

Tool 请求以 sources[] 表达多根查询计划；Dataset Collector 将每项计划映射为 envelope 的 roots[]，并把唯一 workbook tables/output plan 放入一个 office.export.multi_root_dataset.v1 文件。表计划用 source_nodes[] 列出使用的 root_key + node_key，列用 source_refs[] 标出依赖字段。复用既有 Data Handoff、Responses Adapter、Files API 和 container.file_ids。Data Handoff 仅验证 Collector bytes/SHA 并原样传递，不重新组装或复制数据，不为每个根生成独立 Provider 数据文件。

### 10.2 receipt、预算与生命周期

- 新写入沿用 version receipt 字段，采用 office.data-handoff-receipt.v5；既有 v4 保持原样、可读，不迁移。
- Root、edge 和 parent-child 身份使用复合 root/model/key/id。receipt 记录逐根及累计的 count、page、identity/pair digest、文件 bytes/SHA。
- 每次 export 的当前 root、relation、handoff、Provider input、wall-clock 和输出预算按全部 roots 累计，不按根重置或乘倍。仅沿用现有限额；执行前核对当前代码值，不自行提高限额。
- 复合来源身份及隐藏身份列仅用于可直接追溯源记录的 record_projection 行；聚合行不强制身份列、不构造虚假身份。输出验证器只扩展现有身份解析和客观投影核对，不新增业务计算、语义验证或 Candidate 门禁。
- Candidate、Accept/Reject、Current、Finalize、版本、附件及 SHA 生命周期保持不变。

### 10.3 前置依赖、CC 及验收顺序

| 顺序 | CC / 活动 | 状态 | 验收边界 |
|---|---|---|---|
| 1 | CC-M3-05 单根嵌套 JSON | CLOSED | 结论及证据保留；不重复验收 |
| 2 | CC-M3-06 多根嵌套 JSON | FROZEN / AUTHORIZED | 执行自动化、真实 Provider 组件集成及受影响回归；HVR-06 真实 UI 仍在 CC-M4-05 |
| 3 | CC-M4-05 HVR-06 | 后续真实 UI 验收 | 用正式 Agent / Office 产品路径完成自然语言多根业务任务、Oracle核验、Candidate确认、Finalize和下载；不以 CC-M3-06 组件测试替代 |

### 10.4 CC-M3-06 拟议测试范围

1. Tool Schema 与旧单根调用兼容，混合/重复/非法来源引用在 ORM 业务读取前失败。
2. 多根独立 Domain、排序、空根、跨页以及分页身份保持；所有查询在同一当前用户 ORM 权限和事务读视图下完成。
3. 每根多个混合关系层级；测试 Oracle 核对各 root/edge/parent-child pair，包含跨模型或跨根相同数值 ID。
4. 一份 canonical envelope、一个 dataset.json、一条文件挂载；payload 和实际文件 bytes/SHA 一致，无完整数据复制进 input_text 或 flat duplicate。
5. receipt v5 逐根/逐边及总量摘要正确，历史 v4 receipt 保持可读。
6. 多根验证器识别复合来源身份，单根旧身份可兼容；不开发跨根业务计算器。
7. 多根总量超出既有限额时按现有失败行为处理，不静默截断或创建伪完整 Candidate，不推进 Current。
8. 普通用户权限、M2 Route B、单根 M3 和 Candidate 生命周期的受影响回归。
9. 真实 Provider / Hosted CI 使用合成数据走正式组件链路；保存实际请求、文件、Hosted CI 调用轨迹、Token、耗时、输出 SHA 和独立 Oracle 结果。
10. 真实 UI HVR-06 留在 CC-M4-05；不得宣称本 CC 已完成人工业务验收。

### 10.5 当前未决与授权边界

TDD v0.8 既有 OPEN 按其证据状态继承。多根扩展的 Tool Schema、receipt v5、来源身份、资源累计及动作路由兼容已由 TDD-M3-006 / CC-M3-06-001 冻结；运行时细节按 CC 验收记录验证，不构成新增业务门禁。多根 TV 路线已被接受，不重复实验。实施不得超出 CC-M3-06 v0.2；本授权不包含 Git 提交/推送、生产操作或 HVR-06 提前验收。

## 11 版本记录

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.5 | 2026-11-27 | DRAFT — 负责人评审 | 在冻结 Plan v0.4 上提出 CC-M3-06 多根嵌套 JSON 范围；经 v0.6 修订并冻结。 |
| v0.6 | 2026-11-27 | FROZEN WITH OPEN ITEMS | 基线化 TDD v0.10；统一 sources[] 请求 / roots[] envelope 术语、动作路由及聚合身份边界；授权 CC-M3-06 v0.2。 |
| v0.7 | 2026-12-01 | DRAFT — 负责人评审 | 根据 TDD v0.11 Draft 提议 CC-M3-07：表级行粒度契约、旧请求兼容、Handoff/Verifier 对齐、受限 Hosted CI 审计、indeterminate 持久化及最小 Agent 关系规划回归；不授权实施。 |


## 12 CC-M3-07 实施计划提案（Draft，待评审）

本节是待评审提案，不构成实施授权；冻结 Plan v0.6 和已关闭 CC-M3-06 的历史状态不变。只有负责人评审并另行授权后，才可依 CC-M3-07 实施。

### 12.1 目标及责任边界

按 TDD v0.11 Draft §22 的候选契约，补充表级 row_source 语义，并使 Office Tool、Hosted CI Handoff 与 Verifier 对同一表行粒度使用一致解释；为新字段保留旧请求缺属性的逐项原语义。补充受限 Hosted CI 执行审计和现有字段上的 indeterminate 结果持久化。根据 TV-M3-REL-EMPTY-01，仅合并修订现有 Agent 规划指引并增加定向回归。

Collector 仍是唯一 ORM 数据读取、分页和嵌套 JSON 组装组件；Handoff 不重组 payload。Hosted Code Interpreter 继续完成计算和 XLSX 生产。Verifier 仍只做客观来源身份及直接字段投影核对，不重新计算聚合。Route B 和 M2/M3 Candidate 生命周期不变。

### 12.2 拟议实施次序

1. 核对现有 strict Tool Schema 与 execute parser；定义 row_source 对象/null/缺失三个输入情形，保证缺失走旧语义。
2. 将显式 row_source 解释分别贯通 instruction/Handoff 和 verifier；不改变 sources[]、roots[]、receipt、Collector。
3. 对现有版本字段 indeterminate 写入路径做最小修改，先确定哪些 Provider 标识在每个异常边界实际可得。
4. 将现有关系规划指引合并为一个依赖核实规则，添加不向 Agent 暴露答案的通用自动化回归。
5. 在开发测试 allowlist 下采集 Hosted CI 请求、执行代码/状态和输出引用证据，使用合成 fixture 完成组件集成验证。
6. 运行受影响的旧单根/多根、action 路由、M2 Candidate 生命周期和 M2/M3 定向回归；不重跑已通过且未受影响的套件。

### 12.3 拟议验收证据

- 旧请求无 row_source 与 v0.10 基线的输入、身份列及验证结果保持一致；不因缺省转为 null。
- 新的 direct projection、relation projection 与非投影输出按同一 table row grain 交接和验证；不构造伪身份、不在本地计算业务聚合。
- action=edit 路由保持既有行为，HVR-04 回归通过。
- 审计证据可关联 Provider/CI 请求、执行结果与输出引用，敏感凭据和完整业务/工作簿文件内容不写入 audit。
- indeterminate 分支保留已知执行元数据和清理状态，无 Candidate/Current 推进、无自动重复调用。
- Agent 关系探索自动化测试证明字段为空时能按已描述的直接相关关系继续有限核实，并保留原业务条件；不依赖特定业务模型或字段。
- M2/M3 受影响回归及 CC 关闭报告；真实 HVR-06 仍由 CC-M4-05 负责。

各项在执行前状态均为 NOT RUN。性能阈值、业务规则或额外确认机制不在本提案中新增。
