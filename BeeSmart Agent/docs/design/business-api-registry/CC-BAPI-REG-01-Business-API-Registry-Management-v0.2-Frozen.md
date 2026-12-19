# CC-BAPI-REG-01 — Business API 注册管理完善 v0.2 Frozen

| 属性 | 内容 |
|---|---|
| 状态 | Frozen v0.2；用户批准按本契约实施 |
| 日期 | 2026-12-18 |
| 源码调研 | [Business API Registration Audit v1.0](../../diagnostics/BeeSmart-Agent-Business-API-Registration-Audit-v1.0.md) |
| 安全基线 | [SRS Agent Access Control v1.3](../../SRS-Agent-Access-Control-v1.3.md)、[TDD v1.2](../TDD-Agent-Access-Control-v1.2.md)、[Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md) |
| 验证环境 | 现有 Docker Odoo、`odoo18e_llm` 开发测试数据库；不新建环境 |

> v0.2 冻结用户批准的设计，并纳入 Registry/Access 关联、多 Worker 覆盖和 Agent 管理隔离要求。

## 1. 源码现状

- `register_business_api()` 把可信 Python addon 定义放入进程内 `_REGISTRY`；Schema、固定执行绑定和版本均来自 Python。[Registry](../../../wd_agent/models/business_api_registry.py#L14-L22) [注册接口](../../../wd_agent/models/business_api_registry.py#L70-L144)
- `wd.agent.api.access` 是授权模型，不是注册目录。现有管理员可手工创建 Access 行；`api_code` 可被改写，且改写时不会清除原授权组和批准值。[Access model](../../../wd_agent/models/business_api_access.py#L28-L60) [create/write](../../../wd_agent/models/business_api_access.py#L111-L143)
- 当前只有 Access Rights 菜单，没有独立 Registry List/Form；核心初始化 hook 只导入 Knowledge Catalog，API Access 行没有自动同步。[Access Views](../../../wd_agent/views/business_api_access_views.xml#L3-L63) [初始化 hook](../../../wd_agent/hooks.py#L7-L16)
- Odoo 18 在完整 Registry 构建后调用 `_register_hook()`，模块加载后可用它统一同步，不要求每个业务 addon 增加对 `wd_agent` 的修改。[Odoo 调用点](../../../../odoo/modules/loading.py#L607-L617)
- Function 暴露与 dispatcher 的现有服务端授权检查已存在，本 CC 保持不变。[Runtime 暴露](../../../wd_agent/models/agent_runtime.py#L1065-L1073) [API dispatch](../../../wd_agent/models/business_api_access.py#L373-L403)

## 2. 最小设计

1. **新增只读目录。** 新增 `wd.agent.api.registry` 模型及系统管理员专用 List/Form。字段显示 API Code、Name、Description、Provider Module、Type、Model、Method/Handler、Input Schema、Effects、Transaction Boundary、Security Contract Version、Registration Status。它是 Python Registry 的展示快照，不是执行定义来源；管理员即使通过 ORM/RPC 也不能创建、修改或删除。
2. **自动同步。** `wd_agent` 在完整 Odoo Registry 构建时，基于 `registered_business_apis()` 经 ORM 幂等 upsert 目录记录。provider addon 继续只需导入并调用现有 `register_business_api()`。
3. **自动建 Access 与显式关联。** 新 API 首次出现时自动建一条 Access：disabled、授权组为空、契约未批准。Access 以唯一 `registry_id` Many2one 关联 Registry，Registry 反向展示对应 Access。Registry List/Form 显示启用、授权组、契约批准状态，并提供打开对应 Access Form 的动作。重复同步按 API Code 匹配，不覆盖已有授权；两类记录保持唯一。
4. **收紧 Access 管理。** 仅 `base.group_system` 可访问管理菜单及模型。管理员只能维护授权组、启用/禁用和通过既有审批动作批准契约；服务端禁止手工创建/删除 Access 行，并拒绝修改已创建的 API Code。Registry 始终只读。
5. **契约变化。** Security Contract Version 改变时清除旧批准值；保留 enabled/授权组配置，但重新审批前 Runtime 不暴露、不执行该 API。
6. **静态执行。** 数据库快照只展示文字化 handler 名称和 JSON Schema；不得由 DB 内容加载或执行 Python、任意方法、URL、凭证或动态 Function。

Registration Status 采用四种显示值：`registered`、`provider_uninstalled`、`definition_removed`、`adapter_unavailable`。只有当前 Python 注册且 provider 可用的 API 才参与现有 Runtime Function 暴露和调用检查。

**统一授权拦截与并发：** 不新增 Dispatcher 或独立权限拦截框架。LLM 发起的 API Function 一律继续通过现有统一 `_dispatch_function()`、fresh Access 检查后才可进入 Handler。同步使用唯一约束与 ORM savepoint 应对并发创建；冲突时重读既有记录，不重置授权状态。多 Worker 仅共享数据库中的 Registry/Access 状态，执行授权仍走现有统一检查。

## 3. 生命周期规则

| 事件 | Registry | Access |
|---|---|---|
| provider 安装或服务重启 | 自动同步当前静态注册 | 缺少时自动建立默认拒绝行 |
| provider 正常升级 | 更新描述快照 | 保留现有组、启用状态及有效批准 |
| 契约版本变化 | 更新版本信息 | 清除批准值，等待重新审批 |
| API 从源码移除/provider 卸载 | 保留记录并标记不可用 | 禁用、清组、清批准，不删除历史行 |
| 重新安装 | 状态恢复为 registered | 保持 disabled、空组、未批准，不恢复旧授权 |

上述 `_register_hook()` 对模块安装、升级、卸载、重装、服务重启、多 Worker 及 API 定义移除的实际覆盖必须通过定向测试验证。标准 Odoo 多 Worker 由 master preload Registry 后再 fork HTTP Worker，因此启动同步只在该 Registry 构建阶段执行；更新/重载时重复同步须保持幂等。若 Odoo 18 实际生命周期有遗漏，只补足对应事件的最小钩子，不重构同步或授权架构。

同步只使用静态注册数据和 Odoo ORM。不同步 Python 行为哈希；业务方改变安全行为时必须提升 `security_contract_version`。

## 4. 安全约束与范围

- Registry 和 Access 的菜单、Action、视图及模型权限限 `base.group_system`；普通用户通过 ORM、RPC、直接 Action URL 均由服务端拒绝。
- 即使是系统管理员，Agent 侧也不能注册 API、修改定义或管理授权；只读 Registry 没有外部写入口，Runtime 不暴露管理 Function。
- 系统管理员通过 Agent 调用业务 API，仍须满足 `agent.use`、该 API enabled、获批契约版本及授权组匹配。注册不等于授权。
- 保留 Business API 独立授权；不添加 Agent Object Access 绑定，不改变 Capability、Odoo ACL、Record Rules 或 API 自身的权限责任。[Security Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md#5-business-api-安全边界)
- **包含：** Registry 目录、自动 Registry/Access 同步、API Code 不可变、管理权限及生命周期测试。
- **排除：** 具体业务 API、Dataset/Excel 交付、Mapping/Skill/Prompt/Runtime Instruction 修改、数据库驱动执行、权限架构重构。

## 5. 测试计划（实施后）

复用现有 Docker Odoo 和 `odoo18e_llm`，通过 Odoo ORM、原生模块生命周期和自动化测试；不直接执行 SQL、不新建环境、不调用真实 LLM。使用 `wd_agent_api_test` 既有测试 API，不新增业务 API。

### 正向测试

- Registry 同步字段与 Python 定义一致；首次 Access 默认 disabled、空组、未批准。
- 重复同步、正常升级和服务重启无重复行，且保留既有授权配置。
- 契约版本变化清批准值；重新审批后原有授权路径可调用 API。
- provider 安装、卸载、重装后状态正确；卸载期间拒绝调用，重装不恢复旧授权。
- 系统管理员通过 UI/ORM 可读 Registry；可在 Access 中配置授权组、审批及启停。
- Registry 与 Access 具有唯一 ORM 关联；Registry 展示当前授权状态，并可跳转对应 Access。
- 系统管理员 Agent user 具备完整独立授权时，既有测试 API 调用成功。

### 越权负向测试

- 系统管理员经 ORM/RPC 尝试创建、修改、删除 Registry：服务端拒绝；普通用户不能读写 Registry 或 Access，包括直接 URL/RPC。
- 管理员手工创建/删除 Access 或修改 API Code/批准字段：服务端拒绝；授权配置只能改授权组、启停或调用受控审批动作。
- 即使错误授予 Agent 用户 Registry/Access 的 Agent Object Access，Agent 仍不能经通用 ORM Function、Business API、伪造身份/上下文或其他 Function 管理 Registry/Access。
- 伪造 Agent Function 名称/参数要求注册 API 或修改 Access：无对应 Function，dispatcher 拒绝且数据无副作用。
- 系统管理员 Agent user 缺少 `agent.use`、API 授权组或契约批准时，Function 不暴露且直接伪造调用被拒；不因管理员身份放行。
- 复用现有定向测试确认 API fresh 授权检查继续有效；Object Access、Capability、ACL、Record Rules 定义不变。
- 两个独立 Odoo cursor 重复执行同步时无重复记录或授权恢复；实际以两个 HTTP Worker 启动，核实 Registry hook 在 Worker fork 前执行且服务可用。
- `_register_hook()` 安装/升级与实际 provider 卸载/重装均验证；独立 Odoo master 并行启动同一数据库不属于现有开发环境拓扑，本阶段不伪称已做跨 master 并发压测。

测试完成后恢复测试 provider 原安装状态，并用 ORM 清理临时权限。只运行本次受影响的定向测试，不重复完整安全矩阵。以服务端授权结果和实际数据副作用作为证据，不以模型文本判断权限是否生效。

## 6. 通过条件

有效静态 API 自动出现唯一 Registry 与默认拒绝 Access 记录；同步、升级和重启不覆盖有效授权；契约变化、卸载和重装遵循上述撤权规则。Registry 对所有外部调用者只读，Access 管理仅系统管理员可操作且 API Code 不可变。Agent 无管理路径，且管理员经 Agent 调用仍受独立 API 授权控制。定向自动化与 Docker Odoo 正反向验证通过，原有权限机制无回归。

## 7. 架构原则核对

依据归档索引指定的架构思想 v1.2、建设指南 v1.1、负向原则 v1.3。适用原则：NP-07、10、14、19、24、26、33，均符合：采用 Odoo 原生 ORM、Registry Hook 和 List/Form，以静态 Python 为执行源，范围只包含当前管理缺口。NP-01–06、08–09、11–13、15–18、20–23、25、27–32 均不适用：本 CC 不涉及任务规划、业务数据处理、Skill/Prompt、查询 Function 语义或结果交付；验收测试不成为 Runtime 门禁。无例外申请。

## 8. 待确认

v0.1 的三个方案决策已获用户同意；以下补充已纳入 v0.2 Frozen 实施范围，不再作为待确认事项。

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-18 | 源码调查后的简明方案与测试计划。 | 已由 v0.2 取代 |
| v0.2 Frozen | 2026-12-18 | 纳入用户批准：Registry-Access 关联及授权状态导航、复用统一 Handler 授权拦截、验证全生命周期/多 Worker、Agent 管理对象隔离和并发幂等。 | 已实施；验收见 [实施与验收报告](../../implementation/CC-BAPI-REG-01/Implementation-and-Acceptance-Report-v0.2.md) |
