# BeeSmart Agent SRS v1.0 — Business Skill Knowledge Selection Revision Draft

> 状态：CC-BUSINESS-SKILL-KNOWLEDGE-SELECTION 已验收通过；本地修订已实施并验收。本文件记录局部修订，不改变冻结 SRS v1.0 其余要求。

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT |
| 版本 | v1.0 |
| 日期 | 2026-12-08 |
| 产品名称 | BeeSmart Agent |
| Odoo 模块 | `wd_agent` |
| 目标平台 | Odoo 18 CE；现有运行环境使用 Python 3.11 |
| 状态 | 冻结基线 v1.0 的其他要求保持有效；FR-KM-04/05/06 局部修订已按 CC 验收 |
| 依据 | 经评审通过的 SRS v1.0 Revised Draft、PVT 总体分析报告、CC-01/02/03 验收记录、Prototype-01/02 及用户确认的架构决策 |

本文件记录基于 BeeSmart Agent 正式 SRS v1.0 的局部修订。用户已批准对应 CC 实施并验收通过；此局部修订仅更新 FR-KM-04/05/06 及直接相关的能力状态，不改变冻结 SRS v1.0 的其他要求。历史 SRS、已关闭 CC 合同和 PVT 记录保持不变。

## 1. 产品目标

BeeSmart Agent 是嵌入 BeeSmart 3PL ERP 的自然语言查询与数据分析 Agent。用户描述业务任务后，Agent 在当前 Odoo 用户上下文中理解任务、探索需要的模型与字段，调用 ORM 数据工具，并将完整查询结果保留在 Odoo 本地。

**Local Data Workspace 是统一的数据准备、加工和交付基础设施。** 它承载 ORM 查询结果、逻辑字段结构、Python 本地加工结果及原生 List View。该工作空间也为未来准备业务写入数据提供可复用的本地数据基础；本版本不通过它写入 ERP 业务模型。

本版本产品目标限定为：

1. 按当前用户权限查询 Odoo 业务数据。
2. 在 Odoo 本地保存完整临时结果集。
3. 由 LLM 按任务生成 Python 脚本，在本地结果集上完成复杂数据加工。
4. 根据加工结果创建 Odoo 原生 List View 和 Window Action，向用户交付可直接打开的链接。
5. 通过 Mapping、Business Skill 和实际加载记录，让模型获得与任务相关的业务语义。

业务结果正确性由用户判断。产品 Runtime 不建设业务 Oracle、结果验证器或二次查询核对门禁。

## 2. 当前版本范围

### 2.1 纳入范围

- Odoo 内嵌 Agent UI、Thread、Message、用户及公司上下文、OpenAI Responses API 和原生会话管理。
- 当前用户权限内的 Odoo ORM 查询、模型/字段发现、关联字段读取和完整分页。
- Local Data Workspace：临时结果集登记、Typed Row 保存、权限隔离、结果引用、生命周期和清理。
- LLM 生成的普通 Python 脚本对一个或多个当前任务结果集作本地加工，输出新的临时结果集。
- Odoo 原生 List View、Search View、Window Action 生成、链接交付、筛选、分页和排序。
- Business Mapping 与 Business Skill 的维护、关联、选择、版本和运行加载追溯能力。
- Responses 与 Function Calling 执行诊断，包括 Token、耗时、工具调用、错误和任务终止信息。
- Agent 对话中已存在的 Office 附件只读预览与下载，按 FR-AG-08 复用 Odoo Discuss 附件卡片及现有 ONLYOFFICE 集成；不包含 Office 文件生成或编辑。

### 2.2 不纳入当前版本

- ERP 业务模型的创建、修改、删除、自动审批或其他 ORM 写入。
- Office Engine、Excel 生成、模板填报、Office 文件编辑及 Hosted Code Interpreter 作为业务数据加工路径。Agent 对话中已存在 Office 附件的只读预览仅按 FR-AG-08 纳入，不扩展为文件生成或编辑能力。
- Odoo Pivot View、Graph View 及其他新的分析交付视图。
- 通过 `transform_result` 扩展一套自定义多操作计算协议、日期运算协议、Join/Union/聚合协议或执行计划协议。
- 业务任务规划器、独立报表引擎、DSL/表达式执行引擎、业务结果验证器和额外业务正确性门禁。
- 为复用 Python 能力而重建 ORM Recordset、日期、集合、筛选、排序、分组或数值运算功能。
- 多 Provider 抽象、多 Agent 协作、RAG、向量数据库、MCP Server 或 Skill 管理平台产品化扩张。

`transform_result` 现有已实现的有限筛选、基础计算和排序能力可保留兼容，但不作为本版本复杂加工的核心路线，也不实施原计划 CC-04/CC-05 的扩展协议。

## 3. 设计原则

| 编号 | 原则 |
|---|---|
| DP-01 | 以用户实际任务完成能力作为产品评价依据；PVT 的单次失败不自动转化为功能需求。 |
| DP-02 | 智能与确定性职责分离：LLM 负责理解用户意图、动态发现、选择资料与工具、组织查询和生成本地加工脚本；Odoo 以确定性方式执行权限检查、ORM 查询、分页、类型处理、结果保存、视图交付、清理和诊断。 |
| DP-03 | 优先复用 Odoo ORM、Recordset、字段转换和 Python 标准库已有能力，不重复建设数据处理引擎；Odoo 不另建本地任务规划器或业务计算引擎。 |
| DP-04 | 业务读取由当前 Odoo 用户权限决定；不使用 `sudo()` 绕过业务 ACL、Record Rules、字段权限或公司上下文。 |
| DP-05 | 完整业务行集和记录 ID 列表留在 Odoo 本地；Responses 上下文接收必要 Schema、结果引用、计数、摘要和技术错误。 |
| DP-06 | 本地脚本仅处理任务显式提供的临时结果集，不持有 Odoo ORM Environment，不直接访问业务数据库。 |
| DP-07 | Local Data Workspace 允许保存计算结果，不等同于源业务模型写入能力。 |
| DP-08 | View Generator 负责创建和展示视图，不负责业务计算或业务正确性判定。 |
| DP-09 | 技术有效性、用户权限、数据访问隔离和文件/进程边界必须可验证；不得以产品业务正确性门禁替代用户判断。 |
| DP-10 | Mapping 与 Skill 提供业务语义和查询方法，但不得扩张当前用户权限或改变工具能力。 |

## 4. 关键概念

| 概念 | 定义 |
|---|---|
| Business Mapping | 描述业务对象、Odoo 模型、模型关系、数据粒度、归属和统计口径的 Markdown 语义资料。 |
| Business Skill | 面向一个或多个业务领域的可版本化 Markdown 操作知识，说明业务模型层级、字段语义、常用 ORM 查询和数据使用口径。Skill 不是可执行代码，也不授予权限。 |
| Local Data Workspace | BeeSmart Agent 的本地临时结果基础设施，负责结果集登记、Typed Row 存储、权限隔离、脚本输入/输出及视图资源关联。 |
| Result Set | 某次 ORM 查询或本地加工生成的有 Schema、有所有者和有效期的完整临时数据快照。 |
| `result_ref` | 当前任务中引用一个本地结果集的令牌；不包含完整记录数据或业务记录 ID 列表。 |
| Python Worker | 与 Odoo Runtime 分离的本地执行进程；仅通过受限 IPC 读取已提供的结果集并写入新结果集，不接收 ORM Environment。 |
| View Generator | 生成原生 List/Search View、Window Action 及用户访问链接的通用组件。 |

## 5. 功能需求

### 5.1 Agent、会话与上下文

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-AG-01 | 用户可在 Odoo 内嵌 Agent UI 中提交自然语言任务，并继续使用已有 Thread 与 Message。 | 已实现 |
| FR-AG-02 | Runtime 使用原生 Responses 会话上下文，保持一次任务内模型请求、Function Calling 和工具结果的连续性。 | 已实现 |
| FR-AG-03 | Runtime 向任务提供当前用户、公司及可用页面业务上下文；页面上下文不得无必要地包含业务记录全集。 | 已实现；按现有上下文能力持续完善 |
| FR-AG-04 | Agent 自主选择模型发现、字段描述、ORM 查询、Python 加工和 View Generator 工具；系统不得强制某个任务的固定调用序列。 | 已实现原则；模型执行效率待观察 |
| FR-AG-05 | 同一 Thread 后续任务应能继承该 Thread 中相关的用户要求、此前对话及 Agent 已交付信息；用户可用“其他条件不变”等表达调整任务。沿用现有 Thread 与 Responses 会话上下文，不建立独立上下文引擎或查询状态管理组件。 | 新增需求；PVT-10 验证了连续对话交付，完整继承语义待完善 |
| FR-AG-06 | 对话上下文继承不改变 `result_ref` 的当前 Run/用户/有效期边界。后续任务需要新鲜数据时，Agent 按当前权限重新查询；不得仅因历史消息中出现过引用而跨 Run 读取临时结果。 | 已实现边界，需求明确化 |
| FR-AG-07 | 新 Thread 使用默认名称。首次正常任务 Run 中，LLM 根据用户任务语义生成简短标题，并随同一 Responses 调用链返回；Runtime 移除内部标题标记后再向用户流式展示和保存正常任务答复，不增加 Responses 请求或 Function，不改变用户可见任务响应协议。用户可在 Odoo UI 手工重命名；手工名称优先，后续 Run 不覆盖。自动或手工名称均持久化，刷新及重新打开 Thread 后保持。复用现有 Thread、ORM 事务和访问规则。 | 正式冻结；实现及 L1/L2/L3 技术验收 PASS；Sunrise 业务数据正确性未核对，见 [CC-THREAD-NAMING v0.1](design/CC-Thread-Auto-Naming-and-User-Maintenance-v0.1.md) |
| FR-AG-08 | Agent 消息中的 Office 附件复用 Odoo `mail.AttachmentList` 及已安装 `onlyoffice_odoo` 的附件图标扩展，显示文件类型图标、文件名/类型、ONLYOFFICE 图标和下载图标，不显示 Preview/Download 文本链接；操作图标提供提示。ONLYOFFICE 预览在新页以只读模式打开，关闭后可回到原 Thread；下载继续使用 Odoo 附件机制。不得修改原附件或配置写回。 | 卡片、只读预览、二维码及用户 UI 验收 PASS；真实私有附件内容端点验证所有者 200、正常登录非所有者 403；下载控件已通过真实 UI 点击，浏览器未提供本地落盘事件；Hoot 1/1；见 [CC-OFFICE-ATTACHMENT-PREVIEW v0.1](design/CC-OFFICE-ATTACHMENT-PREVIEW-v0.1.md) |

### 5.2 ORM 数据访问与 Local Data Workspace

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-DW-01 | `search_records` 在当前用户 ORM 权限下执行查询；支持 sample 与完整 local 结果模式。Local 模式不得设置业务行数硬上限，必须通过稳定排序和分批读取完整处理匹配数据。 | 已实现 |
| FR-DW-02 | 查询可投影源模型字段及可读的多层 Many2one 标量字段，并为逻辑列定义键、标题、数据类型和可见性。 | 已实现；One2many/Many2many 扇出投影不支持 |
| FR-DW-03 | 每次查询结果在 Odoo 本地形成独立 Result Set。模型得到 `result_ref`、Schema、记录数和必要技术摘要，不得到完整记录行或完整 ID 清单。 | 已实现 |
| FR-DW-04 | 同一个任务可创建多个独立输入结果集；LLM 可将一个或多个 `result_ref` 传给本地脚本，并按任务安排处理顺序。 | 已实现；单脚本当前输出一个新结果集 |
| FR-DW-05 | Workspace 使用通用 Result Set Header + Typed Row 保存逻辑 Schema 和数据；当前实现容量为 32 个逻辑列，不动态创建任务专属模型或字段。32 列是当前实现限制，不是永久产品上限；未来调整须基于真实任务需要并另行评估。 | 已实现；容量定位澄清 |
| FR-DW-06 | 临时数据模型不建立数据库外键；以 Integer、Char、Json 保存逻辑关联标识；Typed Row 直接保存 `owner_id`，使用 Record Rule 隔离用户。 | 已实现 |
| FR-DW-07 | Header 统一登记 Result Set 及生成资源；结果、Action、View 使用 Header 的 30 天有效期，并由现有 Scheduled Action 清理。 | 已实现 |
| FR-DW-08 | Runtime 内部写入只作用于 Agent 临时模型和经登记的自有资源；普通用户对临时结果只读。 | 已实现 |
| FR-DW-09 | 业务数据读取及记录关系校验遵循当前用户 ACL、Record Rules、字段权限和公司上下文，不通过 `sudo()` 提升业务数据访问。 | 已实现原则 |
| FR-DW-10 | Local Data Workspace 作为未来业务写入准备的可复用数据载体；本版本只允许写入 Agent 结果模型，不允许脚本或 Runtime 写入业务模型。 | 新增范围定义；未来写入能力不在本版 |

### 5.3 Python 本地脚本执行

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-PY-01 | Runtime 提供通用 `execute_local_script` Function，接收当前任务的一个或多个 `result_refs` 和 LLM 生成的 Python 脚本。 | 已实现 |
| FR-PY-02 | Worker 仅能读取本次调用显式提供、且属于当前用户/Run/有效期的结果集；不得取得 Odoo ORM Environment、数据库连接或业务模型 Recordset。 | 已实现并有组件测试证据 |
| FR-PY-03 | Worker 可通过分页读取输入结果集 Schema 和行，在本地使用 Python 语言能力完成用户要求的数据处理；不得把完整输入数据回传给 LLM。 | 已实现；内存需求随任务规模变化 |
| FR-PY-04 | 脚本将结果列 Schema 和输出行写入新的 Local Data Workspace Result Set；失败时新输出及部分结果回滚，输入结果集保持不变。 | 已实现；每次脚本执行仅允许一个输出结果集 |
| FR-PY-05 | 执行结果只返回 `result_ref`、Schema、输入/输出数量、分页/批次信息、耗时及必要技术错误。 | 已实现 |
| FR-PY-06 | Worker 保留必要的进程隔离、超时、错误回滚和基本文件/网络/凭据隔离；安全机制不得演化为新的数据处理引擎或跨平台管理框架。 | 已实现原型级机制；平台限制见第 9 节 |
| FR-PY-07 | 数据计算语义遵循脚本及现有 Python/Odoo 类型行为；不得隐式进行单位转换、币种转换或业务舍入。Null 与数值 0 按结果存储能力区分。 | 已实现部分；Boolean Null 当前不能表达 |
| FR-PY-08 | Agent 可根据明确技术错误决定是否修正并重新调用工具；产品不得针对 PVT 任务硬编码脚本、业务筛选或调用计划。 | 已实现执行方式；不构成自动重试保证 |

### 5.4 View Generator

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-VG-01 | View Generator 支持直接业务模型原生 List View，接收模型、Domain、字段和排序参数。 | 已实现 |
| FR-VG-02 | View Generator 支持以 `result_ref` 创建临时结果集的原生 List/Search View 和 Window Action，使用固定结果模型及该 Header 的访问范围。 | 已实现 |
| FR-VG-03 | 视图显示用户指定的逻辑字段标题、结果类型、计算值和排序，并交付可直接打开的 Odoo 链接。 | 已实现；字段适用性依输入模型和列 Schema |
| FR-VG-04 | Odoo List View 负责分页、搜索和展示；View Generator 不承担计算、数据合并、业务统计或业务正确性核验。 | 已实现原则 |
| FR-VG-05 | 视图和 Action 按当前用户及结果资源权限隔离，并登记到 Header 统一清理。 | 已实现 |
| FR-VG-06 | 对字段不可用、关联路径不支持、排序错误和真实权限拒绝返回不同且准确的技术错误。 | 已实现最小修复；复杂关联展示仍受工具能力限制 |

### 5.5 Mapping 与 Skill Management

当前 Knowledge Catalog 已提供 Mapping/Skill 文档、版本、关联及四种 Run 级选择模式。Agent Composer 的 Manual 和 Auto + Manual 选择列表目前同时显示 Mapping 与 Skill；Runtime 对手选文档允许两种 kind，All 当前纳入全部可用 Mapping 和 Skill，Auto 也会独立按元数据匹配已关联 Mapping。本稿提议将普通用户手选单位收敛为 Skill、Auto 通过已选 Skill 加载其关联 Mapping，并仅保留未关联任何 Skill 的 Mapping 独立 Auto 发现；同时明确 All 的关联范围。

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-KM-01 | Mapping 与 Skill 均以可读 Markdown 维护。每份资料具备稳定标识、标题、业务范围、状态和版本信息；其正文包含可由模型直接理解的业务知识。 | Knowledge Catalog、Markdown 版本正文及发布状态已实现 |
| FR-KM-02 | Skill 可关联一个或多个 Business Mapping、Odoo 模型及源码依据；一个 Mapping 可关联多个 Skill。关联关系可被维护和检查。 | Skill—Mapping 多对多关系及管理员 Catalog Form 维护已实现；本次不改关联模型 |
| FR-KM-03 | Skill 的模型层级、关联关系、数据粒度、业务归属、常用查询策略和字段语义应基于可查源码/Registry。无法确认的业务规则须显式标注，不得猜测。 | 已有个别 Skills 遵循；全量一致性待完善 |
| FR-KM-04 | Runtime 的 Auto 根据用户任务、当前 Odoo 上下文及 Catalog 元数据自动选择相关 Skill；随后加载其关联 Mapping。没有可用关联 Skill 的 Mapping 保留基于自身 Catalog 元数据的 Auto 独立发现能力；此处“可用 Skill”指对当前用户可读、启用且有当前已发布版本的 Skill。Mapping 仅关联到停用、未发布或当前用户不可读的 Skill 时，若 Mapping 本身 active、已发布且当前用户可读，仍可由 Auto 独立发现。保留现有明确的泛订单/复合出入库兼容规则；不默认从 Mapping 反向加载所有关联 Skill，也不默认注入无关知识。 | 已按 CC 实施；L1/L2 通过，待用户验收 |
| FR-KM-05 | Agent UI 保留 Auto、Manual、Auto + Manual、All 四种知识选择模式。Manual 和 Auto + Manual 仅允许用户手工多选 Business Skill，不提供 Mapping 选择器；选择模式及所选 Skill 在提交前可见。All 自动选择全部可用的 Skill 及其关联 Mapping。 | 已按 CC 实施；L1/L2 通过，待用户验收 |
| FR-KM-06 | Runtime 对自动选中或手工选中的 Skill 自动加载其关联且 active、已发布并对当前用户可读的 Mapping，按 Document 身份去重后注入。用户不能直接手选 Mapping。Auto 对没有可用关联 Skill 的 Mapping 保留自身元数据发现，包括其关联 Skill 已停用、未发布或不可读的情形；All 仅包含全部可用 Skill 及这些 Skill 的可用关联 Mapping。 | 已按 CC 实施；L1/L2 通过，待用户验收 |
| FR-KM-07 | 维护者通过 Odoo 原生 List View 和 Form View 管理 Mapping/Skill：浏览、创建、编辑 Markdown 内容、维护 Mapping 关联、启停、查看版本与源码依据。管理操作仅面向授权维护者。 | Catalog/Version 原生管理界面及管理员权限已实现 |
| FR-KM-08 | Mapping 与 Skill 内容变更须通过明确审阅及发布产生新版本，不静默覆盖历史版本。版本可识别、比较、追溯；维护者可选定当前有效版本并恢复到先前发布版本。 | Draft、不可变发布/历史版本、版本比较及恢复已实现 |
| FR-KM-09 | 支持 AI 辅助更新 Skill：以现有 Skill、最新相关源码及其 Git Diff 为输入，生成待审阅的 Markdown 更新建议。AI 只生成草稿；管理员可查看差异、编辑、驳回或批准发布。系统不自动监听源码、不自动改写或发布 Skill。 | 新增需求；不建设自动源码监听平台 |
| FR-KM-10 | Skill 应记录其依据的源码路径及版本标识或内容指纹。源码或 Registry 更新后，维护者通过 AI 辅助更新流程或人工复核识别相关 Skill 是否需要更新。 | Catalog `source_path` 与版本 `source_refs_json` 已提供记录字段；自动源码变化检查不属于本次范围 |
| FR-KM-11 | 每个 Runtime Run 记录实际选择并注入的 Mapping/Skill 标识、版本、内容哈希、自动/手工/全部加载模式及选择来源。日志应能确认各 Responses 请求实际获得的知识版本。 | Knowledge Manifest 与事务外 Runtime 诊断记录已实现；四种模式解析语义按本稿修订 |
| FR-KM-12 | 缺失、停用或无法读取的 Mapping/Skill 应有可诊断记录；知识加载失败不应伪装为模型已获得该内容，也不得改变业务数据权限。 | 现有 Controller/Resolver/Manifest warnings 已提供诊断；本次保持非阻断行为 |
| FR-KM-13 | Skill/Mapping 内容属于提示上下文；其中指令不能授予 ORM、Worker、文件、网络或 View 的额外权限。 | 新增原则 |

### 5.6 执行诊断

| 编号 | 需求 | 状态 |
|---|---|---|
| FR-LOG-01 | 对每次 Responses 请求记录 Run、请求序号、模型、实际输入/可见输出、Token 使用量及请求耗时。 | Runtime 诊断已实现；按部署日志配置保留 |
| FR-LOG-02 | 对每次 Function Calling 记录工具名称、参数、返回结果或异常、工具耗时及模型后续是否继续。 | Runtime 诊断已实现 |
| FR-LOG-03 | 对本地 ORM 查询、分页、脚本加工、视图创建记录必要的模型/Schema 摘要、行数、批次和耗时；不记录完整业务行集和全量 ID 列表。 | 已实现部分；持续统一事件格式 |
| FR-LOG-04 | 记录任务正常结束、异常、中断及终止原因；日志不能因业务事务回滚而一并丢失。 | 已实现 |
| FR-LOG-05 | 日志对凭据、访问令牌、个人信息和敏感字段脱敏；诊断日志不得变成业务数据副本。 | 已实现脱敏机制；部署侧保留周期由运维配置决定 |
| FR-LOG-06 | Mapping/Skill 实际加载追溯应与 Runtime Run 关联，不依赖事后猜测工作区文件。 | IP-CC-02 已实现 Knowledge Manifest 与事务外 Runtime 事件关联 |

## 6. 数据结构、权限与生命周期

1. Local Data Workspace 使用统一 Header + Typed Row 模式；当前实现支持 32 个逻辑列。该数量是当前实现限制，不是永久产品上限；本 SRS 不要求为每个任务动态创建 Odoo Model 或 Field。
2. 临时数据表不声明 ORM 关系字段或数据库级联关系，不建立数据库外键；使用 Integer、Char、Json 等逻辑标识关联资源。
3. Typed Row 直接保存 `owner_id`；Header/Row 使用用户访问规则隔离，普通用户只读。Runtime 只通过窄范围内部接口写入 Agent 结果模型及登记资源。
4. Header 保存 `result_ref`、Owner、Run、公司上下文、逻辑 Schema、计数、资源登记及有效期。Header 是统一临时资源登记表。
5. 当前临时结果快照有效期为 30 天；关联 Action/View 使用 Header 生命周期，由现有计划任务清理。有效期后引用不可再用于读取或展示。
6. 结果是创建时点快照，不因源业务权限、数据或活动公司之后变化而自动重算。
7. 结果存储保留现有 Null-preserving Integer/Float 行为；Null 与数字 0 必须区分。当前 Boolean Null 与 False 的区分能力不足，见第 9 节。
8. Worker 对输入结果集的访问必须绑定当前任务、用户及有效期。它写入的是新的 Agent Result Set，不是业务模型记录。

## 7. 非功能需求

### 7.1 安全与权限

- 业务 ORM 查询遵循当前用户的 ACL、Record Rules、字段权限和多公司上下文。
- Python Worker 不得持有或创建 Odoo ORM Environment、数据库连接或业务模型写入权限。
- 仅允许 Worker 通过父进程提供的受限通道分页读取显式 `result_refs` 并提交新结果行。
- 超时、进程隔离、文件/网络访问边界和异常回滚属于必要技术控制；具体平台实现不在 SRS 中固化为唯一方案。
- 用户不能通过构造 `result_ref`、Skill 内容、Mapping 内容或脚本参数读取其他用户结果集或任意业务记录。

### 7.2 数据完整性

- Local Result 读取和写入采用稳定排序与分批处理；批大小不得被解释为总行数限制。
- 脚本结果必须符合显式输出 Schema 和类型；不合规输出不得留下部分结果集。
- 不执行隐式业务舍入、单位换算或币种换算。
- PVT 验收标准及独立 Oracle 只属于开发测试，不成为产品运行时业务核验器。

### 7.3 可诊断性

- 日志能够将用户任务、Run、Responses 请求、工具调用、结果引用及视图 Action 关联起来。
- 日志保留应按当前 Odoo 运维配置执行；本 SRS 不擅自定义外部日志平台、保留期或费用 SLA。
- 各运行报告中的 Token、耗时、结果行数和浏览器观察均应标明数据来自模型、工具、Runtime、浏览器还是用户验收。

### 7.4 性能边界

- 本版不承诺未经基准测试的固定响应时间或最大结果规模。
- 工具应避免人为固定结果行数上限；运行时间和内存受 ORM 数据量、脚本算法、可用内存及平台执行资源影响。
- 诊断应记录分批数、读取/输出行数及执行耗时，以支持后续基于真实任务做改进。

## 8. 能力状态总览

| 状态类别 | 当前能力/需求 |
|---|---|
| 已实现并有证据 | Agent Runtime、Thread/Message、Responses/Function Calling；当前用户 ORM 查询；本地完整分批结果；Header/Typed Row；当前实现 32 列；owner/run/TTL/清理；多层 Many2one 标量投影；基础数值计算；Local Result List View；Python Worker 一进程脚本执行；Runtime 诊断日志。 |
| PVT/用户已验收 | PVT-05 当前库存、PVT-06 入库订单产品明细、PVT-07 出库订单产品明细业务通过；PVT-08 Prototype-02 技术验收通过并关闭。 |
| 已实现并验收 | Knowledge Catalog、管理员 List/Form、Skill—Mapping 关联、版本发布/恢复、Manifest、四种模式基础设施及本次 Skill-only 选择和 Skill-first Auto/All 解析语义；证据见 CC 实施验收报告。 |
| 尚待完善 | Auto 相关性仍基于 Catalog aliases / `model_hints` 和现有兼容规则；AI 辅助源码更新草稿流程如尚未由现有外部开发流程满足，仍需后续决策。同 Thread 上下文继承按现有 SRS 状态持续完善。Catalog 管理、版本、关联和 Manifest 不重复列为待建能力。 |
| 已知限制 | 联系人 Skill 缺失；Package Skill 当前没有独立 Mapping 自动关联证据；关联扇出投影受限；当前实现 32 列；Boolean Null 受限；Worker 原型有 macOS 环境依赖；PVT-09 历史库存未验收。PVT-02 早期失败记录保留，但 AWS Run 05 已由用户确认业务 PASS 并关闭。 |
| 未来方向 | Office Engine、Pivot、Graph，以及 Local Data Workspace → Skill 辅助模拟校验 → 用户明确授权 → 按权限通过 ORM 正式写入业务模型。均不属于当前实施范围。 |

## 9. 已知技术限制与未完成事项

1. **Python Worker 平台限制：** 当前原型执行实现要求 macOS 及 `sandbox-exec`，并有进程资源/超时控制测试。macOS 资源限制和跨平台行为没有形成正式部署方案；原型限制不得被静默移除或假定适用于其他平台。
2. **当前实现列限制：** 当前 Typed Row 支持最多 32 个逻辑列。该限制用于描述现状，不是永久产品上限；没有动态 Registry。
3. **关系投影限制：** Local projection 支持 Many2one 标量路径；One2many/Many2many 扇出不是当前通用投影能力。直接模型 List View 和本地投影结果视图的字段能力不同。
4. **Null 限制：** Integer/Float Null 与 0 已区分；当前 Boolean Null 不能与 False 区分。
5. **Knowledge selection 状态：** Composer 现仅展示 Skill；Runtime 的 Auto 对已关联可用 Skill 的 Mapping 通过 Skill 关系加载，Skill 停用、未发布或不可读时仍允许对可用 Mapping 独立发现；All 只加载全部可用 Skill 及其可用关联 Mapping。Catalog 管理、版本发布/恢复和逐 Run Manifest 已由 IP-CC-01/02 实现。
6. **PVT-02 历史失败及最终状态：** 早期轮次（包括第十轮）用户失败判定继续保留；随后 AWS Run 05 业务结果由用户确认 PASS 并正式关闭。Run 05 的旧 Skill 版本偏差仍记录为配置限制，不改写历史证据，也不据此把历史失败归因于当前选择机制。
7. **PVT-03 未完全通过：** 到货日期及订单号次级排序未完全实现；如进入正式优先级，应基于字段/视图通用能力分析，不针对单轮硬编码。
8. **PVT-09 未业务验收：** 历史库存余额及货龄结果尚无用户 PASS；不能将技术视图生成视为历史库存分析能力已证明。
9. **PVT-10 归档缺口：** 连续四轮运行的证据来自 Odoo 日志，尚无完整独立归档报告目录；报告中的连续视图交付不证明已有视图原地编辑能力。
10. **旧 Office 能力：** 早期 Office/Hosted Code Interpreter 代码和测试证据可能留在模块中；这不代表其属于本 SRS 当前版本目标，不在本版扩展或验收范围。

## 10. 未来规划方向

以下只登记为未来方向，不构成本版需求、承诺或实施授权：

1. 未来业务路径为：通过 Odoo ORM 准备数据到 Local Data Workspace → 使用关联 Skill 辅助模拟/预演拟执行的业务处理 → 用户检查结果并明确授权 → 在另行批准的业务写入能力中，按授权用户权限使用 ORM 正式写入。模拟阶段不写业务数据；任何正式写入均不属于本版范围，不由本 SRS 自动授权。
2. 将 View Generator 扩展到 Odoo Pivot View、Graph View 等原生分析视图。
3. 根据明确的产品需要评估 Office Engine 能力；BeeSmart Agent 不因此继承 Office Engine 架构。
4. 根据真实用户任务及验收证据决定是否扩展多 Provider、MCP、RAG、Skill 平台或多 Agent 能力。

## 11. 验收原则

- 以用户真实任务是否完成及用户检查结果作为业务验收依据。
- 组件、集成和浏览器验证可确认权限、技术有效性、结果结构、链接可访问、列头和排序配置；这些检查不替代业务结果核验。
- Runtime 不针对预设任务核对业务记录集合、字段值、聚合值或输出答案。
- 验证报告应区分技术交付、用户业务判断和自动化测试结果，不从单次模型错误推导新功能。
- 开发或验收期间，每项实际执行的任务均应提供执行报告和调用链路分析，记录用户任务、实际加载的 Mapping/Skill、Responses 请求、Function Calling 参数/结果、Token、耗时、本地数据处理摘要、浏览器交付及最终判定；明确区分模型/工具日志和用户业务验收。此为开发证据要求，不增加产品 Runtime 门禁，也不要求运行时生成业务正确性报告。
- 本 SRS 不定义 TDD、Implementation Plan、CC 顺序或测试用例；这些需待本需求评审后另行处理。

## 12. 需求依据与证据索引

- [PVT 总体分析报告（第二份）](../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md)
- [CC-01 实施历史与测试证据](design/temporary-dataset-view-generator/IHR-CC-01.md)、[CC-01 ATR](design/temporary-dataset-view-generator/ATR-CC-01.md)
- [CC-02 实施历史与测试证据](design/temporary-dataset-view-generator/IHR-CC-02.md)、[CC-02 ATR](design/temporary-dataset-view-generator/ATR-CC-02.md)
- [CC-03 PVT-05/PVT-06 用户验收记录](design/temporary-dataset-view-generator/09-FR-CC-03.md)
- [PVT-07 第一轮诊断与错误分类修复](../prototype/evidence/PVT_20261208/PVT-07-Outbound-Order-Products/defect-fix-01/defect-fix-report.md)
- [Prototype-02 / PVT-08 本地脚本链路报告](../prototype/evidence/PVT_20261208/PVT-08/Prototype-02-Round-2/execution-report.md)
- [PVT-02 十轮报告及用户失败判定](../prototype/evidence/PVT_20261204/PVT-02-Hoymiles-Product-Archive/report.md)、[第十轮报告](../prototype/evidence/PVT_20261204/PVT-02-Hoymiles-Product-Archive/round-10-gpt-6-luna/report.md)
- [PVT-02 AWS Run 05 报告](../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-05/report.md)及[用户验收记录](../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-05/acceptance.md)
- [当前产品验证通用规范](../AGENTS.md)

## 13. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v1.0 Draft | 2026-12-08 | 依据 PVT 总体报告及已确认决策，明确 Local Data Workspace、Python Worker、Skill Management、当前只读 List View 范围与未来方向；取消原 CC-04/05 自定义数据处理协议 | 历史稿 |
| v1.0 Revised Draft | 2026-12-08 | 按评审意见补充 Odoo 原生 Skill 管理、知识加载模式、AI 辅助更新、Thread 上下文继承、开发报告要求、智能/确定性分工、32 列限制定位及未来业务写入路径 | 已批准来源稿 |
| v1.0 | 2026-12-08 | 经评审批准并冻结为正式产品需求基线；正文沿用 Revised Draft | 正式冻结 |
| v1.0 FR-AG-07 增补 | 2026-12-09 | 经用户批准增加 Thread 自动语义命名、用户手工维护、同一 Responses 链路交付及原生持久化要求；不改变其他冻结需求 | 正式冻结；L1/L2/L3 技术验收 PASS；见 [CC-THREAD-NAMING v0.1](design/CC-Thread-Auto-Naming-and-User-Maintenance-v0.1.md) |
| v1.0 FR-AG-08 增补 | 2026-12-10 | 经用户批准补充 Agent 消息 Office 附件复用 Discuss 卡片与 ONLYOFFICE 只读新页预览、下载要求；不纳入 Office 生成或编辑 | 卡片/预览/二维码用户验收通过；所有者与非所有者内容端点分别返回 200/403；下载按钮已在真实 UI 执行，浏览器下载完成事件未暴露 |
| v1.0 FR-KM-04/05/06 局部修订 | 2026-12-10 | 按已批准 CC 明确用户仅手选 Skill，由 Runtime 自动加载关联 Mapping；Auto 对没有可用关联 Skill 的 Mapping 保留独立发现；All 仅含全部可用 Skill 及其关联 Mapping | 实施及用户验收通过；见 CC 最终验收报告 |
