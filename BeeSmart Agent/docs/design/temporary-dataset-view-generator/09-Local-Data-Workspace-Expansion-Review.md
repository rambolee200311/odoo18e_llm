# Local Data Workspace 能力扩展：源码审查与最小技术方案

**状态：** 源码审查/方案草案，待评审；不是 TDD 或实施计划。  
**范围：** 只读检查当前 `wd_agent` 的 ORM 查询、本地结果集、结果变换、权限和清理实现。未修改代码、Prompt、Mapping、Skill 或 Tool Schema；未重新执行 PVT-08，未进入 PVT-09。

## 1. 结论摘要

当前 Local Data Workspace 不是独立的查询/报表引擎。它由 Agent Runtime 中的运行期引用、`wd.agent.result.set` Header、`wd.agent.result.row` Typed Row、`search_records(result_mode="local")`、`transform_result` 和 `create_view(result_ref)` 组成。该结构已能将完整 ORM 结果投影到本地临时表、追加基础数值计算、筛选、排序及交付原生 List View；多次调用可以建立多个独立结果集。

主要缺口在变换表达能力：`transform_result` 当前只有一个输入 `result_ref`，仅支持筛选、基础四则计算和多字段排序；日期转换、分组聚合、Union 和跨结果集 Join 没有实现。`create_view(result_refs)` 是兼容旧 Recordset 路径的同模型记录集合并/去重，不是对 Typed Row 结果集进行 Union 或 Join。

最小扩展建议是保留存储模型和现有工具，用一个受限的声明式 `transform_result` 操作接口扩展本地变换：每次由 LLM 指定一个操作和一个或多个输入 `result_ref`；Odoo 以 ORM 分批读取、用 Python 基础数据结构执行、再写成新的 Header/Typed Rows。LLM 自己组合多次 Function Calling 并决定中间结果集顺序。本地只执行请求的单一变换，不规划后续任务，不验证业务结果。

## 2. 当前源码实现

### 2.1 查询及运行期引用

- 每次 Runtime 执行初始化独立的 `local_results` 字典：[`agent_runtime.py:179`](../../../wd_agent/models/agent_runtime.py)。无 `columns` 的旧 `result_mode="local"` / `result_field` 路径把 ORM Recordset 放进该字典，引用只在当前 Python Run 存活；多层关系用 `mapped()` 取目标 Recordset。
- 声明 `columns` 后，`search_records` 转入 `_materialize_projection`：以当前用户 ORM 按稳定排序分页读取源模型（每页 `_PAGE_SIZE=500`），沿 Many2one 路径读取标量值或执行受限数值表达式，完整写入持久化 Typed Rows。工具仅返回 `result_ref`、模型、Schema、行数、批次数及耗时，没有完整业务行或 ID 列表。[`agent_runtime.py:563–709`](../../../wd_agent/models/agent_runtime.py)
- 逻辑 Schema 最多 32 列；源字段路径支持多层 Many2one 和标量字段，不支持 One2many/Many2many 扇出。当前可用槽类型为 Char、Integer、Float、Date、Datetime、Boolean。[`agent_runtime.py:711–817`](../../../wd_agent/models/agent_runtime.py)

### 2.2 Typed Row 与变换

- `wd.agent.result.set` 保存不透明 `result_ref`、`owner_id`、`run_key`、公司上下文、Schema、行数、资源引用及 30 天有效期；`wd.agent.result.row` 直接保存整数 `result_set_id`、`owner_id`、`sequence` 和 32 个静态 Typed Slot。两个模型均 `_log_access=False`，逻辑关联用 Integer/Char/Json 保存，不使用 ORM 关系字段或数据库外键。[`result_set.py:50–64`](../../../wd_agent/models/result_set.py)、[`result_set.py:277–294`](../../../wd_agent/models/result_set.py)
- `_transform_result` 只接收一个 `result_ref`，从其 Schema 读取列，在本地执行可选 Domain 筛选、追加计算和多字段排序，然后创建独立的新 Header/Rows；输入集不变。计算仅允许之前的 Integer/Float 列或常量作为 `+ - * /` 操作数，不使用 `eval`。Null 传播、除零和非有限数有明确处理。[`agent_runtime.py:848–895`](../../../wd_agent/models/agent_runtime.py)、[`agent_runtime.py:922–1093`](../../../wd_agent/models/agent_runtime.py)
- 当前没有日期提取/日期运算函数；Date/Datetime 只能作为投影列保存。计算表达式仅接受数值列，无法生成月份键。
- 当前没有 Typed Row 的分组、聚合、Union 或 Join 路径。`transform_result` 的 Function Schema 也只声明 `result_ref`、`filter_domain`、`calculations` 和 `order_by`。[`agent_runtime.py:440–465`](../../../wd_agent/models/agent_runtime.py)

### 2.3 多结果集与视图交付

- 同一 Run 可以多次调用 `search_records` 或 `transform_result`，每次得到新的 Header/`result_ref`；后续可分别创建多个结果视图。
- `create_view(result_ref=...)` 只接受一个持久化 Typed Row 结果集，使用 Header Domain 建原生 List/Search View。[`agent_runtime.py:1120–1143`](../../../wd_agent/models/agent_runtime.py)、[`view_generator.py:157–250`](../../../wd_agent/models/view_generator.py)
- 另有 `create_view(result_refs=[...])` 兼容路径：它从运行期 `local_results` 取 Recordset，要求全部 Recordset 属于同一目标模型和当前用户，再用 Recordset 并集 `|` 合并/去重、再按 Domain 查询。它不读取持久化 Header/Typed Row，也不支持跨模型行关联、按键 Join 或列 Schema 对齐。[`agent_runtime.py:1144–1184`](../../../wd_agent/models/agent_runtime.py)

## 3. 权限、隔离及生命周期复用点

- 源数据读取使用当前用户 ORM，不通过 `sudo` 绕过业务 ACL/Record Rules。`search_records` 的本地投影读取关系路径时使用当前环境；已物化结果变换也以当前用户读取 Row。
- 临时模型用户只有只读 ACL；Header 和 Row 都有 `owner_id = user.id` Record Rule。内部 Header/Row 写入使用 `sudo()`，但 Header 创建时从服务端环境写入 owner、Run、公司和 TTL；解析 `result_ref` 时验证 owner、Run 和过期时间。[`result_set.py:71–115`](../../../wd_agent/models/result_set.py)、[`wd_agent_rules.xml:15–25`](../../../wd_agent/security/wd_agent_rules.xml)、[`ir.model.access.csv:4–5`](../../../wd_agent/security/ir.model.access.csv)
- 每日 Scheduled Action 调用统一 Header 清理。清理器根据 Header Json 登记的资源列表逐项核验并清理 Action/View、Rows、Header 和无引用用户组，不依赖外键级联。[`result_set.py:154–249`](../../../wd_agent/models/result_set.py)、[`view_generator_cron.xml:3–12`](../../../wd_agent/data/view_generator_cron.xml)
- 新操作应复用这套输入 Header 校验、Row owner 规则、当前 Run 绑定、当前公司上下文、失败 savepoint 和 Header 有效期。不需要新建结果表或为中间步骤创建独立生命周期。

## 4. PVT-08 第一轮证据与能力缺口

PVT-08 第一轮的 Runtime 证据显示：首个请求已包含 Inbound/Outbound Mapping 和相应 Skill；Agent 仍连续两次调用 `discover_models`，两次都返回空，没有使用 `describe_model`、`search_records`、`transform_result` 或 `create_view`。结果没有业务数据读取或 View 链接。见 [PVT-08 第一轮报告](../../../prototype/evidence/PVT_20261208/PVT-08-Monthly-Inbound-Outbound-Product-Stats/gpt-6-luna/cc03-run-01/report.md) 与 [Runtime Trace](../../../prototype/evidence/PVT_20261208/PVT-08-Monthly-Inbound-Outbound-Product-Stats/gpt-6-luna/cc03-run-01/runtime-trace.json)。

需区分两层原因：当前工具确实不能完成跨来源集合运算、月份派生和分组聚合；同时本轮模型没有按已提供 Mapping/Skill 直接探索已知模型，也没有进入数据工具阶段。因此，PVT-08 说明了通用工具能力缺口和一次不充分的模型探索，但没有验证本地聚合实现质量，也不能归因于具体 ORM 字段或数据问题。

## 5. 最小技术方案

### 5.1 保持的组件边界

1. `search_records(result_mode="local")` 继续负责：按当前用户权限查询一个 Odoo 源模型、读取完整 ORM 记录、投影标量字段/关联路径、生成基础数值计算列，并物化为一个 Header/Typed Row 集。
2. `transform_result` 继续是唯一的本地数据变换 Function。扩展为接收一个受限 `operation` 描述及 `input_refs`；旧的 `result_ref`、筛选、计算、排序参数保持兼容。
3. 一次 `transform_result` 调用执行一个确定的变换并输出一个新 `result_ref`。LLM 可通过连续 Function Calling 建立多个中间结果，并自行决定下一步和使用哪些结果。工具不自动规划、自动发现业务步骤或自动拼接调用链。
4. `create_view(result_ref)` 保持只读展示入口，不承担 Join、计算、聚合或正确性核验。Header/Typed Row、Action/View 登记、owner 隔离和 30 天清理继续复用。

### 5.2 第一版操作集合建议

通过同一个受限操作分派器提供以下原语；具体 JSON 结构留待评审后在 TDD 冻结：

| 操作 | 最小通用语义 | 本地实现复用 |
|---|---|---|
| 日期派生/计算 | 从 Date/Datetime 提取 year、month、day 或 year-month；有限日期运算如加天数、日期差。DateTime 的时区口径必须显式定义。 | 复用 Typed Date/Datetime 槽和逻辑列 Schema；增加封闭的日期函数，不接受用户 Python 表达式。 |
| Union | 多个输入按显式列映射对齐后追加行；默认保留重复行，除非后续需求明确要求去重。 | 复用 Header/Row 读取、类型槽和分批写入。 |
| Join | 两个输入按一组显式等值键关联；最小支持 inner/left。N 个来源通过后续调用组合，不引入数据库连接。 | Python 字典/哈希索引；分批扫描一个输入，按键匹配另一个输入，并创建新 Typed Rows。 |
| 分组聚合 | 指定分组逻辑列及 count/sum 等基础聚合，产生新的分组粒度 Schema/结果集。 | Python 字典维护分组键及聚合状态；现有 ORM 分页读取、Typed Slot 和批量写入。 |
| 数值计算 | 保留当前四则运算，在日期派生、Join、Union、聚合后继续引用数值列计算。 | 复用 `_validate_expression`、`_evaluate_expression`、Null-preserving Integer/Float 槽。 |
| 筛选/排序 | 保留现有 Domain 筛选及多字段排序。 | 复用当前 `transform_result` 与 ORM Typed Row 查询。 |

这足以表达多来源查询的通用处理链：多个 ORM 查询各自得到本地结果；LLM 选择日期派生、集合合并/关联和聚合顺序；最后对输出结果做数值计算并调用现有 `create_view`。这是组件组合能力，不是针对 PVT-08 的硬编码流程。

### 5.3 运行与数据保护要求

- 所有新操作只读 Typed Rows，并通过现有内部写入方法创建新 Header/Rows；输入结果集不可变。每次输出沿用当前 owner 和 run_key，限定当前 Run 的 `result_ref`，保留公司权限上下文，并由 Header TTL 统一清理。
- 使用 Odoo ORM `search/read/create` 和 Python 标准数据结构，处理已有结果时分页读取、分批写入。不要用 SQL、Pandas、DuckDB、`eval` 或任意 Python 代码执行。
- 不设置人为总行数上限。Hash Join 至少需在本地构建一侧索引；分组需持有聚合状态，其内存成本随键基数变化。实现应避免无必要的整集 Python 列表复制；具体内存表现留待组件级验证，不用固定行数限制替代处理。
- 工具只向模型返回新 `result_ref`、Schema、行数、批次数、耗时和结构化技术错误；不返回行值或 ID 清单。Join/Union/聚合发生异常时回滚本次新结果集，不修改已有输入。
- 仅做字段类型、操作参数、Schema、引用权限、结果物化等技术检查；不增加业务正确性 Oracle 或结果门禁。

## 6. 现有能力复用分析

| 现有组件 | 直接复用内容 | 需要扩展的点 |
|---|---|---|
| `search_records` local | 当前用户 ORM、完整分批查询、Many2one 标量投影、列 Schema、本地物化 | 保持其职责为源数据抽取；不加入业务聚合引擎 |
| `transform_result` | Header/Row 解析、结果筛选、计算表达式、稳定排序、新结果生成、结构化错误 | 增加多输入解析和日期/Union/Join/Group 操作分派 |
| Header + Typed Row | 32 逻辑列、类型槽、Null/0 区分、运行期引用、行数与资源登记 | 无需新模型；若未来需要新 Date/Datetime 派生类型，检查现有静态槽是否足够 |
| ORM Recordset / Python | Odoo 当前权限读取、Recordset 分批遍历、Python 映射/字典/聚合状态 | 用受限的可序列化操作参数表达，不把 Python 源码交给执行器 |
| `create_view(result_ref)` | 结果 Schema 到原生 List/Search View 的绑定、链接、owner 组 | 无需增加聚合/Join 职责 |
| 生命周期/权限 | Owner Rule、Run 校验、30 天 TTL、Header 统一清理及 Json 资源登记 | 对多输入逐个验证 ref，并阻止结果操作扩大 company/owner 范围 |

## 7. 待评审时确定的语义

- Datetime 按 UTC、用户时区还是显式时区提取月份；日期边界和日期差输出类型。
- Join 的空键匹配、重复键导致的一对多/多对多行数语义，以及是否限制 Join 类型为 inner/left。
- Union 的 Schema 类型兼容和重复行保留口径。
- `count` 是行数还是非空值计数；聚合输入全 Null/空集时结果是 Null 还是 0。
- 聚合与 Float 槽的累加精度、是否保留输入类型；不作隐式舍入、单位或币种转换。
- 大 Group Cardinality 和 Hash Join 建索引对 Odoo Worker 内存的影响；用代表性组件测试测量，不预设人为行数门槛。

上述问题待方案评审后进入 TDD，不在本轮冻结为实施契约。
