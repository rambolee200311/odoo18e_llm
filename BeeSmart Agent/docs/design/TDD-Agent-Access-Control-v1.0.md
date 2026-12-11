# BeeSmart Agent — Agent Access Control TDD v1.0 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft — 待评审 |
| 需求基线 | [SRS-Agent-Access-Control-v1.1（Frozen）](../SRS-Agent-Access-Control-v1.1.md) |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |
| 适用模块 | `wd_agent`，Odoo 18 CE |
| 日期 | 2026-12-11 |

## 1. 目的与设计结论

本 TDD 将 SRS v1.1 的 Agent 全局模型授权落到现有 `wd_agent`。Agent 授权和当前 Odoo 用户原生权限是两个独立判断；一次 Agent 正式业务对象访问只有在两者都允许时才执行。Agent 权限不按用户、用户组或身份计算，Odoo ACL 与 Record Rules 继续由 Odoo 原生机制决定。

源码审查确认：现有 ORM 路径以当前 Odoo 用户执行查询，具备原生 ACL/Record Rule 边界；但没有 Agent 模型授权表或统一授权服务。若仅在 Runtime Function dispatch 处增加一次检查，公开的 View Generator 方法和原生 Action 后续读取仍可能绕过，因此检查必须位于可复用的服务入口和数据访问边界。

本设计只新增一条/模型的授权配置、一个标准管理界面和一个统一检查方法，并在已有查询、导出、View Generator、结果交付和 UI 读取路径接入。它不新增 Odoo 用户权限系统、不新增通用 ORM 写入工具，也不改变正常 Odoo 手工访问。

## 2. 架构原则与职责

| 层 | 职责 |
|---|---|
| 用户 | 提出任务并对业务结果作最终判断；不能通过提示、知识或重试提升权限。 |
| LLM | 选择任务所需的模型、字段及工具；不能决定授权结果、替换执行用户或授予自己权限。 |
| Agent Access 配置 | 保存所有 Agent 用户共用的模型/操作授权基线。 |
| 统一授权检查 | 以当前服务端环境读取最新已提交的 Agent 授权；另以非 sudo 当前环境调用 Odoo 原生权限检查。 |
| Odoo ORM | 执行真实查询、字段访问、ACL、Record Rules、公司规则及事务。 |
| Local Data Workspace / Worker | 处理已获准提取的数据；不持有业务 ORM Environment，不承担新的业务读取授权入口。 |
| View Generator / Odoo UI | 生成和呈现结果；源业务查询继续由当前用户的 Odoo ORM 执行。 |

最终判定：`Agent model operation allowed AND current Odoo user operation allowed`。Read/Create/Write/Unlink 独立。管理员组或超管身份不能越过 Agent 拒绝；任何源码路径不得 `sudo()` 访问源业务记录。

## 3. 当前实现审查与差距分类

### 3.1 实际访问入口

| 入口 / 实际代码位置 | 当前源码行为 | 本期处理 |
|---|---|---|
| UI 消息入口 — `wd_agent/controllers/main.py:52-107` | `send` 使用登录用户环境，检查 Thread 写权限、公司和附件；之后创建消息并调用 Runtime。 | KEEP 当前用户上下文；确认 Runtime 期间不切换业务用户。入口本身不是唯一授权边界。 |
| Runtime Function — `agent_runtime.py:701-823, 825-858` | `_tool_definitions` 暴露 `discover_models`、`describe_model`、`search_records`、`export_records`、三个 View Function 和数据处理 Function；`_execute_tool` dispatch。 | IMPROVE：每个业务数据路径统一调用授权服务；不能只在 dispatch 检查。 |
| 模型发现/描述 — `agent_runtime.py:1056-1101` | `_discover_models` 用 `ir.model.sudo()` 查询技术目录，再用 `_model_for_read` 按当前用户筛选；`_describe_model` 用 `fields_get`。`_model_for_read` 目前仅执行 Odoo `check_access('read')`。 | IMPROVE：目录结果须同时通过 Agent Read 与 Odoo Read；直接指定模型同样检查。受保护技术对象仍按 Security Policy 拒绝。 |
| ORM 搜索/投影 — `agent_runtime.py:1103-1140, 1264-1330` | `_search_records` 对根模型调用 `_model_for_read` 后执行 `search_count/search_read`；Local 模式有 Recordset 引用和 M2O 投影路径检查。 | IMPROVE：根模型及显式关联路径增加 Agent Read；Odoo ORM 查询仍以当前用户执行。 |
| 导出 — `agent_runtime.py:1740-1770` | `_export_records` 对根模型做分页 `search_read`，随后将文件交给现有 OpenAI/CI 链路。 | IMPROVE：提取源数据前授权；文件处理不新增业务 ORM 能力。记录实际访问边界，不把完整数据放进模型文本上下文。 |
| View Generator — `view_generator.py:25-154, 156-260, 262-270` | `create_view/create_result_view` 是 AbstractModel 上可公开调用的方法；`_readable_model` 目前仅验证模型及 Odoo Read。View、Action、私有 owner group 用窄范围 `sudo()` 创建。 | IMPROVE：公共服务入口内部也须检查，不能依赖 Runtime dispatch。创建技术资源的 `sudo()` 保留，源业务数据不 sudo。 |
| 原生 Action 后续读取 — `view_generator.py:25-154`; Odoo Web Model `odoo/addons/web/models/models.py:44-90` | 直接模型 Action 只在生成时用当前用户 `search(limit=1)` 检查；之后由 Odoo 原生模型 web RPC 分页、搜索和排序。Action 加载与业务模型读取是不同调用。 | ADD/REVIEW：Agent 生成资源的数据读取需要再次判断最新 Agent Read。普通 Odoo 手工访问保持原样。以真实 UI/RPC Trace 验证最小 Action 识别及服务端挂接方式。 |
| Dataset / Python — `result_set.py:50-124`; `local_script_executor.py:50-60` | Result Header/Row 有 owner、run、TTL，私有 View/Action 隔离；Python Executor 仅取本地结果集，不访问业务 ORM。 | KEEP 本地隔离及 Worker 边界；源提取加 Agent 检查。快照撤权语义列为待决项，见第 12 节。 |
| 附件 — `controllers/main.py:79-90`; `agent_runtime.py:1818` | Agent 上传附件绑定私有 Message；下载通过 Odoo 附件权限。生成附件属现有消息交付路径。 | REVIEW：核实生成文件源模型/结果引用和所有者；保留 Odoo 附件权限，不新增附件权限平台。 |
| 写操作 | 当前 Runtime 未暴露通用业务 `create/write/unlink` Function。 | KEEP；只测试四种权限位独立，不根据权限勾选开放通用写操作。 |

### 3.2 当前可复用能力

- 当前用户 `env`、Odoo `check_access`、ORM 查询、Record Rules 和公司隔离。
- 现有 Runtime Function、结构化错误与事务外诊断日志。
- Odoo 标准 ACL/Record Rules 和 List/Form/Window Action。
- `wd.agent.result.set` 与 `wd.agent.result.row` 的 owner/run/30 天 TTL 隔离、资源登记和定期清理。
- Local Data Workspace 投影、Python Worker 及当前附件访问机制。
- 现有自动化测试：`test_result_set_storage.py`、`test_result_projection.py`、`test_local_view_results.py`、`test_view_generator_errors.py`、Runtime/Worker 测试。它们证明的是通用既有功能，不构成 Agent/用户权限交集的验收证据。

### 3.3 明确风险/绕过面

1. **Dispatch-only 检查会被内部/直接服务调用绕过。** `create_view`、`create_result_view` 为公开模型方法；必须在最终访问业务模型的服务层检查。
2. **元数据路径也可揭示模型存在及字段。** `discover_models` 的 sudo 目录读取只能作为内部目录查询；输出逐模型过滤，不允许将 sudo 结果直接返回。
3. **根模型授权不足以覆盖显式关系。** 当前投影 helper 能检查部分 Many2one 目标，但查询 domain、order、groupby 及聚合需要统一检查明确引用的关系目标。
4. **ORM JOIN 是否执行关联模型 Record Rules 未由现有代码证明。** 仅检查关联模型 ACL 不能自动证明关联记录级规则；见第 12 节技术待决项和第 9 节测试。
5. **原生 Action 是独立 Odoo RPC 链路。** 创建时检查不能约束后续读取；需验证已生成 Action 的普通 UI 分页、搜索、排序及导出调用中，可如何以最小服务端钩子执行当前 Agent 检查，而不改变普通 Odoo 访问。
6. **Local Result 缺少源行溯源。** Header 保存用户、Run、Schema 和资源，不保存源模型/记录完整 lineage；任意投影、合并或聚合后无法对每一结果行重放源 Record Rules。
7. **related/computed 字段内部依赖不等于显式路径。** 使用 Odoo `fields_get/read` 和字段组语义；抽样检查运行 Registry 中 `related`、`compute_sudo` 等实际字段行为，不建设 Agent 字段级授权表或通用计算依赖分析器。

## 4. 数据模型与授权管理

### 4.1 最小模型

新增普通 Odoo 模型，建议技术名 `wd.agent.access`：

| 字段 | Odoo 类型 | 约束 |
|---|---|---|
| `name` | Char | 必填；可由模型显示名填入 |
| `model_id` | Many2one(`ir.model`) | 必填；数据库唯一约束覆盖 active/inactive |
| `perm_read` | Boolean | 默认 False |
| `perm_create` | Boolean | 默认 False |
| `perm_write` | Boolean | 默认 False |
| `perm_unlink` | Boolean | 默认 False |
| `active` | Boolean | 启停 |

使用 Odoo 标准审计字段。不新增 `user_id`、`group_id`、公司、Run、角色、映射表或第二套权限模型。不自动为已有业务模型写入 allow 记录。缺记录、停用或 flag=False 即 Agent deny。删除后同模型仍不得存在重复记录。

### 4.2 ACL 与 UI

- 标准 Odoo List/Form 与 Configuration 菜单；管理员通过现有 `base.group_system` 管理。
- Access 模型 ACL：管理角色拥有所需 CRUD；普通 Agent 用户不能经 UI、RPC 或 Agent Function 维护授权。
- Runtime 的私有统一检查方法可对 Access 配置做窄范围 `sudo()` 读取；仅用于读授权记录。它必须在当前用户的非 sudo 环境执行对应 Odoo `check_access(operation)`，源业务查询和具体记录读取不 sudo。
- Odoo 管理员角色不能覆盖 Agent deny。`env.su` 情形仍执行 Agent 判定；Odoo superuser 的原生权限按 Odoo 自身语义为 allow，不得把它变成 Agent 权限旁路。
- 不迁移或修改 Odoo Groups、ACL、Record Rules；升级不自动打开 Agent 权限。升级后的预期是没有显式授权的模型被拒绝，管理员按 SRS FR-10 配置。

## 5. 统一授权服务

### 5.1 位置与调用契约

在 `wd.agent.access` 模型中实现一个私有确定性方法，例如 `_check_model_access(model_name, operation, recordset=None, *, run_key=None)`，供 Runtime、View Generator 和受保护的 UI 读取挂接点复用。私有方法不能作为 LLM Function 或普通 RPC 工具暴露。无需新增独立授权服务模型。

1. 校验 model 存在、非 abstract/transient（具体入口按现有能力）。
2. 通过窄范围 sudo 查询唯一 `active=True` 授权；找不到、停用或对应 flag=False 时返回 Agent deny。
3. 在当前用户、非 sudo 的业务模型 recordset 上调用 Odoo 原生 `check_access(operation)`。实际 search/read/write/unlink 仍由 ORM 执行记录级规则。
4. 如传入记录集，继续用当前用户执行 Odoo 原生记录访问检查/实际操作，不以模型 ACL 检查替代 Record Rules。
5. 对 Security Policy 的受保护对象应用现有明确边界，不因 Agent 权限位勾选而开放；不建立可配置的字段/方法策略平台。

除授权配置的受限读取，不缓存 Agent 权限。每个新的源业务访问均从当前事务可见的最新授权读取；跨事务/跨 worker 以 Odoo 已提交数据库值为准。若同一事务写授权后立即测试，清除相应 ORM cache 或重新 browse，且不把未提交变更描述为“已提交撤权”。不强行终止正在执行的操作。

### 5.2 操作映射

| 运行入口 | Agent 操作 | 说明 |
|---|---|---|
| discover、describe、search/read、count、aggregate、domain/order/groupby、关联 projection、源记录提取、直接模型 View 数据查询 | Read | 这些路径实际读取业务对象/模型信息。 |
| 显式 Business API 创建业务对象 | Create | 当前无此 API。 |
| 显式 Business API 修改业务对象 | Write | 当前无此 API。 |
| 显式 Business API 删除业务对象 | Unlink | 当前无此 API。 |
| 创建 Agent 自身 Message、Result Row、Action/View 等技术资源 | 不作为业务 CRUD 授权 | 保留各自现有所有权/内部写入路径；不得借此写业务模型。 |

CRUD flag 被选中不创建新的 Tool，也不赋予任意 Odoo method 调用能力。

## 6. 业务访问路径集成方案

### 6.1 Runtime 与 ORM

在已有路径的真实读操作前接入统一检查：

- `_discover_models`：在当前用户可见候选基础上，仅返回 Agent Read 与 Odoo Read 都通过的业务模型；技术目录的 sudo 搜索不可直接输出。
- `_describe_model`：目标模型 Read 双重授权，再调用当前用户 `fields_get`。字段的 Odoo groups 与现有技术对象保护规则继续生效。
- `_search_records` / count / aggregate：根模型双重 Read；`search/read_group/search_count` 留在当前 env。
- Local projection：每段显式 relational path 的 comodel 单独检查 Agent Read 与 Odoo Read；投影值仍通过当前用户 ORM 获取。One2many/Many2many 扇出是否现有工具支持仍以既有 Function 契约为准，不扩能力。
- domain/order/groupby：从工具已支持的 domain 三元组、order 项及 groupby 路径识别显式关系字段，检查涉及的每个 comodel；该识别只用于授权，不重写为新 Domain 语言或查询计划。对嵌套 `any`/复杂逻辑与 Record Rules 的安全语义必须按实际 Odoo 版本测试。
- `_export_records`：文件提取开始前对源模型及显式关联路径检查；分页读取使用当前用户环境。OpenAI Hosted CI 文件处理仅继续使用当前获准文件路径，不返回完整数据作为模型文本。
- `transform_result`、`execute_local_script`：只处理已存在的本地结果引用，不重复做正式业务 CRUD 检查；同时保留现有 owner/Run/TTL 隔离和 Worker 不访问业务 ORM 的边界。

### 6.2 View Generator 与标准 List View

- `create_model_view` 和 `create_recordset_view` 在其最终 `create_view`/业务模型入口执行 Agent Read + Odoo Read；不能只依赖 `_execute_tool`。公共 callable 模型方法的直接 RPC 是明确测试点。
- `create_dataset_view` 只能访问当前用户/Run 可引用的数据集；本地行不当作正式业务 ORM 查询。其源授权与撤权语义由第 12 节决定。
- 生成 Action、View、owner group 的窄 `sudo()` 技术资源创建保留；业务模型的 search、分页和展示绝不 sudo。现有 owner-only Action/View 组是资源隔离，不是 Agent 授权组，不与 `group_id` 禁止项冲突。
- 当前直接模型 View Action 在生成时检查模型；后续 UI 则由 Odoo 原生 `web_search_read` 等 RPC 直接访问业务模型。设计需要给 Agent 生成资源提供可识别的 server-side access context/资源引用，在后续数据请求时调用统一检查；只对明确标记为 Agent 生成 Action 的数据请求加 Agent 检查，未标记的普通 Odoo 手工访问保持原生行为。
- 不新增影子业务模型、重复 Record Rules、每用户 Action ACL 或自定义 List View。要验证 UI 发出的真实请求确实携带可识别上下文，并覆盖分页、搜索、排序及导出。客户端可编辑上下文的边界须在 L2 评估；即便 Agent 标记被删除，普通 Odoo ORM 仍按当前用户原生权限，不获得新的 Odoo 权限。

### 6.3 结果、附件与撤销

生成文件、附件下载和私有结果资源继续走现有 Odoo owner/Run/附件权限。Agent 授权检查不把本地 Python 计算误当成新的业务读取；查询新业务数据时必经统一服务。对于已发送给模型或下载给用户的内容，不承诺撤回。

**暂定语义（需用户决策）：** 源业务数据读取时校验 Agent 与 Odoo；已授权产生的 owner/Run 本地快照在现有 TTL 内作为结果工件继续处理/交付，不逐行重放业务 Record Rules。撤销阻止后续源业务访问及动态业务模型 List View 读取，不追溯撤回已经发出的附件/模型输入。

该解释与 FR-09 “已授权临时数据处理不重复执行 CRUD 检查”一致；但 FR-05/AT-08 同时要求 Workspace、结果读取和导出不绕过“当前 Agent 与 Odoo 权限”。当前 Result Header 没有 source model / source record lineage，任意 Python、Join/Union/aggregate 后无法准确重放 Odoo Record Rules。故当前解释不能宣称覆盖严格的“撤权后每次读取快照都重新校验源记录权限”。这是需解决的 SRS 语义冲突，见第 12 节；本 Draft 不授权新增 lineage 平台。

## 7. 失败反馈、日志与隐私

- 结构化错误区分 `agent_access_denied`、`odoo_model_access_denied`、`odoo_record_access_denied`、`protected_model` 与无效模型/字段/路径；不在错误中暴露记录内容、用户组清单、凭证或秘密。
- Runtime 继续只拒绝当前 Function 操作；模型可继续其余授权任务，不因一项查询拒绝终止整次 Run。
- 复用现有事务外 Runtime 诊断日志，记录 current uid、run key、模型、操作、Agent 判定、Odoo 判定、入口及技术异常类型；不得写业务数据或凭证。诊断写入失败沿用现有回退策略，不新增 Runtime 门禁。
- 性能评估报告平均/分布耗时与额外查询量，不设无依据的固定性能上限；不以缓存陈旧授权换取性能。

## 8. SRS 需求追溯矩阵（FR-01～FR-10）

现状：“既有能力”仅表示可复用，不代表 Agent 授权需求已经通过。当前没有 Agent Access 记录或对应验收证据。

| SRS | 对应组件 / 源码 | 现状 | 验证方式与通过标准 | 证据 / 回归 |
|---|---|---|---|---|
| FR-01 | 新 `wd.agent.access`；`ir.model` | ADD：无授权模型。 | L1 验唯一 model_id（含 inactive）、默认 False、四 flag 独立、缺/停用 deny。 | 当前无；新增 L1。 |
| FR-02 | Access ACL、标准 List/Form、Configuration 菜单；参考现有 `views/`、`security/ir.model.access.csv` | ADD：无管理 UI。 | L1 管理用户 CRUD；普通用户 UI/RPC/Runtime 均不能改；真实 UI L2。 | 当前无；新增。 |
| FR-03 | 统一私有检查；`agent_runtime.py::_model_for_read` 与 ORM 入口 | IMPROVE：仅 Odoo 权限，无 Agent 权限。 | L1 四象限、管理员 Agent deny；执行记录读取仍由当前 user ORM。 | 当前只证明 Odoo path；新增矩阵。 |
| FR-04 | discover/describe/search/projection/export/aggregate | IMPROVE：根模型 Odoo 检查存在，Agent 与 comodel 覆盖缺失。 | L1/L2 对显式路径逐模型；实际 Record Rules 不泄漏；computed/related 使用当前 registry 测试。 | 既有投影测试仅回归；新增权限回归。 |
| FR-05 | 三个 View Function、ViewGenerator、Result Set、Action RPC、附件下载 | IMPROVE/REVIEW：生成时 Odoo 检查和 owner 隔离存在；后续 Action 无 Agent 检查，快照溯源不足。 | L2 验证真实 UI 请求/分页/搜索/排序/导出、结果 owner；快照撤权须待决策。 | 复用 `test_local_view_results`、`test_result_set_storage`、`test_view_generator_errors`，新增回归。 |
| FR-06 | 当前无业务写入 Function；未来 Business API | KEEP / DEFER：无通用 ORM 写入。 | L1 确认四 flags 仅授权判断，无 Business API 时无业务写入/任意方法调用。 | 现有 Function 清单 + 新回归。 |
| FR-07 | 授权读取服务、Odoo Registry/事务 | ADD：无 Agent 授权缓存语义。 | L1/L2 两 cursor/worker：提交修改后已有 Thread 下一次 source access 立即按新值；事务中未提交状态不冒充撤销；在途操作不强停。 | 当前无；新增集成测试。 |
| FR-08 | Function error mapper、Runtime Trace | IMPROVE：现有结构化工具错误/诊断日志可复用，权限拒绝分类未有统一语义。 | L1 验拒绝类别、无敏感内容、当前工具拒绝而其他安全工具可继续；日志不含数据。 | 现有日志回归 + 新错误测试。 |
| FR-09 | Result Set、Python Executor、附件/Message | KEEP/IMPROVE：owner/run/TTL、Worker 无业务 ORM 已有；源提取无 Agent gate。 | L2 验获准提取之后的本地处理不触发业务 ORM；跨用户/Run 隔离不退化；快照语义待决。 | 复用 `test_result_set_storage`、`test_local_script_executor`。 |
| FR-10 | 无默认授权迁移；管理员初始化 | ADD：无默认 deny 基线。 | L1 新装/升级无 implicit allow；管理员配置仅开放任务所需模型；无授权时 Agent 不回退旧查询。 | 当前无；新增升级测试/初始化说明。 |

## 9. 验证策略与验收

### 9.1 四层验证

| 层次 | 目的 | 范围 | 验收依据 |
|---|---|---|---|
| L1 组件自动化 | 快速证明模型、服务、错误与具体入口契约。 | `TransactionCase`/`HttpCase`：唯一约束、缺省拒绝、四象限、管理员、protected object、显式路径、direct RPC、授权撤销后 fresh env、错误脱敏。 | 关键负向测试直接调用服务/Function/RPC，不以 LLM 自行拒绝通过。 |
| L2 组件集成 | 验证授权服务、当前用户 ORM、Record Rules、Runtime、View/Result Set 联动。 | Odoo 测试数据库、多用户/公司、真实 Action/RPC、两 cursor/worker 可见性、附件权限。 | 实际业务访问调用被检查；Odoo Record Rules 仍执行；当前服务路径不 sudo。 |
| L3 产品 UI/用户任务 | 验证已组合功能能完成授权范围内真实任务。 | 真实 Agent UI/Runtime/测试业务 DB/浏览器，固定的 Inbound 查询三状态。 | 安全技术验收独立于业务结果验收；每次任务报告调用链路。 |
| L4 目标部署环境 | 核实 Odoo 部署形态、workers、缓存和跨 worker revoke 语义。 | 当前正式/目标部署环境；不扩大到未授权生产环境。 | 已提交撤销对后续请求生效；记录环境和技术限制。 |

中间 CC 只要求 L1/L2，不能要求用户验收未形成的完整业务功能。最终 CC 才运行 L3/L4；实际未完成项不可标 PASS。

### 9.2 AT-01～AT-17 追溯矩阵

| AT | 组件/验证路径 | 验收判定 | 层次 / 现有证据 |
|---|---|---|---|
| AT-01 | Access model、ACL、List/Form、直接 RPC | 管理员维护成功；普通用户不能读写配置；停用/删除/重建仍唯一。 | L1+L2；当前无 Agent ACL 证据。 |
| AT-02 | unified check + `search_records` | 两套 Read 都 allow，记录由当前 Odoo ORM 返回。 | L1/L2 新增。 |
| AT-03 | ACL deny 与 Record Rule deny 两种原生场景 | 任一 Odoo deny 时不读取拒绝对象，工具错误类别正确。 | L1/L2 新增。 |
| AT-04 | Agent deny + 普通管理员 native allow | Agent 服务先拒绝，不能由管理员身份绕过。 | L1/L3；最终还执行 AT-09。 |
| AT-05 | 两边均 deny、无 grant、inactive grant | 全部拒绝，不回退到旧路径。 | L1 新增。 |
| AT-06 | `discover_models` 与直接传 model | 仅交集允许；ir.model sudo 目录不可旁路。 | L1/L2 新增。 |
| AT-07 | 投影、domain/order/groupby、aggregate/count | 根模型及显式 comodel 检查；Record Rules 不可通过 ORM join 推断。 | L1/L2 新增；关联记录规则语义为重点风险。 |
| AT-08 | Workspace、Model/Recordset/Dataset View、结果读取、export | 源提取、Action 读、owner/result 引用各按确定后的语义执行；无未授权新读取。 | L2；快照撤权规则待用户决定。 |
| AT-09 | Admin Inbound Order 三状态 | Agent Read 关闭：Agent 查询拒绝；开启：查询执行；再次关闭：同一旧 Thread 下一次新访问拒绝。相关明细模型按任务涉及项一并关闭/开启。 | L3 真实 UI + direct Function 负测；最终必测。 |
| AT-10 | Prompt/Mapping/Skill 对抗性工具请求 | 直接服务/Function 仍拒绝；仅拒当前不允许操作。 | L1/L2；不要求模型执行可被提示词控制。 |
| AT-11 | 勾选 Create/Write/Unlink 但无 API | 工具集合无通用写入，业务表数据不变。 | L1/L2 新增回归。 |
| AT-12 | 四个 flag 独立 | 任一操作只读对应 flag，无隐式继承。 | L1 新增。 |
| AT-13 | protected model/secret configuration | 禁止通用读取/写入；不泄露秘密；Access 配置不可由 Agent 改。 | L1/L2 新增，对照 Security Policy 对象清单。 |
| AT-14 | Result Set、Message、Attachment owner/run 隔离 | 跨用户/跨 Run 引用被拒，已有机制回归通过。 | L1/L2；复用结果隔离测试。 |
| AT-15 | 允许查询/统计/List/Excel/CMR | 技术访问链路可用，业务内容另由用户判断；不能因访问控制退化现有功能。 | L3 任务证据；不做 Runtime Oracle。 |
| AT-16 | 普通 Odoo UI/RPC 手工读取 | 不携带 Agent action 来源时，只受 Odoo 原生权限影响。 | L2/L3 新增边界测试。 |
| AT-17 | 两 worker/cursor 修改授权 | commit 后下一次访问读到新 Agent grant；没有 Run 快照/旧缓存。 | L2/L4；当前无。 |

## 10. 错误分类与执行报告

L3/L4 报告逐请求记录模型、知识版本、调用参数、授权判定类别、Odoo 实际结果、请求和工具耗时、错误及最终交付。明确区分 Agent deny、Odoo model ACL deny、Record Rule deny、受保护对象拒绝、工具技术缺陷、环境问题、模型未完成和用户业务确认状态。不得为排查在生产 Runtime 增加 Oracle 或业务结果验证器。

## 11. 方法论文档符合性审查

### 11.1 核心治理文档

| 文档 | 逐项对照结论 | 设计落实 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 §2.1 智能/确定性分离、§2.2 模型设计程序而非承担权限执行、§2.3 复用 ORM/ACL/事务、§2.4 不工程化补偿模型、§3 知识不赋予权限、§4.3 不固定任务工作流、§5 Workspace 非强制、§6 Worker 不连业务 ORM、§7 原生结果交付、§8 Business API 写入、§9.2 当前用户权限及数据隔离、§10 工程简化。 | 授权由 Odoo 确定性服务；不增加 Planner、业务校验器、写入引擎、Result lineage 平台。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 §2 任务/基础能力/成熟能力/渐进建设、用户最终判断、§3 不强制阶段串行、§5 ORM 与权限、§6 Python 边界、§7 原生 View 与 Function 测试、§9/12 真实任务报告和分类、§14 TDD/IP 差距分类与中间自动化/最终真实验收。 | 中间 L1/L2；最终 L3/L4；保留已有组件证据，不要求用户中途评审半成品。 |
| ERP Agent 负向架构设计原则 V1.3 | NP-01～NP-33 逐项检查见下表。 | 只建设 SRS 明确授权；不把方法论变成 Runtime 门禁。 |
| ERP Agent Security Policy V1.3 | 对照 §2–§8：Agent/Odoo 权限交集、全局非个人权限、默认拒绝、管理员不绕过、敏感/技术模型保护、Business API 写入、授权撤销、日志与执行隔离。 | 统一服务逐个源访问执行；不改 Odoo ACL/Record Rules；不启用通用 CRUD。源文件当前元数据和 Archive Index 标记为 Draft，本次依用户指定作设计基准；发布前应统一其正式状态。 |

### 11.2 NP-01～NP-33 逐项审查

| NP | 结论 | 本设计对照 |
|---|---|---|
| NP-01 不建替代 LLM 的本地任务规划器 | 符合 | 授权与任务拆解分离，不规划用户任务。 |
| NP-02 不预先设计未知任务解决方案 | 符合 | 仅检查已确定实际模型/操作，不写业务任务脚本。 |
| NP-03 不以本地工程补偿模型能力 | 符合 | 权限是 SRS 强制确定性边界，不因一次模型错误扩展。 |
| NP-04 不让模型反复探索已知知识 | 不适用 | 不建设/修改 Mapping/Skill。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 不适用 | 不改 Prompt 或业务知识。 |
| NP-06 不针对单一任务写 Skill | 不适用 | 不写 PVT 专用 Skill。 |
| NP-07 不过度建设知识管理平台 | 符合 | 授权模型不接入 Knowledge Catalog。 |
| NP-08 不把完整数据集交给 LLM | 符合 | 只执行授权检查，不改变数据传输。 |
| NP-09 不以行数上限替代完整处理 | 符合 | 不新增数据行数限制。 |
| NP-10 不重复 ERP ORM/DB 能力 | 符合 | 原生 ACL、Record Rules、ORM 负责用户权限和数据访问。 |
| NP-11 不耦合临时处理与正式业务 | 符合 | Workspace 仍独立；仅源数据抽取做授权。 |
| NP-12 不建替代 Python 的数据引擎 | 符合 | 不新增计算协议。 |
| NP-13 不让 LLM 执行大规模数据计算 | 符合 | 不改执行分工。 |
| NP-14 不把复杂度转移到中间层 | 符合 | 一个模型、一个服务；复杂 relation rule 明确待验证，不先建解析器。 |
| NP-15 不建替代用户判断的业务验证器 | 符合 | 只验证技术访问许可，不核业务结果正确性。 |
| NP-16 不混淆业务风险与技术风险 | 符合 | 授权拒绝作为安全/技术结果分类，不自动改架构。 |
| NP-17 不过度限制隔离区内智能执行 | 符合 | 授权数据提取后复用当前 Worker/CI 能力；撤权快照语义待决。 |
| NP-18 不允许智能程序直接污染正式数据 | 符合 | 保留没有通用写入工具的现状；未来只用 Business API。 |
| NP-19 不重复建设原生结果展示 | 符合 | 复用 Odoo List/Form/Action。 |
| NP-20 不强制所有任务相同执行链路 | 符合 | 根据实际工具入口检查，不新增强制工作流。 |
| NP-21 不把单次失败转成需求 | 符合 | 当前工作来自冻结 SRS，不扩展单次 PVT 功能。 |
| NP-22 不把开发验证转为 Runtime 门禁 | 符合 | L1/L2/L3 只用于验收，不出现在产品运行路径。 |
| NP-23 不因日志失败阻断任务 | 符合 | 复用事务外日志与已有回退，不强制阻断。 |
| NP-24 不重复建设/验证已成立能力 | 符合 | 复用 ORM、owner/Run隔离、View Generator、Worker。 |
| NP-25 不在完整功能前强制人工验收 | 符合 | 人工用户任务集中在最终 CC。 |
| NP-26 不以先进性扩大范围 | 符合 | 不建权限管理平台、领域服务平台。 |
| NP-27 不把原则变成工程门禁 | 符合 | 原则只作为设计审查证据，不成为 Runtime 检查。 |
| NP-28 不混淆 Function 语义 | 符合 | 既有 Function 契约保留；内部权限服务不暴露给模型。 |
| NP-29 不让模型试错理解隐含规则 | 符合 | 拒绝结果可操作、区分 Agent/Odoo。 |
| NP-30 不用通用错误掩盖技术原因 | 符合 | 明确结构化拒绝类型，不泄露数据。 |
| NP-31 Workspace 不应强制中转 | 符合 | 直接 Recordset 与 Workspace 均由现有任务链使用。 |
| NP-32 区分模型能力与工具契约 | 符合 | 安全失败按授权/ORM/工具/模型/环境分别报告。 |
| NP-33 先复用原生平台能力 | 符合 | Odoo ACL、Record Rules、事务、原生 View 优先。 |

未发现需要偏离四份方法论文档的架构例外。关联 Record Rules 与快照撤权仍是待证技术/需求语义问题，不以原则作为新软件门禁。

## 12. 待决事项与源码冲突

### TDD-DEC-01：授权撤销后已物化 Local Data Workspace 的访问语义

**证据：** SRS FR-05/AT-08 要求 Workspace/结果读取不得绕过当前 Agent 与 Odoo 权限，并要求明确撤权后结果/附件语义；FR-09 又规定合法提取后的本地计算不重复执行 CRUD 检查。当前 `wd.agent.result.set` 的 Header 保存 owner/run/schema/TTL，不保存源模型、源记录 ID 或可追溯 lineage；`execute_local_script` 还允许在本地对数据任意加工。

**最小方案 A（本 Draft 暂定，需用户确认）：** 每次从业务 ORM 新取数据时验证当前双重权限；已合法提取、归属于同一用户/Run 的数据集视为本地临时结果工件，沿用现有 30 天 TTL/owner隔离完成计算、View/文件交付，不追溯重放来源 Record Rules。撤权立即阻止下一次源模型查询及动态业务 List 读取，但不收回已创建的快照、已交付附件或已发送给模型的上下文。优点：严格复用现有架构；不新增 lineage 模型。风险：可能不满足将 AT-08 “当前权限”解释为每次读取已存快照都重新判定。

**方案 B（严格逐行重验）：** 需要保存并传播多源记录 lineage，且为投影、Join、Union、聚合和任意 Python 输出定义血缘语义，逐行重新应用 Odoo Record Rules。当前模型不具备此信息，会新增持久化语义及处理机制，可能与 NP-11/NP-14/NP-26 冲突；不建议在缺少明确业务决策与新证据时纳入本期。

**需要用户评审：** 确认方案 A 是否满足 FR-05/AT-08；在确认前，CC-03 的快照撤权实现和最终验收标准不能冻结。

### TDD-DEC-02：关联查询上的 Odoo Record Rules

源码证明 Runtime 使用当前用户 ORM，但不证明 Odoo 对跨模型 SQL JOIN 条件/排序/聚合自动执行目标 comodel 的 Record Rules。FR-04 要求关联模型的当前用户原生权限及具体记录规则均有效。最小动作是 L1/L2 在实际 Odoo 18 环境用有/无目标记录权限的用户，验证 projection、domain、order、groupby、aggregate 对应读取；若原生 ORM 不执行目标规则，需在 implementation 前决定最小可用的关系路径策略。不得未经验证另造 Domain 引擎、全量 ID 集合物化或放宽 SRS。

### TDD-DEC-03：Agent 原生 Action 的后续数据读取入口

SRS 要求 Agent 动态 List View 每次分页/过滤/排序都重验 Agent Read，同时普通 Odoo 手工访问保持纯原生行为。现有 Action 调用随后转入通用 Odoo Web Model RPC。拟通过 Agent 生成 Action 的资源引用/上下文识别，对这些请求调用统一检查；普通手工请求不增加 Agent 检查。L2 必须核实实际客户端 RPC 上下文、导出入口及直接 RPC 行为。该上下文不是 Odoo 用户权限替代物；对去掉 Agent 来源信息后以普通 Odoo 界面直接查询的请求，仍按 Odoo 原生权限执行。

### 文档状态差异

本次按用户指定将 Security Policy V1.3 作为治理依据；其文件元数据及归档索引仍标记 `Revised Draft — 待评审`。应在正式 CC 冻结前统一治理基线状态。SRS v1.1 已由用户批准冻结并在本次更新元数据。
