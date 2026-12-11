# BeeSmart Agent 软件需求规格说明书（SRS）

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT |
| 版本 | v0.2（修订稿） |
| 日期 | 2026-12-04 |
| 产品名称 | BeeSmart Agent |
| Odoo 模块 | `wd_agent` |
| 目标平台 | Odoo 18 CE |
| 状态 | 待评审；不授权规模化开发 |
| 基线关系 | 保留 v0.1 Draft 归档，本稿调整第一阶段产品范围 |

## 1. 产品目标

BeeSmart Agent 是嵌入 BeeSmart 3PL ERP 的自然语言查询与数据分析 Agent。用户在当前 Odoo 业务上下文中提出查询，通过多轮对话调整条件、显示字段和排序；Agent 理解任务并确定查询参数，Odoo ORM 和原生视图执行、分页并展示数据。

第一阶段先实现单模型业务记录查询的动态 List View。List View 技术验证通过后，再研究 Odoo 原生 Pivot View 的分组汇总与多维统计，以及 Graph View 的业务数据图形展示。

## 2. 第一阶段范围

### 2.1 包含

- 保留现有 Odoo 内嵌 Agent、Agent Runtime、Thread、Message、流式交互及用户业务上下文实现。
- 保留现有 OpenAI Responses API 和 Function Calling 接入，以及当前用户权限下的 ORM 模型发现、字段关系描述、记录查询工具。
- 保留已完成的六套 Business Mapping：Contact、Project、Product、Inbound Order、Outbound Order、Stock。内容限定为 Model Mapping、Relation Mapping 和 Business Description；Mapping 按任务及当前 Odoo 模型选择性提供，并保留模型动态发现能力。
- Agent 根据用户任务形成 Model、Domain、Fields、Order 等查询需求；Odoo 原生 ORM/Action/View 负责查询、分页、排序和展示。
- 支持同一 Thread 多轮调整查询条件、展示字段和排序，并呈现调整后的 List View。
- List View 通过后，对原生 Pivot View 和 Graph View 进行独立的最小技术验证，再决定后续建设范围。
- 记录任务正确性、输入/输出 Token、模型工具调用次数、Responses 请求次数及端到端耗时。

### 2.2 暂停但保留

Excel 生成、模板填报、Hosted Code Interpreter、Office 文件编辑及文件交付暂停在第一阶段范围之外。现有源码、文件、测试数据和验证结果保留，不删除、不作为当前阶段验收要求，也不继续运行 Excel PVT。

### 2.3 暂不建设

- 自定义 Table View、跨模型统计引擎或本地业务计算引擎。
- 本地任务规划器、业务结果验证器或额外保护门禁。
- Mapping 管理平台、普通 Field Mapping、多 Provider 抽象层。
- 为查询结果新增独立持久化模型或静态数据库视图；确有必要时先提交技术证据和影响，再评审。
- Agent Runtime 重写、Office 架构迁移或大规模产品工程。

## 3. 产品与设计原则

| 编号 | 原则 |
|---|---|
| DP-01 | 以用户在 Odoo 中完成真实业务查询和分析的能力评价产品。 |
| DP-02 | 保留既有 Runtime、Thread、用户上下文及 ORM 工具，最小增量验证视图交付。 |
| DP-03 | 优先复用 Odoo ORM、Action、List/Pivot/Graph View 和 OWL，不预先建设替代视图框架。 |
| DP-04 | ORM 查询使用当前登录用户及其公司、ACL 和 Record Rules；不以 sudo 绕过业务权限。 |
| DP-05 | 不把完整查询结果无必要地复制到模型上下文；List 数据由 Odoo 网页客户端按需读取。 |
| DP-06 | Mapping 提供可选业务语义，不取代 Registry 动态发现，不预设查询条件或结果。 |
| DP-07 | 不引入本地规划器、业务计算引擎、业务验证器或额外运行门禁。 |
| DP-08 | 先验证原生视图的实际动态能力，再决定是否编写最小 UI 适配。 |
| DP-09 | Oracle、期望记录数及正确性断言只用于产品外测试，不进入 Prompt、Mapping、代码或运行时校验。 |
| DP-10 | 最小验证通过后再评审后续功能，不为满足计划扩大建设范围。 |

## 4. 功能需求

| 编号 | 需求 |
|---|---|
| FR-01 | 用户可从 Odoo 当前业务页面进入 Agent，并在现有 Thread 中提出自然语言查询。 |
| FR-02 | Agent 可利用现有上下文获得当前用户、公司及当前模型/记录等已传递的页面元数据。 |
| FR-03 | Agent 可通过现有 ORM 工具动态发现可读模型、描述字段及关系，并在需要时读取少量结果以确认查询含义。 |
| FR-04 | 单模型记录查询支持用户要求的 Domain、显示 Fields 和 Order，并打开相应 Odoo 原生 List View。 |
| FR-05 | 完整记录集不经模型文本上下文逐行回传；Odoo 原生 List View 使用当前用户会话及 ORM 分页、排序和视图能力显示记录。 |
| FR-06 | 用户可在同一 Thread 多轮修改查询条件、显示字段和排序；Agent 根据有效对话要求更新视图，不要求用户重启会话。 |
| FR-07 | 能区分没有匹配记录、无读取权限、工具失败和未完成查询；不得把查询错误描述为零记录或成功。 |
| FR-08 | List View 技术验证通过后，验证原生 Pivot View 与 Graph View 是否适合动态分组、统计和图表展示。第一阶段不预建跨模型统计引擎或自定义 Table View。 |
| FR-09 | 对每次验证记录外部正确性结果、Token、工具调用次数、Responses 请求次数、耗时及异常。 |
| FR-10 | Agent 不向用户生成 Excel 或 Office 文件作为第一阶段数据查询结果。现有文件能力保持代码和证据留存状态。 |

## 5. 数据和权限要求

- 业务记录读取必须通过 Odoo ORM，在当前用户环境下执行，保留 ACL、Record Rules、字段组和公司上下文。
- List View 的数据请求由已登录的 Odoo Web Client 发起；视图 Action 和 Domain 不能授予模型本身没有的访问权限。
- Agent 传给展示层的是视图所需的模型、查询条件、字段、排序等描述，而非完整查询结果集。
- 预计行数 122 是本次首个技术验证的外部独立验收基线，仅供测试结束后的对照，不得提供给 Agent。
- 查询条件、排序、字段及业务归属以用户任务、当前可访问数据和 Registry 为准；Mapping 不增加默认过滤条件。

## 6. 初步技术方向（待验证，不是冻结设计）

1. Agent 沿用现有 Responses/Function Calling Runtime，先发现模型和关系，再形成 Model、Domain、Fields、Order 查询描述。
2. Odoo 使用 `ir.actions.act_window` 打开 `list` 视图。原生客户端通过 ORM 自行读取记录、分页、排序和显示，避免将完整数据重新送回大模型。
3. 动态 Fields 与 Order 如何注入原生 List 的 View/搜索模型而无需持久化 View，属于首轮需验证的技术问题。若默认视图不满足要求，先验证最小 OWL/原生 List 组件扩展；未经评审不创建持久化 `ir.ui.view`，也不转为自定义 Table View。
4. 后续 Pivot/Graph 验证优先使用 Odoo 原生 `read_group`/视图机制及 OWL 客户端；跨模型统计若必须引入额外引擎，暂停并另行评审。
5. 连续对话优先复用现有 Thread 与 Provider Conversation，不增加本地任务计划、查询状态或统计结果模型，除非验证证明现有结构不能完成必要交互。

## 7. 首个技术验证与验收

首个验证使用 GPT-6 Luna，在现有 Odoo 数据库和真实 Odoo 用户会话中查询 Hoymiles 客户产品档案，并在原生 List View 中展示。Agent 提示不得包含独立 Oracle、期望 122 条记录的事实或模型/字段/关系实现答案。测试结束后，由产品外 Oracle 对照完整记录集合、关键数据和重复情况。任务要求在原生 Odoo List View 完成展示，不生成 Excel。

验收分别记录：

- 正确性：视图中的记录集合及关键内容与独立 Oracle 一致；不得仅凭行数相等判正确。
- 交付：真实 Odoo 原生 List View 打开成功，显示字段与顺序符合用户要求；记录可通过 Odoo 客户端分页及排序。
- 多轮修改：同一 Thread 至少演示修改查询条件、显示字段和排序，更新后的视图与有效要求一致。
- 效率：记录 Input/Output Tokens、Function Calling 工具调用次数、Responses API 请求次数及用户请求至视图稳定显示的耗时。
- 数据路径：确认完整 122 条记录未通过 Agent 消息/工具结果无必要地传入模型文本上下文；独立 Oracle 只在展示完成后校验。

以上验收仅用于外部测试报告，不成为产品运行时的业务校验器、固定记录数门禁或 Hoymiles 专项查询实现。

## 8. 后续阶段顺序

1. 完成并评审最小 List View 技术验证方案。
2. 经评审后运行首个 Luna + 原生 List View 验证。
3. List View 验证通过后，再进行原生 Pivot View 技术验证。
4. Pivot View 验证后，再进行原生 Graph View 技术验证。
5. 三种视图的验证结果完成后，再决定第一阶段产品实现范围和是否需要正式设计文档。

当前不启动 Excel PVT、PVT-02～10、规模化开发或 Runtime 重建。

## 9. 参考基线

- 旧 SRS：[`SRS-BeeSmart-Agent-v0.1-Draft.md`](archive/SRS-BeeSmart-Agent-v0.1-Draft.md)，保留为历史基线。
- 六套业务 Mapping：`wd_agent/mappings/contact.md`、`project.md`、`product.md`、`inbound_order.md`、`outbound_order.md`、`stock.md`。
- 既有 Runtime、Thread、上下文、ORM 和 UI 代码及原型证据均保留；本稿不授权重建或大规模开发。
