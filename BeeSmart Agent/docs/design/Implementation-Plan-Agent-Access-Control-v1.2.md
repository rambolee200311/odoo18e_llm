# BeeSmart Agent — Agent Access Control Implementation Plan v1.2

| 属性 | 内容 |
|---|---|
| 状态 | Frozen — 授权路径分离后的 CC-04 实施计划 |
| SRS | [SRS-Agent-Access-Control-v1.3（Frozen）](../SRS-Agent-Access-Control-v1.3.md) |
| TDD | [TDD-Agent-Access-Control-v1.2（Frozen）](TDD-Agent-Access-Control-v1.2.md) |
| 替代 | Implementation-Plan-Agent-Access-Control-v1.0 Draft（已由本版替代） |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.4 |
| 日期 | 2026-12-12 |

## 1. 目标、架构和范围

按 SRS v1.3/TDD v1.2 维护两条独立 Agent 授权路径：

- 直接 Object 数据访问：Agent Object CRUD 与当前用户 Odoo ACL/Record Rules 交集。
- Business API：可信静态注册 + API Code Enabled + 固定执行绑定 + 参数 schema；不要求相应 Agent Object CRUD grant。
- API handler 自身负责调用者授权、操作/目标范围、返回数据范围及审计，包括受控 sudo 读取和写入。默认普通用户 ORM；契约允许时用受控 sudo。
- Agent API Enabled 只作用于 Agent Function/专用入口；普通 Odoo 原有业务方法及 UI/RPC 路径不受影响。

保留现有 API Access 模型、Registry/Dispatcher、schema、事务/savepoint 与审计；移除 API `permission_bindings`、Dispatcher Object/ACL binding loop 和 Required Object Access Rights UI 字段。不新增授权模型、通用 sudo 开关或 ORM 拦截器。历史 CC01–03 证据按原始契约归档；只为新设计运行必要的定向验证，不重复 TV01–TV08。

## 2. 范围分类

| 分类 | 本期处理 |
|---|---|
| KEEP | 复用 Odoo ACL/Record Rules、当前用户 ORM、Runtime、Function Calling、结构化错误/诊断日志、Local Data Workspace、Python Worker、Result owner/Run/TTL、View Generator、Odoo 原生 Action/List/Form、Attachment 权限。 |
| IMPROVE | 直接查询/结果路径继续执行 Object 与 Odoo 权限交集；Business API dispatch 逐次检查注册、API Enabled、固定 adapter 与 schema，不做 Object binding/统一 Odoo ACL preflight。API handler 负责自身业务授权。 |
| ADD | Object Access 数据模型/UI/service；API Access 数据模型/UI；受信任代码注册表；三类测试 API Adapter。 |
| REVIEW | Odoo ORM 关系 JOIN 的 Record Rules 覆盖；原生 Action 后续 Web RPC 可识别性；各实际 API 的 caller/scope/output 与 sudo 契约；computed/related Registry 行为。按已批准的 TDD 和 API 专属验收进行核实。 |
| DEFER | 生产业务 API、通用 ORM 写入、任意方法/URL、User/Group 级 Agent rights、审批/预算/任务管理、lineage、补偿执行平台、业务结果验证器。 |

方案 A 的 Local Data Workspace 撤权语义已由用户决定并写入 SRS；不是本期待实现的血缘需求。合法数据提取后沿用 owner/Run/TTL，本地处理不逐行重验源 Record Rules；撤权禁止新的源业务访问及后续 Agent Model View 读取，不能撤回既有快照、文件或模型上下文。

## 3. CC 划分与依赖

四个 CC 对应 Object 授权、API 授权、安全集成、最终验收。本 v1.2 更新后续验收基线并已获得实施授权，不人为增加阶段；中间 CC 复用已归档证据，最终 CC 按 v1.1 契约执行。

### IP-CC-01 — Object Access Rights

**目标：** 提供最小的每 Model 全局 Object CRUD 授权及管理员维护功能。

**范围：** `wd.agent.access`（`name`、唯一 `model_id`、四个默认 False 的 CRUD flags、`active`）；数据库唯一约束涵盖停用项；`base.group_system` 管理 ACL；Odoo Configuration 标准 List/Form；缺失/禁用/flag False 默认拒绝；无用户/组授权；私有 Object Access 检查方法最小实现。本 CC 不把新检查全面接入全部 Runtime 路径。

**历史依赖：** IP-CC-01 按当时冻结的 SRS v1.2/TDD v1.1 实施并关闭；本次不重开或重跑。

**交付：** 模型、访问控制 XML/CSV、标准视图/菜单、安装/升级说明、IHR/ATR、自动化测试证据。

**L1：** AT-01、AT-05、AT-06、AT-12 的模型基础测试；唯一约束含 inactive、默认拒绝、四权限互不隐含、普通用户直接 RPC 拒绝、管理员 Agent deny 可由服务判定。

**L2：** 测试数据库安装/升级和管理员 UI；无默认 allow；Odoo model ACL/Record Rule 未改。

**验收边界：** 不调用 LLM，不运行最终安全 TV；除必要服务测试外不要求用户验证半成品。

### IP-CC-02 — Business API Access Rights

**历史状态：** IP-CC-02 v1.0 按旧 SRS/TDD 执行且已关闭；历史契约和测试证据保持原样。v1.2 Implementation Plan 不追溯改写其关闭结论。

**当前设计要求：** API Access 记录是每个静态注册 API 的唯一 Agent Enabled 状态。Registry 不声明 `permission_bindings`，API Access 不依赖 Object Access 服务。Dispatcher 每次检查注册、Enabled、固定 adapter 与参数 schema，再通过现有 Savepoint 调用 handler。

**定向验证：** API Enabled 且对象 grant 缺失/关闭时 API 可以按 API 自身契约运行；API Disabled 时 Agent API 入口拒绝；普通 Odoo 业务路径不受 API Enabled 影响；普通 ORM 的实际 ACL/Record Rules 在实际 ORM 操作执行；受控 sudo 的读写和输出范围由 API 自身测试。Model Method、ORM Service、隔离 HTTP Stub 保持测试专用。

### IP-CC-03 — Security Integration

IP-CC-03 的已通过 L1/L2 直接 Object Access、ORM、结果交付和撤权证据继续有效。Business API 部分按新授权语义建立补充 trace：Function filter/dispatch 只依赖注册与 Enabled；不接入 Model/Operation Object bindings。真实 handler 的普通 ORM 权限由 Odoo 执行；sudo/业务范围/返回字段由 API 契约负责。复用已实施的 Savepoint、结构化错误与审计，不改动 Object Access 路径。

### IP-CC-04 — Final Integration and Security Policy TV

**范围：** 复用已经通过的 TV-AGENT-ACCESS-CONTROL-01 TV01–TV08 证据，不重跑。继续 TV-BUSINESS-API-ACCESS-01、五项既定 PVT、My CMR Private Skill、L4 跨 worker 的 Object/API 独立撤权以及历史失败分类。

**API UI/Runtime TV：** 用真实管理员 UI 管理 API Enabled。确认 Enabled API 在 Object grant 缺失/关闭时仍进入固定 handler；关闭 API 后 Agent API 调用被拒，而普通 Odoo 业务方法路径仍正常；验证普通 ORM ACL/Record Rules 和 API 自身受控 sudo 的 caller/scope/output 责任。单独记录 Function 集成、服务端授权和 LLM 自主调用。

**L4：** 同一旧 Thread 在不同 worker 上分别撤销 Object Access（影响直接查询，不改变 API Enabled）与 API Enabled（影响 Agent API，不改变 Object grant/普通业务路径）。验证已提交的新状态生效并恢复原配置。

**历史失败：** 保留旧失败事实，按历史回归表分类；只有经证据证明由本次安全修改引起且可复现的问题才修复。

## 4. SRS 需求与验证层次追溯

| 需求 | 主要 CC | L1/L2 | 最终 L3/L4 |
|---|---|---|---|
| FR-01 Object model | CC-01 | 唯一、CRUD 默认拒绝、管理 ACL | 初始化确认 |
| FR-02 API Code grants | CC-02 | 仅注册 Code、Enable/Disable、未知拒绝 | 真实管理 UI/API 测试调用 |
| FR-03 标准管理界面 | CC-01/02 | 权限和视图集成 | UI TV |
| FR-04 独立授权路径 | CC-01/03/04 | Object/Odoo 直接访问交集；API Enabled 与 handler 自身授权分离 | API TV / L4 |
| FR-05 业务数据访问 | CC-03 | Runtime、关联和 Record Rule 行为 | 真实 Agent 任务 |
| FR-06 结果交付 | CC-03 | Action、Result、附件、方案 A | 撤权后新访问行为 |
| FR-07 注册 API | CC-02/03/04 | 固定 Adapter/Schema/API Enabled；handler 自身负责 caller/scope/output | 测试 API UI 调用 |
| FR-08 撤权 | CC-03/04 | Object revoke 与 API revoke 独立作用 | AT-09 已通过；L4 API/Object |
| FR-09 错误/隔离 | CC-02/03 | 无副作用、错误类别及结果隔离 | trace/report |
| FR-10 默认拒绝 | CC-01/02 | 安装/升级无 allow | 管理员显式配置 |

| AT | CC | 最低验证 |
|---|---|---|
| AT-01 | CC-01 | L1/L2 |
| AT-02 | CC-02 | L1/L2/L3 UI |
| AT-03 | CC-03 | L1/L2 |
| AT-04 | CC-03 | L1/L2 |
| AT-05 | CC-01/03 | L1/L2/L3 |
| AT-06 | CC-01/03 | L1/L2 |
| AT-07 | CC-03 | L1/L2 |
| AT-08 | CC-03 | L1/L2 |
| AT-09 | CC-04 | L3 必测 |
| AT-10 | CC-03 | L1/L2 |
| AT-11 | CC-02/03 | L1/L2 |
| AT-12 | CC-01 | L1 |
| AT-13 | CC-03 | L1/L2 |
| AT-14 | CC-03 | L1/L2 |
| AT-15 | CC-04 | L3 |
| AT-16 | CC-03/04 | L2/L3 |
| AT-17 | CC-03/04 | L2/L4：Object 只撤直接访问；API Enabled 只撤 Agent API |
| AT-18 | CC-02 | L1/L2 |
| AT-19 | CC-02/04 | L1/L2/L3：无 Object grant 仍可按 API 契约执行 |
| AT-20 | CC-02/03 | L1/L2 |
| AT-21 | CC-02/03 | L1/L2 |
| AT-22 | CC-03 | L1/L2 |
| AT-23 | CC-02/03 | L1/L2 |
| AT-24 | CC-03 | L1/L2 |
| AT-25 | CC-02/03 | L1/L2（测试 HTTP Stub） |
| AT-26 | CC-03 | L1/L2 |

## 5. 治理文档符合性复核

| 文档 | 符合性 |
|---|---|
| ERP Agent 架构设计思想 V1.2 | 符合：LLM 选择任务/API，ERP 确定权限/执行；复用 ORM、Odoo ACL、原生 UI；不引入通用写入。 |
| ERP Agent 建设与验证指南 V1.1 | 符合：增量 CC；中间组件自动化与集成测试，完整真实任务集中最终验收；报告区分技术和业务结果。 |
| ERP Agent 负向架构设计原则 V1.3 | NP-01～NP-33 的逐项结论在 TDD §11.2；符合，无架构例外。 |
| ERP Agent Security Policy V1.4 | 已同步 SRS v1.3：直接 Object/Odoo 权限交集；Business API 独立于 Agent Object CRUD，由 API 自身负责调用者/操作/返回范围（含受控 sudo）；Agent Enabled 不影响普通 Odoo 路径。| |

负向原则不转成额外 Runtime 功能/门禁；Local Data Workspace 沿用方案 A；不建设血缘与逐行撤权重验。

## 6. 已确认边界

1. ORM 关系/Record Rules 与原生 Action 后续 RPC 沿用既有 TDD 实证，不扩建查询层；本 CC 只记录实际路径。
2. API 不要求 Odoo Object binding 或 HTTP 授权锚点；每个实际 API 自身契约负责调用者、操作、读写目标和返回范围。
3. 受控 sudo 必须是单个 API 的明确业务契约与固定代码行为，不提供通用开关；handler 对 sudo 读取、写入和输出承担完整责任。
4. Savepoint 验收只证明 Odoo 本地事务内修改可回滚；不宣称 HTTP 外部副作用可撤销或自动补偿。
5. 不开放通用 ORM CRUD 或任意方法/URL；测试 API 保持测试专用。

## 7. 本版交付状态

本计划 v1.2 于 2026-12-12 随 SRS v1.3、TDD v1.2 与 CC-04 TV v1.1 修订并冻结。授权路径分离已获用户批准并实施授权；本版不重开历史 CC01–03，不重跑 TV01–TV08。


V1.2（2026-12-12）：新增授权路径分离变更计划并获实施授权。历史 v1.1/CC01–03 契约和证据保持原样。CC-04 使用独立 API/Object 验收语义；TV01–TV08 不重复。
