# BeeSmart Agent — Agent Access Control SRS V1.3

| 项目 | 内容 |
|---|---|
| 模块 | `wd_agent` |
| 平台 | Odoo 18 CE |
| 状态 | Frozen — 正式需求基线 |
| 日期 | 2026-12-12 |
| 基线 | 修订 SRS-Agent-Access-Control-v1.2；V1.3 于 2026-12-12 冻结并替代 V1.2 |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.4 |

## 1. 背景与目标

直接 Agent Object Access 与 Business API Access 是两条独立授权路径。直接数据访问要求 Agent Object Access 与当前用户 Odoo ACL/Record Rules 同时允许。Business API 调用检查可信 API 注册及 API Enabled，不要求 API 涉及模型的 Agent Object CRUD 授权；API 自身负责调用者、操作、目标及返回数据范围。Business API 默认使用当前用户 ORM；明确契约允许时可受控 sudo，并由 API 自身负责 sudo 读取和写入的完整授权。Agent API Enabled 只控制 Agent API Function/专用入口，不影响普通 Odoo 用户原有业务方法或路径。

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
- API Code 的执行类型、参数 Schema、固定方法/服务绑定、HTTP 端点及 API 自身的数据/操作范围属于受信任代码，不由管理员表单编辑。
- 不建设 OWL 权限矩阵、API 编辑器或权限管理平台。

### FR-04 最终有效权限

直接业务模型访问：

`Agent Object Access(model, operation) AND 当前 Odoo 用户 ACL/Record Rules`

通过 Agent 调用 Business API：

`可信代码注册项有效 AND API Access(api_code=enabled) AND API 自身的调用者授权、操作范围和返回数据范围允许`

不要求 Business API 对应模型存在 Agent Object CRUD grant。Dispatcher 不执行通用模型/Object/ACL 绑定循环。API 使用当前用户 ORM 时，实际 ORM 操作执行 Odoo 原生 ACL、Record Rules、公司规则及业务约束。API 经明确业务契约采用受控 `sudo()` 时，API 自身负责校验调用者，并对 sudo 产生的全部目标读取、写入、间接操作和返回字段范围负责。Agent API Enabled 不得影响普通 Odoo 用户通过既有业务路径调用的方法。

不接受用户传入替代身份、任意执行方法、任意 URL 或授权布尔值。`sudo()` 不是 dispatcher 或管理员可配置的通用开关。

### FR-05 业务数据访问

Object Access 检查覆盖模型发现、字段描述、关联关系、ORM search/read、count/aggregate、domain/order/groupby 中明确指定的关联路径、关联投影、Local Data Workspace 数据提取及导出。每个明确访问的关联模型均需 Object Read 与当前用户 Odoo 权限检查。Mapping/Skill/Prompt 不授予权限。

业务数据通过当前 Odoo 用户 ORM 读取，使 Odoo ACL 与 Record Rules 继续生效。Runtime 需结合实际 Odoo 行为验证关系 JOIN/聚合对关联目标 Record Rules 的覆盖，不得假定根模型检查自动覆盖关联对象。related/computed 字段须使用 Odoo 字段组与 ORM 语义，并检查实际 Registry 行为；不建设 Agent 字段授权系统。

### FR-06 结果与本地数据交付

`create_model_view`、`create_recordset_view`、`create_dataset_view`、`export_records`、原生 Action 后续读取、结果读取和附件下载不得绕过适用授权及 Odoo 原生权限。

动态业务 List View 的每次数据读取必须应用当前已提交的 Object Access 与当前 Odoo 权限；不能只在 Action 创建时检查。普通 Odoo 手工访问不受 Agent Object Access 限制。

**临时快照按方案 A 处理：** 源业务数据被合法提取后，Workspace 结果沿用现有 owner/Run/TTL 隔离并作为临时数据工件继续计算或交付；不新增 lineage，也不在每次本地处理时逐行重放源 Record Rules。撤权阻止新的源业务读取及后续 Agent 原生业务 Model View 读取，但不追溯撤回已合法形成的快照、附件、下载内容或已发送给模型的上下文。附件仍使用现有 Odoo 所有者及附件访问机制。

### FR-07 注册 Business API 与执行

Business API 只能由已安装 addon 的可信代码静态注册。每个注册项声明稳定 API Code、名称/描述、参数 Schema、适配类型、固定执行绑定、API 自身授权/业务范围契约、允许效果及事务边界；注册项不声明或保存 `permission_bindings`，不配置 Agent Object CRUD 权限。

支持固定 Odoo Model Method、固定 ORM Service Handler、固定 HTTP Adapter。LLM 不能输入/选择任意方法、handler、URL、HTTP Method、Header、凭证或未声明参数。管理员只管理可信 API Code 的 Enabled 状态。未注册、provider 不可用、缺少 enabled 记录或 Disabled 的 Agent API 入口必须拒绝。

Dispatcher 每次实际调用重新确认注册、API Enabled、adapter 与参数 schema，然后在既有 Odoo Savepoint 内调用固定处理器。Dispatcher 不预先检查 API 涉及模型的 Agent Object CRUD 或按 registry 模型声明做通用 Odoo ACL preflight。

默认由 handler 在当前用户 ORM 上执行实际读写，Odoo 原生安全由实际 ORM 操作执行。契约明确许可受控 sudo 时，API 自身在访问/写入前授权调用者与范围，并在返回前过滤数据；对 sudo 读取、写入、关联副作用均须遵守同一责任。每个 API 的开放验收必须单独检查业务授权、返回范围、间接操作、审计、sudo 与事务边界。

Agent API Enabled 只作用于 Agent Function 与明确专用 API 入口。不得在普通 Odoo 用户共享的业务方法中加入 Agent Enabled 检查，使普通 UI、RPC 或其他既有业务路径受其影响。API 专用 Model Method 入口需要直接防护时，其 API 状态检查只守住该专用入口，不能改变共享业务方法行为。

HTTP API 的实际外部调用者、目标、操作及用户/租户/公司范围由该 API 自身契约和固定 handler 校验；不依赖 Object binding 或通用 Odoo 模型授权锚点。HTTP 外部副作用不属于本地 Odoo Savepoint 的回滚范围。

### FR-08 授权更新与撤销

已提交 Object Access 变更必须影响后续直接 Agent 数据访问及已有 Thread 的新读取。已提交 API Access 变更必须影响后续 Agent API Function/专用 API 入口调用及已有 Thread 的新调用。不得用 Run 开始时快照或跨请求陈旧缓存。

Object Read 撤权不会撤销或关闭独立 Business API；API Enabled 撤权不会改变 Object Access 或普通 Odoo 用户原有业务路径。当前正在执行且已进入事务的操作不强制中断。API Disabled 后，即使旧工具列表仍暴露 Function，服务器也必须拒绝下一次 Agent API 调用。

### FR-09 拒绝反馈、日志与隔离

错误区分 Object Agent deny、API disabled/unregistered、参数/adapter 错误、当前用户 ORM ACL/Record Rule 拒绝、API 自身业务授权/数据范围拒绝及 HTTP/技术失败；不得泄露业务数据、凭证或秘密。只拒绝当前操作，其他已授权操作仍可继续。

审计记录用户、Run、Model/API Code、入口、操作及必要范围判定、执行结果和必要异常；不得记录秘密或完整业务数据。使用 sudo 的 API 负责审计其受控读写与业务结果，复用现有 Runtime/ERP 审计能力，不新建审计平台。Agent API 状态判定不得记录成普通 Odoo 业务方法的必要条件。

授权数据提取后，Local Data Workspace、Python Worker、Hosted CI 不重复执行业务对象 CRUD 检查；Worker 不访问业务数据库。保留现有用户/Run 数据隔离、附件权限及 TTL。普通任务不能修改权限、安全配置或审计。

### FR-10 默认拒绝与上线

对象授权无记录即拒绝，四种 Object CRUD 均默认关闭。API 注册项默认没有 Access 记录或 `enabled=False`；不自动开放全部 API。升级不默认授权任何业务模型或 API。管理员按批准范围明确配置。Odoo 原生 Group、ACL、Record Rules 不作迁移或重建。

## 5. 非功能要求

- 复用现有 Object Access 检查服务保护直接访问，并复用一个 API Code Access 检查保护 Agent 专用入口；API 不调用 Object Access 检查服务。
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
| AT-17 | 跨 worker 修改 Object/API 授权 | Object 撤权影响直接访问；API 撤权影响 Agent API 调用；二者独立且影响旧 Thread 的后续请求。 |
| AT-18 | 三类代码注册测试 API | Model Method、ORM Service、HTTP 测试 Stub 均由静态注册项暴露各自 Schema 和固定实现。 |
| AT-19 | API Enabled、可信注册有效且 API 自身契约允许，Object CRUD grant 缺失/关闭 | API 按固定契约执行；证明 API 路径不依赖 Agent Object CRUD grant。 |
| AT-20 | API disabled、无记录、unregistered、任意 method/URL/code | 服务器拒绝；执行器/HTTP Stub 未被调用。 |
| AT-21 | 普通 ORM API 的实际目标 ACL/Record Rule 拒绝；受控 sudo API 的调用者/范围/返回范围不允许 | 普通 ORM 在实际操作处拒绝或过滤；sudo API 由自身契约拒绝并不得泄露/写越界数据。 |
| AT-22 | API 授权在 Run/旧 Thread 期间被关闭 | 后续实际 Function 调用重新检查并拒绝，不能使用旧工具列表快照放行。 |
| AT-23 | API 间接/多对象操作与输出范围 | API 自身契约涵盖所有读写、间接副作用和返回数据；不得以任意方法参数扩展范围。 |
| AT-24 | 普通 ORM API 的实际目标记录受 Record Rule 拒绝；API 使用 sudo 时目标超出契约范围 | ORM 按 Odoo 规则过滤/拒绝；sudo API 在读写/返回前按自身规则拒绝，无越界副作用/数据。 |
| AT-25 | HTTP API 的 Odoo 授权锚点允许，但实际外部对象/操作范围拒绝 | API 自身范围规则拒绝且不发送请求；锚点不能替代外部对象校验。 |
| AT-26 | Model Method/ORM Service 在局部 Odoo 写入后抛出失败 | 调用 Savepoint 回滚所有本次局部 Odoo 修改；Runtime 返回该 Function 失败并可继续其他调用。HTTP Stub 场景只验证本地 Odoo 回滚，不声称远端副作用可回滚。 |

### 6.1 Business API 独立授权矩阵

| API registered & Enabled | Agent Object grant | API 自身授权范围 | Odoo ORM ACL/Record Rules | 预期 |
|---|---|---|---|---|
| 否/Disabled | 允许 | 任意 | 允许 | Agent API 入口拒绝；普通 Odoo 方法/路径不受影响。 |
| 是 | 缺失/关闭 | 允许 | 允许 | API 可按固定契约执行；Object grant 不参与 API 判定。 |
| 是 | 允许 | 拒绝调用者/操作/目标 | 允许或 sudo | API 自身拒绝，无越界读写/返回。 |
| 是，普通 ORM | 任意 | 允许 | 实际 ORM 操作被 ACL/Record Rules 拒绝/过滤 | 由真实 ORM 执行原生规则；不得返回隐藏数据。 |
| 是，受控 sudo | 任意 | 允许范围内 | 用户 ACL 可能不足 | API 仅可读写契约内目标并只返回许可数据。 |
| API 状态切换 | 任意 | 普通业务方法原有授权允许 | 允许 | Agent Enabled 变化只改变 Agent 专用 API 入口，不更改普通 Odoo 路径。 |

API 授权失败由该 API/专用入口拒绝；Object grant 状态不得成为 API Dispatcher 的判定条件。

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
| ERP Agent Security Policy V1.4 | 符合 | 直接 Object/Odoo 权限交集；Business API 独立于 Object grant，由 API 自身负责 caller、operation、读写与返回数据范围（含受控 sudo）；Enabled 仅约束 Agent 专用入口，不改变普通 Odoo 路径。 |

### 8.2 负向原则核对

本 SRS 遵循 NP-01～NP-33：不增加任务规划或业务验证；不把业务数据送入模型；不复制 ORM/Odoo ACL/Record Rules；不建设通用 API/Object binding gate；不新增 sudo 开关、ORM 拦截器或 API 管理平台；Function 只暴露代码注册 API；拒绝日志及验收不成为 Runtime 门禁。逐项依据见 TDD v1.2 §11。

## 9. 安全策略一致性结论

Security Policy V1.4 与本 SRS v1.3 一致：直接 Object Access 取 Agent Object 与当前用户 Odoo 权限交集；Business API 由注册/API Enabled 与 API 自身调用者、操作、返回数据范围授权，不要求 Agent Object CRUD。普通 Odoo 路径不受 Agent API Enabled 影响。SRS v1.3 于 2026-12-12 冻结，替代 v1.2；历史 v1.2 保持不变。

## 10. 版本记录

V1.2（2026-12-11 冻结）：在 V1.1 Object Access 基础上，增加受信任代码注册的 Business API、API Code Enable/Disable 全局授权及三类执行适配；明确 API 开关、所声明的 Object CRUD 权限、当前用户 Odoo Model/Record 权限的交集；补充 API 目标记录校验、HTTP 外部对象范围和 Savepoint 失败回滚验收。按用户确认采用 Local Data Workspace 方案 A，不建设数据血缘或逐行撤权重验。具体 ORM/RPC 关系路径与 Action 实现仍待实际行为验证。

V1.3（2026-12-12 冻结）：按批准的授权路径分离决策修订 Business API 的授权要求。彻底移除 API `permission_bindings`/Required Object Access Rights 概念；明确 API 自身负责调用者、操作和返回数据范围，包括受控 sudo 读取/写入；Agent API Enabled 仅控制 Agent 专用入口，不影响普通 Odoo 业务路径。Object Access TV01–TV08 的已通过证据继续有效，不重复执行。
