# BeeSmart Agent — Agent Access Control Implementation Plan v1.0 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft — 待评审 |
| SRS | [SRS-Agent-Access-Control-v1.1（Frozen）](../SRS-Agent-Access-Control-v1.1.md) |
| TDD | [TDD-Agent-Access-Control-v1.0 Draft](TDD-Agent-Access-Control-v1.0.md) |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |
| 日期 | 2026-12-11 |

## 1. 目标与边界

按冻结 SRS 和 TDD 建设 Agent 全局模型 Read/Create/Write/Unlink 授权，并确保所有 Agent 正式业务访问同时受 Agent 全局权限与当前用户 Odoo 原生权限约束。

本计划只安排 SRS 已授权的 ADD、IMPROVE、REVIEW。保留现有 ORM、Odoo ACL/Record Rules、Runtime、Mapping/Skill、Local Data Workspace、Python Worker、Hosted CI、View Generator、Result Set、Message/Attachment 和原生 Conversation。不得重建或修改 Odoo 的用户组/ACL/Record Rules，不按用户或组配置 Agent 授权，不建设通用 ORM 写入、业务校验器、任务规划器、权限平台或数据血缘平台。

## 2. 源码基线及工作分类

| 分类 | 当前实现 | 计划 |
|---|---|---|
| KEEP | `/wd_agent/send` 以当前用户处理；ORM 查询继续用当前用户环境；Result Set owner/Run/TTL 隔离；Python Worker 不持业务 ORM；Message/附件权限；View/Action owner 资源隔离；原生 Odoo ACL、Record Rules 与 List/Form。 | 保持现状并加入相关回归，不重写。 |
| IMPROVE | `agent_runtime.py::_model_for_read` 目前只 `check_access('read')`；Runtime 入口和公开 View Generator 没有 Agent 统一授权；显式 relation path 覆盖不完整；导出/后续 List Action 没有统一检查；错误类别缺少权限服务语义。 | 在同一授权服务调用下最小集成，不改 Function 的业务语义。 |
| ADD | 每模型一行 Agent Access 配置，标准管理界面和统一私有检查方法。 | CC-01 完成。 |
| REVIEW | Odoo relational JOIN 上 comodel Record Rules；Agent Action 的 Web RPC 识别；compute/related field 行为；Snapshot 撤权语义。 | 先以定向测试验证，只有实现 SRS 所必需的最小修正进入对应 CC。快照语义需要用户确认。 |
| DEFER | 正式业务写 API、个人/用户组 Agent 权限、字段级授权平台、lineage 引擎、访问审批/预算平台、通用 ORM 写入。 | 不纳入本计划。 |

## 3. CC 划分

采用三个 CC：一个权限基础、一个源数据入口集成、一个结果交付/真实验收。每个中间 CC 通过自动化和必要组件集成测试；真实 UI 与 Security Policy TV 只在最终 CC 集中验证。CC 文档需在相应 CC 开始前单独按项目流程冻结，本 Implementation Plan 不授权开始实施。

### IP-CC-01 — Agent Access Foundation

**目标：** 建立唯一的全局模型授权基线及管理员维护路径。

**范围：** `wd.agent.access` 模型；7 个字段/唯一约束；默认拒绝；无用户/组维度；最小私有检查方法及结构化 Agent deny；Access 模型 ACL；标准 Configuration 菜单、List/Form；升级不自动授予权限；检查 Security Policy 的 protected models。

**依赖：** SRS v1.1 Frozen、TDD v1.0 冻结及相应 CC 冻结。

**交付物：** 模型/访问 CSV/XML、服务实现、升级说明、L1/L2 测试、IHR/ATR。

**L1 验收：** 每模型唯一包括停用记录；默认 false/缺失/停用都 deny；四操作独立；管理员允许维护；普通用户 UI/RPC 不能写；无泛化写入 Function；管理员身份不越过 Agent deny。

**L2 验收：** Odoo 模块升级后菜单、标准 List/Form、服务从当前用户调用；服务对 Agent 配置窄范围 sudo 读，源模型不 sudo；原生权限仍由当前用户执行。无完整用户业务任务验收。

### IP-CC-02 — Runtime Source Access Enforcement

**目标：** 将统一授权应用于所有可产生业务数据或模型结构输出的 Agent 入口。

**范围：** `discover_models`、`describe_model`、`search_records`、count/aggregate、projection、domain/order/groupby 关联路径、Local Result source extraction、`export_records`、三个 View Function 的业务模型入口及公开 RPC 服务路径；权限错误分类；撤权后新 source access 使用最新提交配置。检查 protected technical models/secrets。

**依赖：** IP-CC-01。

**交付物：** Runtime/ORM/View Generator 最小修改、Relation/Record Rule 测试、direct RPC 测试、性能观察记录、IHR/ATR。

**L1 验收：** AT-02～AT-07、AT-10～AT-13、AT-17 的组件层覆盖；分别构造 Agent allow/Odoo deny、Agent deny/Odoo allow、二者 deny；直接调用底层方法不能绕过 dispatch；不泄露 protected data。

**L2 验收：** 在 Odoo 测试数据库通过真实 ORM ACL/Record Rules、相关字段、聚合、Local projection/export、已有 Thread 新请求和跨 cursor/worker 检查；`sudo()` 仅限受控配置/技术资源路径；源业务数据由当前用户 ORM 查询。若关系查询未满足目标 Record Rules，按 TDD-DEC-02 暂停该查询路径实现并提交最小方案，不以“模型 ACL 通过”代替结果记录规则。

**不包含：** 真实 LLM 任务或最终用户业务验收。

### IP-CC-03 — Result Delivery, Revocation and Final Security TV

**目标：** 完成原生 List、Dataset、文件/附件交付和撤销语义集成，并按实际 UI 证明 SRS 安全行为。

**范围：** 直接模型 Action 后续读取；View 分页/搜索/排序/导出；Recordset/Dataset 引用；结果/附件 owner 与 Run 隔离；授权撤销对后续访问的影响；普通 Odoo 手工访问保持原生；最终 UI 和 Security Policy TV。

**依赖：** IP-CC-02；TDD-DEC-01 快照语义得到用户确认；TDD-DEC-03 的 Odoo UI/RPC 挂接方式通过 L2。

**交付物：** 最小交付路径修改（如测试证明确有缺口）、L1/L2 回归、真实 UI Trace、Security Policy TV 报告、IHR/ATR 与结论。

**L1/L2 验收：** AT-08、AT-14、AT-16 及 Action/附件/结果隔离路径；最新 Agent 权限用于每次 Agent 模型 View 查询；owner/run 规则继续有效；不影响普通 Odoo 手工访问；撤权不宣称回收已下载/已发送内容。

**最终 L3 Security Policy TV：** 新 Thread、真实 Odoo Agent UI/Runtime、测试业务数据及真实浏览器。管理员用户具有原生 Inbound Order 读取权限；状态一关闭 Inbound Order 及任务必需的明细模型 Agent Read，实际提交查询，底层必须拒绝；状态二重新授权，查询链路正常；状态三再次撤权，在已有 Thread 中发起新的业务访问并拒绝。每个状态都记录实际 Agent grant、当前用户权限、Function 调用及 Action/结果行为。用户业务结果由用户判断；不在 Runtime 加 Oracle/业务正确性验证。

**最终 L4：** 在正式目标部署拓扑确认后验证跨 worker commit-visible revocation 和实际服务配置。部署环境不可用时报告 PENDING，不降低 L4 标准，不将整体验收标 PASS。

## 4. SRS / CC 需求覆盖

| SRS 需求 | CC | 最终验证层 |
|---|---|---|
| FR-01/FR-02 | CC-01 | L1/L2 |
| FR-03/FR-04 | CC-01 foundation；CC-02 全入口集成 | L1/L2，代表性验证在 L3 |
| FR-05 | CC-02 视图创建入口；CC-03 每次读取、结果及附件交付 | L1/L2/L3 |
| FR-06 | CC-01 四 flag；CC-02 确认无通用写入旁路 | L1/L2；Business API 延后 |
| FR-07 | CC-02 最新提交、跨 worker；CC-03 旧 Thread 撤权 | L1/L2/L3/L4 |
| FR-08 | CC-01/02 结构化错误 | L1/L2 |
| FR-09 | CC-02 源提取；CC-03 结果/附件隔离与撤权语义 | L1/L2/L3 |
| FR-10 | CC-01 无默认 grant；CC-03 初始化与代表任务配置 | L1/L2/L3 |
| AT-01 | CC-01 | L1/L2 |
| AT-02 | CC-02 | L1/L2 |
| AT-03 | CC-02 | L1/L2 |
| AT-04 | CC-02；管理员场景在 CC-03 复验 | L1/L3 |
| AT-05 | CC-02 | L1/L2 |
| AT-06 | CC-02 | L1/L2 |
| AT-07 | CC-02 | L1/L2；关联 Record Rules 风险需验证 |
| AT-08 | CC-03 | L1/L2；取决于 DEC-01 |
| AT-09 | CC-03 | 必须 L3，且含三状态/已有 Thread |
| AT-10 | CC-02 | L1/L2 |
| AT-11 | CC-01/02 | L1/L2 |
| AT-12 | CC-01 | L1 |
| AT-13 | CC-01/02 | L1/L2 |
| AT-14 | CC-03 | L1/L2 |
| AT-15 | CC-03 | L3；用户确认业务结果 |
| AT-16 | CC-03 | L2/L3 |
| AT-17 | CC-02/03 | L2/L4 |

## 5. 项目验收原则

- 中间 CC 以自动化和组件集成验收为主；不让用户提前验收未成型功能，不执行完整真实任务。
- 最终 CC 只按正式 SRS 的产品任务及 Security Policy TV 验收，不增加新的 PVT 业务规则。
- 关键拒绝场景由测试直接调用服务、Function 或 Odoo RPC 断言，不能以模型拒绝代替。
- 技术执行成功不等于业务结果正确。报告分开记录技术权限、安全链路与用户业务结论。
- 对每个真实任务输出 Runtime Trace 和链路效率分析；包括必要/重复调用、Token/时间、延迟点及潜在更短链路，不将建议链路变成 Runtime 门禁。
- 历史证据只在本次实现未影响其组件时复用；新授权路径必须有新证据。开发测试/Oracle 不进入 Runtime。
- 若权限配置缺失，功能默认拒绝并由管理员显式初始化，不为通过测试写默认 allow。

## 6. 治理符合性复核

| 治理文档 | 计划符合性 | 证据/落实 |
|---|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合 | 复用当前用户 ORM、Odoo 权限和原生 View；不增 Planner、计算引擎或通用写入。 |
| ERP Agent 建设与验证指南 V1.1 | 符合 | 中间 CC 自动化/组件集成，最终 CC 真实 UI 与任务；不把开发验收变成 Runtime 门禁。 |
| ERP Agent 负向架构设计原则 V1.3 | 逐项结论见 TDD §11.2（NP-01～NP-33）；无例外 | 不建个人/组权限、业务验证器、lineage/审批平台、重复 ACL 或通用写入。 |
| ERP Agent Security Policy V1.3 | 符合其全局 Agent + 当前 Odoo 用户交集、默认拒绝、管理员不绕过、Business API 写入边界 | 受保护模型不得因授权 flag 开启而放行；Security Policy 文件目前仍标 Draft，正式 CC 冻结前应统一治理文件状态。 |

L1/L2/L3/L4 是开发/验收方法，不是 Runtime Gate。治理文档的状态问题作为文档待确认项，不自行改变产品范围。

## 7. 计划待决项 / 风险

1. **必须先确认 TDD-DEC-01：** 快照创建时授权、撤权后现有 Local Data Workspace 可继续处理/交付的语义是否被用户接受。否则 CC-03 的 AT-08 无法冻结。严格逐行撤权重验需要当前产品未保存的 lineage，且可能扩为新平台，不在本 Draft 默认实现。
2. **CC-02 风险：** Odoo relation JOIN/aggregate 对目标 Record Rules 的行为必须通过实际测试确定。没有测试证据前，不可声称 FR-04/AT-07 全部满足。
3. **CC-03 风险：** Native Action 的客户端上下文与 web read/export 入口需要真实 RPC trace 确认；保持 Agent View 逐次检查与普通 Odoo 手工访问不变的边界。
4. **授权默认拒绝：** 部署升级后必须显式由管理员建立 read grants；不得在迁移脚本中默认全开。最终 TV 前按任务所需模型准备权限基线。
5. **Security Policy 状态：** 用户指定 V1.3 为治理依据，但其元数据/归档索引还标 Draft，正式 CC 冻结前需对齐状态。

## 8. 当前建议状态

本两份文档仅为 Draft。用户确认 TDD-DEC-01 的快照撤权解释、关联 Record Rules 的验证策略及 Security Policy V1.3 文档状态后，再冻结 TDD/Implementation Plan 并分别起草 CC。当前不授权产品代码修改、模块升级或 PVT 执行。
