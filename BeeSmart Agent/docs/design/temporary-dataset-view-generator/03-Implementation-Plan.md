# Implementation Plan：临时数据集与 View Generator

| 项目 | 内容 |
|---|---|
| 状态 | 已批准并冻结 |
| 当前授权 | 本轮仅起草 CC-01；未授权代码变更、模块升级、执行 CC 或 PVT |
| 实施目标 | 完整交付 PVT-05、PVT-06 所需的通用数据准备及原生 List View 能力 |

## 实施原则

- 第一阶段功能按本计划一次构成完整用户任务链路；不先建设 PVT 当前用不到的 Join、Union、聚合或日期计算。
- 每个编码增量经过组件级自动化 CC 与 Odoo 集成 CC；完成所有中间 CC 后，由最终集成 CC 执行真实 Agent/浏览器的 PVT-05 与 PVT-06。
- PVT 在本设计评审和代码实现期间保持暂停；未授权前不启动任务。
- 按同一用户任务交付验证，不把 Oracle、业务正确性断言、固定行数限制放进 Runtime。

## 阶段 0：设计与需求基线

**工作范围**

- 已批准并冻结总体技术方案、TDD、Implementation Plan 与 SRS v0.4；SRS v0.3 保留为历史文件。
- 确认 32 列 Typed Slot、无数据库外键、`_log_access=False`、30 天 Header TTL、查询时点快照权限语义、Null-preserving 数值槽规则及内部模型写权限。

**验收**

- 四份冻结文档的工具契约、权限、快照、清理、CC 及 PVT 范围一致。
- Join/Union/分组聚合/日期计算被明确排除于当前实施，不指定相互依赖的后续阶段。

## 阶段 1：Header/Typed Row、权限及生命周期

**工作范围**

- 新增通用 Result Set Header 和 Typed Row 模型，32 个逻辑列位置及静态类型槽位；所有逻辑关联使用 Integer、Char、Json，不声明关系字段或 SQL Foreign Key。
- Header 保存 UUID `result_ref`、Integer `owner_id`、Char `run_key`、Json 公司 ID 列表及资源清单；Row 以 Integer `result_set_id` 和直接 Integer `owner_id` 保存应用层关联；同一 Run 可有多个独立结果集。
- Header、Row 设置 `_log_access=False`，Header 显式维护 `created_at`；运行时以 Header 唯一 `expires_at` 作为 Rows 和所有登记 Action/View 的有效期。
- Runtime 仅对两个内部结果模型窄范围提权写入，并受控创建、登记和清理 Header 所属的 Action/View；用户通过各自直接 `owner_id` Record Rule 只读访问。
- 复用每日 Scheduled Action，以应用层 ID 显式删除 Header 登记的资源及 Rows，不依赖数据库外键或级联。
- 不改源业务模型；保持 direct-model View 和当前 `sample` 工具兼容。

**阶段1中间 CC**

1. Result Header/Rows 的模型级自动化测试：创建、32 列 Schema、唯一 result_ref、行数计数、Header TTL、手动 created_at，确认 `_log_access=False` 未生成 `create_uid`、`write_uid`、`create_date`、`write_date`。
2. PostgreSQL 集成检查 `pg_constraint`：检查 Header/Row 表作为约束主体或被引用主体的全部外键，确认不存在临时表与临时表、临时表与持久表之间的任一方向外键；并确认 ORM 模型未声明 Many2one、One2many、Many2many。
3. Odoo 集成测试：Runtime 用户写入、普通用户仅只读、Header 与 Row 各自直接 owner 隔离、其他用户打开 Action 链接不能读取行、跨 Run/过期 ref 拒绝访问。
4. 清理集成测试：每日 Scheduled Action 仅通过 Header Json 清单及 Integer 标识显式删除到期 Action/View/Rows/Header；不触及其他 Odoo 资源，不依赖级联。
5. 直接业务模型 Action/View 回归测试。

## 阶段 2：ORM 投影、计算与多个 List View

**工作范围**

- 扩展 `search_records(result_mode="local")`：完整 ORM 分批查询、多层 Many2one 标量投影、自定义列键/标题/类型、计算列与 Typed Row 物化。
- 增加 `transform_result`：接收已有 `result_ref`，可组合筛选、添加计算列及多字段排序，产生新独立结果集，不改变输入集。
- 结果处理持续到 ORM 数据耗尽，不设总行数上限；LLM 只收到 ref、Schema、行数和技术摘要，不收到行或 ID。
- View Generator 保留直接模型分支，新增临时结果分支，支持多次 `create_view` 为多个 Result Set/展示定义生成原生 List View、Search View、Action 和链接。
- Window Action 固定按结果集和用户隔离；支持分页、Odoo 原生筛选、列头和排序。
- 工具返回明确技术错误；Null 传播、Float 数值精度和除零回滚按 TDD 执行。

**阶段2中间 CC**

1. 字段解析组件测试：Many2one 多层路径、终端类型、字段权限、无效路径、One2many/Many2many 的明确错误。
2. 表达式与数值槽组件测试：四则运算、计算列依赖、类型错误、Null 传播、除零回滚；通过真实 Odoo ORM create/write、flush、缓存失效和 read 确认 Integer/Float Null 与 0 区分；确认无隐式舍入、单位/币种转换。
3. 分批物化集成测试：数据超过单批大小时继续处理直至完成；验证行数无总量截断，模型消息无完整行或 ID。
4. 筛选/排序集成测试：列键转 Typed Slot、多字段排序优先级、隐藏排序列和稳定末级顺序。
5. View Generator Odoo 集成测试：自定义标题/类型、多个结果集、多个 View、Search View、权限、分页、30 天清理。
6. Runtime 工具反馈测试：业务读取 ACL、Schema/Order/计算技术错误以结构化原因返回；诊断信息不包含业务行值或凭据。

**阶段2验收**

- PVT-05 及 PVT-06 所需字段可以从多层关联独立投影；`product_id` 显示名称不再限制产品编码、名称等输出列。
- 用户任务指定的四则计算形成独立结果列，保留输入精度且不隐式舍入/换算。
- 多字段排序通过物化 Typed Slot 执行，无需不支持的关系路径排序。
- 多个独立结果集可在同一 Run 内继续处理，并通过多个原生 List View 交付。
- 完整结果集保存在 Odoo 本地，LLM 上下文仅有必要引用和摘要。

## 阶段 3：最终集成 CC——PVT-05 与 PVT-06

**运行条件**

- 仅在阶段1、阶段2全部中间 CC 通过且实施获授权后执行。
- 使用真实 `odoo18e_llm`、GPT-6 Luna、当前 Agent Runtime、Mapping/Skill 和真实 Odoo 浏览器。
- 每次只提交指定的 PVT 任务，不追加技术答案、不人工干预、不切模型、不重试。

**PVT-05 / PVT-06 集成验收**

- Agent 可完成原始任务并创建直接打开的原生 List View 链接。
- UI 技术检查列标题、所需列、计算列和默认排序与用户任务一致；分页和筛选由 Odoo 原生 UI 工作。
- 完整 ORM 结果物化；记录总量没有人为固定上限；不向 LLM 返回完整数据或 ID 列表。
- 有明确创建用户、当前 Run、公司上下文和 30 天 TTL；用户只读、Runtime 内部写；链接被其他用户访问受隔离规则限制。
- 报告每次 Responses 输入/输出 Token、缓存 Token、工具名及参数、结果数量/技术摘要、耗时、错误和最终 Action URL。
- 不执行独立业务 Oracle，不把业务数据正确性断言转成代码门禁；业务结果由用户判断。

**阶段完成标准**

PVT-05 与 PVT-06 均完成用户指定的字段、计算、排序和可打开链接交付；全量数据路径、权限、生命周期和逐次调用报告可审阅。未完成时根据真实失败证据定位能力缺口，再由评审决定后续修改；不自动扩大功能范围。

## 不属于本次计划

Join、Union、分组聚合、日期计算、Pivot、Graph、Excel、Office、MCP、动态 Registry 管理、源业务模型变更、本地规划器、业务正确性验证器及独立报表引擎均不在本次实施范围。Join/Union/聚合/日期能力保留为候选，未来按独立用户任务确定是否建设，不指定强制阶段依赖。
