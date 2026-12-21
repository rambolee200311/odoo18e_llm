# BeeSmart Agent 软件需求规格说明书（SRS）v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT-CONSOLIDATED |
| 版本 | v1.0 Frozen |
| 日期 | 2026-12-14 |
| 产品 | BeeSmart Agent / Odoo `wd_agent` |
| 状态 | 已冻结为 BeeSmart Agent v1.0 产品级需求基线 |
| 基线关系 | 本整合基线已获批准；2026-12-08 原 SRS 保留为历史基线，不覆盖 |
| 差异分析 | [BeeSmart Agent SRS/TDD Gap Analysis](BeeSmart-Agent-SRS-TDD-Gap-Analysis.md) |
| 技术设计 | [BeeSmart Agent TDD v1.0](BeeSmart-Agent-TDD-v1.0.md) |
| 当前实现 | CC-BSA-KEI-01 工作区候选 `wd_agent 18.0.1.0.41`，基于 Git HEAD `2f7d8af`，工作区尚未提交；详细证据与限制见本 SRS §9、CC-BSA-KEI-01 Final Acceptance Report 和 [Deployment Verification Report](../../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md) |

## 1. 目的与产品定义

BeeSmart Agent 是**嵌入 Odoo ERP 的企业级智能业务执行与扩展平台**。用户在 Thread 中描述任务，Agent 通过 Responses API 与 Function Calling 自主理解并选择已授权的 Odoo ORM/Recordset、Local Data Workspace、隔离 Python Worker、Hosted Code Interpreter 或可信固定 Business API；结果可交付为对话答复、原生 Odoo List/View Action 或 Odoo Message 附件。Odoo 继续负责权限、事务、正式业务数据和受控执行边界，用户保有最终业务判断权。

产品范围由八项产品能力构成。Create Private Skill from Thread 属于 Knowledge Management 生命周期，不单独作为第九项；用户交互及 Office 文件处理归为一项交付能力。产品架构以五项核心责任域组织：Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API。它们描述产品责任，不表示底层模块互斥或新增独立运行组件。

| 八项产品能力 | 产品职责 | 主要产品架构责任域 |
|---|---|---|
| Agent Runtime | Thread、Responses Conversation、Function 编排、状态和运行记录。 | Intelligent Execution；并组合 Knowledge Management、Security Management、Data Access 和 Business API。 |
| Knowledge Management（含 Create Private Skill from Thread） | Mapping/Skill 目录、选择、版本、引用、Manifest、从 Thread 生成并复用 Private Skill。 | Knowledge Management。 |
| Security Management | Object/API 授权路径、身份、公司和资源访问边界。 | Security Management；横贯直接数据读取、业务 API、Workspace、Worker 和交付。 |
| Data Access | 通过 Odoo ORM 按授权发现和读取业务数据，描述结构，并将结果以投影、Recordset、Workspace 引用或原生视图提供给任务。 | Data Access；读取同时受 Agent Object Read 与当前用户 Odoo ACL/Record Rules 限制。 |
| Intelligent Execution | 按任务组合查询、Workspace、隔离 Python 和 Provider 文件工具。 | Intelligent Execution；协调 Knowledge、Data Access 和受控执行路径。 |
| Business API | 通过可信注册、固定绑定、独立 API Enabled 和 API 自身授权契约扩展业务操作。 | Business API；不构成通用 ORM 执行器。 |
| Analytics、Usage 与 Budget | 记录实际用量和成本、汇总运营指标、执行已批准的预算提交规则。 | 横向产品能力；复用 Intelligent Execution 产生的 Usage 及 Security、Data Access 和 Odoo 原生视图。 |
| 用户交互及 Office 文件处理 | Odoo UI、附件上传/下载和文件交付；ONLYOFFICE 提供已集成的只读预览。 | 横跨 Intelligent Execution 与结果交付机制；ONLYOFFICE 预览不得编辑或回写附件。 |

Data Access 的产品职责是按授权发现和读取业务数据；正式业务数据写入必须通过明确开放的 Business API，不因此开放通用 ORM CRUD。Odoo ORM、Responses/Conversation、Function Calling、Local Data Workspace、Python Worker、Hosted Code Interpreter、Odoo Action/Attachment 和 ONLYOFFICE 是按需组合的技术执行机制，不是与五项产品架构责任域平级的分类。业务知识、模型输出和任务历史均不得授予额外 Odoo 权限。

本文件汇总已经批准的产品要求和现有证据。每条要求分别标识要求是否进入当前基线及其实现/验收状态。技术上存在能力不等于真实业务结果已被用户接受；CC 关闭不改变其报告中的失败、未验证或 deferred 事项。历史文件与验收记录保持不变。

## 2. 用户与角色

| 角色 | 产品能力与边界 |
|---|---|
| 普通 Odoo 内部用户 | 创建和管理自己有权访问的 Thread；提交对话、使用可见知识选择、查看自己的结果/附件和自己的 Usage、Spend、Budget。直接业务查询必须同时满足 Agent Object Access 与自身 Odoo 权限。 |
| Private Skill 所有者/共享用户 | 所有者是创建该 Private Skill 的内部用户，拥有编辑、保存、发布、恢复版本、共享和删除（受版本历史约束）的维护权；共享对象为其他内部用户，只能读取和使用可见的已发布内容，不能修改所有者的 Skill。共享不授予 Thread、模型或业务记录权限。 |
| 系统管理员 | 复用 `base.group_system` 管理 Knowledge Catalog 的全局项目、Agent Object/API 授权配置、价格、全体运营数据、预算和调整；管理动作仍按现有 Odoo ACL/Record Rules 执行。 |
| Business API 实现者 | 在可信已安装 Odoo addon 的源码中注册固定 API、参数 Schema、执行绑定、业务效果/事务边界和调用者/数据范围政策。不是可通过产品界面为模型提供任意方法、URL 或代码的用户角色。 |
| 模型/Worker | 模型只能使用当前 Runtime 暴露的工具和当前任务可用的上下文；Python Worker 只能处理本次显式授权的临时结果引用；它们都不取得 Odoo 账号或独立业务权限。 |

当前 ACL/Record Rules、`base.group_system` 与每模型 Agent Object grant 为授权来源。产品不引入用户级 Agent Object 授权模型、权限组复制或替代安全体系。

## 3. 产品范围

### 3.1 纳入产品基线

- Agent Thread/Message UI、Responses Conversation、流式状态、附件和任务结果交付。
- 使用当前 Odoo 用户环境进行模型发现、字段描述、ORM 读取、Recordset 投影与原生视图交付。
- 需要本地计算时使用 Local Data Workspace 与隔离 Python Worker；需要 Office/文件任务时可由模型使用已接入的 Hosted Code Interpreter。
- Business Mapping、Public/Private Skill、Knowledge Catalog、版本、选择模式、Manifest 与 Thread 顶部 Create Skill 流程。
- Agent Object Access 与 Business API Access 分离的授权管理与运行路径。
- Durable Usage Ledger、USD Local Spend estimate、Analytics、月度 Budget、预算调整与 Odoo 站内提醒。
- Odoo 附件的访问控制、下载和已验收的 ONLYOFFICE 只读预览；不包含 ONLYOFFICE 编辑、保存回写或 Office 文件转换服务的产品承诺。

### 3.2 明确不纳入

- 客户收费、发票、会计过账、应收应付、通用计费引擎和财务账单分摊。
- OpenAI Organization Usage/Costs 对账、Provider 实际成本导入和差额自动摊派。
- 自动价格爬取、核价 Cron、汇率转换；价格由管理员人工维护，币种仅 USD。
- 独立 BI/数据仓库、独立预算审批平台、自动日志清理/历史使用量回填。
- 通用 ORM CRUD、任意模型方法调用、任意 URL/HTTP/API/凭据执行、任意服务器 Python 或业务模型写入。
- 独立 Skill 生成/知识检索/知识验证/版本管理引擎；本产品复用 Responses Conversation 与现有 Knowledge Catalog。
- 业务正确性 Oracle、任务成功门禁或由系统代替用户判定报表、Skill 内容或 Office 业务结果正确。
- 更改 Mapping、Skill、Prompt、模型策略或四份架构治理原则，除非另有明确审批。

## 4. 业务与架构规则

| 编号 | 规则 |
|---|---|
| BR-01 | LLM 自主决定当前任务是否需要发现、查询、脚本加工、Business API 或文件工具；Runtime 不为未知任务硬编码固定流程。 |
| BR-02 | 直接业务对象访问 = 对应 Agent Object 授权 AND 当前用户 Odoo ACL、Record Rules、字段权限及公司上下文。Agent 管理员身份本身不绕过 Object grant。 |
| BR-03 | Business API 访问独立于 Agent Object CRUD。Agent 侧要求可信注册、API Enabled、参数及固定绑定有效；API 自身授权调用者、操作范围及返回范围，包括受控 sudo 的读取、写入与副作用。 |
| BR-04 | API 默认使用当前用户 ORM。只有 API 明确业务契约允许时才能受控 sudo；不得提供通用 sudo 开关、任意方法或通用 ORM 增删改。API Enabled 只门控 Agent API Function/专用入口，不改变普通 Odoo 用户已有路径。 |
| BR-05 | Mapping/Skill 是业务语义材料，不是授权。模型输出、Skill 引用、Manifest、页面业务上下文均不能扩大权限。 |
| BR-06 | 完整业务行集和完整记录 ID 列表原则上留在 Odoo。本地加工时模型收到必要的 Schema/引用/计数/错误；通过 Hosted CI 处理文件或明确任务数据时只传该任务需要的数据。不得将完整 ERP 数据集作为一般模型上下文。 |
| BR-07 | Local Data Workspace 是按任务需要使用的现有能力，不是强制数据中转层。简单查询可直接读取或生成原生 List View。 |
| BR-08 | Runtime、技术、权限、安全、Usage 和费用状态分别记录；业务结果最终由用户判断。诊断缺失、未知费用、rate_missing 不得伪装为成功/零值，也不得额外成为任务成功门禁。 |
| BR-09 | Usage 与业务任务成功状态相互独立。已经取得的 Usage 必须尽量在业务主事务回滚、任务中断或超时时保留；未知数据标注待核实。 |
| BR-10 | 文件上传、模型传递、Provider/Hosted CI 读取和 Odoo 附件交付是不同链路阶段；仅 UI 显示已上传不能作为 Hosted CI 一定处理了原始文件的证据。 |
| BR-11 | 用户最终决定业务目标、可接受的业务假设和交付结果；用户确认业务风险不能豁免安全、权限、技术完整性或已批准产品规则。 |

### 4.1 用户最终业务决策权

用户对业务意图、业务假设和业务结果保有最终决定权。用户可以澄清或确认业务语义、选择允许范围内的处理方案、接受已充分说明的不确定性，并判断结果是否满足实际业务需要。系统不得把模型任务完成、技术交付成功或自动化检查等同于业务接受。

| 用户可确认的业务事项 | 不能由用户确认绕过的约束 |
|---|---|
| 业务目标、字段含义、适用流程、输入数据解释、业务输出取舍，以及在权限范围内对不确定或不完整结果的接受。 | 当前用户身份、Odoo ACL/Record Rules/字段/公司权限、Agent Object grant、API Enabled、Business API 自身 caller/operation/return scope、私有附件和 Thread 访问权限。 |
| 用户可以要求继续或修正尚未完成的业务任务，或在有明确业务前提时接受其结果。 | 不得以业务确认授权越权读取/写入、绕过 API 契约、扩大受控 sudo 范围、调用任意模型方法或通用 ORM CRUD。 |
| 用户对已交付业务内容作最终正确性判断；系统应展示可核实的限制和错误。 | 不得用确认语句覆盖技术失败、未完成 Response、事务回滚、缺失证据、数据完整性约束或事实 Usage/费用状态。 |

对预算等已批准产品规则，用户选择只能通过该规则已提供的正常业务操作（例如管理员追加预算）生效；“接受风险”不构成运行时安全或权限例外。

## 5. 功能需求

状态标记：**已实现** = 源码存在；**已验证** = 有对应自动化/集成/真实 UI 证据；**部分/待验** = 能力或证据不完整；**未实施/排除** = 明确无此能力或获批排除。状态不等同用户接受全部业务结果。

### 5.1 Runtime、用户交互与执行记录

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-RT-01 | 用户可在 Odoo Agent UI 创建 Thread、发送多轮自然语言 Message，并查看模型文本、工具状态、错误和最终交付。 | 已实现；PVT、TV、CPST 有真实 UI 证据，具体业务接受按报告。 |
| FR-RT-02 | Runtime 以 Thread 的 Responses Conversation 延续同一会话；单个 Run 可有多个 Responses 与 Function Calls。用户可在后续轮次继续修改前述要求。 | 已实现；`agent_runtime.py`。Conversation 本身不永久保存附件字节和每轮所有知识块，Runtime 会从 Odoo Thread/Manifest 重建所需上下文。 |
| FR-RT-03 | Thread/Message 绑定当前 Odoo 用户与公司；仅有相应 Thread 权限的用户可读/写对话和附件。 | 已实现；Thread/Message ACL、Record Rules 和 Controller 检查。 |
| FR-RT-04 | 新 Thread 首次任务可自动生成标题；用户手动改名后自动生成不得覆盖。 | 已实现；Thread Naming CC 的技术证据通过。 |
| FR-RT-05 | 用户能够在 Thread 顶部点击专用 Create Skill 操作直接创建知识草稿。 | 已实现并真实 UI 验证；前端已修复持久化成功后误报未完成。 |
| FR-RT-06 | 每个 Run/Response/工具活动提供必要状态、错误、Token、耗时、使用模型、知识 Manifest 与任务终态的可追溯记录。记录失败本身不得阻断业务执行。 | 运行日志与 Usage Ledger 已实现；CPST/AUBM 真实调用报告存在字段缺失及历史保留边界，见 Gap Analysis。 |

### 5.2 Knowledge Management

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-KM-01 | 管理 Business Mapping 与 Public/Private Skill 的稳定 code、范围、别名、模型提示、owner/share、启停、Mapping/Skill 关联。Private Skill 由当前内部用户拥有；系统管理员可管理全局目录；共享用户只读/使用。 | Catalog 已实现；CC-01/02 与 CPST 证据。 |
| FR-KM-02 | Knowledge Document 支持 Draft、发布、历史版本、比较和显式恢复；已发布版本正文及发布时的 Mapping/Public Skill 关联快照保持不可变。恢复历史版本会重新激活该版本，不改写其正文。 | 已实现于 Knowledge Catalog；真实保存、Publish、version resolver 有 CPST HVR/UI 证据。 |
| FR-KM-03 | Composer 支持 Auto、Manual、Auto+Manual、All 知识选择；Runtime 解析当前用户可读、启用及已发布的目标版本，并加载适用关联 Mapping/Public Skill。 | 已实现；实际功能和已解析的 Manifest 有 Runtime Knowledge 测试及 Thread B Manifest 证据。自动匹配规则是当前实现，不承诺理解所有同义表达。 |
| FR-KM-04 | Message 保存实际知识选择及可追溯 Manifest，包含 Document/Version、哈希、来源、警告及实际运行关联。 | 已实现；`knowledge_manifest_json` 和 runtime logging；写入失败按当前 best-effort 逻辑记录。 |
| FR-KM-05 | Skill 正文不得给用户、模型或代码以新的业务权限。知识缺失/不可读时应记录 warning，不伪称已加载。 | 已实现为授权边界；详见 Security TV/Knowledge tests。 |
| FR-KM-06 | Create Skill 请求依据 Thread 多轮任务与工具交互、历史已用 Manifest/版本、必要用户上传文件以及当前可读的 Public Skill/Mapping 候选，调用 LLM 生成完整 Draft 字段。 | 已实现；真实 Thread A 生成与 Manifest/附件上下文证据。历史每一轮 Provider 输入细节不全，不能声称每次原样重建了所有上下文。 |
| FR-KM-07 | 生成草稿至少包含 Name、Description、Markdown Content、Public Skill 引用建议和 Business Mapping 引用建议；由现有 Catalog Document/Draft 承载，不自动发布。 | 已实现并 UI 实际生成；用户可编辑所有内容/引用。 |
| FR-KM-08 | 用户可以用现有表单保存草稿、重开查看、发布；新 Message 按运行时可读性解析当时的当前已发布版本；Manifest 记录实际版本。既有 Message、Manifest 和历史记录不随后续发布/恢复而改写。 | Catalog 生命周期/Manifest 已实现；CPST Thread A 生命周期与 Thread B Version 2 Manifest 通过；Thread B 业务文件交付没有通过。 |
| FR-KM-09 | 本产品不构建额外知识引擎、知识验证器、Wizard、审批流程或任务成功判定。 | 已遵循；无这些组件。 |
| FR-KM-10 | Private Skill 可关联公开 Business Mapping，并可引用 Public Skill。Runtime 只解析当前用户可读、启用且已发布的引用；Private Skill 的 Public Skill 引用最多一层，不递归解析 Public Skill 间的引用。 | 当前 Catalog 版本关联快照和 Resolver 实现此规则；关联内容不扩大业务权限。 |
| FR-KM-11 | 私有 Skill 只能由所有者或系统管理员维护；仅可共享给其他内部用户。共享用户读取/使用权受当前目录规则约束；撤销共享后，该用户不能再读取、选择或在后续解析中加载该 Skill。 | 模型约束与 Record Rules 已实现；撤销共享不回收旧 Message/Manifest，不改写历史输出，也无法撤回先前已发送给 Provider 的请求上下文。 |
| FR-KM-12 | Skill、Mapping、引用和 Manifest 均不是数据授权；每次业务读取/写入仍须符合当前 Agent/Object/API 授权及 Odoo 用户权限。 | 已实现为安全边界；TV/L4 证据复用，不重做。 |
| FR-KM-13 | 系统管理员可在 Knowledge Catalog 导出单项或批量 Public Skill/Business Mapping 的当前已发布版本。Public Skill 导出自动闭包包含其当前已发布 Public Mapping；ZIP 含 Markdown 与 manifest，按稳定 code 标识，不包含数据库 Record ID。 | CC-BSA-KEI-01 A-01/A-02 通过。单项及批量 ZIP 已从源库 UI 下载并检查；批量包含两项选择及去重后的 Skill Mapping 依赖。源码、哈希与证据见关闭报告。 |
| FR-KM-14 | 管理员上传知识包并预览；按 code 匹配，不存在则创建 Draft，相同语义内容跳过，内容/业务元数据/引用变化则创建新 Draft；管理员显式确认发布。逐对象显示新增、更新、跳过、失败和发布结果。 | CC-BSA-KEI-01 A-03/A-04/A-05/A-06 通过。用户在独立目标库完成上传、预览、导入 Draft 和发布，目标发布记录及包来源信息已核实；版本恢复另由 UI 验证。 |
| FR-KM-15 | 导入导出不改变 Private Skill、所有者、共享关系、权限配置或业务数据。版本快照只存知识版本元数据和引用；恢复历史 Skill 版本不回退引用 Mapping 当前发布版本；无快照的旧版本不补造历史元数据。 | CC-BSA-KEI-01 A-07/A-08/A-09/A-10/A-11 通过：定向测试及双库 ORM 覆盖快照、权限不变、Mapping 指针独立和旧版本兼容；历史 Skill Restore UI 验证完成；普通用户看不到知识包专用操作。标准 Odoo 导入/导出菜单仍可见，按报告注明范围。 |

### 5.3 Security Management 与 Data Access

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-SEC-01 | 系统管理员可维护按模型全局 Object Read/Create/Write/Unlink 开关；缺少或关闭的授权默认拒绝。 | 已实现于 `wd.agent.access` 与 UI。 |
| FR-SEC-02 | 直接数据访问实际执行 Agent grant 和当前用户 Odoo ACL/Record Rules 交集，覆盖 ORM 查询、关联值、Action 后续访问、导出等 Agent 路径。 | 实现及 TV01–TV08 证据通过；不重复已有 Security TV。 |
| FR-SEC-03 | 已注册 API 的 Agent Enabled 状态独立控制 API Function/专用入口；不要求相关业务模型 Agent Object grant，也不修改普通 Odoo 业务调用。 | 已实现；真实 UI/Function/LLM 和 AWS 双 Worker L4 证据通过。 |
| FR-SEC-04 | Dispatcher 保留可信代码注册、固定实现绑定、参数 schema 校验与既有事务/审计；禁止任意模型方法与通用 ORM 写入。 | 框架已实现；访问路径分离测试及 TV 证据通过。 |
| FR-SEC-05 | 每个 Business API 自身负责 caller authorization、操作/记录范围、输出数据范围和业务规则；若使用 sudo，责任覆盖其读取、写入、输出和副作用。 | 作为批准的设计和验收要求；测试 API 的普通 ORM 与隔离受控 sudo 探针有证据。生产 API 具体契约按各实现审查，当前代码仓未发现生产业务 API 注册项。 |
| FR-SEC-06 | `permission_bindings`、Dispatcher 对 Object grant 的 API 循环和 Required Object Access Rights 字段不得保留。 | 已移除；源码/registry/UI 与 TV 路径证明。 |
| FR-DATA-01 | 直接 ORM 采用当前用户权限、公司上下文和字段访问；sample 查询可用有限页面，完整 local 查询稳定排序、完整分页。 | 已实现并有 CC-02/PVT/TV 证据；sample 和 local 是两种不同结果语义。 |
| FR-DATA-02 | Runtime 可把授权查询结果物化到统一 Result Set/Typed Row；返回 result_ref、Schema、数量等必要摘要，不将完整业务记录/ID 集合返回模型。 | 已实现并有 CC-01/02 与 PVT 证据。 |
| FR-DATA-03 | Result Set、Row、生成的 Action/View 等资源具备 Owner/Run/公司关联、访问隔离、注册清理及有限生命周期；不建立临时结果外键依赖。 | 已实现；当前 Header 30 天 TTL 和 32 逻辑列是实现参数/边界，后续改变须依真实任务证据评估。 |
| FR-DATA-04 | 模型可选择多种返回引用：直接业务模型 View、当前 Run 的 Odoo Recordset、持久 Local Dataset。不同引用类型须由清楚的 Function Schema 表达，不能互换误用。 | 已实现为拆分的 `create_model_view` / `create_recordset_view` / `create_dataset_view` 等接口；PVT-02/06、相关回归有证据。 |
| FR-DATA-05 | Agent 只能写入其自身正常交互记录、受控临时结果及受允许 API；没有通用正式业务 ORM Create/Write/Unlink。 | 已实现安全边界；Workspace Worker 只写 Agent Result Set。正式写入必须经明确 Business API。 |
| FR-DATA-06 | Dataset 查询支持有界 `limit`/`offset`；记录来源 `order`、`limit`、`offset`，有界结果仅代表该有序查询窗口。 | 已实现；`search_records` 保留查询窗口 provenance。 |
| FR-DATA-07 | Dataset 可用受控字符串拼接/格式化计算生成 URL 字符串并通过 Odoo URL widget 展示；这不执行 Action 或授予业务记录权限。 | 已实现；使用 `url` 逻辑列和受限 `concat`/`format`，仅允许安全协议/站内相对路径。 |
| FR-DATA-08 | `describe_model` 从独立公共 Mapping `mapping.navigation_actions` 返回已配置且有效的业务 Action；支持任意通过现有授权与 Action 校验的模型。新增 Action 只更新并发布 Mapping，不需改代码或关联 Skill。用户要求逐条业务记录 URL 时，即使 Mapping/Skill 已说明模型和字段，Agent 仍须逐目标模型调用 `describe_model` 获取 Action。 | 已实现；唯一中央 Mapping 不依赖 Skill/Manifest，继续校验目标模型读取权、XML ID、Window Action、模型匹配、active、Form 和用户 groups。URL 是普通数据，不是授权。 |

### 5.4 Intelligent Execution 与 Business API

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-EX-01 | Runtime 向模型提供模型发现、字段描述、ORM 查询、视图、导出/文件处理及可用已注册 API 等实际工具；模型按任务自主选择而不是由产品固定每项任务的调用链。 | 已实现；工具以 `agent_runtime.py` 为准。 |
| FR-EX-02 | 需要复杂数据加工时，模型可生成 Python 脚本，Worker 只经受限 IPC 分页读取明确提供的 Local Data Workspace 数据并创建新结果集。 | 已实现；macOS 本机隔离与 Linux rootless Podman 配置各有环境适用性；Linux 路径曾有真实 PVT 证据。 |
| FR-EX-03 | Worker 不持有 ORM Environment、数据库连接、ERP 凭据或直接业务模型访问；技术超时/隔离失败以准确错误返回。 | 已实现为代码契约；运行环境可用性需结合部署验收。 |
| FR-EX-04 | 不建设通用任务规划器、Python 替代数据 DSL、业务 Oracle 或固定执行工作流。 | 已满足范围约束；旧复杂 `transform_result` 计划取消，保留有限兼容功能。 |
| FR-EX-05 | Runtime 在可信上下文提供当前 Odoo Base URL，并通过 `describe_model` 提供独立公共 Action Mapping 中匹配的既有业务 Action，供 Agent 生成完整记录 URL。 | 已实现；Action 探查按目标模型执行，普通链接不执行 Action、不绕过记录权限。 |
| FR-API-01 | 可信 Odoo addon 源码声明 API Code、说明、类型、固定 executor/model method/handler、参数 schema、Effects、事务边界及需要的外部范围检查。 | Registry 结构已实现。当前仓库只查到隔离测试 provider 注册，没有生产业务 API 注册定义。 |
| FR-API-02 | 运行前逐次确认已安装 provider 的可信注册和 `wd.agent.api.access.enabled`；拒绝未注册/Disabled/参数不符；不把 DB 配置当作方法绑定来源。 | 已实现于 `business_api_registry.py`、`business_api_access.py`；TV/L4 通过。 |
| FR-API-03 | Model Method/ORM Service 使用当前 Odoo Cursor Savepoint；异常按 Function 错误返回。外部副作用不可声称能被本地数据库回滚。 | 已实现并有 Security CC 既有测试/验收证据。 |
| FR-API-04 | API-specific Enabled 不扩展普通 Odoo 用户通过既有 UI、共享业务方法、RPC 或自动化的可用性。 | 已由 Security Policy 与真实 L4 证据确认。 |

### 5.5 Office 文件处理与用户交互

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-OFF-01 | 用户附件以当前 Odoo Message/Attachment 权限保存并在任务需要时传入 Responses/Hosted CI。 | 上传、私有附件保存及输入文件上传到 Provider 的实现存在；Thread B 有 Provider `file_ids` 字段/CI 文件活动日志，但缺少完整端到端字节证明。 |
| FR-OFF-02 | 模型可在 Hosted Code Interpreter 处理用户任务所需的文件和数据；该执行不等于本地 ERP 查询或本地 Worker。 | Hosted CI 工具已接入，依当前 Thread 附件启用；多轮 CMR/CI 有历史证据。 |
| FR-OFF-03 | Provider 返回的输出文件必须读取内容并保存为 Odoo Message 私有附件，给用户提供下载及已支持格式的只读预览。 | 输出下载/附件保存链、ONLYOFFICE 只读预览、下载入口已实现并独立通过附件预览 CC；不同任务输出的内容质量不因此保证。 |
| FR-OFF-04 | 当任务要求基于原 Excel 模板时，验收需核对最终文件对原布局的保持与可打开性；没有证据时不能宣称通过。 | CPST Thread B 实际失败模板保留，Excel 应用打开和 QR 内容未确认；该要求未通过，登记为 Office 文件交付遗留。 |
| FR-OFF-05 | 业务内容、模板语义、订单字段/数据正确性由用户判定；产品不内建 CMR 或其他单项业务文件生成器/验证器。 | 已批准的边界；CPST HVR 含用户针对 CMR 的任务级业务规则，但不是通用 Runtime 门禁。 |
| FR-OFF-06 | Odoo 私有附件预览和下载继续受附件 owner/share/Odoo 权限控制；ONLYOFFICE 只读预览不得回写源附件。 | Office Attachment Preview CC 对用户 UI、私有附件 owner 200/non-owner 403 和只读配置验收通过。 |

### 5.6 Analytics、Usage、Spend 与 Budgets

| ID | 要求 | 当前状态/证据 |
|---|---|---|
| FR-AUBM-01 | 每个任务建立 Usage Run，每次 Responses 请求分别留 Response 状态、真实模型、Usage、Token 分类、工具/耗时及 Manifest 摘要。 | `usage_ledger.py` 已实现；CC-AUBM-01 11/11 定向 L1/L2 接受。 |
| FR-AUBM-02 | Usage 和任务状态分离；已收集事实独立于业务请求事务；未知计数保留 unknown/pending。 | 已实现并由 CC-AUBM-01 测试覆盖；旧 Usage 不回填。 |
| FR-AUBM-03 | 逐 Response 根据实际模型、计价条件与 Europe/Amsterdam 生效日，按 USD 历史价格估算；价格含来源、核价时间、人；每周及模型变化时人工核价，Provider 调价新增 revision。 | 已实现价格模型；CC-AUBM-02 9/9 接受。管理员手工维护；无自动爬价。 |
| FR-AUBM-04 | Cached Input 与 Cache Write 均属于 Input 分类，不能重复计费。精确逐 Response 费用保留精度；缺价为 `rate_missing`，保留 Usage，可补算，不阻断任务。 | 已实现并在 AUBM-03/ATR-RUN-015 18/18 与 HVR 修正；错误的历史 generation 2 和修正 generation 3 均保留。 |
| FR-AUBM-05 | Hosted CI 按已观察的唯一 container/session 引用收费，不能按 call 猜 session；没有有效费率时不虚构费用。 | 已实现计费去重；HVR 实际记录为 `rate_missing`，用户接受该状态；有效价格和补价转产品发布验收。 |
| FR-AUBM-06 | Analytics 支持 Amsterdam 日期区间及用户、模型、Thread、Task、Skill/version、状态筛选和运营指标；使用 OWL 组合及原生 List/Form/Graph/Pivot。 | 已实现，普通用户真实 UI及原生入口通过；管理员全流程真实 UI 尚未验证。 |
| FR-AUBM-07 | 普通用户只查看本人运营记录；`base.group_system` 查看和维护全部用户数据、价目、预算及调整；运营记录长期保留。 | ACL/Record Rules、普通用户 UI、系统管理员 ORM 及自动化证据通过；管理员真实 OWL UI 移交产品发布验收。 |
| FR-AUBM-08 | 月预算采用 USD 与 Europe/Amsterdam 月界；80%/100%站内提醒每用户/月/阈值最多一次；历史补价不向已结束月份发实时提醒。 | 已实现；AUBM HVR 记录了旧错误消费触发的历史通知，保留且由用户接受，不能把原始通知改写为不存在。 |
| FR-AUBM-09 | 不设单任务 Token/费用/Responses/Function 次数上限。无预算用户不受限；配置预算时已知消费达到/超过额度暂停新任务，运行中任务继续，可负余额，未知费用不拒绝；追加后余额正数可恢复。 | 用户已批准 PD-AUBM-01 B；当前代码有 budget submission check，定向测试覆盖。 |
| FR-AUBM-10 | Analytics 与预算均采用权威精确十进制消费金额；同一 Response 只汇总最新快照一次，历史快照保留审计。 | 已实现 Decimal authoritative string + display Float projection；AUBM-03 定向/真实 UI 证据通过。 |
| FR-AUBM-11 | 不因任务失败、超时或 Worker 终止把已知 Usage 自动置零，也不因此保证未知部分已得到 Provider 最终用量。 | Ledger 设计已实现；每次实际异常仍需按可取得证据标记 pending/unavailable。 |

## 6. 用户主路径

1. 用户从 Odoo Agent 页面创建 Thread，可选择知识模式/可用 Skill，并提交自然语言任务和附件。
2. Controller 检查 Thread 当前用户访问、公司上下文和已批准的预算提交规则，保存 Message/附件并启动现有 Runtime。
3. Runtime 将本轮必要输入、可读知识与 Manifest 送入 Responses Conversation；用工具时，按真实授权路径执行 ORM、Workspace、Worker、Hosted CI 或 Business API；根据 Responses 终态创建答复、Action 链接或附件。
4. 用户查看 Thread 中结果、打开受权 Odoo View，或读取/下载/预览私有附件；最终业务正确性由用户判定。
5. 用户可在 Thread 顶部 Create Skill；模型从当前 Thread 已有任务上下文自主归纳完整知识草稿；用户在现有 Catalog Form 编辑、保存、发布；新 Thread 可选取该版本，Manifest 保存实际版本/引用来源。
6. 用户从 Analytics 查看本人 Usage/Spend/Budget；系统管理员通过现有管理权限查看全局运营数据并维护价格、预算和调整记录。

这些路径不是所有任务的强制固定执行顺序。若 Tool 未被模型选择，不能声称该路径已发生。

## 7. 非功能需求

| ID | 需求 |
|---|---|
| NFR-01 安全 | 执行 Odoo 原生 ACL/Record Rules、Agent Object grant、API 自身契约、私有附件权限、当前公司上下文与受保护配置边界；禁止通过 Function 或 Prompt 绕过。 |
| NFR-02 隐私 | 业务明细尽量留在 Odoo；Usage/日志记必要的引用和摘要，不把全量数据集另存为日志副本；密钥不得回传模型或日志。 |
| NFR-03 数据完整性 | API 调用使用既有 Savepoint 边界；Usage Ledger 与主业务请求独立持久化；价格 revision 与费用快照可追溯；预算调整、提醒有操作记录。 |
| NFR-04 可诊断性 | 记录模型、Responses、Function、知识 Manifest、Token/缓存、执行耗时、异常和任务状态；字段缺失明示未知；诊断失败不成为产品门禁。 |
| NFR-05 可用性 | SSE/前端应区分任务已接受、草稿/附件已提交、后续刷新/导航失败等状态，避免持久化成功被误报成创建失败。 |
| NFR-06 Worker 隔离 | 生成 Python 仅访问任务显式授权的本地数据引用；使用当前受支持的本地隔离或 Linux Worker 配置。无法建立隔离时报告技术错误，不退化为任意主机执行。 |
| NFR-07 金额精度 | USD 费用不以 Float 展示投影、货币显示精度或中间舍入作为汇总权威值；未知金额不得视为 0。 |
| NFR-08 运行限制 | 不新增单任务模型 Token、费用、Responses 或 Function 上限及业务成功门禁。既有 Odoo/Provider 请求超时及 Worker 隔离资源约束属于当前执行技术边界，不应扩展为未经批准的业务额度策略。 |
| NFR-09 原生复用 | 使用 Odoo ORM/权限/附件/List/Form/Graph/Pivot 与 ONLYOFFICE 既有只读预览；OWL 只组合 Analytics 工作台。 |
| NFR-10 兼容和历史 | 保留已有 SRS、CC、PVT/TV/HVR、旧费用快照/提醒和失败日志；批准的新基线不得改写历史事实。 |

## 8. 验收原则

### 8.1 证据层级

| 类型 | 需要证明 | 不可据此宣称 |
|---|---|---|
| L1 自动化 | 业务/安全规则、数据模型、参数校验、事务和授权分支。 | 真实 UI/Provider/用户业务接受。 |
| L2 集成/UI | Odoo ORM、OWL/RPC、附件和权限在运行实例上的连接。 | 真实模型必然选择某工具，或某业务结果正确。 |
| Security TV/L4 | 实际 Agent/ORM/API 入口、真实请求、跨 worker 撤权状态和普通 Odoo 路径。 | PVT/CMR 业务正确。已关闭的 Security TV/L4 复用其证据，不重做。 |
| HVR/真实任务 | 用户任务输入、模型/知识/Function 调用链、技术交付、Usage 与用户业务判断。 | HVR 的一次成功代表所有任务或全产品回归通过。 |

### 8.2 产品验收准则

- 每项历史真实模型任务保留各自原始运行状态、调用链和可观察交付；不因后续任务成功或设计文档更新而重写。
- 新功能验收分别记录 Security、Technical Delivery、Knowledge Acceptance（适用时）和 Business Acceptance。无用户判定时为 deferred/未接受。
- Thread B 模板未保留、PVT-08 Action 1208 异常和未完成的 PVT/CMR 回归作为产品发布验收的开放项；不得标记为通过。
- AUBM 当前关闭结论接受已记录的历史错误快照/提醒和 Hosted CI `rate_missing`；不追加独立 AUBM HVR。价格补算、管理员 UI、全量回归分类和历史 PVT/TV/HVR 事项按用户决定转入产品发布验收。
- 不以模型任务成功率、Token/费用阈值、特定 Function 调用序列或独立业务核验门禁替代用户验收。

## 9. 能力状态总览

| 状态 | 能力/事项 |
|---|---|
| 已实现并有已接受证据 | Agent Object Access、Business API 授权路径分离、跨 Worker L4、Knowledge Catalog 生命周期、Create Skill UI/生成/保存/发布/版本 Manifest 路径、Usage Ledger、Pricing 基础、OWL Analytics 与 Budget 基础。 |
| 已实现但本 CC 的 UI 验收未完成 | Knowledge Export & Import 的向导、ZIP/manifest、导入预览、草稿、发布和恢复后端路径；单 Mapping 导出向导 UI 已打开，完整下载/上传/预览/导入/发布 UI 往返待核验。 |
| 已实现但产品验收有范围限制 | 通用 Responses/Function/附件/Worker/Office 工具路径；Usage/Spend 历史精度修正；CPST Thread B 文件处理；Production Business API 业务目录。具体边界在 Gap Analysis/TDD 列明。 |
| 用户接受并保留的偏差 | AUBM 历史 generation 2 错误费用、已发送通知和修正 generation 3；Hosted CI 缺价 `rate_missing`。 |
| 待产品发布验收 | Thread B 原模板交付遗留及根因；PVT-08 Action 1208；CC-04 deferred PVT/CMR；AUBM Hosted CI 价格/补算、管理员真实 UI、全量测试失败分类、历史 PVT/TV/HVR 评审。 |
| 未实现/明确排除 | Provider 对账、客户收费、自动爬价、历史 Usage 回填、独立 BI/审批/知识引擎、通用 ORM CRUD/任意 API 调用、业务验证器。 |

## 10. 追溯与参考基线

功能需求映射当前数据模型和执行路径见 [TDD §3–§10](BeeSmart-Agent-TDD-v1.0.md)。历史决策和验收证据入口见 [Gap Analysis §3–§7](BeeSmart-Agent-SRS-TDD-Gap-Analysis.md)。2026-12-08 的 SRS v1.0 原件位于 `docs/SRS-BeeSmart-Agent-v1.0.md` 并保留为历史基线；Security Access Control、CPST、AUBM 详细契约与报告继续保留其原目录。

本 SRS 服从四份架构治理文件及其当前版本，不对其作修订。后续如需改变范围或技术路径，应依现有治理流程更新需求/差异记录；本文件不授权未批准的产品范围扩展。

## 11. 版本记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 Frozen；部署验证术语修订 | 2026-12-14 | 按发布验证指令统一五项产品架构责任域，明确 Data Access 读取职责、Business API 写入边界和 ONLYOFFICE 只读预览；其余已批准需求、NP 核对和历史状态保持。 |
| v1.0 Frozen；CC-BSA-KEI-01 实施状态补充 | 2026-12-14 | 增补 Public Knowledge 文件化发布要求及当时实现状态；L1/L2 通过，UI 验收继续进行。该记录保留当时状态。 |
| v1.0 Frozen；CC-BSA-KEI-01 关闭验收同步 | 2026-12-14 | A-01–A-11 全部通过并获用户批准关闭；同步单项/批量下载、用户完成目标导入发布、历史恢复和普通用户知识包操作不可见证据。历史 4 Fail/18 Error 保留至产品综合验收。 |
| v1.0 Frozen；CC-ACTION-MAPPING-01 实施同步 | 2026-12-21 | 增加独立公共 Action Mapping 和 URL 元数据调用要求；模型及 Action 由已发布知识配置，不绑定 Skill、不改变现有访问授权。 |
