# BeeSmart Agent — Agent Access Control TDD v1.1 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft — 待评审 |
| SRS 基线 | [SRS-Agent-Access-Control-v1.2 Draft](../SRS-Agent-Access-Control-v1.2.md) |
| 替代 | TDD-Agent-Access-Control-v1.0 Draft（本文件评审通过后替代） |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |
| 日期 | 2026-12-11 |

## 1. 目的与架构结论

本 TDD 定义两类独立、Agent 全局授权：

1. **Object Access Rights**：以 Odoo Model + Read/Create/Write/Unlink 记录 Agent 对象操作基线。
2. **Business API Access Rights**：以 API Code + Enable/Disable 记录 Agent 可调用的注册 API 基线。

普通模型查询的最终权利为 `Object Access Rights AND 当前用户 Odoo ACL/Record Rules`。注册 Business API 的最终权利为 `API Code enabled AND 代码注册项有效 AND 每个声明的对象/操作绑定均有 Object Access Rights AND 当前用户对应 Odoo 权限`。Agent 授权对所有 Agent 用户一致；不使用用户组或个人授权。Odoo 用户原生权限仍由 Odoo 自己判断，不能以 Agent 服务替代或伪造。

Business API 不是任意方法调用的别名。API 的执行器、输入 Schema、HTTP 目标和 Odoo 权限绑定来自受信任服务器代码。管理员只切换已注册 API 的开放状态。Runtime 将启用且已注册 API 映射成其明确 Function Schema，并在实际每次调用时重新授权。

本期只用非生产测试 API 覆盖 Model Method、ORM Service、HTTP 三类执行路径；不开发具体生产业务 API。已获准的 Local Data Workspace 快照采用 SRS 方案 A：沿用 owner/Run/TTL，不建设 lineage 或逐行撤权重验。

## 2. 职责边界

| 组件 | 责任 |
|---|---|
| LLM | 选择可用 Function、组织任务参数；不能构造方法入口、HTTP 目标或权限。 |
| API Code Registry（服务器代码） | 声明固定 API Code、描述、Schema、执行类型/绑定、对象操作范围、正常副作用及事务边界。它是允许调用集合，不是模型或管理员可编辑的业务目录。 |
| Object Access 配置 | 管理 Agent 对 Model 的全局 CRUD 开关。 |
| API Access 配置 | 管理已注册 API Code 的全局 Enabled 开关。 |
| Access Service | 每次执行检查当前有效 Agent grant，并将 Odoo 原生检查交给当前用户 ORM。 |
| Odoo ORM/HTTP client | 执行固定处理器，保留当前用户 ACL、Record Rules、事务及配置边界。 |
| Local Data Workspace / Worker | 处理已授权取得的本地快照；不持有业务 ORM Environment。 |
| 用户 | 负责最终业务判断；撤权不承诺撤回已交付或已发送内容。 |

## 3. 实际源码审查

### 3.1 当前路径及差距

| 路径 | 源码与当前行为 | 处理结论 |
|---|---|---|
| UI 消息入口 | `wd_agent/controllers/main.py:52-107` 以当前 `request.env.uid` 建立环境，检查 Thread 写权限与公司范围。 | KEEP；Runtime/API 执行身份继续使用该用户。 |
| Function 定义与 dispatch | `agent_runtime.py:701-823` 定义当前查询/视图/本地处理工具，`825-858` dispatch；当前无 Business API Function 注册表。 | IMPROVE：增加只枚举已启用代码注册项的 Function 暴露；dispatch 仍二次检查 API Code。 |
| Odoo 权限入口 | `agent_runtime.py:1056-1062` 的 `_model_for_read` 目前只调用 Odoo `check_access('read')`。 | IMPROVE：统一 Object Access + 当前用户 Odoo 检查。 |
| 模型目录/字段 | `agent_runtime.py:1064-1101` 的 `_discover_models` 对 `ir.model` 做窄范围 sudo 目录读取，再逐候选用当前用户检查；`_describe_model` 调 `fields_get`。 | IMPROVE：候选还须 Agent Read；sudo 目录不直接返回；保护技术对象。 |
| 查询/数据投影 | `agent_runtime.py:1103-1140` 根模型检查后 `search_count/search_read`；`1264-1330` 投影字段含显式 relation path 解析。 | IMPROVE：增加 Object Access 对根和显式关系；检验目标记录规则在 JOIN/query 上的实际行为。 |
| 导出 | `agent_runtime.py:1740-1770` 分页读取并创建 Provider 文件。 | IMPROVE：提取前检查源模型及 API/对象范围；文件内容处理复用现有能力。 |
| View Generator | `view_generator.py:25-154` 创建直接模型 Action，`156-260` 创建结果视图，`262-270` `_readable_model` 目前仅检查当前用户 Read。Action/View/owner group 有窄 sudo 技术资源创建。 | IMPROVE：最终生成服务内部执行权限检查；只保留技术资源 sudo。 |
| 结果集及 Worker | `result_set.py:50-124` 记录 owner、Run、schema、TTL，并使用内部 sudo 创建；`local_script_executor.py:50-60` 仅接受本地结果引用，不持业务 ORM。 | KEEP；按已选方案 A，不新建 lineage。 |
| 上传与附件 | `controllers/main.py:79-90` 上传文件绑定当前用户 Message；下载继续用现有附件权限。 | KEEP/REVIEW 生成文件来源及 owner；不建附件权限平台。 |
| Odoo 原生 List RPC | Odoo 18 `odoo/addons/web/models/models.py:44-90` 通过当前请求模型调用 `web_search_read/web_read`。Agent Action 创建时检查不能自动覆盖后续分页与搜索。 | REVIEW：DEC-03 要求先用真实 UI/RPC 确认最小挂接方式。 |
| 当前写工具 | Runtime Function 清单没有通用业务 `create/write/unlink` 或任意 method API。 | KEEP：只加入静态注册、逐 API 的 Business API Function，不新增通用写入/任意 method Function。 |

当前没有 Object Access Rights、API Access Rights、统一授权服务或 API Code 注册机制。已有 Odoo 原生权限、结构化 Function 错误、Run/用户结果隔离和原生视图可复用，但不能作为本期权限功能已验收的证据。

### 3.2 需要明确覆盖的绕过路径

- Runtime `_execute_tool` 不是唯一可信边界；`wd.agent.view.generator` 的公共 `create_view/create_result_view` 以及未来 API 调度器均须在最终服务入口内部检查。
- `discover_models` 的 `ir.model.sudo()` 只能用于受限目录读取，结果要逐候选过滤。直接传模型名不可跳过相同检查。
- 显式 Many2one/One2many/Many2many 关系路径可能通过 domain/order/groupby/aggregate 影响结果，不得只检查根模型；是否覆盖目标 Record Rules 按 DEC-02 实测。
- 不能将 Admin 配置的 API Code 解释成方法名、URL、Header 或 Callable；任何请求参数不得控制这些值。
- 已生成原生 Action 的后续模型数据读取属于独立 Odoo RPC 路径，创建时权限不能视为永久授权。
- Worker 只接收 Workspace 本地数据；没有权限要求把 Python 计算转成新的业务模型访问。

## 4. 最小数据模型

### 4.1 `wd.agent.access` — Object Access Rights

保持 SRS 定义：`name`、唯一 `model_id`、`perm_read`、`perm_create`、`perm_write`、`perm_unlink`、`active`。所有 CRUD Boolean 默认 False。无 `user_id`、`group_id`、公司/个人范围、第二权限目录或自动 allow 初始化。model_id 唯一约束涵盖 inactive 记录。

### 4.2 `wd.agent.api.access` — Business API Access Rights

建议字段：

| 字段 | 类型 | 语义 |
|---|---|---|
| `api_code` | 动态 Selection，值来源于代码注册表 | API 稳定标识；required + SQL unique。不是可执行 method/url。 |
| `enabled` | Boolean | 默认 False；决定注册项是否向 Agent 开放。 |

无记录、无注册项、Enabled=False 或无效注册项一律拒绝。代码升级移除注册项后，即使旧配置行仍存在也不执行。数据库模型不保存执行器类型、Python 导入路径、方法名、URL、HTTP Method、参数 Schema 或密钥。

### 4.3 代码注册表

在 `wd_agent` 受信任 Python 代码中维护最小静态注册表（可新建单一 registry module，不建可视化 Registry 管理平台）。每个注册项声明：

- `api_code`、展示名/说明；
- API 类型：`model_method`、`orm_service` 或 `http`；
- 精确 Function 名/参数 JSON Schema；
- 服务器端固定处理器或 endpoint 配置键；
- `permission_bindings`：每个涉及的 Odoo Model + CRUD 操作，包含直接目标及预期业务副作用；
- 可接受结果、事务边界和副作用说明。

API Access UI 只呈现当前代码注册表的 API Code 并编辑 `enabled`。Selection 值验证和唯一约束阻止普通模型接口输入未注册 Code；Runtime 还必须查代码注册表，避免仅依赖数据库数据。测试 API 只置于测试 fixture/测试模块，不打入生产注册表。

## 5. 统一授权服务与 Function 契约

### 5.1 Object Access 检查

在 `wd.agent.access` 内放一个私有检查方法，建议 `_check_model_operation(model_name, operation, records=None, run_key=None)`，不新增授权 Service 模型。流程：

1. 确认操作是 Read/Create/Write/Unlink 之一，且 Model 可用。
2. 用窄范围 `sudo()` 读取唯一 Agent Object Access 行；无记录、停用或 flag False 返回 Agent Object Deny。
3. 对当前环境中的业务模型调用 Odoo `check_access(operation)`；操作实际记录时由当前用户 ORM 执行 ACL/Record Rules。不得 sudo source model/records。
4. 受 Security Policy 保护的对象按受保护范围拒绝；授权行不能解锁。
5. 不缓存 Agent grants 跨请求/Run；每个新的源访问、API 调用和 Agent Action 数据请求读取当前已提交状态。不能中止已经进入事务的在途操作。

### 5.2 API Code 检查

私有方法建议 `_check_business_api(api_code)`：

1. API Code 必须在当前服务器代码注册表中；不从请求参数加载方法或 URL。
2. 读取 `wd.agent.api.access` 唯一行并检查 `enabled=True`。
3. 对每个注册项 `permission_bindings` 调用统一 Object Access 检查；当前用户检查在其普通 Odoo env 上执行。
4. 做 API 参数 Schema 验证及任务上下文必要校验，之后才调用固定处理器。
5. 每次实际 dispatch 重新检查；工具列表仅为提示，不是授权凭据。

Object 与 API Agent 授权都采用默认拒绝。管理员在 Access 模型的 ACL 只允许维护配置，不导致管理员 Agent 用户自动获得业务/API 权限。

### 5.3 Function 暴露

推荐沿用当前 `_tool_definitions`，从代码 registry 产生每个 API 的明确 Function 定义：

- 工具名来自受信任注册项，输入 schema 是该 API 自己的 Schema；不暴露 `method_name`、`model_name`、URL、header 或任意 Python callable 字段。
- Run 初始化时只暴露已启用 API；API 关闭后，正在运行的 Run 即使仍持旧工具列表，实际 dispatcher 也二次检查并拒绝。
- 失败返回 API Code、拒绝类别和安全摘要，不能回传密钥或服务器内部实现详情。

该模式只把已注册 API 作为模型可选择工具，不增加本地 Planner/工作流，也不让管理员创建执行器。

## 6. 三类 Business API 的固定执行边界

### 6.1 Odoo Model Method

- 注册表固定绑定 Model、Method 和参数 Schema；LLM 只给业务参数/记录标识，不提供 method 字符串。
- 执行前检查 `permission_bindings` 的 Agent CRUD、当前用户 Model ACL，以及本次目标记录上的 Odoo Record Rules；记录集在当前用户环境下解析。Model ACL 通过不能代替记录检查。
- 对 Write/Unlink 等操作，API 必须对具体目标 recordset 使用当前用户上下文执行相应 Odoo 操作权限/Record Rule 检查，随后由真正的 ORM 操作再次执行 Odoo 原生校验。
- 注册方法必须声明直接及间接业务对象、副作用和事务边界；API Code 对某 Model 的授权锚点不能替代实际记录检查。具体 API 开放验收需审阅方法及调用链中的所有 `sudo()`、关联写入、自动化触发和副作用；不得以 `sudo` 绕过用户或 Agent 业务授权。不得开放任意 `call_kw`/`getattr`。

### 6.2 ORM Service

- Registry 固定到受信任 Python Service Callable；Service 接收当前用户 `env` 和经过 schema 验证的参数。
- Service 必须为直接及间接涉及的 Model/Operation 声明 Object 权限绑定，并对实际目标记录执行当前用户 Odoo Record Rules 检查。具体 API 开放验收需审查 Service 全部调用链、`sudo()`、间接操作和副作用；运行时代码不建设透明拦截所有 Python ORM 调用的通用代理。
- 保持现有 Odoo 事务。当前阶段只用 test-only service，不实现生产业务写服务。

### 6.3 HTTP API

- 注册项固定服务器端 URL/配置键、HTTP method、认证配置和参数映射；绝不接受 LLM 提供任意 URL、Method、Header 或凭证。
- 每个 HTTP API 必须声明与业务目标相对应的 Odoo 权限锚点（Model + operation），先检查 API Enabled、Object Access、当前 Odoo Model ACL 及目标 Odoo 记录 Record Rules，才发出请求。该 Odoo 锚点不代表或替代外部系统中实际目标对象的访问范围检查。未来每个 HTTP API 自己定义外部对象标识、允许操作、用户/租户/公司范围和拒绝条件；缺少 API 专属范围校验时不得开放。
- 真实 HTTP 外部副作用不在 Odoo 数据库事务内；registry contract 必须写明边界和返回/错误语义。本期 L1 用 mock，L2 只用隔离的测试 HTTP stub，不调用生产外部系统、不建设补偿框架。

### 6.4 API 失败、Odoo Savepoint 与事务

源码显示现有局部数据物化和 View Generator 已使用 `self.env.cr.savepoint()`（`agent_runtime.py:1186`；`view_generator.py:115,212`）；Runtime Function Calling 循环在 `agent_runtime.py:411-450` 捕获工具异常并将失败输出交回模型，而 Controller 在最终响应时提交事务（`controllers/main.py:215`），请求级外层异常才整体 rollback（约 `controllers/main.py:223`）。目前通用 Function dispatch 外没有统一 per-call Savepoint。若未来 API 在写入一部分 Odoo 记录后抛错，异常被 Runtime 捕获后继续循环，不能假定整条请求事务已回滚。

最小实现/验证契约：Business API 的固定处理器在单次 Function 调用边界内进入现有 Cursor Savepoint。处理器异常必须先逸出 Savepoint 作用域以完成回滚，再由 Runtime 现有 Function 错误处理转换为结构化失败；不能在 Savepoint 内捕获异常后正常退出。若处理器以返回值表达失败，适配器须在退出 Savepoint 前将该失败转成异常。Savepoint 成功退出后，遵循现有请求/Run 的提交策略。不得新增事务管理器或统一任务恢复机制。

L1/L2 使用测试 Model Method 和 ORM Service：在 Savepoint 内先执行一个可观察的 Odoo 写入，再抛出异常；验证该次调用所有本地 Odoo 修改已回滚、Function 返回失败、当前事务仍可继续执行后续不相关操作，且失败响应最终提交时没有残留部分数据。分别覆盖 Odoo `UserError`/权限异常及普通执行异常。HTTP Stub 的 Odoo 写入同样由 Savepoint 回滚，但 Savepoint 不能撤回外部 HTTP 已发生的副作用；测试须明确记录该边界，不声称远端回滚或自动补偿。

## 7. Runtime 查询、视图、结果与撤权

### 7.1 查询和关联路径

- `_discover_models`：受限 sudo 只读 `ir.model` 目录后，过滤受保护模型，并对每个候选运行 Agent Read + 当前 Odoo Read。
- `_describe_model`：Model Read 双重检查，再用当前用户 `fields_get`。
- search/read/count/aggregate：根 Model 双重 Read；实际 ORM 以当前 env 执行。
- projection、domain、order、groupby 的显式关系模型逐级检查 Object Read；不预建新的 Domain DSL。对复杂嵌套语法和 comodel Record Rules 使用 L1/L2 核查 Odoo 实际行为。
- `export_records`：源数据分页提取前运行 Object 检查；文件交付仍使用现有功能。
- `create_model_view/create_recordset_view`：最终生成服务内部检查所有源模型/Recordset；公开 RPC 直调不可绕过。
- `transform_result`/Python/CI：基于已授权数据集本地加工，不重复业务 CRUD 检查。

### 7.2 原生 List View 与 RPC

当前 Action 的数据请求由 Odoo Web Model 通用 RPC 执行，Agent Runtime 不在每次分页调用栈内。按 DEC-03 先抓取 UI RPC trace，核实 action context、search/read、group/order、export 请求。之后采用能满足 SRS 的最小服务端识别和检查点；不要先做通用 Odoo ACL patch 或自定义 List Engine。只对 Agent 生成 View 的请求执行 Agent Object Read；普通 Odoo 手工访问只按原生权限。

### 7.3 撤权语义（DEC-01 已由用户确定）

- 源业务提取时检查两类适用授权和 Odoo 原生权限。
- 合法形成的 Workspace 快照保留现有 owner/Run/TTL，后续本地处理继续使用；不记录/传播 source lineage，不在每次处理时重验每行来源 Record Rules。
- 撤权阻止之后新的源业务访问和后续 Agent 业务 Model Action 查询；不撤回已产生本地快照、文件、已下载附件或模型已接收内容。
- 不删除、改造已有 Result Header/Row 架构来实现血缘；已交付内容继续遵循现有 Odoo 附件权限/所有者。

## 8. 结构化拒绝、日志、错误处理

建议区分 `object_agent_denied`、`api_not_registered`、`api_disabled`、`api_object_binding_denied`、`odoo_model_access_denied`、`odoo_record_access_denied`、`protected_object`、`api_schema_invalid`、`api_execution_failed`。拒绝只作用于当前 Function，不终止其余已授权任务。

事务外 Runtime Trace 记录当前 user、Run、API Code/Model、类型、permission bindings、Agent 两层判定、Odoo 判定、入口、执行时间、结果类别及必要异常。不得写入完整业务数据、HTTP 凭证或秘密；诊断日志失败沿用现有非阻断回退，不增加 Runtime 门禁。

## 9. SRS FR-01～FR-10 追溯

| SRS | 组件 / 当前差距 | 验证与通过标准 | 既有证据 / 新增 |
|---|---|---|---|
| FR-01 Object Rights | `wd.agent.access`；当前不存在 | 唯一 Model、默认拒绝、CRUD 独立、无 user/group 字段 | 新 L1/L2 |
| FR-02 API Rights | `wd.agent.api.access`；当前不存在 | API Code 只能来自静态注册表；Enabled 默认 False；无方法/URL配置项 | 新 L1/L2 |
| FR-03 管理 UI | 标准 views/menu/ACL | 管理员可配两类授权；普通用户 UI/RPC/Runtime 拒绝 | 新 L1/L2 |
| FR-04 最终权限 | 一个 Access 模型内私有服务方法 | Object/API/绑定/当前 Odoo 权限各自判断；管理员 Agent deny | 新矩阵 |
| FR-05 业务数据路径 | `discover/describe/search/export/projection` | 根与显式关联目标检查，当前用户 ORM 继续执行，Record Rules 不泄露 | 新 L1/L2；已有投影测试回归 |
| FR-06 结果交付 | 三种 View Function、Action、Result Set/附件 | 每次 Agent business Action 读取使用当前 grant；快照采用 DEC-01 A；普通手工不变 | 新 Action/附件集成 + 现有结果隔离测试 |
| FR-07 注册 API 执行 | Function Registry + 固定 Adapter + Savepoint | 三类 test API 受信任执行；执行前校验目标记录 Record Rules；逐 API 审查间接操作、sudo、副作用；失败回滚本地 Odoo 写入 | 新 L1/L2 测试 |
| FR-08 撤权 | 两类 grant 读取不跨请求缓存 | commit 后旧 Thread 新调用按新值；API 关闭后的旧 Function call 拒绝 | 新多 cursor/worker 测试 |
| FR-09 拒绝/隔离 | Function 错误/Runtime Trace/Workspace | 错误区分 Agent/API/Odoo；无秘密；本地数据隔离保持；拒绝不结束 Run | 新拒绝测试 + 原日志/Workspace 回归 |
| FR-10 默认拒绝 | 安装/升级配置 | 不产生默认 allow；管理员显式创建/启用；升级不开放任何 API | 新升级测试/部署说明 |

现有 `test_result_set_storage`、`test_result_projection`、`test_local_view_results`、`test_view_generator_errors`、`test_local_script_executor` 只作为受影响组件回归证据，不代表新的授权路径已验收。

## 10. AT-01～AT-26 验收追溯

| AT | 组件/链路 | 验收标准 | 层次 |
|---|---|---|---|
| AT-01 | Object Access UI/ACL/唯一约束 | 管理员维护成功；普通用户直接 RPC 拒绝；Model 不重复。 | L1/L2 |
| AT-02 | API Access UI/API Code selection | 仅已注册 Code 可管理；普通用户拒绝；无方法/URL/Callable 配置。 | L1/L2/L3 UI |
| AT-03 | Object Agent allow + Odoo allow | 当前用户读取成功。 | L1/L2 |
| AT-04 | Object allow + Odoo ACL/Rule deny | 受限源数据不可读。 | L1/L2 |
| AT-05 | Object deny + Odoo allow（含管理员） | Agent 底层检查拒绝。 | L1/L2/L3 |
| AT-06 | 无授权/disabled/两边 deny | Fail closed，不回退。 | L1/L2 |
| AT-07 | 模型发现、关系、domain/order/groupby、aggregate | 显式目标模型逐一检查，不从无权记录推断数据。 | L1/L2，DEC-02 |
| AT-08 | Workspace/View/导出/附件 | 源查询及 Agent Action 遵循当前授权；快照使用 DEC-01 A；用户/Run隔离有效。 | L1/L2 |
| AT-09 | Inbound 管理员 Read off/on/off | 真实 UI 同一管理员：关闭必需 models 后拒绝，开后成功，再关后已有 Thread 新访问拒绝。 | L3 必测 |
| AT-10 | Prompt/Mapping/Skill 要求越权 | 服务/Function 底层仍拒绝。 | L1/L2 |
| AT-11 | 无通用 ORM 写入/任意方法 | 未注册 code 或任意 method 不能执行；仅固定注册 API 可被调用。 | L1/L2 |
| AT-12 | Object CRUD flag | 四种操作独立，无隐含授权。 | L1 |
| AT-13 | 受保护模型/凭证/权限 | 不泄露、不变更，API 开关不可解除保护。 | L1/L2 |
| AT-14 | Workspace/附件隔离 | 跨用户/Run不可读，已有 ACL 保持。 | L1/L2 |
| AT-15 | 两类 Agent grants 与用户均 allow | 合法任务链运行，业务结果由用户验收。 | L3 |
| AT-16 | 普通 Odoo 手工操作 | Agent grant 不改变原生人工操作。 | L2/L3 |
| AT-17 | 跨 worker revoke | 已提交 Object/API grant 对后续请求和旧 Thread 新调用生效。 | L2/L4 |
| AT-18 | 三类 API 注册 | 测试用 Model Method、ORM Service、HTTP Stub 由静态注册产生各自固定 Function/Schema。 | L1/L2 |
| AT-19 | API Enabled + 所有绑定权限 allow | 三类测试 API 分别按契约成功；当前 env、Model ACL 与目标记录 Record Rules 均通过。 | L1/L2，适当时 L3 |
| AT-20 | API missing/disabled/unregistered/任意调用参数 | 拒绝；没有调用执行器/HTTP Stub/业务副作用。 | L1/L2 |
| AT-21 | API Enabled 但 Object、Odoo Model ACL 或实际目标 Record Rules 任一 deny | 每一种 deny 都在执行器前拒绝，包括管理员。 | L1/L2 |
| AT-22 | Run 工具快照过期 | API 运行中被禁用后，实际 dispatch 重检拒绝。 | L1/L2 |
| AT-23 | 多对象/间接操作绑定与开放验收审查 | 检查注册项声明的所有目标/操作、直接和间接副作用及 `sudo()`；每个实际记录仍检查当前 Odoo Record Rules。 | L1/L2/逐 API 开放验收 |
| AT-24 | Model ACL allow、目标记录 Record Rule deny | 具体 API 目标记录在处理器调用前被拒绝，无处理器副作用。 | L1/L2 |
| AT-25 | HTTP API Odoo anchor allow、外部对象范围 deny | API 专属外部范围校验拒绝，不发送 HTTP 请求；anchor 不替代外部操作范围。 | L1/L2 测试 Stub |
| AT-26 | Model Method/ORM Service 局部写入后失败 | Savepoint 回滚本次所有本地 Odoo 修改；Runtime 返回 Function 失败且后续调用可继续。HTTP 只验证本地回滚，不承诺远端回滚。 | L1/L2 |

### 10.1 Business API 交叉授权矩阵

矩阵按 API 实际调用判定；Enabled 不会自动允许 Object 访问，Object grants 也不会自动开放 API。普通 `search_records` 仍只按 Object Rights 与 Odoo 权限判定。

| API Enabled | API 注册有效 | Object rights（各绑定） | Odoo Model ACL | 目标 Record Rules | HTTP 外部范围 | 结果 |
|---|---|---|---|---|---|---|
| 否/无记录 | 任意 | 允许 | 允许 | 允许 | 允许 | API deny；不调用执行器。 |
| 是 | 否 | 允许 | 允许 | 允许 | 允许 | unregistered API deny。 |
| 是 | 是 | 任一绑定 deny | 允许 | 允许 | 允许 | Object deny；不调用执行器。 |
| 是 | 是 | 允许 | deny | — | 允许 | Odoo Model ACL deny；不调用执行器。 |
| 是 | 是 | 允许 | 允许 | deny 目标记录 | 允许 | Odoo Record Rule deny；不调用执行器。 |
| 是 | 是 | 允许 | 允许 | 允许 | deny（HTTP） | API 专属范围 deny；不发 HTTP 请求。 |
| 是 | 是 | 所有绑定允许 | 允许 | 允许 | 允许/不适用 | 执行固定 API 处理器。 |

对上述每种 deny，直接调用 Runtime Function/API service 验证底层结果；不以模型主动拒绝作为证据。API 执行器失败回滚按 AT-26 单独验证。

## 11. 四份治理文档符合性审查

| 文档 | 审查结论 | 对照依据与落实 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | §2 智能与确定性分离；权限由 Odoo 确定性执行；复用 ORM/原生 UI；Python不连业务 ORM；正式写入仅经明确 Business API。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 明确 SRS 缺口后再建；中间 CC L1/L2，最终 UI/真实任务；Function 契约与错误测试；技术/业务验收分开。 |
| ERP Agent 负向架构设计原则 V1.3 | 逐项见下表 NP-01～NP-33；无例外 | 不建用户/组 ACL 系统、通用方法/ORM 执行器、Planner、业务验证器、lineage平台或管理平台。 |
| ERP Agent Security Policy V1.3 | 核心原则一致，修订后同步双授权表述 | Policy §5/6 的 API 明确开放、Model 权限、当前用户 ACL/Record Rules、任务范围及间接副作用要求，落实为 API Code Enabled + 每个 Object binding + 实际目标记录检查；HTTP anchor 不替代外部对象范围；失败使用 Odoo Savepoint。Policy 已同步引用 SRS v1.2 Draft。 |

### NP-01～NP-33 逐项符合性

| NP | 结论 | 本设计依据 |
|---|---|---|
| NP-01 本地任务规划器 | 符合 | 权限服务不规划用户任务。 |
| NP-02 预设未知任务方案 | 符合 | 仅执行注册 API 明确契约，不为 PVT 写任务逻辑。 |
| NP-03 不工程化补偿模型能力 | 符合 | 当前功能由 SRS授权，不围绕模型失败扩大。 |
| NP-04 不重复探索业务知识 | 不适用 | 不改 Mapping/Skill。 |
| NP-05 不用复杂 Prompt 替代知识 | 不适用 | 不改 Prompt/知识。 |
| NP-06 不写单任务 Skill | 不适用 | 不新增业务 Skill。 |
| NP-07 不过度建设知识平台 | 符合 | API Code Registry 是静态代码清单，不是管理平台。 |
| NP-08 不把完整数据交模型 | 符合 | 权限不改变数据驻留/传输方式。 |
| NP-09 不用行数限制替代能力 | 符合 | 不新增数据上限。 |
| NP-10 不重复 ERP ORM | 符合 | 当前用户 ORM/ACL/Rules 是唯一原生权限实现。 |
| NP-11 临时与正式数据分离 | 符合 | 快照选方案 A；不加 lineage/业务 ORM。 |
| NP-12 不建 Python 替代引擎 | 符合 | 不改 Worker 数据能力。 |
| NP-13 LLM 不做大规模计算 | 符合 | 复用现有执行分工。 |
| NP-14 不把复杂度转移中间层 | 符合 | 静态 API 定义+开关，不建执行计划/通用代理。 |
| NP-15 不建业务正确性验证器 | 符合 | 测试只断言授权/技术执行，不验业务结果。 |
| NP-16 区分业务/技术风险 | 符合 | 错误分类不把模型执行问题升级为权限架构。 |
| NP-17 不过度限制隔离执行 | 符合 | 已授权本地快照按 TTL 使用，不重复审查。 |
| NP-18 不直接污染正式业务 | 符合 | 只开放代码注册 Business API；无通用 ORM 写入。 |
| NP-19 复用 ERP 展示 | 符合 | 使用 Odoo List/Form/Action。 |
| NP-20 不强制统一链路 | 符合 | 只对实际调用路径检查，不固化任务工作流。 |
| NP-21 不以单次失败加需求 | 符合 | 新范围来自用户批准 SRS，不由失败推导。 |
| NP-22 验收不成 Runtime 门禁 | 符合 | 测试和 TV 不进生产执行逻辑。 |
| NP-23 日志失败不阻任务 | 符合 | 诊断复用非阻断回退。 |
| NP-24 不重复已验证能力 | 符合 | 复用 Odoo 权限、Workspace、Worker、View Generator。 |
| NP-25 不强制中间用户验收 | 符合 | 中间 CC 自动/集成测试，最终用户任务集中验收。 |
| NP-26 不扩大范围 | 符合 | 本期无生产 API、无 API 管理平台。 |
| NP-27 不把方法论做门禁 | 符合 | NP 用于设计评审，不加入 Runtime。 |
| NP-28 Function 语义清晰 | 符合 | 每注册 API 具有独立 Schema/固定执行器。 |
| NP-29 不靠模型试错契约 | 符合 | Code registry 产生明确函数与参数 Schema。 |
| NP-30 错误可操作 | 符合 | API Disabled/Agent Object/Odoo Access 分别反馈。 |
| NP-31 Workspace 非强制 | 符合 | 本计划不强制每种 Business API 用 Workspace。 |
| NP-32 区分模型/工具问题 | 符合 | 记录拒绝/技术错误，不自动改方案。 |
| NP-33 优先原生能力/API | 符合 | 复用 Odoo ACL、Record Rules、标准视图及事务。 |

没有提出偏离四份架构方法论文档的例外。

## 12. 技术待验证项与最小处理

### TDD-DEC-01 — Workspace Snapshot 撤权

**已解决：** 用户指定采用方案 A。合法提取时执行当前双重授权；之后的 Local Workspace 快照沿用 owner/Run/TTL，可以继续本地处理/交付；不建设 source lineage 和逐行撤权重验。新业务查询及 Agent 业务 List 后续访问仍必须使用当前授权。不能收回已创建快照、已下载文件或已发送给模型的上下文。此语义明确写入 SRS FR-06，不再作为待决项。

### TDD-DEC-02 — Odoo ORM 关联路径与目标 Record Rules

**当前证据：** Runtime 使用当前用户 ORM；源码没有实证目标 comodel 的 Record Rules 对关系 JOIN/domain/order/groupby/aggregate 的覆盖。

**最小处理：** 在 IP-CC-03 的组件测试以 Odoo 18 实际 ORM 和业务测试模型验证 projection、domain、order、groupby、aggregate。先确认原生行为；仅在不足的路径设计最小补充，不先建 Domain DSL/查询引擎，不把风险降格为“只检查 Model ACL”。如果必要补充将改变 Function 契约或超出 SRS，暂停并提请决策。

### TDD-DEC-03 — Agent Native Action 后续 RPC

**当前证据：** 原生 Action 后续通过 Web Model RPC 取数，创建 Action 的初始检查不足以验证后续撤权。Action context/请求参数能否可靠识别 Agent View 尚待真实 UI/RPC trace。

**最小处理：** 在 IP-CC-03 先记录 Odoo 18 客户端的 `web_search_read/web_read/group/order/export` 请求上下文及 Action 资源链，再选择最小服务端挂接。保持非 Agent 普通 Odoo 手工访问不新增 Agent 检查；不建设自定义 List View/全局 ACL patch，除非真实证据证明最小挂接必须如此且经用户批准。

### TDD-DEC-04 — HTTP API 的 Odoo 授权锚点及外部对象范围

**约束：** 用户要求 HTTP API 也与当前 Odoo 原生权限交集。外部端点本身没有 Odoo ACL。

**已明确边界：** 每个 HTTP 注册项声明与其业务语义对应的 Odoo Model/Operation 授权锚点，并同时通过 API Code、Object Access 和当前用户 Model ACL/实际 Record Rules；该锚点不替代外部服务对目标对象、操作及用户/租户/公司范围的校验。具体外部规则由未来每个 API 契约定义。本期只使用隔离测试 HTTP Stub 验证该检查顺序，不建设通用外部授权引擎。

### TDD-DEC-05 — Business API 失败回滚

**源码依据：** Runtime Function 调用循环在 `agent_runtime.py:411-450` 捕获异常并将 Function failure 回交模型；Controller 可在后续提交 assistant 响应。已有 Savepoint 用于视图生成、投影物化和 Manifest 写入，但没有通用 Business API per-call Savepoint。因此不能假设处理器局部写入异常会随整个 Controller 请求回滚。

**设计结论：** 固定 Model Method/ORM Service API 各自在既有 `env.cr.savepoint()` 作用域中运行。异常必须逸出该作用域完成 rollback，再由现有工具错误映射捕获；失败输出后 Runtime 可继续。以先写入后抛错的测试处理器验证所有本地修改回滚且事务继续可用。HTTP API 的外部副作用不具备 Odoo Savepoint 回滚能力，只对 Odoo 本地修改验证回滚，且不自动重试/补偿。

### 治理文档状态

Security Policy V1.3 仍标记 Revised Draft — 待评审。其内容已按本轮要求同步 Object/API 双授权、实际目标 Record Rules、HTTP 外部范围、Savepoint 与 SRS v1.2 引用；Security Policy 的冻结状态仍由相应文档评审流程决定。
