# ERP Agent Security Policy V1.3

| 文档属性 | 内容 |
|---|---|
| 版本 | V1.3 |
| 日期 | 2026-12-11 |
| 状态 | Revised Draft — 待评审 |
| 上位文档 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3 |
| 关联需求 | [SRS-Agent-Access-Control-v1.2（Frozen，2026-12-11）](../SRS-Agent-Access-Control-v1.2.md) |

## 1. 目的

明确 ERP Agent 的数据访问、对象操作、业务执行及安全隔离边界，充分发挥 LLM 的理解、推理、规划、计算及执行能力，同时保护 ERP 正式业务数据、系统配置及用户权限。

## 2. 核心原则

- 不以限制智能能力代替安全管理。
- 不允许 Agent 超越当前用户的 ERP 原生权限。
- Agent 全局授权分为 Object Access Rights（Model + CRUD）和 Business API Access Rights（已注册 API Code + Enable/Disable），两者均对所有 Agent 用户生效，不按 Odoo 用户组或个人配置。
- Object 访问必须同时通过对应 Object Access Right 与当前用户 Odoo 原生权限。Business API 调用还必须通过对应 API Code 开放状态、API 声明的对象操作授权及当前用户原生权限。
- 正式业务数据的新增、修改、删除及业务状态变更必须通过明确开放的 Business API 执行。
- 不允许通过直接或间接调用绕过安全边界。
- Mapping、Skill、Prompt 及用户指令不得改变安全策略或扩大操作权限。
- 不剥夺用户在安全授权范围内的业务决策权。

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

每个开放的 Business API 应明确：

- 业务用途、操作对象及操作范围。
- 输入参数及必要的数据完整性要求。
- 当前用户所需的 ERP 权限。
- 业务规则、允许的副作用及事务边界。
- 执行结果及异常返回。

Business API 的开放范围构成 Agent 正式业务操作能力的边界。

Business API 必须复用 ERP 原生权限、业务规则及事务机制，不得通过提权、任意模型或方法参数绕过授权。

Business API 必须同时满足：API Code 已注册且 Enabled；每个声明对象/操作的 Agent Object Access Rights 允许；当前用户对实际目标 Odoo 记录具有 ACL 和 Record Rules 权限。检查 Model ACL 不能替代对实际目标记录应用 Record Rules。

对 HTTP Business API，Odoo 授权锚点只证明调用者具有相关 Odoo 操作权限，不能替代外部系统对实际外部对象、操作及用户/租户/公司范围的校验。具体外部对象范围必须由未来的每个 API 契约定义和执行。

每个 Business API 的代码注册和开放验收均须审查直接/间接业务对象、关联操作、实际目标记录、`sudo()` 使用、正常副作用和事务边界。管理员仅能 Enable/Disable 已注册 API，不能配置任意方法、URL、Callable 或执行 Schema。对象权限勾选不开放任意 ORM 写入或任意方法调用。

对 Odoo Model Method 和 ORM Service，单次调用失败必须通过 Odoo 现有 Cursor Savepoint 回滚本次局部数据库修改，再由 Agent Runtime 返回该 Function 失败。HTTP 外部副作用不受 Odoo Savepoint 控制，不承诺可回滚远端操作。

## 6. Agent Access Control 与用户任务授权

### 6.1 Agent 全局授权管理

管理员通过独立授权界面，为每个业务模型维护一条 Agent 授权记录，分别配置 Read、Create、Write、Unlink 及启停状态。

该记录定义 Agent 自身对业务模型的操作能力，不配置用户、用户组或个人归属。所有 Agent 用户共用同一 Agent 权限基线。Odoo 用户及其 Group、ACL、Record Rules 仍由 Odoo 原生机制独立管理；本 Policy 不复制、修改或替代这些权限。

没有 Agent 授权记录、记录停用或相应操作未启用时，Agent 对该模型的操作默认拒绝。管理员修改 Agent 权限配置的管理权限，不会自动授予管理员通过 Agent 访问业务模型的权限。受保护对象及凭证保护规则不因授权勾选而解除。

### 6.1.1 Business API Access Rights

管理员另行维护每个受信任代码注册 API Code 的 Enabled 状态。API Access 记录不存储/配置实现方法、URL、HTTP Method、Callable、参数 Schema 或凭证。未注册、无授权记录或 Disabled 的 API 不得调用。API Code Enable 是额外的 Agent 全局授权，不替代 API 涉及的 Object Access Rights 或当前用户 Odoo 权限。

### 6.2 强制运行时检查

所有任务涉及正式业务对象的访问必须在实际访问前检查适用的 Agent 全局授权，并由 Odoo 使用服务端当前用户执行原生 Model ACL 和实际目标记录的 Record Rules 检查；不接受 LLM 指定身份或权限。Business API 每次实际 dispatch 均须重新检查 API Code Enabled 及其全部对象/操作绑定。

模型发现、字段及关系探索、查询条件、关联投影、数据采集、结果交付及 Business API 均不得成为绕过授权的通道。任何用户，包括管理员，均不得在 Agent 全局授权拒绝时访问相应业务对象。

每次新的业务访问使用当前已提交的 Agent 全局授权和当前用户原生权限；撤销后，已有 Conversation 的后续访问同样受限。不得以已注入的知识或旧授权快照作为访问许可。已经合法交付的内容无法追溯收回；后续读取持久化结果仍须遵循适用的访问规则。

拒绝操作时返回明确且不泄露受保护数据的错误，允许 LLM 继续其他已授权操作。纯临时计算及应用自身正常记录操作不要求重复检查正式业务对象 CRUD，但仍须遵循隔离及自身权限。

### 6.3 用户任务授权

正式业务操作必须同时满足：

1. 对应 API Code 已由受信任代码注册，并在 API Access Rights 中 Enabled。
2. 每个目标 Model/Operation 的 Agent Object Access Right 均允许。
3. 当前用户拥有对应 Odoo Model ACL，且实际目标记录通过 Record Rules。
4. 对应 Business API 的输入、实际 Odoo/外部目标对象、操作范围及关联副作用符合该 API 的明确契约。
5. 操作符合本次用户任务授权范围。

任何一项不满足，均不得执行。

对于需要用户决定的业务风险，应提示并由用户决定是否继续；用户确认不能解除权限、安全及数据完整性限制。不要求所有已明确授权的业务操作重复确认。

## 7. 间接操作控制

安全策略同时适用于直接 ORM 操作、业务方法调用、关联对象修改、级联删除、自动化触发及其他具有业务副作用的操作。

Business API 必须明确直接业务对象、关联操作及允许的正常副作用，并在执行前落实 Agent API Code 权限、全部对象级 CRUD 授权以及当前用户 Model ACL/实际记录 Record Rules。具体 API 开放验收时检查实现及调用链的 `sudo()`、间接写入、级联/自动化副作用和目标记录范围；不能仅凭静态 Model 名称通过验收。未经审查的业务 `sudo()` 不得用于绕过 Object Access 或当前用户权限。ERP 内部技术性派生记录按 API 契约明确授权归属，不自动扩大业务授权范围。

Model Method/ORM Service 失败须利用 Odoo 现有 Savepoint 回滚本次调用内的局部 Odoo 数据库修改；异常回到 Runtime 工具错误处理后，当前 Odoo 事务仍应可继续。HTTP 外部服务不属于 Odoo 数据库事务，外部执行结果或副作用需按该 API 自身契约处理；本 Policy 不承诺远端回滚机制。

## 8. 临时数据与计算环境

允许 Agent 在授权的临时数据及隔离环境内自由进行数据组织、临时数据结构创建、Python 程序生成与执行、数据计算与转换、文件生成与编辑。

临时执行环境不得直接访问正式业务数据库，不得绕过 ERP 权限及事务机制，不得访问未经授权的其他用户或 Run 的临时数据。

Agent 消息、附件、临时数据及执行记录等自身功能所需的正常写入，按照现有明确授权的应用功能执行，不属于开放任意正式业务模型写入能力。

## 9. 安全边界与资源预算

| 类型 | 管理原则 |
|---|---|
| Agent 全局授权与 Odoo 原生权限 | 均强制执行，权限取交集 |
| 数据完整性 | 强制执行 |
| 执行环境隔离 | 强制执行 |
| 共享服务器资源保护 | 按必要技术边界执行 |
| 用户消费预算 | 独立运营管理，以用户周期累计消费为管理对象 |
| 模型推理与执行能力 | 不增加无依据的应用层限制 |
| 业务判断与任务决策 | 尊重用户授权及决策权 |

不得以安全为理由，增加与实际安全风险无关的模型执行限制。不得以单次任务 Token 消耗替代用户消费预算管理。

## 10. 审计与追溯

正式业务数据修改应能够追溯发起用户、用户任务及 Agent/Odoo 授权依据、调用的 Business API、操作对象与记录、操作类型、执行结果、执行时间及必要的数据变更信息。

优先复用 ERP 原生审计能力及 Agent 现有执行记录，不重复建设审计平台。审计记录不得通过普通 Agent 业务操作篡改或删除。

## 11. 安全验证

### 11.1 当前阶段

通过独立 Security Policy TV 验证 Object Access 和 API Access 两套管理界面、每模型/每注册 API Code 的全局授权、默认拒绝及两类权限与当前用户 Odoo 权限的交叉矩阵。对 API 明确验证：API Disabled；Object binding deny；Model ACL deny；实际目标 Record Rule deny；API Enabled 且各层 allow；HTTP 外部对象范围 deny。并验证授权撤销、关联访问、Savepoint 失败回滚及不存在未经授权的正式业务写入路径。

重点验证关闭 Inbound Order 及相关明细模型的 Agent Read 后，即使管理员用户具有对应 Odoo 原生查询权限，Agent 仍拒绝访问；重新授权后查询成功；再次撤销后已有 Conversation 的新业务访问被拒绝。

关键安全边界必须通过直接 Function 或组件级测试验证，不能以 LLM 主动拒绝作为底层安全机制有效的证据。

### 11.2 Business API 建设阶段

每新增或准备开放一个 Business API，必须在该 API 专属验收中检查 API Code 注册及开关、每个对象/操作的 Agent Object Rights、当前用户 Model ACL、实际目标记录 Record Rules、参数与实际目标范围、完整调用链上的 `sudo()`、间接业务操作、副作用和事务完整性。不能将静态 Odoo 授权锚点作为实际记录或 HTTP 外部目标范围的替代证据。

Model Method/ORM Service 必须通过“局部写入后抛出失败”的验证证明 Savepoint 回滚；验证失败输出后请求事务仍可继续。HTTP API 分别验证本地 Odoo Savepoint 能回滚本地写入，但不能据此宣称远端副作用被回滚。

Security Policy TV 应验证 Agent 无法绕过已开放的 Business API 直接操作正式业务数据。

安全验证应同时包含负向越权测试和正向授权任务测试。

## 12. 实施原则

本 Policy 是安全设计及架构评审依据，不直接构成新增功能的实施授权。

当前阶段保持正式业务数据的只读访问能力，以及现有授权的临时数据、文件和 Agent 自身记录操作。

建设每个业务模型一条的 Object Access Rights，以及每个已注册 API Code 一条的 Business API Access Rights；由管理员使用标准 List/Form 管理。所有 Agent 用户共用两类授权基线，当前用户权限继续由 Odoo Group、ACL、Record Rules 管理。具体生产 Business API 仍按实际需求逐个建设及验收；不得预先开放通用 API，不建设复杂权限平台，不重复 Odoo 原生权限。测试 API 只用于验证授权机制。

具体 API、模型及操作范围在相关业务能力建设时确定。

## 13. 文档定位

- Architecture Design Philosophy：架构思想与建设方向。
- Construction and Validation Guide：建设及验证方法。
- Negative Architecture Principles：负向架构评审原则。
- Security Policy：安全授权及不可逾越的操作边界。

## 14. 版本变更

V1.1：在 V1.0 基础上明确 Business API 为正式业务写入的唯一开放路径，取消重复的通用对象级 CRUD 授权平台设计，明确 API 契约、间接操作、用户授权及分阶段安全验证要求。

V1.2：根据明确的管理员授权需求，增加独立 Agent Access Control、默认拒绝、原生权限交集及强制运行时检查；保留 Business API 唯一正式写入路径。本版为核心架构治理基线，具体实施由独立 SRS/TDD/CC 管理。

V1.3 Draft：明确 Agent 授权是按业务模型配置的全局权限基线，不绑定 Odoo 用户或用户组；每项访问必须同时满足 Agent 全局授权和当前用户 Odoo 原生权限，包括管理员用户。安全验证补充四种授权组合及 Inbound Order 撤销场景。

V1.3 Draft 修订（2026-12-11）：关联需求更新至 SRS-Agent-Access-Control-v1.2；明确 Object Access 与 API Code Access 两类全局授权，补充 API 实际目标记录 Record Rules、HTTP 外部对象范围、逐 API 检查 `sudo()`/间接操作/副作用及 Model Method/ORM Service Savepoint 失败回滚要求。SRS v1.2 已冻结为需求基线；Security Policy V1.3 自身仍为 Draft，待独立评审冻结。

**充分释放智能能力，严格控制正式业务数据操作。**

**AI 负责不确定性，ERP 负责确定性，Business API 负责连接两者。**
