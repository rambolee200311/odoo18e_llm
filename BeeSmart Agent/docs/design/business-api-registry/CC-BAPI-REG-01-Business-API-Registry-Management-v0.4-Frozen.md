# CC-BAPI-REG-01 — Business API 注册与授权机制重新设计 v0.4 Frozen 修订稿

| 属性 | 内容 |
|---|---|
| 状态 | v0.4 Frozen；实施和定向自动化验收完成，待人工验收 |
| 日期 | 2026-12-18 |
| 上版设计 | [v0.3 Draft](CC-BAPI-REG-01-Business-API-Registry-Management-v0.3-Draft.md) |
| 前版实现事实 | [v0.2 实施与验收报告](../../implementation/CC-BAPI-REG-01/Implementation-and-Acceptance-Report-v0.2.md) |
| 验证环境 | 既有 Docker Odoo、8070、`odoo18e_llm`；不新建环境、不直接操作 SQL |
| 当前阶段 | 产品完整性补充已实施；等待管理员完成自然语言自主选择及 Business Skill 引导两类人工场景 |

> 用户已通过 v0.3 总体设计，并批准 v0.4 的 Output Schema、执行契约、源码分析与 Business Skill 边界。最终补充要求明确：Agent 管理 API 的服务器端隔离必须在 Administrator 身份和错误 Object Access 下仍成立；人工验收必须覆盖无 Skill/API Code 提示的自主发现调用及 Markdown Skill 引导调用。本稿为 Frozen 契约，实施完成后仍须人工验收；此前 v0.2 实施不代表 v0.4 完成，CC 保持打开。

## 1. 管理员完整操作场景

设计与最终验收必须先以管理员实际操作流程推演，再检查架构与安全：

1. 开发人员在已安装 addon 中实现一个明确声明可供 Agent 使用的 Odoo Model 私有适配方法，沿用 `_agent_api_*` 命名约定。方法使用正常 Odoo ORM、ACL、Record Rules 和业务数据范围检查。
2. Administrator 登录 Odoo，在唯一的 **Business API Registry** 菜单中创建 API，填写创建后不可修改的 API Code，从服务端给出的可注册方法候选中选择 Model/Method，并保存为默认禁用的草稿。
3. 管理员可完全手工填写定义，也可点击 **Analyze API with AI**。AI 按需读取所选方法及必要的关联业务调用链源码资料，不运行方法。生成的 API Name、Description、Input/Output Schema、参数含义、使用场景和调用说明作为可编辑建议展示；无法确定的内容标为待管理员确认。
4. 管理员审核、修改并保存定义。新 API 仍然禁用，不向 Agent 暴露。
5. 管理员点击 **Enable**。服务端验证定义字段、JSON Schema 和可注册方法绑定有效后，启用即授权 BeeSmart Agent 调用此 API。不存在逐 API 用户组或独立审批步骤。
6. 无需重启 Odoo，提交后的 Registry 定义供下一次新 Agent 请求读取。函数暴露只表示可用候选；实际调用仍进入现有统一 Dispatcher，由它实时重读 Registry 状态、重新验证绑定和参数，再以当前 Odoo 用户身份运行适配方法。
7. 管理员点击 **Disable** 即撤销 Agent 的后续调用权限。后续请求不暴露 Function；对之前暴露的 Function 名称进行直接调用也必须在进入 Handler 前被 Dispatcher 拒绝。已进入 Handler 的在途调用不由禁用操作中断。

结项必须由 Administrator 在现有 8070、`odoo18e_llm` 上使用可安全读取的测试适配方法，人工完成新建、AI 分析、审核保存、启用、Agent 成功调用、禁用及后续调用失败全过程。API 管理流程不改源码、不重启 Odoo。自动化 mock 不代替人工验收；人工确认前不得关闭 CC。

## 2. v0.4 实施前源码基线（历史）

本节记录 v0.4 开始实施前的实际代码状态，用于说明契约形成依据；不代表当前已完成的 v0.4 实现状态。最终实现状态见[实施与产品完整性验收报告](../../implementation/CC-BAPI-REG-01/Implementation-and-Acceptance-Report-v0.4.md)。

- 当前 [`register_business_api()`](../../../wd_agent/models/business_api_registry.py) 把完整 API 定义放在进程内 Python `_REGISTRY`。当前 [`wd.agent.api.registry`](../../../wd_agent/models/business_api_registry_model.py) 是只读快照。
- 当前 [`wd.agent.api.access`](../../../wd_agent/models/business_api_access.py) 分别存 `enabled`、Odoo 授权组和契约批准版本；目前 API 可用性还取决于用户组匹配。
- Runtime 在 [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py) 通过 `_enabled_descriptors_fresh()` 暴露 Function，调用统一进入 `wd.agent.api.access._dispatch_function()`，执行 fresh 检查、参数校验、固定 Handler 调用及返回 JSON 检查。
- 实施前输入 Schema 校验器仅支持扁平 scalar object，不支持数组/嵌套 object；当时没有 Output Schema 字段或返回结构验证。
- Agent 通用对象访问在 [`agent_access.py`](../../../wd_agent/models/agent_access.py) 已保护 Registry 与 Access；管理模型也有管理员 ACL 和服务端权限检查。
- 仓库内 `register_business_api()` 调用仅包括 `wd_agent` 注册入口和 `wd_agent_api_test` 的六个测试定义；未搜索到产品业务 addon 的具体静态 API 定义。升级实施前仍须核对当前 Odoo 安装的额外 addon。
- 实施前现有离线 Docker Profile 的 [Python freeze](../../implementation/product-release/evidence/BeeSmart-Agent-v1.0-local-docker-python-freeze.txt) 有 `jsonschema==4.26.0`，但当时 [`wd_agent` manifest](../../../wd_agent/__manifest__.py) 与 [离线直接依赖文件](../../../deployment/requirements-python312.txt) 未将其声明为直接依赖；该要求已按 v0.4 实施。
- 当前 Odoo 18 的 [模块加载顺序](../../../../odoo/modules/loading.py#L180-L233)表明 `pre-migrate` 在 addon Python 加载前、`post-migrate` 在新模型/data 加载后执行。Odoo 的 [`ir.model.unlink()`](../../../../odoo/addons/base/models/ir_model.py#L347-L365) 是 ORM 模型移除路径。旧 Access 模型退役须用 Odoo 支持的 ORM/模块生命周期，不执行直接 SQL。
- 当前 Agent Runtime 通过 OpenAI Responses Client 工作；无独立 API 分析器。实现时复用当前 Provider 配置，自动测试用 Mock Provider；当前未调用真实 LLM。

## 3. 目标数据模型和定义来源

### 3.1 Registry 是唯一 API 定义和管理来源

将持久化 `wd.agent.api.registry` 作为唯一 API 定义来源，包含 API Code、API Name、Description、Model、Method、Input Schema、Output Schema、Usage Instructions、Enabled 及系统计算的 binding 状态。管理员可新建和修改定义，API Code 创建后不可修改；禁用和 adapter 状态用于保留记录及历史，不提供 API Code 删除/复用入口。

Python addon 只提供业务 Model 方法和 `_agent_api_*` 可注册声明，不再逐 API 提供完整 `register_business_api()` 定义、Schema、授权和运行时描述。静态 `_REGISTRY` 不再成为生产 API 的第二份定义或授权清单。Runtime Function discovery 和 dispatcher 都从数据库 Registry 解析唯一 API 定义。

一个已安装 provider 的可调用 Odoo Method，必须由服务端校验符合 `_agent_api_*` 约定并属于可信 addon。管理员选出的 Method 作为 Registry 精确绑定；LLM 参数和客户端字段不能提供新的可执行方法、Python 代码、module import、URL 或凭证。

### 3.2 唯一 API 级授权状态

- `wd.agent.api.registry.enabled` 是唯一 API 级 Agent 授权状态，新 API 默认 `False`。Enable 即授权 Agent 调用；Disable 即撤回后续 Agent 调用许可。
- 不保留独立 Business API Access Rights 模型、菜单、授权用户组、逐 API 批准/审批字段或审批流程。
- Agent 调用仍要求用户通过现有 `agent.use` Capability，并由业务 Handler 以当前调用用户执行，继续受 Odoo ACL、Record Rules、公司范围和 Handler 数据范围限制。API Enable 不向调用用户授予 Odoo 权限或 sudo。
- Enable 后的 API 向具备 `agent.use` 的 Agent 调用者开放，不按逐 API Odoo 用户组筛选。它不开放给未获准使用 Agent 的普通 Odoo 用户。
- Registry 管理及 AI Analyze 只允许 `base.group_system`，并由服务端方法强制检查。Registry 继续列在 Agent protected models；错误 Object Access 不能打开通用 ORM Agent 管理通道。Business API Handler 执行期间的 Registry 修改防护继续保留。

### 3.3 Agent API 管理权限隔离

- LLM/Agent 只能读取 Registry 中当前有效且 `enabled=True` 的 API 定义并调用这些 API。已禁用或无效定义不得作为可调用 Function 暴露。
- 任何 Agent 执行路径均不得创建、修改、复制、删除、启用或禁用 API Registry 记录，也不得调用 Registry 管理方法或 AI Analyze 管理功能。
- 该边界对 Agent 当前 Odoo 用户为 Administrator、错误授予 Agent Object Access，以及经通用 ORM Function、Business API Handler 或其他 Agent 执行路径均有效；不能依赖 Prompt、Skill、隐藏菜单或前端 readonly。
- 服务端必须复用并补强现有 protected models 和 Handler 管理模型保护机制。针对非法操作验证 Registry 记录及 `enabled` 状态在操作前后完全一致。
- 管理员通过 Odoo 管理界面仍可按 v0.4 流程注册、审核和启停 API；Agent 用同一 Administrator 身份调用业务 API 时仍只满足现有 `agent.use`、API Enabled、Odoo ACL/Record Rules 和业务数据范围，不继承管理权限。

### 3.4 导入导出、命名和调用追踪

- Registry 定义复用 Odoo 原生 Import/Export。导入新 API 时由服务端重新计算 Function Name 和 Provider 状态，并强制 `enabled=False`；导出文件中的启用值不得为新导入 API 恢复授权。现有 API Code 不可通过导入修改。
- API Code 与派生 Function Name 均唯一。服务端检查 Code 规范、名称转换碰撞、Function Name 平台格式/长度及 Provider addon 命名/安装有效性；唯一性不依赖前端提示。
- 复用现有 Run/Function Call 日志追踪 API Code、调用用户、Function Name、参数摘要、结果摘要、异常类别及耗时，不新增独立 API Log 模型。参数和结果遵循现有脱敏日志策略，不要求记录敏感业务值。
- 同一可信 Model/Method 可以注册多个不同 API Code；每个 Registry 定义拥有自己的 Description、Schema、Usage Instructions、派生 Function Name 和 Enabled 状态，授权仍按各 API 独立执行。
- 已有 API 支持重复 AI 分析用于源码升级维护。每次重新分析读取当前已部署的实际方法源码及必要关联调用链，并生成 Definition 草稿。分析阶段不写入 Registry、不覆盖原定义、不改变 Enabled；管理员显式应用草稿后仍遵守 Model/Method/Input/Output 执行契约变化自动禁用规则。
- 不引入自动 API 版本管理、源码指纹、独立审批、API 统计或新的 Test API 管理界面。

## 4. 执行、Schema 和契约变化

### 4.1 保留统一 Dispatcher

继续复用当前唯一 `_dispatch_function()` 入口及 `_run_fresh_authorization_check()` 授权刷新机制，不增加独立拦截框架。Runtime Function 暴露时查询 Registry 有效 Enabled 记录；每次 dispatch 再查当前 Registry `enabled` 状态并验证执行绑定及参数契约。若 Function 已暴露后管理员禁用，直接调用必须在 Handler 前被拒绝。

有且仅有同时满足下列条件的 API 可暴露/执行：Registry 记录存在、`enabled=True`、provider 当前可用、model/method 绑定真实且符合 `_agent_api_*` 约定、Schema 有效。Provider 卸载、绑定无效、方法移除或参数契约无效时拒绝调用并禁用/标记 API。重新安装 provider 或恢复方法不自动 Enable。

### 4.2 Input 与 Output JSON Schema

Input 顶层必须是 JSON object，以满足 Agent Function 参数协议；其属性可使用嵌套 JSON Schema。Output Schema 支持常见 JSON 值形态：`object`、`array`、`string`、`number`/`integer`、`boolean`、`null`，支持嵌套 properties/items、required、enum/const、additionalProperties 和常用数量/长度/数值约束，足以表达 ERP 多行明细返回。AI 与管理员填写同一种 Schema 格式。

使用成熟 validator：`jsonschema` Python 包的 Draft 2020-12 validator。当前冻结的开发 Profile 有 `jsonschema==4.26.0`；实现应在 `wd_agent` 直接依赖和离线 requirements/lock/wheel 清单中显式加入并锁定经现有 Docker/离线兼容验证的版本，不能只依赖 Odoo 或其他 addon 的间接安装。保存/启用时调用 `Draft202012Validator.check_schema()`；每次 dispatch 对入参校验；Handler 返回 JSON 值后对 Output Schema 校验。拒绝网络或文件系统远程 `$ref`；仅允许不进行外部读取的 schema 引用。错误信息限制为可操作校验路径，不向 Agent 泄漏源码、服务器路径或敏感值。

API Handler 的返回值先验证 JSON 可表示性，再验证 Output Schema。不符合时使用现有 Dispatcher 异常和 savepoint 行为处理，不将不符合约定的数据作为成功结果返回。Schema 校验不执行方法、代码或额外查询；业务语义、记录范围和跨字段规则仍由 Handler 自己校验。

### 4.3 执行契约与描述字段分离

下列 **执行契约字段** 的规范化实际值变化时，Registry `write()` 在同一 ORM 事务内自动把 `enabled=False`：

- Model
- Method
- Input Parameters Schema
- Output Parameters Schema

创建后 API Code 不可变。非契约描述字段 `API Name`、`Description` 和 `Usage Instructions` 修改不触发自动禁用，不产生独立审批；保存后新 Agent 请求读取更新后的描述。重复写入与原值一致不触发禁用。

首版不计算源码 AST/bytecode fingerprint，不增加执行源码哈希或变相契约审批。系统在 save/enable/每次 dispatch 检查：provider 已安装可用、模型存在、method 存在且可调用、方法符合 `_agent_api_*` 约定，以及 Input/Output Schema 当前有效。实现阶段不得加上代码内容 fingerprint、人工批准字段或另一层独立授权。

**明确边界：** 如果某个 `_agent_api_*` 方法的函数体修改但其 Model、Method 及 Registry Schema 均不变，首版不自动识别函数体语义改变、不自动禁用；该代码变更须经 addon 自身开发测试和正常发布管理。Provider 不可用、方法缺失/改名/不再符合约定仍可被检测并阻止调用。

## 5. AI 辅助分析

1. Analyze API 按钮和服务端方法仅允许系统管理员。服务器重新读取所选 Method 并校验绑定；不信任客户端上传源码。
2. 按需、只读地读取目标方法源码、函数签名、原始类型注解、Docstring 和源码注释，并静态追踪必要的关联业务方法及调用链。分析资料还可包括调用到的业务计算、参数校验、异常处理、返回值组织逻辑，以及相关 Odoo Model/字段定义。只发送与选定 API 相关的最小源码片段和字段定义；不提交整个 addon。
3. 源码获取不得执行目标业务方法或其他业务方法，不读取业务记录或敏感配置；不得使用 `eval`、`exec`、注解求值或动态源码执行。静态分析无法覆盖的动态调用、外部行为、条件分支和含义必须标记为“管理员待确认”。界面在发送前提示将发送哪些选中方法/字段的源码资料。
4. LLM 生成 API Name、Description、Input Schema、Output Schema 和 Usage Instructions。Description 应说明业务用途与适用场景，帮助 Agent 在任务中正确选择 API。Schema 应说明入参/出参结构、类型、必填项及可从源码确认的业务含义。Usage Instructions 使用 Markdown，类似轻量业务操作说明，覆盖业务用途、适用场景、数据来源及关联模型、计算和校验规则、调用条件及参数约束、示例、返回含义、异常与使用限制。无源码证据的知识必须明确标为“管理员待确认”，不得编造。
5. 生成内容是未可信、可编辑的草稿。管理员可手工维护，不强制使用 AI；草稿经 Draft 2020-12 Schema meta-validation 后仍由管理员审核、修改和保存。
6. Description 和 Usage Instructions 持久保存在唯一 Registry。Runtime 向 LLM 暴露已启用 API 时，必须在相应 Function 描述/调用上下文中提供 Description、Usage Instructions、Input Schema 和 Output Schema 的可用契约信息；不能只保存在管理界面。输入 Schema 同时作为 Function 参数定义。不得为此新增 API Skill 模型或要求每个 API 建立 Business Skill 关联。
7. Analyze 不新建 Registry、不自动写入定义、不启用/禁用 API、不更改授权，也不调用业务方法。分析失败时保留原始 Registry 值。AI 仅辅助分析并生成草稿；管理员负责最终注册、审核及启停。启用即授权 Agent 调用，禁用即收回调用权限。
8. 复用现有 LLM Provider 配置，不新增 LLM Function 或第二套凭证管理；自动测试 mock，不调用真实 LLM。

### 5.1 Business Skill 对 API 的引用边界

- Business Skill 可以在 Markdown 中引用 API Code 并指导 Agent 使用，无需 Registry 与 Skill 之间的数据模型关联。
- Skill 内容只是选择和使用指引，不产生授权。API 是否可调用仅由 Registry `enabled` 状态、`agent.use` Capability、Dispatcher 实时检查及既有 Odoo/业务数据权限决定。
- 已启用且被 Skill 引用的 API 应按现有 Function Discovery 暴露，Agent 可依据 Skill 正确调用。
- 已禁用 API 不得因为 Skill 仍保留其 API Code 而暴露或执行。Agent 应将当前未发现可调用 Function 或 Dispatcher 的明确禁用错误解释为“该 API 当前不可用”，告知用户，不得静默失败、伪造执行结果、绕过权限或反复无效重试。
- 若 Skill 明确允许符合业务规则的替代方案，Agent 可选择其他已启用 API；若 Skill 指定必须使用某 API，且该 API 不可用，Agent 必须说明阻塞，不得擅自换用不符合该 Skill 业务规则的 API。
- API 在一次任务中被禁用后，后续调用仍由同一个 Dispatcher fresh check 拒绝并返回明确错误；已进入 Handler 的在途调用遵循 v0.4 原有边界。
- 优先使用现有 Function Discovery、Dispatcher、错误返回和 Runtime 提示能力。先用定向测试确认是否存在缺陷，只对证实的缺口作最小修复；不得增加硬编码 API 路由、Skill 关联模型或专用降级框架。

## 6. 数据迁移

1. 使用下一次 Odoo 模块升级和 Odoo 支持的 ORM/model lifecycle migration 新增 Registry 字段、管理员 CRUD ACL、JSON Schema 校验和动态 Runtime resolver。
2. 现存 Registry 记录尽可能保留 API Code、名称、描述、provider、Model/Method 和输入 Schema。旧版本缺 Output Schema、Usage Instructions 或 binding 无效的记录迁成 disabled，待管理员补全。
3. **迁移后全部 Registry `enabled=False`。** 不把旧 `Access.enabled`、用户组或已批准版本映射为新 Agent-wide 授权，防止将旧的局部权限扩大。任何记录都须由管理员重新审核并 Enable。
4. 移除 Access One2many/Many2one 关联、Access 模型、Access 菜单/Action/视图/ACL、组关系和独立审批代码。Access 记录不进入新授权决策；依 Odoo ORM 模型退役清理。升级后 ORM 确认 Access 模型/动作/菜单不可用，Registry 数量/API Code 可核对，且所有 API 仍禁用。不得直接执行 SQL。
5. 去除完整 Python API descriptor 对生产 Function 暴露/调用的依赖，使 Registry 成为唯一 API 元数据来源。测试 addon 的静态定义转为只提供可注册的 test `_agent_api_*` 方法，不保留另一套可绕过数据库 Registry 的静态执行路径。实施升级前扫描当前实际安装的外部 addon；若发现 `register_business_api()` 外部生产调用方，先提出适配计划，不静默丢弃或迁移成 enabled。
6. 当前开发库 v0.2 ORM 末次核对为 7 条 Registry（6 个测试 API 和 1 个 removed tombstone）及 7 条 Access，均 disabled。预期迁移后保留相同 Registry API Code，全部 disabled；Access 管理对象/关系退役。实际升级前以 Odoo ORM 复核现状，若不一致仍执行全禁用策略。

## 7. 定向验收计划

仅测试因模型合并、JSON Schema、动态 Registry resolver 和授权状态变化而受影响的路径；复用已有 CC-SEC-01 证据，不重跑完整矩阵。

确认本修订后，先只读检查现有 Function Discovery、Runtime Skill/知识注入、Dispatcher fresh check 和错误返回，逐项标记已满足或有缺口。源码链获取与 Skill API 引用行为也先依据当前调用链验证。只修复经检查证实的缺口；已满足的行为复用现有机制，不新增路由、关联模型或通用框架。完成最小修复后再执行下列定向回归。

### Registry 与契约

- 管理员手工建 API，验证 API Code 唯一且创建后 immutable、新记录默认 disabled；普通用户经 ORM/RPC/UI 无权管理。
- 仅当前存在、provider 可用、符合 `_agent_api_*` 约定的业务 Model Method 可保存/启用；任意 Odoo 方法、伪造模型、缺失方法和失效 provider 被拒绝。

- `model`、`method`、input schema、output schema 的实际值变动自动禁用；等值写入不禁用。API Name、Description、Usage Instructions 变化不禁用，但新请求取得更新后的 Tool 描述。
- provider 不可用、method 缺失/失效和 schema 无效均阻止 exposition 和实际执行；恢复 provider/method 后仍 disabled，须管理员手动 Enable。

### JSON Schema 与 Dispatcher

- 验证 Draft 2020-12 Schema meta-validation；覆盖顶层 object input、嵌套 object、ERP 明细 array/items、string、integer/number、boolean、null、required、enum、additionalProperties 及常见约束。
- 对入参无效值确认 Handler 未被调用且无副作用；对返回值结构错误确认不向模型返回成功结果，并符合既有 savepoint 语义。对内部 `$ref` 通过、远程 `$ref` fail closed。
- Enabled API 在新会话/function discovery 被暴露；已暴露后 Disable，直接伪造 Function 调用仍在 Handler 前被同一 `_dispatch_function()` 拒绝。无第二套拦截路径。
- 仍检查 `agent.use`、当前用户 ACL、Record Rules、业务范围和公司边界；API Enable 不等于 sudo。
- 系统管理员和误配置 Agent Object Access 均不能经通用 ORM、Agent Function、Business API Handler 或其他 Agent 路径创建/修改/启停 Registry，也不能触发 AI 分析。
- 分别以普通用户、Administrator Agent 会话及带错误 Registry Object Access 的 Agent 会话尝试创建、改名/改 Schema、复制、删除、启用、禁用 API 和调用 AI Analyze 管理方法；每种尝试都在服务端拒绝，ORM 核对 Registry 记录集及 `enabled` 值与调用前完全一致。

### AI 源码分析与 Runtime 知识

- 构造入口 adapter 调用一个关联业务 helper 的测试夹具。Mock Provider 收到的最小源码包必须包含入口、必要 helper/业务方法、相关字段定义、计算/校验/异常/返回逻辑及注释；不含无关 addon 文件、业务记录或配置。断言未调用任何业务方法。
- 验证复杂/动态调用无法静态确认时，草稿会标记待确认；AI 生成无效 Schema、Provider 失败或源文件不可用时 Registry 原值不变，API 维持原启停状态。
- 验证 Function discovery/Runtime 给 LLM 提供 Registry 的 Description、Usage Instructions、Input 和 Output 契约；普通 Odoo Business Skill 以 Markdown API Code 引用指导使用，无新增关联记录。

### Business Skill 引用与撤权行为

- Skill 引用的 API 已启用：Function Discovery 暴露正确工具；执行时进入原统一 Dispatcher 并成功返回业务结果。
- Skill 引用的 API 已禁用：工具不暴露、不能执行；构造 Agent 提示/错误路径应向用户明确报告该 API 当前不可用，不得生成成功结果。
- API 在任务进行期间被禁用：对已暴露名称发起下一次调用，由 Dispatcher fresh check 在 Handler 前拒绝，错误可供 Agent 说明阻塞；确认没有 handler 副作用，且没有循环重试。
- Skill 允许替代 API：只将可用且满足测试业务约束的启用 API 提供给调用流程；以 Runtime/Mock Provider 验证允许的替代被采用。
- Skill 要求必须使用特定 API：API 不可用时不得选择与该 Skill 规则冲突的替代；确认 Agent 返回明确阻塞说明，不伪造执行结果。
- 对静态自动化无法证明的 LLM 自主选择行为，纳入现有 8070 人工验收提示与结果记录；不调用真实 LLM 完成自动化测试，不为此新增权限或路由机制。

### AI、迁移和生命周期

- Mock Provider 覆盖源码摘要/签名/注解/Docstring/return 分析、未知项提醒、嵌套 JSON Schema 输出、手工审核修改、非法响应和 Provider 失败；断言方法未执行、LLM 草稿未自行启用或写授权。
- 在现有 `odoo18e_llm` 用 Odoo 原生升级及 ORM 覆盖旧 Access 有效/无效/缺失授权、Registry tombstone、schema 缺失等记录。确认全 disabled、模型/menu/action/ACL/关系退役且 Registry 行保留；不使用 SQL。
- 重复 Registry 查询、模块 upgrade/restart 与现有双 Worker 启动不重复注册、不自动恢复 disabled 状态。Provider 卸载、方法移除、重装以原生模块 lifecycle 验证；不做独立 master 并发压测。
- 只跑定向 API/Registry 测试类，不重复完整 CC-SEC-01 安全矩阵、不调用真实 LLM。

### 导入导出、命名和日志

- 通过 Odoo ORM 测试 Export 字段可往返；以 `import_file=True` 模拟 Odoo 原生 Import，导入新记录即使带 `enabled=True` 也保持禁用；导入派生 Function Name/Provider/Status 不会覆盖服务端计算值；尝试修改现有 API Code 被拒绝。
- 测试重复 API Code 和不同 Code 经点号转下划线后产生的重复 Function Name 均在写入前被拒绝；校验过长/非法 Function Name 和非法/未安装 Provider 不可启用。
- 复用当前 Run/Function Call 日志验证成功及失败事件包含 API Code、调用用户、参数摘要、结果摘要或错误类型、调用耗时；不记录原始敏感参数，不新增 Log 模型。
- 对已有 API 再次打开 Analyze：Mock Provider 请求包含当前源码及关联方法；分析完成但未点 Apply 前，Registry 的定义字段和 Enabled 原样不变。Apply 后定义按现有执行契约规则更新；使用新 API Code 绑定同一 Model/Method 可以创建另一条独立默认禁用定义。

### 最终人工结项验收

Administrator 在现有 8070、`odoo18e_llm` 使用测试 addon `_agent_api_*` adapter 完成手工登记、AI 分析关联源码调用链、审核保存和 Enable。其后必须分别完成两种独立场景：

**A. 无 Skill 引导的自主选择：** 新任务只给自然语言业务需求；不提供 API Code、Model、Method，也不选择或加载指导该 API 的 Business Skill。Agent 应根据启用 API 自身的 Description、Input/Output Schema 与 Usage Instructions 自主选择并正确调用。

**B. Business Skill 引导：** Skill 仅用 Markdown 引用 API Code 并说明业务规则；Agent 应正确调用。禁用该 API 后，应明确告知用户不可用；仅在 Skill 允许且符合业务规则时选择替代 API。Skill 要求指定 API 时不得擅自替换。

并验证 API Code/定义通过 Odoo 原生 Import/Export 往返，新导入 API 默认禁用；已启用 API 可重复 AI 分析并在管理员审核后维护，且相同 Model/Method 可用新 API Code 独立注册。

另外人工尝试经 Agent 通用 ORM/Function/Business API 管理 Registry，确认服务端拒绝且记录与启用状态不变。整个管理员管理流程不改源码、不重启 Odoo。自动化 Mock 不代替人工验收；所有人工场景确认通过后才可关闭 CC。

## 8. 版本状态

| 版本 | 状态 | 说明 |
|---|---|---|
| v0.2 Frozen | 前版已实施 | 只读 Registry 与独立 Access；验收发现不符合实际注册管理需求，CC 未关闭 |
| v0.3 Draft | 设计评审通过 | 手工 Registry、Agent-wide Enabled、移除逐 API group/approval 的总体设计 |
| v0.4 Frozen 基线 | 用户已批准实施 | 扩展 JSON Schema；契约变化只区分 Model/Method/Input/Output Schema；不做源码 fingerprint |
| v0.4 Frozen 修订 | 本稿，用户已批准实施 | 增补按需调用链源码分析、Runtime 提供 Usage/Schema、Skill API Code 引用权限边界、Agent 管理权限服务器端隔离、无 Skill 自主选择与 Skill 引导两类人工验收 |
| v0.4 Frozen 完整性补充 | 用户已批准实施 | 纳入 Import/Export 默认禁用、API/Function 名称唯一性、现有调用日志字段、重复 AI 分析升级维护及同 Model/Method 多 API Code |

**实施状态：** 本稿列明的 v0.4 Frozen 范围已实现，现有 Docker `odoo18e_llm` 的 16 项目标测试通过，Odoo 8070 服务已恢复并返回 HTTP 200。实施和测试详情见[最终产品完整性检查报告](../../implementation/CC-BAPI-REG-01/Implementation-and-Acceptance-Report-v0.4.md)。

**待办：** 管理员需在 8070 完成第 7 节的 A、B 两类人工验收以及导入导出/AI 重分析操作验收。人工确认前 CC 保持打开，不视为发布批准。
