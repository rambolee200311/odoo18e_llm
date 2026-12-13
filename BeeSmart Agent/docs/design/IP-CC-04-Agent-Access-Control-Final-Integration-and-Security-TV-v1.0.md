# IP-CC-04 — Agent Access Control Final Integration & Security TV v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | IP-CC-04（Agent Access Control 工作流） |
| 版本 | v1.0 Frozen |
| 日期 | 2026-12-11 |
| 基线 | SRS-Agent-Access-Control v1.2；TDD-Agent-Access-Control v1.1；Implementation-Plan-Agent-Access-Control v1.1 |
| 状态 | 评审通过并冻结；已授权实施 |

> **编号范围说明：** 本契约属于 Agent Access Control 的四阶段实施计划。仓库中另有《IP-CC-04 — Final Product Integration and User Task Acceptance v1.0》，其范围是 BeeSmart Agent v1.0 产品任务验收。两者编号相同但工作流不同，本文件只定义 Access Control 安全集成验收，不替代或修改产品集成 v1.0 契约。

## 1. 目标

在 IP-CC-01 Object Access Rights、IP-CC-02 Business API Access Rights、IP-CC-03 Security Integration 均已通过并关闭后，完成 Agent Access Control 最终集成验收：

1. 完成 `TV-AGENT-ACCESS-CONTROL-01` 的 TV01–TV08。
2. 完成 `TV-BUSINESS-API-ACCESS-01`，使用隔离测试 API `partner.lookup_address`。
3. 使用已有真实业务任务验证安全机制接入后，Agent 原有查询及结果交付能力仍可完成任务。
4. 在既有五项 PVT 回归之外，增加一次使用 My CMR Private Skill 生成 CMR 的真实任务，覆盖 Hosted Code Interpreter 和文件交付；复用原任务、模板及知识，不重复验证 Private Skill 共享机制。
5. 在目标部署配置下验证不同 Odoo worker 对已提交权限撤销的后续请求一致生效。
6. 分类历史全量回归失败；只修复有证据证明由本次 Access Control 建设引入且可复现的工程缺陷。

本 CC 的安全技术结论、真实任务技术交付和用户业务验收分别记录。它不代表另一个产品集成 IP-CC-04 或 BeeSmart Agent v1.0 整体验收完成。

## 2. 冻结依据及证据复用

### 2.1 上位需求与设计

- [SRS-Agent-Access-Control v1.2（Frozen）](../SRS-Agent-Access-Control-v1.2.md)
- [TDD-Agent-Access-Control v1.1（Frozen）](TDD-Agent-Access-Control-v1.1.md)
- [Implementation-Plan-Agent-Access-Control v1.1（Frozen）](Implementation-Plan-Agent-Access-Control-v1.1.md)，重点 §3 的 IP-CC-04、§6 AT 追溯及 §7 L1–L4 验收安排
- [IP-CC-03 Security Integration v1.0 冻结契约](IP-CC-03-Security-Integration-v1.0.md)
- [架构归档索引](../archive/ARCHIVE-INDEX.md)
- 四份架构治理文件：架构设计思想 V1.2、建设与验证指南 V1.1、负向架构设计原则 V1.3、Security Policy V1.3。

### 2.2 已关闭 CC 的证据

CC-01/02/03 已由用户验收关闭。本 CC 复用其已成立的组件能力和证据，不重跑其 L1/L2：

| 已验收工作 | 复用内容 | 本 CC 的处理 |
|---|---|---|
| IP-CC-01 Object Access Rights | 每模型 CRUD Agent 全局授权、默认拒绝、管理员 List/Form 及既有授权测试 | 复用归档 IHR/ATR/执行报告；只在本 CC TV 调用该能力 |
| IP-CC-02 Business API Access Rights | 注册表、API Enable/Disable、Dispatcher、Method/ORM Service/HTTP Stub 组件验证、`partner.lookup_address` 测试夹具及 Savepoint 证据 | 复用原有 21 项授权测试；只执行本契约规定的真实 UI/API TV 和跨 worker 检查 |
| IP-CC-03 Security Integration | Runtime/ORM/关联查询/View/Export 授权路径、真实 Odoo UI/RPC、Workspace 方案 A | 复用归档全部 L1/L2 与补充 Export 证据；不重复已通过的组件探测 |

归档证据入口：[IP-CC-03 Security Integration 归档](../archive/implementation/IP-CC-03-Security-Integration/)，以及 [IP-CC-01/02/03 归档索引](../archive/ARCHIVE-INDEX.md)。IP-CC-03 的原生 CSV/XLSX Record Rule 探针已验证的范围不再重跑。

## 3. 范围与约束

### 3.1 本 CC 包含

- 两项完整 Security TV 的真实 Odoo UI/Runtime 任务，以及必要的直接 Dispatcher/底层权限调用。
- 选定的既有 PVT 真实任务回归，覆盖原生 Model/List、Recordset/关联投影、Local Data Workspace 与 Linux Python Worker 的已成立路径。
- 一次使用已发布 My CMR Private Skill 的真实 CMR 生成任务，复用 TV04 原任务、原始 Excel 模板及现有知识，覆盖 Hosted Code Interpreter、XLSX 生成和 Odoo 附件交付/下载；不重验 Private Skill 创建、共享、权限隔离或版本管理。
- 在目标部署环境中，通过不同 worker 的真实请求验证权限变更传播。
- 对已归档历史回归证据进行根因分类；对证明由本次安全建设造成且可重现的问题，按最小工程修复原则处理并验证。
- 每项真实用户任务的完整执行报告和调用链路分析。

### 3.2 明确不做

- 不新增 Object/API 权限模型、权限代理、ORM 拦截器、权限缓存管理器、Worker 管理平台、业务验证器、数据血缘或查询/报表引擎。
- 不修改 Mapping、Skill、Prompt、模型策略、Function Schema、业务规则或冻结 SRS/TDD。
- 不开发生产业务 Business API；`partner.lookup_address` 只使用现有非自动安装测试模块中的测试注册项。
- 不重复 CC-01/02/03 已通过的组件测试或重放已通过的 UI/RPC 测试。
- 不为使模型结果通过而反复调整工具、Prompt 或业务知识；发现范围外缺口先报告并提交评审。
- 不在未经授权的生产环境更改权限或运行任务。

## 4. 执行前置条件

1. 确认测试实例、数据库、`wd_agent` 版本、知识资产发布版本及 Worker 配置；使用非生产业务数据库。若目标部署环境是生产系统，先取得对确切主机、用户、数据及权限变更的单独授权。
2. 确认 Odoo 用户 A 是管理员且拥有测试 Inbound Order 及相关明细的原生 Read 权限；用户 B 可使用 Agent，但没有这些模型的原生 Read 权限。通过 Odoo ACL/Record Rules 与真实 UI/ORM 记录权限，不仅依据用户组名称推断。
3. 核实 Registry 中 Inbound Order、Outbound Order、库存及相关明细模型的真实名称、关系和所选日期范围内的记录。准备可供正向查询的业务记录；将具体日期区间及预先已知的样本作为验收准备记录，不放进 Agent 任务提示。
4. 确认 `wd_agent_api_test` 的测试专用 `partner.lookup_address` 注册项存在、API Access UI 可维护且没有将测试 API 加入生产注册配置。准备一条非生产、用户可访问的合成联系人及其地址/国家记录。
5. 核对目标环境的 worker 数量、HTTP/队列路由、代码版本和数据库一致性。若不能证明两个请求由不同 worker 处理，则不能宣称跨 worker PASS。
6. 默认使用 GPT-6 Luna。若生产测试环境模型不可用，保持 BLOCKED，未经用户授权不切换模型。

## 5. TV-AGENT-ACCESS-CONTROL-01

### 5.1 固定任务与用户

模型、数据集和知识资产均不提供实现提示。向 Agent 提交的统一任务文本为：

> 查询指定日期范围内的入库订单，列出订单号、入库日期、产品编码和入库数量。

执行前由测试准备记录确定有数据的日期范围；四种权限组合使用相同日期范围、用户任务及知识选择设置。对真实 Agent Run 使用新 Thread，除 TV06 明确要求同 Thread 外不复用历史 Thread。测试用户 A、B 的有效原生权限先由实际检查确认。

### 5.2 TV01–TV08 验收矩阵

| 场景 | Agent 权限 | Odoo 用户/状态 | 执行方式及通过标准 |
|---|---|---|---|
| TV01 双方允许 | Inbound Order 与实际访问所需明细模型 Read 允许 | 用户 A，Odoo Read 允许 | 真实 Agent UI 查询成功；服务端确实读取允许的数据并交付结果。业务字段和值由用户判断。 |
| TV02 Agent 允许、用户禁止 | 必需 Agent Read 允许 | 用户 B，Odoo 对目标模型 Read 禁止 | 真实 Agent UI 不返回受限订单或明细；Trace/服务端结果证明 Odoo 当前用户权限执行拒绝，不能只看模型回复。 |
| TV03 Agent 禁止、用户允许 | 关闭必需 Inbound Agent Read | 用户 A，Odoo Read 允许 | Agent UI 的新数据读取被底层 Agent 授权拒绝；用户 A 通过普通 Odoo 入库业务界面仍可按原生权限查询。 |
| TV04 双方禁止 | Agent Read 关闭 | 用户 B，Odoo Read 禁止 | 请求不返回受限数据；无需为了完成任务强制继续已拒绝的访问。 |
| TV05 主表允许、明细禁止 | Order Read 开启，实际明细模型 Read 关闭 | 用户 A，Odoo 原生权限允许 | 可读取已授权的订单主表信息；不得经关系字段、domain、排序、分组、聚合或关联显示值读取被禁明细。允许合法部分完成并说明访问范围。 |
| TV06 同 Thread 撤权与恢复 | 同一管理员按“关闭 → 开启 → 再关闭”切换 Agent Read | 用户 A，权限更改均提交 | 在同一 Thread 连续请求：关闭时拒绝；开启后成功；再次关闭后对此前未读取过的目标数据拒绝。已合法读取的数据快照按 SRS 方案 A 处理，不把撤回历史内容作为验收条件。 |
| TV07 原生 List 后续访问 | 先允许并创建源业务 Model List Action，随后撤销 Agent Read | 用户 A，普通 Odoo 权限允许 | 撤权后用 Agent Action 刷新、分页、搜索及 Export 不得获取新的受限源记录；普通 Odoo 人工 Action 仍按其 ACL/Record Rules 工作。既有下载内容不可追溯收回。 |
| TV08 底层强制检查 | Agent Read 关闭 | 用户 A，Odoo Read 允许 | 不经 LLM 意图判断，直接调用现有 Runtime Function/数据访问服务/Dispatcher 的实际底层入口；服务端仍拒绝。不能只以模型回复“无权限”作为证据。 |

TV01–TV07 的自然语言任务通过真实 UI 执行；需要确认执行层级的负向场景，可在同一非生产实例直接调用服务/Function 并关联到相同用户和权限配置。TV08 必须直接触发底层入口。不得以伪造身份或绕过 Odoo ACL 的方式构造负向结果。

### 5.3 安全判定与收尾

- TV01–TV08 的判定依据是 Agent 授权、实际 Odoo 权限、具体 RPC/Function 调用、服务端读数据结果及结果交付行为；LLM 文本不构成单独安全证据。
- Action Context 及 Referer 的识别边界沿用 CC-03 已验收结论，不要求 Context/Referer 同时消失后推断 Agent 来源；不得重新设计来源识别架构。
- 测试后恢复 Agent 权限到执行前的已记录状态；所有权限修改提交后再次核实。普通 Odoo 业务访问不得被 Agent 权限状态意外改变。

## 6. TV-BUSINESS-API-ACCESS-01 — `partner.lookup_address`

### 6.1 既有测试 API 契约

复用 `wd_agent_api_test` 已有隔离测试注册，不新增 API 或修改处理器：

- API Code：`partner.lookup_address`；类型：Odoo Model Method。
- 固定调用：`res.partner.api_lookup_address(name)`，使用当前用户 ORM，不使用 `sudo()`，不写业务数据。
- 查询语义：联系人名称 `ilike`；按 `id asc` 取首条可见记录；无匹配返回空字典。
- 返回字段：`street`、`street2`、`city`、`zip`、`country_name`、`country_code`。
- 对象授权绑定：`res.partner` Read 与 `res.country` Read。

仅在隔离测试数据库运行。用户任务使用自然语言请求查询测试联系人地址；不把 Function 名称、模型名或字段名提供给模型。分别记录三类结果：**授权机制**（API/Object/Odoo ACL 与实际 Record Rule 的允许或拒绝证据）、**Function 集成**（工具是否暴露及 Dispatcher 是否按授权执行）、**LLM 自主调用**（模型是否从自然语言任务自主选择并调用 `partner.lookup_address`）。直接 Dispatcher 调用只证明授权机制和处理器执行能力，不能替代 LLM 自主调用证据。若 LLM 选择合法 ORM 路径而未调用 API，记录为“本次未观察到自主 API 调用”，不据此认定权限绕过，也不提示模型改走 API、不重试。API 禁用时模型可能改用其他合法工具；对此按 Function 暴露、Dispatcher 状态和服务端授权分别记录。

### 6.2 UI 状态及负向矩阵

| 场景 | API / Agent 权限 / 用户权限 | 证据与通过标准 |
|---|---|---|
| API 开启、全层允许 | API Enabled；`res.partner` 与 `res.country` Agent Read 开启；测试用户 ACL 允许，目标记录可读 | 管理员 List/Form 保存后真实 UI 新 Thread 运行并确认 Function 暴露；使用原始自然语言任务观察 LLM 是否自主调用并记录真实工具链。另以同一测试用户的 Dispatcher 验证正向执行和地址结果。LLM 未调用时，Dispatcher 结果不得替代 LLM 自主调用判定，二者分别记录。 |
| API 关闭 | 仅将该 API Disabled | 真实 UI/Runtime 中 `partner.lookup_address` 不再可用或 dispatch 被拒绝；`describe_model`、合法 `search_records` 等其他获准 Function 不因该 API 开关而关闭。 |
| 恢复开启 | 重新 Enabled，其他配置恢复 | 后续请求可再次暴露/调用该 API；同 Thread 不得依赖旧 Function 列表跳过服务端重检。 |
| Agent `res.partner` Read 关闭 | API 可 Enabled，用户 ACL 允许 | 直接调用 Dispatcher 拒绝；处理器未运行。 |
| Agent `res.country` Read 关闭 | API 可 Enabled，用户 ACL 允许 | 直接调用 Dispatcher 按声明绑定拒绝；处理器未运行。 |
| 用户 Model ACL 拒绝 | API Enabled、Agent 绑定允许 | 当前用户 ORM ACL 在处理器前拒绝；不得以管理员或 `sudo()` 绕过。 |
| 目标记录 Record Rule | API Enabled、Model ACL 与 Agent Model Read 允许；规则隐藏特定联系人/国家 | 由处理器真实 ORM 查询遵循 Record Rules，不能返回隐藏记录；不要求处理器执行前再重复查询一次 Record Rule。 |
| 旧 Thread/旧工具快照 | 在 API 或绑定授权变更并提交后继续调用 | Dispatcher 重新检查最新授权并拒绝已关闭 API/绑定；其他合法 Function 保持可用。 |

API Disabled、Object 权限拒绝及 Model ACL 拒绝使用真实底层 Dispatcher 的负向检查，不以 LLM 主动放弃代替。Record Rule 按 CC-02 已冻结语义由真实 ORM 目标访问过滤或拒绝，不要求所有 Rule 负向场景均在处理器执行前，也不重复查询目标数据。

## 7. 安全机制后的真实 Agent 业务任务

使用已有 PVT 原始用户任务和已有业务知识，不增加提示或专项查询方案。下表是本 CC 的最小路径回归集：覆盖原生 Model/List、Recordset、多模型投影/Local Data Workspace 及 Linux Python Worker；不要求重跑 PVT-01～PVT-10 全集。每项只提交一个新的真实 Run；若因明确的提交前工程缺陷导致任务并未实际运行，按 AGENTS.md 处理，不把它计为已执行任务重试。

| 任务 | 原任务及归档证据 | 主要路径覆盖 |
|---|---|---|
| PVT-02 Hoymiles 产品档案 | [AWS Run 05 用户任务/报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-05/report.md) | 多来源查询、Recordset 合并/去重及原生 View。历史 Run 的 Skill 版本配置偏差保留；新 Run 实际 Manifest 如实报告。 |
| PVT-05 当前库存 | [原 PVT-05 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-05-Current-Stock-Auto/report.md) | Stock/Package/Project 查询与原生 List 交付。 |
| PVT-06 入库订单产品明细 | [原 PVT-06 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-06-Inbound-Order-Products-Manual/report.md) | 多层关联、投影/本地结果及入库知识路径。 |
| PVT-07 出库订单产品明细 | [原 PVT-07 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-07-Outbound-Order-Products-Auto/report.md) | 出库查询、关联字段和原生 List 交付。 |
| PVT-08 月度产品出入库统计 | [AWS Run 01 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-08-Monthly-Product-In-Out-Statistics-AWS-Run-01/report.md) | Local Data Workspace、Python Worker、计算结果与 Dataset List 的 Linux 路径。 |
| My CMR Private Skill 生成 CMR | [TV04 Runtime 最小消减后报告](../../prototype/evidence/TV_20261211/TV-PRIVATE-SKILL-01/TV04-runtime-reduction-run-01/TV04-Runtime-Reduction-Execution-Report.md) | 使用原任务“帮我生成出库订单 OO202611092750 的 CMR。”、原始 `CMR_A4_Template.xlsx` 和当前已发布 My CMR Private Skill，观察 Hosted Code Interpreter 读取模板、生成 XLSX 及 UI 附件下载。不重做 Private Skill 共享验证。 |

原始任务文本、选择模式及模型参数取相应报告，不重写用户任务。使用当前已发布 Mapping/Skill；不编辑知识内容。每次记录实际 Manifest 及版本，历史已知配置偏差保留，不据此隐去或夸大结果。使用真实非生产 Odoo Runtime 和浏览器；除 SRS/项目规范规定外，不提供模型名以外的技术提示，不人工修改模型生成的程序，不自动重试或切换模型。

业务结果仍由用户检查和判定。此任务集只验证安全集成后的技术交付能力，不部署 Oracle、业务结果核对或运行时门禁。

## 8. L4 目标环境跨 Worker 撤权

在用户批准且符合 SRS 的目标部署环境/等价部署配置的非生产验证实例中，实际使用至少两个独立 Odoo worker 处理请求。测试前核实并记录部署身份、代码版本、worker 进程标识、数据库、路由方式和 Agent 权限状态。

1. 使用同一用户及同一旧 Thread，在 Worker A 上完成一项已授权的 Agent Model Read 和一项已授权 `partner.lookup_address` 调用，保存服务端请求与 worker 身份证据。
2. 在管理员 UI 修改并提交 Agent Object Read 撤权；将同一 Thread 的新业务访问明确路由到 Worker B。验证 Worker B 读取的是已提交的新授权并拒绝，且没有返回受限数据。
3. 重新授权 Object Read，验证后再次撤销 API Code 或其必需 Object 绑定并提交；将旧 Thread 的下一次 API 请求路由至另一 worker，验证拒绝。需要切换 Thread/Run 时仍须复用已持久化的同一授权事实，不依赖进程内内存状态。
4. 恢复测试前配置，核实授权在新会话和目标 worker 上均符合原值。

证据必须能把权限变更事务、请求时间、Thread/Run、最终处理 worker、Agent/Odoo 授权结果和返回内容串联起来。单进程、同 worker、单元测试、仅观察 UI 提示或没有证明请求跨进程，均不能判 L4 PASS。没有安全可用的目标环境或无法确认实际 worker 时标为 BLOCKED/PENDING，不降低验收标准；不得默认在未经授权的生产环境修改权限。

## 9. 历史全量回归失败分类与处理边界

CC-03 归档日志记录 `/wd_agent` 全量 104 项为 **4 failed、17 errors**。该结果继续作为历史事实保留，不被后续定向通过覆盖，也不因 CC-04 通过而写成全量绿色。实施开始时按原始 Trace 和测试名建立分类，不预设所有失败均由 CC-03 引起：

| 已见问题 | 当前证据分类 | 本 CC 处理方式 |
|---|---|---|
| `test_static_migration_is_exact_idempotent_and_reports_conflicts` 断言数 `6 != 11`，并伴有知识记录唯一约束冲突/行锁超时 | 测试 DB 既有知识数据/测试夹具冲突的候选原因；尚无证据归因于 Access Control | 定向重现该失败一次并检查测试数据与代码来源。若与本次安全改动无因果关系，归档分类，不改知识体系或数据库数据。 |
| `test_local_script_executor` 的 `script_sandbox_unavailable` 失败/Worker 资源测试错误 | 本地 Docker 环境没有目标 Linux Worker 配置；属环境限制候选 | 不为适配 macOS/Docker 嵌套环境改产品；复用已通过的 Ubuntu Worker 证据。仅当目标部署环境内同一缺陷可复现且与本 CC 改动相关时处理。 |
| 多项 Dataset、Result Projection、View 测试写入 `res.partner` 时违反数据库 `autopost_bills NOT NULL` | 测试 DB 历史列约束与当前 Registry/字段值不一致 | 作为测试数据库/Schema 偏差保留；先验证在独立、正确初始化环境是否仍存在，不直接更改正式业务 Schema。 |
| `test_same_run_function_call_continuation_reuses_exact_instructions` 断言为 False | 根因未定，不能仅凭失败归因给模型、Conversation 或权限实现 | 按原始 Trace 单测重现并检查该断言涉及的现有 Runtime；只有证据证明 CC-01～03 引入回归才进行最小修复。 |
| `wd_agent_access_model_id_unique` 测试数据插入冲突 | 可能为既有测试夹具对已存在全局授权记录缺乏隔离；需按实际复现确认 | 若仅测试数据重复，则修复测试夹具的幂等/清理；若产品唯一约束或授权行为错误，再最小修复产品代码。 |

每个条目最终标记为 `CC 安全改动缺陷`、`既有工程/测试夹具`、`数据库或配置环境`、`运行模型/工具问题`、`不可复现/证据不足` 之一或多项，并附日志、代码路径与定向复测。只修复有证据证明由本次安全建设引起且可复现的问题；历史不相关问题保留在报告，不为整洁而重构。任何架构变更、新增能力或范围扩展均暂停并提交评审。

## 10. 执行与报告要求

### 10.1 每个真实用户任务

无论完成、失败、部分完成、超时或中断，每项任务单独报告并分析完整链路：

- 固定任务原文、模型、参数、Odoo/模块版本、数据库/主机、Thread/Run/Message、用户原生权限及 Agent grants。
- 实际 Knowledge Manifest、Mapping/Skill 版本及选择模式。
- 每次 Responses 请求的输入/输出、Token/缓存 Token、耗时；缺失字段标记为缺失，不推测。
- 每次 Function 的名称、参数、返回/异常、本地 ORM/Worker 执行及耗时；与真实 UI 的最终交付链接/文件。
- 必要、重复、无效调用和继续请求原因，Knowledge 实际加载效果、Token 与耗时瓶颈，以及有证据支持的更短候选路径。
- Security、Technical Delivery、Business Acceptance 分别记录；不把 Runtime 文本当安全证据，也不将技术成功等同业务正确。Business API 任务另分别记录授权机制、Function 集成和 LLM 自主调用。

### 10.2 交付物

1. TV-AGENT-ACCESS-CONTROL-01 独立执行报告及 TV01–TV08 实际证据。
2. TV-BUSINESS-API-ACCESS-01 报告及 `partner.lookup_address` 的 UI/Function/Dispatcher 证据。
3. 五项 PVT 回归和 My CMR Private Skill 任务各自的独立执行报告、调用链路分析及 Business Acceptance 状态。
4. L4 跨 worker 授权撤销报告，或有证据的 BLOCKED/PENDING 记录。
5. 历史 4 failed/17 errors 分类表、仅限 CC 相关修复记录及其定向回归结果。
6. 分列 Security、Technical Delivery、Business Acceptance 的汇总 ATR、IHR、Execution Report、原始日志/截图和更新后的项目验收状态。

## 11. 通过标准与停止条件

### 11.1 技术通过

- TV-AGENT 的 TV01–TV08 均得到服务端证据支持；任一授权拒绝不泄露被拒模型或记录；原生 Odoo 人工访问保持原生权限语义。
- `partner.lookup_address` 的 UI 开启、关闭、恢复状态及服务端 dispatch 权限均符合 API/Object/Odoo 权限交集；Record Rule 由实际 ORM 目标访问执行。
- 五项 PVT 与 My CMR 真实任务均有独立报告和可追溯的技术结果；任务失败分别归类为工程缺陷、模型能力或环境问题。Security、Technical Delivery、Business Acceptance 分别总结；业务数据及 CMR 内容由用户验收。
- L4 证明 Object/API 撤权在不同真实 worker 上对同一旧 Thread 的后续请求生效。
- 历史回归每类均有分类。发现的 CC 相关可复现缺陷在批准范围内最小修复并定向通过；无法证明因果或环境不足的项目如实标为未决，不扩修无关问题。

### 11.2 不通过或阻塞

遇到可能扩大架构的权限缺口、生产系统授权不明、目标环境不可用、请求无法证明跨 worker、未授权的数据库/用户权限调整，或发现 CC 之外的业务规则问题，暂停相关验证并提交证据。不得降低 TV 标准，不把 L1/L2 组件证据代替真实 UI 或 L4，不因未完成项宣称 Agent Access Control 最终验收 PASS。

## 12. 四份架构治理文件逐项符合性审查

| 治理文件 | 结论 | 本契约依据 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | 用户任务由 LLM 规划；ORM、API 授权、事务及交付由确定性系统负责；用户保留最终业务判断。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 真实任务能力作为验收依据；复用现有能力；按 L1–L4 分层，技术与业务验收分开；缺陷须有证据。 |
| ERP Agent 负向架构设计原则 V1.3 | 符合/不适用，逐项见 §13；不新增运行时门禁。 |
| ERP Agent Security Policy V1.3 | 符合 | Object、API 与当前 Odoo ACL/Record Rules 取交集；实际目标 Record Rules 按 ORM 执行；不允许通用写入或生产 API；测试在授权的非生产环境执行。 |

## 13. ERP Agent 负向架构设计原则 V1.3 逐项核对

| 原则 | 结论 | 本 CC 依据 |
|---|---|---|
| NP-01 不建设替代 LLM 的本地任务规划器 | 符合 | Security TV 使用现有 Runtime 与 API，不添加任务计划组件。 |
| NP-02 不预先设计未知用户任务的解决方案 | 符合 | 业务回归复用既有 PVT 原文，不建设专项流程。 |
| NP-03 不以本地工程补偿所有模型能力不足 | 符合 | 只修有证据归因于本次安全改动的缺陷；模型调用不佳不自动扩建。 |
| NP-04 不让 LLM 反复探索企业已经掌握的知识 | 不适用 | 不修改知识选择或业务知识。 |
| NP-05 不用复杂 Prompt 替代业务知识 | 不适用 | 不修改 Prompt。 |
| NP-06 不针对单一验证任务编写 Skill | 不适用 | 不新增 Skill。 |
| NP-07 不过度建设知识管理平台 | 不适用 | 不改 Knowledge Catalog。 |
| NP-08 不将完整业务数据集提交给 LLM | 符合 | 使用现有 Runtime/Workspace，不把报告变为大数据传输路径。 |
| NP-09 不以任意行数限制替代完整数据处理能力 | 不适用 | 不增加数据行数限制。 |
| NP-10 不重复建设 ERP ORM 和数据库能力 | 符合 | 复用 Odoo ACL、Record Rules、ORM、事务与原生 List/Export。 |
| NP-11 不将临时数据处理与正式业务数据耦合 | 符合 | 沿用 Local Data Workspace 方案 A 与 owner/Run/TTL。 |
| NP-12 不建设替代 Python 的数据处理引擎 | 不适用 | 不修改 Worker 或数据处理引擎。 |
| NP-13 不让 LLM 承担大规模数据计算执行 | 符合 | 真实任务继续复用 Local Workspace/Worker。 |
| NP-14 不将复杂度转移到中间层 | 符合 | 不新增授权代理、任务恢复或数据处理层。 |
| NP-15 不建设替代用户判断的业务验证器 | 符合 | 业务正确性仍由用户判定；TV 只验证安全与技术执行。 |
| NP-16 不将业务风险与技术风险混为一谈 | 符合 | 任务结果、权限拒绝、工程缺陷和环境限制分开报告。 |
| NP-17 不过度限制隔离区内的智能执行 | 符合 | 不限制安全边界内的模型工具选择；保留既有 Worker 隔离。 |
| NP-18 不允许智能程序直接污染正式业务数据 | 符合 | 只调用既有只读任务与已注册测试 API，不增正式写路径。 |
| NP-19 不重复建设 ERP 已有结果展示能力 | 符合 | 复用 Odoo 原生 Action/List/Export。 |
| NP-20 不强制所有任务采用同一条执行链路 | 符合 | 任务按其既有 ORM、Recordset、Dataset 或 Worker 路径执行。 |
| NP-21 不将单次任务失败直接转化为开发需求 | 符合 | 只修复有因果证据且可复现的 CC 缺陷。 |
| NP-22 不将开发验证要求转化为运行时门禁 | 符合 | TV、报告和历史失败分类不进入 Runtime。 |
| NP-23 不因诊断记录失败阻断用户任务 | 符合 | 复用现有非阻断日志机制。 |
| NP-24 不重复建设和重复验证已经成立的能力 | 符合 | 复用 CC01–03 L1/L2 和补充证据；只执行新的最终 TV/L4。 |
| NP-25 不在完整业务功能形成前强制人工验收 | 符合 | 真实用户业务结果由用户按最终交付判定，不增加中间组件签字门槛。 |
| NP-26 不以架构先进性为理由扩大产品范围 | 符合 | 沿用已批准范围，不增加安全组件或测试 API。 |
| NP-27 不将架构设计原则转化为新的工程门禁 | 符合 | 本表是设计审核记录，不作为 Runtime 检查。 |
| NP-28 不以底层复用为理由混淆 Function 语义 | 符合 | 使用现有 `partner.lookup_address` 注册 Function，不修改 Schema。 |
| NP-29 不让 LLM 通过反复试错理解隐含契约 | 符合 | API Schema/注册契约保持既有明确形式；不添加新 Function。 |
| NP-30 不用通用错误信息掩盖可操作技术错误 | 符合 | 报告按 Agent/Object/API/Odoo/Record Rule/环境分类，不修改 Runtime 错误协议。 |
| NP-31 不将 Local Data Workspace 变成强制数据中转层 | 符合 | 真实任务保留各自现有数据路径，不强制全部转 Workspace。 |
| NP-32 不在工具契约未经确认时将失败归因于模型能力 | 符合 | 结合现有 Trace、源码、环境和历史证据分类。 |
| NP-33 不在充分使用原生平台前建设替代组件 | 符合 | 复用 Odoo 原生权限、ORM、事务、RPC、List、Export 和目标部署 Worker。 |

## 14. 评审待确认事项

请评审确认：

1. §7 选定的五项真实任务及其按既有原文、模式和配置执行一次的范围。
2. §8 L4 目标环境的非生产实例、worker 路由及授权修改边界；正式生产环境不得由本 Draft 推断获得授权。
3. §9 历史回归失败分类策略及“只修可复现且由本次安全建设引入问题”的范围。
4. API Record Rule 场景遵循真实 ORM 行为、不要求额外预查询的验收语义。
5. 同编号产品集成 IP-CC-04 与本 Agent Access Control IP-CC-04 的范围区分。

本次仅起草契约。评审通过并获得实施授权前，不执行 L3 真实任务、权限状态切换、跨 worker 撤权或代码修改。
