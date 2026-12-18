# BeeSmart Agent Business API 注册与调用机制调查

**版本：** v1.0
**调查日期：** 2026-12-18
**范围：** 当前仓库的 `wd_agent`、Business API 测试提供模块及其运行代码。
**方式：** 只读源码、清单、XML、ACL 与测试代码检查；未连接 Odoo/数据库，未调用真实 LLM，未修改业务代码、权限、配置、Skill、Mapping 或 Runtime Instructions。

## 1. 结论摘要

BeeSmart Agent 的 Business API 不是数据库驱动的可编程 API 表。受信任的 Odoo addon 在 Python 导入期间调用 `register_business_api()`，把静态定义放入进程内 `_REGISTRY`。数据库模型 `wd.agent.api.access` 只管理已注册 API 的启用、授权组和安全契约批准，不存储执行器或参数 Schema。

当前仓库中，除注册函数本身及测试外，六个实际 API 定义都在隔离测试 addon `wd_agent_api_test`；没有发现生产业务 addon 的注册定义。因此，下面的 `partner.lookup_address` 完整示例是**测试夹具**，不能当作生产 API 或直接启用的业务能力。

授权分两层：Agent Function 列表按 `agent.use`、API 启用状态、获批契约版本及当前用户有效 Odoo 组筛选；调用时服务端重新检查授权并校验参数。Business API 调用**不自动检查** Agent Object Access 的模型 CRUD 授权；被调用实现以当前用户 ORM 操作时，原生 ACL、Record Rules 和字段组限制由 Odoo ORM 执行。受信任的 API 代码仍可主动使用 `sudo()`，所以代码审查与 API 契约审批是关键边界。

API 与 Business Skill/Mapping 分离。符合权限的 API 会作为独立 Function 暴露给模型；Skill/Mapping 作为知识提示，不注册 API、不授权 API。API 返回值作为 Function Output 返回模型，不会自动转换为 Local Data Workspace Dataset、List View 或 Excel 文件。

源码还显示两项需优先关注的管理风险：修改 `wd.agent.api.access.api_code` 时，`write()` 不清除原有 enabled、授权组和已批准版本；如果两个 API 的契约版本相同，原批准值可能满足新 API 的版本比较。另一个是静态重复注册比较键不包含 `handler` 和 `external_scope_check`，同进程热重载时可能保留旧处理器。这些是源码级发现；本次没有执行利用测试或修复。

## 2. 证据边界与仓库现状

对仓库 Python 源码执行全量搜索后，注册定义只出现在 `wd_agent_api_test/models/api_definitions.py`（六项）以及测试中临时注册的用例；核心 `wd_agent` 中没有业务 API 注册调用。测试 addon manifest 将其标注为隔离测试插件，依赖 `wd_agent`，且默认不自动安装。[注册定义](../../wd_agent_api_test/models/api_definitions.py#L1-L153) [测试插件清单](../../wd_agent_api_test/__manifest__.py#L1-L12)

本报告区分：

- **源码已确认：** 可直接由实现、manifest、XML、ACL 或自动化测试代码确认的结构和控制流。
- **未在本次验证：** 需要目标 Odoo 实例、安装状态、运行日志或实测请求才能确认的环境状态。本报告没有宣称任何当前数据库中实际存在或启用了某 API。

## 3. 当前架构与数据模型

### 3.1 注册描述符：进程内 Python 数据

注册函数位于 `wd_agent/models/business_api_registry.py`。`_REGISTRY` 是模块级 Python dict；API Function 名称由 `business_api__` 加 API Code（`.` 替换成 `_`）得到。该模块提供 `register_business_api()`、`registered_business_apis()`、`registered_api()` 和 `registered_api_for_function()`，没有对应的 API 定义 ORM 模型。[Registry](../../wd_agent/models/business_api_registry.py#L14-L22) [注册和读取函数](../../wd_agent/models/business_api_registry.py#L70-L144)

注册描述符包括：

| 描述符属性 | 用途 | 持久化位置 |
|---|---|---|
| `api_code`、`name`、`description` | 标识和模型可见说明 | Python addon 源码/进程注册表 |
| `api_type`、`provider_module` | 执行类型和提供模块 | Python addon 源码/进程注册表 |
| `parameters` | 输入 JSON Schema 子集 | Python addon 源码/进程注册表 |
| `effects`、`transaction_boundary` | 行为/事务声明 | Python addon 源码/进程注册表；当前只验证并保存在描述符中 |
| `security_contract_version` | 管理员批准版本比较值 | Python addon 源码；批准值另存于 Access 行 |
| `model`、`method` 或 `handler` | 固定执行绑定 | Python addon 源码/进程注册表 |
| `external_scope_check` | `http_stub` 的固定范围检查 | Python addon 源码/进程注册表 |

`api_type` 仅接受 `model_method`、`orm_service`、`http_stub`。Model Method 必须绑定已注册模型及 `_agent_api_*` 私有适配方法；Service 和 HTTP Stub 必须绑定一个固定 Python callable；HTTP Stub 还须有固定范围检查函数。名称虽为 HTTP Stub，但核心没有通用 HTTP 客户端或可由数据库指定的 URL/凭证；测试处理器返回固定本地值，没有发出网络请求。[类型和绑定校验](../../wd_agent/models/business_api_registry.py#L70-L99) [测试 Stub](../../wd_agent_api_test/models/api_definitions.py#L90-L111)

注册器只接收对象参数 Schema，拒绝额外属性；属性类型限 `string`、`integer`、`number`、`boolean`，属性可含 `description`、同类型 `enum`。不支持嵌套对象、数组、null 或正式输出 Schema。[参数 Schema 校验](../../wd_agent/models/business_api_registry.py#L25-L68)

### 3.2 数据库模型：API 访问授权，而非 Registry

`wd.agent.api.access` 是唯一 Business API 管理模型。其字段如下：[模型定义](../../wd_agent/models/business_api_access.py#L28-L60)

| 字段 | Odoo 类型 | 说明 |
|---|---|---|
| `api_code` | 动态 `Selection`，必填、索引、不可复制 | 选项来自当前进程中已注册且提供模块状态可用的 API Code；数据库保存所选 code |
| `enabled` | Boolean，默认 False，索引 | 是否允许被暴露及调用 |
| `authorized_group_ids` | Many2many → `res.groups` | 至少命中一个授权组即可；关系表 `wd_agent_api_access_group_rel` |
| `security_contract_version` | 计算 Char，只读 | 当前静态注册版本，不是批准值 |
| `approved_security_contract_version` | Char，只读，限系统管理员字段组 | 管理员显式批准的版本 |
| `api_name`、`description` | 计算 Char/Text，只读 | 从静态注册描述符读取 |
| `api_type` | 计算 Selection，只读 | `model_method` / `orm_service` / `http_stub` |
| `model_name`、`method_name` | 计算 Char，只读 | 仅 Model Method 显示 |

`api_code` 有数据库唯一约束。该模型没有参数 Schema、输出结构、handler、effects、事务边界或 API 代码版本哈希字段；这些定义仍来自 Python。[字段与唯一约束](../../wd_agent/models/business_api_access.py#L28-L60)

`_available_registrations()` 以 `provider_module` 查询 `ir.module.module`，允许 `installed`、`to install`、`to upgrade` 状态；只有注册表中存在且提供模块状态合格的定义进入 Selection 与调用范围。[提供模块过滤](../../wd_agent/models/business_api_access.py#L62-L99)

### 3.3 生命周期与同步

测试 addon 通过 `models/__init__.py` 导入 `api_definitions`；该文件导入时执行注册函数。因此注册是随 Python addon 导入加载的代码注册，不是装饰器、XML 数据记录或数据库配置执行器。[测试 addon 导入链](../../wd_agent_api_test/models/__init__.py#L1-L3) [API 定义](../../wd_agent_api_test/models/api_definitions.py#L1-L21)

核心 `wd_agent` 的 `post_init_hook` 用来导入静态 Knowledge Catalog，而不是同步 Business API 授权行。[核心 manifest](../../wd_agent/__manifest__.py#L1-L21) [Hook](../../wd_agent/hooks.py#L7-L16) `wd_agent` 将 Access Rights 视图 XML 和 ACL 纳入模块数据，但没有 API 定义 XML。[manifest 数据清单](../../wd_agent/__manifest__.py#L9-L20)

因此：

1. 新 API 的执行器、Schema、描述等随提供 addon 的 Python 代码维护；代码要进入服务端 Python/Odoo Registry 加载范围，提供模块必须处于可用安装状态。
2. 模块导入会注册代码定义；核心不会自动为每个定义建立 `wd.agent.api.access` 行。管理员需在管理界面创建授权行。
3. API Code 被代码移除或 provider 未安装后，定义不再进入 `_available_registrations()`；核心没有通用同步任务清除相应数据库 Access 行。
4. 卸载清理依赖 provider addon 自己的 `uninstall_hook`。测试插件 hook 调用 `_deactivate_provider_apis()`，清空 enabled、授权组和批准版本，但保留 Access 行；核心提供清理辅助方法，不会自动给任意第三方模块安装卸载 hook。[清理辅助方法](../../wd_agent/models/business_api_access.py#L262-L278) [测试插件卸载 hook](../../wd_agent_api_test/__init__.py#L1-L6)
5. 同 API Code 再注册时，稳定元数据相同则返回已存描述符；不同则抛 ValidationError。重复比较包含公开定义、类型、提供模块、Schema、effects、事务声明、契约版本和 model/method，但不比较 `handler`、`external_scope_check`；不同 API Function 名称冲突会拒绝。[重复注册逻辑](../../wd_agent/models/business_api_registry.py#L117-L128)

### 3.4 管理界面

现有 List/Form 是 **Business API Access Rights**，模型为 `wd.agent.api.access`，Action、菜单限制在 `base.group_system`。列表和表单显示 API Code、派生名称/类型/Model/Method/契约版本、授权组、启用状态和描述；表单有“Review and Approve Security Contract”按钮。没有单独维护 API 定义、handler、Schema 或输出结构的 Registry 界面。[List/Form/菜单](../../wd_agent/views/business_api_access_views.xml#L3-L63)

ACL CSV 只给系统管理员该模型读写创建删除权限。[Access ACL](../../wd_agent/security/ir.model.access.csv#L30-L31)

### 3.5 关系图

```mermaid
flowchart LR
    PA[业务 Provider Odoo addon<br/>manifest + Python 实现]
    IMP[Python 导入 api_definitions]
    REG[进程内 _REGISTRY<br/>固定描述符/Schema/执行器]
    INST[ir.module.module<br/>provider 状态]
    ACCESS[wd.agent.api.access<br/>enabled / groups / approved version]
    ADMIN[系统管理员 List/Form]
    PA --> IMP --> REG
    INST -->|installed / to install / to upgrade| REG
    REG -->|动态 API Code 选项和派生信息| ACCESS
    ADMIN -->|手工创建、授权、启用、批准| ACCESS
    ACCESS -->|筛选 Function + 调用时重新检查| RT[Agent Runtime]
```

## 4. API 授权和权限边界

### 4.1 用户的有效 API 权限

Function 暴露要求用户具备 `agent.use`。之后系统从受信任注册表中找可用 API，读取 enabled Access 行，检查批准契约版本、授权组及 Agent Capability。授权组计算为用户直接组与其传递 implied groups 的并集；与 API 的授权组任意一个相交即可通过。属于多个权限组时权限是**并集/任一命中**，不是要求全部组都命中。[暴露筛选和组匹配](../../wd_agent/models/business_api_access.py#L145-L195)

创建 Access 行会把 `approved_security_contract_version` 重置为空。管理员须在 enabled 且至少配置一个组后执行批准动作；动作将当前注册的 `security_contract_version` 存入批准字段。调用时二者必须相等。[创建和批准](../../wd_agent/models/business_api_access.py#L111-L143) [调用授权](../../wd_agent/models/business_api_access.py#L198-L260)

### 4.2 两阶段检查与撤销

- **暴露阶段：** `_tool_definitions()` 通过 `_enabled_descriptors_fresh()` 取用户当前可用 API，并生成 Function。该清单决定模型可发现的能力，但不是最终授权。
- **调用阶段：** `_execute_tool()` 对 Function 分发给统一 Business API dispatcher；`_dispatch_function()` 经 `_check_api_access_fresh()` 重新读取注册、可用状态、enabled、审批版本、组权限、`agent.use` 和参数 Schema。
- 新授权变更提交后，下一次 Function 清单或调用的 fresh check 会重新读取授权状态；正在执行且已经越过服务端检查的调用不会被源码保证为中途取消。

新游标授权检查实现于 `_run_fresh_authorization_check()`，保留数据库、uid、context 和 `su`，在单独 Registry cursor 中执行只读授权函数；该实现说明其目的在于避免长 Responses 事务中的 REPEATABLE READ 快照遮住已提交的撤权。[fresh 检查](../../wd_agent/models/agent_access.py#L207-L231) [Runtime 暴露与分发](../../wd_agent/models/agent_runtime.py#L1065-L1073) [统一 dispatcher 入口](../../wd_agent/models/agent_runtime.py#L1075-L1124) [dispatcher fresh check](../../wd_agent/models/business_api_access.py#L373-L403)

API disabled、授权组清空或契约不匹配会在调用端失败；清空组会从暴露清单剔除并在执行时拒绝。Access 行删除同样使 API 没有授权行而不能执行。

### 4.3 与 Agent Object Access、ACL、Record Rules 的关系

Business API Access 授权只回答“谁可调用这个已注册 API”。`_dispatch_function()` 本身没有按 API 底层模型调用 Agent Object Access 的模型 CRUD 检查。现有自动化测试明确验证：撤销 `res.partner` / `res.country` 的 Agent Object Access read grant 后，已授权 `partner.lookup_address` 仍成功；但直接 Object Access 检查被拒绝。[独立性测试](../../wd_agent_api_test/tests/test_business_api_access.py#L473-L481)

Model Method / Service 实现使用当前 `env` 执行 ORM 且未提权时，Odoo 原生 ACL、Record Rules、字段访问控制仍由 ORM 的 `search()`、`read()`、`write()` 等调用执行。测试覆盖了 ACL 拒绝和 Record Rule 过滤。[ACL 测试](../../wd_agent_api_test/tests/test_business_api_access.py#L483-L494) [Record Rule 测试](../../wd_agent_api_test/tests/test_business_api_access.py#L496-L520)

这不是核心对所有 handler 的沙箱保证。业务 provider 是受信任 Python 代码；使用 `sudo()` 的 handler 可以绕开普通 ORM 的 caller ACL/Record Rules，必须由 handler 自身实施并测试其额外授权边界。隔离测试插件含一个仅供测试的 controlled-sudo API，展示了它在 `sudo()` 前自行检查组与记录所有权的实现，不应当作生产接口。[测试 sudo handler](../../wd_agent_api_test/models/api_definitions.py#L114-L153)

因此，API-specific Access、Agent Object Access、Odoo ACL/Record Rules 是不同机制：API-specific Access 必须有；Agent Object Access 不会自动附加到 Business API；Odoo 原生权限由 API 代码的具体 ORM 路径决定，不能用 Function 授权替代。

## 5. Business API 与 LLM、Skill、Workspace 的调用流程

### 5.1 LLM 如何发现 API

Runtime 先准备其他通用 Function，再遍历当前用户的 `_enabled_descriptors_fresh()`，每个 API 产生一个独立 Function，名称形如 `business_api__partner_lookup_address`，并将静态描述和 `parameters` 传给模型，`strict=False`。不是一个接收 API Code 的通用 `call_business_api` Function。任意 Function 调用都通过服务端统一 `_execute_tool()` 分派给 `_dispatch_function()`。[Function 暴露](../../wd_agent/models/agent_runtime.py#L1050-L1073) [Function 分派](../../wd_agent/models/agent_runtime.py#L1075-L1124)

Responses 中模型给出的参数 JSON 被解析后传给 Function 实现，结果再以 `function_call_output` 序列化并送回模型继续执行。[调用及错误处理](../../wd_agent/models/agent_runtime.py#L535-L570) [Function Output](../../wd_agent/models/agent_runtime.py#L615-L627)

服务端不会因工具定义中的 Schema 而信任模型输入。注册阶段检查 Schema；执行阶段 `_validate_arguments()` 检查 JSON object、必填字段、未声明字段、精确标量类型、有限数值及 enum；后续业务含义、对象 ID、公司范围、日期范围等仍需 handler 实施验证。[运行时参数验证](../../wd_agent/models/business_api_access.py#L334-L371)

### 5.2 Business Skill 与 Mapping

Knowledge Catalog 将 Skill 与 Mapping 作为两类知识文档管理，Runtime 在准备用户输入时解析文档、版本和映射关系，将正文放入 prompt knowledge block；选中的 Skill 可作为执行指导，Mapping/自动加载 Skill 作为参考。[知识模型类型](../../wd_agent/models/knowledge_catalog.py#L42-L100) [正文进入 prompt](../../wd_agent/models/agent_runtime.py#L2310-L2399)

从源码未发现 API Access 行与 Skill/Mapping 的 `api_code` 关系字段或联动授权逻辑。Skill 可以用文字建议模型调用某 API、解释其业务术语和参数语义，但它不会注册 API、让其进入 Function 列表、批准安全契约或授予 API 权限。调用能力仍由独立的 Business API Access fresh check 控制。

### 5.3 结果交付和 Local Data Workspace

API handler 的返回值经 `json.dumps()` 确认可序列化后直接成为 Function 结果；Runtime 将其作为 Function Output 返回模型。核心没有在 API dispatch 后自动创建 `wd.agent.result.set`、Dataset 或 `result_ref` 的步骤。

Local Data Workspace 的 Dataset 路径是独立 Function：`search_records(result_mode="local", columns=...)` 显式完整物化查询、返回 `result_ref`；`transform_result` / `execute_local_script` 操作 Dataset；`create_dataset_view` 只接受 Dataset `result_ref`。导出路径 `export_records` 与 Hosted Code Interpreter 绑定。API handler 返回的字典或列表不能直接传入 Dataset View 流程。[local 查询入口](../../wd_agent/models/agent_runtime.py#L1350-L1367) [Dataset 返回引用](../../wd_agent/models/agent_runtime.py#L1512-L1520) [Dataset View 来源校验](../../wd_agent/models/agent_runtime.py#L2085-L2113) [Hosted 导出](../../wd_agent/models/agent_runtime.py#L2124-L2135)

### 5.4 完整链路图

```mermaid
sequenceDiagram
    participant Addon as Provider addon Python
    participant Reg as _REGISTRY
    participant Admin as API Access 管理员
    participant DB as wd.agent.api.access
    participant RT as Runtime
    participant LLM as Responses 模型
    participant ORM as 业务 ORM/handler
    Addon->>Reg: register_business_api(固定 API/Schema/handler)
    Admin->>DB: 选择 api_code、启用、配置组、批准契约版本
    RT->>DB: fresh 查询用户可用 API
    DB-->>RT: enabled + contract + group + agent.use 匹配的描述符
    RT->>LLM: 单独 Function 名称、描述、parameters
    LLM-->>RT: Function call + arguments
    RT->>DB: fresh 重查授权并校验参数
    RT->>ORM: savepoint 内调用固定 Model Method/handler
    ORM-->>RT: JSON 可序列化结果
    RT-->>LLM: function_call_output
```

## 6. 完整实例：`partner.lookup_address`（仅测试夹具）

此 API 在 `wd_agent_api_test/models/api_definitions.py` 注册。描述符为：

```python
register_business_api(
    api_code="partner.lookup_address",
    name="Partner Address Lookup (Test Only)",
    description="Read the first visible contact matching a name and return its address fields.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="res.partner",
    method="_agent_api_lookup_address",
    parameters={
        "type": "object",
        "properties": {"name": {"type": "string", "description": "Contact name to search with ilike."}},
        "required": ["name"],
        "additionalProperties": False,
    },
    effects=("read",),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
)
```

代码位置：[完整定义](../../wd_agent_api_test/models/api_definitions.py#L4-L21)。实际实现链路：

1. addon 的 `models/__init__.py` 导入 `api_definitions`，Python 导入时将 `partner.lookup_address` 注册到 `_REGISTRY`。[导入链](../../wd_agent_api_test/models/__init__.py#L1-L3)
2. `_available_registrations()` 发现 `wd_agent_api_test` 状态可用后，在 API Code Selection 中提供该项；管理员在 **Business API Access Rights** 建立对应行，配置 enabled、授权组，审批版本 `1`。它不由 API 定义自动生成。[动态注册筛选](../../wd_agent/models/business_api_access.py#L62-L99) [管理表单](../../wd_agent/views/business_api_access_views.xml#L27-L53)
3. 有 `agent.use`、有效组匹配、Access 行 enabled 且契约版本批准的用户，其 Runtime 工具表获得 `business_api__partner_lookup_address`，描述与 `name` 参数 Schema 来自 Python 描述符。[Function 构造](../../wd_agent/models/agent_runtime.py#L1065-L1072)
4. 模型返回 JSON 参数后，Runtime dispatch 到 `_dispatch_function()`。dispatcher 使用新授权检查并校验必填、额外参数、类型等，然后在 Odoo savepoint 中以固定绑定调用 `res.partner._agent_api_lookup_address(name=...)`。[dispatcher](../../wd_agent/models/business_api_access.py#L373-L403)
5. 私有适配器自身再次调用 `_check_api_access()`，随后 `_api_lookup_address_impl()` 以当前 Odoo user 搜索首个可见联系人（`name ilike`、`id asc`、`limit=1`），用 ORM `read()` 取街道、城市、邮编和国家，并返回字段字典；没有用 `sudo()`。[适配器与实现](../../wd_agent_api_test/models/res_partner.py#L7-L38)
6. 结果必须能通过 `json.dumps()`，再返回 Runtime 并序列化为 Responses Function Output 给模型。Runtime Business API 日志只记录参数名/类型、结果类型/字段名摘要，但调用结果本身仍被送回模型上下文。[摘要日志](../../wd_agent/models/business_api_access.py#L427-L443) [Function Output](../../wd_agent/models/agent_runtime.py#L615-L627)

测试通过 Odoo JSON-RPC 直接调用 `_agent_api_lookup_address` 会被拒绝，确认示例适配器不是通用外部 RPC 入口。[私有方法 RPC 测试](../../wd_agent_api_test/tests/test_business_api_access.py#L805-L820)

## 7. 新增“历史库存查询 API”的现有机制操作步骤

下面是基于现有源码机制的实施清单，不是已经开发或验收的功能。历史库存口径在代码前必须由业务人员确认：截至日期/时区边界、内部及在途库位、子库位展开、公司、产品变体、批次/序列号、货主、包装、计量单位及调拨/退货/更正单据处理。当前 `stock.quant` 是当前库存快照，不能直接把它当成历史余额；现有库存 Mapping 也说明期间流量须看 move/move line、日期和完成状态。[现有 Stock Mapping](../../wd_agent/mappings/stock.md#L16-L21)

1. **确认业务契约。** 明确 API Code（例如 `inventory.historical_stock`）、可查范围、历史日期口径、单位、分页/聚合、不可接受的筛选条件及返回上限。不要接受模型拼接任意 domain、模型名、字段名或 SQL。
2. **新建业务 provider addon。** 在业务模块中依赖 `wd_agent` 和实际库存模块；将注册定义及 handler 放入该 addon 的 Python package，在 `models/__init__.py` 导入。无需修改 `wd_agent` 源码。Provider 的 `provider_module` 必须等于 addon 技术名。
3. **选择执行绑定。** 对固定 Odoo 模型操作，可使用 `model_method` 并绑定 `_agent_api_historical_stock` 私有适配器；复杂查询可使用 `orm_service` 并注册固定 handler。实现内部仅使用明确的 Odoo ORM 路径，按当前用户权限执行；每个由模型提供的 ID 均须重新读取并校验所属公司/业务范围。若确实必须使用 `sudo()`，handler 必须先完成调用人、数据域和目标记录授权检查，并配套负向测试。
4. **注册固定描述符。** 用 `register_business_api()` 声明 Code、名称、用途、provider、参数 Schema、effects、事务声明和 `security_contract_version`。参数 Schema 目前只支持平面标量属性（可选 enum）；日期格式、ID 存在性、公司归属和数量区间需要 handler 额外校验。由于没有输出 Schema，应在 handler 中固定并测试返回结构，限制结果大小。
5. **安排卸载清理。** Provider manifest 配置自己的 `uninstall_hook` 并调用 `env["wd.agent.api.access"]._deactivate_provider_apis("<provider_module>")`，以禁用旧 Access 行、清除授权组与契约批准。
6. **安装/升级 Provider 并加载代码。** 使用项目正常 Odoo addon 安装、升级流程，使 provider 可加载且模块处于可用状态。不要期待 `wd_agent` 自动建立 API Access 行。
7. **管理员授权。** 系统管理员在 **Business API Access Rights** 创建该 `api_code` 行，启用并选一个或多个授权 Odoo 组，审查固定执行代码及安全契约后点击批准。Provider 版本变更若要强制重新批准，必须明确提升 `security_contract_version`；当前没有自动源码哈希检测。
8. **配置调用人其他权限。** 普通用户还需 `agent.use`。必须按实现校验并保留 Odoo ACL、Record Rules、字段权限和公司边界。若用户还要通过通用 `search_records` 直接查询模型，则另外需要适用的 Agent Object Access 与原生权限；Business API 不会替代那条路径。
9. **建立知识引导（可选）。** 新增/更新 Business Skill 说明何时使用该 API、日期及单位口径、允许的参数和结果解释；必要时关联 Business Mapping。该文档只引导模型，不会开放 Function 或授权用户。
10. **定向测试普通用户路径。** 用普通授权组用户覆盖正向/负向授权、disabled、撤权、契约版本变化、参数错误、日期边界、公司/Record Rule 过滤、ACL/字段拒绝、超大结果和 provider 卸载/重装。还要验证模型收到的 Function 输出不含不必要敏感字段。当前仓库测试夹具提供了授权、schema、ACL、Record Rule、卸载与私有 RPC 等测试组织方式；本次未执行这些测试。
11. **明确结果交付。** 如返回简短统计，API JSON 结果会到模型上下文。若需要 Odoo List View、Dataset 或 Excel，目前没有 Business API 返回值到 Workspace 的通用桥接；需要另行设计/实现并专项审查，或者采用已有 Local Data Workspace Function 路径。不得把返回 JSON 误认为已持久化 Dataset。

## 8. 已实现能力、缺陷与架构风险

### 8.1 源码已确认的能力

- 受信任 addon 的静态 Python 注册；Model Method、ORM Service、固定 HTTP Stub 三种登记类型。
- API Code 与 Function 名称映射、全局重复注册检查、提供 addon 安装状态过滤。
- 管理员独立 Access List/Form；每 API 启用、授权 Odoo 组、安全契约版本批准。
- 暴露及执行两个阶段检查；调用时 fresh 授权检查；参数 required、额外项、类型、enum 校验。
- Odoo savepoint 执行固定 handler；将 Odoo AccessError 转为安全的 API 访问拒绝；返回值需 JSON 可序列化。
- 测试插件覆盖 model method、ORM service、HTTP stub、ACL、授权组、契约和卸载清理路径。[测试清单](../../wd_agent_api_test/tests/test_business_api_access.py#L250-L299)

### 8.2 源码已确认的限制或风险

1. **核心没有生产 Business API 注册实例。** 当前仓库中六个注册定义均属测试插件；真实业务 provider 的数量、安装状态和配置必须在目标实例单独确认。
2. **Access 行编辑可转移授权（高优先级待验证缺陷）。** `write()` 对 `api_code` 仅做新 Code 存在性检查，然后直接保存；没有在 Code 改变时清除 `enabled`、`authorized_group_ids` 或 `approved_security_contract_version`。调用检查只比较批准版本与新描述符版本。若 API Code 可在表单修改、原行 enabled，且新旧契约版本相同，源码路径允许原授权配置随 Code 一并生效。表单中的 API Code 未设只读。[write](../../wd_agent/models/business_api_access.py#L124-L129) [版本匹配](../../wd_agent/models/business_api_access.py#L198-L224) [可编辑表单字段](../../wd_agent/views/business_api_access_views.xml#L31-L42)。建议优先在隔离测试复现并评估：将 API Code 设为不可变；或 Code 改变时禁用、清组、清审批并要求重新授权。
3. **契约批准不是源码指纹。** `security_contract_version` 由开发人员手工维护；代码行为改变但版本不变时，不会自动要求重新审批。API 实现发布规范应要求安全相关行为变化提升版本并重新批准。
4. **重复定义检查漏比较 callable。** 对同 Code 且其他 stable keys 相同的重复注册会返回旧 descriptor；handler/external scope callable 不在比较键中。服务重载后的普通冷启动从新源码重新建注册表，但测试重载或同进程重新导入时处理器变更可能未生效。[比较键](../../wd_agent/models/business_api_registry.py#L117-L128)
5. **无输出 Schema 和体积限制。** 任意 JSON 可序列化字典/列表都可作为结果；随后结果原样返回模型。过量数据会消耗模型上下文并扩大敏感数据暴露面。
6. **effects 与 transaction_boundary 不强制行为。** Registry 仅验证事务字段取两个受支持字符串并存入 descriptor；`effects` 和 `transaction_boundary` 不进入 Access UI，也没有被 dispatcher 用于决定权限或事务策略。dispatcher 始终用 savepoint；外部副作用不会因此自动回滚。[字段使用点](../../wd_agent/models/business_api_registry.py#L70-L115) [dispatcher savepoint](../../wd_agent/models/business_api_access.py#L373-L403)
7. **不支持复杂输入 Schema。** 日期、数组、多层对象、条件结构和标准 format 校验不在当前验证器内；需用字符串/整数等基础输入并在 handler 校验业务语义。
8. **provider 生命周期清理由 addon 负责。** 核心没有通用 API 删除/同步钩子；第三方 provider 未实现卸载 hook 时，授权配置行不会自动清理。未安装 provider 的定义会从可用注册集合过滤，但数据库遗留配置可能仍在。
9. **Agent Object Access 不自动适用于 API。** 已由测试验证。若业务产品期望 API 与通用 Odoo 查询使用相同 Agent Object Access 策略，当前源码没有实现此统一门禁。
10. **Function 列表没有 Skill/topic 过滤。** `_tool_definitions()` 附加所有当前授权 API，而非按当前 Business Skill 做 API 路由；增加 API 数量会增加发给模型的工具定义数量。

## 9. 后续优化建议（仅建议，未实施）

1. 修正并添加回归测试：`api_code` 不可变，或修改时原子清除原授权及批准；覆盖不同 API Code 但相同契约版本的转移场景。
2. 把安全契约批准绑定到稳定代码/Schema 指纹，至少要求版本变更有可审查的强制流程；避免“忘记 bump version”保持旧批准。
3. 拒绝重复注册时同步比较 `handler` 和 `external_scope_check` 身份，或删除热重载场景不可靠的同定义宽容行为。
4. 给 handler 增加明确的输出契约/大小上限；敏感结果可由服务端持久化为受控数据引用，再经单独的 Workspace Function 读取，而非默认全量回送模型。
5. 发布业务 provider 开发规范：调用人范围、`sudo()` 审查、公司规则、ORM ACL/Record Rules、参数校验、事务副作用、版本提升、卸载 hook 与权限负向测试。
6. 在目标环境加入只读 Registry/Access 一致性诊断：扫描已安装 providers、静态 API、Access 行、过期 Code 和缺少 uninstall hook 的 addon；不把 Python 执行定义开放为数据库可编辑。

这些建议需要后续评审和独立授权；本次调查没有实施修改。

## 10. 关键源码索引

| 源码位置 | 本报告使用内容 |
|---|---|
| [`business_api_registry.py`](../../wd_agent/models/business_api_registry.py) | 进程注册表、类型/Schema 校验、重复注册语义、Function 命名 |
| [`business_api_access.py`](../../wd_agent/models/business_api_access.py) | Access 数据模型、提供模块过滤、授权/组并集、契约批准、参数校验、dispatcher、savepoint、返回日志摘要 |
| [`agent_access.py`](../../wd_agent/models/agent_access.py) | Agent Capability 与 fresh 授权新游标 |
| [`agent_runtime.py`](../../wd_agent/models/agent_runtime.py) | Function 暴露、分发、Responses Function Output、Knowledge 注入、Local Data Workspace |
| [`business_api_access_views.xml`](../../wd_agent/views/business_api_access_views.xml) | 管理 List/Form/Menu |
| [`ir.model.access.csv`](../../wd_agent/security/ir.model.access.csv) | Access 模型管理员 ACL |
| [`wd_agent_api_test/models/api_definitions.py`](../../wd_agent_api_test/models/api_definitions.py) | 仓库内六个隔离 API 注册示例 |
| [`wd_agent_api_test/models/res_partner.py`](../../wd_agent_api_test/models/res_partner.py) | partner.lookup_address 实现 |
| [`wd_agent_api_test/tests/test_business_api_access.py`](../../wd_agent_api_test/tests/test_business_api_access.py) | 授权、ACL/Record Rule、Object Access 独立性、RPC、卸载等测试用例 |
| [`wd_agent_api_test/__manifest__.py`](../../wd_agent_api_test/__manifest__.py) | 测试 provider 依赖及卸载 hook 声明 |
| [`wd_agent/hooks.py`](../../wd_agent/hooks.py) | 核心 post-init 实际只迁移静态知识目录 |
| [`knowledge_catalog.py`](../../wd_agent/models/knowledge_catalog.py) | Skill/Mapping 知识数据模型及关联 |
| [`stock.md`](../../wd_agent/mappings/stock.md) | 当前库存快照与期间流量的 Mapping 口径 |

## 11. 调查限制

本报告验证了当前 checkout 中的实际源文件、addon manifest、ACL/XML 和测试代码；没有检查任何目标数据库中 `ir.module.module`、`wd.agent.api.access` 的实际记录，没有检查服务进程已加载的 Python 注册状态，也没有发起 Agent 请求或真实 LLM 调用。因此“当前环境已注册/已启用/用户可访问”的结论需要在指定 Odoo 测试实例通过 ORM 做只读核实。
