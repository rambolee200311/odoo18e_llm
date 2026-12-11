# IP-CC-03 — Security Integration v1.0

| 文档属性 | 内容 |
|---|---|
| 状态 | Frozen v1.0 — 已批准实施 |
| 日期 | 2026-12-11 |
| 评审结论 | 架构原则通过；按补充要求修订后冻结并授权实施 |
| SRS 基线 | [SRS-Agent-Access-Control v1.2（Frozen）](../SRS-Agent-Access-Control-v1.2.md) |
| 技术设计 | [TDD-Agent-Access-Control v1.1](TDD-Agent-Access-Control-v1.1.md) |
| 实施计划 | [Implementation-Plan-Agent-Access-Control v1.1](Implementation-Plan-Agent-Access-Control-v1.1.md) |
| 前置 CC | [IP-CC-01 Object Access Rights v1.0（Closed）](IP-CC-01-Object-Access-Rights-v1.0.md)；[IP-CC-02 Business API Access Rights v1.0（Closed）](IP-CC-02-Business-API-Access-Rights-v1.0.md) |
| 上位依据 | ERP Agent 架构设计思想 V1.2；建设与验证指南 V1.1；负向架构设计原则 V1.3；Security Policy V1.3 Draft |

## 1. 目标与验收边界

将 CC-01/02 已交付的 Agent 全局 Object Access 与 Business API Access Rights 接入现有 Agent Runtime、ORM 查询、显式关联查询、View Generator、导出和撤权访问路径。Agent 授权与当前用户 Odoo ACL/Record Rules 独立执行，任何一层拒绝均按其适用路径拒绝；不以管理员身份绕过 Agent deny。

本 CC 的 L1/L2 证明各技术入口的实际授权行为，不证明真实业务任务已完成，不判定业务结果正确性。完整真实用户任务以及 **TV-AGENT-ACCESS-CONTROL-01**、**TV-BUSINESS-API-ACCESS-01** 保留在 IP-CC-04；CC-03 不能据组件通过宣称两项 TV 或整个 Access Control 验收完成。跨 worker 撤权验证明确属于 CC-04 L4，不作为 CC-03 单进程 L1/L2 的关闭条件。

## 2. 冻结基线、依赖及边界

- 以 SRS v1.2、TDD v1.1、Implementation Plan v1.1 为需求基线；复用 `wd.agent.access._check_model_operation()`、`wd.agent.api.access` 的注册/启停/dispatch 检查、Odoo 原生 ORM、Workspace、View Generator、附件 ACL 和既有 Runtime Trace。
- CC-01、CC-02 已用户验收并关闭，IHR/ATR/原始证据已归档。已有测试结果按实际受影响程度回归，不重做未受影响的组件验收。
- 授权结果是 Agent 全局 Object/API 授权与当前请求用户原生权限的交集。Record Rules 在 Odoo 实际记录访问时生效；不得通过 `sudo()`、缓存 Function 列表、旧 Thread、关联字段、View 或 Export 绕过。
- 仅保留现有产品组件和接口。允许对现有 Runtime、View/Export RPC 入口作满足 SRS 的最小集成；不建设通用 ORM 拦截器、通用权限代理、权限平台、查询/数据处理引擎、数据血缘、业务验证器或新写入 API。
- 不修改 Mapping、Skill、Prompt 或 Function Schema；不改变普通 Odoo 人工操作权限；不重复建设 CC-01/02 授权模型及管理 UI。
- 不调用真实 LLM，不执行 PVT/真实用户业务任务，不实施 IP-CC-04。

## 3. 源码访问入口审查（当前基线）

下表是实现前已核对的代码入口和行为；“当前缺口”说明 CC-03 应接入的位置，不表示任何未执行的测试结论。

| 路径 | 当前源码行为 | CC-03 集成点 |
|---|---|---|
| Agent UI 消息入口 | `wd_agent/controllers/main.py` 的 `/wd_agent/send` 以认证用户 UID 建立新 cursor/Environment，检查 Thread 的 Odoo 写权限，再创建用户消息并调用 Runtime。 | 保持当前登录用户和事务边界；不接收模型指定的执行身份，不扩大 Controller 权限。 |
| Function 暴露/执行 | `wd_agent/models/agent_runtime.py` 的 `_tool_definitions()` 暴露发现、描述、查询、导出、视图、本地处理及已启用 API Function；`_execute_tool()` 是实际 dispatch 点。 | Function 是否暴露只作模型提示；每次执行都在服务端重新检查，不把 Function 列表当权限凭据。 |
| Object Access 服务 | `wd_agent/models/agent_access.py::_check_model_operation()` 拒绝未知/受保护/未授权模型；以受限 `sudo()` 读取 Agent grant，再对当前用户 Environment 调用 `check_access(operation)`。提供 records 时重新以当前用户模型 browse ID 后检查。 | 复用此方法；不复制另一套 grant 查询或 Odoo ACL/Record Rule 实现。 |
| 模型发现和字段描述 | `agent_runtime.py::_discover_models()` 对 `ir.model` 目录使用受限 sudo，然后逐个候选走 `_model_for_read()`；`_describe_model()` 对候选执行 `fields_get()`。当前 `_model_for_read()` 仅查 Registry 并执行 Odoo `check_access('read')`，未接 Agent Object Access。 | 将当前统一根模型入口改为双重 Read 检查；目录 sudo 不直接成为业务模型可见性授权。 |
| ORM 样本与完整数据 | `_search_records()` 覆盖 sample (`search_count/search_read`) 与 local Recordset；带列时进入 `_materialize_projection()`，以稳定分页 `search()` 读取后逐字段投影到 Workspace。 | 检查根模型；对显式遍历的每个关系目标模型检查 Agent Read + 当前用户权限；实际 ORM 读保持当前用户环境。 |
| 关联路径 | `_resolve_projection_path()` 和 `_relational_path_target()` 通过 `fields_get()` 解析关系路径并递归 `_model_for_read()`；投影值通过当前记录读取关系。`domain`、`order` 和 native view 搜索条件由 Odoo ORM 解析。 | 在每个真实访问入口覆盖显式目标模型；通过 Odoo 18 集成测试确认关系读取、domain/order/groupby 和聚合场景中的 Record Rules 行为，不假定 root 检查自动保护 comodel。 |
| Hosted CI 数据导出 | `agent_runtime.py::_export_records()` 对当前模型执行 count 及稳定分页 `search_read()`，生成本地流文件后上传 Provider。 | 在 ORM 查询/文件上传前检查当前 Agent 与用户权限；只返回必要摘要；不把 Hosted CI 或已上传文件作为未授权新查询通道。 |
| View Generator | `wd_agent/models/view_generator.py::create_view()` 的 `_readable_model()` 目前只执行 Odoo Read；创建 View/Action 使用限定范围的技术 sudo；结果 View 经 `_get_header_internal()` 检查当前用户、Run 与 TTL。Recordset View 会按当前用户模型重新 search。 | 在公开最终生成服务内执行 Agent 权限检查，防止绕过 Runtime 直接调用。直接业务 View 与 Recordset View 校验业务源模型；Dataset View 沿用 SRS FR-06 方案 A，不追溯源授权。 |
| 临时数据集 | `result_set.py` 的 Header/Row 以 owner、Run、TTL、公司范围隔离；内部写入使用 sudo，用户展示由现有 ACL/Record Rules 和 Action owner group 约束。 | 保持现有资源隔离及 TTL；不得新增 source lineage 或每行逐次重验。已合法生成的快照不因源授权撤销而回溯删除。 |
| Business API | `business_api_access.py::_check_api_access()` 每次校验注册/启用、参数、所有 Object binding 和当前用户 Model ACL；`_dispatch_function()` 在既有 Cursor Savepoint 内执行固定处理器；实际 Record Rules 由处理器的真实 ORM 调用触发。 | 保持 CC-02 服务和失败回滚语义；对 Runtime 组合、撤权和 stale Function 做必要回归，不改变 API 注册契约。 |

### 3.1 Odoo 18 关联规则及原生 List RPC 实测结果

在本地非生产 `odoo18e_llm` Docker Odoo 中，以 Odoo ORM 创建随机标记的隔离联系人、内部测试用户和全局 `res.partner` Record Rule；所有变更均在一个 Savepoint 内回滚。实际调用 Odoo 18 ORM/Web Model 方法，得到以下结果：

| 调用 | 实测行为 | 含义 |
|---|---|---|
| `search([])` | 根模型 Record Rule 只返回允许的联系人 | 根模型规则生效。 |
| `search_count([('parent_id.name', '=', 隐藏联系人标记)])` | 返回 0 | 本次 Odoo ORM 关系 Domain 未发现隐藏父记录；结论仅限此模型及规则用例。 |
| `web_read()` / `web_search_read()` 请求 `parent_id.display_name` | 成功返回隐藏父联系人的关联 ID 和名称；命中 `odoo/addons/web/models/models.py::web_read()` 的 `co_records.sudo()` 显示名分支 | 原生 List 的 Many2one 显示字段会绕过目标记录的 Record Rule，当前实现不能直接满足 FR-05/06。 |
| `read_group()` / `web_read_group()` 按 `parent_id` 分组 | 返回隐藏父联系人的 ID、名称、计数及分组 domain | 原生分组返回也会泄露受 Record Rule 隐藏的关联记录信息。 |
| `parent_id.name` 关系排序 | Odoo ORM 抛出 `ValueError` | 本次查询形态不支持该排序路径；不代表所有模型/排序均不支持。 |
| `export_data(['name', 'parent_id'])` | Odoo 抛出 `AccessError`，未返回导出数据 | 本测试的关系导出拒绝；其行为与 web_read 显示名分支不同。 |

以上为本契约编制前已执行的实测，不等于本 CC 修复验收。对应原始结果见 IP-CC-03 evidence 的 Source Behavior Probe。`odoo/addons/web/controllers/dataset.py::DataSet.call_kw()` 的公开参数只有 model/method/args/kwargs/path；Action ID 只在 `web/action/load` 或 `load_views` 阶段出现，不作为后续数据 RPC 的独立服务端参数。List 数据由 `web_search_read()`、`web_read_group()`、`web_read()` 处理；Export 由 `/web/export/csv`、`/web/export/xlsx` 调用 `ExportFormat.base()`。

因此，CC-03 必须保护 Agent 原生 Action 的后续请求，并在返回响应前检查关联记录；只检查 Action 创建时或信任客户端布尔 Context 都不足。关系 domain 的本次实测未漏出，不得据此推断其他字段或模型自动安全；L1/L2 继续验证当前实际支持的 relation domain、groupby 和读路径。

## 4. 最小集成设计

### 4.1 Runtime 与 ORM 访问

1. 将 `agent_runtime.py::_model_for_read(model_name)` 收敛为调用既有 `wd.agent.access._check_model_operation(model_name, 'read')`；错误采用现有结构化分类，受保护对象继续默认拒绝。当前 `search_records`、`discover_models`、`describe_model`、`export_records` 都必须经过该入口或同一服务调用。
2. 对明确访问的关系路径，在解析字段/关系时逐级使用同一服务检查目标 Model Read 及当前用户 Odoo ACL；实际记录读取继续使用当前用户 ORM，由 Odoo Record Rules 执行。不得仅检查根模型后，将关联模型 ID、display_name、数量或存在性无条件暴露。
3. Domain/order/groupby/aggregate 中是否包含可访问关系字段，应依据当前实际 Function/原生 List 接口能力处理；不为检查关系而新增 DSL、查询解析器或额外读取全量业务数据。只对实际支持、实际执行的路径建立授权覆盖；没有的聚合 Function 不作为本 CC 的新增功能。
4. `export_records` 在 count、分页及 Provider 文件创建前检查 Agent Object Read 和用户原生权限；分页 ORM 查询仍由 Odoo 过滤。拒绝时不上传部分数据。诊断日志不得含完整业务记录、凭证或附件内容。

### 4.2 View、Action 与原生 List RPC

**View Generator 公共服务：** `create_view()` 在 `_readable_model()` 内通过复用的 Object Access 服务检查业务模型，而不只在 Runtime Function dispatch 前检查。`create_recordset_view` 对目标模型及当前 Run Recordset 按当前用户重新查询并依同一服务授权。Action/View 和 owner group 所需的窄范围技术 sudo 继续仅用于资源登记/创建，不作用于业务查询。Agent Window Action 在持久 context 中登记 Header/Action ID 作为定位提示；服务器仍以 Header `resource_refs`、owner、TTL、Action model/group 对照验证。

**Agent Action 识别与 Context 删除边界：** Agent 生成的持久 Window Action 保存 `wd_agent_header_id` 与 `wd_agent_action_id` 作为客户端定位线索；两者都不能单独授予访问。服务端必须以数据库中的 Window Action、Header owner、有效期、Header `resource_refs`、Action `res_model` 及用户可访问范围复核实际关系。若 Context 标识被删除，受限 RPC 从同源 Odoo action URL 的 HTTP Referer 提取 Action ID，再使用相同的持久化资源关系验证。Referer 也仅是定位线索，不是授权凭据。

如果请求同时没有 Agent Context 定位线索，也没有可识别的 Agent Action Referer，标准 Odoo `call_kw` 无法从其协议区分“用户直接进行的普通 Odoo RPC”与“刻意从 Agent 页面移除全部标识的 RPC”。此时该请求按普通 Odoo 原生访问处理，只受当前用户 ACL/Record Rules 限制；Agent Object 权限不限制合法的普通 Odoo 人工使用。此协议边界必须在测试和报告中说明，不伪称 Agent 能控制普通 Odoo RPC，也不得把 Referer/Context 当成唯一安全依据。

无效、过期、归属不一致或模型不匹配的 Agent 资源标识不得回退为 Agent Action 读取。Context 已删除但 Referer 仍指向已登记 Agent Action 时，仍须执行 Agent 权限检查；同一个 Action 在正常 UI 使用或字段 Context 被删时不得因客户端布尔值而改变服务端授权结果。

**受限 RPC 挂接：** 在实际 Odoo 原生 List 使用的 `DataSet.call_kw` 上仅对 `web_search_read`、`web_read_group`、`web_read` 做 Agent Action 识别和服务端授权；先保留 Odoo 原生执行，再在响应返回前核验指定字段/分组中的关联记录。对 Many2one/One2many/Many2many 的返回标识逐层解析，使用既有 `_check_model_operation()` 对目标模型及实际记录检查 Agent Read 和当前用户 Record Rules；任何目标记录不可读时拒绝该 Agent RPC，避免将 Odoo 当前 `web_read` 的 `sudo()` 显示名或 `read_group` 分组值交给客户端。未识别为 Agent Action 的普通 Odoo 访问不增加 Agent 检查。该挂接仅限这三个原生只读 RPC，不成为全局 ORM CRUD 拦截器，也不替代 Runtime 工具入口。

**Export：** Agent Action 的 `/web/export/csv`、`/web/export/xlsx` 按相同服务端 Action/Header 归属校验及 Agent 模型 Read 检查后调用 Odoo 原生 `ExportFormat`；继续依靠实际 ORM 导出访问执行用户 ACL/Record Rules。不得在拒绝时返回部分导出数据。普通 Odoo 导出继续只受 Odoo 原生权限约束。

**Dataset Action：** `wd.agent.result.row` 继续只依据现有 owner/Run/TTL/ACL/Record Rules；不得从 Header 回查源业务模型授权或新增 lineage。

若实际 UI/RPC 中 Context 删除后无法定位 Agent Action，或 referer 在当前部署被浏览器策略省略，记录实际证据并按照第 8 节最小处理；不得用静态 ACL 断言替代。

### 4.3 Dataset View、文件与撤权

- **直接模型/Recordset Action：** 每次 Agent Action 搜索、分页、关系字段读取、分组请求及导出，重新检查相关 Agent Object Read，并由当前用户 ORM 执行 ACL/Record Rules。撤权提交后，已有 Thread/Action 的下一次 Agent Action 请求拒绝；普通 Odoo 手工 Action 不受 Agent 权限变化影响。
- **Local Data Workspace Dataset Action：** 严格沿用 SRS FR-06/TDD DEC-01 方案 A。只检查现有 Header 的 owner、Run、有效期及 Row 的 Odoo 原生隔离，不回溯检查源模型授权、不建立 lineage、不逐行撤权重验。合法快照可在现有 TTL 内继续本地处理和展示。
- **文件/附件：** 保留 `ir.attachment` 所有者和访问检查；来源查询在文件生成前检查授权。已下载文件、已合法生成快照或已传入模型的内容不能因后续撤权追溯撤回。
- **授权新鲜度：** Object/API 权限不得缓存跨请求；至少使用已提交事务和独立 cursor 证明旧 Thread 新调用读取新授权。跨 worker 的正式部署边界按 Implementation Plan/CC-04 对应 L4 完成，不在 CC-03 虚称验证。

### 4.4 Business API 路径

复用 CC-02 `_tool_definitions()` 的启用 API 暴露及 `_dispatch_function()` 的逐次注册、Enabled、参数、Object binding、当前用户 Model ACL 检查。实际处理器继续以当前用户 Environment 访问目标记录；不额外预查询 Record Rules。API 的直接/间接业务对象、`sudo()`、副作用及事务行为依已批准注册契约审查；本 CC 不增加生产 API。

Model Method/ORM Service 失败回滚继续复用 CC-02 的 `env.cr.savepoint()` 和异常传播方式。只在 CC-03 触及 API 执行组合路径时定向回归，不重建事务管理器。HTTP Odoo 授权锚点仍不替代 API 自身外部目标范围校验。

## 5. 实施范围与排除项

**本 CC 范围：** Runtime 根模型入口、显式关系访问、Recordset/Model View 最终服务、Agent Action 原生读取/导出、API 组合入口、授权撤销、结构化拒绝/脱敏 Runtime Trace、相应 L1/L2 自动化和 Odoo 组件集成。

**本 CC 不做：** 新数据模型或管理界面；通用 ORM 拦截器/权限代理；用户组/个人授权；任意 ORM 写入或生产业务 API；Mapping/Skill/Prompt/Function Schema 改动；本地任务规划器、业务验证器、数据血缘、逐行撤权、数据处理/报表引擎；自定义 List View；PVT/真实用户任务；两项最终 Security TV。

## 6. L1 组件自动化测试契约

现有组件按本 CC 的实际影响做定向回归。全量套件的历史问题继续保留并分类，不以历史失败掩盖本 CC 新增缺陷，也不修复无关项。

1. **统一 Object 授权入口：** 未授权、无记录、inactive、read=False 拒绝；Agent allow + 用户 ACL deny 拒绝；管理员 Agent deny 同样拒绝；双方 allow 才进入当前用户 ORM。Discovery 与直接 Model 参数走相同底层授权。
2. **显式关系：** 覆盖 Many2one source projection、`result_field`、多段关系、目标字段/模型 ACL deny、实际目标 Record Rule filter/deny。Domain/order 及 Web List 关系字段分别测试根/目标规则。若 Odoo 原生路径不满足 SRS，报告具体漏出点，不用 LLM 回复代替证据。
3. **Local snapshot：** 源提取前执行 Agent + Odoo 检查；快照生成后撤销源权限仍按方案 A 允许当前 owner/Run/TTL 使用，不引入来源重验；其他用户及过期/错误 Run 按现有隔离拒绝。
4. **View Generator 公共边界：** Runtime dispatch、直接调用 `create_view()`、`create_recordset_view` 及最终 Recordset 查询分别测试；无 Agent Read 或用户原生 Read 均拒绝，不能利用一次性 View 创建检查绕过。
5. **Action/View/Export：** 对伪造 Action ID、非 owner Header、过期 Header、resource_refs 不含该 Action、Action 模型不符、Agent grant revoke 后旧 Action、分页/搜索/分组/导出逐项验证。删除 Action Context 标识但保留浏览器 Referer 时仍必须解析持久 Agent Action 并执行 Agent 检查；删除 Context 且请求不再含 Agent Action Referer 时明确按普通 Odoo RPC 边界验证，仅适用 Odoo ACL/Record Rules。Agent deny 时服务器阻断；未标记的普通 Odoo 路径不继承 Agent deny。
6. **Odoo 关联规则：** 回归契约前的实测结果，并使用隔离测试模型及数据验证 Many2one 递归读取/显示名、关系 domain、order、groupby 和当前可用聚合的实际输出；特别确认目标记录的 Agent/Record Rule 检查发生在 RPC 响应写回之前。不得声称 comodel Record Rules 已由 SQL JOIN 自动应用。
7. **Export：** Runtime `export_records` 与原生 List `/web/export/csv|xlsx` 分开测试；Agent 源模型 deny 时不创建或上传业务数据文件；Dataset 导出仍按 Result Row 的既有隔离与快照语义。
8. **Business API 回归：** API disabled/旧工具列表、各绑定 Agent Object deny、当前用户 ACL deny 和实际 ORM Record Rules 行为符合 CC-02；仅按变更影响回归 Savepoint，确认无权 handler 不执行。
9. **错误与日志：** 区分 Agent Object deny、用户 Model ACL/Record Rule 拒绝、API disabled、参数错误、Action 归属错误和技术执行错误；不记录完整业务数据/凭证；日志异常沿用现有非阻断回退。
10. **写边界：** Runtime 仍无通用业务 `create/write/unlink` 或任意 method Function；权限检查不引入新的写入口。

## 7. L2 Odoo 组件与真实 UI/RPC 集成验收

在本地非生产 Odoo 18 测试库进行。不调用真实 LLM。按项目环境规范先停止同库常驻实例、执行升级/测试后恢复服务。保留模块版本、命令、非生产数据库属性、服务状态、完整原始日志及浏览器/RPC 证据。

1. 使用管理员和普通测试用户分别核实 Agent Object 配置、Odoo ACL、Record Rules 与 allowed companies；对同一只读数据域执行 Agent/Odoo 四种授权组合，Agent deny 在管理员身份也拒绝。
2. 通过真实 Odoo UI 打开 Agent 生成的直接模型 List Action，记录初始 `web_search_read`、翻页、排序、搜索、分组、Many2one 展示/读取及 CSV/XLSX Export。删除客户端 Context 中的 Agent 标识后仍在同一 Agent Action 页面发起读取；确认 Referer 定位到的服务器 Action/Header 资源关系仍触发 Agent 检查。再从普通原生 Odoo Action 访问同模型，确认不受 Agent Object deny 影响。
3. 提交 Agent 授权变更后，用原已打开 Action/Thread 发起新页、筛选或导出请求，确认撤权生效；同时打开普通 Odoo 原生 List，确认人工访问仍只按 Odoo 原生权限控制。
4. 对具有目标 comodel Record Rule 的隔离测试数据，逐项比对字段展示、关系条件及聚合请求的实际响应。若发现 `display_name`、JOIN 或 aggregate 漏出，标为技术未通过并按第 8 节停止，不用静态 ACL 断言判 PASS。
5. 验证 Local Data Workspace Dataset Action 的 owner、Run、TTL、分页、搜索/排序/导出和跨用户隔离；源 Object grant 撤销后保持 FR-06 方案 A，不尝试逐行撤回快照。
6. 验证 Runtime API Function 暴露/dispatch 在同一 Thread 新请求和 stale Function 调用时重新检查 API Enabled 及所有绑定权限。复用 CC-02 已通过的三种 adapter/Savepoint 证据，只回归本次受影响路径。
7. 用独立 cursor 验证已提交 grant 变化。CC-03 只需证明单进程实例中后续请求读取已提交授权；跨 worker 验证明确属于 IP-CC-04 L4，不是 CC-03 的关闭条件。
8. 对附件下载和现有 Agent 文件所有权执行必要回归；不更换附件存储及其权限模型。

## 8. 停止与评审条件

- 如果 Odoo ORM 关系查询或原生 Web List RPC 未满足冻结 SRS 的 comodel Record Rules，先提交可复现证据、受影响访问路径和最小候选方案；不静默接受越权，也不将问题扩成通用 Domain DSL、ORM 拦截器或自定义 List Engine。
- Context 和 Referer 均为客户端提供的定位信息，不作为授权凭据。服务器必须验证持久 Action/Header/resource_refs/owner/TTL/model 关系。若删除 Context 标识后真实同源 Agent Action 请求不能由 Referer 定位，或当前部署不发送 Referer，则暂停该子项、提交实际证据及最小候选方案；不以创建 Action 时的检查代替后续读取授权。若请求同时不含任何 Agent 来源定位信息，则其属于标准 Odoo RPC 边界，按用户原生权限处理，不将合法人工访问强制转为 Agent 访问。
- 若实现需要改变 Function Schema、普通 Odoo 人工语义、临时数据撤权语义或开放新 API/权限系统，停止相关改动并提交评审，不扩大范围。
- 工程缺陷须可复现；在本 CC 授权范围内可最小修复并定向回归。模型选择、业务结果正确性和 PVT 失败不能自动转成架构变更。

## 9. 交付与通过标准

交付 Runtime/ORM/View/RPC/Export 最小变更；访问路径追溯图；L1/L2 自动化和集成测试证据；真实 UI/RPC 记录；IHR、ATR、执行报告及完整原始日志；与 CC-01/02 历史记录交叉链接；所有未通过项和环境限制。

只有本契约范围内 Object/API 路径、关联规则、Agent Action 分页/搜索/导出及单进程授权撤销 L1/L2 均有真实证据且满足 SRS，CC-03 才可建议技术验收通过。未覆盖或任何实际 Record Rule 漏出不得标 PASS。跨 worker 验证属于 IP-CC-04 L4，不阻断 CC-03 关闭；IP-CC-04 的两项完整 TV/真实用户任务仍未执行，后续单独验收。

## 10. SRS、TDD 与 Implementation Plan 追溯

| 基线条款 | 本 CC 覆盖 | 验收阶段 |
|---|---|---|
| FR-03/04 管理配置及双授权交集 | 复用 CC-01/02，不改授权 UI/模型；Runtime 各访问入口取 Agent 与 Odoo 权限交集 | L1/L2 回归 |
| FR-05 模型、字段、关系、ORM 与导出 | Discovery、Describe、sample/local、projection、domain/order、`export_records` 和实际关系目标授权 | L1/L2 |
| FR-06 View/Workspace/附件 | View 公共入口；Agent Action 后续 RPC、Export、撤权；Dataset 遵守方案 A；附件沿用现有 ACL | L1/L2 |
| FR-07 注册 API 执行 | 复用注册、Enable、binding、当前用户 ORM/Record Rules 和 Savepoint；不新增生产 API | L1/L2 定向回归 |
| FR-08 撤权 | 不缓存跨请求授权；已有 Thread/Action 的新 Agent 操作重新核验 | L1/L2 independent cursor |
| FR-09 拒绝/日志/隔离 | 结构化区分错误；日志脱敏且失败不阻断；保留 owner/Run/TTL | L1/L2 |
| FR-10 默认拒绝/升级 | 不新增默认授权；升级保留现有记录状态，不自动开放新 Model/API | L1/L2 升级测试 |
| AT-03–08、AT-10–17、AT-20–26 | 仅覆盖本 CC 实际路径；AT-09 三态任务及两项 Security TV 完整执行留 IP-CC-04 | L1/L2；CC-04 L3/L4 |
| Implementation Plan IP-CC-03 | Runtime/ORM/View/RPC/Export 最小集成、访问路径追溯、L1/L2、记录实际关联 Record Rules 与撤权行为 | 本 CC |

## 11. 四份治理文档符合性

按归档索引核对四份文件。Security Policy V1.3 在索引中仍标为 Draft；本契约按其现有文本对照，不把它描述为已冻结。该评审用于设计，不形成 Runtime 门禁。

| 治理文档 | 结论 | 依据 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | LLM 仍决定任务与工具组合；Odoo 确定性执行授权、ORM、Action/RPC、导出和交付；用户仍作业务判断。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 基于源码/Registry；中间 CC 使用自动化与 L2；真实用户任务集中 CC-04；保留失败与证据。 |
| ERP Agent 负向架构设计原则 V1.3 | NP-01–NP-33 逐项对照，见下表；无偏离例外。 |
| ERP Agent Security Policy V1.3 Draft | 符合 | Agent 全局 Object/API 授权与当前 Odoo 权限取交集；实际目标 Record Rules；无 sudo 绕过、通用写入或通用 API。 |

### NP-01–NP-33 逐项核对

| 原则 | 结论 | 本契约依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | 只在已有工具、Action/RPC 及导出入口检查授权。 |
| NP-02 不预设未知任务方案 | 符合 | 不增加任务流程或 PVT 专用逻辑。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | 范围来自冻结安全需求，不由模型失败推导。 |
| NP-04 不让 LLM 反复探索已掌握知识 | 不适用 | 不改 Mapping/Skill。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 不适用 | 不改 Prompt。 |
| NP-06 不针对单一验证任务编写 Skill | 不适用 | 不新增 Skill。 |
| NP-07 不过度建设知识管理平台 | 符合 | 复用现有授权目录，不新增管理平台。 |
| NP-08 不将完整业务数据提交给 LLM | 符合 | 不改变现有工具的数据传输方式。 |
| NP-09 不以任意行数限制替代完整数据处理能力 | 不适用 | 不新增行数限制。 |
| NP-10 不重复建设 ERP ORM/数据库 | 符合 | 复用 Odoo ORM、ACL、Record Rules、原生 Web/Export。 |
| NP-11 不耦合临时数据与正式业务数据 | 符合 | 保留 Workspace owner/Run/TTL，不改业务模型。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 不适用 | 不改 Worker/计算能力。 |
| NP-13 不让 LLM 承担大规模计算 | 不适用 | 不重建数据计算链路。 |
| NP-14 不把复杂度转移至中间层 | 符合 | 无查询引擎、授权代理或执行计划层。 |
| NP-15 不建设业务正确性验证器 | 符合 | 测试断言权限/技术访问，不判业务结果正确性。 |
| NP-16 不混淆业务风险与技术风险 | 符合 | 授权拒绝、Record Rule 行为和环境阻断分别记录。 |
| NP-17 不过度限制隔离区内智能执行 | 不适用 | 不修改 Worker/Hosted CI。 |
| NP-18 不允许智能程序直接污染正式业务数据 | 符合 | 不开放写入口，正式写入仍限明确 Business API。 |
| NP-19 不重复建设 ERP 展示能力 | 符合 | 保留 Odoo 原生 List/Action/Export。 |
| NP-20 不强制所有任务采用一条执行链 | 符合 | 保护实际经过的现有访问通道，不固化任务流程。 |
| NP-21 不以单次任务失败直接追加需求 | 符合 | 缺陷须有可复现工程证据。 |
| NP-22 不把验证要求转成 Runtime 门禁 | 符合 | 测试与报告不进入产品运行准入。 |
| NP-23 不因诊断日志失败阻断任务 | 符合 | 沿用既有非阻断诊断回退。 |
| NP-24 不重复建设/验证已成立能力 | 符合 | 复用 CC-01/02，按受影响范围回归。 |
| NP-25 不强制中间阶段人工验收 | 符合 | CC-03 使用 L1/L2，用户任务留 CC-04。 |
| NP-26 不以先进性扩大范围 | 符合 | 不增加权限平台、Function 或新业务功能。 |
| NP-27 不将架构原则转成工程门禁 | 符合 | 原则只用于设计评审。 |
| NP-28 不混淆 Function 语义 | 符合 | 保持现有 Function 与 API Schema。 |
| NP-29 不让 LLM 通过试错理解隐含契约 | 符合 | 服务器入口复用结构化拒绝错误。 |
| NP-30 不用通用错误掩盖可操作问题 | 符合 | 区分授权拒绝、入口归属错误和技术失败。 |
| NP-31 不将 Workspace 变成强制中转层 | 符合 | 保留直接模型、Recordset、Dataset 三条现有路径。 |
| NP-32 不在契约未明确时归因模型能力 | 符合 | 按 ACL、Record Rule、Runtime、环境分层取证。 |
| NP-33 先用好原生平台再造组件 | 符合 | 使用 Odoo ORM/RPC/Record Rules/List/Export，不替代原生能力。 |

## 12. 冻结与实施授权

IP-CC-03 Security Integration v1.0 已按架构评审意见完成 Context 删除边界、真实 Record Rule 行为、Workspace 方案 A 和跨 worker 验收阶段的修订。用户已批准冻结并授权 CC-03 实施。实现范围仍严格以本契约和冻结 SRS/TDD/Implementation Plan 为准；本 CC 不调用真实 LLM、不执行完整业务任务、不进入 CC-04。
