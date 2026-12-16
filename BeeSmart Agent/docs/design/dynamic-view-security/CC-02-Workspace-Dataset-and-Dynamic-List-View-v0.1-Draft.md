# CC-02 — Local Data Workspace 与动态 List View 重构

## 1. 文档状态

| 属性 | 内容 |
|---|---|
| 状态 | Draft v0.1，待评审 |
| 目标 | Agent 自定义查询结果统一以 Local Data Workspace Dataset 和临时结果模型交付 |
| 前置依赖 | CC-01 — Unified Authorization Resolution & Resource Ownership 必须已关闭 |
| 验收层级 | L1/L2 + 完整业务链路 + 真实 Agent 任务 + 浏览器 UI |
| 运行范围 | 本地非生产 Odoo；模型使用当前已配置路由，不切换策略 |

## 2. 目标架构决策

### AD-01：查询结果只能通过 Dataset 视图交付

所有 Agent 自定义查询列表，无论简单单模型查询、关联字段投影、筛选/排序还是计算结果，都必须先写入 Local Data Workspace Dataset，再由 wd.agent.result.row 的 List/Search View 展示。

禁止 Agent 查询结果直接在源业务模型创建 ir.ui.view 或业务模型 Action。

### AD-02：服务端强制结果来源

模型提示词不能构成安全边界。Runtime Function 定义、参数校验、最终 Dispatcher 和 View Generator 都要限制结果来源。旧 Function 名称请求不能回落为直接业务模型视图。

### AD-03：业务菜单独立

已有业务 Action、View、菜单和权限保持原样。用户明确要求进入现有业务界面时复用当前上下文已知、经服务端确认的原生 Action；不得创建新业务视图/Action或允许模型执行任意 Action。

### AD-04：CC-01 授权接口复用

CC-02 对源数据查询复用 CC-01 的功能检查、现有 Object Access + 当前用户 ORM 检查及 Dataset owner 校验，不添加另一套授权代码。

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
- 需要 List View 结果时使用 result_mode=local 并构造 Dataset columns；字段投影在 Odoo 服务端完成，结果行不送给模型。
- 只返回 result_ref、Schema、行数和执行摘要，不返回完整业务数据或记录 ID 清单。
- 单模型直接列展示也必须物化为 Dataset，不得以 sample 查询结果创建业务视图。

#### create_dataset_view

- 唯一可用于 Agent 自定义查询结果视图的 Function。
- 输入为 name、view_type=list、单一 result_ref 和可选 Dataset 逻辑列/排序。
- 不接受 model、source domain、source record IDs、替代 res_model 或客户端 Action/View ID。
- 服务端通过 CC-01 owner API 验证 Header owner、Run、TTL、资源状态；验证可见列、可排序列和 Schema。
- 固定创建在 wd.agent.result.row；domain/context 在服务端绑定到目标 Header。
- Action 显式绑定 View ID/Search View ID，返回仅包含用户可打开的 Agent Action 地址及必要摘要。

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

## 5. 历史动态视图迁移

### 5.1 识别条件

迁移对象必须由 Result Header.resource_refs_json 的精确 model/ID、Agent 生成标记/前缀及当前数据库引用情况共同确认。仅视图名称相似或模型相同不足以证明由 Agent 创建。

### 5.2 处理规则

1. 升级前读取所有 Header、Action、View、菜单引用、其他 Action 引用、View priority/active，并生成数据库备份和资源快照。
2. 结果模型为 wd.agent.result.row 的历史 Workspace View/Action 默认保留；修正显式绑定只限确定错误的 Agent 记录。
3. 对确认由 Agent 创建且直接建在业务模型上的历史 Primary View，保留可恢复快照，移出隐式默认视图候选集合并停用。
4. 对唯一对应的 Agent Action，移除旧 source-model View 绑定并使其旧结果 domain 不再执行；保留记录作为迁移痕迹。迁移脚本必须使用已验证的 Odoo 字段/行为，不假设 ir.actions.act_window 有 active 字段。
5. 普通业务 View、Action、菜单、ACL/Record Rules、用户组或组成员一律不改。
6. 来源不明、被非 Agent Action 引用、或不能安全停用/中和的资源保持不变，列入迁移报告，不自动猜测和删除。
7. 所有动作可由升级前数据库备份恢复；测试环境中验证迁移重复执行幂等。

## 6. 执行链路与验收

### 6.1 L1 自动化

- Function 工具定义只包含 create_dataset_view 结果视图路径，不公开两个 legacy view Function。
- 直接调用旧 Function 名称时服务端拒绝，数据库无 View/Action 副作用。
- 单模型的 local columns、关系字段投影、transform_result 和 Python 输出都返回可用 Dataset ref。
- 无效、过期、错误 owner、错误 Run、不可见字段和非法排序均拒绝。
- Dataset View 固定 result row model；传入替代模型/domain/action ID 不能改变目标。
- Action 显式绑定准确的 List/Search View ID。
- 对 Agent View 的默认选择隔离和 priority 有回归覆盖。
- 安全权限拒绝不误映射为 result_unavailable；普通无效/过期 ref 不泄露其他用户数据。
- 迁移识别/执行只触及精确 Agent 资源，重复执行无额外变化。

### 6.2 L2 组件集成

- 通过 Odoo ORM 完成授权查询→Dataset 写入→结果 View/Action创建→Action 域读取→Owner隔离。
- 使用真实非生产用户与现存 ACL/Record Rules 验证读取范围。
- 同一源模型的业务默认 View、多个 Agent Dataset Views 和旧 Agent Views 共存，Odoo 原生菜单仍使用原 View。
- 两个 Agent Action 分别显示自己的 Dataset View，不交叉使用 View/Domain/Header。
- 非 owner 即使加入显示组也不能读取 Dataset 行或打开他人的 Action。
- 迁移报告、备份恢复和重复运行核验完整。

### 6.3 完整真实 Agent 任务与浏览器 UI

完整任务只在 CC-01、L1/L2 和测试夹具准备后执行：

1. 普通授权用户在真实 Agent Thread 中提出业务列表任务。
2. Runtime 自主查询，并以 Dataset columns 持久化本地结果。
3. Function trace 显示只调用 create_dataset_view；无源业务视图工具调用。
4. 浏览器打开 Agent Action，核对结果模型、预期字段、记录展示、排序/搜索/分页与下载（仅验证产品已有能力）。
5. 并行打开原有业务菜单，确认其仍使用既有视图、Action 和权限。
6. 用第二个普通测试用户尝试访问结果链接/行，确认后端隔离。
7. 检查日志、Function 参数、Responses 与 UI 证据，并保存完整调用链。

真实任务业务结果由用户最终判断；自动化不设置业务成功门禁。每个实际模型任务单独记录实际 Model ID、Responses 状态与数量、Function 调用及返回、Token/缓存数据（如 Provider 返回）、耗时、交付物、异常和可核实费用信息。任务失败、超时或中断均保留报告，不擅自重跑或切换模型。

### 6.4 CC-01 run-03 非 CC-01 历史回归清单

在 CC-02 最终集成回归中重跑或针对现行测试/环境分类下列历史结果。此清单保留原始状态，不将其改写为 CC-01 通过项，也不授权扩大 CC-02 产品开发范围。最终 ATR 逐项记录通过、仍失败或环境未满足。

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

共 11 项历史结果：3 Fail、8 Error。完整原始日志在 CC-01 的 `evidence/cc01-l1-l2-run-03.log`。完整 `/odoo/action-<id>` SPA 页面曾因本地 website 静态资源返回 500；该环境现象不属于以上非 CC-01 单测清单，仍须在本节真实浏览器 UI 验收时重新观察。

## 7. CC-01 依赖与关闭条件

CC-02 开始前必须确认：

- CC-01 已 CLOSED。
- 功能权限、Object Access 和 owner/resource 校验接口已稳定并通过对应测试。
- 没有以群组成员唯一性判断 owner 的剩余路径。
- CC-02 变更不复制权限并集代码或直接读取 ACL 表。
- SRS/TDD 修订基线已批准。

完成后提交 CC-02 IHR、ATR、真实任务 HVR、浏览器 UI 证据和 Final Acceptance Report。失败记录和未验证项原样保留，等待用户关闭批准。
