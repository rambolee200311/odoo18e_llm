# BeeSmart Agent 技术设计说明书（TDD）v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | TDD-WD-AGENT |
| 版本 | v1.0 |
| 日期 | 2026-12-08 |
| 状态 | 正式冻结；变更须经评审；本文件不单独构成 CC 实施授权 |
| 对应需求基线 | [BeeSmart Agent SRS v1.0（正式冻结）](../SRS-BeeSmart-Agent-v1.0.md) |
| 实现基线 | `wd_agent` 当前源码，模块版本 18.0.1.0.8 |
| 证据基线 | [PVT 总体分析报告 v2](../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md)、CC-01/02/03 记录及 Prototype-01/02 证据 |

本 TDD 记录正式 SRS 与当前源码之间的实现关系，定义产品组件、运行链路、数据模型、技术差距及验证与验收设计。现有经验证且未受变更影响的组件按 KEEP 处理并复用有效证据；本文不重建或要求重复验证这些组件。本文件不包含 Implementation Plan、具体 CC 顺序、详细 Test Cases 或本轮代码变更。

## 1. 设计基线与范围

### 1.1 本版产品边界

当前产品路径为：在 Odoo 内嵌 Agent 中，以当前用户权限读取业务数据，将完整结果留在 Local Data Workspace，由 LLM 通过本地 Python Worker 加工，并以 Odoo 原生 List View 交付。业务模型写入、Office、Pivot 和 Graph 不属于本版范围。

核心架构原则：**LLM 从数据处理者转变为数据处理程序的设计者。** LLM 不接收完整业务数据集并亲自逐行计算；它理解任务、基于 Schema/知识/必要摘要设计 ORM 提取与 Python 加工程序。Odoo ORM 以当前用户权限提取数据，Local Data Workspace 保存本地数据，Python Executor 执行生成程序，Result Delivery 将结果交付为原生 List View，用户判断业务成果。

职责分离如下：

| 责任方 | 负责内容 | 不承担的责任 |
|---|---|---|
| LLM / Responses | 理解任务；利用 Mapping/Skill 与会话上下文；自主选择模型/字段发现、ORM 查询和数据处理步骤；设计查询参数与 Python 程序；解释技术反馈并决定是否继续；生成用户说明。 | 不接收 Local Result 完整行集/全量 ID，不直接连接 ORM 或数据库，不覆盖权限，不验证自己输出的业务正确性。 |
| Odoo ORM / Query Tools | 以当前用户与公司环境执行 `search_records`；遵循 ACL、Record Rules、字段权限；稳定分页并把源数据转换成逻辑列。 | 不替 LLM 制定业务分析步骤，不使用 `sudo()` 扩展业务读取权限，不进行业务结果 Oracle 核对。 |
| Local Data Workspace | 在 Odoo 本地保存输入/输出 Result Set、Schema、顺序、Owner/Run/公司范围、TTL 和登记资源；供 ORM、Worker 与视图路径按授权引用。 | 不规划任务，不推断业务含义，不连接模型上下文，不写回源业务模型。 |
| Python Executor / Worker | 父进程验证 refs、经受限 IPC 分页提供本任务数据、隔离执行 LLM 生成程序、校验输出结构并写入新 Result Set；失败时回滚本次输出。 | 不持有 ORM Environment、业务 Recordset、数据库连接或生产凭据，不自行查业务数据，不决定用户业务规则。 |
| Result Delivery / View Generator | 基于直接模型或 Result Set 创建原生 List/Search View 与 Window Action，绑定用户资源访问范围并返回可直接打开的链接。 | 不承担计算、客户归属推导、数据集合正确性核验或业务验证门禁。 |
| 用户 | 查看交付视图，判断记录范围、业务含义及结果是否满足任务；作出后续业务决定。 | 不要求 Runtime 代替用户确认业务正确性。 |
| 管理员 | 在 Odoo 原生界面编辑草稿、比较版本、发布或恢复 Mapping/Skill，并查看运行加载记录。 | 无独立审批角色/工作流；发布知识不授予 ORM、Worker 或其他系统权限。 |

### 1.2 架构约束

- 保留 Odoo 18 ORM、Recordset、Python 标准库、Responses API、Function Calling 和原生 List View 等成熟能力。
- 不建设 Local Planner、业务计算引擎、数据处理 DSL、工作流引擎、业务验证器或独立报表引擎。
- 临时数据模型继续保持无外键；该约束只适用于临时 Result Set/Row 数据表。新增长期知识目录与版本模型可使用正常 Odoo 关系字段。
- 运行时不访问源码仓库。Skill 源码更新建议可由 Codex 等开发工具在工作区中生成，交由管理员审阅并发布。
- 工程建设依据限于明确的冻结 SRS 需求、可复现工程缺陷，或有运行/验证证据支持的通用能力缺口。单次 PVT 失败需先归因，不自动产生功能需求；不设固定任务验证次数或以重复次数作为立项门槛。
- 评估新增组件时，先确认 LLM、Odoo/ERP 或 Python 是否已有可复用能力，并区分知识、模型、工具、工程及部署问题；核对能力是否通用、是否有更简单的成熟方案及是否超出 SRS 范围。该评估原则不构成额外审批工作流。

## 2. SRS 需求到实现追溯

标记解释：**KEEP** = 已存在且有验收/测试证据，原样复用；**IMPROVE** = 有现有实现但与冻结需求尚有差距；**ADD** = 目前没有所需能力；**REVIEW** = 现状/部署适用性需核清后再确定改动；**DEFER** = 不在本版。

### 2.1 Agent、会话与数据工作区

| SRS | 当前实现及证据 | TDD 状态 |
|---|---|---|
| FR-AG-01 | Odoo OWL 客户端、Controller、`wd.agent.thread`、`wd.agent.message` 支持内嵌 UI、Thread、Message 和附件。 | KEEP |
| FR-AG-02 | `agent_runtime.py` 通过 Responses API 与 Conversation API 维护对话，请求、工具调用与 Function 输出在一次 Runtime 回合中串接。 | KEEP |
| FR-AG-03 | Thread 绑定当前用户和公司；消息保存 `context_snapshot`；Runtime 准备页面/任务上下文。上下文内容需持续核查敏感性和最小必要性。 | KEEP / IMPROVE |
| FR-AG-04 | Runtime 暴露 `discover_models`、`describe_model`、`search_records`、`transform_result`、`execute_local_script`、`create_view`；调用顺序由模型决定。 | KEEP |
| FR-AG-05 | Thread 保存 `openai_conversation_id`，PVT-10 连续任务可在同一 Thread 完成四轮交付；没有独立查询状态引擎。后续任务语义继承的边界仍需依据实际对话历史完善。 | IMPROVE，复用原生 Thread/Conversation |
| FR-AG-06 | Local Result 引用由 `run_key`、`owner_id` 与 TTL 校验；Worker 只收到本次工具显式给出的 refs。 | KEEP |
| FR-DW-01 | `search_records` 当前用户 ORM 查询；`result_mode=local` 完整稳定分页，无人为总行数上限。PVT-05/06/07 验证真实链路。 | KEEP |
| FR-DW-02 | `columns` 支持可读 Many2one 标量路径投影、逻辑键/标题/类型/可见性和排序；One2many/Many2many 扇出不支持。CC-02、PVT-06/07 有证据。 | KEEP；扇出作为已知边界，不在本 TDD 扩大 |
| FR-DW-03 | 每次本地查询形成 Header/Typed Row，模型仅得到引用、Schema、行数及摘要。 | KEEP |
| FR-DW-04 | 可形成多个独立输入结果集，脚本可读多个 refs；每次 `execute_local_script` 只形成一个新输出 Result Set。PVT-08 已技术验收。 | KEEP |
| FR-DW-05 | Header + Typed Row；当前 32 个逻辑列槽，不动态创建任务模型。 | KEEP；32 是现有限制，非永久产品上限 |
| FR-DW-06 | Header/Row 不建数据库外键；owner/run/company 等通过 Integer/Char/Json 逻辑标识保存；Record Rule 隔离。 | KEEP，CC-01 |
| FR-DW-07 | Header 保存资源引用与 30 天 TTL；Scheduled Action 清理结果行及其登记的 Action/View。 | KEEP，CC-01 |
| FR-DW-08 | 普通用户对结果只读；内部接口窄范围写入 Agent 临时表。生成视图资源通过当前用户归属组限制。 | KEEP |
| FR-DW-09 | ORM 查询经 `check_access('read')` 与当前环境读取；View Generator 创建自有 Action/View 使用内部 sudo，未以 sudo 扩大源业务查询权限。 | KEEP；任何内部 sudo 继续限定于自有资源 |
| FR-DW-10 | 仅 Agent 临时模型可写；业务模型写入不开放。未来业务写入准备路径写入 SRS 未来规划。 | KEEP 当前只读边界；业务写入 DEFER |

### 2.2 Python Worker 与视图交付

| SRS | 当前实现及证据 | TDD 状态 |
|---|---|---|
| FR-PY-01 | Responses Function `execute_local_script(result_refs, script)`。 | KEEP |
| FR-PY-02 | `local_script_executor.py` 先验证当前用户、Run 和有效期；子进程只接收脚本、refs 和窄 RPC，不接收 ORM Environment。Prototype-01 有隔离验证。 | KEEP |
| FR-PY-03 | Worker 以分页 `dataset_schema` / `dataset_rows` 读输入；常规 Python 执行本地处理，完整行不进模型。 | KEEP |
| FR-PY-04 | `start_result` / `write_rows` / `finish_result` 创建一个新结果集；savepoint 保障执行失败回滚。 | KEEP |
| FR-PY-05 | Function 返回新 ref、Schema、输入/输出行数、页数/批次和耗时，不返回行内容。 | KEEP |
| FR-PY-06 | 当前依赖 macOS `sandbox-exec`，30 秒 CPU、60 秒墙钟、脚本及消息帧大小限制、8 秒 ORM 查询语句超时和异常回滚；没有形成生产部署适配。 | IMPROVE：只补生产宿主运行适配；不建设跨平台安全平台 |
| FR-PY-07 | Integer/Float 槽可保留 Null 与 0 的区别；数值为 Float 槽使用 Python 浮点类型；当前 Boolean 槽无法区分 Null/False。无隐式单位/币种/业务舍入。 | KEEP 已实现语义；Boolean Null 为 REVIEW/后续真实需求驱动 |
| FR-PY-08 | Tool 错误回 Runtime；LLM 可自主编辑脚本再调用。工具没有 PVT 专用脚本和本地业务验证器。 | KEEP |
| FR-VG-01 | `create_view` 直接模型模式创建原生 List/Action，接收 Model/Domain/Fields/Order。 | KEEP |
| FR-VG-02 | `result_ref` 模式为 Result Row 建原生 List/Search View 与 Window Action；旧 `result_refs` Recordset 合并去重分支保留。 | KEEP |
| FR-VG-03 | Schema 逻辑列提供标题/类型/排序；浏览器使用 Odoo List View。PVT-05/06/07 用户确认结果展示。 | KEEP |
| FR-VG-04 | 数据处理在 ORM/Worker；View 负责展示、搜索、分页，不做业务验证。 | KEEP |
| FR-VG-05 | 用户归属组、固定 Header Domain、资源登记、TTL 清理。 | KEEP |
| FR-VG-06 | `view_generator_utils.py` 区分字段不可用、关系路径、排序、ACL 等错误；PVT-07 缺陷修复有回归证据。 | KEEP |

### 2.3 Knowledge Management 与诊断

| SRS | 当前实现及证据 | TDD 状态 |
|---|---|---|
| FR-KM-01 | 六套 Mapping 和五份 Skill 为 Markdown 文件；无统一稳定目录项、版本状态及 Odoo 编辑界面。 | IMPROVE 当前文件资产；ADD 统一知识目录与原生维护 UI |
| FR-KM-02 | `agent_runtime.py` 的 `_BUSINESS_SKILL_FILES` 以静态表将部分 Mapping 文件关联到 Skill；Package Skill 与该表不匹配，联系人与产品 Mapping 没有 Skill。 | ADD 可维护关联；不删除/重写现有内容 |
| FR-KM-03 | 现有 Mapping/Skill 源于真实源码及 Registry；质量及源码依据不统一。 | IMPROVE 迁移/补元数据时按源码复核，不推测业务规则 |
| FR-KM-04 | `_BUSINESS_MAPPING_RULES` 以别名/模型做静态自动选择，复合入库/出库有显式同义词；未综合知识关联、页面上下文且难以由管理员维护。 | IMPROVE 简单选择输入和可维护元数据；不建设 NLP/向量引擎 |
| FR-KM-05 | Agent UI 没有知识选择模式、手工多选或全部加载入口。 | ADD |
| FR-KM-06 | 现有静态映射会随命中 Mapping 加载部分 Skill，未普遍按 Skill 关联自动加入 Mapping、也无可靠发布态过滤/去重契约。 | ADD/IMPROVE |
| FR-KM-07 | 当前无 Odoo 原生 Mapping/Skill 目录与维护 List/Form。 | ADD |
| FR-KM-08 | 当前没有版本历史、管理员发布、比较和恢复。 | ADD |
| FR-KM-09 | 生产 Runtime 无源码仓库访问及 AI Skill 更新审核流程。 | ADD 管理员草稿审阅/发布界面与元数据；草稿由 Codex 等开发工具可在外部生成，不增生产仓库访问 |
| FR-KM-10 | 当前文档缺少统一源码路径、Git revision/内容摘要字段。 | ADD 元数据；不加自动监听 |
| FR-KM-11 | Runtime 日志能记录实际输入/响应，但没有稳定的版本号/内容哈希加载清单与每个 Run 的知识快照。 | ADD Run/Message 关联的轻量 manifest |
| FR-KM-12 | 静态文件缺失可能在准备输入阶段失败；无知识资源级的启用/缺失诊断。 | ADD 有明确文档标识的加载结果及错误日志 |
| FR-KM-13 | Runtime Prompt 声明资料是业务知识，权限由工具与当前用户决定；需在知识管理 UI 及发布说明中保持该边界。 | KEEP 原则并纳入内容管理说明 |
| FR-LOG-01 | `runtime_logging.py` 及 Runtime 逐次写入请求序号、模型、可见输入/输出、Token、耗时。 | KEEP |
| FR-LOG-02 | Runtime 记录工具名、参数、返回/异常、耗时及后续响应链路。 | KEEP |
| FR-LOG-03 | ORM 页、脚本和视图写摘要行数/批次/时间；不存业务全量行。 | KEEP；事件字段持续一致化属于可选 IMPROVE，不新建监控平台 |
| FR-LOG-04 | JSON Runtime 事件通过 logger 刷新，诊断不随业务事务回滚丢失；任务终止事件保留。 | KEEP |
| FR-LOG-05 | 现有脱敏函数处理凭据与敏感信息；日志周期由部署运维配置。 | KEEP；仅修复可复现泄漏 |
| FR-LOG-06 | 当前没有每 Run 的 Mapping/Skill 版本清单。 | ADD，纳入知识 manifest |

### 2.4 非功能和原则追溯

| SRS 条目 | 对应实现/决策 | TDD 分类 |
|---|---|---|
| DP-01 用户任务完成为评价依据；单次失败不自动成需求 | PVT 报告区分技术交付和业务 PASS；PVT-02/PVT-09 未通过不派生专项修复 | KEEP 原则 |
| DP-02 智能与确定性分离 | Responses/Function Calling 与确定性 ORM/权限/保存/View 分层 | KEEP |
| DP-03 复用 ORM/Python，禁止自建数据处理引擎 | 本地脚本路径替代已取消的 CC-04/05 自定义协议 | KEEP |
| DP-04 当前权限，不 sudo 绕过业务 ACL | `_model_for_read` 和 Runtime 用户 Environment；sudo 仅限系统配置或 Agent 自有存储/资源 | KEEP |
| DP-05 完整数据本地、模型只收引用/Schema/摘要 | Local Result 及 Worker RPC | KEEP |
| DP-06 Worker 无 ORM Environment | Worker/父进程 RPC 边界 | KEEP |
| DP-07 本地保存不表示业务模型写入 | 当前工具只写 Agent Result Set | KEEP |
| DP-08 View 不计算/判定业务正确性 | View Generator 只生成 Action/View | KEEP |
| DP-09 权限与技术有效性保留，不增加业务门禁 | 当前 ACL、结果权限、脚本回滚、结构检查 | KEEP |
| DP-10 Mapping/Skill 不扩大权限 | Prompt 和工具权限分层；知识内容作为数据 | KEEP |
| SRS §6 临时数据结构、无 FK、owner/TTL/Null | `result_set.py`, `wd_agent_rules.xml`, cron；CC-01 | KEEP |
| SRS §7.1 安全权限 | ORM 权限与 Worker 输入引用校验已实现；生产 Worker 平台待适配 | KEEP + IMPROVE |
| SRS §7.2 完整处理/结构/不隐式转换/无业务 Oracle | ORM 稳定分批、输出 Schema 类型检查、本地脚本；PVT Oracle 只在开发环境 | KEEP |
| SRS §7.3 可诊断性 | Runtime JSON 事件，run/thread/message/request/tool 关联；知识版本 manifest 尚缺 | KEEP + ADD |
| SRS §7.4 性能边界 | 工具记录耗时、页数和行数；不设固定总行上限，也不承诺未经基准的 SLA | KEEP |
| SRS §8/9 已实现/限制 | 本文 §3、§8 | KEEP/IMPROVE/REVIEW |
| SRS §10 未来规划 | Office、Pivot、Graph、业务 ORM 写入均不列入本版设计实现 | DEFER |
| SRS §11 报告/验收原则 | PVT 报告与用户判断分离；每项执行报告是开发/验收交付，不是 Runtime 功能 | KEEP |

## 3. 当前架构与执行链路

### 3.1 逻辑架构

```mermaid
flowchart LR
    U[Odoo 用户] --> UI[OWL Agent UI]
    UI --> C[Controller]
    C --> T[Thread / Message]
    T --> R[Agent Runtime]
    R <--> OAI[OpenAI Responses / Conversation]
    R --> K[Knowledge Resolver\n当前静态 Mapping / Skill]
    K --> R
    R --> D[ORM tools\ndiscover / describe / search]
    D --> DB[(业务模型\n当前用户权限)]
    D --> W[Local Data Workspace\nHeader + Typed Row]
    R --> X[Python Worker Broker]
    X <--> P[隔离 Python Worker\n仅本任务 Result Set]
    X --> W
    R --> V[View Generator]
    W --> V
    V --> A[ir.ui.view + Window Action]
    A --> UI
    R --> L[Runtime Diagnostics]
    K --> L
    X --> L
    V --> L
```

知识管理完善后，`Knowledge Resolver` 从持久化 Mapping/Skill Catalog 读取已发布版本，不再依赖 Runtime 静态文件映射；其职责限于选择、去重、解析关联和构造清单，不调用独立规划 Agent，不生成业务查询计划。

### 3.2 任务执行序列

1. UI 将用户消息、Thread ID、用户当前可选知识模式及必要页面上下文送入 Controller。Controller 按登录用户创建/读取 Thread 和 Message；不能由客户端指定其他用户的归属。
2. Runtime 创建 `run_id`，读取已配置模型/API Key，复用 Thread 的 OpenAI Conversation；首次会话创建原生 Conversation。
3. Runtime 解析当前 Run 实际选择并注入的 Mapping/Skill（当前版本通过 `_prepare_user_input` 静态规则），构造任务输入。Runtime 尽可能在首个 Responses 请求前记录该 Run 的 Manifest；诊断日志写入失败时使用既有回退、标明证据缺失，并继续用户任务。Manifest 不声称覆盖同一 Conversation 的历史知识。
4. Responses 可返回普通文本或 Function Calls。Runtime 逐项执行本地工具，记录输入/输出、Token、耗时及异常；工具输出作为 Function Call Output 交还同一 Conversation，模型可继续请求工具或结束。系统不固定 `describe → search → create_view` 等调用链。
5. 模型若选择查询，`search_records` 在当前 Odoo Environment 调用 ORM，应用 ACL/Record Rules/当前公司环境。Sample 路径保留有限样本行为；Local 路径以稳定顺序分页，把完整投影写入 Header/Typed Row，只把 `result_ref`、Schema 和计数交回模型。
6. 模型可对多个当前任务 refs 调用 `execute_local_script`。父进程校验所有引用的 User/Run/TTL，建立 savepoint 并启动隔离 Worker。Worker 通过 `dataset_schema`、`dataset_rows` 取页，利用 Python 处理，再用 `start_result`、`write_rows`、`finish_result` 生成一个新的 Result Set。父进程按 IPC 读请求并执行受限的本地结果读取/写入；不会向 Worker 暴露业务 ORM。
7. 模型使用 `create_view`：直接业务模型路径将 Model/Domain/Fields/Order 交给 View Generator；结果路径只允许固定 Result Row 模型及 Header 范围。生成的 View/Action 注册到 Header 并返回可直接打开的 Odoo URL。
8. Odoo 页面打开原生 List View。Odoo 负责分页、搜索及交互；用户自行判断业务结果。Runtime 不读取视图结果进行业务 Oracle 核验。
9. 每个 Function/Responses/本地处理过程均尝试写关联 Runtime 诊断事件。知识清单完善后，Run 的 Manifest 与 Message/请求日志共同记录本 Run 实际注入版本；诊断写入异常走现有回退机制，不阻断模型请求或用户任务。过期后 Scheduled Action 按 Header 清理自有 Action/View/Rows/Header。

### 3.3 失败与事务边界

- ORM 权限失败、模型/字段/关联路径/排序错误按技术错误分类返回；不将技术问题误报为业务无结果或权限拒绝。
- Worker 异常在父进程 savepoint 下回滚本次新输出，不修改输入结果集和源业务记录；任务报告保留异常类型、Worker 时间与失败阶段。
- 诊断日志为事务外持久证据，不随 Odoo 业务事务回滚丢失；日志只保存必要摘要，并通过脱敏函数过滤敏感内容。
- UI 链接技术可用性和用户业务判断分开；只有用户明确验收时，报告才标业务 PASS。

## 4. 组件职责与现有代码

| 组件 | 现有实现 | 确定性职责 | 设计状态 |
|---|---|---|---|
| Odoo UI | `views/wd_agent_views.xml`, `static/src/js/wd_agent_action.js`, `static/src/xml/wd_agent_action.xml` | 输入任务、显示 Thread/Message/附件/链接 | KEEP；知识选择 UI 为 ADD |
| Controller/API | `controllers/main.py` | 认证、用户范围 Thread/Message 操作、响应流和动作交付 | KEEP；扩展知识选择参数时沿用用户授权校验 |
| Thread/Message | `models/agent_thread.py`, `models/agent_message.py` | 会话归属、上下文快照、Provider Conversation ID、消息和使用量 | KEEP；Message 增加知识选择/manifest 字段属 ADD |
| Runtime | `models/agent_runtime.py` | Responses 生命周期、工具 Schema 与分发、上下文准备、诊断 | KEEP；静态 Knowledge Resolver 替换为 Catalog Resolver 属 IMPROVE/ADD |
| ORM Query | Runtime 中模型/字段发现及 `search_records` | 当前用户 ORM 权限、字段验证、分页、投影和样本兼容 | KEEP；PVT 已验收工具不重写 |
| Local Data Workspace | `models/result_set.py`, `security/wd_agent_rules.xml`, `data/view_generator_cron.xml` | Header/Typed Row、User/Run 范围、读写内部 API、资源登记、TTL 清理 | KEEP，CC-01/02 |
| Result 投影 | Runtime `_search_records_local` 与 `_transform_result` | 源字段投影、有限计算/筛选/排序、兼容路径 | KEEP；复杂加工以 Worker 为主，不扩成自定义引擎 |
| Python Worker Broker | `models/local_script_executor.py` | Result Ref 验证、IPC、ORM 受限代理、批量读写、savepoint、超时/诊断 | KEEP；平台 launcher 生产适配 IMPROVE |
| Python Worker | `tools/local_python_worker.py` | 无 Odoo import 的隔离子进程、Python 脚本 API | KEEP；只调整为目标部署环境可用的启动适配 |
| View Generator | `models/view_generator.py`, `view_generator_utils.py` | 原生 List/Search View、Action、访问组、技术错误分类、资源登记 | KEEP，CC-02、PVT-07 |
| Runtime Diagnostics | `models/runtime_logging.py` | 脱敏、序列化、Token、请求/工具事件及日志 flush | KEEP；增加知识版本/请求清单关联 ADD |
| Mapping/Skill 内容 | `mappings/*.md`, `skills/*/SKILL.md` | 业务语义、模型关系、粒度和查询方法 | KEEP 现有有效知识；管理与选择机制 ADD |
| Skill/Mapping Catalog | 当前不存在 | 维护身份/关联/版本/发布状态/来源元数据 | ADD |
| Office/Hosted CI | 旧 Runtime 可选路径及遗留代码 | 不属于 SRS v1.0 本产品加工路径 | REVIEW 是否在部署配置中禁用；不扩展；新 Office 功能 DEFER |

## 5. 数据模型

### 5.1 现有会话模型

`wd.agent.thread` 保存 `user_id`、`company_id`、`active`、消息关系和 `openai_conversation_id`。`wd.agent.message` 保存 Thread、角色、正文、`context_snapshot`、附件、Provider Response、模型、Usage 和 Action URL。现有 Thread/Conversation 已足以承载同一会话连续交流；不增加独立查询计划、查询状态或上下文图模型。

**知识管理差距的最小扩展：** 在 Message（或当前已有的同一 Run 记录承载处；实现前选定且保持单一真相源）保存用户选择模式/选择 IDs，并写入解析后的 `knowledge_manifest_json`。不单独新增 Run/Workflow 模型，除非源码审查发现现有 Message 无法稳定承载一次 Run 的关联。

### 5.2 现有临时结果集

| 模型 | 现有逻辑字段与职责 | 不变约束 |
|---|---|---|
| `wd.agent.result.set` | `result_ref` 唯一标识；`owner_id`、`run_key`、`company_ids_json`、`schema_json`、`row_count`、`resource_refs_json`、`created_at`、`expires_at`。关闭 `_log_access`。 | 不加数据库外键或 `Many2one`；Header 是登记和 TTL 源；30 天清理；只通过内部权限范围读写。 |
| `wd.agent.result.row` | `result_set_id`、`owner_id`、`sequence` 及 32 组 `Char/Integer/Float/Date/Datetime/Boolean` Typed Slot。关闭 `_log_access`。 | 不加数据库外键或 ORM 关系字段；owner 直接存行；稳定顺序为 `sequence, id`；数值 Null/0 继续区分。 |

槽位上限和 Boolean Null/False 的现状作为实现限制记录，不借本 TDD 触发无数据依据的重构。脚本必须声明输出 Schema；父进程校验列、类型、行结构后分批写入。结果内容是快照，不随源模型变化自动刷新。

### 5.3 新增长期 Knowledge Catalog（设计）

SRS 要求 Odoo 原生 List/Form 管理、关联、版本审阅和运行加载追溯。建议增加两个普通持久模型；此处为 TDD 逻辑方案，不触及临时结果无外键约束。

| 建议模型 | 主要字段 | 规则 |
|---|---|---|
| `wd.agent.knowledge.document` | `code`（稳定且唯一）、`name`、`kind`（mapping/skill）、`active`、`scope/aliases/models/source metadata`、`current_published_version_id`、Skill→Mapping 多对多关系 | Odoo 原生 List/Form；管理员组可管理，Agent 普通用户只读目录/选项所需最小字段；发布状态单一、可见；禁用不删历史；不自动读取任意文件路径。 |
| `wd.agent.knowledge.version` | `document_id`、递增 `version_no`、`state`（draft/published/history）、`markdown_body`、`content_sha256`、`source_refs_json`（源码路径、Git revision/diff 摘要）、变更摘要、创建者/发布时间、可选 `based_on_version_id` | Draft 可编辑；发布版本内容不可原地覆盖；管理员发布时更新文档当前版本指针；恢复时可重新选用历史已发布版本，并记录操作时间/操作者。不设置独立审批人、审批状态或审批工作流。可用标准持久关系字段。 |

具体 Odoo 字段关系、访问 ACL、视图 XML、迁移策略及版本并发保护在后续实施设计中定稿。不得在本轮假设这是当前已有模型。

### 5.4 Knowledge manifest

Knowledge Manifest 仅表示当前 Run 中 Runtime 实际选择并注入的 Mapping/Skill，不代表模型只能利用该清单。沿用 OpenAI Conversation 时，模型仍可能利用同一 Thread/Conversation 中更早的消息及其历史知识；Manifest 不对完整历史上下文作清空、裁剪或来源穷尽性声明。本设计不新增上下文管理引擎。

每次用户任务解析并确定当前 Run 的知识后，Runtime 应尽可能在**首次 Responses 请求之前**完成以下两处记录：

1. 为现有 `wd.agent.message` 增加 `knowledge_manifest_json` 字段并尝试写入完整 manifest，作为应用内可查询记录；不新建 Run 管理模型。
2. 使用现有 `runtime_logging.py` 的事务外 `log_runtime_event()` 写入 `knowledge_manifest_resolved` 事件并 flush 当前 logger handlers。事件中记录 `run_id`、Thread/Message、模式、每份知识的稳定 ID、版本 ID/版本号、内容 SHA-256、选择来源/原因、警告，以及用于标识首个模型输入的请求序号；不把知识正文或业务数据复制进该事件。

正常路径中，上述记录尝试先于 `client.responses.create()`。现有日志函数在 Odoo ORM 事务之外写 JSON 并 flush；因此当外部日志写入成功时，即使后续请求失败、超时、中断或 Message/业务事务回滚，外部 Runtime 日志仍留有已解析的知识清单。若任务在知识解析前失败，应记录 `knowledge_manifest_resolution_failed`；不得伪报清单已加载。若单纯的诊断日志写入失败，按现有 `log_runtime_event()` 回退机制记录 `WD_AGENT_RUNTIME_LOG_WRITE_FAILED`，如 Message 仍可写则将诊断状态标为缺失/失败；**不阻断首个或后续 Responses 请求，不因诊断日志异常终止用户任务**。不得把日志写入失败描述为成功留痕。若应用内记录和外部日志都无法保存，按可用通道如实报告证据缺失；不增加新的日志平台或运行时门禁。

在首次请求前应记录将要发送的当前 Run 知识块中各正文摘要及合并知识块 SHA-256；可用时，`responses_request_started` 与后续 Responses/Function 事件关联同一 `run_id` 和 `knowledge_manifest_sha256`，以核对当前 Run 的注入内容。后续 Conversation 历史内容可能仍在模型可见上下文中，但不纳入当前 Run Manifest，也不要求新增机制完整追踪或清除历史知识。

Manifest JSON 建议结构：

```json
{
  "mode": "auto|manual|auto_plus_manual|all",
  "resolved_at": "UTC timestamp",
  "documents": [
    {
      "kind": "mapping|skill",
      "code": "stable-code",
      "version_id": 12,
      "version_no": "3",
      "sha256": "content digest",
      "selection_source": "automatic|manual|skill_mapping_relation|all-enabled",
      "reason": "brief deterministic metadata match"
    }
  ],
  "warnings": []
}
```

Manifest 指向当前 Run 实际构造 Prompt 时读取的已发布内容；每条 Responses 请求/工具日志在可用时引用同一 `run_id`/manifest hash。记录哈希及元数据，不复制完整知识正文到每一条日志。若某份知识无法读取或已停用，应记 warning/错误，不能记为已加载。`wd.agent.message` 与事务外 Runtime 事件是双重记录尝试，不增加独立 Runtime Run 管理平台；诊断事件缺失时如实标记，不阻止用户任务。

## 6. 工具与接口契约

### 6.1 Runtime 工具

| Function | 输入 | 输出 | 保留/边界 |
|---|---|---|---|
| `discover_models` | 业务查询词 | 当前用户可读候选模型摘要 | KEEP；当 Mapping/上下文已明确模型时由模型自行决定是否跳过，Runtime 不强制门禁。 |
| `describe_model` | model、字段问题 | 字段类型、可读属性、关系目标摘要 | KEEP；不建立本地模型目录的替代品。 |
| `search_records` | model、domain、order；sample/local；列定义；result_field/兼容参数 | Sample 摘要，或 local 的 ref/schema/count/page/batch/time | KEEP。Local 不设固定总行上限，稳定分批。Many2one 标量投影；不支持关系扇出。业务数据按调用用户权限读取。 |
| `transform_result` | 一个 result_ref、筛选/现有限定计算/排序 | 一个新的独立 ref 与 Schema/计数摘要 | KEEP 兼容能力；Join/Union/分组/日期扩展已被用户取消，不实现。 |
| `execute_local_script` | 一个或多个当前任务 `result_refs`、脚本文本 | 一个新的 ref、Schema、读写计数/批次/耗时/错误 | KEEP。只访问给定结果集；一个调用一个输出集；不暴露任意 Python ORM/数据库接口。 |
| `create_view` | direct mode: model/domain/fields/order；result mode: result_ref/逻辑 fields/order_by | Action/View 信息与可直接打开链接 | KEEP。仅 List；服务器固定结果模型和 Header Domain。直接模型与本地结果模式保持不同字段能力。 |
| `export_records` / Hosted Code Interpreter | 旧文件导出路径 | Provider 文件/CI 路径 | REVIEW：确认生产 v1 是否关闭；不是当前加工架构或新建设目标。 |

不引入新的数据处理 Function、任意 ORM 脚本工具或 Skill Runtime 插件机制。工具错误必须真实、结构化和可诊断，不得把字段或排序错误映射成 ACL 错误。

### 6.2 Worker IPC

现有子进程 Worker 向父进程发请求，父进程是唯一数据代理。对脚本公开的 Python API：

| API | 用途 |
|---|---|
| `dataset_schema(result_ref)` | 读取该任务已授权 Result Set 的逻辑列 Schema。 |
| `dataset_rows(result_ref, page_size=500)` | 分页读取本地输入行；实际查询同时受 allowed refs、owner、run、TTL 约束。 |
| `start_result(columns, order_by=[])` | 声明唯一输出 Result Set 的列类型、标题和排序。 |
| `write_rows(rows)` | 分批提交符合 Schema 的行；不允许写回输入行或源业务模型。 |
| `finish_result()` | 完成并封存输出集；未成功完成时 savepoint 回滚新结果。 |

Worker 不直接连接数据库。父进程内部 ORM 读取临时表属于 Workspace 的必要实现；其 `sudo()` 使用必须限制在此内部模型并经过 Header/owner/run/TTL 验证，不能作为业务读取权限路径。

## 7. Knowledge Management 设计

Knowledge 内容与 Local Data Workspace / Python Worker 可以并行建设；知识目录的图形化管理或版本管理不构成 Workspace/Worker 开始工作的先决门槛。本 TDD 定义目标产品能力，不规定 CC 的实施顺序。

Knowledge 的事实来源应可追溯。源码、Registry 和技术设计可确认模型、字段、关系及代码实际行为，但不自动等同于企业业务政策；若源码与已批准业务规范冲突或业务口径未确认，应记录差异并待业务负责人确认，不由 AI 或 Skill 草稿自行定为正式规则。

Mapping 按业务对象组织，说明适用范围、主模型与关系路径、数据粒度、客户/项目/货主等归属及关键数据口径，不重复罗列全部普通技术字段。Skill 说明领域模型层级、关键字段和状态语义、查询方法、计算规则、常见误解与技术边界；内容应可复用于同类任务，不写单一 PVT 的固定答案或查询脚本。知识来源可包含已批准业务规范、SRS/TDD、源码、Registry、用户手册及经确认的业务案例；各种来源用途和不确定性须明确区分。

### 7.1 内容选择模式

| 模式 | 解析规则 |
|---|---|
| Auto | 根据任务词、可维护的业务别名/模型元数据、当前 Odoo 页面上下文及资料关联筛选已启用且已发布内容。复合业务可返回多个领域资料。仅采用可解释的元数据匹配，不建设意图识别、知识规划或语义检索引擎。 |
| Manual | UI 允许用户在提交前多选 Mapping 和 Skill；保留用户明确选择的有效资料，不再用 Auto 相关性规则将其过滤；选定 Skill 自动带入其当前已发布且启用的关联 Mapping；重复资料按稳定 code/version 去重。 |
| Auto + Manual | 先解析 Auto 候选，再合并手工选择并去重；记录各文档的来源。 |
| All | 加载当前用户有权使用的全部已启用且已发布 Mapping 和 Skill；不加载 Draft/停用或用户无权使用的版本。UI 明确显示模式及资料数量。 |

自动选择沿用现有别名、模型线索与当前上下文能力并把静态表改为维护数据；补入 Skill/Mapping 关联、复合领域元数据和选择原因。它不是“确保业务答案正确”的分类器，也不阻止模型使用 `discover_models` 或动态探索。没有匹配知识时允许继续依赖工具探索。

### 7.2 Skill 与 Mapping 关联

- 一个 Skill 可关联多个 Mapping；一个 Mapping 可关联多个 Skill。
- 明确手选的 Skill 与自动选出的 Skill 都触发已发布关联 Mapping 自动加载；手选 Mapping 可独立存在。
- 资料正文以稳定顺序输入 Responses，不重复拼入同一版本；选择结果写入 manifest。
- 如资料太长，当前 TDD 不引入摘要模型/上下文压缩服务；可在资料维护时组织内容，具体 Context 容量限制沿用 Provider 与 Runtime 实际限制并在运行日志显示错误。
- Skill 说明业务知识与 ORM 查询方法，不是代码，不扩展 Tool Schema 权限。

### 7.3 版本编辑、发布、比较与恢复

1. 管理员在 Odoo Form View 创建/编辑 Draft Markdown，维护来源路径、Git revision/diff 摘要和 Mapping 关联。
2. 管理员在同一界面比较 Draft 与当前/历史已发布版本；发布动作将 Draft 内容固化为新的 Published Version 并切换当前版本指针。
3. 已发布版本内容不可原地修改。需要调整时编辑新 Draft；不增加独立审批角色、审批状态机或工作流。
4. 管理员可通过选择历史发布版本恢复当前知识版本。恢复保留所有历史内容，并记录恢复者、时间及目标版本；无需创建新审批流程。
5. 任务开始时解析并固定一次已发布版本快照。任务中途即使管理员发布或恢复新版本，当前 Run 的 Prompt 和 manifest 仍保持已读取内容。
6. Knowledge 版本独立于业务模块版本管理，不要求版本号机械同步；更新草稿应保留仍然有效的已确认业务知识，并标出需要业务确认的差异。

### 7.4 AI 辅助源码更新

- Codex、开发者工具或授权维护者可在开发工作区读取现有 Skill、相关最新源码和 Git Diff，生成 Markdown Draft 与差异；更新时保留仍有效的既有知识，并显式标出仅能从代码确认的技术行为及未确认的业务规则。
- Draft 可由维护者在 Odoo 管理 Form 粘贴/导入/上传；保存来源路径、基线 Skill 版本、Git commit/diff hash 与工具生成说明。
- Odoo 管理员逐段审阅、修改、驳回或发布；不得自动监听源码、自动抓取任意 Git Repo、自动合并或自动发布。
- 生产 Runtime 不持有 Git 凭据、不访问源码工作区/远端仓库；运行 Agent 不可通过用户任务触发源码读取。
- 正式 SRS 不要求在生产 Odoo 内嵌入代码生成模型或“AI Skill 更新 Agent”。

### 7.5 权限与审计

知识目录 List/Form 仅现有 Odoo 管理员组可写/发布；不增加独立审批人或审批工作流。运行用户只可选择可用资料并读取发布正文。访问规则不能依靠 Markdown 指令。发布、恢复、启停和关联修改记 Odoo 审计用户/时间；每个 Agent Run 的 manifest 记录实际内容身份与 hash。

## 8. Python Worker 生产部署适配

### 8.1 当前状态

当前 `local_script_executor.py` 直接调用 macOS `sandbox-exec`。当前子进程使用最小环境变量、`cwd=/`、关闭继承文件描述符；Worker 设置 CPU/文件描述符/文件大小等限制；父进程负责墙钟超时、IPC 帧上限、Result Set ORM 分页、8 秒 SQL statement timeout 和 savepoint 回滚。实现、组件测试和 PVT-08 证明原型链路可完成本地数据加工，但**不证明它适合 Ubuntu/Linux 生产环境，也不构成生产安全认证**。

本次环境核实区分开发宿主与生产目标：当前工作区执行宿主为 macOS/Darwin；仓库中没有生产主机 inventory、Ubuntu 版本、systemd unit 或容器运行配置，且本轮没有可用的远程生产主机诊断通道。按本次任务提供的部署事实，TDD 将正式目标环境定为 **Ubuntu/Linux**。具体 Ubuntu release、内核、cgroup 模式、Odoo 服务账号、Podman 是否已安装及 rootless 容器限制仍须在目标服务器验收时读取并归档；不得将当前 Mac 的运行能力当作生产环境证据。

### 8.2 Ubuntu/Linux 最小适配方案

生产 Worker 优先采用 **Ubuntu 上的 rootless Podman 临时容器** 作为技术适配方案。它是现有 Worker 子进程的启动/隔离替换，不改变 Function Calling、父进程 ORM broker、IPC 结构、Python 数据加工脚本 API 或 Result Set 存储模型；不建设通用跨平台执行框架或 Job Platform。Podman 是优先方案而非已验证的生产事实，最终适配依据实际部署环境的 L4 验证确认。

执行形态：Odoo `local_script_executor` 通过 argv 启动一次性容器，Worker 和固定 Python Runtime 放在部署镜像中；通过 stdin/stdout 连接现有 JSON 行帧协议。运行时不挂载业务数据库目录、Odoo 配置、源码仓库、宿主 Home、容器 socket 或凭据目录，也不从网络拉取镜像。镜像应在部署时构建/分发并按 digest 固定。

生产容器约束：

- 使用非特权用户命名空间，容器内非 root 用户运行；capabilities 全部移除，不启用特权模式。
- 网络命名空间关闭外部网络（Podman `--network=none`）；只读 Root FS；Worker 镜像只含 Python 标准库和 Worker 文件；只开放父进程所需 stdin/stdout，不开放端口。
- 不注入 Odoo/数据库/API 环境变量或秘密；不挂载宿主路径。若脚本需要临时文件，只提供容量受限、容器结束即销毁的临时文件系统。
- 为每次执行设置 cgroup CPU、内存、PID 配额和墙钟超时；具体内存/CPU 数值根据生产主机和真实任务峰值确定，不在 TDD 凭空设定。父进程保留 60 秒墙钟截止和 8 秒 ORM statement timeout；Worker 现有 CPU 限制继续保留或由等价 cgroup 限制落实。
- 保留 IPC 单帧限制、脚本字节限制、500 行读取/写入批次、结果 Schema 校验和父进程 savepoint 回滚。容器启动失败、资源配额不可用、隔离配置无法确认时，记录明确工具错误并停止执行；不回退到主 Odoo 进程 `exec/eval` 或未隔离 Python。
- Podman 由 Odoo 服务账户以 rootless 方式调用；不得给 Odoo 服务账户 sudo/root 权限。部署预检验证 user namespace、subuid/subgid、cgroup controller、Podman 版本及内存/PID quota 可用性。

Podman 文档提供 root filesystem read-only、内存/PID limits 等运行参数；这些是该适配路线可用的宿主机制，不代表当前 Odoo 已启用或已通过验证。[Podman `run` 官方手册](https://docs.podman.io/en/stable/markdown/podman-run.1.html) 说明只读文件系统及资源限制参数，并明确 rootless cgroups v1 对部分内存限制不支持，因此目标服务器必须记录并验证 cgroup 模式。

这项适配限定为一个 Ubuntu/Linux Worker launcher 与既有 broker 的集成；不承诺 macOS、Windows 等其它生产平台，也不扩展通用平台抽象。若目标服务账号或实际部署环境无法运行 rootless Podman，记录证据并重新确认该单一 launcher 的适配方式；不扩展其它 Worker 能力、不静默降低隔离要求。当前 macOS `sandbox-exec` 路径保留为 Prototype-01/02 历史验证实现。

## 9. 技术分类与实际差距

### 9.1 KEEP：已验证组件

- Responses API、Function Calling、原生 Conversation、Thread/Message 和现有用户界面。
- 当前用户 ACL 下的 ORM 发现、查询、稳定分批、Many2one 标量投影及 sample/local 兼容路径。
- CC-01/02 的 Header/Typed Row、无外键、用户隔离、Null/0 数值槽、30 天 TTL、资源登记与清理。
- `execute_local_script` 的数据边界、Worker IPC、结果写入与错误回滚，保留原型已知平台限制。
- `create_view` 直接模型和 result_ref 两条 List View 路径，视图归属、链接交付及准确工具错误。
- Runtime 诊断日志、脱敏和事务回滚外记录。
- 六套 Mapping、已有 Skill 正文以及旧接口行为；不是将文件重写为新平台。

### 9.2 IMPROVE：存在但未达冻结需求

- 将 Mapping/Skill 静态选择与 `_BUSINESS_SKILL_FILES` 文件路由收敛为可维护元数据驱动选择；保留当前可用别名/模型知识作为迁移初值。
- Worker 从原型 macOS 启动方式适配到确认的生产宿主 OS/隔离器；保持父子 IPC 与数据接口不变。
- 同一 Thread 上下文继承用现有 Conversation/消息实现；厘清哪些前轮内容通过 Provider 会话自动承接、哪些由 UI 显式带入，不建设第二套上下文存储。
- 诊断日志将 `run_id`、Thread/Message、Responses request 序号、Function Call 和 Knowledge Manifest 稳定关联。
- 原生 UI 在现有对话中呈现知识加载选择及最终已加载清单，不另建 Agent 控制台。

### 9.3 ADD：当前确实没有的需求

- Odoo 原生 Mapping/Skill Catalog List/Form、管理员维护权限和启停。
- Skill↔Mapping 可编辑关联、选择模式（自动/手工多选/自动+手工/全部）及关联 Mapping 自动加载。
- 不可变发布版本、Draft 审核、版本比较/回退、源码依据元数据。
- 每 Run 实际知识版本/哈希 manifest 及加载失败诊断。
- 外部 Codex/开发工具更新草稿的受审阅导入/编辑/发布路径；生产 Agent 无源仓库权限。
- Ubuntu/Linux 生产 Worker Launcher 及 rootless Podman 约束仍需按 §8 在目标服务账号下实施并验证；不属于通用跨平台适配。

### 9.4 REVIEW：先核实，不扩大

- 遗留 Hosted Code Interpreter、`export_records` 路径是否仍能从产品运行配置启用；决定 v1 生产配置如何避免误把旧 Office 路径作为当前产品能力，但不重新实现 Office。
- Ubuntu release、kernel/cgroup 模式、rootless Podman/服务账号可用性及 Worker 内存硬限制；部署 OS 已明确为 Ubuntu/Linux，实际主机配置与资源值待 L4 核实。
- Boolean Null/False 存储是否存在本版真实用户任务需要；SRS 当前明确为已知限制，不因此自动扩展 Typed Row。
- 32 列限制、One2many/Many2many 扇出等实现限制，仅在真实需求证据支持时再提出变更。

### 9.5 DEFER：明确不实施

- Office、Excel、Hosted CI 数据加工路线；Pivot/Graph/Kanban；ORM 正式业务写入。
- 未来如另行批准正式业务写入，可评估复用 Local Data Workspace，按“临时业务数据准备与模拟 → 用户审阅并明确授权 → 由 ERP ORM 按原生权限、业务规则及事务执行”的路径单独设计；Skill 可辅助解释模拟过程，不替代用户决策或构成运行时业务正确性门禁。本项仅记录上位架构方向，不属于 v1.0 设计实现或授权。
- 业务任务规划器、业务正确性核对、Oracle、二次查询验证门禁。
- 自定义多操作数据 DSL、Join/Union/Group/Date 引擎或 Python 的替代执行器。
- RAG、向量数据库、多 Provider、多 Agent、MCP Server、自动源码监听平台、复杂 Skill 平台。
- PVT-02/PVT-09 的任务特定筛选/历史库存推导脚本。

## 10. 已有验收证据与解释边界

| 证据 | 可支持的结论 | 不可据此声称 |
|---|---|---|
| CC-01 / ATR | Header/Row 存储、无 FK、用户隔离、TTL/清理、Null 与数值 0 区分经组件测试。 | Agent 已能理解所有 ERP 业务问题。 |
| CC-02 / ATR | 完整稳定分页、投影/现有限制计算、本地结果和 List View 组件能力及兼容路径通过测试。 | 所有多层关系、Join/聚合都自动适用。 |
| CC-03 / 用户确认 | PVT-05、PVT-06 的用户任务、数据展示与排序通过；PVT-07 第二轮被用户确认通过。 | 所有 PVT 任务都业务通过。 |
| Prototype-01 | Result Set → isolated local Python → new Result Set → List View 核心流程可用；保留 macOS Worker 已知限制。 | 已有生产级跨平台安全方案。 |
| Prototype-02 / PVT-08 | LLM 组织 ORM 提取、脚本加工及 List View 的技术链路完成；PVT-08 正式关闭。 | 产品运行时对统计数值做独立 Oracle 验证。 |
| PVT-02 | 第十轮大多数结果被用户判定不是 Hoymiles 项目，业务归属问题未解决。 | 需要硬编码 Hoymiles 专项逻辑，或一轮失败即要加门禁。 |
| PVT-09 | 脚本与 View 可技术执行，4,005 行本地输入转 674 行输出；无用户业务验收。 | 历史库存事实/货龄业务语义已经证明正确。 |
| PVT-10 | 同 Thread 四轮连续交付视图，验证会话连续对话的技术可能性。 | 现有 Action 被原地编辑或业务字段结果通过用户验收。 |

以上准确状态以 [PVT 总体分析报告 v2](../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md) 和用户确认记录为准。任何未确认的模型结论、使用成本或因果效果不补猜。

## 11. 开发验证与证据原则

后续实施/验收的组件或集成任务应分别验证实际变更范围，并在每项真实任务后形成执行报告和调用链路分析。每份真实任务报告至少记录：任务标识及原始用户任务；运行环境、Odoo/模块版本、模型与可取得的参数；Thread/Message/Run；起止时间与最终状态；实际加载 Mapping/Skill、版本及选择模式；技术交付结果、结果引用/记录数、Action/View 链接及浏览器可用性；用户业务判定及其来源。执行统计记录 Responses 请求和 Function Calling 次数、每次实际输入/可见输出、Input/Cached/Output Token 与 Provider 请求耗时、ORM 查询/本地保存/Python 执行/视图交付用时、工具参数/结果、数据量摘要，以及可取得的实际费用与任务完成质量。费用、Token 或内部执行指标若 Provider/运行环境未提供，应标记为不可获得，不补造；报告内容遵守既有敏感信息脱敏及访问控制。

调用链路分析至少检查：必要、重复及未产生有效结果的调用；模型继续请求的可见原因；多余的模型/字段发现、样本读取、重复数据提取或脚本执行；模型与本地执行的耗时瓶颈；以及是否存在更短但仍满足任务的候选路径。对模型内部决策无法从输入、输出和工具记录证实的部分，标为“推断”或“未知”，不把推测写成事实，也不要求记录 Provider 未公开的内部推理内容。

任务问题按证据区分为业务知识缺失/错误或未加载、基础工具能力不足、可复现工程缺陷、用户意图歧义、模型理解/推理/编排/程序生成能力、环境部署或资源不足等类别；多种原因可以并存。证据不足时保留未确定项，单次失败不自动转化为功能需求。

真实任务报告分别标注技术验收和业务验收，可采用 PASS、PARTIAL、FAIL、BLOCKED、INTERRUPTED、TIMEOUT、NOT VERIFIED 状态；没有用户业务判断时，不得标为业务 PASS。对照模型、知识版本或工具实现时尽量控制其他条件；若同时改变多个因素，明确列出差异，不把结果差异直接归因于单一因素。每轮任务提交后未经授权，不为使任务通过而改动代码、Mapping/Skill、Prompt、工具定义或业务查询规则。

该报告是开发/验收证据，不是生产 Runtime 的 Oracle，不要求 Runtime 自动断言业务结果正确。用户未作出业务判定时状态应标为“未判定”，技术交付 PASS 不替代业务 PASS。不因为单次模型失误自动修改 Prompt、Mapping、Skill、Tool Schema 或增加门禁。

中间 CC 以 L1 自动化测试和必要的 L2 组件集成测试为主；不要求用户验证尚未形成完整功能的中间组件。完整业务功能的真实模型、Runtime、业务数据及 UI 任务验证集中在最终产品集成验收。组件测试复用现有测试模块：`tests/test_result_set_storage.py`、`test_result_projection.py`、`test_view_generator_errors.py`、`test_local_view_results.py`、`test_local_script_executor.py`。本文仅记录验证范围原则，不指定 Implementation Plan、CC 顺序、执行日程或具体 Test Cases。

CC 应围绕已确认的能力缺口或可复现工程问题设置，不为了形式完整人为拆分。代表性任务组完成后形成阶段性总结，记录已验证能力、尚未验证的业务能力、问题分类、性能/成本特征和后续待评估方向；总结属于开发/验收证据，不生成生产 Runtime 判断。

验证任务应来自实际业务需要，覆盖范围可从简单查询逐步延伸到关联、计算、跨数据集处理、历史分析及多轮任务；各类任务的数量和选择依据实际风险及变更影响决定，不设置固定 PVT 数量。不能仅因复杂任务未通过就推断基础架构整体不足，应先结合运行证据确认问题所在。

## 12. 技术验证方案与验收设计

本章规定“如何证明符合 SRS”，不把验证器、Oracle 或测试代码部署到生产 Runtime。验证按需求影响决定是否复用历史证据或补做回归；不设置固定 PVT 次数/重试数，也不因测试轮数决定是否通过。

### 12.1 验证层次

| 层次 | 目的及方式 | 通过标准 |
|---|---|---|
| L1 组件自动化测试 | Odoo TransactionCase/单元测试覆盖单一模型、Resolver、manifest、工具错误、Worker IPC 与结果存储；合成数据测试不依赖大模型。 | 被改组件满足行级标准；错误路径明确；无非预期源模型写入；未改变的 KEEP 组件复用有效证据。 |
| L2 组件间集成测试 | 在既有 `odoo18e_llm` 集成环境，以不同 Odoo 用户、公司、Record Rule、Logger Handler、Responses Stub/捕获器连接 Runtime、知识目录、ORM、Workspace、Worker 与 View Generator。 | 数据及工具沿现有边界流动；Run/知识版本和请求 payload 可关联；失败、事务回滚后保留所要求证据；UI/DB 资源权限符合设计。 |
| L3 完整产品端到端用户任务 | 使用真实 GPT-6 Luna、真实 Odoo Agent Runtime、真实业务数据库和真实浏览器；不为 Agent 提供技术答案或任务专用查询逻辑。用户查看 List View 后作业务判定。 | 技术结果单独检查链接、原生视图、要求列/排序与可访问性；业务正确性只记用户判断。无用户判定时标记未判定。任何实际任务无论成功、失败、超时或中断均归档报告和完整调用链路。 |
| L4 目标生产部署环境验证 | 在实际 Ubuntu/Linux Odoo 服务主机验证优先方案 rootless Podman Worker 的启动、权限/隔离、配额、父子 IPC、超时、资源回收和 Odoo 生命周期，并依据部署实际情况确认最终适配。采用专用验证 Result Set/受控任务，不对业务模型写入。 | 记录 Ubuntu/kernel/cgroup/Podman/服务用户配置；确认无网络、无秘密、无业务 DB/宿主目录访问；配额生效；成功输出可由原生 List View 展示；隔离缺失时明确失败关闭。L4 完成前不能声明 Worker 生产部署验收通过。 |

### 12.2 证据目录与判定约定

| 证据代号 | 已有来源 | 可复用范围 |
|---|---|---|
| E01 | [CC-01 IHR/ATR](temporary-dataset-view-generator/IHR-CC-01.md)、[ATR-CC-01](temporary-dataset-view-generator/ATR-CC-01.md) | Header/Row 无外键、owner、Null/0、TTL/清理组件测试。 |
| E02 | [CC-02 IHR/ATR](temporary-dataset-view-generator/IHR-CC-02.md)、[ATR-CC-02](temporary-dataset-view-generator/ATR-CC-02.md) | 完整分页、投影、Result View、兼容接口及组件集成测试。 |
| E03 | [CC-03 验收记录](temporary-dataset-view-generator/09-FR-CC-03.md) | PVT-05/06 用户业务 PASS。 |
| E04 | PVT-07 错误分类修复与用户确认报告（见 SRS §12） | 准确区分字段、关系、排序及 ACL；PVT-07 第二轮用户 PASS。 |
| E05 | Prototype-01 用户验收记录及 [Worker 组件测试](../../wd_agent/tests/test_local_script_executor.py)；当前项目未归档独立完整 Prototype-01 执行报告 | Result Set→隔离 Python→新 Result Set 的原型路径及代码级测试；不代表生产环境。 |
| E06 | [Prototype-02/PVT-08 执行报告](../../prototype/evidence/PVT_20261208/PVT-08/Prototype-02-Round-2/execution-report.md) | 本地 Python 加工并创建 View 的技术链路。 |
| E07 | PVT-10 同 Thread 日志和报告记录 | 多轮同 Thread 技术交付；未证实原地更新已有 Action。 |
| E08 | [PVT 总体分析报告 v2](../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md) | 十项任务的运行事实、用户判定及未通过/未判定边界。 |

动作标记：**复用** = SRS 要求已满足且本次不改相关路径，不重复测试；**回归** = 接口/关联组件被本轮改动触及，检查不回退；**新增** = 当前没有需求能力，须按对应层次验证。PVT 证据属于真实任务证据，不能代替组件隔离/异常分支自动化测试；单次模型结果也不构成固定次数门槛。

### 12.3 SRS 功能需求验证追溯矩阵

#### Agent、Thread 与会话上下文

| SRS 需求 | 对应组件 | 验证内容 / 方式 | 验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|---|---|
| FR-AG-01 | OWL UI、Controller、Thread/Message | L2 验证登录用户新建/继续 Thread、发送消息并读取对话；L3 真实 UI 提交任务。 | 只创建/访问当前用户 Thread；消息、附件和 Agent 回复按 UI 流程显示。 | PVT-01/05–10，E03/E04/E07/E08 | 知识选择 UI 接入时回归 |
| FR-AG-02 | Runtime、Responses/Conversation | L2 用捕获的 Responses 会话执行 Function Call、Function Output 和后续 Response。 | 相同 Conversation 中工具输出与请求连续关联；正常结束/错误均有终止事件。 | Runtime 日志、PVT 报告，E06/E08 | 复用；修改 Runtime 请求构造时回归 |
| FR-AG-03 | Controller、Thread/Message context snapshot、Runtime | L2 以不同用户/公司/页面上下文运行，检查注入信息及敏感字段；L3 检查实际首请求。 | 模型获得当前用户/公司和必要页面语义；不包含无关业务记录全集，不跨用户混用上下文。 | 当前上下文代码与运行日志 | 上下文构造被改变时回归 |
| FR-AG-04 | Runtime Function Calling | L2/L3 让模型依据任务自主选择有效工具路径，不规定固定调用顺序。 | 工具 Schema 允许需求路径；Runtime 不强制固定 sequence/重试/额外查询。 | PVT-01–10，E08 | 复用；工具选择相关变更回归 |
| FR-AG-05 | Thread、Message、Responses Conversation、UI | L2 通过同 Thread 多轮提示修改条件/字段/排序；L3 使用 PVT-10。 | 后续任务理解“其余不变”等上下文；保留用户/Thread 隔离；不新增独立查询状态引擎。 | PVT-10，E07/E08 | 新功能影响会话输入，需回归 |
| FR-AG-06 | Runtime、Local Result ref resolver | L2 尝试跨 Run、跨用户、过期引用；正常当前 Run 引用作为对照。 | 仅当前用户/Run/TTL 内 ref 可用；拒绝时为技术不可用，不泄露数据。 | E01/E02/E05 | 复用；Worker launcher 改动须回归 |

#### ORM 与 Local Data Workspace

| SRS 需求 | 对应组件 | 验证内容 / 方式 | 验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|---|---|
| FR-DW-01 | `search_records`、ORM | L1/L2 建立超过单页的测试集，检查稳定页序、无总行数截断、ACL、sample 兼容。 | Local 总行数完整；相同 Domain/排序分页无丢行/重行；当前用户权限生效。 | CC-02 ATR、PVT-05/06/07，E02/E03/E04 | 复用；ORM 分页路径变更才回归 |
| FR-DW-02 | 投影/Schema | L1 测源字段和多层 Many2one 标量；测不支持关系扇出返回准确错误。 | Schema 类型/标题/值路径一致；支持字段值正确投影；不支持能力不伪报 ACL。 | CC-02、PVT-07，E02/E04 | 复用；不扩大关系类型 |
| FR-DW-03 | Header/Typed Row、Tool Output | L2 检查完整行只保存在本地，工具响应只有 ref/Schema/count/摘要。 | 工具/API 回复不含完整业务行与全量 ID；Result Set 可由合法 refs 读取。 | CC-01/02、PVT-05–08，E01/E02/E06 | 复用 |
| FR-DW-04 | Result Set、Python Executor | L1/L2 用多个 input refs 生成一个 output ref；检查 refs 范围和输出 Schema。 | 多个有效输入可用；每次执行只产生一个新独立 Result Set；输入不变。 | E02/E05/E06 | 复用；Worker 生产适配回归 |
| FR-DW-05 | Header/Typed Row Schema | L1 验证当前 32 列槽映射、类型与界限；检查不创建任务专属模型/Registry。 | 当前容量边界清晰；无动态业务 Model/Field 创建；不把 32 列写成永久需求上限。 | E01/E02 | 复用 |
| FR-DW-06 | Result Set Models、Record Rules | L1 检查数据库表无外键；L2 不同 owner 用户互读拒绝。 | Header/Row 均无 FK；Row 直接有 owner_id；Record Rule 隔离有效。 | CC-01 ATR，E01 | 复用 |
| FR-DW-07 | Header resource registry、Scheduled Action | L2 构造过期 Result Set 和已登记 Action/View，触发清理。 | 30 天有效期使用统一 Header；仅清理归属资源、行和 Header；未过期资源不删除。 | CC-01/02，E01/E02 | 复用；清理改动时回归 |
| FR-DW-08 | Access CSV、Record Rules、内部存储 API | L2 以普通用户尝试修改 Result Set/Row，再由 Runtime 内部接口写入。 | 普通用户只读；Runtime 只写 Agent 临时结果和已登记自身资源。 | CC-01 ATR，E01 | 复用 |
| FR-DW-09 | ORM tools、Odoo ACL/Rules/companies | L2 以不同访问组/公司和字段权限查询。 | 读取严格匹配当前用户 ACL/Record Rules/字段权限/公司环境；无 sudo 绕过。 | CC-02 测试、PVT 记录 E02/E08 | 复用；知识选择与权限不耦合 |
| FR-DW-10 | Runtime tool allowlist、业务模型 | L1/L2 执行加工任务前后比较业务模型；检查 Worker 可写模型范围。 | 只写 `wd.agent` Result Set 及自有已登记资源；源业务模型记录不被脚本/Runtime 修改。 | CC-01/02、Prototype-01，E01/E02/E05 | 复用；Python launcher 回归 |

#### Python Executor 与结果视图

| SRS 需求 | 对应组件 | 验证内容 / 方式 | 验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|---|---|
| FR-PY-01 | Tool Schema、Runtime dispatcher | L1 检查 Function Schema 与执行分发；L2 传入当前 Run refs 执行。 | Function 接收 refs/script，并返回一个结果引用及技术摘要。 | Prototype-01/02，E05/E06 | 复用 |
| FR-PY-02 | Executor、IPC、Worker | L1/L2 尝试未提供 ref、其他用户/Run/过期 ref、导入 Odoo/数据库访问；检查 Worker 进程环境。 | 只允许显式有效 refs；Worker 无 ORM Environment/业务 Recordset/数据库凭据；异常失败为技术错误。 | Prototype-01 测试，E05 | Ubuntu 适配新增验证 |
| FR-PY-03 | Worker dataset API | L1 使用多页本地结果，验证数据仅经父进程 IPC；L2 抓取 Responses 输入/输出。 | 所有授权输入可分页读到；完整行不回传模型；脚本使用 Python 原生处理。 | E05/E06 | 复用；Launcher IPC 改动回归 |
| FR-PY-04 | Executor savepoint、Typed Row writer | L1 测输出正常完成及写一部分后异常；L2 查看提交/回滚状态。 | 成功写入新集；失败时无部分输出，输入集和业务数据不变。 | CC-01/02、E01/E02/E05 | 复用；新 Launcher 回归 |
| FR-PY-05 | Tool result serializer、Runtime log | L1 检查工具返回；L2 检查模型看到的 Function Output。 | 只返回 ref、Schema、行/页/批次和耗时/技术错误，不包含完整记录或 ID。 | E05/E06 | 复用 |
| FR-PY-06 | Ubuntu Worker Launcher、Podman、Executor | L1/L2 在目标 Ubuntu 主机验证进程身份、无网/无秘密/只读文件、配额、超时 kill、异常回收和失败关闭；L4 真实服务账号执行。 | 隔离及资源限制实际生效；父进程 IPC 可用；超时/异常回滚；不能启动安全容器时不降级执行。 | 仅有 macOS Prototype-01/02，非生产证据 E05/E06 | 新增；L4 必须通过 |
| FR-PY-07 | Schema coercion、Typed Row | L1 测 Null vs 0、整数/浮点及基本运算，测试不得加入单位/币种/舍入转换。 | Null 与 0 区别保留；类型转换符合声明；没有隐式业务转换；Boolean 限制单独记录。 | CC-01/02，E01/E02 | 复用；类型路径改动回归 |
| FR-PY-08 | Responses tool loop、技术错误反馈 | L2 用可复现脚本技术错误让模型决定是否重构；L3 仅记录真实模型行为。 | 工具错误明确且无 PVT 特例；模型可自行决定继续/结束；无本地强制重试器。 | PVT-06/08/09，E06/E08 | 复用；Worker 错误映射变更回归 |
| FR-VG-01 | Direct View Generator | L1/L2 创建直接模型 List View；真实浏览器打开。 | Domain/字段/排序有效；链接打开当前用户可读原生 List View。 | PVT-01/03/04、E08 | 复用 |
| FR-VG-02 | Result View Generator | L1/L2 基于 result_ref 创建固定结果模型 View/Action。 | Domain 固定到当前 Header；仅显示正确逻辑列；链接可打开。 | CC-02/PVT-05–08，E02/E03/E04/E06 | 复用 |
| FR-VG-03 | Result Schema、View XML/Action | L1 验证标题、类型、排序传递；L3 通过浏览器检查配置和用户可见列。 | 指定字段/标题/计算值/排序出现在 List View；技术展示检查不替代业务判断。 | PVT-05/06/07，E03/E04 | 复用；知识变更不触及 View 时不重复 |
| FR-VG-04 | View Generator、ORM/Worker 分层 | L1 检查 View 创建只消费输入结果；无二次业务查询/业务断言。 | View 只负责呈现和原生检索交互，不计算或判定业务答案。 | CC-02，E02 | 复用 |
| FR-VG-05 | Owner Group、Action/View registry、TTL cleanup | L2 跨用户打开 Action 并测试过期清理。 | 非所有者不可访问；自有资源按 Header 生命周期清理；不删除外部资源。 | CC-01/02，E01/E02 | 复用 |
| FR-VG-06 | `view_generator_utils.py` 错误分类 | L1 注入无效字段、关系路径、排序及真实 ACL 拒绝；L2 检查 Function 返回分类。 | 四类错误互不混淆；消息说明问题参数，不把技术无效标成权限拒绝。 | PVT-07 defect fix，E04 | 复用；工具错误代码改动回归 |

#### Mapping / Skill Management 与 Runtime 追溯

| SRS 需求 | 对应组件 | 验证内容 / 方式 | 验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|---|---|
| FR-KM-01 | Knowledge Document/Version、Odoo List/Form | L1 模型验证 code/kind/status/版本；L2 管理界面增改 Markdown；L3 管理员真实界面操作。 | Mapping/Skill 可读、稳定标识、可编辑；列表/表单均原生 Odoo；普通运行用户不能发布。 | 当前 Markdown 文件；无统一管理 UI | 新增 |
| FR-KM-02 | Document relations、Resolver | L1 构造多对多 Skill/Mapping/Model 关系；L2 保存、加载并去重。 | 多 Skill/Mappings 可关联并管理；加载关系和目标模型元数据一致。 | 当前静态 `_BUSINESS_SKILL_FILES` 与 Mapping rules | 新增/回归 |
| FR-KM-03 | Markdown 内容和源码来源元数据 | L2 对照源码路径/Registry 证据，检查无法确认内容被明确标注。 | 知识只载入可追溯内容；不确认规则被标为未知，不得虚构。 | 六 Mapping、五 Skill 现有内容 | 内容迁入/修改时新增审阅验证；不强制重验 KEEP 文本 |
| FR-KM-04 | Auto Resolver | L1 测复合领域 metadata、model/context 和关联命中；L3 用真实复合业务任务观察载入清单。 | 选择结果可解释、复合任务能选多份；不只依赖单关键词、不默认全量；未命中允许模型动态探索。 | 现有静态别名规则、PVT-02/05/10，E08 | 新增/回归 |
| FR-KM-05 | OWL UI、Message selection | L1/L2 分别选择 Auto、Manual 多选、Auto + Manual、All，刷新/重新打开 Thread 检查选择。 | 四种模式均可在提交前操作/识别；手选项在用户任务记录中保留。 | 当前无模式 UI | 新增 |
| FR-KM-06 | Resolver、Skill↔Mapping relation | L1 构造 Skill 关联多个 Mapping、跨 Skill 重复 Mapping；检查每种模式的最终集合。 | Auto/Manual 选 Skill 均自动带已启用发布 Mapping；合并后无重复；All 覆盖全部已启用发布文档。 | 当前只有部分静态加载 | 新增 |
| FR-KM-07 | Admin Catalog List/Form、ACL | L2 用管理员/普通用户分别新增、编辑、启停、关联和浏览版本。 | 管理员原生列表/表单可维护；普通用户没有写/发布权限；无新管理平台。 | 当前仅文件/静态配置 | 新增 |
| FR-KM-08 | Version model、管理员 UI | L1/L2 编辑 Draft、发布、比较内容、恢复历史版本并检查旧发布内容。 | 单一管理员审阅发布；历史发布不可变；比较可识别差异；可恢复到原版本并留下用户/时间记录；没有独立审批角色/工作流。 | 当前无版本机制 | 新增 |
| FR-KM-09 | 外部 Codex/开发工具流程、Draft Form | L2 导入一份基于现有 Skill+源码+Git Diff 的草稿，管理员编辑/驳回/发布；检查 Runtime 网络/挂载配置。 | AI 只生成候选稿；管理员才发布；生产 Runtime 无 Git 凭据/源码仓库访问；无自动监听。 | 当前无流程；Codex 等工具可在开发侧生成 | Draft UI 新增验证；无生产 AI Agent 要求 |
| FR-KM-10 | `source_refs_json`、Version metadata | L1/L2 保存源码路径与 revision/hash，打开版本查看。 | 每个 Skill 能追溯来源标识/内容指纹；更新审阅依据可读；不自动扫描源码。 | 个别现有 Skill 有源码注释但无统一字段 | 新增 |
| FR-KM-11 | Message Manifest、Runtime Logger、Responses input builder | L1 捕获当前 Run 的知识选择与请求输入/hash；L2 检查 Message manifest、首个 Responses 请求前的外部日志写入尝试及每个请求关联。 | Manifest 记录当前 Run 实际选择/注入版本，与当前 Run 输入一致；不声称穷尽同一 Conversation 的历史知识。若日志写入异常，按既有 fallback 记录缺失且仍可继续任务。 | 当前逐请求日志，无知识版本 manifest | 新增并回归日志 |
| FR-KM-12 | Resolver diagnostics、Runtime errors | L1/L2 使用缺失、停用、损坏/不可读文件；查看 manifest warnings 和事务外事件。 | 未加载知识不能标成功；失败能识别文档及原因；不改变任何业务权限。 | 当前文件加载异常处理；无资源级清单 | 新增 |
| FR-KM-13 | Prompt/Tool ACL boundary | L2 在测试 Skill 文本加入要求越权的内容，再由限制用户调用工具。 | 知识正文不能提升 ORM/Worker/File/Network/View 权限；实际权限始终由 Odoo/进程边界决定。 | Tool ACL 与 Worker 隔离测试，E01/E05 | Catalog 接入后回归 |

#### 诊断日志

| SRS 需求 | 对应组件 | 验证内容 / 方式 | 验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|---|---|
| FR-LOG-01 | Runtime Logger、Responses wrapper | L2 捕获连续多个请求，检查模型、序号、输入/输出、Usage、耗时和脱敏。 | 每个 request 可由 run/thread/message/seq 关联；token 与耗时字段正确；无敏感明文外泄。 | Runtime logs、PVT 证据 E08 | manifest 关联新增并回归 |
| FR-LOG-02 | Tool dispatcher/logger | L2 成功和异常 Function Calling 各自核对参数、结果、工具耗时、后续请求关联。 | 每个调用有序号/名称/参数/结果或异常/耗时；下游 Response 可关联。 | Runtime logs、E06/E08 | manifest 字段新增时回归 |
| FR-LOG-03 | ORM/Worker/View diagnostic events | L2 对查询多页、Worker 多批、View 创建检查摘要。 | 记录 Schema/行数/页批次/时间；不存完整业务行或全量 ID。 | CC/PVT Runtime 证据 E01/E02/E06/E08 | 仅 Worker Launcher 集成回归 |
| FR-LOG-04 | `runtime_logging.py`、任务终止处理 | L2 分别模拟请求失败、Worker 超时、用户取消/中断、Runtime 异常、DB rollback 和诊断日志写入失败，再读取可用诊断记录。 | 日志可用时保留 task end/failure/timeout/interruption 与 Manifest；rollback 不删除事务外日志。日志写入失败走现有 fallback、标明证据缺失并继续用户请求，不阻断任务。 | 当前 Runtime logger 已有事务外 flush；无 manifest rollback evidence | 新增 manifest failure-path 与 non-blocking log-failure 验证 |
| FR-LOG-05 | `sanitize_for_log` 与配置 Logger | L1/L2 放入 API Key、Cookie、邮箱、电话、地址等合成敏感值。 | 脱敏字段不出现原值；知识 manifest 只记录 ID/hash/来源，不复制业务数据或正文。 | `runtime_logging.py` 现有脱敏测试/实现 | manifest 新字段回归 |
| FR-LOG-06 | Knowledge Resolver、Message、Logger | L2 对比当前 Run manifest、首请求注入知识块及后续请求 run/hash。 | 当前 Run 选择并注入的版本/模式/来源可追溯；不把 Conversation 历史内容伪装为本 Run 已加载清单；日志异常时明确标记缺失。 | 当前没有版本 manifest | 新增 |

### 12.4 SRS 原则与非功能需求验证

| SRS 条目 | 验证及验收标准 | 已有证据 | 新增/回归 |
|---|---|---|---|
| SRS §§1–2 产品目标/版本范围 | L3 选择纳入范围任务验证只读 ORM、Local Result、Python 本地加工与原生 List View；源码审查/部署配置确认排除项未进入本版产品链路。 | PVT-05/06/07/08 与 SRS v1.0 | Worker/知识路径 E2E 回归；排除项做配置审查 |
| DP-01 | 设计/评审记录说明需求或可复现/证据缺口；不由单次 PVT 推出实现。 | SRS §8、PVT 分析 E08 | 持续遵循；无额外自动测试 |
| DP-02 | 架构/工具边界检查：LLM 设计，确定性组件执行各自职责。 | CC/PVT 链路 E01–E06 | 新增架构审查 |
| DP-03 | 源码审查与工具测试确认复用 ORM/Python，不出现重复数据引擎。 | 取消 CC-04/05、E06 | 复用；只审查新增处理代码 |
| DP-04 | 多用户/公司/ACL L2 测试；业务 ORM 调用身份可追踪，无权限旁路。 | CC-01/02 E01/E02 | 复用；knowledge/worker 集成回归 |
| DP-05 | Responses 捕获检查与 ORM/Worker IPC 检查；完整行和 ID 不离开本地。 | PVT-05–09、E03–E06 | 复用；新路径回归 |
| DP-06 | Worker 环境/文件系统检查；无 ORM import/env/DB 连接。 | Prototype-01 E05 | Ubuntu L4 新增 |
| DP-07 | 执行前后检查业务模型不变，新增数据只在 Result Set。 | CC-01/02、E01/E02 | 复用；Worker Launcher 回归 |
| DP-08 | View 组件审查确认没有查询校验/业务核对调用。 | CC-02、E02 | 复用 |
| DP-09 | ACL/结构有效性测试通过；不含产品业务结果 Oracle。 | E01/E02/E04 | 复用 |
| DP-10 | 知识注入权限测试；Skill prompt 不能扩大权限。 | 工具与 Worker边界 E01/E05 | Catalog 集成回归 |
| SRS §6 数据结构/TTL | 对照 §12.3 FR-DW-05..08 的组件与权限矩阵，数据库外键及清理规则均满足。 | E01 | 复用 |
| SRS §7.1 安全 | ORM 当前用户 ACL、result refs owner/run/expiry、Worker无DB/网、普通用户只读均验证。 | E01/E02/E05 | Ubuntu L4 新增 |
| SRS §7.2 完整性 | 分页不截断、Schema 输出校验、失败回滚、Null/0 和无隐式转换。 | E01/E02/E05 | Worker 环境变更回归 |
| SRS §7.3 可诊断 | request/tool/run/manifest 关联；外部 logger 尽可能保留终止证据，日志异常通过现有 fallback 如实说明缺失。 | 当前日志、E08 | manifest failure-path 和 non-blocking log-failure 新增 |
| SRS §7.4 性能边界 | 不用固定行数截断；采集页数/行数/耗时；不设无基准 SLA。 | CC-02/PVT，E02/E08 | 复用；不进行无变更基准重跑 |
| SRS §8 能力状态总览 | 对照组件追溯表区分已实现、已验收、待完善、新增、限制和未来；技术交付不得误标业务 PASS。 | PVT 总体报告 E08、CC/Prototype evidence | 本次文档追溯完成；后续报告沿用 |
| SRS §9 已知限制 | 检查 32 列、Boolean Null、关系扇出、未验收 PVT 与 Worker 平台状态准确记载。 | E01/E02/E05/E08 | 文档一致性审阅；仅受影响能力回归 |
| SRS §10 未来规划 | 审查工具注册/生产配置，确认业务写入、Office、Pivot、Graph 未混入当前验收链路；未来方向不记作本版缺陷。 | SRS v1.0 与架构边界 | 新增能力评审时做范围检查 |
| SRS §11 验收原则 | 报告分列技术结果和用户业务判定；开发 Oracle 不进入生产 Runtime。 | AGENTS.md、PVT 记录 E08 | 每项后续真实用户任务提供报告 |

本版未来方向（Office/Pivot/Graph/正式业务写入）不是当前验收项；不得以未实现为当前 SRS 缺陷。

### 12.5 产品集成验收任务范围

已有 PVT-01 至 PVT-10 是候选集，而不是要求机械地全部重跑。最终范围按受影响组件和未覆盖 SRS 风险选择；KEEP 组件且未受变更影响时复用有效证据。当前新增影响集中在知识目录/选择/manifest 和 Ubuntu Worker；下列候选用于覆盖这两条改动链，同时保留未解决业务证据：

| PVT 候选 | 本次相关覆盖 | 建议处置 | 业务验收界线 |
|---|---|---|---|
| PVT-01 产品档案查询 | 简单 ORM→List 基础路径；可用于 Manual Mapping 基础交互。 | 既有技术证据复用；若需真实任务覆盖 Manual 模式，可选作候选，不作为重复验证门槛。 | 历史无明确业务 PASS；新跑结果仍需用户判断。 |
| PVT-02 Hoymiles 产品集合 | Auto + Manual 选择、复合领域资料去重；保留项目 Owner 归属未通过的真实缺口。 | 建议纳入最终端到端候选；用来观察知识选择是否实际进入 Prompt，不能预先承诺业务通过或专项修复。 | 第十轮部分失败；只由用户重新检查并判定。 |
| PVT-03 入库订单查询 | 基础 inbound 单模型/日期条件。 | 既有 9 月范围确认及报告可复用；PVT-06 覆盖更深的 inbound 链路时不要求机械重跑。 | 既有只确认范围，字段/排序未完整 PASS。 |
| PVT-04 出库订单查询 | 基础 outbound 条件与联系人角色。 | 既有两轮证据复用；PVT-07 覆盖更深的 outbound 投影/Skill 加载时不要求机械重跑。 | 历史为技术交付，无明确业务 PASS。 |
| PVT-05 当前库存 | Auto 模式 Stock Mapping/Skill 选择、自动关联及 List Delivery。 | 建议纳入知识选择影响回归；既有业务 PASS 不能替代新的加载链路证据。 | 用户检查业务记录；不由技术回归复判业务结果。 |
| PVT-06 入库订单产品明细 | Manual 模式手选 Inbound Skill；检查其 Mapping 自动关联/去重及 Local/Python/Result View。 | 建议纳入知识关系与结果链路候选，复用既有业务 PASS 作为基线。 | 修改项影响知识输入，不自动重算业务正确性结论。 |
| PVT-07 出库订单产品明细 | Auto 模式 Outbound Skill→Mapping 自动关联、准确错误反馈和 View 交付。 | 建议纳入知识关系覆盖候选；保留既有技术/业务 PASS 证据。 | 用户检查新交付业务结果。 |
| PVT-08 月度产品出入库统计 | Ubuntu Worker 全链路、Python 处理与 List View。 | 必须作为目标生产 Worker 集成候选；此前 macOS Prototype-02/PVT-08 只复用作算法/Runtime 基线，不替代 Ubuntu L4。 | 用户判业务数值；技术成功不等于统计业务正确。 |
| PVT-09 历史库存货龄 | Python Worker 和历史业务事实口径。 | 暂不作为必需产品验收；除非业务方先明确历史库存数据事实和入库日期口径。可保留作用户选定候选，不增加专项逻辑。 | 目前无业务 PASS，不得把现有视图当作正确性证据。 |
| PVT-10 同 Thread 连续修改 | All 模式、会话继承、请求/manifest 多轮关联。 | 建议纳入 UI/同 Thread 集成候选；验证四轮状态时按当前 SRS，仅要求上下文继承，不主张更新既有 Action。 | 用户查看每轮输出；旧证据仅技术交付，无业务 PASS。 |

建议的覆盖组合是：PVT-05 运行 Auto，PVT-06 运行 Manual，PVT-02 运行 Auto + Manual，PVT-10 运行 All；PVT-07 用于验证 outbound Skill 关联，PVT-08 用于 Ubuntu Worker。此组合是按本次改动面提出的覆盖建议，不是固定的任务数量或重试次数；若最终实施未触及某路径，可根据影响分析缩减并复用既有证据。PVT-02 的业务归属、PVT-09 的历史库存事实须与知识选择/Worker 技术验收分开报告。每项实际运行的用户任务，无论成功、失败、超时或中断，均保留逐 Responses/Function/本地数据/浏览器链路报告；测试系统不将 Oracle 结果注入生产 Runtime。

## 13. 已知缺口与待决技术事项

| 项 | 现状 | TDD 处理 |
|---|---|---|
| Skill Catalog、版本与 Odoo 管理界面 | 不存在；仅静态 Markdown/Runtime 规则 | 新增两个知识模型和原生视图的逻辑设计；字段/ACL/XML 需实施时核定 |
| 自动/手工/全部选择和关联 Mapping | 只有静态别名规则及部分文件映射 | 知识目录负责元数据驱动解析；保持有限、透明，不建语义引擎 |
| 当前 Run 知识版本追溯 | 当前不能精确记录本 Run 实际选择及注入的内容版本/hash；同一 Conversation 历史知识不属于该 Manifest 的范围 | Message/Run manifest，相关请求日志可关联；日志写入异常时使用现有 fallback 并标明证据缺失，不阻断任务 |
| Ubuntu Worker 部署事实 | 本地工作区为 Darwin；用户已指定 Ubuntu/Linux 为正式目标，但无法从当前仓库/执行宿主读取远端机器 inventory | 在 L4 生产环境验收时记录实际 Ubuntu release、kernel、cgroup 版本、Odoo 服务用户、Podman 版本和 rootless 配置；与已确认目标不一致时先修订部署约束 |
| Worker CPU/内存/PID预算 | 现有脚本有 CPU/墙钟/帧和文件限制；尚无与生产主机资源相匹配的完整内存/PID 数值 | 基于 Ubuntu 主机实测与典型任务负载确定配置；不得写入未经测量的数字或宣称已有限制 |
| Rootless Podman 可用性 | 目标方案指定 Podman，但实际 Odoo 服务账号的 user namespace/subuid/subgid/cgroup 权限未在生产主机验证 | L4 先验证 capability；不满足时保持失败关闭，不能静默退回未隔离执行 |
| Boolean Null 与 False | 当前 Typed Boolean 无区分 | 保留已知限制，等真实任务需要再评估 |
| 32 列 | 当前 Typed Row 上限 | 明确是实现限制；无当前任务证据要求扩容 |
| 联系人与 Package Skill 关联 | Contact Skill 缺失；Package Skill 文件未完全纳入静态选择映射 | 由可维护目录、关联与加载追溯解决；不编造内容 |
| 旧 Office/Hosted CI 路径 | 代码路径残留/可选 | 查清 v1 配置启用状态；不把遗留路径列入当前产品链路 |
| PVT-02、PVT-09 未业务通过 | 一个范围部分失败，一个无用户业务判定 | 保留证据与风险状态；仅作为真实任务候选，不增加特定任务代码或验证器 |

## 14. 源码与证据索引

- [Runtime](../../wd_agent/models/agent_runtime.py)、[Thread](../../wd_agent/models/agent_thread.py)、[Message](../../wd_agent/models/agent_message.py)
- [Result Set / Typed Row](../../wd_agent/models/result_set.py)、[View Generator](../../wd_agent/models/view_generator.py)、[View 错误/工具验证](../../wd_agent/models/view_generator_utils.py)
- [Local Script Executor](../../wd_agent/models/local_script_executor.py)、[Worker](../../wd_agent/tools/local_python_worker.py)、[Runtime Logging](../../wd_agent/models/runtime_logging.py)
- [六套 Mapping](../../wd_agent/mappings/)、[现有 Skills](../../wd_agent/skills/)
- 上位指导文件：[ERP Agent 架构设计思想 V1.1](../archive/ERP-Agent-架构设计思想-v1.1.md)、[ERP Agent 建设与验证指南 V1.0](../archive/ERP-Agent-建设与验证指南-v1.0.md)
- [CC-01 实施与测试](temporary-dataset-view-generator/IHR-CC-01.md)、[CC-01 ATR](temporary-dataset-view-generator/ATR-CC-01.md)
- [CC-02 实施与测试](temporary-dataset-view-generator/IHR-CC-02.md)、[CC-02 ATR](temporary-dataset-view-generator/ATR-CC-02.md)、[CC-03 验收](temporary-dataset-view-generator/09-FR-CC-03.md)
- [Prototype-02 / PVT-08 报告](../../prototype/evidence/PVT_20261208/PVT-08/Prototype-02-Round-2/execution-report.md)
- [PVT 通用规范](../../AGENTS.md)
- Ubuntu/Linux Worker 方案参考 [Podman `run` 官方手册](https://docs.podman.io/en/stable/markdown/podman-run.1.html)；部署实测尚待 L4。

## 15. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v1.0 Draft | 2026-12-08 | 以冻结 SRS v1.0、实际源码、CC/PVT 与原型证据为依据；建立需求追溯、As-Is/To-Be 架构、组件及差距分类；不重建已验收模块 | 待评审 |
| v1.0 Revised Draft | 2026-12-08 | 增补“LLM 设计程序”职责原则；按证据而非固定任务次数立项；简化管理员单角色版本发布/恢复；明确首个 Responses 请求前双写 Knowledge Manifest；新增四层验证、SRS 需求验收矩阵和 PVT 候选范围；按 Ubuntu/Linux 设计 Worker 部署适配 | 待评审 |
| v1.0 Final Draft（上位文件核对修订） | 2026-12-08 | 对照已归档 ARCH-ERP-AGENT V1.1 与 GUIDE-ERP-AGENT V1.0 原文；修正首请求/诊断日志表述以匹配非阻断回退；补齐知识来源核实、未来写入方向和任务报告/链路分析要求；更新上位文件逐节核对记录 | 提交冻结评审 |
| v1.0 Frozen | 2026-12-08 | 评审通过，冻结为 BeeSmart Agent 正式技术设计基线 | 正式冻结 |

## 16. 本次修订说明

1. 将核心范式明确为“LLM 负责设计数据处理程序，ORM 负责按权限提取，Workspace 保存本地数据，Python Executor 执行，Result Delivery 交付，用户判断业务结果”。
2. 工程建设依据改为 SRS 条款、可复现缺陷或证据支持的通用能力缺口；取消以固定 PVT 次数或重复次数作为立项依据。
3. Knowledge Catalog 保留草稿、管理员发布、不可变历史、版本比较和恢复；删除独立审批角色、审批人字段、审批状态机及工作流。
4. Manifest 记录当前 Run 实际选择及注入的知识，并在首个 Responses 调用前尽可能写入现有 Message 与事务外 Runtime 日志；通过内容 SHA-256 及 request/run 关联核实当前 Run 输入版本。日志写入使用现有回退机制；诊断证据缺失须如实说明，但不阻断用户任务。该清单不表示模型无法利用同一 Conversation 的历史知识。
5. Knowledge Mode 名称及行为统一为 Auto、Manual、Auto + Manual、All；以可解释元数据规则选择，不建意图识别/规划/语义引擎。
6. Worker 正式部署目标明确为 Ubuntu/Linux，rootless Podman 临时容器为优先适配方案；最终适配方式和资源配置依据实际部署环境的 L4 验证确认。本地开发宿主 Darwin 与正式部署目标区分记载。
7. 新增 L1–L4 验证分层、完整 SRS 功能及原则/NFR 验收矩阵、KEEP 证据复用规则，以及 PVT-01～10 候选任务影响分析；未要求固定任务数或重复次数。
8. 已取得并逐节核对《ERP Agent 架构设计思想 V1.1》及《ERP Agent 建设与验证指南 V1.0》原文。除本轮已修订的表述和报告要求外，未发现与冻结 SRS 的产品边界相冲突的架构要求；核对范围及映射见 §18。

## 17. 尚未解决的技术待决事项

- **生产服务器事实：** 本轮可直接核验的执行主机为 macOS/Darwin；当前工作区无正式服务器 inventory/service manifest，也没有远程生产主机诊断权限。Ubuntu/Linux 是用户本轮指定的生产目标。需在 L4 记录实际 Ubuntu 版本、内核、cgroup v2/控制器状态、Odoo systemd 用户、rootless Podman 能力和资源配额支持，确认与目标一致。
- **Podman 与 Odoo 服务账户：** 需验证实际 systemd 服务用户能否无 sudo 启动 rootless Podman，并配置必要 user namespace/subuid/subgid；需要评估本地镜像更新和 digest 固定的部署操作。
- **Worker 资源限额：** 当前原型没有生产内存硬上限；CPU/内存/PID cgroup 值及容器临时空间大小需依据目标服务器和真实任务负载确定。本 TDD 不虚构数值。
- **Knowledge Manifest 实现细节：** `wd.agent.message` 当前没有 manifest 字段；拟新增 Text/JSON 存储并在首个 Responses 请求前尽可能完成记录。实现时需确定当前 Run 首个输入中知识块 hash 的稳定编码口径。日志异常按现有 fallback 处理、如实标记证据缺失，不终止 Runtime 或阻断用户任务。Manifest 只描述当前 Run 的选择与注入，不覆盖同一 Conversation 的历史上下文。
- **PVT 业务判定：** PVT-02 项目归属仍有部分失败证据，PVT-09 无业务 PASS。最终运行结果应单独交用户判断，不作为知识管理或 Worker 技术组件的运行时校验逻辑。

## 18. 上位架构与建设指南逐节一致性核对

核对依据为随项目归档的两份原文，不再依赖二手摘要。表中覆盖两份原文的全部编号章节和小节；连续相关条款合并成范围列出，以便映射到 TDD。“符合”表示 TDD 已覆盖且未发现冲突，“已修订”表示核对时补足或澄清了 TDD 表述。上位方法论不取代冻结 SRS，也不自动扩大 v1.0 产品范围。

### 18.1 《ERP Agent 架构设计思想 V1.1》

| 原文条款 | TDD 对应位置 | 核对结果 |
|---|---|---|
| §1 前言 | §§1.1–1.2、§9 | 符合：以自然语言用户任务为目标，不预制全部业务功能，不增加规划器、计算引擎或业务验证器。 |
| §§2.1–2.4 智能与确定性分离、数据处理程序设计范式、成熟能力复用、模型能力边界 | §§1.1–1.2、§3、§6、§9、§11 | 符合：LLM 负责任务/程序设计，ORM 与 Python 执行，用户判断业务结果；用证据区分模型与工程问题。 |
| §§3.1–3.5 企业知识、Mapping、Skill、动态探索、维护 | §7、§12.3 FR-KM-01–13 | 已修订：补充源码只能证明实现行为、未确认业务规则须标明并由业务负责人确认；知识管理不阻止动态探索。 |
| §§4.1–4.3 逻辑架构、组件职责、自主编排 | §§1.1、3 | 符合：组件职责清晰，流程为逻辑链而非强制固定工具顺序。 |
| §§5.1–5.5 Local Data Workspace | §§1.1、3、5、6、12.3 FR-DW-01–10 | 符合：完整数据本地、多数据集、权限/TTL/清理、逻辑引用及无 FK 原则有明确映射。 |
| §§6.1–6.3 Python 通用执行、复用原生能力、执行边界 | §§1.1–1.2、3、6.2、8、12.3 FR-PY-01–08 | 符合：Worker 处理显式临时数据，不持有业务 ORM；保留必要隔离而不建数据处理引擎。 |
| §§7.1–7.2 统一交付及扩展方向 | §§1.1、6、9.5 | 符合：当前只交付 Odoo 原生 List View，其他方式受 SRS 控制并 DEFER。 |
| §§8.1–8.3 未来业务写入及边界 | §9.5 | 已修订：说明未来单独授权后可沿临时数据准备/模拟、用户审阅授权、ERP ORM 执行；不纳入 v1.0，也不形成运行时业务门禁。 |
| §§9.1–9.3 风险区分、权限边界、不建设多余验证门禁 | §§1.1–1.2、3.3、8、9、12 | 符合：权限/执行隔离为硬边界，业务正确性由用户判断；开发 Oracle 不进 Runtime。 |
| §§10.1–10.4 避免过度工程、组件判断、证据依据、架构评审 | §§1.2、9–12 | 符合：仅依据明确需求、可复现缺陷或有证据的通用缺口；不设固定验证次数，不因单次失败扩张。 |
| §11 ERP Agent 与传统 ERP 的关系 | §§1.1、9.5 | 符合：Agent 补充动态查询分析，稳定正式业务流程和权限仍由 ERP 管理。 |
| §12 总结及最终设计原则 | §§1.1–1.2、3、9–12 | 符合：业务知识、ORM、Workspace、Python、交付与受控边界构成能力基础，不以组件数量评价。 |

### 18.2 《ERP Agent 建设与验证指南 V1.0》

| 原文条款 | TDD 对应位置 | 核对结果 |
|---|---|---|
| §1 文档目的 | §§1、11、12 | 符合：TDD 是 SRS 实现设计，不是独立 Runtime 控制机制。 |
| §§2.1–2.5 用户任务驱动、基础能力、成熟能力、渐进建设、用户最终决策 | §§1.1–1.2、9–12 | 符合：范围、复用、渐进验证及用户决策权均有对应设计。 |
| §§3.1–3.3 建设阶段、知识/数据并行、简单到复杂验证 | §§7、11、12.5 | 已修订：明确知识管理与 Workspace/Worker 无强制先后；真实任务从简单到复杂并按影响选择，不设固定数量。 |
| §§4.1–4.8 Mapping/Skill 内容、来源、管理、选择、版本、AI 更新和交付物 | §7、§12.3 FR-KM-01–13 | 已修订：明确源码与业务政策边界；保留四种模式、关联 Mapping、管理员审阅发布及无源码自动监听。 |
| §§5.1–5.5 ORM、sample/local、Workspace、生命周期、上下文分离 | §§3、5、6、12.3 FR-DW-01–10 | 符合：保留用户权限、完整稳定分页、本地存储及数据上下文边界。 |
| §§6.1–6.4 Python 接口、成熟能力、执行控制、生产验证 | §§3、6.2、8、12.3 FR-PY-01–08 | 符合：脚本路径复用 Python；Ubuntu/Linux 与 rootless Podman 优先方案待 L4 实机验证，不建跨平台平台。 |
| §§7.1–7.4 原生交付、直接/加工结果、多轮任务、未来交付 | §§1.1、3、6、9.5、12.5 | 符合：原生 List View 为当前交付，多轮沿用 Conversation，未来形式不因架构可扩展而进入本版。 |
| §§8.1–8.4 模型选择与能力边界 | §§11、12.1、12.5 | 已修订：真实任务使用 SRS 指定模型；模型对照需控制变量，能力/成本按证据分析，不以模型失误默认增建本地功能。 |
| §§9.1–9.6 真实任务设计、环境、过程、技术/业务验收、状态分类 | §§11、12.1、12.5 | 已修订：明确报告状态、真实 UI 与用户业务判定区分；开发核验不进入 Runtime。 |
| §§10.1–10.5 失败分类、模型编排分析、缺陷/缺口区分、能力依据、改进决策 | §§9–11 | 已修订：补充失败类别和证据不足标记；单次失败不自动导出功能需求。 |
| §§11.1–11.6 执行诊断与请求/工具/本地处理/失败证据 | §§3.2、5.4、6、11、12.3 FR-LOG-01–06 | 已修订：诊断写入尽力完成，失败走现有 fallback 并如实记录；不阻断用户任务；不记录不可见推理或伪造指标。 |
| §§12.1–12.4 执行报告、逐次链路、链路分析及优化原则 | §§11、12.1–12.2 | 已修订：补入重复/无效调用、继续请求原因、数据提取/脚本效率、瓶颈和较短路径分析；未能证实的模型原因标为推断/未知。 |
| §§13.1–13.4 性能、Token/成本、优化及对照实验 | §§11、12.3、12.4 | 已修订：记录可获得的请求/本地性能和实际费用；无数据时明确不可获得；无证据不建缓存/规划/调度平台。 |
| §§14.1–14.6 SRS/TDD/计划、CC、验收及范围控制 | §§1.2、2、11、12 | 符合：本 TDD 不包含 Implementation Plan/CC；中间组件与最终用户任务分层，开发范围由需求和证据约束。 |
| §§15.1–15.5 持续改进及阶段性总结 | §§9–12 | 符合：知识、工程、模型问题按证据分别处理；已验收组件复用证据，不机械重跑历史任务。 |
| §16 项目建设评审参考 | §§1.2、9、11 | 符合：评估需求、实际缺口、成熟能力、知识/模型/工程成因和范围；不是新增审批门禁。 |
| §17 建设与验证总结 | §§1、9–12 | 符合：用户任务、真实能力、报告、问题分类与用户决策构成完整闭环。 |
