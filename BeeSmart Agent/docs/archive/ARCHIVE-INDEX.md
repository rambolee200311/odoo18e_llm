# 归档文档索引

本目录保存已归档的历史文档及其版本副本。架构/需求设计基线继续保留在 `docs/design` 或原需求目录；已关闭 CC 的 IHR、ATR、执行报告及测试证据按项目归档目录集中保存，原始证据内容不改写。

## 文档体系定位

《ERP Agent 负向架构设计原则》是架构评审中优先级最高的对照文档。起草或修订 TDD、CC 时，必须逐项对照其原则，检查是否引入重复建设、职责错位、过度工程或已明确排除的架构方向，并在评审材料中记录检查结果及有依据的例外。

| 文档 | 定位 | 核心职责 |
|---|---|---|
| ERP Agent 架构设计思想 | 上位原则 | 确立架构方向、设计思想与职责边界。 |
| ERP Agent 建设与验证指南 | 实施方法 | 指导需求、设计、开发、验证及交付。 |
| ERP Agent 负向架构设计原则 | 核心评审门禁（最高优先级） | 起草或修订 TDD、CC 时必须逐项对照；识别重复建设、职责错位、过度工程及错误架构方向。 |
| ERP Agent Security Policy | 安全策略 | 明确数据访问、正式业务操作、用户授权及安全隔离边界。 |
| PVT / HVR / CC 报告 | 证据来源 | 记录实际执行结果、成功经验、失败原因及工程决策依据。 |

## BeeSmart Agent 四大核心架构文档

| 核心文档 | 当前版本 | 核心职责 |
|---|---|---|
| [Architecture Design Philosophy（ERP Agent 架构设计思想）](ERP-Agent-Architecture-Design-Philosophy-v1.2.md) | V1.2 | 架构思想，决定建设方向。 |
| [Construction and Validation Guide（ERP Agent 建设与验证指南）](ERP-Agent-Construction-and-Validation-Guide-v1.1.md) | V1.1 | 建设方法、实施过程与验收标准。 |
| [Negative Architecture Principles（ERP Agent 负向架构设计原则）](ERP-Agent-Negative-Architecture-Principles-v1.3.md) | V1.3 | 负向原则，防止错误建设与过度工程。 |
| [Security Policy（ERP Agent 安全策略）](ERP-Agent-Security-Policy-v1.3.md) | V1.3 Draft | 安全策略，明确不可逾越的操作边界。 |

## 架构方法论文档版本沿革

| 文档 | 旧版 | 更新版 | 版本关系与记录 |
|---|---|---|---|
| ERP Agent 建设与验证指南 | [V1.0](ERP-Agent-建设与验证指南-v1.0.md)，2026-12-08 | [V1.1](ERP-Agent-Construction-and-Validation-Guide-v1.1.md)，2026-12-09 | V1.1 的上位文档更新为《ERP Agent 架构设计思想 V1.2》。 |
| ERP Agent 架构设计思想 | [V1.1](ERP-Agent-架构设计思想-v1.1.md)，2026-12-08 | [V1.2](ERP-Agent-Architecture-Design-Philosophy-v1.2.md)，2026-12-09 | 保留 V1.1 历史副本；V1.2 与同日发布的指南、负向原则版本配套。 |
| ERP Agent 负向架构设计原则 | [V1.1](ERP-Agent-负向架构设计原则-v1.1.md)，2026-12-08；[V1.2](ERP-Agent-Negative-Architecture-Principles-v1.2.md)，2026-12-09 | [V1.3](ERP-Agent-Negative-Architecture-Principles-v1.3.md)，2026-12-09 | V1.3 保留 NP-01 至 NP-32 并新增 NP-33，补充原生平台能力与 API 使用原则；配套文档为架构设计思想 V1.2、建设与验证指南 V1.1。 |
| ERP Agent Security Policy | [V1.1](ERP-Agent-Security-Policy-v1.1.md)，2026-12-11 归档；[V1.2](ERP-Agent-Security-Policy-v1.2.md)，2026-12-11 归档 | [V1.3](ERP-Agent-Security-Policy-v1.3.md)，2026-12-11 Draft | V1.3 明确 Object Access 与 API Code Access 两类 Agent 全局授权，并与当前用户 Odoo ACL/Record Rules 取交集；关联冻结的 SRS-Agent-Access-Control-v1.2，补充实际目标 Record Rules、HTTP 外部对象范围、间接操作/`sudo()`/副作用审查及 Savepoint 失败回滚边界。 |

上述版本对应关系根据各文件内的版本、日期及配套文档元数据整理。较新版本作为该文档的后续版本，旧版保留用于历史追溯。


## Agent Security 授权路径分离（2026-12-12）

用户批准 Object Access 与 Business API Access 独立授权，并要求 API 自身负责 caller/operation/output scope（含契约化 sudo），Agent API Enabled 不影响普通 Odoo 业务路径。新版本基线如下；旧版本与验收证据保留原样：

- [授权路径分离变更决策记录](../design/Agent-Security-Authorization-Path-Separation-Change-Proposal-v1.0-Draft.md)
- [ERP Agent Security Policy v1.4](../design/ERP-Agent-Security-Policy-v1.4.md)
- [SRS Agent Access Control v1.3](../SRS-Agent-Access-Control-v1.3.md)
- [TDD Agent Access Control v1.2](../design/TDD-Agent-Access-Control-v1.2.md)
- [Implementation Plan v1.2](../design/Implementation-Plan-Agent-Access-Control-v1.2.md)
- [IP-CC-04 Security TV v1.1](../design/IP-CC-04-Agent-Access-Control-Final-Integration-and-Security-TV-v1.1.md)

V1.0 Security TV 契约及 TV01–TV08 归档报告均保持历史事实；TV01–TV08 不重复验证。

## 其他归档文件

## CC-BSA-KEI-01 — Knowledge Export & Import（已关闭）

用户于 2026-12-14 批准关闭 CC-BSA-KEI-01。A-01–A-11 完成；Security、Technical Delivery、Knowledge Acceptance 在本 CC 范围内通过。单项/批量导出 ZIP 已下载检查；用户完成目标库上传、校验、导入与发布，持久化状态已核验；历史版本恢复及普通用户知识包操作不可见性通过 UI 检查。全量测试 4 Fail/18 Error 和其他历史记录不改写，移交 BeeSmart Agent v1.0 产品综合验收。

- [冻结 SRS 增补](../design/knowledge-export-import/SRS-Addendum-Knowledge-Export-Import-v0.1.md)、[TDD 增补](../design/knowledge-export-import/TDD-Addendum-Knowledge-Export-Import-v0.1.md)、[实施计划](../design/knowledge-export-import/Implementation-Plan-Knowledge-Export-Import-v0.1.md)及[CC 契约](../design/knowledge-export-import/CC-BSA-KEI-01-Knowledge-Export-Import-v0.1.md)
- [IHR](../implementation/CC-BSA-KEI-01/IHR-CC-BSA-KEI-01.md)、[ATR](../implementation/CC-BSA-KEI-01/ATR-CC-BSA-KEI-01.md)、[最终验收报告](../implementation/CC-BSA-KEI-01/Final-Acceptance-Report.md)
- [完整 UI 执行报告](../implementation/CC-BSA-KEI-01/evidence/UI-Execution-Report.md)、[双数据库 ORM 结果](../implementation/CC-BSA-KEI-01/evidence/Cross-Database-ORM-Results.md)及[原始日志、ZIP 与复现脚本索引](../implementation/CC-BSA-KEI-01/evidence/README.md)
- 产品文档同步更新：[BeeSmart Agent SRS](../design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-SRS-v1.0.md)、[TDD](../design/bee-smart-agent-v1.0-consolidation/BeeSmart-Agent-TDD-v1.0.md)、[Deployment Guide](../product/BeeSmart-Agent-Deployment-Guide.md)、[Knowledge Management Guide](../product/BeeSmart-Agent-Knowledge-Management-Guide.md)、[Release Acceptance Plan](../design/product-release/BeeSmart-Agent-v1.0-Release-Acceptance-Plan-v0.1-Draft.md)

## Analytics, Usage & Budget Management（AUBM）— CC-AUBM-01/02/03 关闭归档

用户于 2026-12-14 批准关闭 CC-AUBM-03 并接受记录的历史费用/提醒偏差及 Hosted CI `rate_missing`。AUBM 功能建设结束；以下材料保留设计基线、实施状态、原始失败和修复证据。Hosted CI 价格维护/历史补算、管理员 UI、ATR-RUN-012 全量回归 3 Fail / 9 Error 分类，以及历史 PVT/TV/HVR 产品级评审转入 BeeSmart Agent v1.0 产品发布验收。

- [AUBM 产品决策与批准记录](../implementation/CC-AUBM-03/Decision-Record.md)
- [CC-AUBM-03 IHR](../implementation/CC-AUBM-03/IHR-CC-AUBM-03.md)、[ATR](../implementation/CC-AUBM-03/ATR-CC-AUBM-03.md)、[HVR](../implementation/CC-AUBM-03/HVR-CC-AUBM-03.md)、[最终验收报告](../implementation/CC-AUBM-03/Final-Acceptance-Report.md)
- [真实模型任务及调用链路报告](../implementation/CC-AUBM-03/HVR-Real-Model-Task-01.md)
- [CC-AUBM-03 原始测试日志、HVR 持久化抽取及合成 Hosted CI 输入](../implementation/CC-AUBM-03/evidence/)
- [AUBM SRS](../design/analytics-usage-budget/SRS-AUBM-v0.1-Draft.md)、[TDD](../design/analytics-usage-budget/TDD-AUBM-v0.1-Draft.md)、[Implementation Plan](../design/analytics-usage-budget/Implementation-Plan-AUBM-v0.1-Draft.md)及[冻结 CC-AUBM-03](../design/analytics-usage-budget/CC-AUBM-03-Analytics-Budgets-Final-HVR-v0.1-Draft.md)

| 文件 | 说明 |
|---|---|
| [Odoo Docker 开发环境配置说明 V1.0](Odoo-Docker-开发环境配置说明-v1.0.md) | Docker Odoo 开发环境配置文档副本。 |
| [BeeSmart Agent SRS V0.1 Draft](SRS-BeeSmart-Agent-v0.1-Draft.md) | BeeSmart Agent 初始 SRS 草稿。 |
| [List / Pivot / Graph 历史最小技术验证方案](历史最小技术验证方案_List-Pivot-Graph_2026-12-04.md) | 2026-12-04 的历史验证方案。 |
| [ERP Agent Security Policy V1.1](ERP-Agent-Security-Policy-v1.1.md) | 安全策略历史版本归档副本；2026-12-11 归档，保持源文件内容不变。 |
| [ERP Agent Security Policy V1.2](ERP-Agent-Security-Policy-v1.2.md) | 安全策略 V1.2 归档副本；2026-12-11 归档，保持源文件内容不变。 |
| [ERP Agent Security Policy V1.3 Draft](ERP-Agent-Security-Policy-v1.3.md) | 安全策略 V1.3 修订草案；待评审冻结。 |

## IP-CC-01 Object Access Rights

用户已于 2026-12-11 验收并正式关闭 IP-CC-01；L1/L2 均为 PASS。以下文件及原始测试证据保留为不可覆盖的验收记录：

- [IHR — 实施历史](implementation/IP-CC-01-Object-Access-Rights/IP-CC-01-Object-Access-Rights-IHR.md)
- [ATR — 自动化与集成测试记录](implementation/IP-CC-01-Object-Access-Rights/IP-CC-01-Object-Access-Rights-ATR.md)
- [执行报告](implementation/IP-CC-01-Object-Access-Rights/IP-CC-01-Object-Access-Rights-Execution-Report.md)
- [原始测试及 UI 证据目录](implementation/IP-CC-01-Object-Access-Rights/evidence/)

## IP-CC-02 Business API Access Rights

用户已于 2026-12-11 验收并正式关闭 IP-CC-02；L1/L2 均为 PASS。最终 21 项定向回归通过；首次全量回归及中间失败日志均保留，不由后续通过记录覆盖。

- [Frozen 执行契约 v1.0](../design/IP-CC-02-Business-API-Access-Rights-v1.0.md)
- [IHR — 实施历史](implementation/IP-CC-02-Business-API-Access-Rights/IP-CC-02-IHR.md)
- [ATR — 自动化与集成测试记录](implementation/IP-CC-02-Business-API-Access-Rights/IP-CC-02-ATR.md)
- [执行报告](implementation/IP-CC-02-Business-API-Access-Rights/IP-CC-02-Execution-Report.md)
- [全部原始测试、UI 截图及集成证据](implementation/IP-CC-02-Business-API-Access-Rights/evidence/INDEX.md)
- 历史全量尝试：首次运行 108 项，3 failed、9 error；测试夹具的中间失败和最终 21/21 通过日志均保留。

## IP-CC-03 Security Integration — Agent Access Control

用户于 2026-12-11 正式验收并关闭 IP-CC-03 Security Integration v1.0。L1/L2 及补充导出验证通过；L4 跨 worker 验收仍为 PENDING，后续由 Agent Access Control IP-CC-04 处理。所有关闭材料及原始证据按原内容归档，不覆盖历史失败记录：

- [冻结执行契约 v1.0](../design/IP-CC-03-Security-Integration-v1.0.md)
- [IHR — 实施历史](implementation/IP-CC-03-Security-Integration/IHR.md)
- [ATR — 自动化与集成测试记录](implementation/IP-CC-03-Security-Integration/ATR.md)
- [执行报告](implementation/IP-CC-03-Security-Integration/Execution-Report.md)
- [补充验收报告](implementation/IP-CC-03-Security-Integration/Supplementary-Acceptance-Report.md)
- [用户验收关闭记录](implementation/IP-CC-03-Security-Integration/Acceptance-Closure.md)
- [访问路径追溯图](implementation/IP-CC-03-Security-Integration/Access-Path-Trace.md)
- [全部原始日志、截图及清理核查](implementation/IP-CC-03-Security-Integration/evidence/INDEX.md)
- 已保留最终 L1/L2 测试、CC-01/02 既有 21 项授权回归、原生 Export Record Rule 探针、初次探针失败、全量回归 4 failed/17 errors 等历史证据。

## IP-CC-04 TV-AGENT-ACCESS-CONTROL-01 — 阶段性关闭

用户于 2026-12-12 确认该 TV 阶段性验收通过并正式关闭。TV01–TV07 的真实 UI/Runtime 场景 PASS，TV08 复用的本地底层拒绝探针 PASS。此归档仅关闭 TV-AGENT-ACCESS-CONTROL-01；同一 IP-CC-04 中的 Business API、PVT、CMR、跨 worker L4 和历史失败分类继续进行，CC-04 保持 OPEN。

- [阶段性关闭记录](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Acceptance-Closure.md)
- [归档索引](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/INDEX.md)
- [TV01–TV07 真实 UI/Runtime 执行报告](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-AGENT-ACCESS-CONTROL-01/Security-TV-UI-acceptance-2026-12-12.md)

## IP-CC-04 TV-BUSINESS-API-ACCESS-01 — 授权路径分离验收归档

授权路径分离的自动化与真实 UI/Function/LLM 验收通过。以下是原始报告、历史 Dispatcher 探针和底层证据的归档副本；相同材料继续留在活动 CC-04 执行目录供总体验收引用。该归档关闭此 TV 验收项，不关闭 IP-CC-04。

- [授权路径分离实施及定向自动化测试报告](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/authorization-path-separation-report.md)
- [真实 UI / Function / GPT-6 Luna 验收报告](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/real-ui-function-llm-acceptance-2026-12-12.md)
- [历史 Dispatcher 授权探针（仅作历史证据）](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/dispatcher-report.md)
- [定向自动化测试原始日志](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/evidence/wd-agent-api-v1.0.34-targeted-tests.log)
- [真实 UI Function 调用脱敏 Trace](implementation/IP-CC-04-Agent-Access-Control/tasks/TV-BUSINESS-API-ACCESS-01/evidence/ui-function-run-2026-12-12.jsonl)

## IP-CC-04 Agent Access Control — 正式阶段关闭（2026-12-13）

用户于 2026-12-13 批准最终验收报告并正式关闭 CC-04。验收状态为 Security PASS、Technical Delivery PASS（批准范围内）、Business Acceptance DEFERRED。PVT/CMR 未完成回归、Action 1208 输出异常和历史测试失败完整保留，移交后续产品综合验收。

- [阶段关闭记录](implementation/IP-CC-04-Agent-Access-Control/Acceptance-Closure-2026-12-13.md)
- [最终验收报告](implementation/IP-CC-04-Agent-Access-Control/Final-Acceptance-Report-2026-12-13.md)
- [IHR](implementation/IP-CC-04-Agent-Access-Control/IHR.md)、[ATR](implementation/IP-CC-04-Agent-Access-Control/ATR.md)、[最终执行报告](implementation/IP-CC-04-Agent-Access-Control/Execution-Report.md)
- [AWS 8091 双 Worker L4 执行报告](implementation/IP-CC-04-Agent-Access-Control/tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/Execution-Report.md)及[脱敏 Runtime Trace](implementation/IP-CC-04-Agent-Access-Control/tasks/L4-AWS-8091-Cross-Worker-Revocation-2026-12-13/evidence/runtime-trace.jsonl)
- [历史回归失败分类](implementation/IP-CC-04-Agent-Access-Control/history-failure-classification.md)
- PVT 与 My CMR 的真实执行报告、Action 1208 核查报告及权限前置核查均保存在同一归档目录下，作为后续综合回归输入；它们的历史结果没有被改写。
- 已关闭的 TV01–TV08 与 Business API 授权路径分离报告仍分别见上文对应归档项。
