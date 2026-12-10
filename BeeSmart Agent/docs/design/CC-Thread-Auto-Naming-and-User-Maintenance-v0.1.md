# CC — Thread 自动命名与用户维护 v0.1

| 文档属性 | 内容 |
|---|---|
| 文档编号 | CC-THREAD-NAMING |
| 版本 | v0.1 |
| 产品 | BeeSmart Agent (`wd_agent`) |
| 状态 | 已关闭；正式冻结；L1/L2/L3 技术验收 PASS |
| 基线 | 冻结 SRS v1.0、TDD v1.0、Implementation Plan v1.0 及当前 `wd_agent` 源码 |
| 目标环境 | Odoo 18 CE；实施和真实任务验收环境按项目 `AGENTS.md` 及 Docker Odoo 操作手册核实 |

## 1. 目标

在现有 Thread、Runtime 和 OWL 对话界面上补齐语义化 Thread 命名及用户维护能力：新 Thread 使用默认名称；首次用户任务运行时由同一正常模型调用链生成简短标题；用户可手工修改；完成自动命名或用户命名后，后续 Run 不再覆盖；名称持久化并在界面、刷新和重新打开后保持一致。

本 CC 只定义该能力的最小增量，不建设标题服务、主题分类器、关键词匹配器、独立上下文管理机制或新增会话模型。

## 2. 当前实现与需求差距

源码检查确认：

- `wd.agent.thread.name` 已持久化，创建时默认值为 `New Agent Thread`。
- 首次发送消息时，Controller 将首条用户文本截取至 96 个字符写入名称；该名称不是模型语义生成。
- OWL 界面显示 Thread 名称，任务完成后重新读取 Thread 列表；没有手工重命名入口。
- 当前业务代码仅在名称为空或仍为默认名称时写入首条任务文本，因此已有非默认名称通常不会被覆盖；但没有明确的自动/用户锁定状态。
- Thread 已有用户归属、用户级 Record Rule 和普通用户读写权限，可沿用现有隔离。

代码依据：[Thread 模型](../../wd_agent/models/agent_thread.py)、[发送 Controller](../../wd_agent/controllers/main.py)、[Runtime](../../wd_agent/models/agent_runtime.py)、[OWL 组件](../../wd_agent/static/src/js/wd_agent_action.js)、[对话模板](../../wd_agent/static/src/xml/wd_agent_action.xml)、[Thread 访问规则](../../wd_agent/security/wd_agent_rules.xml)。

## 3. SRS 对齐与范围说明

用户已批准在正式 SRS v1.0 中增补 FR-AG-07，明确 Thread 默认命名、同一 Responses 调用链中的语义标题生成、用户手工维护及持久化要求。本 CC 按新增需求实施，不改变 SRS 其他条款。

实施只限本 CC 的功能范围；不改变 SRS 其余需求、已关闭 IP-CC-01 至 IP-CC-04 状态或产品总体验收结论。

## 4. 范围

### 4.1 纳入范围

1. 新建 Thread 显示默认名称。
2. 首次任务执行期间，LLM 根据该用户任务生成简短、准确的标题。标题作为同一正常 Responses Run 的附带结果交付；不发起标题专用 Responses 请求。
3. 标题生成后更新现有 Thread `name`，并利用现有响应后 Thread 刷新路径同步更新侧栏和当前会话标题。
4. 后续 Run 不重新生成或覆盖已自动命名的 Thread 标题。
5. 用户可从现有 OWL 界面进入轻量编辑状态，保存或取消手工改名。保存后界面立即显示新名称，数据写回现有 Thread 记录。
6. 用户手工维护的名称不得被自动标题覆盖；沿用当前用户对自身 Thread 的访问控制。
7. 页面刷新、重新登录及重新打开 Thread 后，使用已持久化名称。
8. 标题生成缺失或失败不应中止、重试或改变用户原任务；任务按现有 Runtime 路径继续。

### 4.2 不纳入范围

- 独立 LLM 请求、标题生成服务、主题识别引擎、关键词规则、固定文本截取或按任务类型预设标题。
- 新 Provider、Tool Function、持久化标题历史、独立标题模型或独立会话/上下文管理组件。
- 自动重命名已有非默认 Thread、标题翻译、标题分类、批量重命名或标题搜索。
- 修改业务 Mapping/Skill、Runtime 工具 Schema、业务查询逻辑、权限模型或 IP-CC-04 验收范围。
- 将标题是否生成成功作为用户任务的运行时门禁。

## 5. 最小设计

### 5.1 Thread 数据状态

复用 `wd.agent.thread.name`，增加一个简单的持久化状态字段 `title_state`：

| 状态 | 名称行为 |
|---|---|
| `pending` | 新 Thread 初始状态；首次 Run 可尝试生成标题。 |
| `attempted` | 首次 Run 已尝试；如无可用标题则保留默认名称，后续 Run 不再自动尝试。 |
| `auto` | 已由模型自动命名；后续 Run 保持标题不变。 |
| `manual` | 用户已手工维护名称；任何 Run 不得覆盖。 |

仅在首轮 Run 开始时名称为默认值且状态为 `pending`，该 Run 才有一次生成标题的机会。Run 结束时，有效标题使状态转为 `auto`；没有有效标题则名称不变、状态转为 `attempted`，以后不再自动尝试。用户手工保存转为 `manual`。已有非默认名称必须保持原值；不自动重命名历史 Thread。

自动标题使用一个短 Savepoint 和 Thread 行锁，重新读取状态后写入名称和状态；用户手工改名复用单次 ORM `write`，由数据库事务提供通常的行锁。模型调用期间均不持有行锁。用户手工改名先提交时，后到的自动标题会读到 `manual` 并跳过；自动标题先提交时，随后用户改名仍以其 ORM 更新为准。该并发处理只维护用户优先顺序，不是任务执行门禁。

### 5.2 同一 Runtime 调用链生成标题

- 首轮正常 Responses 交互同时承担任务处理和标题生成。模型在同一响应文本开头附带内部标题标记 `[[WD_AGENT_THREAD_TITLE:<标题>]]`；Runtime 在流式交付及保存 assistant 消息前解析并移除该标记，正常任务答复保持原样。
- 仅对首轮 eligible Run 在该 Run Instructions 末尾加入一条简短标题输出约定；同一 Run 的 Function Calling 续调沿用完全相同的 Instructions。不得改写用户任务，不在后续 Run 发出标题生成要求，也不改变用户可见任务响应协议。
- 标题应在现有工具调用续调兼容的响应流程中取得。不得为标题增加单独 Responses 请求、额外 Function Calling 工具或独立模型调用。
- Runtime 仅在首轮符合默认名称和 `pending` 状态的 Run 中请求标题，并在该 Run 终止时将状态置为 `auto` 或 `attempted`。首次 Responses 请求开始即视为尝试；请求失败或 Run 中断时仍尝试落定状态。网络等待期间不持有 Thread 行锁；标题更新前短暂锁定并重新读取当前状态，发现用户已手工改名则保留 `manual`。后续 Run 不请求标题，不根据后续用户消息调整标题。
- 模型没有返回可用标题、响应解析失败或标题写入失败时，保留当前名称并继续原任务。不得以标题失败阻断或重试用户任务。
- 内部标记属于同一 Responses 文本输出；原始模型响应仍按现有事务外 Runtime Trace 留证，用户可见 SSE 文本和持久化 assistant 正文不含标记。历史 Conversation 可能保留该标记；Runtime Instructions 要求后续 Run 将其视为内部 Thread 元数据且不得复述。

### 5.3 OWL 界面与持久化

- 在现有 Thread 侧栏名称或会话标题旁加入轻量编辑入口，提供名称输入、保存和取消。
- 保存通过现有 Odoo ORM 写入 `wd.agent.thread.name` 及锁定状态；复用现有访问控制，不使用 `sudo()`。
- 保存成功后更新前端 Thread 列表及当前标题；打开 Thread、页面刷新和登录后仍以 ORM 中的值为准。
- 删除现有 Controller 的首条消息 96 字符截取命名逻辑，避免与模型标题竞争。

## 6. 接口与事务边界

- 不增加对模型暴露的 Function Schema；标题不是业务工具。
- 不改变 Responses 的正常工具选择及任务执行顺序要求。实现使用现有 Runtime 流式响应解析内部标题标记；工具契约及模型 Function 列表不变。
- Thread 写入继续发生在当前 Odoo 用户上下文及现有任务事务中。模型调用期间不持有行锁；自动命名在现有任务事务中使用短 Savepoint、Thread 行锁和状态重读，用户手工改名使用现有 ORM 单次 `write` 事务。诊断记录仍按现有事务外 Runtime 日志机制处理；不得因诊断写入失败阻断任务。
- 标题字段不是业务数据，不需要 Local Data Workspace、Python Worker、View Generator 或新的清理任务。
- 若用户在首轮任务进行中手工保存标题，用户名称优先；自动标题仅能在锁定前写入。

## 7. 验收标准

### 7.1 功能验收

1. 创建新 Thread 时侧栏和会话标题均显示默认名称。
2. 首次用户任务由 GPT-6 Luna 根据语义生成简短标题，不是首条用户文本的截断副本；标题保存到当前 Thread，并在界面显示。
3. 标题生成发生在用户任务原有 Responses 调用链中；诊断证据不出现标题专用模型请求或新增 Function Calling。
4. 同 Thread 后续任务不改变自动生成标题。
5. 用户手工改名后，侧栏和标题栏显示用户名称；后续任务不覆盖。
6. 刷新页面并重新打开 Thread 后，自动标题或手工名称均保持不变。
7. 其他用户不能读取或改写该 Thread；现有用户/公司隔离保持有效。
8. 标题未生成或写入失败时，原用户任务仍按现有路径完成或报告其自身错误；不因标题功能增加任务重试。

### 7.2 L1 组件自动化测试

- 默认名称和 `pending` 状态初始化。
- 仅首轮开始时为 `pending` 且名称仍为默认值的 Run 尝试命名；结果有效时转为 `auto`，无可用标题时转为 `attempted`，保留原名称且后续 Run 不再自动尝试。
- 后续 Run、已自动命名 Thread、历史非默认名称和 `manual` 状态名称均不被覆盖。
- 手工改名写入名称并转为 `manual`；即使用户手工名称与默认字符串相同，也不得再自动命名。
- 用户改名与自动写入并发时，短行锁及重新读取状态保证 `manual` 优先；不在模型网络调用期间持锁。
- 标题解析/写入失败时，任务处理结果不被标题逻辑阻断。
- Controller 不再截断首条用户消息作为标题。
- 标题字段的读写遵守现有 Thread Record Rule；不得扩大权限或使用 sudo。

### 7.3 L2 组件集成验证

- 使用现有 Runtime/Controller 测试夹具模拟一条包含正常工具调用和最终答复的 Run，确认标题可由同一 Responses 链路取得、持久化且不污染用户可见回复。
- 验证标题生成不新增 Responses 请求或 Function Schema；计数以捕获到的实际请求及工具事件为准。
- 验证自动标题、后续消息、手工重命名、SSE 完成后的界面刷新和 Thread 重新读取的完整状态转换。
- 验证标题处理异常与原任务异常相互隔离；不重复执行已完成的业务任务。
- 对 OWL 编辑交互执行必要的组件测试；不新增大型前端框架或管理界面。

### 7.4 L3 真实产品任务验证

在 L1/L2 通过且实施获得批准后，使用真实 Odoo Runtime、GPT-6 Luna 和真实 Odoo UI，在同一 Thread 依次完成：

1. 首次提交 Sunrise 当前库存查询，观察模型标题、任务交付及 UI 自动刷新。
2. 同一 Thread 提交一项自然语言后续查询要求，检查标题保持不变。
3. 用户手工修改名称，检查侧栏、标题栏和持久化值同步。
4. 再提交一项任务，确认手工名称不被覆盖。
5. 刷新页面并重新打开 Thread，确认标题保留。

首次任务使用既有 Mapping/Skill 选择，不提供模型、字段、Domain 或标题建议。业务数据正确性由用户判断；开发者仅检查名称功能、请求/工具链路和 UI 持久化，不增加业务 Oracle。

每次实际提交的用户任务（包括后续任务）均按项目 `AGENTS.md` 输出独立执行报告及调用链路分析：记录模型、知识版本、Responses 输入/输出、Token/缓存 Token/耗时、Function 调用、标题是否出现在同一请求链路、浏览器状态及最终交付。不得将报告机制变成 Runtime 门禁。

## 8. 交付物与退出条件

交付物：

1. 最小 Thread/Runtime/Controller/OWL 实现及所需升级脚本（若确有必要）。
2. L1 自动化测试记录及 L2 集成验证记录。
3. L3 真实任务执行报告、Runtime Trace、界面证据和用户业务判定状态。
4. 缺陷归因及修复记录；如未完成，明确列出未完成项。

技术验收通过条件：L1/L2 全部通过，L3 证明五项命名与维护场景、真实会话和 UI 持久化成立；没有新增标题专用模型请求、Function、管理平台或运行时业务门禁。用户业务结果单独记录，不能由技术通过替代。

本 Draft 已获批准；当前实施仅限本 CC。超出本文件的产品架构、业务规则、Mapping/Skill 或工具契约变更须另行评审。

## 9. 架构方法论文档对照

对照依据为归档索引记录的最新版本：《ERP Agent 架构设计思想 V1.2》《ERP Agent 建设与验证指南 V1.1》《ERP Agent 负向架构设计原则 V1.3》。本节用于设计评审，不构成新的审批流程、Runtime 门禁或实施授权。

### 9.1 上位原则与建设方法

| 文档原则 | 对照结果 | 本 CC 的处理 |
|---|---|---|
| 架构思想 §2.1 智能与确定性分离 | 符合 | LLM 生成语义标题；Odoo 负责名称持久化、锁定、权限及显示。 |
| 架构思想 §§2.3、4.3 复用成熟能力与自主编排 | 符合 | 复用 Responses、Thread、ORM、OWL；不定义查询/业务固定链路。 |
| 架构思想 §§10.2–10.4 以真实缺口为建设依据、避免过度工程 | 符合 | 有源码证据表明标题截断而非语义生成、UI 无重命名；只补齐所列缺口。 |
| 建设与验证指南 V1.1：需求追溯、分层验证、证据可追溯 | 符合 | 将每个场景映射至 L1/L2/L3；真实任务按 `AGENTS.md` 报告链路和用户判定。 |
| SRS v1.0 §11 验收原则 | 符合 | 区分技术命名验收和 Sunrise 业务结果判断；不加业务 Oracle。 |
| SRS v1.0 §5.1 / FR-AG-07 | 符合 | 用户已批准新增 FR-AG-07；本 CC 实现标题生成、手工维护、持久化及不覆盖规则。 |

### 9.2 负向架构原则逐项检查

| 原则 | 结果 | 依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | 不规划用户任务。 |
| NP-02 不预先设计未知用户任务的解决方案 | 符合 | 标题只概括实际首轮任务，不设计后续执行。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | 语义理解由模型完成；无模型标题时保留默认名并继续任务。 |
| NP-04 不让 LLM 反复探索企业已知知识 | 不适用 | 本功能不涉及业务知识发现。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 符合 | 仅需标题输出约定，不改业务知识。 |
| NP-06 不针对单一验证任务编写专用 Skill | 符合 | 不增删 Skill。 |
| NP-07 不过度建设知识管理平台 | 符合 | 不改 Knowledge Catalog。 |
| NP-08 不将完整业务数据集提交 LLM | 符合 | 标题依据用户任务上下文；不增加数据传输。 |
| NP-09 不以任意行数限制替代完整数据处理 | 不适用 | 不改数据查询。 |
| NP-10 不重复建设 ERP ORM/数据库能力 | 符合 | 使用现有 Thread ORM。 |
| NP-11 不将临时数据与正式业务数据耦合 | 不适用 | 不涉及 Local Data Workspace。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 不适用 | 不涉及数据计算。 |
| NP-13 不让 LLM 执行大规模数据计算 | 符合 | 仅生成短标题，不在模型中处理业务行集。 |
| NP-14 不将复杂度转移到中间层 | 符合 | 一个标题字段状态和现有 UI 编辑，不加中间服务。 |
| NP-15 不建设替代用户判断的业务验证器 | 符合 | 不判断 Sunrise 库存业务结果。 |
| NP-16 不将业务风险与技术风险混为一谈 | 符合 | 标题语义由用户查看；技术验收只确认持久化及覆盖规则。 |
| NP-17 不过度限制隔离区内智能执行 | 不适用 | 不改 Worker。 |
| NP-18 不允许智能程序污染正式业务数据 | 符合 | 仅更新当前用户自己的 Agent Thread 标题。 |
| NP-19 不重复建设 ERP 原生结果展示 | 符合 | 复用 Odoo OWL/ORM 与现有 Agent 界面，不做新平台。 |
| NP-20 不强制所有任务采用同一执行链路 | 符合 | 任务工具调用路径不变，标题只在首 Run 处理。 |
| NP-21 不将单次任务失败直接转化为需求 | 符合 | 依据用户明确提出的标题功能及源码缺口，不依据 Sunrise 任务失败。 |
| NP-22 不将开发验证要求变成 Runtime 门禁 | 符合 | Trace 和验收报告仅用于开发验证。 |
| NP-23 不因诊断记录失败阻断任务 | 符合 | 标题或日志失败均不阻断任务。 |
| NP-24 不重复建设/验证已成立能力 | 符合 | 复用 Thread 名称字段、ORM、用户规则和现有重载刷新。 |
| NP-25 不在完整功能形成前强制人工验收 | 符合 | L1/L2 自动化先验；真实用户验收在完整 UI 后进行。 |
| NP-26 不因架构先进性扩大范围 | 符合 | 不加主题识别、检索或标题服务。 |
| NP-27 不将架构原则变成审批平台/新门禁 | 符合 | 本 CC 是现有文档评审，不增加产品审批工作流。 |
| NP-28 不因代码复用混淆 Function 语义 | 符合 | 不新增 Function。 |
| NP-29 不让 LLM 试错理解隐含工具规则 | 符合 | 标题不是模型工具；无新的 Function 契约。 |
| NP-30 不用通用错误掩盖可操作技术错误 | 不适用 | 不改工具错误反馈；标题失败保留原任务运行。 |
| NP-31 不强制 Local Data Workspace 中转 | 符合 | 标题路径不调用 Workspace。 |
| NP-32 不在契约不明时归因模型能力 | 符合 | L1/L2 先验证标题响应契约；不因失败新增软件层。 |
| NP-33 先正确使用原生平台/API，再建本地替代 | 符合 | 复用现有 Responses Run；禁止标题专用模型请求或替代服务。 |

## 10. 已确认的实施边界

1. SRS 范围已通过新增 FR-AG-07 确认。
2. 已采用同一 Responses 文本开头的内部标题标记，不新增请求或 Function；Runtime Trace 保留原始模型输出，用户界面及 assistant Message 去除标记。
3. 首次 Responses 请求开始即视为已尝试；捕获到的失败、超时或用户中断会将仍处于 `pending` 的 Thread 置为 `attempted`。标题或诊断写入异常不阻断任务；外部进程终止导致事务回滚时以数据库实际状态为准。
4. LLM 按指令生成简短语义标题；不以固定文本截取生成，也不新增人为长度上限。
5. 用户保存名称后转为 `manual`，后续自动命名跳过；不提供自动解锁或再生成流程。

## 11. 版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-09 | 基于当前 `wd_agent` 源码审查，定义 Thread 自动语义命名、用户手工维护、最小技术方案及 L1/L2/L3 验收；逐项对照最新架构方法论文档 | 用户批准实施 |
| v0.1 实施记录 | 2026-12-09 | 按批准结论增补 SRS FR-AG-07，实施四态、同一 Responses 调用链内部标题标记、OWL 手工改名及 L1/L2/L3 验收；结合补充 Run，L1/L2/L3 技术验收 PASS | 完成 |
| v0.1 正式冻结 | 2026-12-09 | 用户批准冻结 CC；保留旧 Thread Run 02 的 INCOMPLETE 历史记录及补充 Run 的通过证据 | 正式冻结 |
| v0.1 CC 关闭 | 2026-12-09 | 用户确认关闭当前 CC；设计与验收证据冻结，不再有本 CC 待办项 | 已关闭 |

## 12. 本轮实施与真实任务结果

- 实施和 L1/L2 记录：[IHR](IHR-CC-THREAD-NAMING-2026-12-09.md)、[ATR](ATR-CC-THREAD-NAMING-2026-12-09.md)。
- 三次真实 UI Run、逐次请求和调用链路：[L3 执行报告](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/L3-Execution-Report-2026-12-09.md)。
- 自动标题后续成功 Run 的补充验收：[补充 L3 执行报告](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/Supplemental-L3-Execution-Report-2026-12-09.md)；对应新 Thread 为 24570。该证据完成第一次自动命名和同一 Thread 后续任务成功交付且标题保持不变的场景。
- 脱敏 Runtime Trace：[JSONL 证据](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/runtime-trace-sanitized.jsonl)。Trace 保留 Responses 输入/输出、工具参数/结果、Token、缓存 Token、耗时及异常；移除了不透明的加密 reasoning 载荷。
- 补充 Run 的脱敏 Trace：[JSONL 证据](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/supplemental-runtime-trace.jsonl)。
- 浏览器证据：[首次任务完成](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/task-1-complete.png)、[手工改名后的任务](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/task-3-post-manual-rename.png)、[重新打开后的 Thread](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/reopened-manual-title.png)、[第三项任务 List View](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/list-view-task-3.png)。
- 补充浏览器证据：[自动标题首任务](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/supplemental-task-1-complete.png)、[成功后续任务](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/supplemental-task-2-complete.png)、[后续 List View](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/supplemental-list-view-task-2.png)。

冻结结论：L1/L2/L3 技术验收 PASS。原始 L3 报告中的 Run 02 `GeneratorExit` 仍保留为 INCOMPLETE 历史证据；补充验证使用新 Thread，在自动命名后成功完成同一后续任务且标题不变，补齐该验收场景，没有改写原始 Run 记录。结合此前有效的手工改名、后续任务不覆盖和刷新/重新打开证据，五项命名与维护场景均有技术证据。Sunrise 业务数据正确性未核对，仍由用户判断；本次冻结针对 CC 设计及 Thread 命名能力验收状态。
