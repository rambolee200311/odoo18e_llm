# 通用 Business API → Local Data Workspace 数据交付设计草稿 v0.1

状态：**Draft，待评审**  
范围：为任意已注册 Business API 提供可选的完整结果 Dataset 交付；不针对历史库存 API 硬编码，不改其入参或业务计算，不新增专用报表 Function。本稿是源码调研和架构方案，不授权实现。

## 1. 摘要

现有 Business API Dispatcher 将 Handler 的完整 JSON 返回值作为 Function 输出交回模型；现有 Local Data Workspace 只由 Odoo ORM 查询路径生成 Dataset。两条路径尚未连接。因此大结果会进入模型上下文，而 `execute_local_script` / `create_dataset_view` 无法取得 Business API 完整返回结果。

建议在现有 Registry 为 API 提供向后兼容的 **Direct / Dataset** 交付模式：Direct 保持当前原样；Dataset 将完整、通过 Schema 验证的业务返回值留在 Odoo，完整物化为当前 Run 的 Dataset，仅向模型返回引用、结构、行数和安全的查询摘要。实现前必须先解决来源授权凭据问题：不能把业务 API 结果标成不含业务来源的 `internal` Dataset，也不能仅凭一份 JSON 猜出 API 实际访问过的业务记录和字段。

## 2. 源码确认的现状

### 2.1 Business API 返回路径

- [`business_api_registry_model.py`](../../../wd_agent/models/business_api_registry_model.py) 的 `_dispatch_function()` 先 fresh 检查当前 `agent.use`、Registry 启用状态、绑定、参数契约，再调用 `_agent_api_*` Handler；结果 JSON 序列化后按注册 Output Schema 校验。
- [`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py) 的 Business API 分支直接返回 Dispatcher 结果。Runtime 将 Function output JSON 放入下一次 Responses 输入，因此完整明细当前会送入模型上下文。
- 启用 API 的 Function descriptor 当前公开 Function Name、Description、Usage Instructions、Input Schema 及 Output Schema。并没有通用 API result_ref。

### 2.2 Local Data Workspace 路径

- `search_records(result_mode="local", columns=...)` 在 Odoo 中以当前用户 ORM 查询，并完整投影写入 `wd.agent.result.set` / `wd.agent.result.row`；按分页物化，失败在 savepoint 内回滚，成功返回 `result_ref`、Schema、行数及技术摘要。
- Result Header 已保存 `owner_id`、`run_key`、活动公司、Schema、TTL、生成资源及 `authorization_manifest_json`。内部结果行有独立 typed slots；当前支持 `char`、`integer`、`float`、`date`、`datetime`、`boolean`，最多 32 列，每批最多 500 行。
- `transform_result` 可以筛选、基本数值计算和排序；不支持 Join、Union、聚合或日期比较。`execute_local_script` 可对当前任务已授权 Dataset 作通用 Python 处理，分页读取、批量写新 Dataset，不向模型返回完整行。`create_dataset_view` 消费完整 Dataset `result_ref` 生成只读 List View。
- Result Set 的每次读会重新核验 Workspace 开关、当前用户 `agent.use`、用户与活动公司范围、Agent Object Access、Odoo ACL、字段权限、Record Rules 及来源记录当前可见性。

### 2.3 结构性授权缺口

ORM 查询路径能够记录精确来源模型、record IDs、field paths 和关系边，并在 Dataset 读取时重新核验权限。Business API JSON 结果不自带这类可信来源信息；Dispatcher 也不能仅由输出值逆推出 Handler 访问过哪些记录、字段、关系和公司。

直接用 `_create_internal()` 默认的 `kind=internal` manifest 存业务行会被现有校验明确拒绝（internal Dataset 不得带业务模型来源）；伪造空 manifest 或仅从输出中的 Odoo ID 猜来源会破坏既有授权语义。因此来源证明是 Dataset 模式实现前的阻塞设计项，不是可省略的 metadata 字段。

## 3. 建议的一般交付契约

### 3.1 模式

Registry 增加简单字段 `result_delivery_mode`：

| 模式 | 行为 | 兼容性 |
|---|---|---|
| `direct` | 保持当前流程：校验完整 JSON，完整结果回到模型 Function output | 默认值，全部旧 API 无行为变化 |
| `dataset` | 校验完整 JSON，服务端将明细全量物化 Dataset；Function output 返回 `result_ref`、公开 Schema、行数/页数与必要摘要 | 仅管理员明确配置并启用后使用 |

不新增面向 LLM 的专用 Dataset Function，也不使 API Handler 直接管理 Workspace。Dataset 创建及后续通用读取/转换/视图仍走现有 Runtime 和 Workspace 服务。

### 3.2 明细数组选择

以注册 Output Schema 为准，不依据真实返回结果启发式地猜测哪一个数组是明细：

1. Dataset 模式必须配置一个 JSON Pointer（例如 `/rows`）指向唯一的 `array<object>`；根返回值为数组时可使用空 Pointer。
2. 配置保存时解析本地 `$ref` 并验证 Pointer 与 Schema 类型；不能解析、指向多个/非对象明细或缺少路径时拒绝启用 Dataset 模式。
3. API 调用后先对整个 JSON 结果做 Output Schema 校验，再按 Pointer 取全量对象列表。所有结果 metadata 和行项目仍由 API 的完整 Schema 描述。
4. v1 不静默截断、不抽样、不遗漏有业务含义的嵌套数组；如果明细行存在多层不规则数组，应暂不支持该 API Dataset 模式，或另行评审多 Dataset/子表的通用表达。

### 3.3 列投影及数据类型

- 将每个明细对象递归展开为稳定的点分路径列，例如 `product.name`、`location.name`。标量对象叶节点映射到现有 Workspace typed slots；每列保存稳定 key、显示标签、逻辑类型及来源 JSON Pointer。
- Dataset Schema/列上限、空值及类型边界必须显式验证。当前 boolean slot 无法区分 nullable `null` 与 `false`；若输出 schema 允许二者，Dataset 模式必须拒绝该投影，或先经独立评审扩充存储表达，不能悄悄把 null 写成 false。
- 列数超限、对象字段在行间不一致、混合类型、未支持标量、嵌套数组或转换异常时，整个 Dataset 失败并回滚，不能返回部分数据。相同字段类型应由声明 Schema 决定，不能按首行推断。
- 输出 JSON 中不属于明细的根级数据（例如 `as_of_date`、`timezone`、`row_count`、`warnings`）作为安全 metadata 返回给模型或写入 Dataset metadata 的候选设计；是否允许包含业务敏感明细 warning，需由评审决定。不可复制成 LLM 大段上下文。

### 3.4 原子性及完整性

1. 执行已有 fresh API 授权与参数校验。
2. 在 Dispatcher 当前 Handler savepoint 语义内运行 API 并序列化 JSON。
3. 全量校验 Output Schema。
4. 建立当前用户/Run 的 Dataset Header 和可信授权 manifest；严格完整分页写入 typed rows；校验最终计数与明细数组长度一致。
5. 任意一步失败，回滚 Header 和所有行，不返回可用 `result_ref`；成功后 Function output 仅含 result_ref、Schema、行数、页数和有界摘要。

容量限制应基于已存在的 Odoo request/runtime 预算并作失败关闭，不允许悄悄截断为“完整 Dataset”。具体最大行数/字节数需评审和测量后再定，当前源码没有为 Business API Dataset 设定上限。

## 4. 来源、查询条件与授权信息

需由评审选择一种一般化来源凭据：

### 方案 A（推荐继续评估）：受信任 Handler 返回类型化内部信封

受信任 `_agent_api_*` Handler 仍返回业务 JSON，但可在内部使用类型化 envelope 同时提供 provenance：精确来源模型、记录 IDs、读取字段路径、关系边及公司范围。Dispatcher 仅向 LLM 暴露已验证 JSON；provenance 只进入受保护 Workspace manifest。Handler 声明的来源须由服务端用当前用户 ORM 权限复核，不能由模型或普通 Registry 文本伪造。

优点：可表达 API 的实际查询范围和关系；可复用现有 manifest fresh checks。代价：现有 Adapter 需要逐步提供来源凭据；对通过其他 API/聚合得到且不保留逐行来源的计算结果，必须给出受信任数据处理授权合同，不能伪装成普通 ORM 查询。

### 方案 B：在 Dispatcher 捕获 ORM 读取审计

运行 Handler 期间自动拦截并收集它实际读过的所有模型、行、字段。当前项目没有发现能完整审计 Odoo ORM 每一次读取的通用拦截器。实现成本及对 Odoo ORM/runtime 的侵入较大，当前不建议作为最小方案。

### 来源 metadata 内容

在 Header/manifest 或受保护的既有元数据处至少保存：API Registry ID 与 Code、API 输出 Schema 版本/规范化哈希、规范化安全查询条件（或仅保存经过评审认可的脱敏条件摘要）、owner 用户、Run key、company IDs、生成时间及可信来源明细。需确定 API 被禁用后，已经生成的 Dataset 是否继续按已有源 Odoo 权限检查，还是禁用 API 同时撤销该 Dataset；Registry 启用状态不是当前 Workspace manifest 的权限因子，不能假定禁用会自动撤销历史临时结果。

现有 Workspace 保留独立 TTL 和 Owner/Run 限制；数据 Dataset 不可在原始任务授权失效时仅靠已保存内容继续被读取。

## 5. 复用关系及边界

| 现有能力 | 可复用方式 | 当前缺口 |
|---|---|---|
| Registry / Dispatcher | 保持唯一执行入口、实时检查 enabled、API 参数与返回 Schema | 没有 Direct/Dataset 交付模式及 API 结果保存路径 |
| Result Set / Result Row | 复用 Header、typed slots、TTL、Owner/Run、manifest、批次写入 | 只能存 32 个标量类型列；缺少 API 来源凭据；现有 `_create_internal()` 空 manifest 不可用于业务数据 |
| `execute_local_script` Worker | 输入 API 结果的 Dataset refs 后可分页读取、合并、比较、聚合并输出 Dataset | 当前 Odoo 容器执行 `podman info` 报 `cannot clone: Operation not permitted`；Odoo `wd_agent.worker_image` 未配置，实际 Odoo→Worker 集成未验证 |
| `create_dataset_view` | 直接接收完整 API Dataset 的 `result_ref`，生成 Dataset 只读 List View | 依赖 Workspace 开关和完整可授权 Dataset |
| Office Engine M3 | 复用已有 `export_records` Collector、Data Handoff、Hosted Code Interpreter、Candidate/验收流程的 XLSX 生成机制 | 目前 M3 Collector 从当前用户 ORM 查询重新取数，不接受 `wd.agent.result.set` 的 Dataset ref。需设计复用既有 Export Orchestrator/Collector 的 Dataset 输入源，不另造 Excel 系统 |
| Hosted CI 数据文件交付 | M3 把完整 Collector 载荷作为 `dataset.json` 文件交给 Hosted Code Interpreter，非把完整业务 JSON 放入 prompt 文本 | 这是外部 Provider 文件传输；需沿用既有授权、数据传输和 Candidate 机制，需确认 TV 是否允许此路由 |

本 Docker Odoo 环境的 Worker 限制来自 [`Docker-Odoo-Development-Guide.md`](../../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md) §5。隔离 `worker-test` 探针通过不能替代真实 Odoo→Worker 集成验收，也不授权将 Odoo 服务改为 privileged。

## 6. 建议首版范围

建议采用低侵入顺序，评审后再实施：

1. Registry 提供默认 `direct` 和管理员可选 `dataset`；Dataset 模式配置唯一 JSON Pointer 明细数组路径。
2. 先实现 API 结果 JSON Schema 校验、明确的对象行列投影和全量原子物化；复用 Result Set 的创建、行存储、TTL 及当前 Run 作用域。
3. Dataset 模式必须依赖经评审的类型化可信来源凭据。尚不支持提供可信 provenance 的旧 Handler 仍可使用 Direct；不得因兼容性绕过 manifest。
4. Function 只返回有限元数据与 result_ref；复用现有 Python Worker、Dataset List View。Excel 后续先复用 M3 Export Orchestrator 并为 Dataset 源建立一般入口，确认其 Hosted CI 文件传输边界后实施。
5. Worker 未在 Odoo Docker 实例可执行前，Dataset API 的列表视图可以单独验收；跨类聚合/日期比较和本地脚本任务应标记 BLOCKED，不以 Hosted CI 替代 Local Worker 验收。

此建议保留手工 Registry、AI Analyze、启停和 Dispatcher 安全边界；不增加每个 API 的专用 Function、API Skill 模型、动态 Python 执行、专用 Office 报表 API 或历史库存参数。

## 7. 评审需确定的事项

1. 是否接受 `direct` 为兼容默认、`dataset` 为管理员显式模式。
2. 是否接受单一 JSON Pointer 定位对象明细，v1 对嵌套明细数组/nullable Boolean 等情况失败关闭。
3. 是否采纳类型化 provenance envelope；谁负责给新增 API 提供可信来源，聚合类 API 如何证明行级来源/访问许可。
4. 既有 API 禁用后，已发出的 Dataset 引用是否继续按当前 Odoo 源权限有效，或还须校验 API 仍启用。
5. Registry/API Code、查询条件、用户/Run 和 schema 信息存在哪些既有受保护字段，是否有必要扩充 Result Header 元数据。
6. 允许的全量 Dataset 最大行数、字节数及超限行为。
7. Office Engine M3 是否可以接受当前 Workspace Dataset 为数据源，以及 Hosted CI 文件上传的数据处理授权边界。
8. TV 是否继续要求本机 Docker Odoo 中真实 Odoo→Worker；若要求，当前环境限制如何通过既有项目路线解决。

## 8. 定向验收建议（实施阶段）

- Direct 模式结果和现有调用兼容；模式切换及 Function Schema 描述正确。
- Dataset JSON Pointer 根数组、嵌套对象、局部 `$ref`、缺失路径/多候选/非对象数组、异构结构和不支持类型。
- 输出 Schema 无效、投影错误、批次中途失败均不留下可读的半成品 Header/行。
- 输入明细条数、Dataset row_count、所有分页行完全一致；禁止抽样或静默截断。
- 结果仅返回 result_ref 与有界元数据，不把完整行加入 Responses Function output。
- 可信 provenance 字段和公司范围准确；尝试伪造 manifest、跨用户/跨 Run/跨公司引用均拒绝。
- API 禁用、Provider 卸载、方法失效、用户 Capability/Object Access/ACL/字段权限/Record Rules 撤销后，按评审确定的规则拒绝新调用或 Dataset 读取。
- 多数据集合并、缺失侧补零、数量单位隔离和 List View 复用。
- Docker 中 Odoo→Worker 的真实运行、超时/异常与资源清理；Worker 不获得 ORM、数据库、网络或宿主路径访问。
- Office M3 Dataset 输入、完整 JSON 文件交接、Candidate 追踪、XLSX 与 Workspace row count/计算结果一致。

## 9. 源码位置

- `BeeSmart Agent/wd_agent/models/business_api_registry_model.py`：Registry、运行描述、fresh Dispatcher、Input/Output Schema 验证。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py`：Function descriptor、Business API 执行、Function output、ORM→Dataset、Dataset transforms/views。
- `BeeSmart Agent/wd_agent/models/result_set.py`：Result Header、rows、Owner/Run/TTL、authorization manifest 和读取时授权重检。
- `BeeSmart Agent/wd_agent/models/local_script_executor.py`：Dataset 分页读取、Python Worker 输入输出及派生 manifest。
- `BeeSmart Agent/dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md` §5：本地 Docker Worker 验收证据与阻塞边界。
- `office_engine/office_engine_m3/services/dataset_collector.py`、`data_handoff.py`、`export_orchestrator.py`：现有 M3 数据采集、Hosted CI 文件交付、XLSX Candidate 流程。

