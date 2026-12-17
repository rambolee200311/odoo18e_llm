# CC-02 — Local Data Workspace 与动态 List View 重构

## 1. 文档状态

| 属性 | 内容 |
|---|---|
| 状态 | Frozen v0.2 — 批准实施（2026-12-16） |
| CC 交付状态 | CLOSED（2026-12-17，按用户明确指示；业务验收延期项见 [Final Acceptance Report](../../implementation/CC-02-Workspace-Dataset-Views/Final-Acceptance-Report-CC-02.md)） |
| 目标 | Agent 自定义查询结果统一以 Local Data Workspace Dataset 和临时结果模型交付 |
| 前置依赖 | CC-01 — Unified Authorization Resolution & Resource Ownership 必须已关闭 |
| 验收层级 | L1/L2 + 完整业务链路 + TV01–TV03 必做真实任务 + 浏览器 UI；TV04 非强制 |
| 运行范围 | 本地非生产 Odoo；模型使用当前已配置路由，不切换策略 |
| 基线 | 保留 v0.1 历史稿；本版补充真实任务、只读交付、完整物化、旧 Action 失效及 run-03 遗留回归要求 |

## 2. 目标架构决策

### AD-01：Agent 自定义查询结果 List View 只能通过 Dataset 交付

凡用户要求 Agent 为自定义查询结果创建 List View，无论单模型查询、关联字段投影、筛选/排序还是计算结果，都必须完整物化为 Local Data Workspace Dataset，再由 `wd.agent.result.row` 的 List/Search View 展示。只用于模型理解数据的 Sample 不得被当作完整查询结果交付。

禁止 Agent 查询结果直接在源业务模型创建 `ir.ui.view` 或业务模型 Action。用户明确要求打开已有业务界面时，仍复用经服务端确认的 Odoo 原生 Action；不为此创建查询结果视图。

此要求仅约束 Agent 自定义查询结果 List View，不强迫无需结果 List View 的查询、原生业务界面访问或其他任务都经过 Dataset/Python。按任务需要选择现有能力，不增设固定路径选择器。

### AD-02：服务端强制结果来源

模型提示词不能构成安全边界。Runtime Function 定义、参数校验、最终 Dispatcher 和 View Generator 都要限制结果来源。旧 Function 名称请求不能回落为直接业务模型视图。

### AD-03：业务菜单独立

已有业务 Action、View、菜单和权限保持原样。用户明确要求进入现有业务界面时复用当前上下文已知、经服务端确认的原生 Action；不得创建新业务视图/Action或允许模型执行任意 Action。

### AD-04：CC-01 授权接口复用

CC-02 对源数据查询复用 CC-01 的功能检查、现有 Object Access + 当前用户 ORM 检查及 Dataset owner 校验，不添加另一套授权代码。

### AD-05：Dataset List View 只读

Agent 查询结果 List View 及其专属 Action 仅供读取。UI 和 RPC 均不得通过该结果入口新增、修改、删除 Dataset 结果记录，也不得借由可编辑关系字段、表单或跳转入口反向修改源业务数据。源业务记录仍遵循既有业务界面及权限；本要求不改变普通 Odoo 用户的业务操作路径。既有且受控的 Dataset 转换、结果生成和清理能力继续有效，不开放直接用户 CRUD。

### AD-06：完整物化与资源限制如实披露

完整结果查询使用稳定分页/批量读取并物化全部符合查询条件的行。Sample、当前页或因失败/资源上限截断的结果不得被标记或描述为完整结果。达到现有资源限制时，向用户明确说明未完成及可确认的限制原因；不能完成完整物化时，不以完整结果 List View 交付。不得为此新增任意业务行数上限、业务正确性门禁或 Workspace 机制。

## 3. 范围

### 包含

- Runtime Function 定义与 Dispatcher 调整。
- _INSTRUCTIONS 系统提示词调整。
- search_records 本地 Dataset 物化对单模型/多模型/投影结果的复用。
- create_dataset_view 作为唯一的 Agent 自定义 List View Function。
- View Generator 固定使用 wd.agent.result.row，创建独立 List/Search View 与显式绑定 Action。
- 隐式默认视图隔离及较大 Agent View priority。
- legacy create_model_view/create_recordset_view 服务端拒绝与错误类别。
- 历史 Agent 业务模型 View/Action 精确迁移、UI 验收、真实 Agent 任务和报告。

### 不包含

- CC-01 权限解析、功能组权限、资源 ownership 机制的重新设计。
- 任何 Odoo 业务 View、Action、菜单、Record Rules、ACL 或普通用户组成员的修改。
- Local Data Workspace 数据模型/执行器重建、额外报表引擎或结果正确性门禁。
- 任意 Action 解析/执行平台、任意模型视图创建、通用 Action ID Function。
- 真实生产任务、生产数据库迁移或模型策略修改。

## 4. 组件与接口契约

### 4.1 Runtime Functions

#### search_records

- 业务查询继续以当前用户 ORM 执行，并通过 CC-01 的 Object Access + Odoo 原生访问检查。
- 需要 Agent 自定义 List View 结果时使用 `result_mode=local` 并构造 Dataset columns；字段投影在 Odoo 服务端完成，结果行不送给模型。
- 完整查询使用稳定排序及现有分页/批量能力，完成所有匹配行的物化后才可作为完整结果引用；不能用 Sample、单页或截断结果代替完整数据集。
- 达到已有资源限制或物化失败时，返回明确的未完成/受限技术结果；不得显示完整行数、完整结果摘要或可被误解为完整结果的成功交付状态。不得新建资源配额或业务正确性检查。
- 只返回 result_ref、Schema、行数和执行摘要，不返回完整业务数据或记录 ID 清单。
- 单模型自定义 List View 也必须物化为 Dataset，不得以 sample 查询结果创建业务视图。

#### create_dataset_view

- 唯一可用于 Agent 自定义查询结果视图的 Function。
- 输入为 name、view_type=list、单一 result_ref 和可选 Dataset 逻辑列/排序。
- 不接受 model、source domain、source record IDs、替代 res_model 或客户端 Action/View ID。
- 服务端通过 CC-01 owner API 验证 Header owner、Run、TTL、资源状态；验证可见列、可排序列和 Schema。
- 固定创建在 wd.agent.result.row；domain/context 在服务端绑定到目标 Header。
- Action 显式绑定 View ID/Search View ID，返回仅包含用户可打开的 Agent Action 地址及必要摘要。
- 所生成结果 List/Search View 及 Action 为只读交付；不能暴露创建、编辑、删除结果行的 UI 操作或可用于上述操作的 RPC 能力。
- 视图不提供可编辑的源业务关系入口，防止从 Dataset 结果动作进入并修改源业务记录。原有业务 Action 不受此结果 Action 的只读设置影响。

#### create_model_view / create_recordset_view

- 不再向 Responses 工具列表公开。
- 兼容入口若保留以防旧客户端调用，必须在 Dispatcher 无副作用拒绝，返回稳定的 unsupported_result_view_source。
- 不允许调用 view_generator.create_view，也不允许将 Recordset ID 转换成源业务模型 Action domain。
- 可以在内部迁移完成后删除对应死分支；不要求保留模型可调用的通用能力。

### 4.2 复用已有业务 Action

- 只能复用当前可信页面上下文/服务端已绑定的现有 Action。
- 模型不得提交任意 Action ID、XML ID、域、上下文或执行参数。
- 不新建 Odoo 业务 View/Action，不覆盖现有视图。
- 如当前任务上下文没有可信 Action 引用，使用现有 Odoo 菜单/导航；不能退回 create_model_view。
- 现有 action view_ids/view_id 的解析由 Odoo 处理，Agent 不重写菜单选择机制。

### 4.3 View Generator

- 面向 Runtime 的创建接口只能接收已验证 Dataset 引用；源模型名和查询 domain 来自服务端 Header/Schema，不接受调用者替换。
- List/Search View model 固定为 wd.agent.result.row。
- Window Action 固定 res_model、domain、context，并显式绑定自己的 view_id 与 search_view_id。
- Agent View 保持较大 priority，并从隐式 default_view 选择排除；这只是纵深防御，主隔离由独立 result model 与显式 Action 绑定实现。
- 每次 Dataset 行读取继续受到 CC-01 owner 检查及既有 Record Rules 约束。
- Agent Dataset List View 不提供可写表单或可编辑源业务记录的关系导航。UI 隐藏/禁用按钮不能替代服务器端拒绝：直接 RPC 的 `create`、`write`、`unlink` 及等效写入必须失败且无副作用。
- Dataset 转换、创建下一中间/最终 Dataset 及清理只能走现有受控执行路径；不得把上述内部受控能力暴露为任意用户对结果行的 CRUD。

### 4.4 Dataset 完整物化语义

- `sample` 用于探索和理解数据，只能作为模型上下文中的样本/摘要，不是可交付的完整结果集。
- Agent 自定义 List View 所引用的最终 Dataset 必须包含其查询条件下全部匹配行；稳定分页中的批大小只是读取批次，不是总行数上限。
- 如现有超时、容量或执行资源限制导致中断，必须将结果报告为未完成或受限，明确说明可确认的限制；不得静默丢弃行后仍宣称完整。
- 上述为完整结果交付契约，不设置新的行数门槛、结果内容正确性 Oracle 或任务成功判定门禁。

## 5. 历史动态视图迁移

### 5.1 识别条件

迁移对象必须由 Result Header.resource_refs_json 的精确 model/ID、Agent 生成标记/前缀及当前数据库引用情况共同确认。仅视图名称相似或模型相同不足以证明由 Agent 创建。

### 5.2 处理规则

1. 升级前读取所有 Header、Action、View、菜单引用、其他 Action 引用、View priority/active，并生成数据库备份和资源快照。
2. 结果模型为 wd.agent.result.row 的历史 Workspace View/Action 默认保留；修正显式绑定只限确定错误的 Agent 记录。
3. 对确认由 Agent 创建且直接建在业务模型上的历史 View，保留可恢复快照并阻止其继续参与原业务菜单/默认视图解析；不得只依赖较大的 priority。
4. 对唯一对应的历史 Agent Action，迁移后必须无法再对源业务模型执行。旧链接必须经现有 Agent 资源/Action 识别路径提示结果失效或过期。不得只清除 View 绑定、domain 或 context 后保留一个可被 Odoo 默认解析成源业务模型列表的 Action。
5. 旧 Action 的所有入口均须在服务端失效，包括原生 Action Load、直接 URL、RPC 及其 Dataset/结果行读取路径；拒绝须在 Odoo 默认源模型视图解析/读取前发生。迁移不得依赖客户端隐藏链接。
6. 保留必要的 Action/资源标识以便将旧链接解析为失效提示，或使用已验证的等效失效方式；不假设 `ir.actions.act_window` 有 `active` 字段，不新增通用迁移/路由框架。
7. 普通业务 View、Action、菜单、ACL/Record Rules、用户组或组成员一律不改。
8. 来源不明、被非 Agent Action 引用、或不能安全失效的资源保持保护状态，不自动猜测或删除；列入迁移报告。不得让其继续进入未受保护的源业务默认 Action 路径。
9. 所有动作可由升级前数据库备份恢复；测试环境中验证迁移重复执行幂等。

## 6. 执行链路与验收

### 6.1 L1 自动化

- Function 工具定义只包含 create_dataset_view 结果视图路径，不公开两个 legacy view Function。
- 直接调用旧 Function 名称时服务端拒绝，数据库无 View/Action 副作用。
- 单模型的 local columns、关系字段投影、transform_result 和 Python 输出都返回可用 Dataset ref。
- 无效、过期、错误 owner、错误 Run、不可见字段和非法排序均拒绝。
- Dataset View 固定 result row model；传入替代模型/domain/action ID 不能改变目标。
- Action 显式绑定准确的 List/Search View ID。
- Agent Action/List View 通过 UI 和 RPC 均只读：隐藏/禁用的写操作之外，还要验证 `create`、`write`、`unlink` 及等效路径由服务端拒绝；无 Dataset 行或源业务数据副作用。
- 通过 Dataset 暴露的关联字段不能为源业务对象提供可写入的跳转/表单入口；普通 Odoo 原生业务 Action 的原行为不变。
- 完整物化覆盖稳定分页和多批结果；Sample、页片段及达到限制后的部分数据不能作为完整结果交付；限制结果有明确的未完成反馈。
- 对 Agent View 的默认选择隔离和 priority 有回归覆盖。
- 安全权限拒绝不误映射为 result_unavailable；普通无效/过期 ref 不泄露其他用户数据。
- 迁移识别/执行只触及精确 Agent 资源，重复执行无额外变化。

### 6.2 L2 组件集成

- 通过 Odoo ORM 完成授权查询→Dataset 写入→结果 View/Action创建→Action 域读取→Owner隔离。
- 使用真实非生产用户与现存 ACL/Record Rules 验证读取范围。
- 同一源模型的业务默认 View、多个 Agent Dataset Views 和旧 Agent Views 共存，Odoo 原生菜单仍使用原 View。
- 两个 Agent Action 分别显示自己的 Dataset View，不交叉使用 View/Domain/Header。
- 非 owner 即使加入显示组也不能读取 Dataset 行或打开他人的 Action。
- 经 Agent Action 的 UI/RPC 写请求不能新增、修改、删除 Dataset 结果行，也不能间接修改源业务数据；受控转换及清理仍可按既有接口完成。
- 每条历史直接业务模型 Agent Action 在迁移后均不能通过 Odoo Action Load、直接 URL、RPC 或结果 Dataset 路径回退执行源模型默认列表；旧链接得到结果失效/过期提示。
- 迁移报告、备份恢复和重复运行核验完整。

### 6.3 完整真实 Agent 任务与浏览器 UI

TV01–TV03 为必做真实任务；TV04 为非强制验收项。仅在 CC-01、L1/L2 和测试夹具准备后执行。每项单独提交，不合并为一次模型请求；使用当前已配置的模型路由，不提供额外技术答案，不为任务修改 Mapping/Skill/Prompt。

#### TV01：出库订单列表（单模型 Dataset）

- 在实际 Agent Thread 中请求一份出库订单 List View，按任务所需字段和条件查询。
- 验证调用链实际生成单一来源模型的完整 Dataset，并由 `create_dataset_view` 交付；不得由 Sample 或源模型动态 View 代替。
- 浏览器打开结果，确认字段、Dataset 结果模型、只读交互及分页；技术与业务判断分开记录。

#### TV02：Sunrise 当前库存明细（关联字段投影）

- 在实际 Agent Thread 中请求 Sunrise 当前库存明细，并要求显示适用的产品、仓位等关联描述字段。
- 验证源查询仍遵循 CC-01 Object Access 与当前用户 Odoo 权限；关联字段投影落入完整 Dataset，不将完整数据行送给 LLM。
- 浏览器打开只读 List View，记录关联字段投影的实际执行与交付链路；业务明细正确性由用户判断。

#### TV03：Sunrise 当前库存分组汇总（Dataset 计算）

- 在实际 Agent Thread 中请求 Sunrise 当前库存按合适业务维度分组汇总。
- 验证使用现有 Dataset 计算/转换能力产生汇总结果 Dataset，再由专属 List View 交付；不得把模型文本汇总冒充本地 Dataset 结果。
- 浏览器检查结果可打开且只读；汇总维度与数值的业务正确性由用户判断，不设产品运行时业务正确性门禁。

#### TV04：截至指定日期的已完成入出库明细（非强制）

- 选择并记录一个明确截止日期，请求根据截至该日期已完成的 `stock.picking` 入库和出库明细生成列表。
- 验证现有能力是否分别准备入库和出库 Dataset，完成多 Dataset 合并、Local Python 计算、生成新的结果 Dataset，以及只读 List View 交付。
- TV04 为非强制项，不作为 CC-02 关闭条件；无论通过、失败、部分完成或环境受限，均记录真实状态与调用链路，不据此新增业务 API、重建 Workspace 或扩大 CC 范围。

#### 真实任务共通记录

每项真实任务记录用户原始输入、测试用户和权限前置、实际模型及路由、知识清单、Responses 状态/次数、Function 名称/参数/返回值、Token 与缓存（Provider 提供时）、执行耗时、Dataset 引用及行数、Action/View 与 UI 结果、异常、交付物及可核实费用。完整业务记录不得无必要发送给模型。真实结果的业务正确性由用户最终判断。

完整任务的共同链路要求：

1. 普通授权用户在真实 Agent Thread 中提出业务列表任务。
2. Runtime 自主查询，并以 Dataset columns 持久化本地结果。
3. Function trace 显示查询结果 View 由 `create_dataset_view` 交付；不得调用 legacy 源模型/Recordset View Function，也不得在源业务模型创建动态 View。查询和计算所需的其他现有 Function 按任务记录。
4. 浏览器打开 Agent Action，核对结果模型、预期字段、记录展示、排序/搜索/分页与下载（仅验证产品已有能力）。
5. 并行打开原有业务菜单，确认其仍使用既有视图、Action 和权限。
6. 用第二个普通测试用户尝试访问结果链接/行，确认后端隔离。
7. 检查日志、Function 参数、Responses 与 UI 证据，并保存完整调用链。

任务失败、超时或中断均保留报告；未经授权不重跑已执行的真实任务、不切换模型。技术验收确认完整物化、访问隔离、只读及可交付性；业务正确性单独由用户判断。

### 6.4 CC-01 run-03 非 CC-01 历史回归清单及最终处置

在 CC-02 最终集成回归中必须逐项重跑或基于当前源码、测试夹具和环境证据分类下列 11 项历史结果。清单保留 run-03 原始状态，不将其改写为 CC-01 通过项。CC-02 最终 ATR 必须逐项记录：是否重跑、当前实际结果、仍失败/环境未满足/测试契约变化等分类、是否属于 CC-02 范围及实际处置。若问题与 CC-02 无关，保留并说明不修复的范围依据；不得因为分类为历史遗留而省略核查，也不得借机扩大开发范围。

| 测试 / 历史结果 | run-03 实际发现 | CC-02 最终回归核对 |
|---|---|---|
| `TestWdAgentKnowledgeCatalog.test_static_migration_is_exact_idempotent_and_reports_conflicts` — FAIL | 静态迁移夹具数量不一致（实际 6、预期 11）。 | 在当前目录/数据库基线核对夹具、幂等行为与冲突报告；只处理 CC-02 范围内原因。 |
| `TestWdAgentKnowledgeTransfer.setUpClass` — ERROR | 测试库 `res_partner.autopost_bills` 为 NOT NULL 且无默认值，阻断 Partner 夹具创建。 | 使用受控测试库与兼容测试夹具重跑；不得修改生产 schema。 |
| `TestWdAgentLocalScriptExecutor.test_result_reference_scope_and_script_errors_do_not_leave_partial_output` — FAIL | Worker 不可用时返回 `script_sandbox_unavailable`，旧断言期待 `script_execution_failed`。 | 配置并验证本地 Worker 前置条件后重跑，记录当前实际错误契约。 |
| `TestWdAgentLocalScriptExecutor.test_script_reads_local_rows_computes_result_and_generates_native_view` — FAIL | 测试环境没有预加载 Local Python Worker Image。 | 在可用本地 Worker 上回归 Dataset→Worker→View 链路。 |
| `TestWdAgentLocalScriptExecutor.test_worker_cannot_read_application_config_write_files_or_use_network` — ERROR | Worker 环境未满足，隔离断言未执行完成。 | 在可用 Worker 上核对配置读取、文件写入及网络边界。 |
| `TestWdAgentLocalScriptExecutor.test_worker_resource_limits_and_wall_timeout` — ERROR | Worker 环境未满足，资源与超时断言未执行完成。 | 在可用 Worker 上重跑资源限制及超时断言。 |
| `TestWdAgentLocalViewResults.test_local_search_has_no_fixed_cap_and_returns_only_reference_metadata` — ERROR | `autopost_bills` NOT NULL 错误阻断测试夹具。 | 兼容测试库初始化后回归完整 local 查询及返回摘要。 |
| `TestWdAgentLocalViewResults.test_relation_projection_and_multiple_refs_are_merged_deduplicated_locally` — ERROR | 同一测试库 schema 错误阻断夹具。 | 兼容测试库初始化后回归关系投影和合并去重。 |
| `TestWdAgentResultProjection.test_complete_projection_uses_stable_pages_larger_than_one_batch` — ERROR | 同一测试库 schema 错误阻断夹具。 | 回归稳定分页与多批次投影。 |
| `TestWdAgentResultProjection.test_local_projection_resolves_many2one_path_and_computes_values` — ERROR | 同一测试库 schema 错误阻断夹具。 | 回归 Many2one 路径投影与计算。 |
| `TestWdAgentResultProjection.test_materialization_failure_logs_redacted_exception_phase_and_batch_position` — ERROR | 同一测试库 schema 错误阻断夹具。 | 回归物化异常日志脱敏及批次定位。 |

共 11 项历史结果：3 Fail、8 Error。完整原始日志在 CC-01 的 `evidence/cc01-l1-l2-run-03.log`。完整 `/odoo/action-<id>` SPA 页面曾因本地 website 静态资源返回 500；该环境现象不属于以上 11 项单测结果，但必须在 CC-02 浏览器 UI 执行时记录它当前是否仍复现及分类。所有 11 项和该 UI 环境现象均须在 CC-02 最终报告明确给出实际处理结果。

## 7. CC-01 依赖与关闭条件

CC-02 开始前必须确认：

- CC-01 已 CLOSED。
- 功能权限、Object Access 和 owner/resource 校验接口已稳定并通过对应测试。
- 没有以群组成员唯一性判断 owner 的剩余路径。
- CC-02 变更不复制权限并集代码或直接读取 ACL 表。
- CC-01 已关闭报告及 run-03 原始日志可读取；11 项非 CC-01 历史失败/错误已逐项纳入最终集成回归。
- SRS/TDD 修订基线已批准。

完成后提交 CC-02 IHR、ATR、真实任务 HVR、浏览器 UI 证据和 Final Acceptance Report。失败记录和未验证项原样保留，等待用户关闭批准。

## 8. 明确约束与架构对照

本 CC 只完成既定 Dataset List View、旧 Agent 业务 Action 迁移及其验收，不新增 Business API，不重建 Local Data Workspace，不新增业务结果正确性门禁，不改变模型策略。保留现有 Odoo ORM、Local Python、结果模型、View Generator、CC-01 权限及资源 owner 机制。普通业务 Action、View、菜单及其现有权限不变。

以下对照仅用于方案评审，不构成额外运行时门禁或独立审批流程：

| 原则 | 结论 | 本 CC 的依据/边界 |
|---|---|---|
| NP-01 本地任务规划器 | 符合 | 由 LLM 选择现有查询、Dataset、转换及交付 Function；不编码任务计划。 |
| NP-02 预设计未知任务解法 | 符合 | 四项 TV 是验收样例，不形成固定生产任务流程。 |
| NP-03 工程补偿模型能力 | 符合 | 不因单次真实任务失败新增 Runtime 能力。 |
| NP-04 企业知识重复探索 | 符合 | 继续使用现有 Mapping/Skill；不扩大知识建设范围。 |
| NP-05 复杂 Prompt 替代知识 | 符合 | 只修订既有 Function 指令以反映契约，不塞入任务业务规则。 |
| NP-06 专项 Skill | 符合 | 不为 TV 编写专项 Skill。 |
| NP-07 过度建设知识平台 | 符合 | 不新增知识目录、审批或自动知识组件。 |
| NP-08 完整数据传模型 | 符合 | 数据保留在 Odoo/Workspace，只向模型返回引用、结构和摘要。 |
| NP-09 任意行数截断 | 符合 | 稳定分页完整物化；现有限制导致未完成时明确报告。 |
| NP-10 重建 ORM | 符合 | 源数据继续由 Odoo ORM 查询。 |
| NP-11 临时数据耦合业务数据 | 符合 | 结果保留在独立临时 Dataset，不修改源业务行。 |
| NP-12 重建 Python 引擎 | 符合 | 复用 Local Python；不增加 DSL/计算框架。 |
| NP-13 LLM 执行大规模计算 | 符合 | LLM 组织调用，本地程序对本地数据计算。 |
| NP-14 转移复杂度到中间层 | 符合 | 不增加固定编排器、聚合引擎或计划解释器。 |
| NP-15 业务验证器替代用户 | 符合 | 不做业务结果 Oracle；业务正确性由用户判断。 |
| NP-16 混合业务与技术风险 | 符合 | 权限、只读及完整物化是技术/安全边界，业务含义仍由用户判断。 |
| NP-17 过度限制隔离区执行 | 符合 | 不限制 Python 正常计算方式；只保留既有隔离和资源边界。 |
| NP-18 程序污染正式业务数据 | 符合 | Dataset 只读交付；转换输出新 Dataset，不写正式业务模型。 |
| NP-19 重建 ERP 展示能力 | 符合 | 复用 Odoo 原生 List/Search View 与 Window Action。 |
| NP-20 强制所有任务同一路径 | 符合 | 仅 Agent 自定义查询结果 List View 走 Dataset；普通查询及原生业务界面可用现有路径。 |
| NP-21 单次失败转开发 | 符合 | 真实任务失败须按既有工程规范分类，不自动扩展范围。 |
| NP-22 测试变运行时门禁 | 符合 | HVR/回归要求留在验收侧，不加入生产任务成功门禁。 |
| NP-23 诊断失败阻断任务 | 符合 | 诊断证据缺失如实记录，不因报告写入另设运行时阻断。 |
| NP-24 重复建设/验证 | 符合 | 复用 CC-01 关闭证据及既有 Workspace 能力，只验证变更影响面。 |
| NP-25 功能未完整前人工验收 | 符合 | TV 安排在 L1/L2 集成之后的 CC-02 完整业务阶段。 |
| NP-26 以先进性扩大范围 | 符合 | 不引入新技术平台或架构组件。 |
| NP-27 原则变新审批门禁 | 符合 | 本表仅为文档评审记录，不建立自动合规门禁。 |
| NP-28 代码复用混淆 Function 语义 | 符合 | `create_dataset_view` 是唯一明确的查询结果 View 语义；旧入口明确拒绝。 |
| NP-29 让模型试错理解隐含规则 | 符合 | Tool Schema、描述、执行校验同步表达 Dataset 来源及只读/完整结果契约。 |
| NP-30 通用错误掩盖可操作错误 | 符合 | 保留安全且可操作的资源、完整物化和技术错误分类。 |
| NP-31 Workspace 强制中转 | 符合 | 仅用户要求自定义查询 List View 时生成完整 Dataset；不强迫一般查询、原生业务 Action 或所有任务物化。 |
| NP-32 未审工具契约归因模型 | 符合 | 真实任务问题先核对知识、Schema、参数、运行错误和环境，再分类。 |
| NP-33 未理解原生能力先造替代品 | 符合 | 复用 Odoo ORM/原生视图、现有 Workspace/Worker 和 CC-01 检查，不增加替代引擎。 |

**治理参考：**《ERP Agent 架构设计思想 V1.2》《ERP Agent 建设与验证指南 V1.1》《ERP Agent 负向架构设计原则 V1.3》《ERP Agent Security Policy V1.4》。以上对照不修改这些上位治理文件。
