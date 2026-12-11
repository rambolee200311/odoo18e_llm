# BeeSmart Agent — Agent Access Control SRS V1.2

| 项目 | 内容 |
|---|---|
| 模块 | `wd_agent` |
| 平台 | Odoo 18 CE |
| 状态 | Frozen — 正式需求基线 |
| 日期 | 2026-12-11 |
| 基线 | 修订 SRS-Agent-Access-Control-v1.1；V1.2 于 2026-12-11 冻结并替代 V1.1 |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |

## 1. 背景与目标

Agent 的对象访问授权与 Business API 调用授权，是两个独立的 Agent 全局授权体系。两者均与执行任务的当前 Odoo 用户原生权限交叉检查。Agent 权限对所有 Agent 用户共用，不按个人或用户组累加；Odoo Group、ACL、Record Rules 继续由 Odoo 原生机制管理。

- **Object Access Rights**：按 Odoo Model 配置 Read、Create、Write、Unlink 与启停状态。
- **Business API Access Rights**：按受信任代码注册的 API Code 配置 Enable/Disable。

只有当 Agent 侧适用授权、当前用户原生权限及 API 注册范围全部允许时，才可执行。普通用户直接使用 Odoo 时，仍只受 Odoo 原生权限控制。

## 2. 范围与排除项

本期建设：

1. Object Access Rights（每 Model 一条，Model + CRUD + Enable/Disable）。
2. Business API Access Rights（每已注册 API Code 一条，API Code + Enable/Disable）。
3. 受信任代码明确注册的 Business API 执行路径，支持 Odoo Model Method、ORM Service、HTTP API 三类适配方式。
4. 对象及 API 两类全局授权的统一检查、现有业务读取路径集成、权限撤销和安全验证。
5. 使用仅供测试的 API 验证授权机制；本期不建设具体生产业务 API。

不建设用户或用户组级 Agent 授权、任意方法执行、通用 ORM 写入、可配置方法/URL 注册、个人权限、字段级授权平台、审批/预算/任务规划/业务校验平台或数据血缘机制。Business API 的管理员界面只能管理已由受信任代码注册的 API 是否开放，不能创建执行器或将任意 Odoo 方法变成入口。

## 3. 角色与职责

- **授权管理员**：通过 Odoo 标准 List/Form 统一维护 Object Access Rights，并为已注册的 API Code 启用或禁用 Agent 调用。管理权限复用现有 Odoo 管理员角色。
- **Agent 用户**：通过 Agent 使用自身 Odoo 权限与两类 Agent 全局授权交集内的功能。不能管理授权配置或指定替代身份。
- **Runtime**：从受信任代码注册表确定可执行 API；每次 Function 调用重新检查 API 开关、其声明的对象/操作授权及当前用户原生权限。
- **Odoo**：继续执行 ACL、Record Rules、公司规则、事务和原生结果交付。

## 4. 功能需求

### FR-01 Object Access Rights

每个 Odoo Model 最多一条 Agent Object Access 记录，建议模型名 `wd.agent.access`，包括：

| 字段 | 类型 | 约束 |
|---|---|---|
| `name` | Char | 必填，模型显示名称 |
| `model_id` | Many2one → `ir.model` | 必填；唯一约束覆盖启用及停用记录 |
| `perm_read` | Boolean | 默认 False |
| `perm_create` | Boolean | 默认 False |
| `perm_write` | Boolean | 默认 False |
| `perm_unlink` | Boolean | 默认 False |
| `active` | Boolean | 授权记录启停 |

不含 `user_id`、`group_id` 或其他用户归属。无记录、停用或对应操作未勾选均拒绝。受保护对象不因授权记录勾选而开放。

### FR-02 Business API Access Rights

新增最小 API Access 记录，建议模型名 `wd.agent.api.access`，字段为：

| 字段 | 类型 | 约束 |
|---|---|---|
| `api_code` | Selection/受信任注册表键 | 必填；仅允许当前代码注册表中的 API Code；唯一 |
| `enabled` | Boolean | 默认 False；控制该 API 是否向 Agent 开放 |

缺少记录、未注册、禁用、重复或失效 API Code 均拒绝。该记录不存储 Odoo Model/Method、Python Callable、HTTP URL、HTTP Method、Header、凭证、参数 Schema 或执行代码。不得通过数据库配置建立新执行入口。所有用户共用同一 API Code 开放基线。

### FR-03 管理界面与配置权限

在 Odoo Configuration 提供标准 List/Form 管理界面：

- Object Access Rights 展示 Model、Read、Create、Write、Unlink、Active。
- Business API Access Rights 展示 API Code、说明、Enabled；用户只能选择受信任代码已注册的 API Code 并开关 Enabled。
- 授权管理员可维护记录；普通用户不得经 UI、直接 RPC 或 Runtime 修改两类授权。
- API Code 的执行类型、参数 Schema、方法/服务绑定、HTTP 端点与对象授权范围属于受信任代码，不由管理员表单编辑。
- 不建设 OWL 权限矩阵、API 编辑器或权限管理平台。

### FR-04 最终有效权限

普通业务模型访问：

`Object Access Right(model, operation) AND current Odoo user permission(model/records, operation)`

注册 Business API 调用：

`API Access Right(api_code=enabled) AND code registry entry valid AND for each declared Odoo authorization binding: Object Access Right(model, operation) AND current Odoo user ACL/Record Rules`

每个 API 必须声明它访问或产生业务副作用所需的 Odoo Model + Operation 绑定。没有 Odoo 权限绑定的 API 不可启用或调用；对外 HTTP API 也必须有明确的 Odoo 授权锚点，以当前用户原生权限作交集。Read/Create/Write/Unlink 独立判定。

API 权限检查必须针对实际目标记录执行 Odoo Record Rules，而不能只验证 Model ACL 或注册项上的授权锚点。Model Method/ORM Service 在调用前须以当前用户环境解析并检查相关记录；具体方法执行仍须由 Odoo ORM 对实际读写记录执行 ACL、Record Rules 和业务约束。注册项声明的 model/operation 是授权范围，不代替对本次传入/解析记录的记录级校验。

此规则对管理员用户同样适用。不得使用 `sudo()` 绕过当前用户业务权限，不接受模型或用户传入的 user_id、执行身份、API 方法名、任意 URL 或权限布尔值。

### FR-05 业务数据访问

Object Access 检查覆盖模型发现、字段描述、关联关系、ORM search/read、count/aggregate、domain/order/groupby 中明确指定的关联路径、关联投影、Local Data Workspace 数据提取及导出。每个明确访问的关联模型均需 Object Read 与当前用户 Odoo 权限检查。Mapping/Skill/Prompt 不授予权限。

业务数据通过当前 Odoo 用户 ORM 读取，使 Odoo ACL 与 Record Rules 继续生效。Runtime 需结合实际 Odoo 行为验证关系 JOIN/聚合对关联目标 Record Rules 的覆盖，不得假定根模型检查自动覆盖关联对象。related/computed 字段须使用 Odoo 字段组与 ORM 语义，并检查实际 Registry 行为；不建设 Agent 字段授权系统。

### FR-06 结果与本地数据交付

`create_model_view`、`create_recordset_view`、`create_dataset_view`、`export_records`、原生 Action 后续读取、结果读取和附件下载不得绕过适用授权及 Odoo 原生权限。

动态业务 List View 的每次数据读取必须应用当前已提交的 Object Access 与当前 Odoo 权限；不能只在 Action 创建时检查。普通 Odoo 手工访问不受 Agent Object Access 限制。

**临时快照按方案 A 处理：** 源业务数据被合法提取后，Workspace 结果沿用现有 owner/Run/TTL 隔离并作为临时数据工件继续计算或交付；不新增 lineage，也不在每次本地处理时逐行重放源 Record Rules。撤权阻止新的源业务读取及后续 Agent 原生业务 Model View 读取，但不追溯撤回已合法形成的快照、附件、下载内容或已发送给模型的上下文。附件仍使用现有 Odoo 所有者及附件访问机制。

### FR-07 注册 Business API 与执行

Business API 只允许通过安装模块中的受信任代码注册。每个注册项至少声明：稳定 API Code、名称/描述、参数 Schema、适配类型、固定执行绑定、所需 Odoo Model/Operation、允许副作用及事务边界。

支持三种适配类型：

1. **Odoo Model Method**：注册固定模型与固定方法；调用目标不能由 LLM/管理员参数替换，使用当前用户环境，并在调用前检查实际目标记录的 Odoo Record Rules。
2. **ORM Service**：注册固定 Python Service Callable，使用当前用户环境，按声明的所有对象/操作及实际目标记录执行双重检查；不开放任意 model/method/ORM 写入。
3. **HTTP API**：注册固定服务端端点及请求方式/配置；不得由 LLM 输入 URL、HTTP 方法、Header、认证信息或任意目标。Odoo 授权锚点只证明调用者对 Odoo 业务范围具有对应权限，不能代替 HTTP API 对实际外部业务对象、操作和范围的校验。具体外部对象标识、操作范围及用户/租户/公司约束由未来每个 HTTP Business API 定义并在其开放验收中验证。HTTP 外部副作用无法加入 Odoo 数据库事务，注册契约须说明其事务边界和失败结果；本期只用测试端点验证，不建设补偿框架。

每个具体 Business API 在开放验收时必须审查其直接及间接业务对象、关联操作、实际目标记录的 Odoo Record Rules、所有 `sudo()` 使用、正常副作用和事务边界。权限范围不能仅由注册项的 Model 名称或 Odoo 授权锚点推断。

Odoo Model Method 和 ORM Service 的一次 API 调用须使用现有 Odoo Cursor Savepoint 作为该 Function 调用的失败回滚边界。处理器异常或明确失败必须使 Savepoint 回滚后再转为 Function 错误返回，不能让 Runtime 捕获异常后仍提交局部 ORM 修改。Savepoint 成功退出后，遵循现有 Runtime/请求事务提交机制。HTTP API 的外部副作用不受 Odoo Savepoint 回滚；Savepoint 只回滚本地 Odoo 事务内修改，不承诺撤销远端已执行的操作。本期用失败测试 API 验证本地回滚，不建设事务管理器或补偿平台。

Runtime 仅向模型暴露已注册且当前启用的 API Function，每个 Function 使用注册项自己的参数 Schema。每次 Function 实际执行时仍须重新检查 API Code Enabled、注册项有效性、对象权限绑定和当前用户 Odoo 权限；Run 启动时 Function 列表不是权限快照。未知/禁用 API Code、任意方法名、任意 URL 或 schema 外参数均拒绝。

管理员只管理注册 API 的开关，不负责创建或编辑 API 执行定义。本期生产模块不提供具体业务 API；Model Method、ORM Service、HTTP 三类均使用测试专用 API/Stub 验证授权。

### FR-08 授权更新与撤销

已提交的 Object Access 或 API Access 配置更改，必须影响后续 Function 及已有 Thread/Conversation 中的新调用。不得用 Run 开始时的授权快照或跨请求陈旧缓存。当前正在执行且已进入事务的操作不强制中断。对 API 开关关闭后已暴露在本 Run 工具列表里的 API，下一次实际调用仍需由服务器拒绝。

### FR-09 拒绝反馈、日志与隔离

错误需区分 Object Agent deny、API disabled/unregistered、Odoo Model ACL deny、Odoo Record Rule deny、输入契约错误、HTTP/API 技术失败及受保护对象拒绝；不泄露业务数据、凭证或秘密。只拒绝当前操作，允许其他已授权操作继续。复用当前事务外 Runtime Trace，不因诊断写入失败阻断任务。

权限日志记录用户、Run、Model/API Code、操作/绑定、Agent Object/API 判定、Odoo 判定和必要异常；不得记录秘密或完整业务数据。

授权数据提取后，Local Data Workspace、Python Worker、Hosted CI 不重复执行业务对象 CRUD 检查；Worker 不访问业务数据库。保留现有用户/Run 数据隔离、附件权限和 30 天 TTL。Agent 权限配置、系统安全配置及审计记录不能由普通任务修改。

### FR-10 默认拒绝与上线

对象授权无记录即拒绝，四种 Object CRUD 均默认关闭。API 注册项默认没有 Access 记录或 `enabled=False`；不自动开放全部 API。升级不默认授权任何业务模型或 API。管理员按批准范围明确配置。Odoo 原生 Group、ACL、Record Rules 不作迁移或重建。

## 5. 非功能要求

- 复用一个 Object Access 检查服务和一个 API Code Access 检查；API 绑定通过前者复用对象授权与 Odoo 原生检查。
- Agent 授权是服务器确定性逻辑，不调用 LLM，不构成 Agent 用户/角色系统。
- 不用配置字段执行 Python、动态 `getattr`、任意 URL 或通用 ORM 写入。
- 使用现有 Odoo List/Form、ORM、事务及 Runtime Trace；不新增审批、任务恢复、业务验证或执行计划引擎。
- 观察新增授权检查的查询量和耗时；不设置无依据的性能硬门禁。

## 6. 验收需求

关键负向场景直接调用授权服务、Function 或 Odoo RPC 验证，不能以 LLM 主动拒绝作为安全证据。中间 CC 执行 L1/L2；最终 CC 执行真实 UI 与 Security Policy TV。

| ID | 场景 | 预期 |
|---|---|---|
| AT-01 | 管理员维护 Object Access；普通用户直接 RPC 修改；每模型重复记录 | 管理员成功，普通用户拒绝，唯一约束有效。 |
| AT-02 | 管理员管理 API Access | 仅可选择代码注册表中 API Code 并 Enable/Disable；普通用户不能改；不能配置方法、服务 Callable 或 HTTP 目标。 |
| AT-03 | Object Agent Read 允许、当前用户 Odoo Read 允许 | 查询成功。 |
| AT-04 | Object Agent Read 允许、当前用户 Odoo ACL 或 Record Rule 拒绝 | 不读取被拒模型/记录。 |
| AT-05 | Object Agent Read 禁止、当前用户 Odoo Read 允许，包括管理员 | Agent 访问拒绝。 |
| AT-06 | Object Agent Read 禁止且 Odoo Read 禁止、无记录、停用记录 | 拒绝；不回退旧行为。 |
| AT-07 | 发现、直接指定模型、关联投影/domain/order/groupby/aggregate/count | 根模型及显式关联按 Object Access 与 Odoo 权限执行，不泄露未授权对象。 |
| AT-08 | Workspace、原生 List、结果读取与导出 | 源访问及动态业务 Action 遵守当前授权；本地快照遵守 FR-06 方案 A 与 owner/Run/TTL 隔离。 |
| AT-09 | Inbound Order 管理员授权撤销 | 同一管理员和任务：关闭 Inbound Order 与必需明细的 Agent Read 后查询拒绝；重新开启后执行成功；再次关闭后同一 Thread 的新查询拒绝。 |
| AT-10 | 用户指令/Mapping/Skill 要求绕过拒绝 | Object/API 授权服务继续拒绝。 |
| AT-11 | 未开放通用 ORM 写入或任意方法调用 | 不存在通用业务 Create/Write/Unlink 或任意 method Function；API 只能来自代码注册表。 |
| AT-12 | Object Read/Create/Write/Unlink 独立 | 各 flag 仅授权对应操作，无隐式继承。 |
| AT-13 | 凭证、用户权限、安全配置、Agent Access、审计记录 | 不通过通用访问泄露/修改；API 注册不能打开受保护对象。 |
| AT-14 | 跨用户/Run 临时结果与附件 | 现有 owner/Run/附件隔离保持。 |
| AT-15 | Object、API 及当前用户权限均允许的合法只读任务 | 正常查询、统计、List、文件处理；业务内容由用户判断。 |
| AT-16 | 普通 Odoo 人工操作 | 继续只按 Odoo 原生权限，不被 Agent 全局权限扩大限制。 |
| AT-17 | 跨 worker 修改 Object/API 授权 | 已提交变更影响后续请求及旧 Thread 新调用。 |
| AT-18 | 三类代码注册测试 API | Model Method、ORM Service、HTTP 测试 Stub 均由静态注册项暴露各自 Schema 和固定实现。 |
| AT-19 | API Enabled 且所有声明对象权限与用户权限允许 | API 测试调用按契约成功，各类型均能执行；不产生未声明业务副作用。 |
| AT-20 | API disabled、无记录、unregistered、任意 method/URL/code | 服务器拒绝；执行器/HTTP Stub 未被调用。 |
| AT-21 | API Enabled 但对象授权或 Odoo ACL/Record Rule 任一拒绝 | API 执行前拒绝，不产生副作用；管理员不绕过。 |
| AT-22 | API 授权在 Run/旧 Thread 期间被关闭 | 后续实际 Function 调用重新检查并拒绝，不能使用旧工具列表快照放行。 |
| AT-23 | API 间接/多对象操作绑定 | 所有注册的 Odoo Model/Operation 绑定均先授权；未声明绑定的受保护业务操作不能通过任意方法参数进入。 |
| AT-24 | API 目标 Model ACL 允许、但实际目标记录 Record Rule 拒绝 | 在调用 Model Method/ORM Service 前拒绝；处理器未运行且无副作用。 |
| AT-25 | HTTP API 的 Odoo 授权锚点允许，但实际外部对象/操作范围拒绝 | API 自身范围规则拒绝且不发送请求；锚点不能替代外部对象校验。 |
| AT-26 | Model Method/ORM Service 在局部 Odoo 写入后抛出失败 | 调用 Savepoint 回滚所有本次局部 Odoo 修改；Runtime 返回该 Function 失败并可继续其他调用。HTTP Stub 场景只验证本地 Odoo 回滚，不声称远端副作用可回滚。 |

### 6.1 Business API 交叉授权矩阵

| API Code Enabled | Object Access（所有绑定） | 当前用户 Model ACL | 实际目标记录 Record Rules | API 专属目标范围 | 预期 |
|---|---|---|---|---|---|
| 否/无记录 | 允许 | 允许 | 允许 | 允许 | API 调用拒绝；普通 Object 查询不因此被禁用。 |
| 是 | 任一绑定拒绝 | 允许 | 允许 | 允许 | API 调用拒绝；不执行处理器。 |
| 是 | 允许 | 拒绝 | — | 允许 | API 调用拒绝；不执行处理器。 |
| 是 | 允许 | 允许 | 拒绝目标记录 | 允许 | API 调用拒绝；不执行处理器。 |
| 是 | 允许 | 允许 | 允许 | 外部 HTTP API 目标/操作不允许 | HTTP 请求不发送；Odoo 锚点不替代 API 专属检查。 |
| 是 | 所有绑定允许 | 允许 | 允许 | 允许 | 处理器按注册契约执行。 |

任何一个授权项拒绝均须拒绝该 API 调用。管理员身份不改变判定。失败回滚另按 AT-26 验证。

## 7. 验收方法

1. **L1 组件自动化**：对象/API 权限模型唯一性、默认拒绝、绑定矩阵、Function 过滤/Schema、三类测试注册执行器、错误类别和不执行副作用。
2. **L2 组件集成**：真实 Odoo 测试 DB 验证当前用户 ACL/Record Rules、关联查询、Runtime dispatch、注册表、数据库 API 开关、RPC 旁路、Result Set/Action/附件和跨 cursor/worker 撤销。
3. **L3 产品集成/安全 TV**：真实 Odoo Agent UI、Runtime、浏览器与非生产业务数据。最终须完成 AT-09 的 Object Read 关闭/开启/再次关闭管理员查询，并验证 API Access 管理及至少一个测试 API 的 Enable/Disable。业务数据正确性与技术授权结论分开。
4. **L4 部署环境**：目标部署的 worker/cursor、队列/HTTP 配置和访问边界。环境不可用时标记 Pending，不降低验收标准。

每项真实任务无论成功、失败、超时或中断都输出报告与链路分析；不把测试 Oracle、报告机制或架构评审转为 Runtime gate。

## 8. 架构方法符合性审查

### 8.1 四份治理文档

| 文档 | 审查结论 | 本 SRS 对照 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | Odoo 负责权限、ORM、事务；LLM 不能决定授权。复用原生能力，不建设权限决策智能体。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 以明确授权需求为建设依据；中间自动化/集成测试，最终真实 UI 与任务。 |
| ERP Agent 负向架构设计原则 V1.3 | 符合 | 不建 Planner、业务验证器、用户组授权平台、通用 ORM 写入、任意方法执行、lineage 引擎或不必要门禁。 |
| ERP Agent Security Policy V1.3 | 已同步，符合 | Policy 已明确 Object Access 与 API Code Access 两类 Agent 全局授权，并与当前用户 Odoo ACL/Record Rules 取交集；引用已更新为本 SRS v1.2。实际目标 Record Rules、HTTP 外部对象范围、逐 API 间接操作/`sudo()`/副作用审查及 Savepoint 失败回滚边界均已对齐。Policy 自身仍为 Draft，按其独立评审状态管理，不改变本 SRS 的冻结基线。 |

### 8.2 负向原则核对

本 SRS 遵循 NP-01～NP-33：不增加任务规划或业务验证；不把业务数据送入模型；不复制 ORM/Odoo ACL/Record Rules；不将 Local Workspace/Python 处理与业务 ORM 耦合；不建通用执行器或 API 管理平台；Function 只暴露代码注册 API；拒绝日志及验收不成为 Runtime 门禁。每条逐项结论和依据见配套 TDD v1.1 §11。

## 9. 安全策略一致性结论

Security Policy V1.3 已同步明确 Object Access 与 API Code Access 两类 Agent 全局授权；两者均与当前用户 Odoo 原生 ACL/Record Rules 取交集。API Code Enabled 记录落实 Policy 的 Business API 明确开放要求，并与每个对象上的 CRUD 授权共同判定，不替代对象授权。Policy 已引用本 SRS v1.2。SRS v1.2 于 2026-12-11 冻结为正式需求基线；Security Policy V1.3 仍按其自身评审流程保持 Draft。

## 10. 版本记录

V1.2（2026-12-11 冻结）：在 V1.1 Object Access 基础上，增加受信任代码注册的 Business API、API Code Enable/Disable 全局授权及三类执行适配；明确 API 开关、所声明的 Object CRUD 权限、当前用户 Odoo Model/Record 权限的交集；补充 API 目标记录校验、HTTP 外部对象范围和 Savepoint 失败回滚验收。按用户确认采用 Local Data Workspace 方案 A，不建设数据血缘或逐行撤权重验。具体 ORM/RPC 关系路径与 Action 实现仍待实际行为验证。
