# BeeSmart Agent v1.0 Release Plan v0.1 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft，按用户批准的发布基线修订，待评审 |
| 日期 | 2026-12-14 |
| 正式产品名称 | BeeSmart Agent |
| 当前源码快照 | wd_agent 18.0.1.0.40 部署验证候选；本地候选基线 `e3b1d7e` 已归档供评审 |
| 最终正式版本 | 未确定；须在 Release Candidate 验收和用户批准后指定 |
| 关联材料 | [Readiness Gap Analysis](BeeSmart-Agent-v1.0-Release-Readiness-Gap-Analysis.md)、[Dependency Inventory](BeeSmart-Agent-v1.0-Dependency-Inventory.md)、[Architecture Documentation Index](../BeeSmart-Agent-Architecture-Documentation-Index.md)、[Acceptance Plan](BeeSmart-Agent-v1.0-Release-Acceptance-Plan-v0.1-Draft.md)、[Deployment Guide](../../product/BeeSmart-Agent-Deployment-Guide.md) |

## 1. 目标与范围

为 BeeSmart Agent v1.0 准备六类正式交付：产品源码、架构设计文档、部署手册、用户操作手册、开发扩展手册和产品验收报告。本计划指导交付，不代表产品已经通过发布验收。

本阶段不新增产品功能、架构组件、运行时门禁或管理平台，不修改四份核心架构治理文件。对发现的问题先确定证据和类别：文档缺陷、环境问题、可复现工程缺陷或模型执行失败；仅按已有工程治理流程处理有证据支持且属于批准范围的问题。

## 2. 已批准的发布基线

### 2.1 五项产品架构能力

产品架构能力描述 BeeSmart Agent 的稳定责任域：

1. Knowledge Management：知识目录、版本、选择、引用和运行时知识清单，包括 Private Skill 生产及复用。
2. Security Management：Agent Object/API 授权、Odoo 用户与组边界、知识共享边界及授权管理。
3. Data Access：在当前用户 Odoo ACL/Record Rules 与 Agent Object Read 授权交集内发现和读取业务数据；正式写操作通过明确注册的 Business API。
4. Intelligent Execution：管理 Agent 任务的上下文、Responses/Function 调用、执行路由、运行状态、异常与结果提交。
5. Business API：受信任 API 注册、固定执行绑定、授权状态、参数契约和扩展接口。

这些是产品架构责任域，不是新增运行时组件，也不代表一个责任域对应一个独立服务或 addon。

### 2.2 产品能力与技术执行能力

冻结 SRS 所列八项产品能力，是用户和运营功能视图：Agent Runtime、Knowledge Management（含 Create Private Skill from Thread）、Security Management、Data Access、Intelligent Execution、Business API、Analytics/Usage/Spend/Budgets、用户交互及 Office 文件处理。

五项产品架构能力组织上述责任；技术执行能力说明实际运行路径如何完成任务。技术执行机制包括 Odoo ORM、OpenAI Responses 与原生 Conversation、Function Calling、Local Data Workspace、Python Worker、Hosted Code Interpreter、Odoo Action/List/Attachment、ONLYOFFICE Connector。它们不是与五项产品架构能力并列的架构定义。阅读和交叉映射见 [Architecture Documentation Index](../BeeSmart-Agent-Architecture-Documentation-Index.md)。

### 2.3 Business API v1.0 范围

v1.0 交付现有可信注册、固定执行绑定、独立授权与 Enabled 状态、参数校验、事务/审计边界及扩展框架。不新增具体生产业务 API。wd_agent_api_test 是测试夹具，不随产品作为生产 API 发布。

### 2.4 名称、平台和版本边界

正式名称为 BeeSmart Agent；Prototype 仅可作为历史目录或历史报告中的原始名称，不再用作当前产品名。

优先支持目标为 Odoo 18 CE、Python 3.11、Ubuntu 24.04 LTS。当前证据来自特定本地 Docker 和 Ubuntu Worker 环境，具体可兼容的 Odoo build、PostgreSQL、CPU 架构、OS package 和服务组合仍以目标环境实测为准。默认在本地 Docker 环境开展验证；只有 Linux Worker 或目标平台兼容性问题需要时使用相应 Linux 环境。

Release Candidate 是为发布验收选定的源码候选，须记录精确 Git commit/tag、模块版本、依赖与 Profile。它不是最终正式版本。正式版本号/tag 只能在 Release Candidate 验收结束后由用户批准，不能从当前 manifest 版本推断。

## 3. 六项交付工作与完成标准

| 交付 | 工作 | 完成标准 |
|---|---|---|
| 产品源码 | 审核 wd_agent、addon 依赖、初始化、升级、配置和遗留问题；锁定候选源码。 | 安装依赖、候选 commit/tag、manifest 版本和已知限制清楚；无未经批准的功能扩张。 |
| 架构设计文档 | 复用冻结 SRS/TDD 和四份治理文件，建立架构阅读索引及五项能力/技术机制映射。 | 阅读入口说明权威层级、责任域、技术机制和实现证据，不复制一套平行架构。 |
| 部署手册 | 编制 BeeSmart-Agent-Deployment-Guide.md，建立依赖分类，区分已核实步骤与待验证步骤。 | 依赖类别、安装、配置、初始化、升级、备份/恢复、排障和部署后验证均有证据状态。 |
| 用户手册 | 按普通用户、知识管理者、系统管理员编制三份中文手册。 | 文字和截图来自选定 Release Candidate 的实际界面；步骤按角色权限核实。 |
| 开发扩展手册 | 依据真实 addon/测试实例说明 Mapping、Skill、Function、Business API、Provider 和测试扩展方式。 | 示例源文件可追溯；生产框架与测试夹具边界清楚；两条授权路径分别说明。 |
| 产品验收报告 | 执行经批准的 Release Acceptance Plan，复用适用历史证据并分类历史未结事项。 | PASS、FAIL、PARTIAL、NOT RUN、ACCEPTED WITH LIMITATIONS 有原始证据；Security、Technical Delivery、Knowledge Acceptance、Business Acceptance 分开。 |

## 4. 阶段计划

| 阶段 | 工作及退出条件 |
|---|---|
| 0. 发布候选范围 | 确认候选源码、module version、目标 Profile 和依赖冻结方式。产物是可追溯的 RC 基线，不声明正式发布。 |
| 1. 源码、依赖与部署文档 | 完成依赖清单、架构阅读索引、部署手册及新装/初始化/升级/备份恢复证据差距。将步骤标记为源码确认、环境已验证、命令核对、通用参考或待实测。 |
| 2. RC 部署程序验证 | 在已批准隔离的本地 Docker 数据库与 Filestore 完成全新安装、已有环境升级、初始化和备份恢复演练。避免在共享现有数据库上做破坏性操作。 |
| 3. 用户与管理员手册 | 在 RC 实际 UI 中按角色核对操作及截图，形成三份用户指南。 |
| 4. 开发扩展手册 | 以现有源码和测试 fixture 编写可复用范例，说明适用条件与权限契约。 |
| 5. 产品级验收 | 按 Acceptance Plan 验证部署、架构能力、Private Skill、AUBM、权限、历史发布差距和手册可执行性。按变更影响补验，不重复已通过且未变更的组件验收。 |
| 6. 报告和用户发布决定 | 完成最终验收报告，列出证据、限制及未验证项；提交用户决定是否进入正式发布。 |

### 当前第一阶段结果与待补证据

本轮已完成隔离部署验证：Odoo Enterprise 18 Docker Profile 上全新安装、Knowledge Catalog 初始化、`.39` 到 `.40` 模块升级，以及 PostgreSQL/Filestore 配对备份恢复通过；源码候选基线 `e3b1d7e` 已在本地分支提交供评审。静态知识首次安装改用原生 post_init_hook 并复用既有导入器。Odoo CE、ONLYOFFICE Docs 在线只读预览、生产依赖轮廓和用户/开发手册仍待验证。完整结果见 Deployment Verification Report。

## 5. 需要保留的历史产品发布事项

下列事项维持原始结果，进入 Release Acceptance Plan 的影响评估；本计划不重跑、不改写：

- CPST Thread B：原 Excel 模板布局交付失败；附件/Provider/Hosted CI 字节链路证据不完整，根因未知。
- PVT-08 Action 1208：技术交付失败；结果异常、Administrator 身份偏差和调用链路证据不足均保留。
- CC-04 最终报告：Security PASS、批准范围内 Technical Delivery PASS、Business Acceptance DEFERRED；未完成 PVT/CMR 转产品综合验收。
- CPST 与 AUBM 历史全套失败统计按原始运行分别记录，不以定向通过改写全套结果。
- Hosted CI 当前没有有效价格，保留 rate_missing；不把未知费用记为零。
- AUBM 管理员真实 UI、指定历史全量失败分类等产品发布事项仍待计划阶段处理。

具体报告及适用范围见 [Readiness Gap Analysis](BeeSmart-Agent-v1.0-Release-Readiness-Gap-Analysis.md) 和 [Acceptance Plan](BeeSmart-Agent-v1.0-Release-Acceptance-Plan-v0.1-Draft.md)。

## 6. 问题分类与处理规则

| 分类 | 识别依据 | 处理方式 |
|---|---|---|
| 文档缺陷 | 说明与当前源码、已批准契约或可复核步骤不符。 | 修订文档并保留来源/状态；不改产品行为。 |
| 环境问题 | 容器、OS、主机权限、缺失依赖、配置或服务状态导致无法执行。 | 记录环境和原始错误；不误报为产品代码失败。 |
| 可复现工程缺陷 | 在受支持且记录清楚的环境/身份下，可重复得到与契约不符的结果。 | 留复现步骤、日志及影响，再按现有流程处理。 |
| 模型执行失败 | Responses/工具/模型返回的失败、超时、不完整或错误业务输出。 | 记录单次调用链和实际 Usage；不自动归因代码，也不擅自重试、换模型或扩范围。 |

## 7. 评审状态

此修订落实了已批准的能力分类、Business API 范围、RC/正式版本区分、正式名称和平台优先级。它不是 RC 选定，也不是产品验收报告或发布决定。
