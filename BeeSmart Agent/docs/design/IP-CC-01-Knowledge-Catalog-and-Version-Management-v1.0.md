# IP-CC-01 — Knowledge Catalog and Version Management v1.0

| 文档属性 | 内容 |
|---|---|
| 项目 | BeeSmart Agent (`wd_agent`) |
| 文档编号 | IP-CC-01 |
| 版本 | v1.0 |
| 状态 | 正式冻结；未启动实施 |
| 基线 | [SRS v1.0](../SRS-BeeSmart-Agent-v1.0.md)、[TDD v1.0](BeeSmart-Agent-TDD-v1.0.md)、[Implementation Plan v1.0](BeeSmart-Agent-Implementation-Plan-v1.0.md) |
| 目标环境 | Odoo 18 CE；后续实施和验证使用现有 `odoo18e_llm` 数据库 |

## 1. 目标

为现有 Business Mapping 和 Business Skill 建立最小、可维护、可追溯的持久目录及版本管理能力，并通过 Odoo 原生 List View、Form View 供授权管理员维护。将当前六份 Mapping 和五份 Skill 原样登记为初始已发布版本；支持草稿编辑、管理员发布、历史版本比较和恢复。

本 CC 只建设目录与版本管理组件。当前 Runtime 继续从 `wd_agent/mappings/`、`wd_agent/skills/` 读取知识文件；本 CC 不把 Runtime 切换为从 Catalog 加载，也不改变现有知识选择及注入链路。

## 2. 范围与边界

### 2.1 纳入范围

- Knowledge Document 与 Knowledge Version 两个普通持久化模型及必要访问控制。
- Mapping、Skill 的稳定标识、种类、标题、范围、启停、别名/模型线索、来源信息及 Skill—Mapping 关联。
- Draft、发布、已发布版本不可变、版本比较、历史恢复和草稿驳回/丢弃。
- 使用既有 Odoo 管理员组的原生 List/Form 管理界面。
- 从模块内固定 Markdown 文件清单进行一次性、可重复核对的初始迁移。
- L1 自动化测试及 L2 组件集成验证。

### 2.2 明确不纳入范围

- 不修改 Mapping 或 Skill 的正文，不借迁移补写、纠正或推测业务规则。
- 不修改 `agent_runtime.py`、Runtime Prompt、工具定义、Thread/Message 结构、当前 Mapping/Skill 选择与加载行为。
- 不实施 IP-CC-02 的 Auto、Manual、Auto + Manual、All 选择模式、Catalog Runtime Resolver、关联 Mapping 自动加载或 Knowledge Manifest。
- 不在生产 Agent 中生成 Skill 更新建议；外部 Codex 等工具生成的候选 Markdown/差异由管理员手动录入 Draft 后审阅。
- 不访问 Git 仓库、不设置源码监听器、不自动覆盖 Markdown 文件或自动发布。
- 不建设独立审批角色、审批状态机、工作流、知识图谱、向量检索、独立知识平台或自定义 OWL 管理应用。
- 不实施真实 LLM 调用、完整业务任务、PVT 或浏览器业务验收。
- 不改动 Local Data Workspace、Python Worker、View Generator、现有业务模型和业务数据。

### 2.3 当前 Runtime 的来源边界

迁移后，Catalog 记录是后续版本化管理的存储基础；本 CC 期间 Runtime 仍以模块内 Markdown 文件作为实际注入来源。Catalog 中管理员编辑或发布的版本不会在本 CC 自动同步回文件，也不会影响当前 Runtime 输入。该过渡行为由 IP-CC-02 另行处理。本 CC 的集成验证必须证明此边界成立。

## 3. 需求及基线追溯

| 基线需求 | 本 CC 的处理 |
|---|---|
| SRS FR-KM-01 | 为 Mapping/Skill 建立稳定标识、元数据、启停和版本目录；保留 Markdown 正文。 |
| SRS FR-KM-02 | 提供可维护的 Skill—Mapping 多对多关系；初始关系只迁移现有静态路由已明确表达的关联，不按名称或正文推断。 |
| SRS FR-KM-03 | 保存来源路径及版本来源元数据；本次不重审或改写已存在的正文。迁移后的内容仍以原文件为证据来源。 |
| SRS FR-KM-07 | 以 Odoo 原生 List/Form 为授权管理员提供维护界面。 |
| SRS FR-KM-08 | 支持 Draft、发布、不可变历史、比较和恢复；不引入独立审批角色或流程。 |
| SRS FR-KM-09 | 支持将外部生成的更新建议登记为 Draft，管理员可比较、编辑、丢弃或发布；不建设生产侧 AI 生成和源码访问。 |
| SRS FR-KM-10 | Skill 保存源文件路径；版本保存对应内容哈希及来源快照信息。 |
| SRS FR-KM-13 | 知识内容不授予任何 Odoo 权限；访问权完全由现有 Odoo ACL、记录规则和管理员组决定。 |
| TDD 知识目录设计 | 使用两个普通持久模型；允许 Catalog 内使用标准 Odoo 关系字段，不套用临时结果集的无外键约束。 |
| Implementation Plan IP-CC-01 | 完成目录、迁移、版本、界面、权限及 L1/L2 验收，不依赖 Workspace/Worker 改动。 |

FR-KM-04/05/06/11/12 及 Runtime 知识选择和追溯属于 IP-CC-02，本 CC 不实施。

## 4. 数据模型

沿用 TDD 的两个普通持久模型。字段类型为实现建议；以 Odoo 18 ORM 原生字段和现有模块约定实现，不建立独立数据管理层。

### 4.1 `wd.agent.knowledge.document`

| 字段 | 建议类型 | 用途与约束 |
|---|---|---|
| `code` | `Char` | 稳定、唯一机器标识；迁移后不因标题或文件名更改而改变。 |
| `name` | `Char` | 管理界面显示名称。 |
| `kind` | `Selection` | `mapping` 或 `skill`；创建后不可改变，以免破坏引用语义。 |
| `active` | `Boolean` | 是否为可用知识目录项；停用不删除文档或历史版本。 |
| `scope` | `Text` | 业务范围摘要；迁移不自动重写正文或从正文推断新规则。 |
| `aliases` | `Json` 或等效轻量字段 | 可维护的自动选择别名元数据，供后续 CC 使用；本 CC 不连接 Runtime。 |
| `model_hints` | `Json` 或等效轻量字段 | 相关模型线索，供后续 CC 使用；本 CC 不连接 Runtime。 |
| `source_path` | `Char` | 当前知识文件的受控相对路径；不得据此自动读取任意服务器路径。 |
| `current_published_version_id` | `Many2one` | 当前生效发布版本；仅允许指向本 Document 的 `published` 版本。 |
| `mapping_ids` | `Many2many` | 仅 Skill 可关联一个或多个 Mapping；通过 ORM 约束禁止 Mapping 反向关联 Skill 或跨种类关系。 |

目录是全局 BeeSmart 知识，不新增公司隔离、租户模型或额外归属平台。停用文档保留版本和来源记录。

### 4.2 `wd.agent.knowledge.version`

| 字段 | 建议类型 | 用途与约束 |
|---|---|---|
| `document_id` | `Many2one` | 所属 Document；使用正常持久模型关系。 |
| `version_no` | `Integer` | 同一 Document 内现存版本编号唯一；新 Draft 分配当前最小可用正整数。已发布及历史版本编号永久保留；Draft 删除后其编号释放并可重新使用。 |
| `state` | `Selection` | `draft`、`published`、`history`。不增加 `rejected` 或审批状态。 |
| `markdown_body` | `Text` | 完整 Markdown 正文。Draft 可编辑；发布后不可修改。 |
| `content_sha256` | `Char` | 由服务端按存储的 UTF-8 正文计算；发布后正文与哈希不可变。 |
| `source_refs_json` | `Json` 或等效轻量字段 | 源文件/源码路径、Git revision 或 diff 摘要等来源快照；发布后不可改。不得由系统访问任意路径。 |
| `change_summary` | `Text` | 更新来源或修改摘要；发布后不可改。 |
| `based_on_version_id` | `Many2one` | 可选的父版本，用于说明 Draft 的来源。 |
| `published_at` / `published_by_id` | `Datetime` / `Many2one` | 首次发布时记录；历史恢复不重写原始发布时间和发布者。 |
| `last_activated_at` / `last_activated_by_id` | `Datetime` / `Many2one` | 记录该版本最近一次成为当前版本的操作时间和操作者；用于发布/恢复追溯，不形成审批日志平台。 |

Document 与 Version 采用标准 Odoo 持久化关系。版本唯一约束为 `(document_id, version_no)`。内容、哈希、来源快照和变更摘要在发布后只读；版本 `state`、当前指针及激活追溯字段仅能通过受控发布/恢复方法变更。已发布或历史版本不可删除。删除 Draft 后，该编号不再保留，后续 Draft 可重新使用。

### 4.3 比较界面

版本比较通过 Odoo 原生交互实现。若无现有原生表单可同时呈现两版本差异，新增一个只承载左右版本及只读 diff 文本的 `TransientModel` 比较向导。该向导不保存业务历史，不增加第三个持久化知识模型或审批流程。只能比较同一 Document 的两个版本。

## 5. 版本操作语义

1. **新建 Draft：** 从空白内容或一个已有版本复制正文与来源信息，分配该 Document 内当前最小可用正整数作为 `version_no`。编号只要求对现存版本唯一；已发布/历史版本编号永久保留，Draft 删除后其编号可重新分配。只有 Draft 可以编辑或丢弃。
2. **发布：** 管理员审阅 Draft 后显式发布。在同一数据库事务中锁定所属 Document 行，再更新新旧版本状态、Document 当前版本指针及发布者/时间。上述变更全部提交或全部回滚；不得出现当前指针和版本状态不一致。新版本转为 `published` 并成为当前版本；此前当前版本转为 `history`。正文和发布哈希锁定。
3. **丢弃/驳回：** 管理员丢弃未发布 Draft；通过删除 Draft 表达驳回，不保留新的 `rejected` 状态或建立审批工作流。已发布/历史版本不得使用此操作。
4. **比较：** 显示两个同属一个 Document 的版本差异，不修改版本数据。差异内容按普通文本处理，不执行或解释 Markdown 指令。
5. **恢复：** 管理员选择一个历史版本作为当前版本。在同一数据库事务中锁定所属 Document 行，再更新被恢复版本、原当前版本的状态、Document 当前版本指针及最近激活者/时间。上述变更全部提交或全部回滚；不得出现当前指针和版本状态不一致。恢复不复制正文、不更改原正文哈希，也不创建隐式新版本；其他历史版本保留。
6. **并发及非法调用：** 发布与恢复均须在读写状态前锁定所属 Document 行，并在单一数据库事务内完成。事务锁定、状态校验、指针切换及版本状态更新一起提交或回滚；版本号唯一约束防止同一 Document 出现重复的现存编号。越过界面直接调用模型方法也必须执行相同状态和权限检查。失败时返回明确的 Odoo 技术错误，不静默转换参数。

“驳回”是管理员丢弃 Draft 的简单目录操作；不增加角色分离、审批状态机、批准队列或工作流。

## 6. 管理界面

在现有 BeeSmart Agent 后端菜单下增加仅对 `base.group_system` 可见的 Knowledge Catalog 菜单，使用 Odoo 原生 List/Form View，不开发 OWL 管理平台。

### 6.1 Document List/Form

- List 显示稳定 code、名称、类型、业务范围、active、当前版本号及更新时间。
- Form 编辑标题、范围、别名/模型线索、源文件相对路径、Skill—Mapping 关联及启停状态。
- 提供关联版本列表和创建 Draft 操作；Mapping 不显示/维护 Skill 关联字段。
- 编辑正文通过 Draft Form 完成，不允许直接修改当前已发布内容。

### 6.2 Version List/Form

- List 显示所属 Document、版本号、状态、创建者/时间、发布者/时间及来源摘要。
- Form 显示 Markdown 正文、内容哈希、来源快照、变更摘要及版本基础信息。
- 仅管理员可创建/编辑/发布/丢弃 Draft、发起比较和恢复历史版本。
- 发布、恢复和丢弃均由模型方法校验权限及状态，不依赖隐藏按钮作为安全机制。
- 来源路径、Git 信息及 Draft/History 详情仅对管理员开放；不向普通用户展示敏感源码元数据。

## 7. 权限设计

- 复用 Odoo 现有 `base.group_system` 作为目录维护者，不新建用户组、独立审批角色或授权平台。
- `base.group_user` 对 active Document 及其当前已发布版本拥有读取权限，以供后续 Runtime 使用；仅暴露最低必要字段。普通用户不可创建、编辑、发布、恢复、丢弃或删除任何知识。
- 普通用户记录规则只允许读取 active Document 及当前发布版本；Draft、历史版本和 inactive Document 对其不可见。
- `base.group_system` 可查看全部目录及版本并管理 Draft。已发布/历史版本正文及哈希仍受模型状态约束，不因管理员 ACL 而允许原地修改或删除。
- 对来源快照等敏感字段使用 Odoo 字段组权限；普通用户不能通过直接 RPC 读取这些字段。
- 权限完全由 Odoo ACL、记录规则、字段组和服务器端状态检查实施。Markdown 正文及来源元数据不得被解释为授权指令。
- 不修改现有 Thread、Message、Result Set、Result Row ACL/Record Rule。

## 8. 初始知识迁移

### 8.1 固定导入清单

迁移范围仅限当前模块中的 11 个文件：

- Mappings：`mappings/contact.md`、`mappings/inbound_order.md`、`mappings/outbound_order.md`、`mappings/product.md`、`mappings/project.md`、`mappings/stock.md`。
- Skills：`skills/inbound_order/SKILL.md`、`skills/outbound_order/SKILL.md`、`skills/package/SKILL.md`、`skills/project/SKILL.md`、`skills/stock/SKILL.md`。

稳定 code 使用 `mapping.<slug>` / `skill.<slug>`，例如 `mapping.inbound_order`、`skill.package`。完整文件路径由固定 allowlist 决定；不接受用户提供的文件系统路径、不遍历任意目录。

### 8.2 初始版本与关系

- 每个文件导入为一个 Document 和其第一个 `published` Version，并设为当前发布版本。
- 迁移前后按 UTF-8 正文计算 SHA-256。导入不得 trim 正文、改写 Markdown、转换业务词语或依据模型推理补充内容。
- 初始 Skill—Mapping 关系严格限于当前 Runtime 静态 `_BUSINESS_SKILL_FILES` 明确表达的四组：Inbound Order、Outbound Order、Project、Stock。当前静态表未声明的 Package Skill、Contact Mapping、Product Mapping 关系保持未关联；不得根据文件名或正文猜测补链。以后由管理员按已确认知识维护。
- 记录确切源相对路径和初始内容哈希。保留原始文件，迁移不删除或覆盖文件。

### 8.3 可重复执行与差异处理

- 迁移按稳定 `code` 幂等识别已有项；重复执行不得创建重复 Document/Version，不覆盖管理员后来编辑的 Catalog 内容。
- 初次迁移时发现同一 code 已存在但正文或哈希不同，应记录清晰差异并停止覆盖该项，供实施报告说明；不静默选择一方。
- 迁移核对记录至少包含导入文件、Document code、版本号、源哈希、存储哈希及迁移结果。
- 迁移作为模块受控安装/升级过程执行；不创建新数据库，不修改业务数据。
- 迁移后当前 Runtime 仍读原文件；本 CC 不从 Catalog 自动回写或同步文件。

## 9. L1 自动化测试方案

使用 Odoo `TransactionCase`/适当模型测试，在现有 `odoo18e_llm` 模块测试环境中以事务隔离测试数据。测试不调用 OpenAI，不使用生产业务记录作为 Oracle，不新增产品 Runtime 验证器。

| 编号 | 覆盖 | 具体验证与通过标准 |
|---|---|---|
| L1-01 | Document 标识与元数据 | Mapping/Skill 可创建；`code` 唯一；kind 仅允许两类；创建后不得改变 kind；active、范围、别名、模型线索可保存并读回。 |
| L1-02 | Skill—Mapping 关系 | Skill 可关联多个 Mapping、多个 Skill 可复用同一 Mapping；重复写入不产生重复关系；Mapping 不能关联 Skill；关系可保存并重载。 |
| L1-03 | 正文及哈希 | Draft 正文编辑后按 UTF-8 计算稳定 SHA-256；中文、空正文和换行被原样保留；不执行 Markdown 内容。 |
| L1-04 | Draft 生命周期 | Draft 可编辑和丢弃；丢弃后不得留下版本记录；现存版本编号唯一；删除 Draft 后新 Draft 可重新取得该编号；已发布及历史版本不可删除且其编号永久保留。 |
| L1-05 | 发布、锁与原子性 | 发布前锁定所属 Document 行；在同一事务内更新新旧版本状态、当前版本指针及发布者/时间。验证成功时三者一致；在更新流程中注入异常时全部回滚；并发发布/恢复争用同一 Document 时按行锁串行处理，不产生不一致状态。以普通 ORM `write` 修改已发布正文、哈希、来源、摘要或删除版本均被拒绝。 |
| L1-06 | 版本比较 | 两个同 Document 版本产生可读差异；比较不修改正文/hash；跨 Document 输入被拒绝；向导只承载临时比较数据。 |
| L1-07 | 历史恢复、锁与原子性 | 恢复前锁定所属 Document 行；在同一事务内更新目标/原 current 状态、当前指针及最近激活用户/时间。将较早 history 设为 current 不复制或重写内容/hash，旧 current 转 history，其他版本保留；注入异常时全部回滚；并发发布/恢复争用同一 Document 时串行处理；重复恢复与非法状态输入反馈明确。 |
| L1-08 | ACL 与记录规则 | `base.group_user` 只读 active/current published 且看不到 Draft、History、inactive；写入、发布、恢复及删除均拒绝；`base.group_system` 可维护 Draft，但不能绕过已发布内容不可变规则。 |
| L1-09 | 来源字段访问 | 普通用户直接读取源快照/源码信息受字段权限限制；管理员可查看；伪造 Markdown 授权语句不会改变任何 ACL 或状态。 |
| L1-10 | 初始迁移 | 固定 6 Mapping + 5 Skill 导入为 11 个 Document/首发版本；逐文件比较源/存储 SHA-256；正文逐字节解码一致；关联仅包含已声明四组。 |
| L1-11 | 迁移幂等与冲突 | 在同一测试中重复执行迁移无重复记录、无正文覆盖；预置 code/哈希冲突时产生可定位报告并保留现有数据。 |
| L1-12 | Runtime 边界 | `_prepare_user_input` 仍经现有静态文件路径准备 Mapping/Skill；改动 Catalog Draft/发布记录不改变本 CC 期间的 Runtime 加载内容；通过 stub/mocking 证明无 Responses 网络请求。 |

所有 L1 用例通过；失败时报告可复现问题和具体断言，不通过新增门禁或额外平台解决。

## 10. L2 组件集成验证方案

在**现有 `odoo18e_llm` 数据库**对 `wd_agent` 执行模块安装/升级后，以 Odoo 集成测试（优先 `HttpCase`/真实模型 RPC 与原生 Action/View 加载）验证组件之间的协作。不新建数据库；测试数据用例结束回滚或清理。

| 编号 | 集成路径 | 验收标准 |
|---|---|---|
| L2-01 | 模块升级与初始迁移 | 模块升级完成，11 个固定知识项及初始版本可从 ORM 读取；迁移记录的路径和哈希与文件一致，无重复项或业务数据变化。 |
| L2-02 | 管理员原生菜单/List/Form | `base.group_system` 用户可打开 Catalog 菜单、Document/Version List 和 Form；可编辑 Draft、维护允许的 Skill—Mapping 关系，界面不提供已发布正文直接编辑入口。 |
| L2-03 | Draft 到发布 | 管理员从现有版本创建 Draft，编辑内容并发布；当前指针、状态、hash、时间/操作者一致；直接对已发布版本写正文仍被服务端拒绝。 |
| L2-04 | 比较与恢复 | 原生 Action 发起两版本比较并显示差异；恢复历史版本后 current 指针及状态正确，内容/hash 保持原样且恢复操作者/时间可追溯。 |
| L2-05 | 普通用户隔离 | 普通内部用户打开菜单不可见；对目录只读范围符合规则；直接访问 Draft/History 或调用写/发布/恢复方法被 ACL/Record Rule/模型校验拒绝。 |
| L2-06 | 当前 Runtime 不变 | 对 Catalog 版本进行受控修改后，用 stubbed Runtime 准备输入；输入仍来自原静态文件，调用过程不触发 Responses 请求，证明 Runtime 知识加载路径未改变。 |
| L2-07 | 既有组件回归边界 | `wd_agent` 既有 Thread、Message、ORM 工具、Local Data Workspace、Python Executor、View Generator 权限与菜单无回归；采用针对新增模型/视图的定向回归，不重复完整 PVT。 |

L2 通过标准是模型、ACL、原生视图、迁移和现有静态加载路径共同工作；不要求真实浏览器任务、真实模型调用或用户对业务结果作判断。必要的 Odoo HTTP 集成测试不等于完整业务 UI/PVT 验收。

## 11. 交付物与退出条件

实施完成时提交：

1. Knowledge Document/Version 模型、ACL/Record Rule 和原生 List/Form 变更清单。
2. 固定 11 份 Markdown 的初始迁移及逐项哈希核对记录。
3. Draft、发布、不可变历史、比较、恢复及来源记录的功能说明。
4. L1 测试清单与执行结果、L2 集成验证记录及关键证据。
5. Runtime 加载路径未改变、无真实 LLM 请求的验证证据。
6. 未解决缺陷、明确的技术限制和后续需要 IP-CC-02 处理的边界。

当 L1/L2 全部通过、迁移可核对、普通用户与管理员权限边界成立、发布/恢复可追溯且当前 Runtime 仍走静态文件路径时，IP-CC-01 完成。不得以本 CC 通过宣称 Knowledge Runtime 选择、Manifest 或完整产品需求已验收。

## 12. 架构原则符合性

- **复用优先：** 使用 Odoo ORM、ACL、Record Rule、管理员组、List/Form、事务与模块迁移机制；不建新的管理平台。
- **职责分离：** Catalog 负责知识资料及版本维护；本 CC 不接管 Runtime 选择、上下文或模型调用。
- **最小新增：** 仅两个持久化业务模型；若版本差异需要 UI 容器，最多增加一个临时比较向导，不增加持久化审批或审计平台。
- **不臆测业务：** 初始正文和关联按已有来源迁移；未声明的关系保留空值，待维护者依据源码/Registry 确认。
- **不把测试做成产品门禁：** L1/L2 是开发验收，不进入 Runtime，不检查用户业务结果。
- **按证据建设：** 仅实现冻结 SRS/IP-CC-01 指定的目录、管理、版本和迁移缺口；不因单项 PVT 失败扩展范围。

本节落实《ERP Agent 架构设计思想 V1.1》《ERP Agent 建设与验证指南 V1.0》《ERP Agent 负向架构设计原则 V1.1》：优先使用原生能力，不重复实现 ORM/ERP/Python 能力；不建设知识平台、意图/任务规划器、Runtime 门禁或额外审批工作流；验收与业务正确性判断分离；现有已验收能力不做无关重建。

## 13. 评审确认事项

第 13 节原五项待评审事项均已确认，并按以下内容纳入冻结基线：

1. 复用 `base.group_system` 作为现有管理员角色；普通内部用户只读当前发布知识所需字段。
2. 删除 Draft 表示管理员驳回/丢弃，不增加 `rejected` 状态或审批工作流。
3. 仅在原生版本 Form 无法直接呈现差异时，使用不持久化比较数据的 `TransientModel` 向导。
4. 初始 Skill—Mapping 关联只迁移当前 Runtime 静态表明确列出的四组；Package Skill 与 Contact/Product Mapping 不自动建立关系。
5. 迁移发现已有 Catalog code 与源文件不一致时只报告冲突，不覆盖现有数据。

以上均为既定实现细节，不增加冻结 SRS/TDD/Implementation Plan 之外的产品需求。

## 14. 修订记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-08 | 基于冻结 SRS/TDD/Implementation Plan 起草目录、原生管理、权限、迁移、版本管理及 L1/L2 验收。 | 提交评审 |
| v1.0 | 2026-12-08 | 按评审确认简化 Draft 编号复用规则；明确发布/恢复的同事务、Document 行锁及一致性测试；确认原五项待评审事项。 | 正式冻结 |

## 15. 上位方法文档

- [ERP Agent 架构设计思想 V1.1](../archive/ERP-Agent-架构设计思想-v1.1.md)
- [ERP Agent 建设与验证指南 V1.0](../archive/ERP-Agent-建设与验证指南-v1.0.md)
- [ERP Agent 负向架构设计原则 V1.1](../archive/ERP-Agent-负向架构设计原则-v1.1.md)
