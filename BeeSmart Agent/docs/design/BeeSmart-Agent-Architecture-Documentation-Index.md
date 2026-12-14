# BeeSmart Agent 架构文档阅读索引

| 属性 | 内容 |
|---|---|
| 状态 | 部署验证候选 Draft |
| 日期 | 2026-12-14 |
| 产品 | BeeSmart Agent |
| 用途 | 统一五项产品架构能力、八项产品能力、实现机制和证据的阅读入口 |

## 1. 阅读顺序与权威关系

1. **架构治理原则**：先阅读四份治理文件。它们保持原版本和独立权威，本索引不修改或替代它们：[Architecture Design Philosophy](../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[Construction and Validation Guide](../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[Negative Architecture Principles](../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)、[Security Policy](ERP-Agent-Security-Policy-v1.4.md)。
2. **产品需求基线**：[BeeSmart Agent SRS v1.0](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md)。
3. **当前技术设计**：[BeeSmart Agent TDD v1.0](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md)。
4. **差异与证据**：[SRS/TDD Gap Analysis](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-TDD-Gap-Analysis.md)、各 CC 最终报告、IHR/ATR、PVT/TV/HVR 原始运行记录。
5. **产品架构责任域**：本索引与本次同步修订的冻结 SRS/TDD 使用同一组五项产品架构能力定义。旧版技术能力术语只保留为技术执行机制或历史文本，不再作为产品架构能力清单。发布计划和验收计划是未来工作的计划，不是实现证据或验收报告。

若摘要、实现状态和执行报告不一致，以批准的契约与对应源码/最终执行证据共同核实；不得以计划表取代实际执行记录。历史失败保留原文、运行身份、环境和源码版本。

## 2. 五项产品架构能力

以下五项是产品责任域。它们不是五个互斥模块、独立服务或新运行组件。

| 产品架构能力 | 产品责任 | 当前实现入口与主要源码 |
|---|---|---|
| **Knowledge Management** | 管理 Mapping、Public/Private Skill、所有者、共享、引用、版本、草稿/发布与运行时 Manifest；Thread 可生成 Private Skill。知识内容不创建 Odoo 数据权限。 | wd_agent/models/knowledge_catalog.py；wd_agent/models/agent_runtime.py；wd_agent/views/knowledge_catalog_views.xml；wd_agent/static/src/js/create_skill_ui_utils.js；wd_agent/mappings/、wd_agent/skills/。 |
| **Security Management** | 管理 Agent Object Access、Business API Access 与 API Enabled。直接数据访问与业务 API 使用两条独立授权路径；对象路径与当前 Odoo ACL/Record Rules 取交集，API 路径由具体 API 负责调用者授权、操作范围及结果范围。 | wd_agent/models/agent_access.py；wd_agent/models/business_api_access.py；wd_agent/models/business_api_registry.py；wd_agent/security/；wd_agent/views/object_access_views.xml；wd_agent/views/business_api_access_views.xml。 |
| **Data Access** | 通过当前 Odoo Environment 按 Agent Object Read 与当前用户 Odoo ACL/Record Rules 的交集发现和读取业务数据，并提供字段/结构描述、结果投影、Recordset/Workspace 引用或原生视图。正式业务新增、修改、删除和状态变更由 Business API 执行，不开放通用 ORM CRUD。 | wd_agent/models/view_generator.py；wd_agent/models/view_generator_utils.py；wd_agent/models/result_set.py；wd_agent/controllers/agent_action_security.py。 |
| **Intelligent Execution** | 组合 Thread/Message 上下文、原生 Conversation、顶层 instructions 知识注入、Responses/Function 路由、Incomplete Response 处理、事务、执行状态与结果交付。它是运行编排的产品责任，不代表增加新的执行引擎。 | wd_agent/models/agent_runtime.py；wd_agent/controllers/main.py；wd_agent/models/usage_ledger.py；wd_agent/models/runtime_logging.py。 |
| **Business API** | 提供受信注册表、固定执行绑定、参数 Schema、授权/Enabled 状态和开发扩展契约。API 自己校验调用者、操作和返回数据范围；API Enabled 控制 Agent 专用调用入口。 | wd_agent/models/business_api_registry.py；wd_agent/models/business_api_access.py；wd_agent/models/agent_runtime.py。v1.0 只发布现有框架，不含新生产业务 API。 |

### 2.1 八项产品能力与五项责任域的关系

冻结 SRS 的八项产品能力是用户/运营功能视图，不与五项架构能力做一对一拆分：

| 八项产品能力 | 主要产品架构能力 |
|---|---|
| Agent Runtime | Intelligent Execution；并依赖 Security Management、Data Access 和 Knowledge Management。 |
| Knowledge Management（含 Create Private Skill from Thread） | Knowledge Management；运行时读取仍受权限与数据边界约束。 |
| Security Management | Security Management；横贯 Data Access 与 Business API。 |
| Data Access | Data Access + Security Management。 |
| Intelligent Execution | Intelligent Execution + Knowledge Management + Data Access。 |
| Business API | Business API + Security Management + Intelligent Execution。 |
| Analytics、Usage、Spend 与 Budgets | 运营/管理产品能力；由 Intelligent Execution 产生 Usage，并复用 Odoo ORM、Security、Pricing、Budget 逻辑。 |
| 用户交互及 Office 文件处理 | 用户入口与结果交付能力；跨越 Intelligent Execution、Knowledge Management 和 Odoo Attachment/ONLYOFFICE。 |

用户交互和 Office 文件是产品交付能力，不是第六项架构责任域。Analytics/AUBM 是运营产品能力，不新增五项核心责任域之外的通用 BI 架构。

## 3. 技术执行机制：按需组合而非平级能力

| 技术机制 | 当前作用 | 边界/证据提示 |
|---|---|---|
| Odoo ORM、ACL、Record Rules | 获取业务记录并执行普通 Odoo 数据路径。 | 直接 Agent Object Access 与当前用户 Odoo 权限交集；不绕过 ACL/Record Rules。 |
| Responses API 与原生 Conversation | 发送消息、接收 Response/Function/工具事件并跨轮维护会话上下文；知识材料按顶层 instructions 注入。 | Provider 及模型能力以当前配置/代码白名单为限；不等于任意模型已支持。 |
| Function Calling / Dispatcher | 将已注册 Function 映射到固定内部处理器，做参数验证和授权路径分派。 | 不开放任意 ORM 或任意模型方法。 |
| Local Data Workspace | 保存获准来源的临时结果集，并按 Thread/Run/owner/schema/TTL 契约供工具使用。 | 合法快照具有授权生命周期；不是新的业务数据权限授予。 |
| Linux Python Worker | 在 rootless Podman 容器执行受限 Python 计算。 | 条件路径。需目标 Linux 主机能力、服务用户、Podman、subuid/subgid 和已预载镜像；不是所有 Agent 任务的前置依赖。 |
| Hosted Code Interpreter | Provider 侧托管计算和文件工具。 | 与 Linux Worker 分离。需 Provider 能力/权限；Hosted CI 费用缺价时保留 rate_missing。 |
| Odoo Action/List/Form/Graph/Pivot 与 OWL | 复用原生 Odoo 记录、列表和分析界面；OWL 组合 Analytics 工作台交互。 | 不建设独立 BI 引擎。 |
| Attachment 与 ONLYOFFICE Connector | 保存/访问 Odoo 私有附件，并通过 Connector 提供只读 Office 预览。 | 预览不编辑或回写源附件；Connector addon 为 wd_agent 的 manifest 硬依赖，ONLYOFFICE Docs 服务为可选集成端。 |

## 4. 发布基线、范围与历史差异

- BeeSmart Agent 是正式产品名称。Prototype 只存在于历史资料或旧目录。
- v1.0 Business API 交付现有可信注册、固定绑定、授权/Enabled、参数契约和扩展框架。wd_agent_api_test 是测试 addon，不是生产 API 清单。
- Release Candidate 是产品验收源码候选；最终正式版本须在验收后由用户决定。本地部署验证候选基线为 `e3b1d7e`（branch `codex/beesmart-v1rc-deployment`，manifest 18.0.1.0.40），提交供用户评审；它不是最终正式版本，也没有推送或打正式 RC tag。
- 优先目标为 Odoo 18 CE、Python 3.11、Ubuntu 24.04 LTS；每个精确 build/依赖版本/架构只在取得实证后声明。
- SRS、TDD 与本索引统一采用五项产品架构责任域；Odoo ORM、Local Data Workspace、Python Worker、Hosted Code Interpreter 与结果交付继续作为技术执行机制描述。四份架构治理文件不作修改。
- 必须保留 Thread B Excel 模板布局失败、PVT-08 Action 1208 异常及身份偏差、CC-04 Business Acceptance DEFERRED、CPST/AUBM 不同全量测试失败统计、Hosted CI rate_missing 和管理员 UI 未验证等事实。索引不能将这些事项转换为 PASS。

## 5. 主要追溯链接

- [SRS v1.0](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md)
- [TDD v1.0](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md)
- [SRS/TDD Gap Analysis](bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-TDD-Gap-Analysis.md)
- [Release Readiness Gap Analysis](product-release/BeeSmart-Agent-v1.0-Release-Readiness-Gap-Analysis.md)
- [Release Plan](product-release/BeeSmart-Agent-v1.0-Release-Plan-v0.1-Draft.md)
- [Release Acceptance Plan](product-release/BeeSmart-Agent-v1.0-Release-Acceptance-Plan-v0.1-Draft.md)
- [CC-04 Final Acceptance Report](../implementation/IP-CC-04-Agent-Access-Control/Final-Acceptance-Report-2026-12-13.md)
- [CPST Final Acceptance Report](../implementation/CC-CPST-01/CC-CPST-01-Final-Acceptance-Report-2026-12-14.md)
- [AUBM CC-03 Final Acceptance Report](../implementation/CC-AUBM-03/Final-Acceptance-Report.md)
- [Linux Worker L2 Report](../implementation/IP-CC-03-L2-Validation-Report.md)
- [Release Deployment Verification Report](../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md)
