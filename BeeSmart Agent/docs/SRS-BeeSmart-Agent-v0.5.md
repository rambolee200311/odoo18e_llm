# BeeSmart Agent 软件需求规格说明书（SRS）

| 文档属性 | 内容 |
|---|---|
| 文档编号 | SRS-WD-AGENT |
| 版本 | v0.5 |
| 日期 | 2026-12-08 |
| 产品名称 | BeeSmart Agent |
| Odoo 模块 | `wd_agent` |
| 目标平台 | Odoo 18 CE |
| 状态 | 已批准并冻结（2026-12-08） |
| 基线 | SRS v0.4 为历史冻结基线；本 v0.5 于 2026-12-08 批准冻结，适用于 CC-04 起的后续扩展 |

## 1. 产品目标

BeeSmart Agent 是内嵌于 BeeSmart 3PL ERP 的自然语言查询与数据分析 Agent。用户用自然语言描述任务，LLM 根据业务上下文和当前本地结果引用，自主定义查询及有序数据操作；Odoo 在当前用户权限内读取数据、完成确定性本地处理，并交付原生 List View。

完整业务数据及记录 ID 保留在 Odoo 本地。LLM 只接收结果引用、Schema、数量、技术执行摘要和错误信息。业务结果正确性由用户判断，产品 Runtime 不承担业务核验。

## 2. 范围

### 2.1 保留能力

- 保留现有 Agent UI、Runtime、Thread、Message、Responses API、Function Calling、用户/公司上下文、Mapping 和 Skill。
- 保留 `search_records` 的 sample/local 查询、当前用户 ORM 权限、多层 Many2one 标量投影、完整结果集物化及直接模型 View 能力。
- 保留 `wd.agent.result.set` Header、`wd.agent.result.row` Typed Row、32 个逻辑列、owner/run 隔离、内部写入权限、30 天有效期、资源登记和清理机制。
- 保留 `create_view` 的直接业务模型、旧 Recordset 引用和单个持久化 `result_ref` 调用兼容性。

### 2.2 Local Data Workspace 扩展

- `transform_result` 支持单个操作或多个有序操作；操作和顺序由 LLM 明确提供，本地逐项按序执行。现有 calculate 增加显式 `coalesce` 和类型化常量列；其他数值运算仍默认 Null 传播。
- 一次变换调用只物化最终结果集；调用中的中间结果仅作为本地内存态，不建立中间 Header/Typed Row。
- 操作集合包括日期提取/计算、Union、Join、分组聚合、现有数值计算、筛选和排序。
- LLM 可在同一调用中引用多个已存在结果集并按任务组合；每个输出结果集仍为独立 Result Set。
- 保留 32 逻辑列容量，不动态创建 Model/Field，不更新 Registry。
- 不设人为固定数据行数上限。大数据处理采用 ORM 分批读取、适用时使用 ORM 聚合及 Python 基础数据结构；运行内存随哈希 Join、聚合键和全局排序需要变化。

## 3. 设计原则

1. LLM 负责任务理解、结果结构及操作内容和顺序；Odoo 不生成计划、不重排操作、不猜测缺失业务条件。
2. 保持单一当前工作集按 `operations` 线性顺序变化；不支持分支执行、命名中间工作集或依赖管理机制。
3. Odoo ORM 在当前用户权限内读取源数据和结果行；优先复用 `search/read`、Recordset、`read_group/_read_group`。ORM 聚合不适用时用 Python 标准数据结构。
4. 不新增独立数据处理引擎、通用 DSL 解析器、执行计划生成器、聚合优化器、工作流引擎或任意 Python 执行能力。
5. 不修改源业务模型，不使用原始 SQL、DuckDB、Pandas 或其他数据处理引擎。
6. 保留当前权限隔离、快照语义、Header 资源登记、TTL 和清理；不增加业务结果验证门禁。
7. 单次变换失败只回滚该次新输出；输入结果集不可变。
8. 工具返回引用、Schema、记录数、操作摘要、耗时及技术错误，不返回业务行或 ID 清单。

## 4. 数据与操作语义

### 4.1 日期

- Date 不带时区。Datetime 采用 Odoo UTC 存储语义。
- Datetime 日期部分、日期粒度和日期分组默认按当前用户有效 Odoo 时区处理；操作可提供有效 IANA 时区覆盖。无有效时区时按 UTC。
- 支持年、季度、月、日、星期、ISO 周年/周、`YYYY-MM`、粒度起始日、加减整数日及日历日差。星期按 ISO-8601 周一=1 至周日=7；季度按自然年每三个月划分。月份/季度/年份起始输出 Date；`YYYY-MM` 输出 Char。日期差按左操作数本地日历日期减右操作数计算。
- Date/Datetime 结果不得进行隐式舍入或其他时区变换。

### 4.2 Union

- 多个输入按逻辑列 key 对齐；key 必须唯一，类型必须兼容。不得隐式类型转换、单位或币种转换。
- 默认 all/append 语义，保留重复行；可选择按所有输出列 distinct。Distinct 的 Null 与 Null 视为相同。

### 4.3 Join

- 支持 inner、left、right、full 等值 Join；一个或多个键。暂不支持 cross join、非等值或任意表达式 Join。
- 重复键按多重集合语义产生所有匹配组合。一侧重复 N 条、另一侧重复 M 条时输出 N×M 匹配行。
- Null Join 键不匹配任何行，包括另一侧 Null；外连接未匹配一侧的列为 Null。
- Join 输出列及其来源侧由 LLM 明确映射，输出列 key 唯一，类型跟随来源列。

### 4.4 分组与聚合

- Null 分组键构成同一分组。
- 聚合支持 count rows、count non-null、count distinct、sum、min、max、avg。Count 可用于任意类型；sum/avg 仅用于数值列；min/max 用于同类型可排序列。Count distinct 不计 Null；其他聚合忽略 Null。
- 一组中的聚合输入全 Null 时聚合结果为 Null。空输入分组产生零组；不带分组键的全局聚合返回单行，Count 为 0，其余聚合为 Null。
- Avg 输出 Float；整数结果超出 Odoo Integer 范围时报技术错误。浮点按现有存储精度，不进行隐式舍入。

### 4.5 现有数值、筛选、排序及 Null

- 四则运算保留现有规则：Null 传播、不作 Null-to-zero、不做单位/币种转换；除零及非有限结果返回技术错误。只有 LLM 明确使用 `coalesce` 时才按参数顺序取第一个非 Null 值；所有参数均 Null 时结果仍为 Null。
- Calculate 可声明类型化常量列，类型与值必须显式匹配；支持 `char|integer|float|date|datetime|boolean` 常量及 typed Null，不执行字符串到数值等隐式转换。
- 筛选按现有结果 Domain 语义执行。多字段排序按指定顺序稳定排序，排序相同则保留当前工作集顺序；Null 在升序、降序中均排在非 Null 之后。
- 计算/投影产生的 Null 使用现有 Null-preserving 数值槽，保持 Null 与数值 0 可区分。

## 5. 权限、快照与资源管理

保留 SRS v0.4 第 4 节的物理结构和权限语义：Header 与 Row 不建立数据库外键；使用 Integer、Char、Json 保存逻辑引用；Typed Row 直接保存 `owner_id`；`_log_access=False`；用户只读且按 owner 隔离；运行时仅窄范围写入内部模型；Header 是统一登记表；结果及关联 Action/View 共用 30 天 TTL，由现有 Scheduled Action 清理。

组合输入必须逐个通过当前 owner、Run、有效期及公司上下文检查；不得因 Join/Union 扩大可读数据范围。所有业务读取与结果集读取使用当前用户 ORM，不以 sudo 绕过 ACL/Record Rules。

## 6. 功能需求

| 编号 | 需求 |
|---|---|
| FR-01 | Agent 可使用现有 `search_records` 在当前用户 ORM 权限内创建完整本地输入结果集。 |
| FR-02 | `transform_result` 接受一个或多个同 Run 的 `input_refs` 和 `operations` 数组；单元素表示单操作，多元素按数组顺序执行。 |
| FR-03 | 一次 `transform_result` 只创建一个最终 Header/Typed Row；输入不变，中间步骤不持久化。 |
| FR-04 | 支持日期派生、日期运算、Union、Join、分组聚合，以及现有数值计算、显式 coalesce、类型化常量列、筛选和多字段排序。 |
| FR-05 | Union/Join/聚合和日期操作遵守本 SRS 第 4 节的数据语义。 |
| FR-06 | 对可直接作用于 Typed Row 静态字段槽的聚合优先复用 ORM `read_group/_read_group`；复合变换使用 Python 基础数据结构。 |
| FR-07 | 完整结果行和 ID 列表不得进入模型上下文。工具只返回结果引用、Schema、数量、技术摘要和错误。 |
| FR-08 | 结果列最多 32 个，使用现有 Header/Typed Row；不动态创建 Model/Field，不使用外键。 |
| FR-09 | 多输入逐一校验 owner、Run、TTL 和兼容公司上下文；结果行与资源沿用现有用户隔离和生命周期。 |
| FR-10 | 旧 `transform_result`、`search_records`、直接模型 View、`result_ref` View 及 Recordset `result_refs` 调用保持兼容。 |
| FR-11 | 技术错误结构化、准确且不包含业务行值或敏感凭据；不进行业务结果正确性核对。 |

## 7. 测试和集成验收

### 7.1 中间 CC

中间 CC 使用自动化组件测试和 Odoo 集成测试，覆盖：单操作与多步按序执行；一次调用仅物化一个最终结果；各种日期转换、DST/时区及 Date/Datetime 边界；Union Schema 对齐及 all/distinct；四类 Join、重复键及 Null；Null 分组、聚合输入 Null/空集和整数溢出；`read_group/_read_group` 适用路径及 Python 组合路径；筛选/四则/排序与旧接口回归；多输入 owner/run/company/TTL 拒绝；完整数据分批、无固定总量截断；无完整行/ID 返回；失败回滚；View、权限和清理保持兼容。

测试不得把 PVT-08 期望记录集合或业务答案做成 Runtime Oracle。

### 7.2 最终集成 CC

最后一个集成 CC 在中间 CC 通过后，以真实 `odoo18e_llm`、GPT-6 Luna、当前 Runtime、Mapping/Skill、真实浏览器执行 PVT-08 第二轮。按 AGENTS.md 规范只提交一次，不给技术提示、不人工干预、不重试、不切模型；逐次记录 Responses/Function Calling、Token、耗时、数据读取和本地结果量，输出 List View 链接及完整报告。业务数据正确性由用户判断。

## 8. 明确不在范围内

独立报表/数据引擎、SQL/Pandas/DuckDB、任意代码执行、DSL 解析器、任务规划器、执行计划生成器、工作流引擎、业务验证器、Oracle 门禁、源业务模型变更、Pivot、Graph、Excel、Office、Hosted Code Interpreter、额外持久化结果模型和动态 Registry 管理均不在本版范围。

## 9. 版本关系

SRS v0.4 继续作为现有功能及 CC-01～CC-03 的验收依据。本 v0.5 于 2026-12-08 批准冻结，作为 CC-04 起 Local Data Workspace 扩展的需求基线；不回溯改变已完成 CC 的验收记录。
