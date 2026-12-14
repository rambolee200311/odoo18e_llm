# BeeSmart Agent v1.0 — SRS/TDD Gap Analysis

| 属性 | 内容 |
|---|---|
| 状态 | 已冻结，与 SRS/TDD v1.0 一同作为产品级需求/设计差异记录归档 |
| 审查日期 | 2026-12-14 |
| 源码基线 | `BeeSmart Agent/wd_agent`，manifest `18.0.1.0.40`，候选 commit `e3b1d7e`（供评审） |
| 冻结基线 | [SRS v1.0](BeeSmart-Agent-SRS-v1.0.md)、[TDD v1.0](BeeSmart-Agent-TDD-v1.0.md) |

## 1. 结论摘要

2026-12-08 冻结的 SRS/TDD v1.0 以 `wd_agent 18.0.1.0.8` 和当时的 Local Data Workspace、Python Worker、Knowledge Management 计划为基线。之后，用户批准并完成了 Agent Object Access 与 Business API Access 授权路径分离、Knowledge Catalog Runtime 选择及 Manifest、Thread 顶部 Create Skill 完整草稿流程、Durable Usage Ledger、Pricing & Spend、Analytics 与 Budgets。整合基线初稿基于 `18.0.1.0.39`；本轮部署验证候选为 `18.0.1.0.40`。原始冻结版仍为历史基线，整合版经本轮定向术语修订后描述当前获批产品。

本次整理把**已批准决策**、**当前实现**和**验收证据**分开记录，不把通过一个 CC 等同于所有产品能力验收完成。主要未结事项是：Thread B 在正确加载已发布 Skill 的情况下仍未保留源 Excel 模板布局；PVT-08 Action 1208 交付失败；CC-04 范围内 PVT/CMR 补充回归保持 deferred；AUBM 的 Hosted CI 价目、管理员独立 UI 和历史全量失败分类已转入产品发布验收。上述事实没有被重写为通过，也没有据此新增架构或运行时门禁。

本轮定向修订统一产品定位为“嵌入 Odoo ERP 的企业级智能业务执行与扩展平台”，按八项产品能力映射到既有五项架构核心能力，并补明用户业务决策权与不可豁免的安全/权限/技术边界。Private Skill 的所有权、共享、引用层级、版本解析、撤销共享及其与业务数据授权的关系，以及 Responses `instructions`、Incomplete Response、Local Data Workspace 快照生命周期、`limit_time_real=1800` 的环境适用范围和当前模型配置边界，均依照批准文档及源码分别表述。该次 SRS/TDD 整合仅修正文档；本次独立部署验证修复了新装静态知识初始化，并记录于本 Gap Analysis 的增补条目。历史验收状态未改写。

## 2. 审查范围与方法

对照源码与现存文件审查了：

- 冻结 SRS v0.5/v1.0、TDD v1.0、较早的 v1.0 Draft/修订稿和 Implementation Plan；
- ERP Agent Architecture Design Philosophy v1.2、Construction and Validation Guide v1.1、Negative Architecture Principles v1.3、Security Policy v1.4；
- Agent Access Control SRS/TDD/IP、授权路径分离提案及其 TV/最终报告；
- Knowledge Catalog 与 Runtime Knowledge Selection 的 CC、CPST v0.2 冻结契约、SRS/TDD、HVR 和 Final Acceptance；
- AUBM 各 CC、决策、IHR/ATR/HVR/Final Acceptance 与原始运行证据；
- PVT 总体分析、具体 PVT 报告、TV、Office 附件预览、PVT/TV/HVR 归档和历史运行记录；
- 当前 manifest、Controller、Runtime、Knowledge Catalog、访问控制、Business API 注册/Dispatcher、结果集、Worker、View Generator、Usage/Pricing/Budget/Analytics 模型、ACL/Record Rules、OWL 和定向测试源码。

原 SRS/TDD 整合回合是文档和源码审查，未改代码、未调用真实模型、未运行浏览器验收或重跑历史测试。随后单独进行的部署验证修复了首次安装目录初始化，并记录于 §4.2。

## 3. 文件和决策沿革

| 来源 | 原始定位 | 现状及本次处理 |
|---|---|---|
| SRS/TDD v0.5 与冻结 v1.0 | 产品基线：Agent Thread、Responses、当前用户 ORM、Workspace、Python Worker、原生 List、早期知识管理目标；Office 生成、Business API、AUBM 不在当时范围或未形成。 | 保留原件。已冻结的 v1.0 整合基线将其有效要求与后来批准的产品能力统一起来。 |
| Knowledge Catalog IP-CC-01 与 Runtime Knowledge IP-CC-02 | 两模型知识目录、版本/发布/恢复、Auto/Manual/Auto+Manual/All、已发布版本解析、实际 Manifest。 | 已落地于 `knowledge_catalog.py`、`agent_runtime.py` 和原生视图；以实际代码与关闭证据描述。 |
| Security Policy v1.4、Access Control TDD v1.2、授权路径分离决策 | 直接 Object Access 与 Business API 两条独立授权路径；移除 API Required Object Access Rights/`permission_bindings`。 | 用户已批准；源码分别保留 Object 权限服务及 API Enabled/固定 registry/Dispatcher，API 不再继承模型 CRUD 授权循环。 |
| CC-CPST-01 v0.2 与 HVR-CPST-01 | Thread 顶部专用 Create Skill；模型生成 Name、Description、Markdown 和 Public Skill/Mapping 引用建议；复用 Conversation 与 Catalog。 | Create Skill、用户编辑/保存/发布、新 Thread Manifest 加载已实测。已修复“已持久化但 UI 报失败”。Thread B 文件输出未保留模板，原因未确定；不能宣称完整 HVR 通过。 |
| CC-AUBM-01/02/03 与 PD-AUBM 决策 | Durable Usage、逐 Response USD 价格/快照、Analytics、预算、提醒、站内权限。 | 三个 CC 均已关闭；批准决策反映在冻结 SRS/TDD。真实 HVR 的错误快照/历史通知被接受并保留，Hosted CI 为 `rate_missing`；待办转产品发布验收。 |
| CC-04 最终验收 | Security PASS；技术交付 PASS（该 CC 范围）；Business Acceptance DEFERRED。 | 延续原状态。PVT/CMR 未完成补充回归、Action 1208 失败和全量回归失败归产品级审阅，不视为 Security 未通过。 |

原有多个同名 `SRS-BeeSmart-Agent-v1.0-Draft.md`、TDD Draft/Final Draft 及早期冻结版均未覆盖。本次三份整合文件保存在独立目录；用户已批准后，新整合 SRS/TDD 成为 v1.0 产品级基线，旧文件继续作为历史基线，不覆盖。

## 4. 核心差异与实现状态

| 能力 | 已批准的当前产品要求/架构 | 当前源码与证据 | 状态 |
|---|---|---|---|
| Agent Runtime / Thread | Odoo 对话、Responses Conversation、工具自主选择、SSE、Message/Attachment、手动及自动 Thread 命名；不强制一条工具路径。 | `agent_thread.py`、`agent_message.py`、`agent_runtime.py`、`controllers/main.py`、Agent OWL。PVT 与 Thread Naming 证据支持部分真实交付。 | 已实现；业务任务验收按既有 PVT 状态分别保留。 |
| 直接 Data Access | Agent Object grant 与当前用户 Odoo ACL/Record Rules 的交集；当前公司/字段权限继续生效。 | `agent_access.py`、Runtime ORM 工具、Agent 专用 Action/RPC 和导出访问检查；TV01–TV08 已归档通过。 | 已实现；安全证据已通过，不重测。 |
| Business API | 可信代码注册、API Enabled、固定绑定、严格参数校验；API 自身负责 caller/operation/output scope，包括契约化 sudo。无 Object CRUD 绑定；Enabled 不影响普通 Odoo 路径。 | `business_api_registry.py`、`business_api_access.py`。授权路径分离 TV 与 AWS 双 Worker L4 通过。源码仓库中的注册定义在隔离 `wd_agent_api_test` 模块，未发现生产业务 API 注册定义。 | 安全框架已实现并验收；生产 API 清单/业务能力未由当前源码证明。 |
| Knowledge Management | Catalog 文档/版本、Public/Private、owner/share、草稿、发布、比较、恢复、引用；选择模式与实际 Manifest 可追溯。知识不授予数据权限。 | `knowledge_catalog.py`、Catalog views、Runtime resolver/Manifest、Message 存储。CC-CPST 定向自动化和 UI 证据。 | 生命周期和 Runtime 集成已实现；知识内容质量由用户验收。 |
| Local Data Workspace | 结果集留在 Odoo；完整分页；schema/ref 而非完整业务行送模型；Owner/Run/公司边界；临时资源 TTL 清理；复用 ORM/原生视图。 | `result_set.py`、Runtime、View Generator、Record Rules；CC-01/02、PVT 与 Linux Worker 证据。 | 已实现；32 逻辑列、部分投影/Null 能力为实现边界；不应写成永恒产品限制。 |
| Intelligent Execution | 简单任务可直接 ORM/Recordset/List；需要时可将结果交本地 Python Worker 或 OpenAI Hosted Code Interpreter；模型自主组合。 | `local_script_executor.py` 支持本地隔离执行及 Linux rootless Podman 路径；Runtime 暴露 `execute_local_script`、Hosted CI。 | 已实现且有路径证据；跨环境配置/完整套件结果不能推及所有部署。 |
| Create Private Skill from Thread | 顶部专用操作，使用同一 Thread/Conversation、历史消息/工具摘要、可读 Manifest、Thread 用户附件与 Catalog 候选，生成完整草稿，用户编辑后沿用现有发布和新 Thread 复用。 | `/wd_agent/send` 的 `create_skill`、`run_turn(operation=...)`、Catalog draft 创建、SSE `skill_draft`、前端按钮和已发布 version resolver。真实 UI 生成、编辑/保存/发布和新 Thread Manifest 通过。 | 已实现且主要管理链通过；完整业务 HVR 部分失败。 |
| Office 文件 | Odoo 附件上传/保存/访问；Runtime 将授权附件交 Responses/Hosted CI，读取生成文件并保存私有 Odoo 附件；只读预览/下载复用 Odoo/ONLYOFFICE。 | `/wd_agent/send`、`_upload_attachment`、`_download_output_files`、`ir.attachment`、OnlyOffice preview controller/UI。Office Preview CC 通过。CPST Thread B 的 CMR XLSX 有效但未保留源模板结构，QR/Excel 桌面打开未完整确认。 | 基础附件与预览已实现；基于模板的文件交付未通过一次，根因未定，列为产品发布验收遗留。 |
| Usage Ledger | 任务和每个 Response 的独立 Usage事实；缺最终 Usage 时待核实；主任务回滚不丢失已采到的 Usage。 | `usage_ledger.py` 独立 cursor 写入 Usage Run/Response；CC-AUBM-01 ATR-RUN-006 11/11 接受。 | 已实现；历史 Usage 未回填，从启用后统计。 |
| Pricing / Spend | USD、Europe/Amsterdam 业务日期、每周/模型变化时人工核价、历史价格不可覆盖、逐 Response 精度、`rate_missing` 可补算不阻断。 | `pricing.py` 价格/快照/成本行/CI session；CC-AUBM-02 ATR-RUN-008 9/9 接受。 | 已实现；Hosted CI 价格缺失及补算仍待产品发布验收。 |
| Analytics / Budgets | OWL 工作台 + 原生 List/Form/Graph/Pivot；普通用户本人、`base.group_system` 管理全部；按批准策略阻止新任务，提醒及调整可追溯。 | `analytics.py`、`budget.py`、dashboard assets、views/ACL/Record Rules；CC-AUBM-03 ATR-RUN-015 18/18 与真实 HVR 被用户接受。 | 在 CC 范围关闭并接受限制；管理员独立 UI 未验证，转产品发布验收。 |

### 4.2 部署验证修订（18.0.1.0.40 候选）

本次部署验证发现并修复首次安装缺少静态 Knowledge 初始化的问题：新增 Odoo 原生 `post_init_hook(env)`，复用现有 `_migrate_static_knowledge()`，不增加知识导入引擎。隔离 Odoo Enterprise 18 新装后核实 6 个 Mapping 与 5 个 Skill 均有已发布版本；从 `.39` 升级到 `.40` 后原有 11 个目录文档保留。数据库与 Filestore 配对备份恢复后，ORM 读取的私有附件字节与源文件 SHA-256 一致。详细环境、命令结果、测试计数差异和限制见 [Deployment Verification Report](../../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md)。

部署 Profile 为 Odoo Enterprise `18.0+e-20250619`、Python 3.11.18、Ubuntu 24.04.5 aarch64、PostgreSQL 16.14；优先目标 Odoo 18 CE 尚未在本轮验证。该候选不等于最终 RC 或正式版本。

### 4.1 本轮定向修订结论

| 定向事项 | 批准依据和当前源码 | 冻结 SRS/TDD 中的规则/状态 |
|---|---|---|
| 产品定位与能力关系 | BeeSmart Agent 产品层按 Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API 五项责任域描述；Create Private Skill 属于 Knowledge Management。四份治理文件保留其原有架构原则与技术基础能力术语。 | SRS/TDD 和架构索引统一使用五项产品责任域；Mapping/Skill、ORM、Workspace、Python Worker、Result Delivery 作为技术执行机制说明，不修改四份治理文件或新增组件。 |
| 用户最终业务决策权 | 架构设计思想规定“用户负责决策”；Security Policy、API 契约、Odoo 权限和已批准产品规则定义硬约束。 | SRS 明确可由用户确认的业务假设/风险，及不可通过确认绕过的安全、权限、业务 API、数据完整性和技术边界；这是责任边界，不新增风险确认界面/流程或运行门禁，也不把一次技术交付视作业务接受。 |
| Private Skill 生命周期 | CPST SRS v0.3、TDD v0.2 与 `knowledge_catalog.py`/`wd_agent_rules.xml`/`agent_runtime.py`。 | SRS FR-KM-01…12、TDD §3.2.1 明确 owner、共享只读、公共知识引用层级、发布版本关系快照、当前可读版本解析、Manifest 和撤销共享。移除共享不会改写旧 Message/Manifest 或撤回先前发给 Provider 的请求上下文；知识引用从不授予业务数据权限。 |
| 原生 Conversation 与 Knowledge 注入 | `agent_runtime.py` 创建/复用 Thread `openai_conversation_id`；把 Runtime 指令和当前 Run 的 Knowledge Block 组装进 Responses 顶层 `instructions`，Function continuation 复用同一 Conversation。 | TDD §4.2 说明 provider 原生历史与每 Run instructions 的区别、输入和工具结果承载位置；现有 Runtime，不新增生成引擎。 |
| Incomplete Response | Runtime 识别 `response.incomplete`，记录原因/已知 Usage、可用部分输出并结束为 incomplete；提示在同一 Thread 发送“继续”。 | TDD §4.2、§10 明确“继续”是同一 Conversation 中的新用户 Message/新 Run，不是隐藏重试或原 Response 自动续写。 |
| Local Data Workspace 授权生命周期 | 批准的 Security TDD v1.1 DEC-01 方案 A；`result_set.py` 记录 owner、Run key、公司、Schema、30 天 TTL，Worker 对 result_ref 和 Run 做检查。 | TDD §5、§5.1 描述来源 ORM 创建时双重授权，合法快照在 TTL 内可由原 owner 继续处理/查看；撤源权限阻止新源读取，但不收回快照/文件/模型上下文，不新增 lineage 或逐行重验。 |
| Odoo `limit_time_real` | HVR-CPST-01 AWS 8091 后续报告记录专用 `odoo.conf` 实际值 1800；TV04 本地 Docker IHR 记录有效进程命令覆盖为 1800。 | TDD §9 标注这是 Odoo HTTP worker 配置基线，不是产品代码或单任务额度；仅对明确配置且实际核实的 Profile 作事实陈述，不推及 8069 或所有 Odoo 实例。 |
| 当前模型与长期边界 | `agent_runtime.py` 默认 `gpt-6-luna`，配置白名单为 `gpt-6-luna`、`gpt-6-sol`；批准的真实 HVR 使用 GPT-6 Luna。 | TDD 将其作为当前实现能力，不声明永久架构限制或任意模型/provider 可用。未来新增模型需兼容性与产品决策；没有添加模型策略。 |

## 5. 明确变更、取消和未实现项

### 5.1 后续批准取代的早期文字

- 冻结 SRS v1.0 将 Business API、Office 文件生成编辑、Graph/Pivot、完整 Catalog Runtime、AUBM 列入不纳入/未实现。这是当时有效基线；之后的用户批准与 CC 已扩展相应当前产品范围。新整合基线记录当前范围，不反写旧 SRS。
- 较早 Security Policy 采用 API 与 Object Access 交集、API `permission_bindings` / Required Object Access Rights。批准的 v1.4 路径分离决定将其取消。代码中不保留该授权组件；API 由单独的 `wd.agent.api.access` 和业务实现自身授权。
- 早期 CPST 需求曾简化为 Composer 快捷提示词/普通消息转存。批准的 v0.3/v0.2 冻结要求恢复 Thread 顶部专用 Create Skill 和五类完整生成字段；当前源码实施的是后者。
- 早期 AUBM 草案未选定预算策略。PD-AUBM-01 已批准选择 B：配置预算时已知消费达到/超过额度阻止新的提交；任务运行中不停；未知价格不拒绝；允许负余额；追加后正余额可恢复。PD-AUBM-08/10/11 亦已批准并实施。
- `transform_result` 的复杂多操作 DSL/日期/Union/Join/Aggregate 方案被否决或取消；实际复杂通用加工交给 Python Worker。现有有限筛选、四则计算和排序保留兼容。

### 5.2 当前未实现或不在获批范围

- Provider Usage/Costs 对账、客户计费、发票、自动爬价/定价 Cron、独立 BI/数据仓库/预算审批平台：明确未纳入。
- 自动历史 Usage 回填：PD-AUBM-09 明确不做。
- 生产 Business API 的业务注册清单：当前仓库中只查到隔离测试 provider 的注册；安全框架存在不等于具体生产 API 已上线。
- AUBM 管理员独立浏览器 UI 流程、Hosted CI 生效价及历史补算、ATR-RUN-012 的 3 Fail/9 Error 产品级分类：转 BeeSmart Agent v1.0 发布验收。
- 全量 `/wd_agent` 回归在不同历史运行分别记录 4 Fail/9 Error 和 3 Fail/9 Error，且代码/测试时间点不同。它们是两组历史事实；较后的定向通过不替代全量分类和审查。
- Thread B Excel 桌面应用打开、附件 Provider 文件 ID/字节链路端到端证明、QR 内容独立解码：现有证据不足；不推测原因。

### 5.3 用户关闭但未批准为正常能力的失败

以下事项因关闭 CC 不会变为符合需求：

1. CPST Thread B 只选择已发布 My CMR HVR，却输出重建版布局，未保留源模板；根因和故障层未被证明。HVR 的技术与知识复用结论为 PARTIAL，Business Acceptance 为 DEFERRED。
2. PVT-08 Action 1208 的结果集 671 仅含 5 行异常字段片段且数量为 0、Action 无法打开。运行身份是 UID 2 Administrator，不能作为普通用户或 L4 证据；不重跑。
3. CC-04 关闭时 PVT-02/05/06/07/08 及 My CMR 的后续回归整体转产品验收。不得用早期 PVT 某一次用户 PASS 覆盖后续身份、知识版本、权限前提或输出异常。

上述三项为明确的未解决产品差距/遗留，不是获批架构偏差。后续是否继续回归或修复由产品发布验收另行安排。

## 6. 保留的业务与验收状态

| 证据组 | 文档化状态 | 冻结 SRS/TDD 中的解释 |
|---|---|---|
| PVT-01/02/04/05/06/07/08/09/10（2026-12-08 总表） | PVT 总表明确 PVT-05/06/07 业务 PASS；PVT-02 部分失败；PVT-08 当时技术/业务通过；其他多项只有技术交付或业务范围记录。 | 引用历史用户判定，不将技术交付和后来失败/身份偏差混成一条状态。 |
| CC-04 Security TV 与 L4 | TV01–TV08 及 Business API 授权路径分离有通过证据；AWS 双 Worker L4 独立撤权 PASS。 | Security PASS 可复用；不要求再次跑安全专项。 |
| CC-04 PVT/CMR 收敛 | PVT-02/05/06/07/08 与 My CMR 补充回归转产品级；Action 1208 的异常保留。 | Business Acceptance deferred。 |
| CPST HVR | Thread A 五轮及 Create Skill/编辑/发布/版本加载链通过；Thread B Manifest 正确加载，但模板交付失败。 | 技术交付、知识复用部分通过；不得宣称整个 HVR 完成通过。 |
| AUBM-01/02/03 | 分别接受 11/11、9/9、18/18 指定结果；最终 HVR 接受已知金额与限制。 | CC 均已关闭；原错误 generation、修正 generation、提醒记录及 Hosted CI `rate_missing` 保留。 |

详见 [PVT Overall Analysis v2](../../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md)、[CC-04 Final Acceptance](../../archive/implementation/IP-CC-04-Agent-Access-Control/Final-Acceptance-Report-2026-12-13.md)、[CPST Final Acceptance](../../implementation/CC-CPST-01/CC-CPST-01-Final-Acceptance-Report-2026-12-14.md) 与 [AUBM Final Acceptance](../../implementation/CC-AUBM-03/Final-Acceptance-Report.md)。

## 7. 未获批准的偏差清单

“未获批准”表示当前产品行为尚未获用户接受为符合需求，不代表已证明由源码缺陷造成。它们与已批准的设计变化、已接受的历史异常分开列示。

| 偏差或证据缺口 | 依据 | 处理状态 |
|---|---|---|
| Thread B CMR 未保留输入模板原布局 | HVR-CPST-01 明确检验原模板布局；Final Acceptance 记为技术交付失败。 | 未获批准为预期行为；根因未知；登记为 Office 文件交付遗留，产品级验收待定。 |
| Thread B 实际业务字段、二维码、桌面 Excel 打开结果 | 当时未独立核验/解码，浏览器预览停留 Loading。 | 证据不足；不得宣称通过或猜测失败原因。 |
| Action 1208 异常结果集及错误身份 | IP-CC-04 核查报告和 Final Acceptance 明确记录。 | 技术交付失败且身份偏差；未获批准为正常输出；保持原证据，不重跑。 |
| 全套历史测试非全绿 | CPST 初次完整运行 4 Fail/9 Error；AUBM 报告记 ATR-RUN-012 3 Fail/9 Error。 | 产品发布阶段分类审查；不能依据范围内定向通过把问题文档化为已解决。 |
| 管理员真实 OWL UI 路径 | AUBM 报告仅有管理员 ORM/ACL 和普通用户 UI。 | 未验证；已移交 v1.0 产品发布验收。 |

### 已批准并接受的异常（不是未批准偏差）

- AUBM Generation 2 错误费用和已送达的 80%/100% 提醒，均保留；用户接受该历史异常和修正 Generation 3 的最新已知小计。
- Hosted CI 费用无有效价格，当前为 `rate_missing`，不填零或估值；用户接受当前状态，价目维护及补算另转产品发布验收。
- PVT/CMR Deferred 与 CC 关闭是用户批准的范围决策，不等于这些业务任务的结果 PASS。

## 8. 冻结基线及其差异记录

冻结 SRS 把产品要求、用户决策权及其实现/验收状态写为单一产品视图；冻结 TDD 对照当前模型、API、授权、事务、执行链和部署证据；本 Gap Analysis 分类已批准变化、当前实现、未实现项、未经批准偏差及历史验收状态。三份冻结文档互相追溯，细节以代码和原始 CC/PVT/TV/HVR/验收报告为准。

SRS/TDD v1.0 已冻结，本 Gap Analysis 与其一同作为差异及证据索引。四份架构治理文件与 CC/PVT/TV/HVR 原文继续保留各自效力及历史状态；本报告不会使任何失败、未验证或 deferred 事项转为通过，也不修改四份架构治理原则。

## 9. 四份架构治理文件复核

| 文档 | 审查结论 |
|---|---|
| ERP Agent Architecture Design Philosophy v1.2 | 符合：LLM 在既有能力内自主处理不确定性，ERP 保持权限、事务、数据和正式业务操作边界。 |
| ERP Agent Construction and Validation Guide v1.1 | 符合：需求、实现、自动化、真实用户任务与业务判断分开追溯；只复用有效证据，不重测已通过安全专项。 |
| ERP Agent Negative Architecture Principles v1.3 | TDD 附逐项 NP-01–NP-33 核对，未提出新的引擎、管理平台、门禁或强制 Workspace 路径。 |
| ERP Agent Security Policy v1.4 | 符合：Object/API 独立授权，API 自身负责数据和业务范围；关闭 API Enabled 不影响普通 Odoo 业务路径。 |

## 10. 参考资料与证据索引

- 旧冻结基线：[SRS v1.0](../../SRS-BeeSmart-Agent-v1.0.md)、[TDD v1.0](../BeeSmart-Agent-TDD-v1.0.md)。
- Security：[Policy v1.4](../ERP-Agent-Security-Policy-v1.4.md)、[Access Control TDD v1.2](../TDD-Agent-Access-Control-v1.2.md)、[IP-CC-04 Security TV v1.1](../IP-CC-04-Agent-Access-Control-Final-Integration-and-Security-TV-v1.1.md)、[Final Acceptance](../../archive/implementation/IP-CC-04-Agent-Access-Control/Final-Acceptance-Report-2026-12-13.md)。
- Knowledge/CPST：[CPST SRS v0.3](../create-private-skill-from-thread/SRS-BeeSmart-Agent-v0.3.md)、[CPST TDD v0.2](../create-private-skill-from-thread/TDD-Create-Private-Skill-from-Thread-v0.2.md)、[CPST Final Acceptance](../../implementation/CC-CPST-01/CC-CPST-01-Final-Acceptance-Report-2026-12-14.md)。
- AUBM：[SRS](../analytics-usage-budget/SRS-AUBM-v0.1-Draft.md)、[TDD](../analytics-usage-budget/TDD-AUBM-v0.1-Draft.md)、[Final Acceptance](../../implementation/CC-AUBM-03/Final-Acceptance-Report.md)。
- Data Workspace：[TDD v0.2](../temporary-dataset-view-generator/11-TDD-Local-Data-Workspace-v0.2.md)、[CC-01/02 ATR](../temporary-dataset-view-generator/ATR-CC-01.md) and [ATR-CC-02](../temporary-dataset-view-generator/ATR-CC-02.md)。
- Office：[Attachment Preview CC](../CC-OFFICE-ATTACHMENT-PREVIEW-v0.1.md)、[CPST Thread B residual](../../implementation/CC-CPST-01/Office-File-Delivery-Residual-CC-CPST-01-Thread-B-2026-12-14.md)。
- PVT：[Overall Analysis v2](../../../prototype/evidence/PVT_20261208/BeeSmart-Agent-PVT-Overall-Analysis-Report-v2.md)、[IP-CC-04 historical executions](../../archive/implementation/IP-CC-04-Agent-Access-Control/)。
- 配置与实现核对：[AWS 8091 `limit_time_real` 实际解析记录](../../implementation/CC-CPST-01/HVR-CPST-01-Post-Restart-Continuation-Report-2026-12-13.md)、[本地 Docker 1800 秒运行配置核对](../../../prototype/evidence/TV_20261210/TV-PRIVATE-SKILL-01/supplemental/TV04/IHR-CC-Supplement-01.md)、[`agent_runtime.py`](../../../wd_agent/models/agent_runtime.py)、[`knowledge_catalog.py`](../../../wd_agent/models/knowledge_catalog.py)、[`result_set.py`](../../../wd_agent/models/result_set.py)。

## 11. 版本记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 Frozen | 2026-12-14 | 用户批准与 SRS/TDD v1.0 一同冻结。记录产品定位和八项/五项架构映射、用户决策权、Private Skill 生命周期，以及 Conversation/instructions、Incomplete Response、Workspace 快照、1800 秒配置适用性和模型边界；保留 NP 核对及全部历史验收状态。 |
| v1.0 Frozen；部署验证候选修订 | 2026-12-14 | 五项产品架构责任域与架构索引统一；记录原生 post-init 静态知识初始化、隔离新装/升级/备份恢复结果及精确本地依赖 Profile。Odoo CE 与生产兼容性仍待验证。 |
