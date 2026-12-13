# ERP Agent Security Policy V1.4

| 文档属性 | 内容 |
|---|---|
| 版本 | V1.4 |
| 日期 | 2026-12-12 |
| 状态 | Approved Authorization Model — 2026-12-12；正文修订待实施验收 |
| 上位文档 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3 |
| 关联需求 | [SRS-Agent-Access-Control-v1.3（Frozen，2026-12-12）](../SRS-Agent-Access-Control-v1.3.md) |

## 1. 目的

明确 ERP Agent 的数据访问、对象操作、业务执行及安全隔离边界，充分发挥 LLM 的理解、推理、规划、计算及执行能力，同时保护 ERP 正式业务数据、系统配置及用户权限。

## 2. 核心原则

- 不以限制智能能力代替安全管理。
- 直接 Agent 数据访问必须同时满足对应 Agent Object Access 与当前用户 Odoo ACL/Record Rules。
- Business API 与直接 Object Access 是独立授权路径。Agent API 调用须有可信注册项且对应 API Code 为 Enabled；API 不依赖其涉及模型的 Agent Object CRUD grant。
- Business API 自身负责调用者授权、可执行操作、目标业务范围和返回数据范围；对 API 内受控 `sudo()` 产生的读取、写入或副作用，同样承担完整授权责任。
- API 默认在当前用户 ORM 环境中执行，Odoo 原生 ACL/Record Rules 由真实 ORM 操作执行。只有 API 的明确业务契约授权受控 `sudo()` 时，才可提升 ORM 执行权限；不得把 sudo 作为通用开关或隐式默认。
- Agent API Enabled 仅控制 Agent API Function 与其专用 Agent API 入口；不得改变普通 Odoo 用户原有业务方法、界面、RPC 或其他业务路径的可用性。
- 正式业务数据的新增、修改、删除及业务状态变更必须通过明确开放的 Business API 执行。不得提供通用 ORM CRUD 或任意模型方法调用。
- 保留可信代码注册表、固定执行绑定、参数校验、现有事务/savepoint 与审计机制。Mapping、Skill、Prompt 及用户指令不得扩大任何授权范围。
- 不剥夺用户在自身安全授权范围内的业务决策权。

## 3. 通用查询与正式业务操作

### 3.1 通用查询与计算

Agent 可以在 Agent 全局授权与当前用户原生权限的交集范围内，通过通用查询 Function 发现模型、字段及关联关系，查询业务数据，并通过临时数据集、Python Worker 或 Hosted Code Interpreter 完成数据组织、计算、分析及文件生成。

### 3.2 正式业务数据写入

Agent 不提供面向任意正式业务模型的通用 Create、Write、Unlink 或任意 Method 执行能力。

正式业务数据的新增、修改、删除、状态变更及其他具有业务副作用的操作，必须通过明确开放的 Business API 执行。

Business API 可以采用 Odoo 内部 ORM Service Method，不要求额外建设 HTTP 接口。

## 4. 受保护对象

以下对象禁止 Agent 通过通用能力直接增删改：

| 对象类别 | 保护范围 |
|---|---|
| 正式业务数据 | 主数据、业务订单、作业单据及其他正式业务记录 |
| 用户与权限 | 用户、角色、用户组、ACL、Record Rules |
| 系统配置 | 系统参数、服务配置、API 凭证 |
| 技术元数据 | 模型定义、字段定义、系统技术配置 |
| 自动化机制 | Server Action、定时任务、自动化规则 |
| 库存账务 | 库存余额、库存移动及库存账务记录 |
| 财务账务 | 会计凭证、已过账发票及财务账务记录 |
| Agent 安全配置 | Agent 全局对象授权、安全策略、执行隔离配置 |
| 审计记录 | 已产生的执行日志、消费记录及审计记录 |

用户权限、安全配置、凭证、技术元数据及历史审计记录不得通过普通 Agent 业务 API 修改。库存及财务业务如需执行，应通过明确授权的 ERP 正式业务方法完成，不得直接修改底层账务以绕过业务规则。

查询同时遵循 Agent 全局授权与当前用户 ERP 原生访问权限；凭证等秘密信息不得通过通用查询或模型发现接口泄露。管理员身份、Agent 权限维护权限或 Odoo 原生高权限不得绕过 Agent 全局授权。

## 5. Business API 安全边界

每个开放的 Business API 应在可信代码契约中明确：

- 业务用途、调用者授权条件、允许的操作以及目标记录/外部对象范围；
- 请求参数约束、输出字段/返回数据范围、必要的数据完整性要求；
- 使用当前用户 ORM 还是特定、受控 `sudo()`；若使用 sudo，说明原因、调用者身份判定、读写记录范围、公司/租户边界及规则；
- 业务规则、直接与间接副作用、审计要求、事务边界及异常语义。

Dispatcher 的 Agent 授权条件是：API 在可信代码注册表有效注册，且 `wd.agent.api.access` 中该 API Code 已 Enabled。每次实际调用重新读取状态。Dispatcher 不检查或继承相关模型的 Agent Object CRUD 授权，也不把统一 Odoo ACL/Record Rule 前置绑定清单当作 API 授权条件。

API 在默认当前用户环境下执行时，真实 ORM 操作继续执行 Odoo 原生 ACL、Record Rules、公司规则和业务约束；这些规则不是 Dispatcher 的模型绑定清单。API 若根据明确契约使用受控 `sudo()`，则由 API 自身在任何越权读取或写入前授权调用者、限定目标集合、限制操作及返回字段，并遵守企业业务规则。对 sudo 读取的数据同样要执行输出范围过滤，不能只限制写操作。

Agent API Enabled 只控制 Agent Function 与该 API 专用入口。不得把 Enabled 检查放入普通 Odoo 用户共享的业务方法中，从而影响正常 Odoo 页面、RPC、自动化或其他现有业务调用。直接调用既有业务路径仍受其原有 Odoo 权限与业务规则控制；通过 Agent 的固定 API 入口则必须重新验证 API Enabled。

可信 registry 固定 API Code、Schema、适配类型和执行绑定；不接受模型或数据库配置任意 method、callable、URL、HTTP Method、Header 或凭证。参数必须通过既有严格 schema 校验后才能进入处理器。正式写入仅通过明确注册的业务 API，不开放任意模型方法或通用 ORM 增删改。

对 HTTP Business API，API 自身负责外部目标对象、允许操作及用户/租户/公司范围，不使用通用 Odoo 模型绑定替代该责任。外部范围检查属于该固定 API 的业务契约及 handler。

每个 Business API 的实现与开放验收均须审查完整调用链、实际读取和写入、返回字段、受控 `sudo()`、间接副作用、审计和事务边界。`sudo()` 不得只因 API Enabled 而获准。

Odoo Model Method 和 ORM Service 的一次 Agent API 调用须继续使用现有 Odoo Cursor Savepoint 作为局部失败回滚边界；异常在离开 Savepoint 后再转换为 Function 错误。HTTP 外部副作用不受 Odoo Savepoint 回滚。

## 6. Agent Access Control 与用户任务授权

### 6.1 Agent 全局授权管理

管理员通过独立授权界面，为每个业务模型维护一条 Agent 授权记录，分别配置 Read、Create、Write、Unlink 及启停状态。

该记录定义 Agent 自身对业务模型的操作能力，不配置用户、用户组或个人归属。所有 Agent 用户共用同一 Agent 权限基线。Odoo 用户及其 Group、ACL、Record Rules 仍由 Odoo 原生机制独立管理；本 Policy 不复制、修改或替代这些权限。

没有 Agent 授权记录、记录停用或相应操作未启用时，Agent 对该模型的操作默认拒绝。管理员修改 Agent 权限配置的管理权限，不会自动授予管理员通过 Agent 访问业务模型的权限。受保护对象及凭证保护规则不因授权勾选而解除。

### 6.1.1 Business API Access Rights

管理员维护可信代码注册 API Code 的 Enabled 状态。API Access 记录不保存方法实现、URL、HTTP Method、Callable、参数 Schema 或凭证。未注册、无 Enabled 记录或 Disabled 的 Agent API 调用一律拒绝。该状态只作用于 Agent Function/专用 API 入口，不更改 Odoo 用户已有业务路径。

启用 API 不要求相应模型存在或启用 Agent Object CRUD 授权。API 涉及的模型与数据范围由固定实现的业务契约管理；可信注册表不再包含 `permission_bindings` 或 Required Object Access Rights 授权组件。

### 6.2 强制运行时检查

- 直接模型查询、关联访问、导出及 Agent Action 后续读取，在实际访问前检查适用的 Agent Object 授权，并由 Odoo 当前用户 ORM 执行原生 ACL/Record Rules。
- 每次 Agent Business API dispatch 重新检查可信 registration、API Enabled、固定 adapter 有效性及参数 schema；只使用代码中的固定执行绑定。
- Dispatcher 不对 API 进行通用 Object CRUD 或 Odoo ACL 绑定 preflight。由 API 在自身契约内授权调用者与业务范围；普通 ORM 真实访问自然受 Odoo 检查，受控 sudo 的访问必须由 API 自身显式负责。
- API Enabled 不得控制共享的普通 Odoo 业务方法。只对 Agent API Function 或明确专用的 Agent API 入口应用该开关。
- 每次新访问使用当前已提交的 Object/API 状态；不能用旧 Function 列表当授权。拒绝错误不得泄露数据，允许其他授权操作继续。

模型发现、查询及直接 Object Access 不得成为 API 授权的替代路径；Business API 也不得成为绕过自身业务范围、输出过滤、审计和事务契约的通道。

### 6.3 用户任务授权

直接 Agent 数据访问必须满足：`Agent Object Access(model, operation) AND 当前 Odoo 用户 ACL/Record Rules`。

Business API 调用必须满足：可信代码注册有效、Agent API Enabled、参数和固定执行契约有效，以及该 API 自身的调用者授权、操作范围和返回数据范围全部允许。Business API 无须满足对应 Agent Object CRUD grant。使用当前用户 ORM 时由真实 ORM 调用执行 Odoo ACL/Record Rules；使用受控 sudo 时，API 对 sudo 产生的读取、写入及返回结果承担完整授权责任。

每个操作仍须符合本次用户任务范围及现有业务规则。用户确认可以表达业务决策，但不能解除 API 契约、Odoo 安全机制或数据完整性约束。

## 7. 间接操作控制

安全策略覆盖直接 ORM 操作、固定业务方法、关联对象修改、级联删除、自动化触发、受控 `sudo()` 以及 API 返回值中的业务数据。

每个 Business API 必须以自身可信业务契约授权调用者及可操作范围。应检查 API 的直接和间接对象、关联操作、读写目标、返回字段、sudo 调用及副作用；Agent API Enabled 只证明 Agent 获准调用该 API，不代表 API 对任意对象、操作或数据的授权。

通过当前用户 ORM 执行时，真实 ORM 会应用原生 Odoo ACL/Record Rules。对受控 sudo，API 必须在读取/写入前验证调用者并限定记录和允许操作；读取后在返回前过滤数据；写入后按 API 契约记录审计。不得依赖统一 `permission_bindings`、通用 sudo 开关或跨所有 ORM 调用的拦截器。

只有 Agent 专用入口检查 API Enabled；共享的普通 Odoo 业务方法不应读取或受该开关影响。对固定 Model Method，若注册方法本身是 Agent 专用入口，该入口可检查 API Enabled；若它复用普通业务方法，启用状态由 Dispatcher 专用入口检查，不将 Agent 状态检查注入共享方法。

Model Method/ORM Service 失败继续利用现有 Savepoint 回滚本次调用局部 Odoo 修改；外部服务按其 API 契约披露不可回滚的副作用。

## 8. 临时数据与计算环境

允许 Agent 在授权的临时数据及隔离环境内自由进行数据组织、临时数据结构创建、Python 程序生成与执行、数据计算与转换、文件生成与编辑。

临时执行环境不得直接访问正式业务数据库，不得绕过 ERP 权限及事务机制，不得访问未经授权的其他用户或 Run 的临时数据。

Agent 消息、附件、临时数据及执行记录等自身功能所需的正常写入，按照现有明确授权的应用功能执行，不属于开放任意正式业务模型写入能力。

## 9. 安全边界与资源预算

| 类型 | 管理原则 |
|---|---|
| 直接 Agent Object Access | Agent Object 权限与当前用户 Odoo ACL/Record Rules 均强制执行 |
| Business API 调用 | 可信注册、API Enabled、固定绑定、schema 与 API 自身的调用者/操作/数据范围授权强制执行 |
| 当前用户 ORM | 执行时由 Odoo ACL/Record Rules 管理 |
| 受控 sudo | 仅限明确 API 契约；API 自身负责调用者、目标、操作、输出、审计和业务规则 |
| 数据完整性 | 强制执行 |
| 执行环境隔离 | 强制执行 |
| 共享服务器资源保护 | 按必要技术边界执行 |
| 用户消费预算 | 独立运营管理，以用户周期累计消费为管理对象 |
| 模型推理与执行能力 | 不增加无依据的应用层限制 |
| 业务判断与任务决策 | 尊重用户授权及决策权 |

不得以安全为理由增加与实际风险无关的模型执行限制，也不得以单次任务 Token 消耗替代用户消费预算管理。

## 10. 审计与追溯

正式业务数据修改应能够追溯发起用户、用户任务及 Agent/Odoo 授权依据、调用的 Business API、操作对象与记录、操作类型、执行结果、执行时间及必要的数据变更信息。

优先复用 ERP 原生审计能力及 Agent 现有执行记录，不重复建设审计平台。审计记录不得通过普通 Agent 业务操作篡改或删除。

## 11. 安全验证

### 11.1 当前阶段

Security TV 验证两条独立路径：直接模型访问必须通过 Agent Object/Odoo ACL 与 Record Rules；Business API 必须通过注册与 API Enabled，并由 handler 按自身契约负责授权。API 对应模型的 Object grant 关闭时，只要 API Enabled 且 API 自身/其实际 ORM 访问条件允许，API 仍可执行；撤销 Agent Object grant 不应导致 API 被 Dispatcher 拒绝。API Disabled 时，Agent API 入口必须拒绝，而普通 Odoo 业务路径仍可按既有 Odoo 权限继续工作。

验证普通当前用户 ORM 的真实 ACL/Record Rules 行为、API 自身受控 sudo 的调用者授权/读写范围/输出过滤、参数与固定绑定、Savepoint 失败回滚及审计。

### 11.2 Business API 建设阶段

每新增或准备开放一个 Business API，须验证注册和 Enabled 状态、参数 schema、固定执行绑定、API 自身调用者授权、操作/记录范围、返回数据范围、间接业务操作、副作用、审计和事务完整性。普通 ORM 路径验证真实 ACL/Record Rules；受控 sudo 的路径验证 API 对调用者、所有读取与写入、返回内容和业务规则的独立保护。API Enabled 不能被视为对业务数据范围的授权。

Model Method/ORM Service 通过局部写入后抛错验证现有 Savepoint 回滚；HTTP 外部副作用不声称可由本地事务回滚。Agent 专用入口上的 Enabled 拒绝不得影响普通 Odoo 用户已有业务路径。

## 12. 实施原则

本 Policy 是安全设计及架构评审依据；本版授权实施的边界以已批准的 SRS、TDD、Implementation Plan 和 CC-04 契约为准。

直接 Agent 查询继续应用 Agent Object Access 与当前用户 Odoo 权限交集。Business API 通过可信注册和逐次 API Enabled 控制 Agent 使用；API 本身负责业务调用者授权、读写范围、返回范围、审计和业务规则。默认使用当前用户 ORM；明确契约批准的 API 可实施受控 sudo 并承担完整授权责任。不得新增绑定授权组件、通用 sudo 开关、ORM 拦截器或其他替代授权体系。

只开放明确的生产 Business API；不建设通用 API/ORM 执行器。测试 API 只用于隔离授权路径与实现行为验证。

## 13. 文档定位

- Architecture Design Philosophy：架构思想与建设方向。
- Construction and Validation Guide：建设及验证方法。
- Negative Architecture Principles：负向架构评审原则。
- Security Policy：安全授权及不可逾越的操作边界。

## 14. 版本变更

V1.1：在 V1.0 基础上明确 Business API 为正式业务写入的唯一开放路径，取消重复的通用对象级 CRUD 授权平台设计，明确 API 契约、间接操作、用户授权及分阶段安全验证要求。

V1.2：根据明确的管理员授权需求，增加独立 Agent Access Control、默认拒绝、原生权限交集及强制运行时检查；保留 Business API 唯一正式写入路径。本版为核心架构治理基线，具体实施由独立 SRS/TDD/CC 管理。

V1.3 Draft：明确 Agent 授权是按业务模型配置的全局权限基线，不绑定 Odoo 用户或用户组；每项访问必须同时满足 Agent 全局授权和当前用户 Odoo 原生权限，包括管理员用户。安全验证补充四种授权组合及 Inbound Order 撤销场景。

V1.3 Draft（2026-12-11）：采用 Agent Object 与 API 双授权交集，保留原文作为历史基线。

V1.4（2026-12-12）：根据批准的《Agent-Security-Authorization-Path-Separation Change Proposal v1.0》确立独立授权路径；移除 API 的 Object binding gate；明确 Business API 自身对调用者、操作、返回数据（包括受控 sudo 读取/写入）的责任；Agent API Enabled 限于 Agent API 专用入口，不影响普通 Odoo 原有业务路径。

**充分释放智能能力，严格控制正式业务数据操作。**

**AI 负责不确定性，ERP 负责确定性，Business API 负责连接两者。**
