# BeeSmart Agent 技术设计说明书（TDD）v1.0

| 属性 | 内容 |
|---|---|
| 文档编号 | TDD-WD-AGENT-CONSOLIDATED |
| 版本 | v1.0 Frozen |
| 日期 | 2026-12-14 |
| 状态 | 已冻结为 BeeSmart Agent v1.0 技术基线 |
| 对应需求 | [BeeSmart Agent SRS v1.0](BeeSmart-Agent-SRS-v1.0.md) |
| 差异追溯 | [SRS/TDD Gap Analysis](BeeSmart-Agent-SRS-TDD-Gap-Analysis.md) |
| 当前实现基线 | Odoo 18、`wd_agent 18.0.1.0.41`；CC-BSA-KEI-01 实现及文档已纳入关闭提交；正式 Release Tag 尚未创建；源码 `BeeSmart Agent/wd_agent` |
| 早期技术基线 | [TDD v1.0 Frozen](../BeeSmart-Agent-TDD-v1.0.md)，保持历史不变 |

## 1. 目的、适用边界与架构结论

本文说明当前 BeeSmart Agent 源码如何实现合并 SRS 的各项能力，包括模块职责、数据模型、接口、授权、事务边界、执行链和异常处理。它记录现状和已批准的约束，不设计新组件，也不把待验证事项表述成已解决。

BeeSmart Agent 的产品定位为**嵌入 Odoo ERP 的企业级智能业务执行与扩展平台**。当前总体链路：Odoo Web Thread/Composer → `/wd_agent/send` SSE Controller → 当前用户 Odoo Environment 与 `wd.agent.runtime` → OpenAI Responses Conversation/Function Calling → 按需调用 Odoo ORM、Local Data Workspace、Python Worker、Hosted Code Interpreter 或固定 Business API → Odoo Message/原生 Action/私有 Attachment。Usage Ledger 以独立 Cursor 持久化；Pricing、Analytics 和 Budget 读取 Ledger。

原则上保留 Odoo 平台、当前 Runtime、Knowledge Catalog、Workspace、Worker 和原生 View。产品层不新增 BI、通用 ORM/API 执行器、知识引擎、业务验证器、额外权限绑定平台或统一任务工作流。

## 2. 逻辑架构与调用链

```mermaid
flowchart LR
    U[Odoo Agent UI] --> C[/wd_agent/send SSE Controller/]
    C --> RT[wd.agent.runtime]
    C --> DB[(当前 Odoo DB / 用户 Cursor)]
    RT <--> OA[OpenAI Responses API]
    RT --> KM[Knowledge Catalog Resolver / Manifest]
    RT --> ORM[Odoo ORM + Agent Object Access]
    RT --> API[Trusted Business API Registry / Dispatcher]
    RT --> WS[Local Data Workspace]
    WS <--> PY[隔离 Python Worker]
    RT <--> HCI[Hosted Code Interpreter]
    RT --> VG[View Generator / Odoo Action]
    RT --> ATT[私有 ir.attachment]
    RT -.独立 Cursor.-> LEDGER[Usage Ledger]
    LEDGER --> PRICE[Pricing & Cost Snapshots]
    LEDGER --> ANA[Analytics / Budget]
    PRICE --> ANA
```

工具并非所有任务都调用。`search_records` 可直接以 sample 模式返回短结果，也可按 Recordset 或 Local Data Workspace 引用路线工作；单纯读取可以直接交付原生模型视图；需计算时模型才可选择 Worker；文件任务可使用 Hosted CI。运行链不设固定的工具序列或成功门禁。

产品架构按五项核心责任域组织：Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API。下表说明八项产品能力与责任域的关系；Odoo ORM、Responses/Conversation、Function Calling、Local Data Workspace、Python Worker、Hosted Code Interpreter、Odoo Action/Attachment 和 ONLYOFFICE 属于技术执行机制，不与五项产品架构责任域平级，也不新增运行组件。

| 产品能力 | 主要技术落点 | 主要产品架构责任域 |
|---|---|---|
| Agent Runtime | Thread/Message、`wd.agent.runtime`、Responses Conversation、Function 契约 | Intelligent Execution；组合其余责任域。 |
| Knowledge Management（含 Create Private Skill） | Knowledge Document/Version、Resolver、Manifest、Catalog UI/`create_skill` | Knowledge Management；知识内容不授予数据权限。 |
| Security Management | Object Access、Business API Access、Odoo ACL/Record Rules/公司上下文 | Security Management；横向约束直接读取及 API。 |
| Data Access | 当前用户 ORM、Recordset、模型/字段发现、结果投影和引用 | Data Access；职责是按授权发现和读取业务数据。 |
| Intelligent Execution | Responses/Function 路由、Result Set/Row、Local Data Workspace、隔离 Worker、Hosted CI | Intelligent Execution；按任务协调工具和返回路径。 |
| Business API | 可信 Registry、API Enabled、Dispatcher、固定 adapter | Business API；只执行明确注册的扩展，不提供通用 ORM/任意方法调用。 |
| Analytics、Usage 与 Budget | Usage Ledger、Pricing/Cost Snapshot、Analytics、Budget | 横向产品能力，复用 Odoo 原生 ORM 和 UI。 |
| 用户交互及 Office 文件处理 | Odoo OWL/UI、SSE、附件、Provider Files/Hosted CI、ONLYOFFICE 只读预览 | 产品交互与结果交付；ONLYOFFICE 只读预览，不编辑/回写附件。 |

Data Access 的读取路径受 Agent Object Read 与当前用户 Odoo ACL/Record Rules 交集约束。正式业务数据新增、修改、删除和状态变更走已批准的 Business API；该边界不开放通用 ORM CRUD。ONLYOFFICE 集成范围为 Odoo 私有附件的只读预览，源附件不通过该路径编辑或保存回写。

## 3. Odoo 模块与数据模型

### 3.1 Thread、Message 与运行上下文

| 模型/记录 | 主要字段及职责 | 关系与生命周期 |
|---|---|---|
| `wd.agent.thread` | `name`、`title_state`、`user_id`、`company_id`、`active`、`openai_conversation_id`。持有 Odoo 内的会话锚点。 | 当前用户创建时强制写入 owner；与 `wd.agent.message` 一对多，Message 删除时级联。OpenAI Conversation ID 为外部引用。 |
| `wd.agent.message` | `thread_id`、`role`、`body`、`context_snapshot`、`knowledge_mode`、`knowledge_selection_ids`、`knowledge_manifest_json`、附件关系、Response/Model/Usage JSON、`action_url`。 | Odoo 存储对话可见内容、附件与所选知识，不等同完整 Provider Conversation 状态镜像。 |
| `ir.attachment` | 用户输入附件或 Assistant 生成文件，链接至 `wd.agent.message`，`public=False`。 | Odoo 自身 ACL/Record Rules 与附件 access 保护；附件及 Message 生命周期通过现有 Odoo 机制管理。 |
| `openai_conversation_id` | Responses 原生 Conversation ID。 | 正常 Thread 任务和 Create Skill 复用 Thread Conversation；SDK 原生服务保存 Conversation Items。 |

### 3.2 Knowledge Catalog

| 模型 | 关键结构 | 语义 |
|---|---|---|
| `wd.agent.knowledge.document` | `code`、`name`、`kind`、`visibility`、`owner_id`、`shared_user_ids`、`scope`（Description 摘要）、aliases/model hints、source path、当前 Published Version、Mapping/Public Skill 关系。 | 代表一个 Mapping 或 Skill；通过 Odoo 记录规则控制可读/可管理范围。 |
| `wd.agent.knowledge.version` | document、version no、state、`markdown_body`、`content_sha256`、`catalog_snapshot_json`、来源/变更摘要、based-on、发布者/时间、最近激活者/时间。 | Draft 可由用户编辑；发布版本和历史按既有发布/恢复规则维护，不由 Runtime 改写。Metadata snapshot 仅包含 name/scope/aliases/model_hints/active 和 code-based references，不含所有权、共享或权限。旧版本空快照保留兼容。 |
| `wd.agent.knowledge.compare` | Transient 左右版本、diff 文本。 | 只读临时比较记录，不是长期版本管理平台。 |
| `wd.agent.message.knowledge_manifest_json` | Resolver 实际 Document/Version、Hash、选择来源、warnings 与哈希。 | 单条用户 Message 记录本 Run 实际使用知识的可追溯事实。 |

Runtime Resolver 使用当前用户可读取、启用、可发布的目录记录；根据四种 `knowledge_mode` 解析手工/自动选择，加入可用关联 Mapping 和已引用 Public Skill，生成 Manifest。Private Skill 的引用建议不会直接授予目标文档或业务模型访问权限。

#### 3.2.1 所有权、共享、引用和版本解析

- 普通内部用户创建的 Private Skill 固定为 `visibility=private`，owner 为当前用户，code 由系统生成。owner 可维护内容、关联、共享对象及 Draft/发布生命周期；`base.group_system` 可按现有管理规则维护目录。共享对象必须是其他内部用户；Record Rule 使 owner 和共享对象可读，模型方法仅允许 owner/管理员写入、发布、恢复或删除。共享用户只有读取和运行期使用权。
- 当前版本的 `mapping_ids` 与 `public_skill_ids` 在 Publish 时复制到 Version 关联快照。Resolver 按当前用户可读目录过滤 inactive、未发布或不可读引用，并把解析到的 Document/Version/来源写入该 Message 的 Manifest。选择 Skill 时加载其可读公开 Mapping 和 Private Skill 明示引用的一层 Public Skill；这些 Public Skill 的已关联公开 Mapping 可随之加载，但 Public Skill 间不递归引用。
- 新 Message 按当时可读性解析 Document 的 current published version；已发布/历史版本正文不可写，Restore 是将历史版本重新设为当前发布版本。历史 Message/Manifest 保存当时的 version ID、版本号和内容哈希，不因后来发布、恢复或目录变化而改写。Create Skill 从 Thread 重建历史知识时仍受当前目录可读性控制；不可读项记 warning，不使用 sudo 越权读取。
- owner 移除共享对象后，Record Rule 和 Resolver 阻止该用户后续读取、选择和加载该 Private Skill。共享撤销不会删除既存 Thread/Message/Manifest，不改写历史输出，也无法撤回先前已发送给 Provider 的请求上下文；历史 Odoo 记录继续受 Thread/附件原有生命周期和访问控制约束。
- Skill、Mapping、引用及 Manifest 都不是数据授权。它们不提供 Object grant、Odoo ACL/Record Rule、公司范围、API Enabled 或 Business API 自身契约；运行期数据访问仍走 SRS §4 BR-02–BR-06 和 TDD §5 的授权路径。

#### 3.2.2 Knowledge Export & Import

CC-BSA-KEI-01 在现有 Catalog 加入管理员列表动作、Odoo Transient Wizard/Result 行及私有 Attachment 下载，不新增知识服务或 Runtime 组件。Manifest v1 只接受固定字段并以知识 `code` 跨库匹配；Markdown 以稳定包内路径保存并校验 SHA-256，ZIP/JSON/Hash 使用 Python 标准库。

| 模型/路径 | 处理契约 |
|---|---|
| `wd.agent.knowledge.transfer.wizard` | `operation/state` 控制 Export 或 Upload→Preview→Drafts→Done；持有所选记录、上传/导出二进制、文件名、摘要和结果行。模型方法逐次检查 `base.group_system`。 |
| `wd.agent.knowledge.transfer.result` | Transient 单对象结果，显示 code/kind、source version、target version、状态及原因；关闭/清理 Wizard 后不作为长期审计仓库。 |
| Export | 读取当前 Published Version；Skill 沿该版本的 Mapping 关系闭包导出已发布 Public Mapping，按 code 去重；输出 Markdown、manifest、当前源版本号、语义元数据和引用，不输出数据库 Record ID、Private Skill 或共享/授权数据。ZIP 暂存于非公开 Wizard 附件。 |
| Preview | 解析压缩包、固定 manifest schema、路径/重复项/CRC/UTF-8/hash/kind/reference；按 code 分类，不写入 Catalog。相同内容判断比较 Markdown hash、name/description、aliases/model hints、active 和引用；忽略源版本号、导出时间及数据库 ID。 |
| Import Drafts | 先处理 Mapping 再 Skill。目标不存在时创建 Public Document；内容/元数据/引用发生变化时创建 Draft；相同当前发布版本或相同已暂存包 Draft 不重复创建。目标 `version_no` 走现有本地 sequence，来源版本只进入 provenance。当前发布指针仅在显式发布后移动。 |
| Publish/Restore | 通过现有 `action_publish`/`action_restore` 与其锁和事务；发布逐项 savepoint 隔离，Mapping 优先于 Skill。恢复 Skill 的关联 snapshot 不回退所引用 Mapping 的 current pointer。旧版缺少 metadata snapshot 时不回填、不虚构。 |

安全范围：知识包只能由系统管理员操作；wizard ACL 与服务端组检查均为 `base.group_system`。导入导出代码不读写 Private Skill owner/share、ACL、Record Rules、Object Access、API Access 或业务对象。此实现为知识发布的数据搬运路径，不是 Runtime 数据访问授权。

### 3.3 Security 与 Business API

| 模型/组件 | 数据或代码 | 授权语义 |
|---|---|---|
| `wd.agent.access` | 每个 `ir.model` 唯一一行，Read/Create/Write/Unlink/Active。 | 只用于 Agent 直接对象操作；`_check_model_operation` 同时检查 Agent grant 与当前用户 ORM `check_access`，关系值/字段/domain 等专用 helper 补查可见范围。 |
| `wd.agent.api.access` | 注册的 `api_code` 唯一一行及 `enabled`；描述信息从可信 registry 计算，不在数据库存 executor/schema/URL/secret。 | API 调用独立于 Object grants；每次暴露和 dispatch 检查安装 provider、registry 和 Enabled。 |
| `business_api_registry.py` | 可信源码注册 API Code、函数名、固定 type/provider/handler 或 model+method、参数 schema、effects、事务边界及外部范围检查。 | 模型不得输入 executor 或绑定；Registry 不是数据库配置任意执行器。 |
| `wd.agent.runtime` / Dispatcher | 工具声明和 `_execute_tool` 分流；Business API 进入 `_dispatch_function`。 | Direct Data Access 受 Object grant + Odoo ACL/Rules；Business API 受 API Enabled + schema + API 自身 caller/data-scope contract。Dispatcher 不遍历模型 CRUD grant。 |

来源码 `wd_agent_api_test` 有隔离测试注册项；当前仓库未发现生产业务 API 的注册定义。安全 TV/L4 对测试 API 的成功不意味着某个业务 API 已作为生产产品能力提供。

### 3.4 Local Data Workspace 与 View

| 模型/服务 | 结构/职责 | 当前技术边界 |
|---|---|---|
| `wd.agent.result.set` | Header：result_ref、owner、run、company IDs、schema、row count、resource refs、created/expires。 | 临时引用注册；当前生命周期由 30 天 TTL 和清理 Scheduled Action 维护。 |
| `wd.agent.result.row` | Typed Row：逻辑 result_set_id、owner、sequence 和固定类型列。 | 不用 ORM FK 关联业务记录；当前实现具有 32 个逻辑列容量。 |
| `wd.agent.local.script.executor` | Worker 调度及受限 IPC；Worker 通过 `dataset_schema`/`dataset_rows` 分页读，`start_result`/`write_rows`/`finish_result` 生成结果集。 | 执行者没有 Odoo Environment/业务 DB 连接；超时、帧大小、隔离不可用等返回技术错误；输入数据不变。 |
| `wd.agent.view.generator` | 直接业务模型或 Recordset/Dataset 建 Odoo 原生 List/Search View/Window Action；登记到结果 Header。 | View/Action 中对查询/导出/后续 RPC 的 Agent 来源路径继续受专用安全检查；没有独立报表渲染引擎。 |
| Odoo `ir.ui.view`、`ir.actions.act_window` | 原生持久化 UI 资源。 | 通过 owner group/domain 和 Workspace 登记的资源清理，与结果 Header 生命周期相连。 |

Runtime 还支持 sample、内存 Recordset 和 Data Set result_ref；它们是不同类型的工具资源。`transform_result` 只提供当前有限 filter/calculation/sort 兼容能力；通用复杂加工使用生成的普通 Python，不扩展为 DSL。

#### 3.4.1 Action Mapping 与 URL 列

`describe_model` 先按当前用户读取权限返回字段，再从唯一已发布公共 Business Mapping `mapping.navigation_actions` 解析目标模型的 `wd_agent_actions` 条目。条目按模型、场景及现有 Action XML ID 配置；Runtime 不硬编码模型或 Action 清单，也不扫描旧业务 Mapping。解析继续校验 XML ID、Window Action 类型、目标模型、启用状态、Form 和当前用户 groups。Action 元数据不执行 Action，也不授予记录权限。

该探查与 Skill Selection/Knowledge Manifest 无关。用户要求逐条业务记录 URL 时，Runtime 指令和 `describe_model` Function 描述要求按每个目标模型调用 Function，即使 Mapping/Skill 已说明模型和字段。新增 Action 只需更新并发布中央 Mapping。

Dataset `transform_result` 支持受控 `concat`/`format`，输入为标量字面量或先前列引用；URL 作为逻辑类型由 Char 存储，校验安全协议/长度并使用 Odoo 标准 URL widget 显示。Base URL 和 Action ID 仅用于普通 URL 字符串计算，点击记录链接后仍由 Odoo 执行原权限检查。

### 3.5 Usage、Pricing、Spend、Analytics 与 Budget

| 模型/服务 | 主要字段/记录 | 事务/精度/历史 |
|---|---|---|
| `wd.agent.usage.run` | run_id、user/company、thread/message 逻辑引用、task kind/status、usage status、时间/耗时、汇总 token/Function/Hosted CI、Manifest hash、cost status/subtotal。 | Thread/Message 为逻辑 ID，无外键；便于 Message/Thread 删除后保留台账。 |
| `wd.agent.usage.response` | Run、request sequence、start/receive time、requested/actual model、Response ID/status、Token 分类、Function 和 CI 事实、latest cost snapshot。 | 每次 Responses 是独立事实；失败/incomplete/unknown 与任务终态分开。 |
| `wd.agent.usage.ledger` | Abstract service: `_write_independently` 使用 Registry 新 Cursor，以 superuser 写入独立提交 Usage。 | 原 Runtime 主 Cursor 回滚不自动回滚已提交 Usage；写入错误被捕获和记录，不作为任务成功 gate。 |
| `wd.agent.price` | Provider/model/condition/metric、USD rate/divisor、unit、effective dates、source URL、checked_at/by、revision。 | 创建时维护 revision；已有价格禁止 write/unlink；系统管理员手工添加新版本。 |
| `wd.agent.usage.cost.snapshot` 与 `...cost.line` | 每 Response generation/trigger/status/subtotal 和分项数量/价格revision/source/日期/精确金额/CI claim。 | Append-only；每个 Response 唯一 generation；聚合取 latest snapshot。权威数值是 Decimal text；Float 是显示/查询投影。 |
| `wd.agent.usage.ci.session` | Provider 与 container-ref SHA-256，首个使用 Response。 | `(provider, hash)` 唯一，跨 Run container 只 claim 一次。 |
| `wd.agent.usage.cost.service` | Pending/Finalized/缺价重算/补正快照。 | 缺项 `pending_usage` 与 `rate_missing` 分开；输入分类无法安全拆分时不猜测 uncached。 |
| `wd.agent.budget` | user/company/month、USD initial limit、immutable initial creation、关联 adjustments/alerts、current limit/consumed/remaining/cost completeness。 | 用户+公司+month 唯一；初始额度和 identity immutable，后续通过调整追加。 |
| `wd.agent.budget.adjustment` | 预算增减值、原因、actor、created_at。 | Append-only 审计；系统管理员维护。 |
| `wd.agent.budget.alert` | user/month/80或100%、送达状态/时间/错误。 | 每个用户月阈值唯一；历史记录禁止删除，发送错误不阻断任务。 |
| `wd.agent.analytics.service` | 对当前可读的 Usage/Response/Manifest/Budget 做日期/用户/模型/Thread/Run/Skill/version筛选、指标与分组。 | 管理员可看全部，普通内部用户仅本人；Amsterdam 业务日期。 |

OWL Analytics 调用服务端 ORM，原生 Odoo List/Form/Graph/Pivot 提供 drill-down。浏览器输入 user_id/filters 不能扩大服务端用户域。

## 4. 接口与数据契约

### 4.1 Agent HTTP/SSE

- `POST /wd_agent/send`，`auth="user"`、HTTP POST、CSRF 开启。`operation` 为 `send` 或专用 `create_skill`；其他值返回 Invalid operation。
- 正常发送字段包括 `thread_id`、`message`、上传文件、`knowledge_mode`、`knowledge_selection_ids` 与 business context。服务端校验 Thread 当前用户 write 权限、可用 company、选择类型和请求体；输入附件读取后创建 private `ir.attachment`。
- SSE 事件类型包括 accepted、text/tool 状态、message/error、done；Controller 将运行最终状态与前端 busy/持久化/导航状态分开。
- Create Skill 直接由顶部按钮提交 `operation=create_skill`，不作为 Composer 普通文本提示的替代实现。Controller 在运行模型前持久化专用消息；仅在 Draft 保存事务成功后向前端发 `skill_draft` 事件和已保存草稿的 Action。

### 4.2 Responses 与 Functions

- Runtime 从系统设置读取 Provider Key 和模型配置；当前代码默认 `gpt-6-luna`，接受的配置标识为 `gpt-6-luna` 或 `gpt-6-sol`。
- 当前 Python OpenAI SDK client 构造参数包括 `timeout=180`、`max_retries=0`。这记录实现值，不定义新的产品任务额度。
- 线程已有 Conversation ID 时使用原 Conversation；缺失时调用 Responses Conversations API 创建并写回 Thread。
- 每个 Responses 请求将 Runtime 基础指令、当前 Run 解析出的知识块，以及适用时的 Create Skill 专用指令/候选元数据放入顶层 `instructions`。当前用户 Message/文件 ID 和同一 Run 的 Function Call Output 经 `input` 提交；Knowledge Block 不是普通用户提示词。一个 Run 内延续 Function Calling 时保持相同 Conversation、`instructions` 与指令哈希，`input` 接续对应工具输出；下一条用户 Message 在该 Thread Conversation 中发起新 Run，并重新解析其当次知识及 Manifest。
- 遇到终态 `incomplete` 时，Runtime 不自动重试或把未完成 Response 标为成功；记录可识别原因及已知 Usage，尽力保留可用部分文本/可下载附件，将 Run 标记为 `incomplete` 并提示用户。用户发送“继续”或新的后续要求时，它作为新用户 Message 进入同一 Thread/Conversation，由新 Run 继续；这不是原 Response 的透明续写，原记录保持 incomplete。
- 当前 Runtime 的基础工具包括模型发现/描述、`search_records`、`transform_result`、`execute_local_script`、`export_records` 及三个不同语义的 View Function；依配置/上下文可增加 Hosted CI 和可信已启用 API Functions。
- Hosted Code Interpreter Function 使用 Provider `code_interpreter` 并配置 `memory_limit="1g"`。附件可由 `_upload_attachment` 调用 Provider Files API 上传，文件 ID 与本次 Responses 绑定；最终容器文件通过 `container_file_citation` 下载后转 Odoo 附件。
- 普通 Response 由流式 API 读取状态、output、Function calls 与 Usage；Function 输入 JSON 解析失败、schema 不合格、访问拒绝和执行错误经 `_tool_error` 形成安全的工具错误结果，同时 runtime logger 记录 Run/Response/调用序号、参数摘要、状态/耗时及必要异常。

### 4.3 Business API 注册与执行

Registry 的可信源码 descriptor 至少含：`api_code`、`function_name`、name/description、`api_type`、provider module、strict object parameter schema、effects、transaction boundary，以及固定 model/method 或 handler；HTTP 外部 API 必须提供固定外部范围检查。`additionalProperties` 必须为 false。

数据库 `wd.agent.api.access` 仅存 code/enabled，不定义 Function 绑定。每次 dispatch 根据已安装 provider 列表验证可信 registration 和当前 Enabled 状态，再进行参数 schema 验证，进入固定 adapter。`model_method` 和 `orm_service` 沿用 Odoo Cursor Savepoint；错误离开 Savepoint 后转换成 Function 错误。外部 HTTP 副作用不能由 DB Savepoint 回滚。

API 的调用者身份、目标记录/外部对象、允许操作、返回字段/范围、sudo 与副作用审计由各 API 实现契约负责。Dispatcher 不检查关联 Object CRUD grant，API Enabled 检查不得注入共享的普通业务方法中。

### 4.4 Knowledge Manifest

Manifest 以实际 Runtime 解析结果为准，记录 Thread/Message/Run、知识模式、Document/Version ID/code/kind/hash、来源和 warning；内容块由当前已读发布版本构成。知识目录候选仅列当前用户可读的 active/published Public Knowledge 元数据。Service best-effort 将 Manifest 写 Message 和 Runtime log；写入缺失应记录，不得使业务任务自动失败。

### 4.5 Create Skill 数据接口

Create Skill 使用同一 `run_turn` 路径和 `operation="create_skill"`。Runtime 重用 Thread Conversation，重建 Odoo Thread 用户附件和可读历史 Manifest 引用，附加当前可读 Public Skill/Mapping 候选元数据；专用 instructions 要求返回严格结构的 Name、Description、Markdown、Public Skill 与 Mapping 引用候选。此专用操作过滤普通数据 Functions，仅保留有 Thread 附件时所需的 Code Interpreter 工具。

Controller 解析生成结构、在当前用户权限下解析可识别候选，调用 Catalog `_create_generated_private_skill_draft` 创建当前用户 Private Document 与首个 Draft Version。任何无效/不可读候选不成为关系；用户可以通过原生 Private Skill Form 编辑。成功的 Catalog commit 是 `skill_draft` 事件的确认依据；Publish 仍由用户已有操作发起。

## 5. 授权与数据可见范围

| 访问路径 | 必须满足 | 不得推导 |
|---|---|---|
| 直接 ORM/Object | 已提交的 `wd.agent.access` grant 对应 operation；实际当前用户 ORM/RecordRule/field/company path 允许。 | Odoo 管理员可忽略 Agent grant；读一个主模型即自动有任意关联模型权限。 |
| API Function | API 来自已安装可信 Registry；`wd.agent.api.access.enabled=True`；参数 Schema 与固定执行绑定通过；API 自身调用者、操作、数据、输出范围允许。 | 相关模型必须有 Agent Object grant；Enabled 即授权任意记录/sudo；数据库可定义 callable。 |
| API 的普通当前用户 ORM | 上表 + Odoo 真正 ORM 操作自然执行 ACL/Record Rules。 | Dispatcher 的 Object grant bind loop。 |
| API 受控 sudo | 明确业务契约 + API 自身检查 caller、公司/租户和目标集合、可执行操作、所有读取/写入、过滤输出、审计及业务规则。 | API Enabled 可代替业务授权；sudo 读取可不经输出过滤。 |
| API Enabled OFF | Agent API Function/专用入口应拒绝；旧 Function payload 再 dispatch 也需按当前 Enabled 状态拒绝。 | 普通 Odoo 页面、共享 Model Method、RPC/自动化一并关闭。 |
| Knowledge/Private Skill | Catalog owner/share/manager 规则；运行期只解析当前用户有权读取的发布文档。 | 引用 Skill 就得到 Skill 中提及模型的 Odoo/Agent grant。 |
| Local Data Workspace 快照 | 创建快照的 ORM 查询必须当时通过对应 Agent Object Read grant 与当前 Odoo ACL/Record Rules、字段访问、公司上下文。Header 绑定创建用户、Run key、公司 ID、Schema、资源引用和到期时间；Dataset/Row 读取与 Worker RPC 校验当前用户、Run key、允许的 result_refs 和未过期状态。已合法物化的快照按 DEC-01 方案 A，在 30 天 TTL 内可由原所有者继续本地处理或打开结果视图；不逐行重验源 Record Rules，也不建设 lineage。 | 快照不是源业务 ORM 的永久权限；撤销源 grant 会阻止新的源查询和动态业务模型 View 后续读取，但不会回收已生成快照、已发出的文件或已发送的模型上下文。其他用户不能因拿到 result_ref/Action URL 而读取快照。 |
| Usage/Analytics | `base.group_user` 内部身份；当前用户 Usage/Budget 记录读取规则；`base.group_system` 可跨用户运营数据。 | 浏览器自报 user_id 扩大域。 |
| Odoo Attachment/Action | Odoo Attachment/Message/Action owner 和当前用户记录权限，Agent-aware RPC/export 钩子。 | 获得 action URL 或文件引用即自动绕过后续读取授权。 |

Access Control v1.4 是当前批准的 Security Policy；IP-CC-04 的 TV01–TV08、真实 Business API TV 和跨 Worker L4 证据已经通过并归档。本产品 SRS/TDD 不重开这些专项验证。

### 5.1 用户可见数据与 Local Data Workspace 快照生命周期

直接源查询在创建结果快照前，按当前 Odoo 用户执行 Agent Object Read grant、Odoo ACL/Record Rules、字段访问和公司上下文检查；只有该次查询授权返回的行与字段会进入 Local Data Workspace。Result Header 由 Odoo 内部路径建立，绑定 owner、Run key、创建时公司范围、Schema、已登记资源、创建时间和 30 天 TTL。`result_ref` 的读取检查 owner、未过期状态及当前 Run 允许的引用；Worker 只能经父进程 IPC 访问这些显式引用，不持 ORM Environment、数据库连接或业务凭证。

用户批准的 DEC-01 方案 A 表示合法创建后的快照在 TTL 内与源授权变化解耦：原 owner 可以继续本地处理或打开该快照的结果视图；撤销源 Object grant 不回收快照，不逐行重验源 Record Rules，也不增加 lineage。新的源 ORM 查询及动态业务模型 View/Action 读取仍走当前授权。Dataset View 访问的是仅对 owner 开放的 `wd.agent.result.row`，不是源模型重读；其它用户不能凭 result_ref 或 Action URL 访问。30 天到期后新读取拒绝，既有清理任务清除结果行及可安全删除的登记 View/Action。已经下载的文件、已展示结果及已发送到模型的上下文无法由源授权撤销追溯收回。

## 6. 事务边界、生命周期与异常

### 6.1 普通任务 Controller/Runtime

`/wd_agent/send` 捕获登录用户身份和上下文，在单独的 Registry Cursor/Environment 中处理 SSE。Controller 先检查 Thread write/公司及 Budget 提交规则，再写入 User Message 和附件；最终正常 Assistant Message、输出附件和 Action URL 在请求事务完成时一起提交。Runtime Function 创建的 Odoo 数据和结果集使用该任务 Environment/事务；如异常发生于提交前，Controller 的回滚可使这些任务输出不持久化。

Usage Ledger 使用另一 Registry Cursor，逐个状态回调提交。因而业务事务/SSE 中断与 Ledger 有不同的持久化边界：能够写入的 Run/Response Usage 可保留，Task 状态可能成为 failed/interrupted/unknown；它不能证明最终 Assistant Message 或附件已经交付。Worker/HTTP 超时和异常按已记录的具体状态保留，不从缺少文件附件推断唯一根因。

### 6.2 Create Skill

专用入口在模型调用前提交 Create Skill 操作 Message；运行中 Usage 单独提交。生成结果验证和 Draft Document/Version 的写入使用当前用户权限，草稿和初始关联在其 Catalog 事务内成功后才发送 `skill_draft`。模型 incomplete、结构解析失败或 Catalog commit 失败不得伪称创建成功。

2026-12-14 修复后的前端在收到持久化确认后，将刷新/切换 Thread/打开 Form 错误报告为后续 UI 问题，而不是把已保存草稿说成未创建。Thread 业务流程未因此重放，Node 定向行为验证记录在 CPST ATR。

### 6.3 Usage、费用与预算

- Usage Run/Response 通过独立 Cursor 提交；写入失败 catch 后记录诊断，不能作为 Runtime 任务门禁。
- 费用服务按逐 Response 最新输入事实匹配实际模型、计价条件和对应生效价格，生成不可变快照 generation 与价格 line items。修正、价格补齐追加 generation，不覆盖历史。
- 各分项精确值使用 Decimal 计算及权威字符串字段。UI/原生统计字段 Float 只作投影；Analytics 和 Budget 汇总从精确金额来源计算。
- Cache Write 与 Cached Input 都从完整 Input 分类中扣除；未提供必要分类时标记 pending，不重复加到 Input 之外。
- Hosted CI Session 以唯一 container hash claim 去重。未知价格为 `rate_missing`，没有准确 Usage 为 `pending_usage`，两者不能置 0。
- Budget 以 Europe/Amsterdam 月为周期，USD；初始 budget identity/limit immutable，追加/调整另记 actor/理由。提交检查只作用于新任务：没有预算不限制；已知消费 `>=` 当前限额阻止新提交；已开始任务不终止，实际消费可使余额为负；缺价不作为拒绝理由；管理员调整后剩余 `>0` 恢复。提醒每用户/月/80或100阈值最多一次；结束月历史补价不触发实时提醒。

### 6.4 Business API 与 Worker

Model Method/ORM Service 由现有 Odoo Savepoint 在一次 dispatch 内回滚局部写入；事务外已有外部副作用不假设可逆。Python Worker 从父进程读取当前 run 的结果集页，写新结果集；异常/超时可回滚当前输出，输入不变。Linux Podman/系统配置异常、Sandbox unavailable、IPC 帧超限和子进程超时返回对应 SafeToolExecutionError。不能达到期望隔离时不得落入主 Odoo 进程任意执行。

## 7. Office 文件与附件链路

```mermaid
sequenceDiagram
    participant B as Browser / Odoo Agent UI
    participant C as /wd_agent/send Controller
    participant DB as Odoo Message / ir.attachment
    participant R as Agent Runtime
    participant P as Responses / Files API
    participant CI as Hosted Code Interpreter
    B->>C: POST Thread + user file
    C->>DB: save user Message + private attachment
    C->>R: run_turn
    R->>DB: read authorized input attachment
    R->>P: files.create + Responses file_ids
    P->>CI: model-selected file tool calls
    CI-->>P: response + container file citation
    P-->>R: Response output
    R->>P: retrieve container file bytes
    R->>C: output attachment bytes
    C->>DB: private Assistant attachment + commit
    C-->>B: SSE Message + attachment IDs
```

一般轮次 `_input_attachments` 取当前 Message 附件及 Thread 最新 XLSX；Create Skill 可重新传送 Thread 中当前用户可读附件。只有附件 id/文件在 Provider 请求中出现，不能证明 Hosted CI 准确读取了原附件字节或正确基于其生成工作簿。

OpenAI 文件上传用 `client.files.create(... purpose="user_data")`；Response 输出文件从 `container_file_citation` 按 file_id/container_id 下载，扩展名映射为 MIME 后保存为 Odoo private attachment。支持的附件显示/只读预览复用 Odoo `AttachmentList` 及依赖 `onlyoffice_odoo` 的预览路由，Content endpoint 按附件 Odoo 权限校验。没有独立 Office 引擎或模板正确性验证器。

CPST Thread B 原始模板 Message 附件与本地模板哈希一致，Runtime 日志显示请求带 file_ids、Hosted CI 有文件名/读取活动，但文件交付重建了布局；日志不含可核对 Provider 文件 ID、`files.create` 正文和 CI 输入字节哈希。故只能记“最终模板保持失败，具体故障层证据不足”，不得把失败归因给已证明的附件上传/Provider/Hosted CI/Excel 程序缺陷，也不得宣称文件路径已端到端通过。

## 8. Runtime 函数/执行接口概览

| Function / interface | 当前契约摘要 | 授权/错误边界 |
|---|---|---|
| `discover_models` | 按业务查询词找模型；实现查询 Registry 元数据并返回候选。 | 使用现有适当受保护 Registry；不将任意模型视为已授权。 |
| `describe_model` | 在当前用户可读模型上返回字段和关联目标；另从已发布 `mapping.navigation_actions` 返回该模型匹配的 Action 元数据。URL 任务要求每个目标模型都调用该 Function，即使 Skill/Mapping 已给出模型信息。 | 保留当前用户 Read 检查；只解析受信 Mapping 声明的 XML ID 并做 Action 有效性及用户 groups 校验；不开放通用 Action 读取。 |
| `search_records` | `sample` 或 `local`；模型、domain、order、字段、列投影、result mode。 | current user ORM + Object grant；sample 的默认/最大页面为 100，local complete mode 稳定分页，无任意 total row cap。 |
| `transform_result` | 对当前本地 Dataset 进行现有筛选、有限四则计算、排序。 | 当前 Run/用户/有效期的引用校验；不支持通用 Join/Union/Aggregate/date DSL。 |
| `execute_local_script` | 一个或多个 Dataset refs + 普通 Python 脚本；返回新结果 ref/Schema/行批次数/耗时。 | 父进程 IPC 检查 result ref；Worker 无 ORM/DB access。 |
| `create_model_view` | 对源业务模型使用 domain/fields/order 创建原生 List/Action。 | 源模型访问和后续 Action/RPC 依安全检查。 |
| `create_recordset_view` | 使用当前任务的内存 Odoo Recordset 引用和固定模型创建 View。 | ref 绑定当前 run/target model，不等同持久数据集引用。 |
| `create_dataset_view` | 使用单个持久 Local Dataset result_ref 创建 View。 | ref 和 row owner/TTL 校验；View fields 必须符合 Dataset Schema。 |
| `export_records` | 为 Hosted CI 生成 authorized records JSON 文件。 | current user/Agent Object Read，稳定分页；数据出口是有任务依据的显式调用。 |
| `code_interpreter` | Provider 原生 Hosted CI tool，当前 memory_limit `1g`。 | 仅在 Runtime 条件启用；调用/容器量与费用另存 Ledger/claim；不能推断容器费。 |
| `business_api__<code>` | 从可信且启用 API descriptor 生成 Function。 | 不执行任意方法；对应 handler 拥有 caller/data/output scope responsibility。 |
| `/wd_agent/send operation=create_skill` | Thread 顶部专用用户操作生成 Skill Draft。 | Thread write/company/budget 检查；仅调用专用生成操作。 |

## 9. 外部依赖、配置和部署

| 依赖/组件 | 用途 | 当前约束或证据状态 |
|---|---|---|
| Odoo 18 ORM/Web/HTTP/Views/Security | 数据、UI、权限、事务、附件。 | `wd_agent` manifest 依赖 `base`, `web`。 |
| OpenAI Python SDK + Responses/Conversations/Files/Hosted CI APIs | 对话、Function Calling、Usage、文件上传与输出下载。 | manifest 声明 Python `openai` dependency；`wd_agent.model_id` 默认 `gpt-6-luna`，当前源码仅接受 `gpt-6-luna`、`gpt-6-sol`；经批准的真实任务使用 GPT-6 Luna。该白名单是当前源码能力，不是永久产品架构上限。尚未证明任意模型或 Provider 可替换；新增模型/provider 需单独验证 Responses、Conversation、Function、文件/Hosted CI、Usage/价格及安全契约，并履行相应产品决策。 |
| ONLYOFFICE Odoo connector | Office 附件图标和只读预览。 | manifest 依赖 `onlyoffice_odoo`；该依赖不执行 Office 生成或编辑。 |
| Python Odoo process | ORM 和同步 Controller。 | 运行配置中 Provider request timeout 当前 180s、无 SDK 自动 retry；输出文件下载 timeout 当前 120s。 |
| Odoo HTTP worker 实时时限 | `limit_time_real` 是 Odoo 进程配置，不由 `wd_agent` 在代码中设置。 | 已核实的 Agent 服务 Profile 基线为 1800 秒：AWS 8091 直接部署专用 `odoo.conf` 重启后实际解析为 1800；本地 Docker 测试 Profile 通过 Compose 配置/命令行覆盖并核实实际进程值为 1800。配置证据：[8091 HVR 后续报告](../../implementation/CC-CPST-01/HVR-CPST-01-Post-Restart-Continuation-Report-2026-12-13.md)、[本地 Docker TV04 IHR](../../../prototype/evidence/TV_20261210/TV-PRIVATE-SKILL-01/supplemental/TV04/IHR-CC-Supplement-01.md)。该值适用于明确设置并核实的 Agent Odoo Profile，不证明所有 Odoo 环境（包括未核实的 8069）都已设置为 1800；它是 HTTP 请求运行配置，不是单任务额度，也不保证 Provider 一定完成。 |
| Local Python sandbox | 本机开发执行隔离。 | macOS 代码路径需要 `sandbox-exec`；若不可用返回 sandbox unavailable。 |
| Linux rootless Podman Worker | Linux 环境隔离 Python Worker。 | 需要管理员配置 binary/image/cgroup/resource 等；曾有 Ubuntu/Linux PVT 技术链路证据；该证据不能推广到不同部署配置。 |
| Odoo/PostgreSQL + Filestore | Thread/Attachment/Knowledge/Workspace/Usage/Cost/Budget 持久化。 | Usage Ledger 独立 DB Cursor；普通请求的业务记录使用任务 Cursor。 |
| 浏览器 JS/OWL/Odoo View | Agent Thread UI、附件卡、Create Skill、Analytics Dashboard 和 native views。 | 静态 Hoot/Node/UI 证据逐项看 CC 报告；没有声称整个 Hoot/full Odoo suite 全绿。 |

API Key/model、Linux Worker 配置和 Odoo/OnlyOffice 地址属于受管理员控制配置；文档与日志不存密钥。服务环境具体可用性需按目标实例配置检查。此前部署验证候选 `.40` 的结果见 [Deployment Verification Report](../../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md)；当前 `.41` 的知识包改动见 CC-BSA-KEI-01 IHR/ATR/Final Acceptance Report。

## 10. 异常语义和已知限制

| 情形 | 当前处理/解释 |
|---|---|
| Thread 不可访问、其他公司、非法输入 | Controller/ORM 拒绝；SSE 输出安全错误；不暴露其他 Thread/数据。 |
| Object grant 关闭或当前用户 Odoo 权限拒绝 | 直接访问拒绝；Business API 独立按 Enabled 与自身契约。 |
| API 未注册/Disabled/schema 错/adapter 未安装 | Function 不暴露或 dispatch 失败；不给模型任意方法 fallback。 |
| Responses incomplete/error/timeouts | `incomplete` 记录实际原因与已知 Usage，尽力保留可用部分文本/附件并提示用户；不自动 retry、不标记成功。用户发送“继续”时作为新 Message 进入相同 Conversation，由新 Run 执行；旧 incomplete 记录不改写。其它超时/错误依实际可观察状态记录，未知 Usage 标待核实；不推断正常 UI/附件交付已经发生。 |
| Odoo 请求 Worker/SSE 在提交前终止 | 请求 Cursor 可能 rollback Message/附件/Action/Workspace 变更；独立 Ledger 事实可以保留。现有证据须逐次核实，不从 UI 空白猜测。 |
| Create Skill UI 保存后刷新/导航失败 | Draft 已 commit 的 `skill_draft` 是持久化确认；修复后端后续 UI 错误不覆盖已创建状态。 |
| Worker 隔离不可用/超时/IPC 异常 | 工具返回可诊断技术错误；不回退到 Odoo 主进程任意执行。 |
| 费用缺价/Usage 未取得 | 分开记 `rate_missing` 与 `pending_usage`；部分已知费用仍显示；预算只按已知消费。 |
| 历史错误费用/已发送通知 | Append-only 快照与 alert audit 保留；当前最新费用聚合只取最新 generation。用户接受过的错误历史不能删改。 |
| Office 文件最终结构不符合任务 | 业务/技术任务报告记录交付失败和文件证据缺口；产品没有一个验证器替模型判定 Excel 业务结果，当前 Thread B 遗留待产品发布验收。 |

## 11. 需求/实现/证据追溯表

| SRS 需求 ID | TDD 位置与关键实现 | 现有验收/证据 | 当前状态 |
|---|---|---|---|
| FR-RT-01…06 / NFR-04…05 | §3.1、§4.1–4.2、§6.1–6.2；`agent_thread.py`, `agent_message.py`, `agent_runtime.py`, `controllers/main.py`, Agent OWL | PVT/HVR、Thread Naming IHR/ATR、CPST UI status repair | 已实现；任务业务判定逐条引用历史状态。 |
| FR-KM-01…12 | §3.2.1、§4.4–4.5；`knowledge_catalog.py`, Runtime resolver/Manifest, Catalog views/Record Rules | Knowledge Catalog CC、Runtime Knowledge CC、CPST 30 项定向测试及 Thread A/B HVR | 所有权/版本/解析路径有实现和验收证据；撤销共享不能回收既存 Thread/Provider 上下文；Thread B 实际规则/Office 交付部分失败。 |
| FR-KM-13…15 / CC-BSA-KEI-01 | §3.2.2；`knowledge_transfer.py`, `knowledge_transfer_views.xml`, `catalog_snapshot_json`, transient ACL | `TestWdAgentKnowledgeTransfer`: final Odoo summary 0 failed/0 error of 9 tests while stats reports 11; two-database ORM export/import/publish/restore passes; source/target upgrade evidence; source single/batch ZIP downloads and inspections; user-confirmed target upload/preview/import/publish with persisted target state; UI Restore; ordinary-user visibility check. | 已获用户批准关闭；A-01–A-11 完成。历史全量模块运行 4 Fail/18 Error 继续保留供 v1.0 产品综合验收分类，未因本 CC 关闭而改写。 |
| FR-SEC-01…06 / NFR-01 | §3.3、§5；`agent_access.py`, `business_api_access.py`, `business_api_registry.py`, `controllers/agent_action_security.py` | Security TV01–TV08、Business API 真实 UI/Function/LLM、AWS 双 Worker L4 | 用户批准并通过，复用，不重测。 |
| FR-DATA-01…05 / FR-EX-01…04 / NFR-06 | §3.4、§5–5.1、§8；`result_set.py`, `local_script_executor.py`, Runtime, `view_generator.py` | Workspace CC-01/02、PVT-05/06/07/08 技术证据、Linux Worker PVT | 核心路径实现；快照按 DEC-01 方案 A；不同 PVT 的业务接受边界以 Gap Analysis 的历史报告为准。 |
| FR-API-01…04 | §3.3、§4.3、§5；`business_api_registry.py`, `business_api_access.py`, API test provider definitions | Business API 授权路径分离自动化/UI/Function/LLM、AWS 双 Worker L4 | 安全框架通过；生产 API 是否提供须看实际 registry inventory。 |
| FR-OFF-01…06 / NFR-02 | §3.1、§7、§9；Controller, Runtime attachment helpers, `onlyoffice_preview.py`, attachment Owl extension | Office Preview CC、TV-OFFICE/CPST HVR | 只读预览通过；Thread B 模板保留失败/根因不明。 |
| FR-AUBM-01…11 / NFR-03/07/08/10 | §3.5、§6.3、§9；`usage_ledger.py`, `pricing.py`, `analytics.py`, `budget.py`, dashboard/views | ATR-RUN-006 11/11、RUN-008 9/9、RUN-015 18/18、真实 HVR | CC 均关闭；历史偏差、缺价和产品发布遗留均按用户决定记录。 |
| NFR-09 | §3、§4、§7；Odoo ORM/Views/Attachments、OpenAI Responses、ONLYOFFICE 现有插件 | 多个 CC/PVT/HVR 原记录 | 采用现有平台组件；不同 UI 能力分别记录证据。 |

实现详情及逐项未验证项以源码、原始 CC/IHR/ATR/HVR/Final Acceptance 为准。追溯表不是独立合规或权限管理平台。

## 12. 四份核心架构治理文档审查

| 文档 | 复核结论 |
|---|---|
| ERP Agent Architecture Design Philosophy v1.2 | LLM 负责不确定性和可组合工具选择，Odoo/ERP 负责确定性、安全和正式业务边界；本 TDD 未添加新 Runtime gate。 |
| ERP Agent Construction and Validation Guide v1.1 | 追溯源需求、代码和每级验收证据；按本任务约束不运行测试或真实模型。 |
| ERP Agent Negative Architecture Principles v1.3 | NP-01–NP-33 逐项结果见 §13。 |
| ERP Agent Security Policy v1.4 | 符合 Object/API 独立路径，API caller/scope/output 与受控 sudo 责任在 handler；API Enabled 不影响正常 Odoo 路径。 |

## 13. Negative Architecture Principles NP-01–NP-33 核对

以下按当前批准设计和实现逐项审视。`符合`不代表相关运行路径在所有部署/HVR 中已通过；另有具体未验证/失败时以 Gap Analysis §5–§7 为准。

| 原则 | 本次判断 | 依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | Runtime 提供 Functions，不替模型定义用户任务计划。 |
| NP-02 不预先设计未知用户任务的解决方案 | 符合 | 通用 ORM、Workspace、Worker、API 契约让模型组合，不写专用流程。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | Thread B 失败作为未定位产品差距登记，不推测或擅自改代码/Prompt。 |
| NP-04 不让 LLM 反复探索企业已掌握的知识 | 符合 | Business Mapping/Skill 与 Knowledge Manifest 提供知识。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 符合 | 知识内容在 Catalog，Runtime instructions 只组装和界定既有工具。 |
| NP-06 不针对单一验证任务编写专用 Skill | 符合 | CPST Skill 由多轮 Thread 生成并由用户审阅；新 Draft 不修改业务 Skill。 |
| NP-07 不过度建设知识管理平台 | 符合 | 复用 Document/Version 与 Odoo 原生 Form/List；没有 Vector/RAG/审批平台。 |
| NP-08 不将完整业务数据集提交给 LLM | 符合 | Workspace 引用、Schema、计数和分页 Worker；文件任务只处理任务附件。 |
| NP-09 不以任意行数限制替代完整数据处理 | 符合 | sample 有界；local 查询分页完整读取，不设置 total-row cap。 |
| NP-10 不重复建设 ORM/数据库能力 | 符合 | 查询、访问规则和原生数据对象复用 Odoo ORM。 |
| NP-11 不将临时处理与正式业务数据耦合 | 符合 | Workspace 逻辑标识、TTL、无 FK；正式写入只能经获批 API。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 符合 | 复杂计算使用隔离 Python；已取消复杂 transform DSL。 |
| NP-13 不让 LLM 执行大规模计算 | 符合 | 数据行由本地 Worker/ORM 处理，模型设计并调用工具。 |
| NP-14 不将复杂度转移至中间层 | 符合 | 不增加任务引擎、工作流或新数据计算层。 |
| NP-15 不建设替代用户判断的业务验证器 | 符合 | CPST 文件结构和业务结果由验收用户判断；无 Runtime Oracle。 |
| NP-16 不混淆业务风险与技术风险 | 符合 | Security/技术交付/知识接受/业务接受分开报告。 |
| NP-17 不过度限制隔离区智能执行 | 符合 | Worker 提供通用 Python；只限制访问对象、IPC 和执行环境。 |
| NP-18 不允许智能程序污染正式业务数据 | 符合 | Worker 写 Agent Result Set；业务变更只经固定 Business API。 |
| NP-19 不重复建设 ERP 结果展示 | 符合 | 原生 Odoo List/Form/Graph/Pivot、附件和 ONLYOFFICE。 |
| NP-20 不强制所有任务走同一路径 | 符合 | 直接模型、Recordset、Dataset、Worker、Hosted CI/API 可按需选择。 |
| NP-21 不将单次任务失败直接转为开发需求 | 符合 | Thread B/Action 1208 保留失败，根因未证实，不据此新增专用功能。 |
| NP-22 不把开发验证变 Runtime 门禁 | 符合 | HVR/报告不在生产运行时拦截任务；获批预算提交策略是用户预算规则。 |
| NP-23 不因诊断失败阻断用户任务 | 符合 | Ledger/Manifest 写失败按非阻断日志路径处理；安全/正式业务交易审计另按契约。 |
| NP-24 不重复建设/验证既有能力 | 符合 | Security TV/L4 与已通过 CC 证据复用；不重测。 |
| NP-25 不在完整功能形成前强制人工验收 | 符合 | 组件 CC 以自动化为主；完整业务 HVR 在集成阶段进行。 |
| NP-26 不以架构先进性扩大范围 | 符合 | 不加入多 Agent、MCP、向量库、BI 或 API 平台。 |
| NP-27 不把原则转成工程审批/运行门禁 | 符合 | 本报告是设计分析，不添加产品组件、审批或阻断逻辑。 |
| NP-28 不因底层复用混淆 Function 语义 | 符合 | 不同来源模型/Recordset/Dataset 明确拆分 View Function。 |
| NP-29 不让模型靠反复试错才理解工具隐含规则 | 符合（接口描述层） | Function Schema/Description 区分引用类型与参数；具体单项失败仍按实际证据分类。 |
| NP-30 不用通用错误遮住可操作技术错误 | 符合（设计契约） | Runtime 通过结构化工具错误和服务端日志区分授权/校验/执行错误；调用报告记录已知缺口。 |
| NP-31 不强制 Local Data Workspace 成为中转层 | 符合 | 直接 ORM/Recordset/List 保留；需要复杂计算再转 Dataset/Worker。 |
| NP-32 不在检查 Function 契约前归因模型 | 符合 | 工具 schema、知识 Manifest 和输入文件链优先核查；CPST 文件根因保留未知。 |
| NP-33 不在正确使用原生平台前造替代物 | 符合 | 复用 Odoo ORM/Views/ACL/Attachment、Responses Conversation、原生 Catalog。 |

## 14. 当前差距、限制与未授权的行为

1. **未获用户批准作为正常结果的差距：** Thread B 模板结构未保留，原因不明；Action 1208 异常交付且 Administrator 身份偏差；CC-04 deferred PVT/CMR；AUBM 全量失败记录仍需产品发布阶段分类。见 Gap Analysis §7。
2. **明确验证缺口：** AUBM 管理员独立 OWL 全流程未验证；Hosted CI 价目/历史费用补算未完成；CPST Thread B Excel 应用打开和 QR exact content 未确认；没有证据证明所有 Provider 输入文件字节与本地附件一致。
3. **认可并留档的限制：** AUBM 用户已接受历史错误费用快照、修正快照、提醒记录及当前 Hosted CI `rate_missing`；这不覆盖上述文件交付或产品回归差距。
4. **未实施：** 生产 Business API registry 条目当前源码未查到；仅安全框架和隔离测试 provider 有实现证据。产品是否需要生产业务 API 及其目录应由真实业务需求确定，本文不新增。
5. **工作区边界：** 32 逻辑列、当前 Worker 平台配置和 Odoo 请求超时是实现/部署事实；没有足够依据将它们概括成可跨任务永久限制或新预算决策。

## 15. 版本记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 Frozen | 2026-12-14 | 用户批准冻结。包含八项产品能力与五项核心能力映射、知识所有权/共享/版本/撤销契约、顶层 instructions、Incomplete Response、Workspace 快照授权生命周期、limit_time_real 适用范围和模型能力边界；保留历史基线、NP 核对和未批准差距。 |
| v1.0 Frozen；部署验证术语修订 | 2026-12-14 | 同步 SRS 与架构索引的五项产品架构责任域；明确 Data Access 读取职责及 ONLYOFFICE 只读预览边界。 |
| v1.0 Frozen；CC-BSA-KEI-01 实施状态补充 | 2026-12-14 | 记录新增 version snapshot 与原生 Wizard/Attachment 知识包路径及其本次测试结果；完整 UI 往返仍未验证，保留为发布准备验收缺口。 |
| v1.0 Frozen；CC-BSA-KEI-01 关闭验收同步 | 2026-12-14 | A-01–A-11 通过并由用户批准关闭；同步两库 UI 导出/导入发布/恢复与普通用户可见性结果。保留全量测试历史失败供 v1.0 综合验收。 |
| v1.0 Frozen；CC-ACTION-MAPPING-01 实施同步 | 2026-12-21 | Action 元数据集中至公共 `mapping.navigation_actions`；Runtime 按目标模型及当前授权解析，URL 请求即使已有 Skill/Mapping 模型信息仍调用 `describe_model`。旧业务 Mapping Action 清理可后续完成，不是新解析器运行前置条件。 |
