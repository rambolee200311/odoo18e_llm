# BeeSmart Agent — Agent Access Control Implementation Plan v1.1

| 属性 | 内容 |
|---|---|
| 状态 | Frozen — 正式实施计划 |
| SRS | [SRS-Agent-Access-Control-v1.2（Frozen）](../SRS-Agent-Access-Control-v1.2.md) |
| TDD | [TDD-Agent-Access-Control-v1.1（Frozen）](TDD-Agent-Access-Control-v1.1.md) |
| 替代 | Implementation-Plan-Agent-Access-Control-v1.0 Draft（已由本版替代） |
| 上位依据 | ERP Agent 架构设计思想 V1.2；ERP Agent 建设与验证指南 V1.1；ERP Agent 负向架构设计原则 V1.3；ERP Agent Security Policy V1.3 |
| 日期 | 2026-12-11 |

## 1. 目标、架构和范围

按 SRS v1.2 建设两类 Agent 全局授权：

- **Object Access Rights**：每个 Odoo Model 一条记录，独立配置 CRUD 与启停。
- **Business API Access Rights**：每个受信任代码注册的 API Code 一条启用记录。

普通 Object 访问须同时满足对应 Model Agent 授权与当前用户 Odoo 原生权限。Business API 调用须同时满足 API Code Enabled、代码注册有效，以及其每个声明的 Model/Operation 同时被 Object Access 和当前用户 Odoo ACL/Record Rules 允许。所有 Agent 用户共用基线，不配置 User/Group Agent 权限。

本期只通过测试专用 API 验证 Model Method、ORM Service、HTTP 三类注册适配，不开发具体生产业务 API。管理员不能通过 UI/API Access 表单定义方法、HTTP URL、参数 Schema 或执行器。

## 2. 范围分类

| 分类 | 本期处理 |
|---|---|
| KEEP | 复用 Odoo ACL/Record Rules、当前用户 ORM、Runtime、Function Calling、结构化错误/诊断日志、Local Data Workspace、Python Worker、Result owner/Run/TTL、View Generator、Odoo 原生 Action/List/Form、Attachment 权限。 |
| IMPROVE | Runtime 模型查询、关系路径、导出、三个 View Function、已生成 Action 后续读取及 Function 错误路径加入 Object 检查；Business API dispatch 逐次加入 API Code + Object binding + Odoo 当前用户检查。 |
| ADD | Object Access 数据模型/UI/service；API Access 数据模型/UI；受信任代码注册表；三类测试 API Adapter。 |
| REVIEW | Odoo ORM 关系 JOIN 的 Record Rules 覆盖；原生 Action 后续 Web RPC 可识别性；HTTP API 的 Odoo 权限锚点；computed/related 的实际 Registry 行为。按 TDD DEC-02/03 L1/L2 实测后再定最小补充。 |
| DEFER | 生产业务 API、通用 ORM 写入、任意方法/URL、User/Group 级 Agent rights、审批/预算/任务管理、lineage、补偿执行平台、业务结果验证器。 |

方案 A 的 Local Data Workspace 撤权语义已由用户决定并写入 SRS；不是本期待实现的血缘需求。合法数据提取后沿用 owner/Run/TTL，本地处理不逐行重验源 Record Rules；撤权禁止新的源业务访问及后续 Agent Model View 读取，不能撤回既有快照、文件或模型上下文。

## 3. CC 划分与依赖

四个 CC 对应用户确认的 Object 授权、API 授权、安全集成、最终验收。不人为增加阶段，不在中间 CC 要求完整用户任务。每个 CC 仍须单独形成并评审执行契约；本计划不授权代码实施。

### IP-CC-01 — Object Access Rights

**目标：** 提供最小的每 Model 全局 Object CRUD 授权及管理员维护功能。

**范围：** `wd.agent.access`（`name`、唯一 `model_id`、四个默认 False 的 CRUD flags、`active`）；数据库唯一约束涵盖停用项；`base.group_system` 管理 ACL；Odoo Configuration 标准 List/Form；缺失/禁用/flag False 默认拒绝；无用户/组授权；私有 Object Access 检查方法最小实现。本 CC 不把新检查全面接入全部 Runtime 路径。

**依赖：** SRS v1.2 与 TDD v1.1 冻结；CC 执行契约单独批准。

**交付：** 模型、访问控制 XML/CSV、标准视图/菜单、安装/升级说明、IHR/ATR、自动化测试证据。

**L1：** AT-01、AT-05、AT-06、AT-12 的模型基础测试；唯一约束含 inactive、默认拒绝、四权限互不隐含、普通用户直接 RPC 拒绝、管理员 Agent deny 可由服务判定。

**L2：** 测试数据库安装/升级和管理员 UI；无默认 allow；Odoo model ACL/Record Rule 未改。

**验收边界：** 不调用 LLM，不运行最终安全 TV；除必要服务测试外不要求用户验证半成品。

### IP-CC-02 — Business API Access Rights

**目标：** 让管理员只管理静态注册 API 的开放状态，证明不能从配置创建任意方法入口。

**范围：** `wd.agent.api.access`（受注册表限制的唯一 `api_code` + 默认 False `enabled`）；标准 List/Form；受信任代码注册表最小结构；注册项生成独立 Function 名称/Schema；每次 dispatch 重新检查 API Code；代码注册绑定 Model/Operation 权限；三种 test-only Adapter：Odoo Model Method、ORM Service、隔离 HTTP Stub。API 配置不保存 method/url/callable/credentials。测试代码不进入生产 API 注册清单。

**依赖：** IP-CC-01；Access Service 已可检查 Object/Operation。

**交付：** API Access model/ACL/view、静态注册接口、Function Schema 映射、三类测试适配器、直接 RPC/任意参数测试、IHR/ATR。

**L1：** AT-02、AT-18、AT-20 的注册/Schema/默认关闭/未知 Code/任意 method 或 URL 测试；确保执行器未被调用。

**L2：** AT-19/AT-21 对三种 test-only API 执行正向和拒绝场景，确认 API 开关、绑定对象权限及当前 Odoo ACL/Record Rules 均参与判定；关闭 API 后即使旧工具列表仍存在，dispatch 拒绝。

**HTTP 边界：** 只调用隔离测试 Stub；固定 endpoint/server config，参数不可提供 URL/header/认证。测试 API 声明测试模型授权锚点。没有 Odoo 权限锚点的 HTTP 注册拒绝。

### IP-CC-03 — Security Integration

**目标：** 将对象/API 授权服务接入完整 Agent 业务读取、执行与交付路径。

**范围：** Object 访问：模型发现/直接指定、字段描述、search/read/count/aggregate、domain/order/groupby/projection 的显式关系、Local 数据提取、export、View Generator 公共入口、Agent Model Action 后续读取。API 访问：运行时 Function filter/dispatch、Model/Operation bindings、当前用户 Odoo Model ACL 及实际目标记录 Record Rules、授权撤销、结构化错误和日志。验证 Model Method/ORM Service 失败通过现有 Odoo Cursor Savepoint 回滚本次局部数据库修改；逐 API 开放验收检查直接/间接业务操作、`sudo()`、副作用和事务边界。HTTP 的 Odoo 授权锚点不得代替实际外部对象范围校验。保留 Odoo 原生用户组/ACL/Record Rules，不增加 ORM 拦截器、事务管理器或动态执行层。

**依赖：** IP-CC-01 与 IP-CC-02；DEC-02/03 的实际 Odoo 行为先经过验证，再选最小服务端集成方式。

**交付：** Runtime/ORM/View/RPC 最小改动、访问路径追溯图、L1/L2 集成测试、关系规则与真实 UI RPC 证据、撤权/性能观察、IHR/ATR。

**L1：** AT-03～AT-08、AT-10～AT-17、AT-20～AT-26 的组件覆盖；直接 Function/服务调用不能绕过；API 执行前拒绝；结构化错误不泄露信息；数据处理不扩大业务 ORM 权限；失败 API 的局部修改回滚。

**L2：** 真实 Odoo ACL/Record Rules、多用户/公司、API 实际目标记录及关联字段/域/聚合、导出、API 注册调用、API/Object revoke、旧 Thread、direct RPC、原生 Action 分页/搜索/排序/导出、附件权限、跨 cursor/worker 行为。通过先写入再抛错的测试 API 证明 Model Method/ORM Service 使用现有 Savepoint 回滚本次 Odoo 修改，错误回交 Runtime 后事务仍可用；HTTP Stub 只验证本地 Odoo Savepoint，不假设远端回滚。具体 API 开放检查直接/间接操作、`sudo()` 和副作用，不建立通用 ORM 拦截器。普通 Odoo 手工访问保持原生。快照采用方案 A；本地处理复用既有隔离。

**停止并评审条件：** 若实测 ORM 关系路径的 Odoo Record Rules 不满足 SRS，或当前 Odoo Web RPC 无法以最小方式识别 Agent View，请依据证据提出窄方案；若会改变 Function 契约、原生人工访问语义或扩建查询/权限系统，暂停该子项并提交用户决定。

### IP-CC-04 — Final Integration and Security Policy TV

**目标：** 在完整产品 Runtime/UI 中最终验证对象/API 两类全局授权与 Odoo 原生权限的交集。

**依赖：** 前三个 CC 的 L1/L2 通过；DEC-02/03 技术实现已验证；治理文件状态/引用一致性完成审阅。

**真实环境：** 非生产 Odoo DB、真实 `wd_agent` Runtime、真实浏览器和用户。模型按 AGENTS/用户指令选用；测试使用管理员的普通管理账号（不依赖 Agent 授权管理员角色替代原生业务权限）。

**必须执行的 Object Security TV — AT-09：** 同一管理员用户具有 Odoo 原生 Inbound Order 及任务所需明细读取权限，在同一 Thread 中依次：

1. 关闭 Inbound Order 与相关明细 Model 的 Agent Read，提交实际查询并确认服务端拒绝。
2. 重新开启所需 Agent Read，再提交查询并确认 Agent Runtime/ORM 查询成功。
3. 再次关闭 Agent Read，在同一 Thread 提交新的业务访问并确认拒绝。

记录各次 Agent grants、Odoo 用户权限、Runtime Trace、Function 参数/返回、Action/结果访问及耗时；不在 Runtime 里验证业务结果正确性。若查询产生模型结构/直接关联访问，按真实调用添加其必需 Model 授权，不提供技术答案给模型。

**API UI TV：** 使用测试专用已注册 API，通过真实 Access List/Form Enable/Disable；验证启用且绑定权限全允许可调用；API Disabled 或任何绑定权限拒绝时不可执行。至少验证一条注册 API 真实 Runtime 路径；三种 Adapter 均须已有 L1/L2 证据。测试 API 不发布为生产 API。

最终交叉矩阵至少分别覆盖 API disabled、API enabled 但 Object binding denied、当前用户 Model ACL denied、实际目标 Record Rule denied、HTTP API 外部对象范围 denied，以及各层全部允许。每一拒绝都确认处理器/外部请求未触发；正向只在全层允许时执行。

**通过标准：** AT-09 三态顺序全部成立；API Enable/Disable 与每个 Object/Odoo 权限交集成立；普通 Odoo 手工操作未因 Agent 权限改变；实际未完成项独立标记，不宣称全部通过。用户业务结果另由用户确认。

**L4：** 依目标部署工作进程模式验证已提交授权变更对另一 worker 新请求生效。目标环境不可用时保留 L4 Pending，不降低标准。

## 4. SRS 需求与验证层次追溯

| 需求 | 主要 CC | L1/L2 | 最终 L3/L4 |
|---|---|---|---|
| FR-01 Object model | CC-01 | 唯一、CRUD 默认拒绝、管理 ACL | 初始化确认 |
| FR-02 API Code grants | CC-02 | 仅注册 Code、Enable/Disable、未知拒绝 | 真实管理 UI/API 测试调用 |
| FR-03 标准管理界面 | CC-01/02 | 权限和视图集成 | UI TV |
| FR-04 权限交集 | CC-01/03 | 四种 Odoo/Agent 组合与绑定 | AT-09 / API TV |
| FR-05 业务数据访问 | CC-03 | Runtime、关联和 Record Rule 行为 | 真实 Agent 任务 |
| FR-06 结果交付 | CC-03 | Action、Result、附件、方案 A | 撤权后新访问行为 |
| FR-07 注册 API | CC-02/03 | 三种测试 Adapter、Schema/绑定 | 测试 API UI 调用 |
| FR-08 撤权 | CC-03 | 同 Thread/跨 worker 新请求 | AT-09 与 API revoke |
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
| AT-17 | CC-03/04 | L2/L4 |
| AT-18 | CC-02 | L1/L2 |
| AT-19 | CC-02/04 | L1/L2/L3 |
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
| ERP Agent Security Policy V1.3 | 已同步修订并引用冻结的 SRS v1.2：明确 Object/API 双授权、实际目标 Record Rules、HTTP 外部范围、间接操作/`sudo()`/副作用和 Savepoint。Security Policy 仍为 Draft，按其自身评审流程管理。 |

负向原则不转成额外 Runtime 功能/门禁；Local Data Workspace 沿用方案 A；不建设血缘与逐行撤权重验。

## 6. 待决/风险

1. TDD-DEC-02：关联查询 Record Rules 的 Odoo 原生行为，CC-03 先实测，不预建 Relation Engine。
2. TDD-DEC-03：Agent 原生 Action 后续 Web RPC 的可识别上下文及导出入口，CC-03 先采实际 Trace，再确定最小服务端挂接。
3. HTTP API 必须声明实际相关 Odoo Model/Operation 授权锚点；此外每个具体 API 自行校验外部对象和操作范围。测试 Stub 同时覆盖锚点和外部目标范围拒绝。
4. Savepoint 验收只证明 Odoo 本地事务内的修改可回滚；不宣称 HTTP 外部副作用可撤销或自动补偿。
5. 本期不开放具体生产 Business API。API Code 注册、Enabled 开关及测试适配器只证明授权机制，不构成生产业务执行批准。

## 7. 本版交付状态

本计划 v1.1 于 2026-12-11 与 SRS v1.2、TDD v1.1 一并冻结。计划仍仅含四个 CC 的最小建设范围和验收层次；冻结本计划不构成任何 CC 的实施授权。
