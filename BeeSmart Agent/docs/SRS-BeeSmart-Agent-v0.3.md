# BeeSmart Agent 软件需求规格说明书（SRS）

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT |
| 版本 | v0.3（修订稿） |
| 日期 | 2026-12-04 |
| 产品名称 | BeeSmart Agent |
| Odoo 模块 | `wd_agent` |
| 目标平台 | Odoo 18 CE |
| 状态 | 已批准；执行 TV-01 最小技术验证 |
| 基线关系 | 保留 v0.1 Draft 与 v0.2；本稿允许持久化原生视图资源 |

## 1. 产品目标

BeeSmart Agent 是嵌入 BeeSmart 3PL ERP 的自然语言查询与数据分析 Agent。用户在当前 Odoo 业务上下文中提出查询，通过多轮对话调整条件、显示字段和排序；Agent 理解任务并确定查询参数，Odoo ORM 和原生视图执行、分页并展示数据。

第一阶段先实现单模型业务记录查询的动态 List View。通用 View Generator 作为后续原生视图交付的复用组件设计；当前只实现 List View。Pivot、Graph、Kanban 等视图类型不属于本轮建设。

## 2. 第一阶段范围

### 2.1 包含

- 保留现有 Odoo 内嵌 Agent、Agent Runtime、Thread、Message、流式交互及用户业务上下文实现。
- 保留现有 OpenAI Responses API 和 Function Calling 接入，以及当前用户权限下的 ORM 模型发现、字段关系描述、记录查询工具。
- 保留已完成的六套 Business Mapping：Contact、Project、Product、Inbound Order、Outbound Order、Stock。内容限定为 Model Mapping、Relation Mapping 和 Business Description；Mapping 按任务及当前 Odoo 模型选择性提供，并保留模型动态发现能力。
- Agent 根据用户任务形成 Name、View Type、Model、Domain、Fields、Order 等视图需求；Function Calling 工具 `create_view` 将参数交给确定性的 Python View Generator，创建原生 View、Window Action 并返回可直接打开的 Odoo 链接。
- View Generator 作为通用交付组件组织资源归属、用户权限隔离、Action/View 创建、链接交付和过期清理。当前仅接受 Odoo 原生 List View，不建设复杂视图引擎或扩展框架。
- 首次 List View 交付与多轮修改分开验证。TV-01 仅验证首次自然语言查询与原生 List View 交付；多轮调整属于后续 TV-02。
- 可复用现有业务模型，或持久化查询结果；允许创建 `ir.ui.view`、`ir.actions.act_window`、配置用户访问权限，并向用户返回可直接打开的 Odoo 链接。
- 持久化生成资源须有可识别的用户归属、用户权限隔离和定期清理机制；直接复用 Odoo 用户、组、Action、View 和计划任务能力，不建设独立资源管理平台。
- 记录任务正确性、输入/输出 Token、模型工具调用次数、Responses 请求次数及端到端耗时。

### 2.2 暂停但保留

Excel 生成、模板填报、Hosted Code Interpreter、Office 文件编辑及文件交付暂停在第一阶段范围之外。现有源码、文件、测试数据和验证结果保留，不删除、不作为当前阶段验收要求，也不继续运行 Excel PVT。

### 2.3 暂不建设

- 自定义 Table View、跨模型统计引擎或本地业务计算引擎。
- 本地任务规划器、业务结果验证器或额外保护门禁。
- Mapping 管理平台、普通 Field Mapping、多 Provider 抽象层。
- Agent Runtime 重写、Office 架构迁移或大规模产品工程。

## 3. 产品与设计原则

| 编号 | 原则 |
|---|---|
| DP-01 | 以用户在 Odoo 中完成真实业务查询和分析的能力评价产品。 |
| DP-02 | 保留既有 Runtime、Thread、用户上下文及 ORM 工具，最小增量验证视图交付。 |
| DP-03 | 优先复用 Odoo ORM、Action 和原生 View；View Generator 以小型通用组件交付视图，不预先建设替代视图框架。 |
| DP-04 | ORM 查询使用当前登录用户及其公司、ACL 和 Record Rules；不以 sudo 绕过业务权限。 |
| DP-05 | 不把完整查询结果无必要地复制到模型上下文；List 数据由 Odoo 网页客户端按需读取。 |
| DP-06 | Mapping 提供可选业务语义，不取代 Registry 动态发现，不预设查询条件或结果。 |
| DP-07 | 不引入本地规划器、业务计算引擎、业务验证器或额外运行门禁。 |
| DP-08 | 采用最简单、成熟、可靠的 Odoo 原生技术；允许创建持久化查询结果、View 和 Window Action，不强制非持久化实现或 OWL 扩展。 |
| DP-09 | Oracle、期望记录数及正确性断言只用于产品外测试，不进入 Prompt、Mapping、代码或运行时校验。 |
| DP-10 | 最小验证通过后再评审后续功能，不为满足计划扩大建设范围。 |

## 4. 功能需求

| 编号 | 需求 |
|---|---|
| FR-01 | 用户可从 Odoo 当前业务页面进入 Agent，并在现有 Thread 中提出自然语言查询。 |
| FR-02 | Agent 可利用现有上下文获得当前用户、公司及当前模型/记录等已传递的页面元数据。 |
| FR-03 | Agent 可通过现有 ORM 工具动态发现可读模型、描述字段及关系，并在需要时读取少量结果以确认查询含义。 |
| FR-04 | Function Calling 工具 `create_view` 接收 Name、View Type、Model、Domain、Fields、Order 等参数；第一版仅支持 `list`，由确定性 Python 代码创建 Odoo 原生 List View、Window Action，并返回当前用户可直接打开的链接。 |
| FR-05 | 完整记录集不经模型文本上下文逐行回传；Odoo 原生 List View 使用当前用户会话及 ORM 分页、排序和视图能力显示记录。 |
| FR-06 | 后续支持用户在同一 Thread 多轮修改查询条件、显示字段和排序；此能力不属于 TV-01 验收，另列 TV-02 验证。 |
| FR-07 | 能区分没有匹配记录、无读取权限、工具失败和未完成查询；不得把查询错误描述为零记录或成功。 |
| FR-08 | View Generator 的资源管理、权限控制、Action 生成、链接交付及清理机制可供后续原生视图类型复用；当前版本只实现 List View，不实现 Pivot、Graph、Kanban 或自定义 Table View。 |
| FR-09 | 对每次验证记录外部正确性结果、Token、工具调用次数、Responses 请求次数、耗时及异常。 |
| FR-10 | Agent 不向用户生成 Excel 或 Office 文件作为第一阶段数据查询结果。现有文件能力保持代码和证据留存状态。 |

## 5. 数据和权限要求

- 业务记录读取必须通过 Odoo ORM，在当前用户环境下执行，保留 ACL、Record Rules、字段组和公司上下文。
- List View 的数据请求由已登录的 Odoo Web Client 发起；视图 Action 和 Domain 不能授予模型本身没有的访问权限。
- Agent 传给展示层的是视图所需的模型、查询条件、字段、排序等描述，而非完整查询结果集。
- 查询结果可以即时访问现有业务模型，也可以按任务需要持久化；技术方案由正确交付和可靠性决定，不预设必须保存或必须不保存。
- 生成的 Action、View 或查询结果记录应能识别所属 Agent 用户。用户隔离通过 Odoo 的 `groups_id`、ACL/Record Rules 或等效的原生访问机制实现；生成链接不能成为越权访问手段。
- 持久化资源设置明确保留期限，并通过现有 Odoo Scheduled Action/Cron 定期清理过期的 BeeSmart Agent 资源；清理只触及 Agent 标记且无外部引用的资源。
- 预计行数 122 是本次首个技术验证的外部独立验收基线，仅供测试结束后的对照，不得提供给 Agent。
- 查询条件、排序、字段及业务归属以用户任务、当前可访问数据和 Registry 为准；Mapping 不增加默认过滤条件。

## 6. 初步技术方向（待验证，不是冻结设计）

1. 保留现有 Responses/Function Calling Runtime、Thread、上下文、ORM 工具和六套 Mapping；Agent 动态发现模型与关系并决定视图参数。
2. `create_view` 将视图参数交给确定性的 Python View Generator。允许使用现有业务模型或必要的持久化查询结果，并通过 ORM 创建原生 View 和 Window Action。
3. 业务模型的访问与查询始终使用当前用户的 ACL、Record Rules、字段权限和公司上下文；对技术资源的必要提权不得扩展到业务记录。
4. 生成资源记录用户归属，使用 Odoo 原生组限制 Action/View，并设置 TTL；通过轻量 Cron 清理过期且无外部引用的 Agent 资源。
5. Function 输出和后续模型上下文不包含完整业务记录集；List 数据由 Odoo Web Client 按当前用户权限加载。

## 7. TV-01：首次 List View 交付

TV-01 使用 GPT-6 Luna，在现有 `odoo18e_llm` 数据库和真实 Odoo 用户会话中执行 Hoymiles 客户产品档案自然语言查询。Agent 自主发现模型并确定 Name、View Type、Model、Domain、Fields、Order，调用 `create_view` 交付可直接打开的原生 Odoo List View。提示及工具调用不得包含独立 Oracle、预期记录数或测试答案。视图打开后由产品外 Oracle 对照完整记录集合、字段值、排序和重复情况。不生成 Excel，不测试多轮修改。

只有 Luna 未成功交付符合外部验收标准的 List View 时，才以 GPT-6 Sol 对照一次。不得向任一模型提供 Oracle 或 122 的基线。

验收分别记录：

- 正确性：视图中的记录集合及关键内容与独立 Oracle 一致；不得仅凭行数相等判正确。
- 交付：真实 Odoo 原生 List View 链接可由当前用户直接打开；显示字段与顺序符合用户要求；记录可通过 Odoo 客户端分页及排序。
- 权限与资源：生成资源归属明确，仅当前目标用户可通过 Action/View 打开；业务记录访问仍按其 Odoo 权限；记录清理期限和清理机制。
- 效率：记录 Input/Output Tokens、Function Calling 工具调用次数、Responses API 请求次数及用户请求至视图稳定显示的耗时，并与此前 Excel PVT 证据对照，注明两种交付任务不同。
- 数据路径：确认完整 122 条记录未通过 Agent 消息/工具结果无必要地传入模型文本上下文；独立 Oracle 只在展示完成后校验。

以上验收仅用于外部测试报告，不成为产品运行时的业务校验器、固定记录数门禁或 Hoymiles 专项查询实现。TV-01 仅验证首次自然语言查询与原生 List View 交付；多轮条件、字段及排序修改属于 TV-02。

## 8. 验证顺序与当前范围

1. 立即完成 TV-01 首次自然语言查询与原生 List View 交付。
2. TV-02 多轮查询修改、Pivot、Graph、Kanban、Excel、Hosted Code Interpreter、Office 和规模化开发均不属于本轮，不启动。
3. 后续视图类型可复用 View Generator 资源生命周期能力，须由后续任务授权后再实现。

## 9. 参考基线

- 旧 SRS：[`SRS-BeeSmart-Agent-v0.1-Draft.md`](archive/SRS-BeeSmart-Agent-v0.1-Draft.md) 和 `SRS-BeeSmart-Agent-v0.2.md`，保留为历史基线。
- 六套业务 Mapping：`wd_agent/mappings/contact.md`、`project.md`、`product.md`、`inbound_order.md`、`outbound_order.md`、`stock.md`。
- 既有 Runtime、Thread、上下文、ORM 和 UI 代码及原型证据均保留；本稿不授权重建或大规模开发。
