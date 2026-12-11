# IP-CC-01 — Object Access Rights v1.0

| 文档属性 | 内容 |
|---|---|
| 状态 | Closed — 用户验收通过；L1/L2 PASS |
| 版本 | v1.0 |
| 日期 | 2026-12-11 |
| SRS 基线 | [SRS-Agent-Access-Control-v1.2（Frozen）](../SRS-Agent-Access-Control-v1.2.md) |
| 技术设计 | [TDD-Agent-Access-Control-v1.1（Frozen）](TDD-Agent-Access-Control-v1.1.md) |
| 实施计划 | [Implementation-Plan-Agent-Access-Control-v1.1（Frozen）](Implementation-Plan-Agent-Access-Control-v1.1.md) |
| 计划阶段 | IP-CC-01 — Object Access Rights |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 Revised Draft |

## 1. 目标

交付按 Odoo Model 配置的 Agent 全局 CRUD 授权基础，包括最小授权记录、管理员标准 List/Form 管理界面和可供后续 CC 复用的对象操作检查方法。授权基线对所有 Agent 用户相同；每次实际业务访问仍须与当前 Odoo 用户的 ACL/Record Rules 取交集。

本 CC 只建设 Object Access Rights 基础，不把检查全面接入现有 Runtime 访问路径。该接入属于 IP-CC-03；本 CC 不执行 LLM 或完整用户任务验证。

## 2. 冻结范围

### 2.1 数据模型

新增 `wd.agent.access`，字段与冻结 SRS 一致：

| 字段 | 类型 | 本 CC 约束 |
|---|---|---|
| `name` | Char | 必填，授权行显示名称；按现有 Odoo 模型约定维护。 |
| `model_id` | Many2one → `ir.model` | 必填；数据库唯一约束对启用与停用记录均生效。 |
| `perm_read` | Boolean | 默认 `False`，只表达 Read。 |
| `perm_create` | Boolean | 默认 `False`，只表达 Create。 |
| `perm_write` | Boolean | 默认 `False`，只表达 Write。 |
| `perm_unlink` | Boolean | 默认 `False`，只表达 Unlink。 |
| `active` | Boolean | 启停该授权记录；记录缺失或停用一律拒绝。 |

模型不得增加 `user_id`、`group_id`、个人/用户组授权、公司范围、额外审批状态或通用业务写入入口。安装、升级及创建新记录都不得隐式开放任一 CRUD 操作。

### 2.2 管理界面与权限

- 菜单路径为 **BeeSmart Agent → Configuration → Agent Security → Object Access Rights**。`Business API Access Rights` 将作为 `Agent Security` 下的同级菜单预留，仅预留位置，不在本 CC 创建 API 授权模型、动作或菜单项。
- 在 Odoo Configuration 下提供 Odoo 原生 List/Form View，字段为 Model、Read、Create、Write、Unlink、Active。
- 仅 `base.group_system` 管理员可通过界面及 ORM/RPC 维护授权记录；普通用户不得读取或修改授权配置。
- 不新增 OWL 权限矩阵、授权管理平台或业务用户自助授权界面。
- 管理员能维护 Agent 授权，不代表管理员通过 Agent 访问业务模型时可绕过 Agent grant 或 Odoo 原生权限。
- 不修改业务模型 ACL、Record Rules、用户组或正常 Odoo 人工操作的授权行为。

### 2.3 最小检查方法

按 TDD §5.1，在授权模型中实现私有对象操作检查方法（建议 `_check_model_operation(model_name, operation, records=None, run_key=None)`，最终签名服从现有源码约定）：

1. 只接受 Read/Create/Write/Unlink 四种操作，并确认目标 Model 可用。
2. 以窄范围 `sudo()` 读取 Agent 授权配置；缺失、停用或对应 flag 为 False 时默认拒绝。
3. 对业务模型及实际目标记录使用当前用户环境执行 Odoo 原生 ACL/Record Rules 检查；不得 `sudo()` 业务模型或目标记录。
4. SRS/Security Policy 保护对象仍拒绝，Agent 授权勾选不得解除保护。
5. 不跨请求或 Run 缓存授权结果；授权变化对下一次检查可见。在途事务不要求被中止。

此检查方法仅供后续授权接入复用；本 CC 不改造 Model Discovery、ORM Query、Local Data Workspace、View Generator、Action/RPC 或其他 Runtime 入口。

## 3. 明确排除项

- 不建设 Business API Access Rights、注册表或 API Adapter（IP-CC-02）。
- 不将 Object 检查接入全部业务查询、关系访问、结果交付及原生 Action 路径（IP-CC-03）。
- 不建设用户组或个人 Agent 权限、权限继承/累加、审批流程、策略引擎或通用 ORM 拦截器。
- 不开放通用正式业务 Create/Write/Unlink，不实现生产业务 API。
- 不进行 LLM、真实业务任务、最终 Security Policy TV 或 PVT 验证。
- 不因本 CC 增加 SRS 范围、Prompt、Mapping、Skill、Tool Schema 或 Runtime 行为。

## 4. 依赖、实施边界与交付

### 依赖

- SRS v1.2、TDD v1.1、Implementation Plan v1.1 均已冻结。
- 本 CC 自身须经评审批准后才授权实施；冻结文档不构成实施授权。
- 使用独立测试数据库/项目规定的 Odoo 测试环境，不接触生产业务环境。

### 交付物

1. `wd.agent.access` 模型及唯一约束。
2. 管理员 ACL 与标准 List/Form View、Configuration 菜单。
3. 私有、默认拒绝的 Object Access 检查方法。
4. 针对本 CC 范围的自动化测试与必要组件集成验证。
5. 按项目规范形成 IHR、ATR、执行报告及可复核测试证据。

## 5. 验证方案与验收标准

本 CC 的验证限于 L1 与 L2，不调用真实 LLM。

### 5.1 L1：组件自动化测试

针对同一操作，组件测试必须覆盖完整的 Agent grant 与当前 Odoo 用户原生权限交叉矩阵：

| Agent 对象授权 | 当前用户 Odoo 原生权限 | 预期 |
|---|---|---|
| 允许 | 允许 | 检查通过。 |
| 允许 | 拒绝 | 由当前用户 ACL 或目标记录 Record Rule 拒绝。 |
| 拒绝 | 允许 | 由 Agent Object Access 拒绝，包括 Odoo 管理员用户。 |
| 拒绝 | 拒绝 | 拒绝；任何一层拒绝都不能被另一层覆盖。 |

| 覆盖需求 | 测试内容 | 通过标准 |
|---|---|---|
| SRS AT-01 | 创建相同 `model_id` 的第二条记录；包括第一条记录已停用的情况；检查管理员与普通用户对授权模型的操作。 | 唯一约束始终拒绝重复 Model；管理员获准维护；普通用户直接 ORM/RPC 维护被 Odoo ACL 拒绝。 |
| SRS AT-05 | 使用 Odoo 原生 Model/Record 权限允许的环境，检查 Agent Read grant 为 False，包括管理员用户身份。 | 私有检查方法因 Agent grant 拒绝；不得因 Odoo 管理员身份绕过。 |
| SRS AT-06 | 分别覆盖无授权行、停用行、Agent Read 禁止且 Odoo Read 也禁止。 | 均默认拒绝，不回退到旧查询行为；拒绝类别可由组件测试明确断言。 |
| SRS AT-12 | 分别测试四个 CRUD flag；一个操作允许、其他三个关闭。 | 仅对应操作通过 Agent grant 判定；无隐式 CRUD 继承。 |
| SRS FR-01/FR-03 | 检查字段定义、默认值、唯一性及管理员配置访问。 | 字段符合 SRS；四个 CRUD flag 默认为 False；没有个人/用户组授权字段；普通用户不能维护配置。 |

### 5.2 L2：组件集成验证

- 在规定的 Odoo 测试数据库中安装/升级模块，确认模型、ACL、菜单和 List/Form 正常注册。
- 使用系统管理员在真实 Odoo UI 创建、编辑、停用一条授权记录；确认字段显示与保存状态正确。
- 使用普通测试用户验证菜单/API 不提供授权配置访问，直接 ORM/RPC 读取和写入均被拒绝。
- 通过检查方法分别验证允许、缺失、停用、flag 关闭的结果，并确认当前 Odoo 用户的原生权限仍参与检查。
- 检查安装及升级没有改变业务模型 ACL、Record Rules、管理员 Agent 业务访问边界或普通用户的 Odoo 人工操作权限。

### 5.3 验收结论边界

只有上述 L1/L2 证据齐备且通过，才可判定 IP-CC-01 的组件与集成验收通过。该结论不表示全 Runtime 授权已接入，不替代 IP-CC-03 或 IP-CC-04，也不表示 SRS 全部验收通过。

## 6. 安全策略符合性

本 CC 按 SRS v1.2 与 Security Policy V1.3 Revised Draft 落实双授权边界：Agent CRUD grant 是全局基线，Odoo ACL/Record Rules 是当前用户原生权限，二者独立；Agent 侧允许不能抬高用户权限，Odoo 管理员身份也不能绕过 Agent grant。

授权配置只控制 Agent 是否可尝试相应对象操作，不自行执行正式业务写入。后续任何正式业务写操作仍须由 IP-CC-02/03 中明确注册及授权的 Business API 提供；本 CC 不创建该入口。

## 7. 架构治理符合性

已对照归档索引所列最新方法论文档：ERP Agent 架构设计思想 V1.2、ERP Agent 建设与验证指南 V1.1、ERP Agent 负向架构设计原则 V1.3；同时检查 Security Policy V1.3 Revised Draft。NP-01～NP-33 逐项结论如下，无例外：

| 原则 | 结论 | 本 CC 的依据 |
|---|---|---|
| NP-01 本地任务规划器 | 不适用 | 不处理用户任务规划。 |
| NP-02 预设未知任务方案 | 符合 | 仅实现 SRS 明确的 Model CRUD 授权，不预设任务流程。 |
| NP-03 不工程化补偿模型能力 | 符合 | 授权是冻结 SRS 的基础能力，不针对模型执行失败增建机制。 |
| NP-04 不重复探索业务知识 | 不适用 | 不修改 Mapping/Skill 或业务模型发现。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 不适用 | 不改 Prompt 或知识内容。 |
| NP-06 不写单任务 Skill | 不适用 | 不新增 Skill。 |
| NP-07 不过度建设知识平台 | 符合 | 不建设知识或授权管理平台。 |
| NP-08 不把完整数据交模型 | 符合 | 不改变模型数据传输路径。 |
| NP-09 不以行数限制替代能力 | 符合 | 不增加数据量限制。 |
| NP-10 不重复 ERP ORM | 符合 | 使用 Odoo 原生 ACL/Record Rules，不复制 ORM 权限机制。 |
| NP-11 临时与正式数据分离 | 符合 | 不改变 Local Data Workspace 与正式业务数据边界。 |
| NP-12 不建 Python 替代引擎 | 不适用 | 不改 Python Worker。 |
| NP-13 LLM 不做大规模计算 | 不适用 | 不涉及数据计算。 |
| NP-14 不把复杂度转移中间层 | 符合 | 单一 grant 模型及私有检查方法，不增中间授权引擎。 |
| NP-15 不建业务正确性验证器 | 符合 | 测试只验证授权技术行为。 |
| NP-16 区分业务/技术风险 | 符合 | 本 CC 只处理确定性权限边界，不推断业务正确性。 |
| NP-17 不过度限制隔离执行 | 符合 | 不更改 Worker/隔离区能力。 |
| NP-18 不直接污染正式业务 | 符合 | 不提供通用 ORM 写入或业务执行能力。 |
| NP-19 复用 ERP 展示 | 符合 | 使用 Odoo 原生 List/Form 与 Configuration。 |
| NP-20 不强制统一链路 | 符合 | 本 CC 不规定 Runtime 工具链；各入口集成留给 CC-03。 |
| NP-21 不以单次失败加需求 | 符合 | 建设范围来自冻结 SRS，不由单次 PVT 推导。 |
| NP-22 验收不成 Runtime 门禁 | 符合 | L1/L2 仅用于开发验收，不进入生产 Runtime。 |
| NP-23 日志失败不阻任务 | 不适用 | 不增加任务诊断日志写入门禁。 |
| NP-24 不重复已验证能力 | 符合 | 复用 Odoo ACL/Record Rules、标准视图与事务机制。 |
| NP-25 不强制中间用户验收 | 符合 | 本 CC 以自动化和组件集成为主，不要求真实业务任务验收。 |
| NP-26 不扩大范围 | 符合 | API 授权与 Runtime 全路径接入分别属于后续 CC。 |
| NP-27 不把方法论做门禁 | 符合 | 架构原则只用于本设计审查，不增加产品校验。 |
| NP-28 Function 语义清晰 | 不适用 | 不新增或修改模型可见 Function。 |
| NP-29 不靠模型试错契约 | 不适用 | 不改变工具契约或模型交互。 |
| NP-30 错误可操作 | 符合 | 组件拒绝原因应能区分无记录、停用、操作未授权及 Odoo 原生拒绝；不扩建错误平台。 |
| NP-31 Workspace 非强制 | 不适用 | 不改变 Local Data Workspace。 |
| NP-32 区分模型/工具问题 | 符合 | L1/L2 直接检查授权服务，不把模型行为作为安全证据。 |
| NP-33 优先原生能力/API | 符合 | 复用 Odoo Model、ACL、Record Rules、List/Form 与事务。 |

| 治理文档 | 结论 | 依据 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | 明确智能与确定性职责边界；权限检查由 Odoo 确定性执行。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | CC 有清晰范围、依赖、L1/L2 验收及报告要求，不以中间组件替代最终任务验收。 |
| ERP Agent 负向架构设计原则 V1.3 | NP-01～NP-33 均符合或不适用 | 逐项依据见上表；无例外。 |
| ERP Agent Security Policy V1.3 Revised Draft | 符合 | Agent 全局 grant 与当前用户原生权限取交集；不提供通用写入或提权路径。Policy 本身仍按独立评审流程管理。 |

本 CC 无架构例外，无需额外用户决策。

## 8. 评审状态

IP-CC-01 v1.0 已按评审意见冻结并完成实施。用户已确认验收通过，L1/L2 均为 PASS，本 CC 正式关闭。IHR、ATR、执行报告及原始证据已归档。本 CC 不调用真实 LLM、不执行完整业务任务；CC-02 另行评审契约后执行。
