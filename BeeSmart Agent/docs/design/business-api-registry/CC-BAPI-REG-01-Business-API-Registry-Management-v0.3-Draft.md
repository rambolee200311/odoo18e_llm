# CC-BAPI-REG-01 — Business API 注册与授权机制重新设计 v0.3 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft；已由 [v0.4 Frozen](CC-BAPI-REG-01-Business-API-Registry-Management-v0.4-Frozen.md) 取代 |
| 日期 | 2026-12-18 |
| 前版契约 | [v0.2 Frozen](CC-BAPI-REG-01-Business-API-Registry-Management-v0.2-Frozen.md) |
| 前版实施记录 | [v0.2 实施与验收报告](../../implementation/CC-BAPI-REG-01/Implementation-and-Acceptance-Report-v0.2.md) |
| 验证环境 | 既有 Docker Odoo、8070、`odoo18e_llm`；本阶段不改数据库或服务 |
| 当前阶段 | 源码调查、操作推演、数据迁移和定向测试方案；尚未实施 v0.3 |

> v0.3 依据最新产品要求修订，暂停 v0.2 结项。Business API 的开关只表达 Agent 是否可调用该 API；取消逐 API 用户组授权及独立安全契约审批。

## 1. 管理员完整操作场景推演

设计评审先按管理员实际操作走通下列流程：

1. 开发人员在已安装 addon 中实现一个明确声明可供 Agent 调用的 Odoo Model 私有适配方法，沿用 `_agent_api_*` 命名约定。方法仍使用正常 Odoo ORM、ACL、Record Rules 和业务数据范围检查。
2. Administrator 登录 Odoo，在唯一的 **Business API Registry** 菜单中新建 API，填写创建后不可修改的 API Code，并从服务端提供的可注册项选择 Model、Method；先保存为默认禁用的草稿记录。
3. 管理员手工维护定义，或点击 **Analyze API with AI**。分析读取选定方法的源码信息，不运行方法。生成的名称、描述、入参/出参 Schema、参数含义和调用说明以草稿建议呈现，并指出不能从源码确定的信息。
4. 管理员审核、修改 AI 建议并保存到 Registry 草稿。记录仍是禁用状态，不向 Agent 暴露。
5. 管理员点击 **Enable**。服务端先校验 API 定义完整、Schema 有效、Method 仍符合白名单并且执行契约未变化；通过后将该 API 开放给 BeeSmart Agent。启用是唯一的逐 API Agent 授权动作。
6. 不重启服务，管理员之后发起的新 Agent 请求从数据库读取当前启用的 Registry 定义并获得该 Function。实际调用仍经过现有统一 Dispatcher 和调用时实时授权检查，再以当前 Odoo 用户执行适配方法。
7. 管理员点击 **Disable**。后续请求不再暴露该 Function；即使以先前看到的 Function 名称直接请求，Dispatcher 也在进入 Handler 前拒绝。该开关不打断已进入 Handler 的在途调用。

人工验收使用测试 addon 的无破坏性适配方法，完整完成新建、AI 分析、审核保存、启用、调用和禁用。不在本 Draft 阶段调用真实 LLM 或修改服务。

## 2. 源码调查结果

- 当前 [`register_business_api()`](../../../wd_agent/models/business_api_registry.py) 把完整 API 定义放在进程内 Python `_REGISTRY`。当前 [`wd.agent.api.registry`](../../../wd_agent/models/business_api_registry_model.py) 是只读快照；管理员不能在页面新建 API。
- 当前 [`wd.agent.api.access`](../../../wd_agent/models/business_api_access.py) 独立保存 API `enabled`、Odoo 授权组和契约批准版本。实际 Function 暴露还取决于当前 Agent 用户的 group membership、获批版本匹配及 `agent.use`。
- Runtime 在 [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py) 通过 `_enabled_descriptors_fresh()` 提供函数描述；调用统一进入 `wd.agent.api.access._dispatch_function()`，并执行 fresh API 检查、入参校验、固定 Handler 调用和 JSON 可序列化检查。
- 当前输入 Schema 仅支持扁平 object 属性，标量类型为 string、integer、number、boolean，并支持 enum；拒绝未声明参数。当前没有 Output Schema 字段或返回值结构校验。
- Agent 通用对象访问已在 [`agent_access.py`](../../../wd_agent/models/agent_access.py) 保护 Registry 和 Access；管理模型本身也有管理员 ACL 与服务端方法限制。
- 全仓库源码搜索只找到 `wd_agent` 的注册接口及 `wd_agent_api_test` 的六个测试注册定义，没有在仓库的产品 addon 中发现具体生产 API 定义。六个测试定义覆盖 Model Method、ORM Service、HTTP Stub；其中后两种是测试用例，不应成为人工 Registry 之外的平行生产注册路径。
- `wd_agent` 有版本迁移目录。当前 Odoo 18 的 [模块加载顺序](../../../../odoo/modules/loading.py#L180-L233)显示 `pre-migrate` 在 addon Python 加载前运行，`post-migrate` 在新模块模型/data 加载后运行；Odoo [ir.model.unlink()](../../../../odoo/addons/base/models/ir_model.py#L347-L365) 是 ORM 模型移除路径并由 Odoo 管理模型表及字段清理。迁移方案必须利用 Odoo 原生模型升级/ORM，不由本任务直接执行 SQL。
- 当前 [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py) 使用已配置 OpenAI Responses Client，但没有单独的 API 源码分析器。本阶段不发起真实 LLM 请求。

## 3. 目标架构建议

### 3.1 一个 Registry 定义源、一个 Dispatcher

持久化 `wd.agent.api.registry` 是 API 元数据、Input/Output Schema、Model/Method 绑定和 `enabled` 状态的唯一管理来源。Python addon 负责提供 `_agent_api_*` 业务方法，不再逐 API 提供完整 `register_business_api()` Schema、描述、授权和运行时定义。

Python Odoo Registry 仍是执行方法的可信实现来源，用于解析并校验 Registry 指定的绑定；它不再是另一份 API 元数据注册清单。API Code 确定性生成现有 `business_api__...` Function 名。Runtime 的函数暴露、名称解析和调用统一从数据库 Registry 记录取得定义，现有 `_dispatch_function()` 继续承担唯一执行入口。

管理员通过保存/启用表单产生的数据库更改，在 Odoo ORM 事务提交后供新请求读取，无需服务重启。Function 描述或此前暴露的 Function 不能作为授权缓存；每次实际 dispatch 都重新读启用状态并验证当前绑定。

### 3.2 可注册方法约束

- Model 来自系统 `ir.model` 可用模型；Method 由服务端根据真实 Odoo Model 方法生成候选，而非接受前端任意方法字符串。
- 当前 `_agent_api_*` 私有命名约定作为开发者“明确提供 Agent 适配方法”的声明。服务端同时验证方法可调用、绑定的 addon 已安装、方法名符合约定且方法源码属于该受信任 Odoo addon。仅有 `_agent_api_` 前缀但方法不存在/来源无法确认的定义不得启用。
- 直接调用只使用 Registry 保存的精确 model/method 组合；Agent 输入、LLM 输出及表单字段都不能提供可执行 Python、任意方法路径、动态 import 或 URL。
- 启用与每次调用均检查绑定有效性。Provider 卸载、方法移除或执行指纹变化后立即失效、禁用；恢复代码或重新安装不恢复启用状态。

### 3.3 Registry 模型和唯一开关

保留唯一 Business API Registry 管理模型、菜单、List/Form。Registry 仅向 `base.group_system` 开放管理。v0.3 Draft 不增加删除流程；用 Disable 和 adapter 状态保留记录，避免 API Code 身份及历史被删除后复用。建议字段：

| 字段 | 行为 |
|---|---|
| API Code | 创建时必填且唯一；创建后不可改；仍按现有函数名规范派生 Function 名 |
| API Name、Description | 管理员维护；作为模型可见的 API 描述 |
| Model、Method | 管理员选择；服务端核验的可注册方法绑定 |
| Input Parameters Schema | 调用参数定义；启用时及实际调用时验证 |
| Output Parameters Schema | 业务方法返回定义；Dispatcher 调用后验证结果结构 |
| Usage Instructions | 管理员与 Agent 可读的使用说明 |
| Enabled | 唯一 Agent API 开关；默认 False；仅系统管理员可操作 |
| Adapter Status / Fingerprint | 系统计算方法有效性和执行指纹，不接受管理员或 Agent 伪造 |

草稿可以保存为 disabled。启用前必须验证必填字段、Schema 和 binding。Agent 的有效调用仍要求现有 `agent.use` Capability；启用 API 不提升 Odoo 用户权限，Handler 保留调用者身份、Odoo ACL、Record Rules 和业务代码的数据范围检查。这里的 Agent-wide 表示所有当前可使用 BeeSmart Agent 的调用者都可尝试使用已启用 API，不是给所有 Odoo 用户开放，也不是向 Handler 授予 sudo。

### 3.4 执行契约变化

移除 Access 的独立批准版本字段和审批动作。建议执行指纹纳入：Model、Method、方法源码 AST 指纹、Input/Output Schema、API Name、Description、Usage Instructions，以及会影响 Function 行为/模型选择的其他执行字段。规范值实际变化时在同一 ORM 写事务内自动设 `enabled=False`；无变化的重复写入不影响状态。管理员审查更新后的定义并再次 Enable。

服务启动/模块升级 `_register_hook()` 扫描已保存 Registry：方法失效/provider 不可用/指纹变化均设置 disabled 和不可用状态，不生成或启用 Registry 项。普通 API 表单维护不依赖 `_register_hook()`；hook 只承担代码/provider 生命周期一致性核验。

该状态变化是重新启用要求，不是安全契约审批流程；不保留用户组或 `approved_security_contract_version`。

### 3.5 Input/Output Schema 校验

首版建议复用当前 flat JSON object 子集：scalar 属性为 string、integer、number、boolean，可有 enum、required，且拒绝 additional properties。Input 继续用现有 Dispatcher 参数校验；增加对 Output Schema 的同类校验，非 JSON、结构错误或类型不符作为 API 执行失败处理，不将不符合约定的数据作为成功结果交给模型。首版不增加任意 JSON Schema 执行器，也不支持数组/嵌套 object；AI 遇到无法表达的结构必须标为需要管理员处理，不得虚构简化结果。

## 4. AI 辅助分析方案

1. Analyze 按钮及服务端方法只允许 `base.group_system`。服务器重新解析所选 model/method 并做同一白名单检查，不接受浏览器附带的任意源代码。
2. 服务端只读取目标方法源码、`inspect.signature` 的原始 annotation、Docstring，以及静态 AST 能识别的 return 表达式或 literal object 结构。不能调用该业务方法、`eval`/`exec` 或求值 annotation。源码/动态分支不能确定的输出必须以“待确认”呈现。
3. 管理员明确点击按钮才把所选方法的必要源码片段提交给当前 Agent 已配置 LLM Provider；页面应先说明源码会发送给该 Provider。不得提交业务记录、对话、凭证或整个 addon。手工填写不依赖 Provider。
4. LLM 生成 API Name、Description、Input/Output Schema、参数含义、使用场景及调用说明；输出是未可信草稿。服务器只解析/验证结构，不把 LLM 输出当权限或执行定义。
5. 草稿展示来源依据和需确认项，管理员可编辑后应用/保存。Analyze 本身不创建 Registry 记录、不保存草稿、不启用 API、不修改 Function、不能管理 Registry；如果 Provider 不可用或输出无效则保留原表单并显示错误。
6. 复用现有 Provider 配置/客户端能力，不新增第二套 API Key/模型配置、LLM Function 或 Runtime 权限路径。自动化使用 Mock Provider，不调用真实 LLM。

## 5. Registry 与 Access 合并及迁移方案

### 数据变更

1. 在下一次 Odoo 模块升级中给 Registry 增加 Output Schema、Usage Instructions、唯一 `enabled` 开关、适配器状态及指纹字段；把之前只读定义字段开放为管理员可写，但保留 API Code 不可变。
2. 现存 Registry 记录保留 API Code、Name、Description、Provider、Model/Method、Input Schema 等可用元数据。缺少 Output Schema/Usage Instructions 的记录迁为 disabled draft，要求补齐后再启用。
3. **迁移后的所有 API 一律 disabled。** 不将旧 Access.enabled、组或审批值转换成新 Agent-wide 启用，因为旧组权限不能等价映射为全 Agent 授权；管理员之后逐项审核并明确 Enable。
4. 移除 Registry 上 Access 关联/status 字段和 Access 菜单、Action、视图、ACL、模型及组关系。旧 Access 行和关系不进入新授权决策；Odoo 模块升级使用其 ORM 模型退役/元数据清理机制处理旧模型，不执行直接 SQL。应在升级前后用 Odoo ORM 检查新 Registry 全部 disabled、`wd.agent.api.access` 模型和菜单不可用、API Code/Registry 数量可核对。若实际 Odoo 迁移时序不能通过当前 ORM 生命周期安全清理 Access，必须在实施前提出最小 migration bridge 方案，不用 SQL 补救。
5. 静态 `register_business_api()` 描述不再参与生产 Function 暴露/dispatch。当前仓库内的六项 `wd_agent_api_test` 静态定义应在实施期转换为 test-only `_agent_api_*` fixtures，再由测试 ORM 创建 Registry；不留下静态路径与人工 Registry 两个执行授权源。项目外 addon 尚需在实施升级前扫描实际安装 addon 清单；若存在外部使用方，先转换或提交单独兼容方案，不静默删除其 API。

### `odoo18e_llm` 预期

前版 v0.2 ORM 核对为 7 条 Registry（6 个当前 test API 和 1 个 definition_removed 历史项）及 7 条 Access，启用 0、未批准 0。迁移后 Registry 保留 7 条/相同 API Code，全部 disabled；缺少返回 Schema 的记录不能启用；Access 模型/菜单/授权关系不再进入 Registry。所有数据迁移通过当前数据库上的 Odoo ORM/模块升级验证。

## 6. 定向测试计划

测试仅覆盖因本次模型合并、数据库定义、AI 表单、动态 Function 来源及调用开关变化而受影响的独立路径；复用 CC-SEC-01 和 v0.2 已通过测试，不重跑全矩阵。

### 管理与注册

- 管理员能够在 Registry 手工新建和改写定义，并启停 API；新建默认 disabled。保存后当前进程下一次 Function discovery 可见，无 Odoo restart。普通 API 流程不提供删除入口。
- API Code 唯一且保存后不可变；普通用户经菜单、URL、ORM/RPC 均无读写权。
- Candidate 方法、创建、修改、Enable 和 dispatch 共用相同服务端适配器校验；只接受当前安装 Odoo Model 的 `_agent_api_*`。伪造普通公开/私有方法、缺失方法、未安装 provider 和客户端直接提交别人的源码均拒绝。
- Input/Output Schema 成功、类型错误、required 缺失、额外字段、enum 错误与 handler 次数/副作用断言。

### Agent 授权及撤销

- 已启用+有效 binding+`agent.use` API 被 Function discovery 提供；API disabled 后 discovery 立即隐藏。
- 即使之前已暴露 Function，禁用后直接伪造调用在 Handler 前被 Dispatcher fresh check 拒绝；对当前已进入 Handler 的调用不做取消假设。
- 缺失或撤销 `agent.use` 仍被拒；API Enable 不绕过当前用户 ACL、Record Rules、公司/业务范围，也不授予 sudo。
- 管理员用户及错误 Agent Object Access 都不能经 generic ORM、Function、Business API/Handler 或其他 Agent 执行路径管理 Registry/AI Analyze。
- 执行契约变化自动禁用；不改变执行字段则不误禁用；源码 AST fingerprint 改变、provider 卸载、method 消失导致 API disabled/unavailable；重装/方法恢复不能自行再启用。

### AI 和迁移

- Mock Provider 测试输出生成、手动修改、未知/动态返回待确认、非法响应、Provider 错误；断言业务方法未被调用，Analyze 未持久化/Enable/管理 API。
- 普通用户/Agent 用户即使管理员身份或 Object Access 错误授予也不能调用 Analyze。
- 现有 Registry/Access 各状态经 Odoo ORM 模块升级迁移；新 API 全部 disabled，原用户组/批准不生成新权限，旧 Access model/menu/action/ACL/relations 退役。升级失败回滚行为遵从 Odoo 模块升级事务；不直接 SQL。
- 同一 Registry 新请求及两个独立 cursor 检查升级/重启前后注册不重复、禁用状态不复活；Odoo 既有双 Worker 启动流程检查 Registry 可见和 8070 HTTP 健康，不做独立 master 并发压测。

### 最终人工验收

管理员在现有 8070、`odoo18e_llm` 使用可安全读取的 test addon adapter，从 Web Form 手工完成 API 新建、AI 分析、审核保存、启用、Agent 调用成功和禁用后拒绝。全过程中 API 管理不修改源码、不重启 Odoo；人工确认通过后才关闭 CC。自动化用 mock，不代替这次人工验收。

## 7. 设计确认点及状态

本稿按最新产品说明采用以下实现解释，设计确认前不实施：

1. `enabled` 为唯一逐 API Agent 授权开关；它开放给当前具有既有 `agent.use` Capability 的 Agent 调用者，不产生逐 API 用户组或审批。
2. v0.3 首版 Schema 采用当前支持的 flat scalar object 子集，增加 Output Schema 的返回值校验。
3. AI 仅在管理员主动点击并看到源码出站提示后使用现有 Provider；草稿要经管理员保存，自动化不调用真实 LLM。
4. Registry/Access 合并的 ORM 迁移将所有旧定义禁用，旧组与审批授权不继承；Access 管理对象退役。
5. 执行契约及方法实现指纹变化自动禁用；管理员重新审核后手工启用。

**未完成项：** v0.3 设计确认、数据迁移实施、定向测试、人工完整流程验收。当前 CC 保持打开，v0.2 报告只记录前版事实，不作为 v0.3 完成或结项证明。
