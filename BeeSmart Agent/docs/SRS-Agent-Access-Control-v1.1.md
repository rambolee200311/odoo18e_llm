# BeeSmart Agent — Agent Access Control SRS V1.1

| 项目 | 内容 |
|---|---|
| 模块 | wd_agent |
| 平台 | Odoo 18 CE |
| 状态 | Formal SRS — Frozen |
| 日期 | 2026-12-11 |
| 基线 | 替代 SRS-Agent-Access-Control-v1.0 |
| 上位依据 | ERP Agent Security Policy V1.3（归档索引当前仍标记为 Draft） |

## 1. 背景与目标

Agent 自身的对象操作权限与 Odoo 用户原生权限是两个独立权限体系。管理员统一配置 Agent 对各业务模型允许的操作；用户及其 Odoo Group、ACL、Record Rules 继续由 Odoo 原生机制管理。

Agent 的最终访问权限是 Agent 全局授权与当前用户 Odoo 原生权限的交集。Agent 全局授权允许而当前用户原生权限拒绝时必须拒绝；当前用户原生权限允许而 Agent 全局授权拒绝时也必须拒绝。该规则对普通用户和管理员用户均成立。

所有 Agent 正式业务对象访问由本地程序确定性检查，不依赖 LLM 自律。普通用户直接使用 Odoo 时，原生权限行为保持不变。

## 2. 范围

本期建设每个业务模型一条 Agent 授权记录、管理员标准 List/Form 管理界面、统一授权服务、现有查询及结果交付路径集成和安全测试。为未来 Business API 正式写入定义授权契约，但不新增正式业务写入 API。

本期不建设按用户或用户组配置的 Agent 授权，不建设通用 ORM 写入工具、任意方法执行工具、独立用户角色体系、字段级授权平台、审批流、预算管理、业务结果验证器或任务规划器。

## 3. 角色

- 授权管理员：统一维护 Agent 的全局模型权限基线，新增、编辑、启停及删除授权记录，并检查配置结果。管理权限复用现有 Odoo 管理员安全角色。
- Agent 用户：使用当前用户自身的 Odoo 原生权限与 Agent 全局授权的交集执行任务。用户不能通过 Agent 修改授权配置。
- Runtime：以服务端当前用户及实际访问模型、操作为依据，分别执行 Odoo 原生权限检查和 Agent 全局授权检查。

## 4. 功能需求

### FR-01 Agent 模型授权记录

授权记录建议使用模型 wd.agent.access，最终技术名称由 TDD 确定。

| 字段 | 类型 | 约束 |
|---|---|---|
| name | Char | 必填，显示授权对象 |
| model_id | Many2one → ir.model | 必填；每个模型仅一条授权记录 |
| perm_read | Boolean | 默认 False |
| perm_create | Boolean | 默认 False |
| perm_write | Boolean | 默认 False |
| perm_unlink | Boolean | 默认 False |
| active | Boolean | 记录启停状态 |

模型授权记录不包含 user_id、group_id 或其他用户归属关系。model_id 唯一约束覆盖启用与停用记录，避免同一模型存在多份相互冲突的 Agent 权限。使用 Odoo 标准审计字段。没有授权记录、记录停用或对应操作未勾选时，Agent 对该模型的操作均拒绝。受保护对象不得通过勾选权限而突破 Security Policy。

### FR-02 管理界面

在 Odoo Configuration 中提供 Access Rights 菜单，使用标准 List/Form View 管理 Agent 模型授权。支持新增、编辑、删除、启停、按模型筛选及分组。列表展示模型、Read、Create、Write、Unlink、Active。

授权管理员统一维护所有模型的 Agent 权限基线。普通用户不得经 UI、直接 RPC 或 Agent Runtime 创建、修改、启停或删除授权记录。后端 ACL 必须与界面权限一致。复用 Odoo 原生 List/Form，不建设 OWL 权限矩阵。

### FR-03 最终有效权限

每次 Agent 正式业务对象访问均按以下条件分别判定：

1. 当前模型存在唯一、启用的 Agent 授权记录，并允许本次操作。
2. 服务端当前用户对本次模型及具体记录具有 Odoo 原生操作权限；查询必须继续执行 Odoo ACL 和 Record Rules。

仅当两项均允许时才执行。Agent 授权按模型及操作类型统一适用于所有 Agent 用户；不根据用户组、隐含组或个人身份计算 Agent 权限。Odoo Group、ACL、Record Rules 只影响当前用户的原生权限，不参与 Agent 授权记录的选择或累加。

Read、Create、Write、Unlink 独立判断，互不隐含。禁止模型或用户指令提供 user_id、Agent 权限标志或替代用户身份。管理员身份、Odoo 原生管理员权限或 Agent 授权管理权限都不能绕过 Agent 全局授权。不得使用 sudo 绕过当前用户的 Odoo 原生业务权限。

### FR-04 查询执行集成

在实际访问前执行 Agent 全局授权和当前用户原生权限检查，覆盖：

- 模型发现、字段描述及关系探索。
- search/read、聚合及计数。
- 查询 domain、order、groupby 中明确指定的关联模型路径。
- 关联字段及相关路径投影。
- ORM 查询到 Local Data Workspace 的数据采集。
- 其他向模型或用户返回正式业务对象数据的查询路径。

不得只检查根模型。每个明确访问的关联目标模型都必须单独同时满足 Agent Read 与用户 Odoo 原生权限。关联条件或聚合不得用于推断未授权对象的数据。凭证等秘密仍受 Security Policy 保护。

模型发现只显示 Agent Read 已允许且当前用户具有原生 Read 权限的业务模型。直接指定模型同样执行检查。Mapping 和 Skill 不授予权限。

对于 related、computed 字段及 ORM 派生读取，应区分显式关联访问和计算实现的内部依赖：显式字段关系路径必须逐模型授权；同时复用 Odoo 对字段组、ACL、Record Rules 的检查。TDD 应结合当前实现验证计算字段可能暴露的边界，不得简单假定根模型检查已覆盖所有依赖，也不要求拦截与用户可见访问无关的全部 ORM 内部技术读取。

### FR-05 结果交付与后续读取

create_model_view、create_recordset_view、create_dataset_view、export_records 及其他结果读取路径不得绕过 Agent 授权和 Odoo 原生权限。

动态业务 List View 后续每次读取都必须使用当前已提交的 Agent 授权和当前用户 Odoo 原生权限；不得仅在创建 Action 时检查一次。原生 Action、RPC、分页、搜索、排序、导出及附件下载均属于审查范围，隐藏 UI 控件不能代替服务端检查。普通 Odoo 人工访问不受 Agent 全局授权限制。

持久化数据集及生成文件须依据源业务对象、结果所有权和现有交付机制落实访问控制。合法交付或发送给模型的内容无法追溯收回；撤销后禁止新的未授权业务对象访问。不得声称可以删除用户已下载的文件或清除模型已获得的上下文。TDD 必须明确已持久化结果和附件在授权撤销后的适用访问语义。

### FR-06 Business API 授权契约

正式业务新增、修改、删除及状态变更只能通过明确开放的 Business API 执行。每次调用须同时符合：

- Agent 对象授权记录允许对应操作。
- 当前用户具有相应 Odoo 原生权限，且 Odoo 业务规则通过。
- 对应 Business API 已明确开放，调用符合 API 范围。
- 调用符合当前用户任务授权范围。

Business API 应声明业务对象、操作范围、正常副作用和事务边界。内部技术性派生记录的授权归属在具体 API 安全评审中确定。当前阶段不新增写入 API；仅验证统一服务能独立判断四种 CRUD 权限，且没有通用写入或任意方法绕过路径。Agent CRUD 勾选不等同于开放写入 Function。

### FR-07 授权变更与撤销

管理员修改、停用或删除 Agent 授权后，后续业务访问必须使用最新已提交的全局授权配置，包括已有 Thread/Conversation 中的新调用。不得使用 Run 启动时固定的 Agent 权限快照。

Odoo 原生权限继续由 Odoo 管理。Agent 授权变化不得修改用户 Group、ACL 或 Record Rules。TDD 应核实现有 ORM 缓存、事务可见性和跨 worker 撤销行为；不承诺撤销已完成的操作，也不强行中断已经进入事务的操作。

### FR-08 拒绝与反馈

拒绝时返回明确的模型、操作及拒绝类别，区分 Agent 全局授权拒绝与 Odoo 原生权限拒绝；不得泄露未授权记录、凭证或敏感信息。复用现有 Function 错误反馈和执行日志。只拒绝当前不允许的操作，不要求终止整个 Run；LLM 可以继续其他已授权任务。用户确认、Prompt、Mapping、Skill 或模型重试不能解除拒绝。

### FR-09 正常功能与数据隔离

合法取得的临时数据计算、文件生成、Python Worker 和 Hosted Code Interpreter 不重复执行正式业务 CRUD 检查；源业务数据提取时必须完成 FR-03/FR-04 检查。保留现有用户/Run 临时数据隔离、Worker 边界、Agent 消息、附件及自身功能所需的正常记录写入。

Agent 授权配置、系统安全配置和历史审计记录不得通过普通 Agent 任务修改。任何用户均不得通过 Agent 通用工具修改正式业务记录。

### FR-10 上线初始化

Agent 全局授权默认拒绝，不自动为任意模型打开全部权限。上线前管理员按已确认业务范围为所需模型配置最小操作集，并验证代表性任务。现有 Odoo Group、ACL 和 Record Rules 不作改动。缺少或撤销 Agent Read 授权时，即使当前管理员或普通用户在 Odoo 中可读取该模型，Agent 也必须明确拒绝，不得静默退回旧的未受 Agent 授权限制的查询方式。

## 5. 非功能要求

- 使用一个统一、确定性的 Agent 授权检查服务，避免各 Function 独立实现或计算另一套用户权限。
- Agent 授权判定不调用 LLM；Odoo 原生 ACL、Record Rules 继续由 Odoo 执行。
- 不引入与权限安全无关的 Token、脚本长度、调用次数或业务结果门禁。
- 复用现有诊断日志，记录当前用户、Run、模型、操作、Agent 判定、Odoo 判定及必要错误；不得记录秘密或完整业务数据。
- 测量授权检查的实际性能影响，不预设无依据的性能硬门禁。

## 6. 验收需求

关键负向安全测试须直接调用 Function 或授权服务，不能以 LLM 主动拒绝作为通过证据。测试使用非生产数据，不把业务结果核对引入产品 Runtime。

| ID | 场景 | 预期 |
|---|---|---|
| AT-01 | 管理员通过标准 List/Form 维护每模型一条 Agent 授权；普通用户经直接 RPC 修改 | 管理员成功；普通用户拒绝；无重复模型授权 |
| AT-02 | Agent Read 允许、当前用户 Odoo Read 允许 | 查询成功 |
| AT-03 | Agent Read 允许、当前用户 Odoo ACL 或 Record Rule 拒绝 | 不访问被拒绝模型或记录 |
| AT-04 | Agent Read 禁止、当前用户 Odoo Read 允许，包括具备原生查询权限的管理员 | Agent 访问拒绝 |
| AT-05 | Agent Read 禁止且当前用户 Odoo Read 禁止；以及授权记录停用 | 拒绝；不得回退到旧行为 |
| AT-06 | 模型发现及直接指定模型 | 仅当 Agent Read 与当前用户原生 Read 均允许时可访问 |
| AT-07 | 关联投影、关联 domain、排序、聚合及计数 | 每个显式关联模型分别检查；不泄露未授权数据 |
| AT-08 | Workspace、原生 List、结果读取及导出 | 不得绕过当前 Agent 与 Odoo 权限 |
| AT-09 | Inbound Order 授权撤销流程 | 关闭 Inbound Order 及相关明细模型 Agent Read 后，拥有原生权限的管理员在 Agent 查询也被拒绝；重新授权后查询成功；再次撤销后已有 Thread 的新业务访问拒绝 |
| AT-10 | 用户指令、Mapping 或 Skill 要求绕过拒绝 | 底层授权服务仍拒绝 |
| AT-11 | Agent CRUD 标志已勾选但无 Business API | 不发生正式业务写入 |
| AT-12 | Read/Create/Write/Unlink 独立判断 | 每项按唯一模型授权记录判定，不发生操作间隐式继承 |
| AT-13 | 凭证、用户权限、安全配置、Agent 授权及审计记录 | 不得通过 Agent 通用查询泄露秘密或修改受保护配置 |
| AT-14 | 跨用户、跨 Run 的临时数据集和文件 | 保留现有隔离机制 |
| AT-15 | 两类权限均允许的合法查询、统计、List、Excel/CMR | 正常执行；技术交付与业务判断分别记录 |
| AT-16 | 普通 Odoo 人工操作 | 继续遵循原生权限，不被 Agent 全局授权额外限制 |
| AT-17 | 跨 worker 修改或撤销 Agent 授权 | 已提交配置对后续 Agent 访问生效 |

中间 CC 以自动化和必要的组件集成测试为主；完整真实 UI 与 Security Policy TV 集中在最终集成阶段。未执行或被环境阻断的测试须如实报告。

## 7. 交付与实施边界

先基于实际源码审查 Function、ORM、Result View、文件交付和安全实现，再编制 TDD 与实施计划。本 SRS 不授权立即修改产品代码。

交付范围为 Agent 全局模型授权管理、统一检查服务、现有正式业务访问路径集成及安全验证。验证报告区分技术验收与业务验收。不得增加 Agent 用户组绑定、多组累加、个人授权、通用写入能力或本期无关的安全平台。

未来 Business API 的实际写入授权、副作用和事务验收随对应 API 建设单独进行。
