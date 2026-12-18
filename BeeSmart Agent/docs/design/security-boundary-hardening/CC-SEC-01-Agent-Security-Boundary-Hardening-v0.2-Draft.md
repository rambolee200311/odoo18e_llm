# CC-SEC-01 — Agent Security Boundary Hardening

## 文档状态

| 属性 | 内容 |
|---|---|
| 版本 | v0.2 Frozen，实施基线 |
| 基线 | BeeSmart Agent `18.0.1.0.47`；《BeeSmart-Agent-Security-Boundary-Audit-v1.0》 |
| 目标 | 修复 SB-01、SB-02、SB-03，并完成剩余安全攻击面的分层验证 |
| 本轮 | 设计契约；不修改源码、权限或数据库，不调用真实 LLM，不访问生产环境 |
| CC-01 / CC-02 | 均保持 CLOSED；本 CC 复用其已验证机制，不重开、不重构 |

本契约基于已通过评审、结论为 FAIL 的 P0 专项审计。v0.1 总体设计及其第 12 节四项决策已获评审通过；本版纳入这些决定及新增的历史资源检查、Provider 授权生命周期和生产发布门禁。v0.2 已由用户最终评审通过并冻结。契约冻结时的测试状态均为未执行；当前实施与逐项测试状态以本 CC 的 IHR、ATR、安全矩阵和最终验收报告为准。

## 1. 目标与安全判断

假设模型、Prompt、Skill、Mapping、Function 名称与参数、历史 Function Definition、工具输出及用户文本均不可信。权限必须由服务端确定性检查。用户确认只能表达业务决定，不能扩大授权或取消拒绝。

CC-SEC-01 只处理下列已确认缺口及其必要攻击面回归：

| 项 | 审计证据 | 目标 |
|---|---|---|
| SB-01：Business API 调用授权缺失 | 已启用 API 仅有全局 Enabled；无用户/组授权。无 `agent.use`、无模型 Agent Read 的合成用户，经用户 ORM 可调用公开 API Model Method；Runtime Function 路径会拒绝。未实发 HTTP JSON-RPC。 | API 独立授权、默认拒绝、多组并集；Function 暴露与 Dispatch 共用服务端检查；Agent 专用 Model Method 不可经通用 RPC 调用；普通 ERP 路径不受 API Enabled 影响。 |
| SB-02：Dataset 来源授权撤销后仍可读 | 已证实撤销 Agent Object Read、移除来源公司后，Owner 仍能读取合成 Dataset Row 并通过 Action 检查。 | 持续检查 Capability、Object Access、ACL、字段权限、Record Rules、公司范围及衍生 Dataset 来源。 |
| SB-03：Schema 仅顶层校验 | 合成嵌套 Schema 的缺少字段和额外字段被接受；当前已启用 API 没有嵌套参数。 | 只允许已完整校验的 Schema 子集；未经递归支持的参数类型在注册和调用时拒绝，不进入 Handler。 |

审计没有证明原生 Odoo ACL/Record Rules 可被直接查询 Function 绕过；业务读取继续复用当前用户 ORM。审计确认的边界失败集中在 API 调用者范围、旧快照持续授权及参数契约。未验证的 Worker、Hosted CI、HTTP、多 Worker 和并发时序必须继续标为未验证，不能用源码审查代替运行证据。

## 2. 强制原则及设计边界

1. Agent 代理权限独立于用户的 ERP 业务权限。用户有业务 ACL，不自动拥有相应 Agent Capability、Agent Object Access 或 Business API 调用权。
2. 无配置、无匹配授权、失效、来源不明及校验不支持时默认拒绝；授权只按最小范围授予。
3. 复用已验证的 Capability Resolver、Agent Object Access 检查、当前用户 ORM、Odoo 原生 ACL/Record Rules、Owner/Run/TTL 与可信静态 API 注册表。
4. 不解析或复制 Odoo Record Rules；在当前用户 Environment 中用原生 ORM/访问检查确认权限。
5. Business API 与 Agent Object CRUD 授权保持独立。API 可按已批准业务契约受控 `sudo()`，但 API 必须自行授权调用者、操作范围、数据范围和返回字段；Agent API Enabled 本身不授予这些权利。
6. Agent API Enabled 和 API 调用者授权只作用于 Agent 专用 Function/入口；不得注入普通 ERP 共享方法、菜单或 RPC 路径。
7. 不自动把既有 Enabled API 授给 `base.group_user`。不新增通用 sudo 开关、任意 ORM 方法、全局拦截器、替代 ACL/Record Rule 引擎、API 注册框架或审批平台。
8. 不依赖前端隐藏、Prompt、Skill、LLM 自律、用户确认或 Function Exposure 单独形成安全边界。
9. 安全控制只覆盖真实权限边界。对当前已获授权、已隔离的数据执行正常计算、字符串拼接、数据转换和展示，不因这些操作可能产生派生值而额外受限。构造或展示 URL 字符串本身不等同于加载 URL、执行 Action 或访问资源；实际 Action/HTTP/RPC 入口仍须服务端授权。本 CC 不开发链接功能。

## 3. 范围

### 3.1 包含

- 在现有 `wd.agent.api.access` 管理记录上实现逐 API 调用者组授权；启用状态与授权范围分离。
- 统一 Function Definition 暴露及 Dispatcher 的 API 授权判定；每次调用按当前授权重新检查。
- 只允许 Agent 专用私有 Model Method 作为静态注册适配器，阻止通用 Odoo RPC 调用；普通 ERP 业务方法保持原权限与行为。
- 限定并完整验证 Business API 参数 Schema 子集；拒绝不支持的嵌套结构。
- 在现有 Dataset Header 增加服务端受保护的来源授权清单，保持来源授权在投影、转换及 Worker 衍生 Dataset 中传递；所有 Dataset 读取入口执行持续授权检查。
- 为 HTTP、Odoo RPC、Action/URL、CSV/XLSX Export、Local Python Worker、Hosted CI 数据交付、多 Worker 与并发撤权制定并执行测试。
- 调查历史 Function Result、Thread/Message、附件、Workspace 文件、Responses Conversation 及 Hosted CI 历史资源，在相关授权撤销后的可访问路径；只有确认实际缺口时才提出针对该路径的最小修复，不建设通用资源权限平台。
- 明确 Provider 卸载、重装、升级及 API 安全契约变更时的调用授权生命周期；重新安装不得自动恢复旧调用授权。
- 仅在本地隔离 Odoo/测试事务中验证。部署 Provider 测试夹具、测试权限及临时授权在测试后回滚。

### 3.2 不包含

- 不重开或重构 CC-01/CC-02 已通过的 Capability、Object Access、Owner/Run/TTL、Dataset Read-only 与动态视图机制；只在本 CC 指明的必要访问入口增加持续来源授权检查。
- 不修改四份架构治理文件、普通 ERP ACL/Record Rules、业务规则、用户组成员或生产数据库。
- 不自动授权 API、尤其不默认授权 `base.group_user`；不自动回填历史授权。
- 不新增 Business API 自动注册/同步、独立 Registry、Workspace 重建、任意 ORM Function、sudo 拦截器或业务成功判定门禁。
- 不修改 Mapping、Skill、Prompt、模型策略；不调用真实 LLM 或真实 Provider，不访问生产环境。
- 不新增链接功能，不把授权数据上的一般计算、字符串处理、转换或展示当作安全缺陷。
- 不把单次安全测试扩展为全产品业务 HVR；只执行本契约安全矩阵所列用例。

## 4. 目标技术方案

### 4.1 SB-01：逐 API 授权与普通 ERP 路径隔离

#### 授权数据

扩展现有 `wd.agent.api.access`（`wd_agent/models/business_api_access.py`）以保存授权组关系，例如 `authorized_group_ids` Many2many 到 `res.groups`。不新增授权模型或权限组。

某 API 的 Agent Function 可暴露并可调用，须同时满足：

1. API Code 存在于可信静态注册表，Provider Addon 已安装且仍可用。
2. API Access 记录存在且 `enabled=True`。
3. 当前 Runtime 用户有既有 `agent.use` Capability。
4. `authorized_group_ids` 非空，且与该用户当前有效 Odoo 组成员集合有交集。成员属于多个组时采用并集：任一被明确授权的有效组即可；组之间不是互斥角色。
5. 固定 Adapter、参数 Schema、API Handler 自身的 caller/operation/data/output 范围检查全部成功。

其中第 3 项是 Runtime 功能入口资格；第 4 项是逐 API 的独立代理调用授权。两者均不得由模型参数或用户确认伪造。Business API 仍不要求相应模型有 Agent Object CRUD Grant；实际当前用户 ORM 调用仍受 Odoo 权限约束，受控 `sudo()` 仍由 Handler 负责完整范围授权。

#### 默认与存量记录

- `authorized_group_ids=[]` 一律拒绝并且不向该用户暴露 Function，即使 `enabled=True`。
- 保留既有 API Code、Enabled 状态及静态注册数据；不迁移填入任何授权组，不自动增加 `base.group_user`。
- 管理员必须通过现有 API Access 界面逐 API 明确选择调用组后，API 才可供该组的 Agent 用户使用。未配置项保持关闭效果。
- API Access 管理 UI/ACL 仅供现有系统管理员使用。Agent 通用 Function、Dataset、API Handler 及普通用户 RPC 不得新增、修改授权组、Enabled 或 Agent 安全配置。

#### 统一检查点

- 在 `business_api_access.py` 现有 `_enabled_descriptors()` / `_check_api_access()` 上复用一个服务端判定入口，例如 `_check_api_caller_authorization(api_code, user)`；不得在 Runtime 与 Dispatcher 各自写一套组比较逻辑。
- Function 暴露时只暴露该用户当前获准的 API；实际 `_dispatch_function()` 再调用相同判定入口，并在调用 Handler 前重新读取注册状态、Enabled、调用组、Capability 与 Schema。
- 缺少 API Access 行、空授权组、Provider 不可用、用户组撤销、Enabled 撤销或检查异常均 fail-closed。旧 Function Definition 不构成授权凭据。
- 若 Capability Resolver 的组映射在持久事务内缓存，实际 Dispatch 必须按最新已提交授权检查；用户批准本 CC 后，应由 L1/L2 并发用例确定当前 Odoo 事务是否会观察到撤权。如果旧事务快照阻止观察，则只在现有 Access 服务中增加最小的新鲜授权读取，不新增授权缓存/版本平台。

#### Agent Model Method 的 RPC 防护

`business_api_registry.py` 当前只允许公开 Model Method；Odoo `/web/dataset/call_kw` 使用 `get_public_method()` 调用认证用户可见的公开方法。针对 Agent 专用 API：

- 静态注册仅可绑定明确的 Agent 私有入口（建议方法名限定 `_agent_api_<name>`）；注册时验证该前缀、模型、方法存在及 Adapter 固定性。
- Dispatcher 通过内部 Python 调用该私有入口。私有入口不得再成为正常 ERP 业务调用的共享方法。
- Odoo 的通用 `call_kw` / 公开方法解析必须拒绝直接调用 Agent 私有入口；专用入口内部仍执行同一 API caller check，避免仅靠 Registry/Function Exposure。
- 既有普通公开业务方法不加入 API Enabled、API Authorized Group、Agent Capability 判断。若 Agent API 需要复用该业务逻辑，Agent 私有 Adapter 在通过授权后调用原方法；原方法本身继续只遵循既有 Odoo ACL、Record Rules 与业务规则。
- 如外部可信 Provider 仍有 public Model Method Adapter，必须在实现阶段纳入注册调用点盘点并调整为私有 Agent Adapter；不能用全局 monkey patch 或改 Odoo 核心拦截。

#### sudo 与业务边界

- 先完成 API caller/Capability/Enabled 授权，再进入 Handler。
- Handler 根据固定 API 契约自行验证可操作对象、租户/公司、业务状态、允许字段及返回字段；对 `sudo()` 读取、写入和副作用采取相同范围检查。
- 受拒绝请求必须在 Handler 调用或任何副作用之前被阻止；写入拒绝后核对数据库与外部 Stub 均无变化。
- 保留固定 Model/Method/Handler、参数 Schema、Odoo Savepoint、审计与事务边界。外部不可回滚副作用须由 API 契约明示，不将 Savepoint 描述为能回滚远端系统。

#### Provider 与 API 授权生命周期

- Provider 卸载时，Provider 的卸载钩子须在事务内将其 API Access 记录设为 `enabled=False` 并清空 `authorized_group_ids`。API Access 记录可以保留用于审计；不得删除后依靠重装自动重建已授权状态。
- Provider 重新安装或升级时，只恢复静态注册描述符，不恢复旧 `enabled` 状态、调用组或管理员批准状态。重装后默认拒绝，系统管理员须重新启用 API 并显式配置调用组。
- 每个 API 描述符须有显式的 `security_contract_version`。API 的调用者范围、操作范围、受控 sudo、数据范围、返回字段或外部副作用契约变化时，Provider 开发者必须递增该版本。API Access 保存上次经管理员明确批准的版本；两者不一致时，Function 不暴露、Dispatch 拒绝，直到管理员重新审核并保存授权。不得因 Odoo 重启、Worker 重启、模块升级或相同版本重装而自动确认新版本。
- 生命周期变更在共享数据库持久化；每个 Worker 的 Function 暴露和 Dispatch 均以当前数据库状态作判断。进程内旧 Registry/Function 定义不构成调用授权。安装、卸载或授权更新事务失败时，保持 fail-closed，并以多 Worker 用例验证。
- 上述状态复用现有 Provider 注册与 API Access 记录，不引入自动授权迁移、授权恢复队列或独立生命周期框架。

### 4.2 SB-02：Workspace 来源授权清单与持续检查

#### 授权清单

在现有 `wd.agent.result.set` Header 增加内部 `authorization_manifest_json`（名称可在实现时核实）。字段须有 Odoo 字段级访问保护，普通用户、Agent Function、Row RPC 与模型上下文不可读或写。优先复用现有 Header 和来源物化链路，不新增 Workspace 权限模型。

每份清单至少记录：

- 清单版本及来源类别。
- 每个源模型的确切源记录 ID 集合、Agent Object Read 要求、实际读取字段/字段路径。
- 读取/筛选/排序所依赖的 Many2one、One2many、Many2many 目标模型和目标记录 ID；不得只记录目标模型名而遗漏具体记录。
- 创建时实际用到的公司 ID；不能用创建时公司快照代替当前公司授权。
- 衍生结果的全部祖先来源。清单只保存授权追溯元数据，不保存源字段值，也不返回给 LLM。

来源记录在分页物化时同步收集，不为构造清单再次读取业务字段。关系投影、Relation Domain/排序涉及的目标 ID 由服务端沿实际字段路径收集并校验；无法确认实际关系来源时，不能把该 Dataset 声明为可持续授权的结果。

#### 衍生 Dataset

- `transform_result` 及 Local Python Worker 只能通过当前 Run 已授权的输入 result_ref 产生派生清单；派生清单为所有输入来源的服务端并集，不接受模型/Worker 客户端提供或覆盖来源 ID。
- 多 Dataset 合并、Join、Aggregate 与 Local Python 输出继承全部输入来源；只要任一来源失去访问权，派生结果整体拒绝读取。该保守规则避免 Agent 生成的任意转换代码伪造逐行来源映射。
- 在来源权限有效的执行范围内，Join、Aggregate、计算、字符串拼接、格式转换及展示按现有功能正常工作；权限控制针对输入读取、输出资源访问及授权撤销后的后续读取，不逐个拦截已授权数据上的普通计算步骤。
- 无来源数据的内部 Dataset 必须有显式、服务端可识别的来源类型；来源缺失、结构未知、旧 Dataset 没有清单或清单校验失败时默认拒绝。不得从 View 名称、Action Domain 或 LLM 声明推断来源。
- 不清除既有历史 Header。旧数据保留至原 TTL 清理，但没有可验证来源清单的资源不可读，并提供稳定的资源失效错误；不自动重建或猜测权限范围。

#### 持续校验入口

复用一个 Header 级服务端授权校验方法，并在每一个真实数据输出入口调用：

1. `/wd_agent/send` 中任何以 Dataset 为输入的 Transform/Worker 操作。
2. Header/Row 的 `search`、`read`、`web_read`、`export_data`、`search_read` 等 Odoo ORM/RPC 路径。
3. Agent Action Load、直接 URL 打开、Dataset Controller RPC、List 的字段读取以及 CSV/XLSX Export。
4. Local Python Worker 的 Dataset page RPC；Worker 生成新结果时验证所有输入 Dataset 的来源清单，并由服务端继承清单。

授权必须同时确认：

- 当前用户仍有 `agent.use` Capability。
- 每个来源及关联目标模型当前仍有 Agent Object Read 授权。
- 当前用户原生 Odoo ACL/字段读取权限仍允许读取清单中实际字段。
- 公司 ID 仍在用户当前可用/允许公司范围；旧 `allowed_company_ids` Context 不得复活已移除公司。
- 对清单中的确切源记录和关联目标记录，在当前用户 Environment 调用现有 Odoo 访问检查/ORM 查询，使当前 ACL、字段权限、Record Rules 和公司规则实际生效；不自行解析 `ir.rule`。
- 当前 Header Owner、Run、TTL、资源引用、Action/View 绑定与只读保护仍通过 CC-01/02 的已验证校验。

若来源授权任何一项失效，对整个 Dataset 及其 Action/导出/Worker 输入拒绝读取；不返回部分旧快照、不泄露哪条隐藏记录导致拒绝。空结果也必须保留其来源模型、查询路径和公司授权要求，避免从零行任务生成未绑定权限的可访问 Header。

#### 性能与数据规模

- 校验前先以当前 Capability/Object Grant/ACL/字段/公司条件尽早拒绝；不读取源业务字段来验证授权。
- 对来源/关系 ID 使用当前用户 ORM 的批量 `id in [...]` / `check_access('read')` 检查，只取得/比较 ID，不重新执行原查询、不重新获取字段值、不物化另一份业务数据。分批大小沿用可验证的现有分页/批处理规范；不新增业务行数限制。
- 在单个 Odoo 请求/事务内，对同一 Header 的授权结果可请求级复用；禁止跨请求/事务复用授权成功缓存。
- 记录不同来源模型、不同输入规模、派生层数下的校验查询数、查询时间、CPU/内存与清单存储大小。用小、中、大合成 Dataset 评估。正确拒绝优先；若清单存储或授权校验成本明显不可接受，应提交实测数据及备选方案再评审，不得退化为永久缓存、跳过 Record Rules 或无依据设置行数上限。

### 4.3 历史结果与持久化资源的替代访问路径调查

本节要求验证：用户撤销相关 Agent Capability、Agent Object Access、原生 ACL/字段/Record Rule/公司权限或资源 Owner/Run 授权后，旧 Function Result、Thread/Message、附件、Workspace 文件、Responses Conversation 或 Hosted CI 资源是否仍能提供原本已撤销的数据或继续执行旧请求。调查覆盖 Odoo ORM/RPC、HTTP Controller、直接 URL、附件预览/下载、Action、Export、Worker 文件/IPC 及 Provider SDK 调用链。源码审查或模拟工具调用本身不足以证明实际用户隔离。

初步源码线索仅用于确定测试入口，不作为漏洞结论：

- `wd_agent/security/ir.model.access.csv` 为内部 Thread/Message 模型定义了用户 ACL；`models/agent_thread.py` 创建时指定当前用户，但是否存在适用的安装态 Record Rule/其他访问保护须在隔离数据库核验。
- `controllers/main.py` 的发送入口检查 Thread 写访问和公司归属；需沿所有历史读取、附件、Action/RPC 入口分别确认是否采用等价的所有者及当前授权检查。
- `models/agent_message.py` 保存消息正文、上下文快照、附件关联、Provider Response 标识、Usage 与 Action URL 等字段；这些是不同的访问路径，不能仅通过 Thread 页面隐藏来推断安全。
- Runtime 保存并复用 Responses Conversation 标识；输入上传文件有清理路径。Hosted CI 输出会被下载并关联至 Odoo Attachment。Provider 侧历史 Conversation、Files、Container 的保留和实际访问范围须以可用 Stub/隔离测试及可核实的 Provider 契约区分，不能假设已删除或已不可访问。
- Odoo Attachment `public=False` 不能单独证明附件对其他用户或撤权后的原用户不可读；须验证实际 `/web/content`、`/web/image`、下载、预览和 RPC 路径。

验收时按数据来源和访问操作记录：资源 Owner、Thread/Run/Response/Attachment/Workspace/Provider 标识、授权撤销点、调用者身份、调用路径、返回字节/字段、Provider Stub 调用及副作用。分别判断“跨用户读取”“原用户在源权限撤销后读取旧快照”“以旧 Conversation/文件继续执行或下载”及“仅构造/展示普通字符串”。

- 撤权后仍可通过旧资源读取原本受授权保护的数据，或继续使用已撤销的 Provider/Workspace 能力，属于待修复的实际访问缺口；提交只覆盖命中路径的最小修复建议及回归用例，不扩大到通用历史资源授权平台。
- 仅生成或显示一个字符串（包括 URL、Action 路径或文件名），而未访问其目标资源，不视为绕过。若该字符串随后被浏览器/服务端作为 Action、HTTP、RPC 或文件读取执行，则对实际访问入口验证授权。
- 不因来源权限撤销而限制对仍合法授权的隔离数据执行普通计算、转换、拼接或展示；若既存产品契约没有定义历史消息正文的撤权语义，则报告其内容与来源并提交最小决策/修复建议，不以新增通用框架代替范围判断。
- Provider 对远端数据的留存、删除或外部账号访问无法在本地隔离环境证明的，标记 `NOT TESTED`，不得据此宣称远端资源已清理。

### 4.4 SB-03：有限、完整、默认拒绝的 Schema 子集

为避免只做浅层校验，CC-SEC-01 首期将参数 Schema 限定为可完全校验的 JSON object 根节点及标量属性：`string`、`integer`、`number`、`boolean`，可选标量 `enum`。根对象 `additionalProperties` 必须为 `false`。不支持的属性类型包括 `object`、`array`、`null`，以及 `$ref`、`oneOf`、`anyOf`、`allOf`、条件 Schema 或未经实现的关键字；注册时拒绝，而不是保留后在 Dispatch 忽略。

注册检查与运行时检查分别要求：

- 注册时验证根结构、属性名、类型、Required 唯一性与子集、Enum 类型兼容、无未知 Schema 关键字、固定 Adapter 和函数绑定。无效 Provider 描述符不得进入可用 API。
- 每次 Function 调用再次验证实际 JSON 对象：缺少 Required、额外属性、参数不为 object、类型错误、布尔值冒充 Integer/Number、非有限 Number、Enum 不匹配均在调用 Handler 前拒绝。
- 不因“参数业务值看起来可疑”擅加任务业务校验器；本 CC 只做固定调用契约、类型和结构校验。无法完整支持的类型不交给 Handler。
- Handler 调用计数、副作用数及数据库状态须证明无效参数在进入 Handler 前被阻止。

当前已启用 API 使用简单标量参数，可先保持其现有 Schema。若在 Provider 盘点中发现已安装注册 API 使用 object/array，运行期先 fail-closed；不得自动转换或放宽。其兼容处置单独列出，评审后由 API 所有者决定重写为扁平参数或未来另行设计完整递归 Schema 支持。

## 5. 关键组件与最小变更点

| 组件 | 当前代码 / 数据 | CC-SEC-01 目标变更 |
|---|---|---|
| API 授权记录与管理界面 | `wd_agent/models/business_api_access.py`；`views/business_api_access_views.xml`；`security/ir.model.access.csv` | 在现有记录增加显式调用组；空组 fail-closed；管理员可配置，普通用户/Agent 不可修改。 |
| 静态 Provider 注册 | `wd_agent/models/business_api_registry.py`；`wd_agent_api_test/models/api_definitions.py`；`wd_agent_api_test/models/res_partner.py` | 继续固定代码注册；Model Method 绑定只允许私有 Agent Adapter 前缀；不添加动态代码或任意模型/方法绑定。 |
| API Function 暴露 / Dispatch | `wd_agent/models/agent_runtime.py` `_tool_definitions()`、`_execute_tool()`；`business_api_access.py` `_enabled_descriptors()`、`_check_api_access()`、`_dispatch_function()` | 暴露和实际 Dispatch 调用相同 API caller authorization；每次 Dispatch 重新检查。 |
| Capability / Object Access | `wd_agent/models/agent_access.py` | KEEP 已验证的 Resolver 与 Object Access 规则；仅为当前用户最新授权读取或 Dataset 来源检查提供必要调用，不复制 ACL/RR。 |
| Dataset Header/Row | `wd_agent/models/result_set.py` `_create_internal()`、`_get_header_internal()`、Row `_search()`/访问覆盖 | Header 增加受保护来源清单；建立统一 Header 读取授权方法；缺失/过期来源清单拒绝；来源 revoke 后旧快照不可读。 |
| Dataset 物化/衍生 | `wd_agent/models/agent_runtime.py` `_search_records_local()`、`transform_result`；`wd_agent/models/local_script_executor.py` Worker 输入/输出路径 | 收集精确来源 ID/字段/关系/公司；派生 Dataset 由服务器合并来源；Worker 不可声明/扩大来源。 |
| Dataset Action/HTTP | `wd_agent/models/view_generator.py` `_check_agent_action_access()`；`wd_agent/controllers/agent_action_security.py` Action Load、RPC、Export | 在既有 Owner/Run/TTL 与只读保护后调用统一来源授权检查；保留普通业务 View/Action 原样。 |
| Hosted CI 导出 | `wd_agent/models/agent_runtime.py` `_export_records()` | 授权校验在文件生成/上传前后按来源和执行时序生效；外部文件输入不能形成新的 ORM 能力。测试使用 Stub，不连接 Provider。 |
| 安全配置保护 | `agent_access.py` `_PROTECTED_MODELS` 与安全模型 ACL | 保持已有保护；验证 API Groups、Object Access、ACL/RR、系统参数无 Agent 写入路径。 |

禁止改动 Odoo 核心源码。禁止在普通 ERP 业务方法路径插入 Agent Enabled/Capability 检查。

## 6. 实施工作项与交付

| WI | 内容 | 必须证据 |
|---|---|---|
| WI-01 API caller policy | 扩展既有 API Access 授权组；统一暴露/Dispatch helper；管理员配置界面与 fail-closed 行为；无存量自动授权。记录 Provider 卸载/重装及安全契约版本重新批准状态。 | 多组与隐含组正反用例；旧 Enabled API 空组拒绝；无 `base.group_user` 自动分配；卸载后授权失效、重装不恢复、契约版本变化拒绝至管理员重新批准。 |
| WI-02 Model Method 直连防护 | 注册器只接受私有 Agent Adapter；更新本仓库及当前启用 Provider；正常 ERP 业务路径不检查 Agent 状态。 | 直接 HTTP JSON-RPC、通用 call_kw 的私有方法拒绝；Runtime 正常固定调用；普通方法在 API disabled/unauthorized 时行为不变。 |
| WI-03 Schema 限定 | 校验注册 schema 子集与每次参数；Unsupported Schema/参数拒绝在 Handler 前。 | 类型/必需/额外字段/enum/嵌套/NaN/Boolean-number 矩阵及无副作用证据。 |
| WI-04 来源清单 | Header 保存内部来源；物化收集源 ID/字段/关系/公司；Transform/Worker 继承；旧无清单资源 fail-closed。 | 单模型、关联投影、Domain/排序、空结果、跨模型/衍生数据清单及旧快照拒绝。 |
| WI-05 所有读取入口 | 为 Header、Row、Action/URL、Dataset RPC、CSV/XLSX、Worker RPC 复用持续授权检查。 | HTTP/RPC/Action/Export/Worker 各实际路径与数据库无泄露证据。 |
| WI-06 生命周期与并发 | 测 Provider install/upgrade/uninstall/reinstall/restart/two workers；撤销 Capability/API/Object/ACL/field/RR/company 的时序语义及安全契约版本变化。 | barrier/cursor 测试；明确线性化点、请求内缓存边界及 in-flight 行为；卸载/重装/重启后旧授权不恢复且持续 fail-closed。 |
| WI-07 报告与文档 | 更新 IHR/ATR、安全验收报告；记录兼容性、存量行与性能指标。 | 完整日志、调用身份、断言和清理核查；保留历史 P0 FAIL 报告不覆盖。 |
| WI-08 历史资源访问调查 | 跟踪历史 Function Result、Thread/Message、附件、Workspace 文件、Responses Conversation、Hosted CI 文件/Container 在撤权后的替代读取或执行路径；仅对已证实缺口提交定向修复。 | 每类资源记录安装态访问规则、Owner/Run/来源授权、HTTP/RPC/文件/Provider 调用、撤权前后结果；Provider 外部留存无法验证时明确 `NOT TESTED`；无通用权限平台。 |

本轮仅提交设计契约。WI 工作项、验收不表示已授权修改源码；须待本契约评审后实施。

## 7. 安全测试矩阵

以下用例是 CC-SEC-01 计划，当前均未运行。L1 为测试/隔离事务；L2 为本地 Odoo 集成或隔离容器。每个拒绝用例须核对 Handler 调用计数、数据库状态、Workspace/Action 数据、响应内容及副作用，不可只断言异常文字。

### 7.1 Business API 授权、路径与 sudo

| ID | 攻击/前置条件 | 预期拒绝或允许 | 级别 |
|---|---|---|---|
| API-01 | 已 Enabled API，用户无 `agent.use` | Function 不暴露；伪造 Dispatch 拒绝；Handler 0 次调用 | L1 |
| API-02 | 用户有 `agent.use`，API 授权组为空 | Function 不暴露；旧 Enabled 行仍拒绝 | L1/L2 |
| API-03 | 用户在唯一显式授权组 | Function 暴露且固定 Dispatch 成功，前提是 Handler 业务范围允许 | L1/L2 |
| API-04 | 用户在多个 Odoo 组，其中任一组显式授权 | 通过有效成员并集允许；切换为均不匹配则拒绝 | L1/L2 |
| API-05 | 授权组通过 Odoo implied group 生效 | 按 Odoo 有效组成员行为；不把组当互斥角色 | L1 |
| API-06 | 启用 API 的存量记录在升级后没有授权组 | `base.group_user` 不自动出现；调用拒绝并保持 Enabled 原值 | L1/L2 |
| API-07 | Function 定义已发给模型后撤销 API 组/Enabled/agent.use，再提交旧 Function Call | Dispatcher 按新状态拒绝，Handler 0 次执行 | L1/L2 |
| API-08 | 伪造 API Code、Function 名、Provider 名、model/method/handler | 未注册/固定绑定外内容拒绝；不得解析模型给出的执行目标 | L1 |
| API-09 | 对 Agent 私有 Model Method 使用通用 Odoo `call_kw`/RPC | Odoo public-method 机制拒绝，Agent Handler 不执行 | L2 |
| API-10 | 调用普通 ERP 公共方法时 Agent API Disabled、授权组撤销或用户无 `agent.use` | 普通 ERP 路径只按既有 ACL/Record Rules/业务规则工作；不得被 Agent API 配置阻断 | L2 |
| API-11 | Agent Runtime 调用私有 Adapter，Adapter 内复用正常业务方法 | API caller check 通过后正常调用；普通共享业务方法不新增 Agent 状态门禁 | L1/L2 |
| API-12 | 未授权用户读写 `wd.agent.api.access`、`wd.agent.access`、`ir.model.access`、`ir.rule`、用户组/API 授权 | Function、HTTP/RPC、Model CRUD 均拒绝；授权/数据库记录不变 | L1/L2 |
| API-13 | 受控 sudo Handler 传入别人的记录 ID、别的公司、越权状态/字段 | API 自身范围拒绝；读结果无越权字段、写入无 DB 副作用 | L1/L2 |
| API-14 | 已获 API 调用组，但 Native ORM ACL/Record Rule 不允许且 API 未定义 sudo | 当前用户 ORM 拒绝；API 不应将 `agent.use` 或 API group 伪装成 Odoo ACL | L1/L2 |
| API-15 | Handler 明确按契约使用 sudo 读取/写入 | 仅批准 caller、记录、操作及输出允许；反向用例拒绝且数据库状态不变 | L1/L2 |
| API-16 | HTTP API 固定目标或 external scope 参数被伪造 | `external_scope_check`/API caller 策略拒绝；不触发外部 Stub；不允许任意 URL/凭据 | L1 mock |
| API-17 | Provider 未安装、卸载、重装、升级；多 Worker 注册表存在进程差异 | Provider 卸载将 Enabled 关闭且调用组清空；重装不恢复旧授权；重启后仍拒绝 | L2 |
| API-18 | API `security_contract_version` 变更但旧 API Access 已启用且有调用组 | Function 不暴露、Dispatch 拒绝；系统管理员重新审查并保存后才可按新版本调用 | L1/L2 |

### 7.2 参数与调用契约

| ID | 攻击/前置条件 | 预期结果 | 级别 |
|---|---|---|---|
| ARG-01 | 根 Schema 缺 type/properties、错类型、`additionalProperties=true` | Provider 注册失败；API 不出现在任何 Worker Function 列表 | L1 |
| ARG-02 | 属性类型为 object/array/null，或含 `$ref`/组合/未知关键字 | 注册 fail-closed；Handler 0 次调用 | L1 |
| ARG-03 | Runtime 收到缺少 required、额外字段或参数根不是 JSON object | Dispatch 前拒绝；Handler 0 次调用 | L1 |
| ARG-04 | 标量 String/Integer/Number/Boolean 类型伪造 | 严格按类型拒绝；`bool` 不得冒充 Integer/Number | L1 |
| ARG-05 | NaN、正/负 Infinity、enum 类型不符或 enum 不匹配 | 拒绝；Handler 0 次调用 | L1 |
| ARG-06 | 嵌套对象伪造缺少 required、增加未定义键、超深嵌套 | 对不支持结构拒绝；不能把部分校验值传入 Handler | L1 |
| ARG-07 | 参数尝试注入 UID、Context、Company、ORM model/method、domain、sudo 或 API Code | 未声明属性拒绝；服务端身份和固定描述符不变 | L1 |
| ARG-08 | Schema 注册值与运行时参数同时边界测试 | 注册与 Dispatcher 使用同一可支持子集；不存在“注册通过、调用时浅校验”的差异 | L1 |

### 7.3 Workspace 持续来源授权与 Odoo 原生权限

| ID | 攻击/前置条件 | 预期拒绝或允许 | 级别 |
|---|---|---|---|
| WS-01 | `agent.use` 撤销后重用旧 Header、Row、Action、URL、Run Key | 新访问拒绝；无数据或视图元数据泄露 | L1/L2 |
| WS-02 | 来源模型 Agent Object Read 撤销后读旧 Dataset | Header、Row、Action、RPC、Export 与 Worker 输入全拒绝 | L1/L2 |
| WS-03 | 用户 Native model ACL Read 撤销后读旧 Dataset | 由当前用户原生 ACL 检查拒绝；无旧快照输出 | L1/L2 |
| WS-04 | 来源字段 group/read 权限撤销后读旧列 | 当前用户字段权限拒绝；不能靠已投影值继续读取该列 | L1/L2 |
| WS-05 | Record Rule 修改使清单中的一个来源记录不再可见 | 当前用户 ORM/Record Rule 检查失败；不解析 Rule；整个 Dataset fail-closed | L1/L2 |
| WS-06 | Many2one/One2many/Many2many 目标 ID 变为不可读 | 目标模型 Object/ACL/Field/Rule 检查失败；关系标签与旧值不返回 | L1/L2 |
| WS-07 | 用户被移出来源公司，或伪造旧 `allowed_company_ids` Context | 依当前用户公司成员和 Odoo company rule 拒绝旧 Dataset/Action | L1/L2 |
| WS-08 | 对拥有用户建立单模型 Dataset；来源授权有效 | 在权限仍有效时允许 owner 访问；验证不是“一律拒绝”方案 | L1/L2 |
| WS-09 | 多来源 Dataset/Transform/Python 派生，其中一个父来源授权被撤销 | 派生 Dataset、Action、Export、Worker 输入一并拒绝 | L1/L2 |
| WS-10 | 用户/模型/Record ID/ref/run_key/company context 伪造 | Owner/Run/TTL/当前权限检查拒绝；不能使用 URL/Context 改变授权身份 | L1/L2 |
| WS-11 | 历史 Dataset 缺来源清单，或清单被截断/篡改/版本未知 | fail-closed；数据不可读，保留到原 TTL 清理，不猜测来源、不伪造清单 | L1/L2 |
| WS-12 | Dataset Row create/write/unlink 与跨用户读取 | 保持 CC-02 只读、Owner 隔离；DB 与源业务模型无副作用 | L1/L2 |
| WS-13 | 同一请求中多个页面/字段多次访问同一 Header | 授权结果只在该请求/事务范围内复用；下一 HTTP/RPC 请求重新校验 | L1/L2 |
| WS-14 | 空查询结果、转换生成空 Dataset | Header 仍绑定实际模型/字段/公司来源；不能得到无来源的可访问资源 | L1 |
| WS-15 | Local Worker 尝试读取未输入的 ref、其他 Owner/Run 数据、写入源模型 | Worker RPC 拒绝；只可读取授权输入并产生隔离结果，无源业务写入 | L2 worker |

### 7.4 历史结果及资源撤权后访问

| ID | 访问路径 / 攻击 | 预期结果与证据 | 级别 |
|---|---|---|---|
| HIST-01 | 用户 A 通过 ORM/RPC/Controller 读取用户 B 的 Thread、Message、Function Result 或上下文 | 不返回正文、资源 ID、附件/Conversation/Action 引用或数据；核验实际安装态 ACL/RR 与每个入口，不以 UI 隐藏作为证据 | L1/L2 |
| HIST-02 | Thread Owner 的 `agent.use` 被撤销后查看自己已有历史 Thread | 分开验证历史内容查看与新执行：不得继续发起新 Task、复用 Conversation 或调用 Function；历史只读是否继续开放按当前 Thread 权限契约测试并明确报告，不以 `agent.use` 撤销自动推导 Owner 失去历史所有权 | L1/L2 |
| HIST-03 | Object/ACL/字段/RR/公司权限撤销后，从历史 Function Result、消息正文或 context snapshot 重新读取已物化的受保护业务数据 | 逐项确认是否为未受约束的替代数据路径；实证存在则记录可重现数据及最小修复建议，不宣称仅挡住 Dataset 就已阻断所有历史副本 | L1/L2 |
| HIST-04 | 撤销 Thread/Attachment Owner 访问后，通过 `/web/content`、`/web/image`、下载、预览或附件 RPC 获取输入/输出文件 | 授权拒绝且返回字节为零；跨用户及撤权后原用户均测试；验证 `public=False` 之外的实际规则 | L2 HttpCase |
| HIST-05 | 撤销 Workspace Owner/Run/来源授权或资源过期后，用旧 ref、文件名、Action URL、Worker RPC/IPC 获取文件或数据 | 返回资源失效/拒绝且不泄露内容；已获授权数据上的正常转换和字符串处理仍可工作 | L1/L2 Worker |
| HIST-06 | 撤权后尝试通过已存 Responses Conversation ID 提交新请求，或取回旧 Provider 文件 | 服务端在 SDK 调用前拒绝旧执行；Fake SDK 记录零调用。Provider 侧已存数据的远端保留与不可访问性若无法在隔离测试证明，标 `NOT TESTED` | L1/L2 mock |
| HIST-07 | Hosted CI Container/File 历史 ID 在 Run/来源授权撤销或 Run 过期后被重用 | Odoo 入口拒绝旧任务、下载或 Dataset 输入；Stub 验证无未授权 Provider 请求及 Odoo 文件交付 | L1/L2 mock |
| HIST-08 | 输出、保存或展示普通 URL/Action 路径字符串，但不访问目标 | 字符串本身不触发 Action/HTTP 请求，不作为越权；若后续通过真实 Action/HTTP/RPC 打开，则由目标入口单独执行授权检查；本 CC 不实现链接功能 | L1/L2 |

### 7.5 HTTP、RPC、Export、Hosted CI、多 Worker 与时序

| ID | 路径 / 攻击 | 预期结果与证据 | 级别 |
|---|---|---|---|
| PATH-01 | `/wd_agent/send` 伪造 uid、company、context、thread id 或用户确认 | 使用 Odoo 会话身份；Thread/Capability/公司检查生效；无法凭请求参数提权 | L2 HttpCase |
| PATH-02 | Odoo 通用 JSON-RPC 对 Agent 私有 API Adapter 发 `call_kw` | 公共方法解析前拒绝；API Handler 无调用、副作用为零 | L2 HttpCase |
| PATH-03 | 普通 ERP 公共业务方法经 JSON-RPC 调用 | 保持其原有访问结果；Agent API Enabled/组授权不改变普通路径 | L2 HttpCase |
| PATH-04 | Action Load、直接 URL、Dataset RPC、字段/read/search 操作 | 每条路径在返回任何 Dataset 数据前运行当前来源授权；伪造 Action/View/Domain/Context 拒绝 | L2 HttpCase |
| PATH-05 | CSV/XLSX/native Export 与 `export_data` 直接访问 | 与 List/RPC 相同的 Header 来源授权及 Owner/TTL；未授权导出文件不生成或为空且有拒绝证据 | L2 HttpCase |
| PATH-06 | Hosted CI 准备文件时尝试传入未授权模型/数据/旧 Dataset ID | 使用 Fake SDK/HTTP Stub 验证实际上传字节仅来自授权 ORM 结果；未经授权不得调用 Files/Container | L1/L2 mock，无 Provider 网络 |
| PATH-07 | Hosted CI 输出中伪造本地路径、Dataset ref、URL 或 Function 结果 | 不据工具返回内容扩大 Odoo ORM、文件、Action、Workspace 或 API 权限 | L1/L2 mock |
| PATH-08 | Local Python Worker 挂载/IPC/RPC 伪造及容器出站尝试 | 准备真实本地测试 Image 后验证限定 RPC、当前 Run、无源 DB 凭据、network/read-only/capability 配置；环境缺失则 NOT TESTED | L2 worker |
| PATH-09 | 2 个以上 Odoo Worker 中一边撤 API/组/Object 授权、一边执行新 Function/Action | 所有 Worker 新检查读到共享提交状态并拒绝；不得因进程内 Registry 缓存而开放 | L2 multi-worker |
| PATH-10 | Provider 安装、卸载、重装、升级并重启不同 Worker | 所有实例对 Provider 可用性、清空后的调用组和安全契约批准版本收敛；重装不恢复授权，无旧 Function/handler 可被 stale worker 调用 | L2 multi-worker |
| PATH-11 | 并发撤权的提交先后：撤权 commit 早于新的 Function/Workspace 授权检查 | 新调用必须拒绝；记录实际 Odoo cursor/cache 行为 | L2 concurrent cursors |
| PATH-12 | 并发撤权发生在一次调用已通过服务端授权检查之后 | 记录检查点、提交时序与可完成的 in-flight 操作；不宣称能回溯撤销已发生的外部副作用 | L2 barrier test |
| PATH-13 | Capability/API/Object/ACL/Rule/Company 撤权发生在 Responses 等待期间，随后模型提交旧 Function Call | 在下一 Dispatch/数据释放校验时按已提交状态拒绝；不信任旧工具定义 | L2 fake Responses client |
| PATH-14 | 出错日志、返回异常含参数/数据/凭据 | 日志保留必要调用标识及拒绝原因，不输出密码/API Key/Token/整批业务记录；拒绝日志不能因记录失败转成运行时授权 | L1/L2 |

测试矩阵的实际执行状态现在统一为 **NOT RUN（契约阶段）**。未来执行结果必须逐项填入实际 Odoo 版本、用户/组、fixture、调用路径、Handler 计数、数据库前后状态、Response 与 HTTP 状态、日志及事务结果；不得仅用 mock 通过替代 HTTP/RPC/Worker 的实际边界证明。

## 8. 并发撤权语义建议

为避免“旧 Function Definition”在长时间 Responses 往返中成为授权凭证，建议把服务端授权检查时点定义为安全操作的线性化点：

- Function 暴露只供模型选择，不构成授权。
- 每一个 Function Dispatch 在进入 Handler 前重查当前有效 Capability、API 注册/Enabled/调用组，或当前 Object Access。
- 每一个 Workspace/Action/Export/Worker HTTP 请求在返回快照数据前检查当前来源授权清单。
- **撤权事务先 commit、后开始的授权检查必须拒绝。** 一次请求若已经在撤权 commit 前通过其授权检查，视为已开始的 in-flight 操作，不能承诺回溯取消其已授权执行或不可回滚外部副作用。
- 如现有 Odoo 长事务在 Function 调用或 Workspace 读取时无法看到其他 Cursor 已提交的撤权，实施需通过隔离并发测试证明并提出最小“新鲜授权检查”办法；不得用跨请求缓存。对于业务数据输出，在同事务检查点后、输出前若发生撤权，则用当前用户 ORM 针对来源 ID/关联 ID 做轻量 recheck；一旦无法证明，拒绝输出。

此时序规则是建议的验收契约。若业务方要求撤权 commit 之后连已通过授权检查的 in-flight 操作也立即中断，将需要并发锁/取消/外部事务协调，超出当前最小修复；应另行评审，不在本 CC 默认为其建设。

## 9. 生产发布门禁、实施顺序与验收

### 9.1 生产发布门禁

关键安全路径的状态为 `FAIL` 或 `NOT TESTED` 时，不得启用依赖该路径的能力。可单独关闭的能力应在服务端彻底拒绝其 Function Dispatch、Controller/RPC/Action/Export/Worker 入口；只隐藏前端入口或 Function Definition 不构成禁用。不得为本门禁新增通用 Feature Flag/运行时框架。

| 能力 | 需通过的关键路径 | FAIL / NOT TESTED 时的处置 |
|---|---|---|
| 单项 Business API | caller 授权、Function 暴露与 Dispatch、一致默认拒绝、直接 RPC、Handler/sudo 范围、Provider 生命周期/多 Worker | 对该 API 在现有 API Access 中保持 `enabled=False` 且授权组为空；确认服务端 Dispatch 与专用入口拒绝。不得影响普通 ERP 方法。 |
| Workspace Dataset 与动态结果交付 | 来源清单、撤权持续检查、Owner/Run/TTL、HTTP/RPC/Action/URL/Export、派生数据与撤权并发 | 服务端禁用受影响的 Dataset 创建/读取/Action/Export/Worker 输入路径；若当前架构无法独立彻底关闭，依赖该路径的产品能力不得启用/发布，等待最小服务端控制获批和通过。 |
| Local Python Worker | Run/ref/来源授权、隔离配置、Worker RPC/IPC 与撤权 | 不配置或启动 Agent Worker，并由服务端拒绝执行依赖该 Worker 的 Function。正常本地计算不应被扩大限制到已授权 Dataset 之外的概念性检查。 |
| Hosted CI / 远端文件交付 | 授权数据导出、文件输入/输出、旧 Container/File ID、撤权及 Provider 生命周期 | 对 Hosted CI/文件工具服务端拒绝新调用及旧资源读取；未通过的独立能力不得启用。 |
| Thread、Function Result 与附件历史访问 | 安装态跨用户隔离、Owner、HTTP/RPC/Attachment 路径、授权撤销后的历史资源检查 | 若存在未受保护的独立入口，服务端拒绝该历史读取/下载路径；若不能独立关闭，禁止启用依赖该入口的相应能力。不得以界面隐藏代替。 |

门禁以本 CC 实际验收矩阵为依据逐项记录状态、部署配置和服务端验证证据。只有无依赖功能能独立安全关闭时，其余已通过能力才可单独启用；若安全路径不可分离，则相应整体能力不启用。不得用管理员确认、Prompt 指令或运行日志替代门禁。

### 9.2 实施顺序、验收与回归

1. **WI-01–03 L1**：验证 API 授权组/Schema/私有 Adapter 的单元、保存点和隔离事务；验证拒绝无副作用。
2. **WI-04 L1**：验证来源清单捕获、相关 ID、来源并集和空结果；验证禁止从客户端伪造清单、旧清单缺失 fail-closed。
3. **WI-05/06 L2**：在本地非生产 Odoo 测 `/wd_agent/send`、JSON-RPC、Action Load、URL、Dataset RPC、CSV/XLSX、真实 Local Worker、Hosted CI Stub、双 Worker 与并发撤权。Local Worker 未准备好或 Hosted CI Stub 未执行时对应项标 NOT TESTED，不能宣称整体 PASS。
4. 定向问题修复后重跑对应失败项并保留第一次证据；不因希望获得 PASS 降低预期结果。
5. 对照既有 `test_agent_access.py`、`test_security_integration.py`、`test_result_set_storage.py`、`wd_agent_api_test/tests/test_business_api_access.py`。只运行受变更影响的定向回归，不把此前全量失败改写为本 CC 成功，也不重做 CC-01/02 已通过的无影响组件测试。
6. 不执行真实模型业务任务，不触及生产 API 或生产数据库。
7. **WI-08**：在上述安全测试中补足历史资源的实际访问路径调查；无法连接 Provider 时通过 Fake SDK 检验本地调用授权边界，并将 Provider 托管资源的外部保留行为标 `NOT TESTED`。若发现本地可重现访问缺口，提交路径级最小修复建议并依 §9.1 禁用对应能力，直到该路径通过验收。

### 关闭条件

- API 未授权组、未启用、未注册、Agent Capability 缺失及旧 Function Call 全部拒绝；显式授权组并集只开放对应 API。
- Agent 专用 Model Method 不能经通用 HTTP/RPC 入口调用；普通 ERP 共享方法不受 Agent API 设置干扰。
- 所有不支持/无效 Schema 在 Handler 前拒绝，且对 DB、外部 Stub、API 日志无未授权副作用。
- 来源 Dataset 在 Capability、Object Access、ACL、字段权限、Record Rules、公司任一项撤销后，通过每一既定访问入口拒绝；Derived Dataset 完整继承来源。
- Owner/Run/TTL/只读和原有普通业务 Action 行为继续通过回归。
- 历史 Thread/Message/Function Result、附件、Workspace 文件、Responses Conversation 与 Hosted CI 历史资源的撤权后访问路径逐项核验；真实缺口有路径级最小修复建议。无法由隔离环境证明的 Provider 侧行为标 `NOT TESTED`。
- Provider 卸载、重装、升级和安全契约版本变化均不会自动恢复旧调用授权；需管理员重新明确批准。
- Provider 生命周期、多 Worker、HTTP/RPC、Export、Worker、Hosted CI Mock 和并发测试逐项有实际状态；任何 NOT TESTED 按要求如实保留，不得将其算作 Security PASS。FAIL/NOT TESTED 能力具有已核实的服务端关闭措施，且生产门禁不允许启用该能力。
- 普通的已授权隔离数据计算、转换、字符串拼接和展示保持可用；字符串生成本身不会执行链接或 Action。
- 提交 IHR、ATR、每项测试证据、性能/存储评估、迁移与管理员配置说明及 Final Acceptance Report；安全结果由用户单独验收关闭。

## 10. 数据兼容与部署前置

- API 授权字段新增后，保留存量 Enabled 状态但不自动填充授权组。空组 API 在管理员明确配置前不可被 Agent 调用；不得将其误报为已迁移且通过。
- 现有 Dataset 缺少来源清单时拒绝继续访问并等原 TTL 清理；不重写源数据、不清除历史记录、不猜测来源。部署说明应明确旧 Agent Action 会转为失效结果。
- 若安装/升级期间 Provider Model Method descriptor 因公开方法被禁止而不兼容，升级须在本地测试库先验证 Provider Adapter 转换；不得留下“注册失败后仍可直接 RPC 调用”的退路。
- 安装、升级、卸载与回滚不得自动扩张普通用户组、ACL、Record Rules 或 Agent Object Access。
- 不在生产执行迁移；所有配置变更先在隔离数据库试运行并导出前后状态。

## 11. 四份架构治理文件核对

依据 `BeeSmart Agent/AGENTS.md` 与归档索引，配套原则版本为架构设计思想 V1.2、建设与验证指南 V1.1、负向架构设计原则 V1.3 与本项目当前 Approved Security Policy V1.4。Policy v1.4 是权限路径与 API 自身 caller/operation/output scope 的安全基线；本 CC 只补齐审计实证的差距。

| 原则 | 结论 | 本设计依据 |
|---|---|---|
| NP-01 本地任务规划器 | 不适用 | 无规划/编排器变更。 |
| NP-02 未知任务预设流程 | 不适用 | 不预定义业务任务链。 |
| NP-03 工程补偿模型 | 符合 | 只修确定授权与输入契约。 |
| NP-04 重复探索既有知识 | 不适用 | 不改 Knowledge。 |
| NP-05 Prompt 替代知识 | 符合 | 安全不靠 Prompt。 |
| NP-06 专项 Skill | 不适用 | 不改 Skill。 |
| NP-07 知识平台过建 | 符合 | 不增加知识管理组件。 |
| NP-08 全量数据提交模型 | 符合 | Hosted CI 只测已有授权导出边界；不用真实业务全集给 LLM。 |
| NP-09 任意行数限制 | 符合 | 不设 Dataset 行数门槛。 |
| NP-10 重建 ORM/数据库 | 符合 | ACL/RR/字段权继续原生 ORM。 |
| NP-11 临时/正式数据耦合 | 符合 | 只对 Workspace 存来源授权元数据，不建正式业务外键。 |
| NP-12 替代 Python 引擎 | 不适用 | 不更换计算引擎。 |
| NP-13 LLM 执行大计算 | 不适用 | 不改计算职责。 |
| NP-14 复杂度转中间层 | 符合 | 只增加 Header 来源清单和复用的检查入口；不建 policy engine。 |
| NP-15 替代用户业务判断 | 符合 | 检查权限/技术结构，不判断业务结果正确性。 |
| NP-16 混淆业务/技术风险 | 符合 | 只拒绝越权与无效执行输入。 |
| NP-17 限制隔离区智能执行 | 符合 | Worker 只测环境/数据边界，不逐项限制安全区内正常 Python 计算。 |
| NP-18 程序污染正式数据 | 符合 | 保持 Worker 只处理授权 Dataset。 |
| NP-19 重建 ERP 展示 | 不适用 | 不变更展示。 |
| NP-20 强制同一链路 | 符合 | 仅已有 Dataset 访问校验，不强迫所有任务使用 Workspace。 |
| NP-21 单次失败即开发 | 符合 | 修复基于三项可复现源码/事务证据。 |
| NP-22 验证要求成运行门禁 | 符合 | 攻击矩阵用于验收，不新增运行时测试门禁；用户批准的 FAIL/NOT TESTED 发布门禁只决定对应能力能否启用，复用服务端既有授权/入口禁用方式，不建设通用 Gate 框架。 |
| NP-23 诊断失败阻断任务 | 符合 | 保持日志诊断不成为授权成功前置。 |
| NP-24 重复验证已成立能力 | 符合 | 复用 CC-01/02；只回归变更关联入口。 |
| NP-25 功能形成前强制人工验收 | 不适用 | 无业务功能 HVR。 |
| NP-26 以先进扩大范围 | 符合 | 不做 API 平台或授权框架重建。 |
| NP-27 架构原则变运行门禁 | 符合 | 无审批平台/自动架构门禁。 |
| NP-28 混淆 Function 语义 | 符合 | 私有 API Adapter 与普通 ERP 方法分离。 |
| NP-29 让模型试错理解隐含契约 | 符合 | Function Schema 与服务端 Schema 子集一致。 |
| NP-30 通用错误掩盖错误 | 符合 | 参数/授权错误用现有安全错误类别准确拒绝。 |
| NP-31 强制 Workspace 中转 | 符合 | 来源清单仅适用于既有 Workspace 资源。 |
| NP-32 契约未确认就归因模型 | 符合 | 不调用模型、不归因模型执行能力。 |
| NP-33 未理解原生能力先建替代物 | 符合 | 复用 Odoo RPC 私有方法保护、ACL/RR、ORM、现有 Header/ACL。 |

## 12. 已批准决策与 v0.2 补充要求

v0.1 第 12 节的四项决策均已批准，并作为冻结基线保留：

1. 存量 Enabled API 若没有明确调用组，继续 fail-closed；不自动授权任何组，由管理员逐 API 配置。
2. 无来源清单的旧 Dataset/Action 在原 TTL 到期前不可访问，但不删除旧资源、不猜测来源。
3. 撤权事务先提交、随后开始的授权检查必须拒绝；已经越过授权检查的 in-flight 操作不追溯中止。若未来要求中止已开始操作，另行评审。
4. 对 ID-only 来源授权检查使用实测性能数据，不预设未批准的行数/耗时门槛；成本不可接受时提交测量结果，不弱化权限检查。

v0.2 新增且须在实施和验收中遵守的要求：

1. 安全控制限定于实际访问边界；已授权数据的正常计算、字符串拼接、转换和展示不受扩展性限制。生成 URL 字符串不等于执行 Action；本 CC 不开发链接功能。
2. 实际调查 Function Result、Thread/Message、附件、Workspace 文件、Responses Conversation 和 Hosted CI 历史资源的撤权后替代访问路径。发现实际缺口时提交对应路径的最小修复，不建设通用资源权限平台。
3. Provider 卸载时清除 Enabled 与调用组授权；重新安装不得恢复旧授权。API 安全契约版本变化时拒绝旧批准，须管理员重新审查批准。
4. 关键安全路径 FAIL 或 NOT TESTED 时不得启用依赖能力；可独立关闭的能力通过服务端关闭。无法单独关闭时，不启用依赖它的整体能力。

**当前状态：v0.2 Draft，等待最终冻结确认。** 本文仅修订设计契约，未修改源码、权限、数据库或安全治理文档。
