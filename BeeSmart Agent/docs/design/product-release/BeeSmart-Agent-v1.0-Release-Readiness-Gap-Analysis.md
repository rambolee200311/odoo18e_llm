# BeeSmart Agent v1.0 产品发布就绪度差距分析

| 属性 | 内容 |
|---|---|
| 状态 | Draft；已根据本地 Docker 部署验证更新，供用户评审 |
| 日期 | 2026-12-14 |
| 产品名称 | BeeSmart Agent |
| 审查范围 | wd_agent 源码、冻结 SRS/TDD、四份治理文件、部署与开发记录、已关闭 CC/PVT/TV/HVR 报告 |
| 当前源码快照 | manifest 18.0.1.0.40 部署验证候选；本地候选基线 commit `e3b1d7e` 已提交评审 |
| 关联计划 | [Release Plan](BeeSmart-Agent-v1.0-Release-Plan-v0.1-Draft.md)、[Acceptance Plan](BeeSmart-Agent-v1.0-Release-Acceptance-Plan-v0.1-Draft.md)、[Dependency Inventory](BeeSmart-Agent-v1.0-Dependency-Inventory.md)、[Deployment Guide](../../product/BeeSmart-Agent-Deployment-Guide.md) |

## 1. 结论摘要

BeeSmart Agent 已有主要 Odoo addon、冻结 SRS/TDD 和多项已关闭组件验收证据，但尚不能据此判定达到产品发布条件。部署验证候选 `.40` 已完成本地隔离新装、模块升级、静态知识初始化及 DB/Filestore 恢复演练；候选 commit 已提交评审；正式 RC tag/版本决定仍待用户确认。Odoo 18 CE 兼容验证、面向用户/管理员/开发者的操作指南及产品级最终验收报告仍未完成。生产兼容范围和若干历史业务问题仍需目标环境与产品级验收核实。

本轮把五项架构核心能力统一为产品责任域：Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API；ORM、Responses、Workspace、Worker、Hosted CI 和 Result Delivery 等保留为技术执行机制。冻结 SRS/TDD 与架构索引已按批准修订同步使用五项产品责任域；技术执行机制和四份架构治理文件中的原有原则分别保留。

已批准 v1.0 Business API 范围仅包括现有可信注册、固定绑定、授权/Enabled、参数校验、事务/审计及扩展框架，不新增生产业务 API。当前源码中的 wd_agent_api_test 是测试夹具。产品名称统一为 BeeSmart Agent；当前 module version 18.0.1.0.40 是部署验证候选；本地候选基线提交供评审，不是最终正式版本。

先前的 Readiness 分析回合未执行部署。本次独立验证回合已在隔离数据库/Filestore完成安装、升级、Catalog 初始化及恢复；没有操作现有业务数据库、调用真实模型或改动四份架构治理文件。

## 2. 权威资料和判断方法

- 冻结的 [SRS v1.0](../bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md)、[TDD v1.0](../bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md) 及 [SRS/TDD Gap Analysis](../bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-TDD-Gap-Analysis.md) 保存批准需求、技术契约和历史差异。
- 四份架构治理文件继续为独立约束：[Architecture Design Philosophy](../../archive/ERP-Agent-Architecture-Design-Philosophy-v1.2.md)、[Construction and Validation Guide](../../archive/ERP-Agent-Construction-and-Validation-Guide-v1.1.md)、[Negative Architecture Principles](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md)、[Security Policy](../ERP-Agent-Security-Policy-v1.4.md)。本轮不修改。
- [Architecture Documentation Index](../BeeSmart-Agent-Architecture-Documentation-Index.md)解释五项产品架构责任与冻结文件中的执行机制分类之间的映射。
- 对实现和结果的判断优先采用当前源码和对应最终执行报告。CC 关闭不会将失败、未验证或 deferred 改为 PASS。不同源码、身份、契约和数据的全套失败统计分别保留。

## 3. 六项交付物差距

| 交付 | 当前状态 | 主要差距 |
|---|---|---|
| 产品源码：可运行 | 部分具备 | Odoo Enterprise 18 本地 Docker 隔离新装、升级、Catalog 初始化与备份恢复报告已完成；候选 commit `e3b1d7e` 已供评审；尚无正式 RC tag、完整受支持兼容矩阵或 Odoo CE 运行报告。 |
| 架构设计：可理解 | SRS/TDD 与阅读索引已统一产品责任域 | 四份治理文件保持原样；SRS/TDD 和索引将旧技术术语作为执行机制，明确 Data Access 负责授权读取、Business API 承担正式业务写操作。 |
| 部署手册：可安装 | 已按本地隔离演练结果修订 Draft | Enterprise Docker Profile 新装、升级及附件恢复通过；CE、生产恢复环境、备份加密/权限及灾备指标未验证。 |
| 用户手册：可使用 | 缺失 | 需基于实际 RC UI 编写普通用户、知识管理员、系统管理员指南并走查操作和截图。 |
| 开发手册：可扩展 | 缺失 | 需要基于实际源码编写 Mapping、Skill、Function、Business API 注册和授权、Provider、测试的范例；不得将测试 Provider 当生产 API。 |
| 验收报告：可验证 | 计划草案存在，执行报告缺失 | 需选择 RC 后按计划验收；保留失败和未验证证据，独立判定 Security、Technical Delivery、Knowledge Acceptance、Business Acceptance。 |

## 4. 源码和依赖缺口

| 主题 | 源码/历史证据 | 发布差距或限制 |
|---|---|---|
| 主模块 | wd_agent manifest 版本 18.0.1.0.40；depends 为 base、web、onlyoffice_odoo；直接 Python 外部依赖 openai。Profile 完整 pip freeze 已按实际容器导出。 | 没有独立产品精简锁；Odoo CE/生产依赖矩阵仍待确认。 |
| ONLYOFFICE | 根 addons/onlyoffice_odoo manifest 版本 5.3.0，depends base/mail，外部依赖 pyjwt。 | Connector addon 是安装硬依赖；隔离 clean install 在未配置 Docs Server 时通过。Docs Server 仅服务于只读预览；在线预览兼容性待目标服务验证。 |
| Odoo/Python/PostgreSQL | 优先目标为 Odoo 18 CE/Python 3.11/Ubuntu 24.04 LTS。已观测本地 Docker Ubuntu 24.04.5 ARM64、Python 3.11.18；Ubuntu Linux Worker 报告为 24.04 x86_64、Python 3.11.18、PostgreSQL 16。 | 这些是具体证据，不代表所有组合受支持。当前本地 Docker 的 PostgreSQL Server 16.14 已实际核实；目标 CE 和生产服务组合仍需各自记录。 |
| Python 包 | openai 2.54.0 在本地 Docker Profile 验证；PyJWT 2.15.1 在本地 addon 环境清单；较多 requirements-custom 包供其他 addon 共用。 | 区分 wd_agent 直接依赖与全套开发镜像依赖；没有独立产品依赖锁文件。 |
| Linux Worker | Ubuntu 24.04 x86_64 的 rootless Podman 4.9.3 有 L2 Worker 探针证据。Docker Desktop 嵌套 Odoo 容器内 Podman 返回 cannot clone: Operation not permitted，且运行配置中 worker_image 未设置。 | Worker 是条件路径，不是所有 Agent 任务必需依赖。前者为 Linux Profile 证据，后者是 Docker 宿主环境限制；不能把探针通过描述为 Odoo Worker 完整集成通过。 |
| Hosted CI | 通过 Responses/Provider 侧工具执行，不需要 Odoo 本地服务；Hosting usage 存在 rate_missing 历史状态。 | 作为条件功能记 Provider 权限、数据路径及价格状态；缺价不计为零。 |
| 配置 | Settings 暴露 API Key 与模型字段，限定模型为 gpt-6-luna/gpt-6-sol，默认 gpt-6-luna。 | 模型范围按当前源码记录，不承诺任意 Provider/模型兼容。API Key 不进入文档明文。 |
| Odoo 超时 | Docker IP-CC03 profile 配置 limit_time_real=1800；其他 Agent 专用服务亦有相关核实记录。 | 只称适用已核实的 Agent Profile，不声称为所有 Odoo 默认值或单任务上限。 |

### 4.1 可复现工程/初始化差距

`.39` manifest 没有 post_init_hook 或知识目录 data seed。`.40` 候选新增 Odoo 原生首次安装 hook，复用既有 `_migrate_static_knowledge()` 导入器；隔离新装核实 11/11 个静态文档均有发布版本，目录导入幂等测试通过。

原 `.39` 代码的首次安装初始化差距已由 `.40` 候选 post-init hook 修复，隔离新装测试通过；它不属于模型执行失败。仍需在优先目标 Odoo CE Profile 确认兼容。

### 4.2 能力和机制边界差距

发布计划、冻结 SRS/TDD 和阅读索引现统一五项产品架构责任域；ORM、Conversation/Responses、Workspace、Python Worker、Hosted CI、Result Delivery 作为实现机制。四份治理文件未修改。Data Access 的读取范围及 ONLYOFFICE 只读预览边界同步写入 SRS/TDD。

## 5. 历史产品验收证据和开放事项

| 主题 | 历史状态 | 发布准备处理 |
|---|---|---|
| Object/API Security | CC-04 Security PASS；TV01–TV08、Business API 授权路径分离和 AWS 双 Worker 独立撤权有已批准证据。 | 复用；不重复组件 Security TV。候选差异或具体风险才触发最小补验。 |
| Create Private Skill | 生产、编辑、保存、发布和版本 Manifest 路径已验证。 | 复用对应技术证据；不能等同 Thread B 完整业务通过。 |
| CPST Thread B | 技能版本加载正确；Excel 输出未保持源模板布局；附件/Provider/Hosted CI 字节链路证据不足，根因未知。 | 保留失败/证据不足，分析发布影响；不推测根因。 |
| PVT-08 Action 1208 | 技术交付失败；结果集异常、Action 无法打开；UID 2 Administrator 身份偏差和调用链路证据不足。 | 不作为普通用户或 L4 证据；保留并按产品验收计划评估。 |
| CC-04 Deferred | Security PASS、批准范围内技术交付 PASS、业务验收 DEFERRED；未完成 PVT/CMR 移至产品综合验收。 | 不重写关闭状态。 |
| CPST 全套运行 | 4 Fail/9 Error 历史结果；后续定向 UI/行为证据不覆盖该全套运行。 | 单独保留并按实际测试日志和 RC 影响分类。 |
| AUBM | CC-01/02/03 分别接受 11/11、9/9、18/18 定向证据和真实 HVR；Hosted CI rate_missing 被接受；管理员 UI/价格交接事项仍开放。 | 复用有效证据，保留历史错价/提醒、修正快照和缺价；完成产品发布范围内遗留评估。 |
| AUBM ATR-RUN-012 | 历史 3 Fail/9 Error。 | 不与 CPST 或早期其他全量集相加，逐项分类。 |

## 6. 发布前事项分类

1. **发布基线**：候选 commit `e3b1d7e`、module version、依赖摘要与本地环境已记录；正式 RC tag 和最终正式版本待用户评审及后续验收。
2. **新装/初始化**：候选 `.40` 的隔离新装和初始化已通过；Odoo 18 CE 及其他目标安装 Profile 待验证。`.39` 到 `.40` 升级和 DB/Filestore 恢复已在本地 Docker Profile 演练。
3. **用户指南和开发手册**：在实际 RC UI 和源码上形成并走查。
4. **历史结果影响评估**：Thread B、Action 1208、CC-04 Deferred、不同全套失败记录、Hosted CI 补价与管理员 UI，各自必须有修复/针对性证据、用户接受限制、非发布范围依据或未解决的发布阻断结论。
5. **依赖兼容性**：精确版本仅来自目标环境；本地验证容器的 PostgreSQL Server/工具是 16.14；该值只代表本地 Profile，不形成跨环境支持承诺。
6. **源码名称**：manifest、运行时文案和 README 已整理正式产品名称；运行数据库当前显示值要通过未来 RC 升级/安装确认，本轮未改数据库。

## 7. 本轮范围与证据限制

部署验证回合在 `bs_v1_fresh_20261214`、`bs_v1_upgrade_20261214`、`bs_v1_restore_20261214` 等临时隔离库执行；未改现有业务数据库或原 Filestore。真实模型任务未运行。相关逐项证据见 Deployment Verification Report；只读预览、CE 和生产Profile仍待验证。
