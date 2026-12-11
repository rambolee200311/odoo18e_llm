# BeeSmart Agent 技术设计说明书（TDD）v1.0 Draft

| 文档属性 | 内容 |
|---|---|
| 文档编号 | TDD-WD-AGENT |
| 版本 | v1.0 Draft |
| 日期 | 2026-12-08 |
| 状态 | Draft，待评审；不是实施授权 |
| 对应需求基线 | [BeeSmart Agent SRS v1.0（正式冻结）](../SRS-BeeSmart-Agent-v1.0.md) |
| 实现基线 | `wd_agent` 当前源码，模块版本 18.0.1.0.8 |
| 证据基线 | [PVT 总体分析报告 v2](../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md)、CC-01/02/03 记录及 Prototype-01/02 证据 |

本 TDD 记录正式 SRS 与当前源码之间的实现关系，定义产品组件、运行链路、数据模型和明确的技术差距。现有经验证组件按 KEEP 处理；本文不重建这些组件。本文件不包含 Implementation Plan、CC 顺序或本轮代码变更。

## 1. 设计基线与范围

### 1.1 本版产品边界

当前产品路径为：在 Odoo 内嵌 Agent 中，以当前用户权限读取业务数据，将完整结果留在 Local Data Workspace，由 LLM 通过本地 Python Worker 加工，并以 Odoo 原生 List View 交付。业务模型写入、Office、Pivot 和 Graph 不属于本版范围。

职责分离如下：

| 责任方 | 负责内容 | 不承担的责任 |
|---|---|---|
| LLM / Responses | 理解用户目标；利用 Mapping/Skill 与当前上下文；按需发现模型和字段；自主组合工具；编写面向本地结果集的 Python 脚本；根据准确技术错误调整调用。 | 不执行 ORM；不接收完整业务行集或 ID 清单；不决定或覆盖 Odoo 权限；不承担产品运行时业务结果核验。 |
| Odoo Runtime 与 ORM | 维持用户、公司和 Thread 上下文；按 ACL、Record Rules 和字段权限读数据；稳定分页；登记并隔离本地结果；代理 Worker 的结果集读写；生成 Action/View；执行清理并记录诊断。 | 不做本地任务规划；不替模型设计业务计算步骤；不核对业务结果正确性。 |
| Python Worker | 在隔离进程中处理本次调用显式传入的临时结果集，使用 Python 标准能力产出一个新的临时结果集。 | 不持有 ORM Environment、数据库连接、业务 Recordset、凭据或任意业务数据查询接口。 |
| View Generator / Odoo Web | 把直接业务模型或临时结果集作为原生 List/Search View 展示，完成 Odoo 分页、搜索和排序。 | 不承担数据加工、业务归属推导或 Oracle 核验。 |
| 维护者 / 管理员 | 维护、关联、审阅和发布 Mapping/Skill；审阅 AI 辅助更新草稿；确认加载追溯。 | 不通过发布知识内容授予系统权限。 |

### 1.2 架构约束

- 保留 Odoo 18 ORM、Recordset、Python 标准库、Responses API、Function Calling 和原生 List View 等成熟能力。
- 不建设 Local Planner、业务计算引擎、数据处理 DSL、工作流引擎、业务验证器或独立报表引擎。
- 临时数据模型继续保持无外键；该约束只适用于临时 Result Set/Row 数据表。新增长期知识目录与版本模型可使用正常 Odoo 关系字段。
- 运行时不访问源码仓库。Skill 源码更新建议可由 Codex 等开发工具在工作区中生成，交由管理员审阅并发布。
- 不以单次 PVT 的失败或模型选择错误直接增加产品门禁或专项逻辑；变更应由可复现工程缺陷、SRS 差距及多次任务证据驱动。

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
| FR-KM-08 | 当前没有版本历史、审批发布和回滚。 | ADD |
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
3. Runtime 解析当前 Mapping/Skill（当前版本通过 `_prepare_user_input` 静态规则），将任务、上下文和知识正文作为 Responses 输入。知识管理完成后，先保存解析出的版本 manifest，再发首个 Responses 请求。
4. Responses 可返回普通文本或 Function Calls。Runtime 逐项执行本地工具，记录输入/输出、Token、耗时及异常；工具输出作为 Function Call Output 交还同一 Conversation，模型可继续请求工具或结束。系统不固定 `describe → search → create_view` 等调用链。
5. 模型若选择查询，`search_records` 在当前 Odoo Environment 调用 ORM，应用 ACL/Record Rules/当前公司环境。Sample 路径保留有限样本行为；Local 路径以稳定顺序分页，把完整投影写入 Header/Typed Row，只把 `result_ref`、Schema 和计数交回模型。
6. 模型可对多个当前任务 refs 调用 `execute_local_script`。父进程校验所有引用的 User/Run/TTL，建立 savepoint 并启动隔离 Worker。Worker 通过 `dataset_schema`、`dataset_rows` 取页，利用 Python 处理，再用 `start_result`、`write_rows`、`finish_result` 生成一个新的 Result Set。父进程按 IPC 读请求并执行受限的本地结果读取/写入；不会向 Worker 暴露业务 ORM。
7. 模型使用 `create_view`：直接业务模型路径将 Model/Domain/Fields/Order 交给 View Generator；结果路径只允许固定 Result Row 模型及 Header 范围。生成的 View/Action 注册到 Header 并返回可直接打开的 Odoo URL。
8. Odoo 页面打开原生 List View。Odoo 负责分页、搜索及交互；用户自行判断业务结果。Runtime 不读取视图结果进行业务 Oracle 核验。
9. 每个 Function/Responses/本地处理过程写关联 Runtime 诊断事件。知识清单完善后，Run 的 manifest 与 Message/请求日志共同记录实际注入版本。过期后 Scheduled Action 按 Header 清理自有 Action/View/Rows/Header。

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
| `wd.agent.knowledge.version` | `document_id`、递增 `version_no`、`state`（draft/published/superseded/rejected）、`markdown_body`、`content_sha256`、`source_refs_json`（源码路径、Git revision/diff 摘要）、变更摘要、作者/审阅者/发布时间、可选 `based_on_version_id` | Draft 可编辑；发布版本内容不可原地覆盖；发布事务更新文档当前版本指针；回滚通过选择历史已发布版本，不改写历史。可用标准持久关系字段。 |

具体 Odoo 字段关系、访问 ACL、视图 XML、迁移策略及版本并发保护在后续实施设计中定稿。不得在本轮假设这是当前已有模型。

### 5.4 Knowledge manifest

每次用户任务解析知识后保存一份不可变的 Run 快照，建议 JSON 结构：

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

Manifest 指向实际构造 Prompt 时读取的已发布内容；每条 Responses 请求/工具日志引用同一 `run_id`/manifest 摘要。记录哈希及元数据，不复制完整知识正文到每一条日志。若某份知识无法读取或已停用，应记 warning/错误，不能记为已加载。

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

### 7.1 内容选择模式

| 模式 | 解析规则 |
|---|---|
| 自动选择 | 根据任务词与 Mapping/Skill 元数据、目标模型/当前 Odoo 页面上下文和现有资料关联筛选已启用且已发布内容。复合业务可返回多个领域资料。无需另外调用 LLM 做知识规划或引入语义检索服务。 |
| 手工多选 | UI 允许用户在提交前多选 Mapping 和 Skill；选定 Skill 自动带入其当前已发布且启用的关联 Mapping；重复资料按稳定 code/version 去重。 |
| 自动 + 手工 | 先解析自动候选，再合并手工选择并去重；记录各文档的来源。 |
| 全部加载 | 加载全部已启用且已发布的 Mapping 和 Skill；不隐式载入 Draft/Rejected/停用版本。用户 UI 明确显示模式及资料数量。 |

自动选择沿用现有别名、模型线索与当前上下文能力并把静态表改为维护数据；补入 Skill/Mapping 关联、复合领域元数据和选择原因。它不是“确保业务答案正确”的分类器，也不阻止模型使用 `discover_models` 或动态探索。没有匹配知识时允许继续依赖工具探索。

### 7.2 Skill 与 Mapping 关联

- 一个 Skill 可关联多个 Mapping；一个 Mapping 可关联多个 Skill。
- 明确手选的 Skill 与自动选出的 Skill 都触发已发布关联 Mapping 自动加载；手选 Mapping 可独立存在。
- 资料正文以稳定顺序输入 Responses，不重复拼入同一版本；选择结果写入 manifest。
- 如资料太长，当前 TDD 不引入摘要模型/上下文压缩服务；可在资料维护时组织内容，具体 Context 容量限制沿用 Provider 与 Runtime 实际限制并在运行日志显示错误。
- Skill 说明业务知识与 ORM 查询方法，不是代码，不扩展 Tool Schema 权限。

### 7.3 版本及发布

1. 维护者在 Odoo Form View 编辑 Draft Markdown、来源路径、Git revision/diff 摘要和关联。
2. 审阅者比较当前 Published 与 Draft；批准时创建新的不可变 Published Version 并切换当前版本指针。
3. 拒绝或驳回只改变 Draft/审核状态；不得改写上一个发布版本。
4. 回退以重新指向历史 Published Version 完成，并留下审计记录；历史版本不物理删除。
5. 任务开始时读取一次已发布版本快照。任务中途即使管理员发布新版本，当前 Run 的 Prompt 与 manifest 仍保持已读取内容。

### 7.4 AI 辅助源码更新

- Codex、开发者工具或授权维护者可在开发工作区读取现有 Skill、相关最新源码和 Git Diff，生成 Markdown Draft 与差异。
- Draft 可由维护者在 Odoo 管理 Form 粘贴/导入/上传；保存来源路径、基线 Skill 版本、Git commit/diff hash 与工具生成说明。
- Odoo 管理员逐段审阅、修改、驳回或发布；不得自动监听源码、自动抓取任意 Git Repo、自动合并或自动发布。
- 生产 Runtime 不持有 Git 凭据、不访问源码工作区/远端仓库；运行 Agent 不可通过用户任务触发源码读取。
- 正式 SRS 不要求在生产 Odoo 内嵌入代码生成模型或“AI Skill 更新 Agent”。

### 7.5 权限与审计

知识目录 List/Form 仅维护者组可写/发布；运行用户只可选择可用资料并读取发布正文。访问规则不能依靠 Markdown 指令。发布、回滚、启停和关联修改记 Odoo 审计用户/时间；每个 Agent Run 的 manifest 记录实际内容身份与 hash。

## 8. Python Worker 生产部署适配

### 8.1 当前状态

原型在 `local_script_executor.py` 中直接调用 macOS `sandbox-exec`。当前子进程以最小环境变量启动，`cwd=/`、关闭继承文件描述符，Worker 设置 CPU/文件描述符/文件大小等限制；父进程负责墙钟超时、IPC 帧上限、Result Set ORM 分页、8 秒 SQL statement timeout 和 savepoint 回滚。实现、组件测试和 PVT-08 证明原型链路可完成本地数据加工，但**不证明它适合非 macOS 生产环境，也不构成生产安全认证**。

### 8.2 生产目标契约

将当前固定启动命令与隔离策略分离为一个最薄的宿主启动适配点；不建设通用 Job Platform 或多层执行管理框架。目标部署环境需实现同一契约：

- 启动独立、非特权进程；无 Odoo/Python 应用凭据、数据库 URL、环境秘密或可访问业务网络。
- 无业务数据库/业务模型访问路径；禁用 Worker 网络出口；文件系统只提供 Worker 运行时所需只读内容和空的受限临时空间。
- 输入输出继续走父进程的受限 IPC；只允许当前 Run 的显式 result refs，输出只能创建一个新临时结果集。
- 保留脚本大小、IPC 帧、分页/批量、CPU/墙钟和 ORM 查询超时等已有边界；生产内存上限应由目标宿主能力确认并以一个可审计配置落实，不能假称现状已有限制。
- 父进程负责进程启动失败、超时/异常终止、子进程回收、输出 Schema 校验和 DB savepoint 回滚；Worker 不自己决定降低安全策略。
- 目标隔离机制不能建立或缺失时，执行返回明确技术失败并停止，不回退到 Odoo 主进程 `exec/eval` 或未经隔离的 Python。

### 8.3 适配选择边界

TDD 不预设所有生产主机均为 Linux、也不把 `sandbox-exec` 固化为产品 API。部署适配应基于正式 Odoo 宿主 OS/容器方案选用一个已部署可运维的 OS 进程/容器隔离方式，并验证“无网络、无凭据、无业务 DB、只读运行时、独立资源限制”。如果生产 Odoo 确认运行在 Linux，优先验证一次性非特权隔离容器/等效宿主隔离器，关闭网络、提供只读运行时、限制临时空间及 CPU/内存/进程数；具体技术选型在环境清楚后确认。当前原型的 macOS 适配保留作原型证据，不扩展为跨平台抽象框架。

明确待决：生产 Odoo 部署 OS/容器平台、可用隔离工具、可用内存预算及进程回收策略。本文不把未验证的技术选择标记为已实现或已验收。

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
- 在正式运行环境适配现有 Python Worker 隔离要求；生产宿主与隔离设施待定。

### 9.4 REVIEW：先核实，不扩大

- 遗留 Hosted Code Interpreter、`export_records` 路径是否仍能从产品运行配置启用；决定 v1 生产配置如何避免误把旧 Office 路径作为当前产品能力，但不重新实现 Office。
- Python Worker 生产运行平台及内存硬限制；按目标主机能力确认，不自行假设部署 OS。
- Boolean Null/False 存储是否存在本版真实用户任务需要；SRS 当前明确为已知限制，不因此自动扩展 Typed Row。
- 32 列限制、One2many/Many2many 扇出等实现限制，仅在真实需求证据支持时再提出变更。

### 9.5 DEFER：明确不实施

- Office、Excel、Hosted CI 数据加工路线；Pivot/Graph/Kanban；ORM 正式业务写入。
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

后续实施/验收的组件或集成任务应分别验证实际变更范围，并在每项真实任务后形成执行报告和调用链路分析。报告至少包含：基线与变更、实际加载 Mapping/Skill 及版本、Responses 请求、Function 参数/结果、Token、耗时、ORM 与本地行数摘要、Worker 脚本/错误摘要、Action/View 链接、浏览器技术状态及用户业务判定来源。

该报告是开发/验收证据，不是生产 Runtime 的 Oracle，不要求 Runtime 自动断言业务结果正确。用户未作出业务判定时状态应标为“未判定”，技术交付 PASS 不替代业务 PASS。不因为单次模型失误自动修改 Prompt、Mapping、Skill、Tool Schema 或增加门禁。

组件测试和集成验证复用现有测试模块：`tests/test_result_set_storage.py`、`test_result_projection.py`、`test_view_generator_errors.py`、`test_local_view_results.py`、`test_local_script_executor.py`。本文仅记录验证范围原则，不指定 Implementation Plan、CC、执行日程或新的 PVT。

## 12. 已知缺口与待决设计项

| 项 | 现状 | TDD 处理 |
|---|---|---|
| Skill Catalog、版本与 Odoo 管理界面 | 不存在；仅静态 Markdown/Runtime 规则 | 新增两个知识模型和原生视图的逻辑设计；字段/ACL/XML 需实施时核定 |
| 自动/手工/全部选择和关联 Mapping | 只有静态别名规则及部分文件映射 | 知识目录负责元数据驱动解析；保持有限、透明，不建语义引擎 |
| 每 Run 知识版本追溯 | 当前不能精确记录内容版本/hash | Message/Run manifest，所有请求日志可关联 |
| Worker 生产部署 | 当前运行依赖 macOS `sandbox-exec` | 目标生产宿主未给定；选定后实现一个符合契约的宿主适配，隔离不可用时失败关闭 |
| Python Worker 内存预算 | 现有源码没有明确内存硬上限 | 生产环境适配时依宿主能力确认并设值，不宣称已具备 |
| Boolean Null 与 False | 当前 Typed Boolean 无区分 | 保留已知限制，等真实任务需要再评估 |
| 32 列 | 当前 Typed Row 上限 | 明确是实现限制；无当前任务证据要求扩容 |
| 联系人与 Package Skill 关联 | Contact Skill 缺失；Package Skill 文件未完全纳入静态选择映射 | 由可维护目录、关联与加载追溯解决；不编造内容 |
| 旧 Office/Hosted CI 路径 | 代码路径残留/可选 | 查清 v1 配置启用状态；不把遗留路径列入当前产品链路 |
| PVT-02、PVT-09 未业务通过 | 一个范围部分失败，一个无用户业务判定 | 保留证据与风险状态，不增加特定任务代码或验证器 |

## 13. 源码与证据索引

- [Runtime](../../wd_agent/models/agent_runtime.py)、[Thread](../../wd_agent/models/agent_thread.py)、[Message](../../wd_agent/models/agent_message.py)
- [Result Set / Typed Row](../../wd_agent/models/result_set.py)、[View Generator](../../wd_agent/models/view_generator.py)、[View 错误/工具验证](../../wd_agent/models/view_generator_utils.py)
- [Local Script Executor](../../wd_agent/models/local_script_executor.py)、[Worker](../../wd_agent/tools/local_python_worker.py)、[Runtime Logging](../../wd_agent/models/runtime_logging.py)
- [六套 Mapping](../../wd_agent/mappings/)、[现有 Skills](../../wd_agent/skills/)
- [CC-01 实施与测试](temporary-dataset-view-generator/IHR-CC-01.md)、[CC-01 ATR](temporary-dataset-view-generator/ATR-CC-01.md)
- [CC-02 实施与测试](temporary-dataset-view-generator/IHR-CC-02.md)、[CC-02 ATR](temporary-dataset-view-generator/ATR-CC-02.md)、[CC-03 验收](temporary-dataset-view-generator/09-FR-CC-03.md)
- [Prototype-02 / PVT-08 报告](../../prototype/evidence/PVT_20261208/PVT-08/Prototype-02-Round-2/execution-report.md)
- [PVT 通用规范](../../AGENTS.md)

## 14. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v1.0 Draft | 2026-12-08 | 以冻结 SRS v1.0、实际源码、CC/PVT 与原型证据为依据；建立需求追溯、As-Is/To-Be 架构、组件及差距分类；不重建已验收模块 | 待评审 |
