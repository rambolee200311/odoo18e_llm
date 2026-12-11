# BeeSmart Agent 软件需求规格说明书（SRS）

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT |
| 版本 | v0.4 |
| 日期 | 2026-12-07 |
| 产品名称 | BeeSmart Agent |
| Odoo 模块 | `wd_agent` |
| 目标平台 | Odoo 18 CE |
| 状态 | 已批准并冻结；当前需求基线 |
| 修订依据 | PVT-05、PVT-06 验证及 2026-12-07 临时数据集方案评审意见 |

## 1. 产品目标

BeeSmart Agent 是嵌入 BeeSmart 3PL ERP 的自然语言查询与数据分析 Agent。用户以自然语言描述任务；Agent 理解任务并决定查询、临时结果结构、字段投影、基础计算、筛选/排序及视图交付的组合。Odoo ORM 在当前用户权限下读取业务数据，Odoo 本地物化完整临时结果集，原生 List View 显示结果。

用户要求的列不受源业务模型直接字段限制。完整业务行和记录 ID 列表保留在 Odoo，不传给 LLM。

## 2. 第一阶段范围

### 2.1 保留现有能力

- 保留 Agent UI、Runtime、Thread、Message、流式交互、用户上下文、OpenAI Responses 与 Function Calling。
- 保留现有 ORM Model Discovery、Model Description、`search_records` 以及直接业务模型 View Generator。
- 保留六套 Business Mapping 和已完成的 Skill；按当前任务选择相关知识。
- 直接业务模型 List View 查询不要求物化结果，沿用现有原生 Action/View 交付。

### 2.2 临时数据集与本地处理

- 一个 Agent Run 可以创建多个独立 Result Set 和多个 Odoo 原生 List View；LLM 用 `result_ref` 在后续工具调用中引用同一 Run 的结果集。
- 使用通用 Result Set Header + Typed Row 物理模型；每个结果集包含运行时逻辑 Schema。初始支持 32 个逻辑列位置及静态类型槽位，不动态创建 Odoo Model/Field，不更新 Registry。
- `search_records(result_mode="local")` 使用 ORM 完整查询并可投影多层 Many2one 关系的标量字段，支持自定义逻辑列键、显示标题、数据类型和来源路径。
- 支持基础数值四则运算产生计算列。支持从已有 `result_ref` 继续筛选、追加计算列和排序，并生成新的结果引用。
- 支持多字段排序；结果集可以连续调用本地处理工具，LLM 自主决定调用顺序。
- Result Set 支持完整行数，不设人为固定行数上限。批次大小只用于 Odoo 内部处理，不截断最终结果。
- View Generator 支持直接模型与临时结果集两条路径。临时结果可以生成多个独立 List/Search View 和 Window Action，支持 Odoo 原生分页、搜索和排序。

### 2.3 暂停及候选能力

Join、Union、分组聚合、日期计算仅列为后续候选，不属于本版本实施，也不规定这些能力之间的强制依赖顺序。Pivot、Graph、Kanban、Excel、Hosted Code Interpreter、Office 文件编辑和交付保持暂停。

## 3. 设计原则

| 编号 | 原则 |
|---|---|
| DP-01 | 以完成真实用户任务为评价目标；根据 PVT 暴露的可复现能力缺口渐进建设。 |
| DP-02 | LLM 理解需求、定义逻辑结果结构并安排工具顺序；Odoo 确定性地读写本地数据及交付视图。 |
| DP-03 | 优先复用现有 Runtime、ORM Query、Local Result、View Generator 和原生 Odoo List/Search View。 |
| DP-04 | 业务源数据读取使用当前用户环境和 ORM ACL、Record Rules、字段权限、公司上下文；不以 sudo 绕过业务权限。 |
| DP-05 | 完整业务数据集和 ID 列表不得进入 LLM 上下文；工具只返回 result_ref、Schema、记录数量及必要技术执行信息。 |
| DP-06 | Runtime 仅对 BeeSmart Agent 临时 Header/Row 模型内部写入进行窄范围提权；用户对自己的结果集只读。 |
| DP-07 | 不修改源业务模型，不建设本地任务规划器、业务结果验证器、Oracle、固定行数门禁或独立报表引擎。 |
| DP-08 | 视图交付不承担业务计算；计算在本地结果生成/转换阶段完成。 |
| DP-09 | 现有直接业务模型 List View 能力保持兼容。 |

## 4. 临时结果集及权限

### 4.1 结果集结构

Result Set Header 保存 `result_ref`（Char）、`owner_id`（Integer）、`run_key`（Char）、创建公司 ID 列表（Json）、列 Schema（Json）、记录数、Action/View 类型和 ID 清单（Json）、显式 `created_at` 及统一 `expires_at`。Typed Row 保存 Integer `result_set_id`、直接 Integer `owner_id` 及 32 个逻辑列位置对应的静态 Char/Integer/Float/Date/Datetime/Boolean 槽位。Header 与 Row 之间及其与任意持久模型之间不建立数据库外键；自定义列名通过原生 View 字段标题实现，不为任务动态创建 Model/Field。

Header/Row 均关闭 Odoo `_log_access`，避免自动加入 `create_uid`/`write_uid` Many2one 及 `create_date`/`write_date` 字段；Header 显式维护 `created_at`。不使用 ORM 关系字段、`ondelete` 或数据库级联。应用层使用 Integer、Char 和 Json 关联 Header、Row、用户、公司及生成资源，并显式校验这些 ID。

一个结果集是查询时点快照。结果行值在物化时保存，直到 TTL 到期清理；源模型权限之后发生变化不会自动重算或回写快照。查询根模型决定结果粒度；Agent 可用明细模型为根，再投影关联父级字段，不隐式展开 One2many/Many2many。

### 4.2 权限控制

- 业务查询及多层字段读取使用当前 Odoo 用户权限执行；业务模型读取不使用 sudo。
- Runtime 在验证数据读取后，只能对 Agent 专属 Header/Typed Row 内部模型窄范围提权创建或写入，并受控创建、登记和清理归属于该 Header 的 Action/View。拥有者、Run、公司和 TTL 从 Runtime 环境产生，不由模型输入决定；不得提权读取/修改业务模型或非 Agent 资源。
- 普通 Odoo 用户在结果模型上仅有只读访问；Header 和每条 Row 都直接保存 Integer `owner_id`，各自 Record Rule 以 `owner_id = user.id` 隔离，不通过关系字段连接。Header 的 Json 资源清单登记生成的 Action/View；Action 限定到对应 `result_set_id`，其他用户即使获知链接也不能读取结果行。结果集无通用菜单，用户通过自己的 View/Action 访问。
- 结果快照只含创建时当前用户 ACL、Record Rules、字段权限及公司上下文允许读取的数据，自创建起保存 30 天。原创建者在 TTL 内可只读访问，即使源数据权限或活动公司上下文随后改变也不重算、不扩大快照；其他用户不可访问。这一时间点语义是本版明确的数据保留行为。
- Header 是统一临时资源登记表，保存唯一的创建时间和 30 天有效期；Rows 及登记的 Action、List/Search View 共用 Header 的 `expires_at`，不另设期限。每日 Scheduled Action 根据 Header Json 清单显式清理过期资源和 Rows，再删除 Header；不依赖外键或级联。

## 5. 数据类型、计算及错误语义

- 支持多层 Many2one 字段路径到 Char、Selection、Integer、Float、Date、Datetime、Boolean 标量终点；One2many/Many2many 扇出不隐式发生。
- 支持 `+ - * /` 基础数值计算及其他计算列依赖。不做单位或币种转换。
- 不做 `round`、`float_round` 或固定小数位隐式舍入；Float 按 Odoo Float 存储能力保留，列表显示沿用 Odoo 格式化，不回写格式化结果。
- Odoo 内置 Integer/Float ORM 转换会把 `None`/`False` 归一为 0；临时数值槽使用局部 Null-preserving 字段适配器，将 `None`/`False` 写入 SQL NULL、cache 保持 None，并在记录/API 中表示为空值 `False`；数字 0 仍为数字 0。适配器只用身份判断识别空值。组件测试须经 ORM 写入、flush、清缓存及重读，用严格类型/身份断言区分 Null 与 0。Null 投影保持 Null；Null 参与四则运算时结果为 Null，不隐式替换为 0。
- 除零、类型不兼容、无效字段路径、权限拒绝及物化错误会回滚当前新结果集，返回明确技术错误类型和失败原因，不保留部分数据。
- 不对业务结果做自动正确性核验。UI 数据由用户判断。

## 6. 功能需求

| 编号 | 需求 |
|---|---|
| FR-01 | 用户可在 Odoo Agent UI 提交自然语言任务；现有 Thread/Runtime 继续使用。 |
| FR-02 | Agent 可按任务引用一个或多个同 Run 的 `result_ref`，生成多个独立 Result Set。 |
| FR-03 | Agent 可指定逻辑字段键、显示标题、类型、关联字段路径或数值计算表达式。 |
| FR-04 | ORM Query 在当前用户权限下完成多层 Many2one 标量读取，并把完整输出行本地写入 Typed Rows；不向 LLM 发送数据行或 ID 列表。 |
| FR-05 | Agent 可从已有 `result_ref` 执行筛选、追加基础计算列及多字段排序，生成新的独立结果集。 |
| FR-06 | 每个 Result Set 可创建一个或多个原生 List/Search View 与 Window Action；一个任务可创建多个不同 View。 |
| FR-07 | 直接业务模型 View Generator 行为保持不变；结果集 View 仅负责展示，不执行计算或业务核验。 |
| FR-08 | Odoo 原生 List/Search View 对授权用户提供分页、筛选和排序；视图 Domain 固定在对应结果集上。 |
| FR-09 | 工具技术错误向模型返回准确、可行动但不泄露行值/凭据的错误信息。 |
| FR-10 | Runtime 对临时模型内部写入进行范围受限授权；用户访问只读并按拥有者隔离。 |
| FR-11 | 结果集及相关 Action/View 在创建 30 天后清理；过期或无效 result_ref 不能读取。 |
| FR-12 | 对 Responses 请求、Function Calling 参数和结果摘要、Token、工具耗时、资源数量、错误原因留存诊断信息；诊断内容不包含完整业务行、ID 清单或敏感凭据。 |

## 7. PVT-05 / PVT-06 集成验收与 CC

### 7.1 中间 CC

中间 Component Check 使用组件级自动化测试和 Odoo 集成测试，覆盖 32 列 Schema、PostgreSQL `pg_constraint` 中以临时表为约束主体或被引用主体的双向外键检查、`_log_access=False` 且无自动访问日志字段、Header 显式建立时间、多个结果集、多个 View、当前用户查询权限、Runtime 内部写权限、直接 owner 隔离、30 天 Scheduled Action 清理、多层标量投影、类型、四则运算、Null/错误、Integer/Float Null 与 0 经 ORM create/flush/cache invalidation/read 往返后仍可区分、完整分批物化、结果筛选、多字段排序以及 direct-view 兼容性。

### 7.2 最终集成 CC

最终 Integration Check 使用真实 `odoo18e_llm`、GPT-6 Luna、真实 Agent Runtime 和真实浏览器分别提交 PVT-05 与 PVT-06 用户任务，确认：

- Agent 能返回可直接打开的原生 List View 链接。
- UI 的标题、显示列、计算列、排序定义对应用户任务。
- 数据集在 Odoo 本地完整物化，没有人为行数截断，也没有完整行/ID 回传给 LLM。
- 同一任务可创建多个独立结果集和 View。
- Owner、只读访问、TTL、工具错误及诊断链路符合设计。

组件和集成测试只验证技术行为，不把业务数据 Oracle、期望记录集合或业务正确性门禁放入 Runtime。最终业务数据由用户判断；每项 PVT 输出完整执行报告和调用链路。

## 8. 暂不纳入本版

Join、Union、分组聚合和日期计算仅作为候选能力。它们没有被分配实施阶段或强制依赖；未来根据 PVT-07、PVT-08、PVT-09 的实际用户任务再评估。Pivot、Graph、Excel、Office、动态 Registry 管理、源业务模型修改、本地规划器及业务验证器均不在本版范围。

## 9. 版本关系

SRS v0.3 保留为历史版本。v0.4 已批准并冻结，是当前实现需求基线。
