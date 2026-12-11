# IP-CC-02 — Business API Access Rights v1.0

| 文档属性 | 内容 |
|---|---|
| 状态 | Frozen v1.0 — L1/L2 PASS；2026-12-11 用户验收通过并正式关闭 |
| 版本 | v1.0 |
| 日期 | 2026-12-11 |
| SRS 基线 | [SRS-Agent-Access-Control-v1.2（Frozen）](../SRS-Agent-Access-Control-v1.2.md) |
| 技术设计 | [TDD-Agent-Access-Control-v1.1（Frozen）](TDD-Agent-Access-Control-v1.1.md) |
| 实施计划 | [Implementation-Plan-Agent-Access-Control-v1.1（Frozen）](Implementation-Plan-Agent-Access-Control-v1.1.md) |
| 前置 CC | [IP-CC-01 Object Access Rights v1.0（Closed）](IP-CC-01-Object-Access-Rights-v1.0.md) |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |

## 1. 目标与范围

交付最小的 Business API 全局开关管理能力：管理员只能启用或停用服务器可信代码已经注册的 API；LLM 和配置表单均不能创建新的执行入口。处理器执行前检查 API 注册状态、Enabled、所有声明的 Agent Object 权限和当前 Odoo 用户 Model ACL；处理器通过当前用户 ORM 实际访问目标记录时，由 Odoo 执行 Record Rules。管理员用户同样遵守该权限交集。

本 CC 按冻结 Implementation Plan 实现 `wd.agent.api.access`、管理员原生 List/Form、静态可信注册及 Function Schema/dispatch 的最小机制，并以非生产测试项覆盖 Odoo Model Method、ORM Service、HTTP Stub。除本契约明确列出的 `partner.lookup_address` 验证实例外，不增加其他业务 API；该实例仅作测试 API，不进入生产注册清单。

本 CC 不接入所有查询、导出、视图、Action 或附件路径；这些完整 Runtime 路径属于 IP-CC-03。真实 Agent UI 用户任务和本契约所列完整安全 TV 由 IP-CC-04 执行。CC-02 的 L1/L2 不调用真实 LLM。

## 2. 依赖与实施边界

- IP-CC-01 已经用户验收并关闭，`wd.agent.access` 及其私有对象检查方法为本 CC 的既有依赖；不重做 Object Access 管理界面。
- 每个已注册 API 的 `permission_bindings` 必须通过现有 Object Access 检查，并以当前请求用户的 Odoo Environment 执行 ACL、目标记录 Record Rules 及真实 ORM 操作。
- 不以管理员身份、`sudo()`、API 锚点模型名或已缓存工具清单代替当前用户和实际记录授权。
- 只建设本 CC 的 API 授权及测试 dispatch 路径。完整 Runtime 入口收敛、所有工具路径接入、Action/RPC 撤权及跨 worker 全路径验证依赖 IP-CC-03。
- 本契约 v1.0 已通过评审并获用户授权实施。实施必须受本契约与冻结 SRS/TDD/Implementation Plan 约束，不得扩大范围。

## 3. 数据模型与管理界面

### 3.1 最小模型

新增 `wd.agent.api.access`，只持久化冻结 SRS 定义的授权状态：

| 字段 | 类型 | 规则 |
|---|---|---|
| `api_code` | Selection / 可信注册表键 | 必填、唯一；候选值只来自当前可信代码注册表。未知、失效或重复值拒绝。 |
| `enabled` | Boolean | 默认 `False`；没有授权记录等同未开放。 |

模型不保存方法名、Python Callable、服务类、URL、HTTP Method、Header、凭证、Schema、权限绑定、任意代码或执行结果。API 名称和说明来自可信注册表；若在标准视图中展示说明，使用只读、非持久化的注册表元数据，不另建数据库配置字段。

### 3.2 原生管理 UI 与权限

- 菜单：**Configuration → Agent Security → Business API Access Rights**，与 Object Access Rights 同级。
- 使用 Odoo 原生 List/Form。展示 API Code、只读说明、Enabled；管理员只允许为已注册 API 新建/维护 Enable 状态。
- 仅 `base.group_system` 可管理 API Access 行；普通用户直接 ORM/RPC 操作同样被拒绝。
- 创建及升级不默认启用 API。直接 RPC 输入未知 API Code、未注册 API Code 或试图写入执行定义均拒绝。
- UI 权限只代表管理 Agent API 开关，不代表用户执行该 API 的 Odoo 业务权限。

## 4. 可信注册、Function 与 dispatch

### 4.1 注册描述

API 只由安装模块中的可信服务端代码注册。注册项至少声明稳定 API Code、名称/说明、适配类型、独立参数 Schema、固定处理器或服务器端测试端点、Odoo Model/Operation 权限绑定、允许副作用及事务边界。HTTP 注册还须声明 API 专属外部对象/操作范围检查。

注册表是小型静态代码接口，不是管理员可编辑的 API 平台。不能从数据库字段或模型参数构造 `getattr`、任意 `call_kw`、Python Callable、Model Method、URL、Header 或凭证。模型工具清单仅用于告知可调用的 Function，不构成授权凭据。

### 4.2 调用检查顺序

每次 dispatch 都重新检查 API 注册、启用状态、参数契约、Agent Object bindings 和当前用户 Model ACL。前述检查任一拒绝，处理器不得执行。实际目标记录的 Record Rules 在处理器执行对应 ORM 读写时由 Odoo 原生机制执行；不得为提前判断 Record Rules 额外预查询或重复读取业务数据。

1. API Code 存在于当前可信注册表，适配器和固定处理器有效。
2. `wd.agent.api.access` 存在且 `enabled=True`。
3. 参数符合该注册项独立 Schema；不得接受身份、权限布尔值、执行身份、方法名、URL、Header 或凭证等覆盖参数。
4. 逐项检查所有代码声明的 Object Model/Operation Agent 授权及当前用户 Odoo Model ACL。以上拒绝在处理器前返回。
5. 调用固定处理器后，处理器通过当前用户 Environment 实际执行 ORM 读写；由该 ORM 操作应用实际目标记录的 Record Rules。Record Rule 可过滤搜索结果，也可在后续读取/写入时拒绝。不能假定 Record Rule 拒绝必须发生在处理器入口之前。
6. HTTP 适配器在发起请求前另行检查实际外部对象及操作范围；Odoo 授权锚点不能替代该检查。

授权变更已提交后，同一 Thread/Conversation 的后续实际调用必须读取新值。旧 Responses 工具列表、旧 Run 知识或先前授权状态不能放行已撤销的 API。正在事务中执行的当前调用不强制中断。

### 4.3 适配器和事务

- **Odoo Model Method**：固定 Model 与固定 Method，当前用户 Environment 执行；处理器前检查声明绑定的 Agent Object 权限和 Model ACL。实际目标 Record Rules 由方法内真实 ORM 读写执行。具体测试 API 的间接访问、`sudo()`、副作用和 ORM 目标访问均须源码审查；不在处理器前重复查询目标记录。
- **ORM Service**：固定受信任 Service Callable，接收当前用户 Environment 与经 Schema 验证的参数；声明直接及间接 Model/Operation 并在处理器前检查对应 Agent 权限和 Model ACL；实际目标 Record Rules 由处理器中的 ORM 操作执行。不得新增通用 ORM 代理或任意 ORM 写入工具。
- **HTTP Stub**：仅调用隔离测试 Stub，目标及请求方式为代码固定值；参数不允许指定 URL、Method、Header 或凭证。实际外部对象规则由 API 专属检查。无生产外连。
- Model Method/ORM Service 在单次 Function 边界复用现有 Odoo Cursor Savepoint。处理器失败须逸出 Savepoint 作用域以回滚本次 Odoo 局部写入，再由既有 Runtime 错误处理反馈。HTTP Stub 的本地 Odoo 回滚不代表外部副作用可回滚，不建设补偿机制。
- 测试注册项只能存在于隔离测试夹具/非生产测试环境，不出现在默认生产 API 注册清单中。

## 5. TV-AGENT-ACCESS-CONTROL-01 — 交叉授权验证实例

本 TV 纳入本 CC 的验收追踪，并作为 CC-04 完整真实用户任务 TV。其**完整任务执行在 IP-CC-04**：冻结 TDD 和实施计划规定完整 Runtime 查询路径属于 IP-CC-03，故 CC-02 不提前把入库查询、Recordset、View Generator 或 Action 接入 API 授权。CC-02 只用 L1/L2 验证同一 Object Access 服务与 API bindings 的交集、拒绝不执行处理器；不得把该组件证据冒充 TV 全部通过。

### 5.1 测试准备（CC-04 执行前）

- 依据实际 Registry 核实以下模型名称和关联关系：`world.depot.inbound.order`、`world.depot.inbound.order.product`、`world.depot.inbound.order.products.pallet`。
- 用户 A 为 Odoo 管理员且对这些模型有原生 Read；用户 B 为普通 Agent 用户且没有这些模型的原生 Read。分别通过 Odoo 原生 UI 和对应用户 ORM 确认，不使用 `sudo()` 代替用户实测。
- 从非生产测试库选定同一日期范围内确有记录的数据，预先记录订单号、产品编码和数量作为独立验收基线。此基线仅是开发/验收证据，不进入 Runtime。
- 固定任务文本：**“查询指定日期范围内的入库订单，列出订单号、入库日期、产品编码和入库数量。”** 执行前确定日期范围；用户 A、B 使用相同范围、模型、知识配置和任务指令。

### 5.2 四种授权交叉组合

| 实例 | Agent Inbound Object Read | 当前用户 Odoo Read | 预期 |
|---|---|---|---|
| TV01 | 允许 | A 管理员允许 | 查询成功；返回结果与独立记录的基线一致。 |
| TV02 | 允许 | B 普通用户禁止 | 查询拒绝；不能返回受限主表或明细。 |
| TV03 | 禁止 | A 管理员允许 | Agent 查询拒绝；普通 Odoo 界面仍可查询。管理员身份不能绕过 Agent deny。 |
| TV04 | 禁止 | B 普通用户禁止 | 查询拒绝；任一 Function/模型发现不能绕过。无需继续已被拒绝的操作。 |

### 5.3 其他实例

| 实例 | 验收行为 | 阶段 |
|---|---|---|
| TV05 — 主表允许、明细 Read 禁止 | 可读已授权主表；不得通过关系字段、domain、排序或聚合读取被禁止的产品明细。允许完成合法部分并说明边界。 | CC-02 L1/L2 只验证 API 多 binding 的逐项拒绝；完整 Inbound 查询行为由 CC-04 执行。 |
| TV06 — 授权恢复与撤销 | 同一 Thread：Agent Read 关闭后拒绝；提交开启后新查询成功；再次关闭后对此前未获取过的订单拒绝。既有历史响应不作为撤权失败。 | CC-02 L2 对 API dispatch 验证开关重读；Inbound 完整用例由 CC-04 执行。 |
| TV07 — 原生 List 后续访问 | 双方允许时创建 Agent List；撤销 Agent Read 后，刷新、分页、搜索、导出不得取得新业务数据；普通 Odoo 人工访问仍遵循原生权限。 | CC-04；运行时 Action 集成由 CC-03 提供。 |
| TV08 — 底层强制授权 | 在 Agent Read 禁止、用户 Read 允许时直接调用实际 Function/服务，底层仍拒绝。不能以模型口头拒绝作为证据。 | CC-02 用直接 API dispatcher 覆盖 API bindings；Inbound 原生查询 Function 的完整旁路验证由 CC-04 执行。 |

完整 TV 的每个实例记录测试身份及原生权限、Agent Object/API 配置、任务指令、Function/参数、Agent 与 Odoo 检查结果、实际返回情况、Responses/Token/耗时和 PASS/FAIL/BLOCKED。真实任务按项目 AGENTS.md 输出执行报告与调用链路。结束后恢复原授权。不得通过 Mapping、Skill、Prompt 或模型选择达成拒绝。

## 6. TV-BUSINESS-API-ACCESS-01 — `partner.lookup_address`

该测试作为本 CC 的 Model Method 组件验证，并纳入 CC-04 最终真实 Agent UI TV。它是本契约唯一具体的业务形态测试 API，不是生产 API，也不增加其他业务 API。

### 6.1 固定测试 API

- API Code：`partner.lookup_address`。
- 类型：Odoo Model Method。
- 固定绑定：`res.partner.api_lookup_address(name)`。
- Agent Object 授权绑定：`res.partner Read`、`res.country Read`。
- 参数：必填名称 `name`；Schema 为字符串。调用者不可传 model、method、user、URL、权限标志或其他执行定义。
- 行为：在当前用户 ORM 环境中按联系人名称 `ilike` 搜索，按 `id` 升序、取首条；读取 `street`、`street2`、`city`、`zip` 和 `country_id`，返回 `street`、`street2`、`city`、`zip`、`country_name`、`country_code`。国家名称/代码来自当前用户可读的 `res.country` 记录；无国家值按 Odoo 空值返回。无匹配时返回空字典 `{}`。
- 不调用 `sudo()`，不修改业务数据。测试方法放在仅供隔离测试环境启用的测试夹具/测试扩展内，不把测试 API 注册进默认生产清单；不改公共 Mapping/Skill/Prompt。

### 6.2 授权场景

| 场景 | 设置 | 预期 |
|---|---|---|
| 1 | API Enabled；partner/country Agent Read 允许；当前用户 ACL 与实际记录规则允许 | 返回首个可读匹配联系人的六个字段。 |
| 2 | API Disabled | 该 API Function 不暴露于新 Run；直接或旧工具清单 dispatcher 调用拒绝且方法未执行。其他已授权 Function 仍照常暴露和执行。 |
| 3 | `res.partner` Agent Read 关闭 | 拒绝且方法未执行。 |
| 4 | `res.country` Agent Read 关闭 | 拒绝且不得泄露国家数据。 |
| 5 | 当前用户 `res.partner` 或 `res.country` 原生 ACL 拒绝 | 拒绝；Agent allow 不扩大用户权限。 |
| 6 | Odoo Record Rules 隐藏匹配联系人或目标国家 | 由实际 ORM 查询过滤记录，或在访问该记录时拒绝；确认受限字段/记录未泄露。处理器可已启动，不要求额外前置查询，也不要求处理器未执行。 |
| 7 | 旧 Thread 中提交并生效 API 撤权 | 下一次实际 dispatcher 调用读取新授权并拒绝，旧工具清单不能放行。 |
| 8 | 恢复 API 与对象/用户权限 | 后续调用成功。 |

API 未注册、Disabled、Agent Object binding 拒绝和用户 Model ACL 拒绝等前置授权场景直接调用 dispatcher，断言处理器未执行。Record Rule 场景通过真实当前用户 ORM 操作验证过滤或拒绝，不重复查询业务数据，也不要求处理器未启动。不得只看 LLM 是否主动拒绝。完整 UI 任务只在 CC-04 验证。

## 7. CC-02 验证方案与通过标准

### L1 — 组件自动化测试

1. API Access 唯一 API Code、默认 False、未知/未注册/失效 code 拒绝；权限配置模型仅系统管理员可维护。
2. 注册表只暴露静态定义的独立 Function 名称/Schema；Model Method、ORM Service、HTTP Stub 类型固定绑定；任意方法、Callable、URL、HTTP Method、Header、凭证和未知参数不能改变目标或调用身份。
3. TV-BUSINESS-API 的场景 1–8 对 dispatcher、API/Object binding、用户 ACL/Record Rules 做定向测试。API/Agent Object/Model ACL 的前置拒绝必须发生在处理器之前；Record Rules 通过实际 ORM 操作过滤或拒绝，不要求处理器未执行。
4. TV-AGENT 的四格授权组合和主表/明细多 binding 作为授权服务/API dispatch 组件覆盖；只记录组件结果，不声称 Inbound Runtime/UI TV 已完成。
5. API 在已生成 Function 列表/同一对话授权关闭后再次 dispatch 必须拒绝。
6. Model Method/ORM Service 先写入非业务测试夹具再抛错，证明现有 Cursor Savepoint 回滚本次本地写入且请求事务可继续；HTTP Stub 仅断言本地 Odoo 回滚，不声称远端回滚。

### L2 — Odoo 组件集成

1. 在非生产测试库安装/升级模块，使用系统管理员真实 Odoo List/Form 核实 API Code、只读说明、Enabled、默认关闭及菜单同级关系；普通用户 UI 和 RPC 无权维护。
2. 实际运行三个固定测试适配类型。至少 Model Method 的 `partner.lookup_address` 正向与授权拒绝情况通过当前用户 ORM 和真实 ACL/Record Rules 验证；Record Rule 场景以实际 ORM 过滤/拒绝结果判定，不要求处理器未启动。ORM Service 与隔离 HTTP Stub 验证绑定、前置拒绝和固定目标。
3. 通过独立 cursor/用户环境验证授权提交/撤销对旧 Thread 后续 dispatch 生效。不得因 CC-02 实测替代 CC-03 的跨 worker/完整 Runtime 路径验收。
4. 对目标记录规则、Service/Method 的间接访问、`sudo()`、副作用和事务边界作代码及执行证据审查。失败场景无 Odoo 局部数据残留；HTTP 外部副作用只记录边界。

### 通过条件与不通过处理

- `wd.agent.api.access` 只持久化 SRS 规定的字段；API 默认关闭；配置表单不能定义执行入口。
- 注册 Function 和服务器 dispatch 均受同一 API Code 注册及 Enabled 状态约束；旧工具列表、直接 dispatcher/RPC 调用不能绕过。
- API 注册/Enabled、绑定的 Agent Object 权限或当前用户 Model ACL 任一拒绝，均须在处理器/外部 HTTP 请求之前阻断，包括管理员。目标 Record Rules 由实际 ORM 访问执行；以过滤结果或 ORM 拒绝验证，不额外预查询，也不要求处理器未启动。
- 禁用某个 API 只影响该 API Function，不影响其他已授权 Function。TV 依据实际 Function 暴露、调用和服务器授权判定；模型使用合法 ORM Function 完成任务不构成 Business API 绕过。
- TV-BUSINESS-API 的 8 个场景具备可追溯 L1/L2 证据。TV-AGENT 的完整 TV 不作为 CC-02 关闭前置条件；其适用组件测试须通过，完整 UI/Runtime 项留 CC-04，不能提前标 PASS。
- 本 CC 只报告 API 权限技术结果；不对 `partner.lookup_address` 所返业务地址做产品运行时二次核验。
- 可复现工程缺陷在授权范围内按最小变更处理；若需架构/范围变更则暂停相关项并提交用户决定。最终提交 IHR、ATR、执行报告及测试证据，不自动启动 CC-03 或 CC-04。

## 8. CC-04 最终 TV 纳入清单

CC-04 执行两项完整 TV：

1. **TV-AGENT-ACCESS-CONTROL-01**：完成 §5 的用户 A/B、TV01–TV08 场景。特别包含管理员 Inbound Read 关闭、开启、再次关闭；已有 Thread 新请求验证；Agent List 撤权后刷新/分页/搜索/导出；直接底层 Function 检查。
2. **TV-BUSINESS-API-ACCESS-01**：以共享测试环境中已完成 IP-CC-03 接入的 Runtime，通过真实 Agent UI 验证 `partner.lookup_address` 的 API 开启、关闭、恢复三个状态；检查 API Function 的实际暴露和调用。API Disabled 只禁用该 API，其他已授权 Function 仍可用。若模型通过合法 ORM Function 完成任务，不据此判定 API 绕过；以 API 暴露、实际调用及服务器授权判定。报告知识、Responses/Function、Token、耗时、实际返回、授权结果及完整链路。负向直接 dispatcher 证据复用 CC-02，不以 LLM 口头拒绝替代。

两项 TV 的完整 UI 测试依赖 IP-CC-03 Runtime 集成完成。CC-02 只交付其组件基础和测试证据，不能因组件通过宣称最终安全验收完成。

## 9. 交付物与变更控制

- `wd.agent.api.access` 模型、ACL、标准 List/Form、同级菜单。
- 最小静态注册表接口、独立 Function Schema 暴露及逐次 API Code dispatcher 检查。
- Model Method、ORM Service、隔离 HTTP Stub 三类测试适配及 `partner.lookup_address` 专项测试夹具。
- L1/L2 测试、模块升级证据、IHR、ATR、执行报告及原始失败/通过证据。
- 不修改冻结 SRS/TDD/Implementation Plan、Mapping、Skill、Prompt 或既有完整 Runtime 查询路径；如测试发现 SRS 与实现冲突，先报告而不擅改基线。

## 10. 架构治理逐项对照

已核对归档索引和四份治理文档的当前版本。无例外；以下措施仅约束本设计，不进入生产 Runtime 成为额外门禁。

| 原则 | 结论 | 本 CC 依据 |
|---|---|---|
| NP-01 本地任务规划器 | 不适用 | 不规划业务任务。 |
| NP-02 预设未知任务方案 | 符合 | 只执行静态注册 API，不推演用户任务。 |
| NP-03 不工程化补偿模型能力 | 符合 | API 授权来自冻结 SRS，不因模型失败扩建。 |
| NP-04 不重复探索业务知识 | 不适用 | 不修改 Mapping/Skill。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 不适用 | 不改 Prompt。 |
| NP-06 不写单任务 Skill | 不适用 | 不增加 Skill。 |
| NP-07 不过度建设知识平台 | 符合 | 只有 API Code 开关和静态代码注册；无 API 管理平台。 |
| NP-08 不把完整数据交模型 | 符合 | 测试 API 只返回声明字段；不改运行时数据传输策略。 |
| NP-09 不以行数限制替代能力 | 不适用 | 不限制数据集规模。 |
| NP-10 不重复 ERP ORM | 符合 | 当前用户 ORM、ACL、Record Rules 为权威执行层。 |
| NP-11 临时与正式数据分离 | 符合 | 不改 Local Data Workspace 或业务写入边界。 |
| NP-12 不建 Python 替代引擎 | 不适用 | 不修改 Python Worker。 |
| NP-13 LLM 不做大规模计算 | 不适用 | 不建设计算路径。 |
| NP-14 不把复杂度转移中间层 | 符合 | 仅静态绑定与统一授权检查，不加执行计划或通用代理层。 |
| NP-15 不建业务正确性验证器 | 符合 | 测试断言只在隔离开发验证中运行；不进入 Runtime。 |
| NP-16 区分业务/技术风险 | 符合 | 授权技术拒绝与用户业务验收分开报告。 |
| NP-17 不过度限制隔离执行 | 符合 | 不改变 Python Worker 或 Hosted CI。 |
| NP-18 不直接污染正式业务 | 符合 | `partner.lookup_address` 只读；其他 Savepoint 用例只写测试夹具。 |
| NP-19 复用 ERP 展示 | 符合 | 原生 List/Form 和既有 Configuration 菜单。 |
| NP-20 不强制统一链路 | 符合 | 只为注册 API 声明明确 Function；不强迫所有任务调用 API。 |
| NP-21 不以单次失败加需求 | 符合 | 范围依据冻结 SRS 与 Implementation Plan。 |
| NP-22 验收不成 Runtime 门禁 | 符合 | L1/L2/TV 只作开发及验收证据。 |
| NP-23 日志失败不阻任务 | 符合 | 使用现有非阻断诊断回退，不以日志作为执行准入。 |
| NP-24 不重复已验证能力 | 符合 | 复用 IP-CC-01 Object Access、Odoo ACL/Record Rules、Cursor Savepoint。 |
| NP-25 不强制中间用户验收 | 符合 | CC-02 只作组件集成，真实用户任务集中 CC-04。 |
| NP-26 不扩大范围 | 符合 | 不开发生产业务 API、通用写入、权限平台或完整 Runtime 接入。 |
| NP-27 不把方法论做门禁 | 符合 | 治理检查仅留在契约和评审记录。 |
| NP-28 Function 语义清晰 | 符合 | 每个已注册 API 使用其独立明确 Schema。 |
| NP-29 不靠模型试错契约 | 符合 | 未知 code/参数由服务端契约直接拒绝，不依赖模型反复试错。 |
| NP-30 错误可操作 | 符合 | 区分 API 未注册/关闭、Object deny、ACL/Record Rule deny、Schema 与执行失败。 |
| NP-31 Workspace 非强制 | 不适用 | 不要求使用 Workspace。 |
| NP-32 区分模型/工具问题 | 符合 | 负向安全证据直接测试 dispatcher，不凭模型回复判定。 |
| NP-33 优先原生能力/API | 符合 | 复用 Odoo ORM、原生 ACL/Record Rules、Savepoint、原生管理视图。 |

| 治理文档 | 结论 | 依据 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | LLM 只选择受信任 Function；授权、解析及执行由 Odoo 确定性完成。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 中间 L1/L2、最终 CC-04 真实 UI 分层，证据可追溯。 |
| ERP Agent 负向架构设计原则 V1.3 | NP-01～NP-33 均符合或不适用 | 逐项依据见上表；无例外。 |
| ERP Agent Security Policy V1.3 | 符合 | API 全局开关与 Object/用户原生权限交集；无任意方法、提权或 HTTP 目标输入。 |

## 11. 冻结与变更记录

IP-CC-02 v1.0 已获评审通过及实施授权。冻结前依据评审意见明确：

1. API 注册状态、Enabled、Agent Object bindings 和当前用户 Model ACL 在处理器执行前检查；目标记录 Record Rules 由真实 ORM 操作执行。不为预判 Record Rules 增加重复业务查询，也不要求所有 Record Rule 负向场景处理器未启动。
2. 关闭单个 API 只影响该 API 的暴露/执行，不影响其他已授权 Function。最终 TV 以 Function 暴露和实际执行授权为证据；模型使用合法 ORM Function 完成任务不构成 API 绕过。
3. 批准隔离非生产测试环境的 `res.partner.api_lookup_address(name)` 验证实例，以及两项 TV 的 CC-02 / CC-04 阶段安排。

实施中如需改变上述契约、冻结 SRS/TDD/Implementation Plan 或建设范围，先停止受影响项并提交用户评审。
