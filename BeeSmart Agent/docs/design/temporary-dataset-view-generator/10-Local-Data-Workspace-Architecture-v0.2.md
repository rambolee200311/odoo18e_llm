# Local Data Workspace 能力扩展总体技术方案

| 项目 | 内容 |
|---|---|
| 状态 | 已批准并冻结（2026-12-08）；不代表实施授权 |
| 版本 | v0.2 |
| 日期 | 2026-12-08 |
| 模块 | `wd_agent`，Odoo 18 CE |
| 依据 | SRS v0.5、源码审查报告 09、PVT-08 第一轮证据；评审通过日期 2026-12-08 |

## 1. 目标与边界

让 LLM 通过现有 `search_records` 创建本地源结果集，再通过一次 `transform_result` 调用指定一个或多个有序数据操作。本地按所给顺序执行，最终只创建一个新的持久化 Result Set；调用中间态不逐步创建 Header/Typed Row。单操作和多操作均使用同一个 Function。

本方案增加日期处理、Union、Join、分组聚合，并保留数值计算、筛选和排序。Odoo 负责权限内的 ORM 读取、确定性运算、最终结果保存和 List View 展示；LLM 决定操作内容及顺序。本地不规划、改写或验证业务处理链。

不增加数据库外键、临时结果模型、独立数据引擎、DSL 解析器、执行计划生成器、工作流引擎或业务验证门禁。不使用 SQL、DuckDB、Pandas、`eval` 或任意 Python。旧工具参数和调用路径保持兼容。

## 2. 现状基线

当前 Workspace 由 Runtime 运行期 `result_ref`、`wd.agent.result.set` Header、`wd.agent.result.row` Typed Row、`search_records(result_mode="local")`、`transform_result` 及 `create_view(result_ref)` 组成。现有结果集具备 32 个逻辑列槽、Null-preserving 数值槽、owner/run 隔离、Header 统一资源登记及 30 天 TTL。

当前 `transform_result` 每次只接收一个结果引用，能筛选、追加基础四则计算列及排序，并创建一个新结果集。它不能按 Date/Datetime 派生日期，不能对 Typed Row 做 Union、Join 或分组聚合。`create_view(result_refs)` 的旧路径仅对同模型 ORM Recordset 做并集去重，不等同于 Typed Row 联接。

PVT-08 第一轮没有进入 `search_records`、`transform_result` 或 `create_view` 阶段。因此本轮失败既体现通用处理工具缺口，也包含 Agent 未开始数据探索的情况；不能据此断言扩展后的数据运算已被验证。

## 3. 组件结构与调用边界

```mermaid
flowchart LR
  A[LLM: 选择结果引用及有序操作] --> B[search_records: 当前用户 ORM 查询/投影]
  B --> C[Header + Typed Row: 源结果集]
  C --> D[transform_result: 固定操作处理器，按请求顺序执行]
  C -. 其他输入引用 .-> D
  D --> E[Python/ORM 中间态，不写临时 Header/Row]
  E --> F[最终 Header + Typed Row]
  F --> G[create_view: Odoo 原生 List View]
  D --> H[LLM 仅接收引用、Schema、数量和技术摘要]
```

- `search_records` 继续通过当前用户 ORM 查询源模型并物化一个或多个输入结果集；完整业务行和 ID 不进入模型上下文。
- `transform_result` 可接收一个或多个同一 Run 的输入 `result_ref`。`operations` 是固定 Function Schema 中的操作对象数组；数组长度为 1 即单操作，长度大于 1 即有序组合。
- `input_refs[0]` 是当前工作集。其他引用仅供 Union/Join 等明确引用。每个操作的输出成为本次调用的下一个当前工作集；不创建可被模型读取的中间引用。
- 处理模式始终为单一工作集线性执行；不创建分支、命名中间工作集或依赖管理机制。
- 工具严格按数组顺序运行，不重排、插入、删除或自动选择业务步骤。操作只由固定 `op` 分支和对应参数处理器执行；不是通用表达式语言或执行计划。
- 一个调用只物化最终结果，输出一个新的 `result_ref`。输入结果不可变。失败时回滚本次最终输出，不保留半成品。
- 需要多个彼此独立的最终结果时，LLM 可分别调用现有 Function；每个调用仍遵守上述单输出语义。

## 4. 复用与执行方式

### 4.1 直接复用

| 组件 | 复用 | 扩展 |
|---|---|---|
| `search_records(local)` | 当前用户 ORM、字段权限、多层 Many2one 投影、完整分批读取、32 列 Schema | 不将分组/Join 逻辑塞入源查询工具 |
| `transform_result` | 引用校验、Schema、Null-preserving 数值运算、筛选、排序、savepoint、结构化错误 | 接受 `input_refs` 与有序 `operations`；加入日期/Union/Join/聚合及显式 coalesce/常量列 |
| Header + Typed Row | 所有权、Run、公司上下文、物理类型槽、批量写入、TTL | 不新增物理模型或槽位；结果 Schema 继续最多 32 列 |
| Odoo ORM | `search/read`、Recordset 遍历及访问控制 | 适用时用 `read_group` / `_read_group` 聚合已有静态列槽 |
| Python 标准库 | 日期、流式映射、稳定排序、哈希索引、聚合状态 | 不执行模型提供的 Python 源码 |
| View Generator | 单个最终 `result_ref` 到原生 List View/Action 的交付 | 保持展示职责，不做计算或正确性核验 |
| 资源清理 | owner Record Rule、Header 登记、30 天 TTL、每日清理 | 新操作输出继续登记到同一 Header 机制 |

### 4.2 ORM 与 Python 的使用边界

1. 源业务读取和权限判断始终由当前用户环境下的 Odoo ORM 完成。
2. 已物化输入通过 `wd.agent.result.row` ORM 分批读取；输出只在全部操作成功后通过现有内部写入路径分批创建。
3. Group 操作优先复用 ORM：当前工作集仍是持久化 Typed Row 且请求列可直接映射到静态槽时，使用 ORM `read_group` / `_read_group`；否则直接使用 Python 字典维护分组键及聚合状态。仅有此简单适用判断，不生成策略/计划，也不建设聚合优化器。
4. ORM 路径通过 Schema 将逻辑列键映射到物理槽，并遵守当前环境访问检查；Python 路径处理前序派生、Union 或 Join 后的工作集。两种路径都不在操作之间创建临时结果集。
5. Union 通过输入 Recordset/分页读取器顺序遍历；Join 通过 Python 哈希索引；行级计算和过滤采用迭代处理。需要全局排序或高基数 Join/Group 时，内存随输入/键基数增加；不设置固定总行数截断。中间 CC 测量这些操作的实际资源占用，不增加业务门禁。
6. 实现只调用 ORM 公共接口和 Python 标准数据结构；不得写原始 SQL，即便 ORM 聚合最终由 Odoo/PostgreSQL 执行。

## 5. 操作集合及普通语义

单个操作即可调用；数组中多个操作完全按 LLM 给出的顺序执行。列引用均为逻辑 Schema `key`，操作参数不能带任意 Python 表达式。

| 操作 | 语义 |
|---|---|
| `date_calculate` | 从 Date/Datetime 派生 year、quarter、month、day、weekday、ISO week-year/week、year-month；计算日期起始粒度、加/减天数及日差。输出类型由操作明确给出。 |
| `union` | 将当前工作集与一个或多个输入按列 key 对齐后追加。默认 `all` 保留重复行；`distinct` 按全部输出列去重。 |
| `join` | 按一个或多个等值键关联当前工作集和指定输入。支持 inner、left、right、full。重复键按多重集合语义展开成全部匹配组合。 |
| `group_aggregate` | 按一个或多个逻辑列分组；支持 count rows、count non-null、count distinct、sum、min、max、avg。 |
| `calculate` | 保留 add、subtract、multiply、divide；增加显式 coalesce 及类型化常量列。算术默认 Null 传播。 |
| `filter` | 使用现有 Domain 语义筛选当前工作集。 |
| `sort` | 按一个或多个逻辑列稳定排序；平局时保留当前输入顺序。 |

### 5.1 Union

- 所有输入必须能按逻辑列 key 对齐；相同 key 必须有兼容数据类型。未对齐或不兼容时返回 Schema 技术错误，不隐式猜测映射或转换类型。
- `all` 是默认模式，完整保留重复行。`distinct` 按输出 Schema 的全部列去重；Null 在去重键比较中彼此相等。
- Union 不对数值执行单位/币种转换，不做舍入。输出列名、标题、类型由操作 Schema 明确指定。

### 5.2 Join

- Join 条件只支持一个或多个等值键；不支持任意谓词、cross join 或自由表达式。
- 支持 inner/left/right/full。匹配键类型必须兼容。若两侧某个键为 Null，该行不与另一侧 Null 键匹配；外连接未匹配一侧的输出列写 Null。
- 一侧键有 N 条、另一侧同键有 M 条时，匹配输出 N×M 行；不按键去重。
- 输出列投影由操作明确列出来源侧及逻辑列 key。输出 key 必须唯一；字段类型保持来源类型，除非使用独立的明确计算操作。

### 5.3 分组与聚合

- Null 分组键归入同一组。
- `count_rows` 计行数；`count(column)` 计非 Null 值；`count_distinct(column)` 忽略 Null 并统计不同非 Null 值。Count 可用于任意类型。
- `sum/avg` 仅用于数值列；`min/max` 用于同类型可排序列；这些聚合忽略 Null。某组输入全为 Null 时结果为 Null。空输入的分组聚合产生零行；无 group key 的全局聚合仍产生一行：计数为 0，sum/min/max/avg 为 Null。
- 整数运算保留整数类型；超过 Odoo Integer 可存储范围时返回技术错误。Avg 为 Float。Float 运算保留既有精度策略，不隐式舍入。
- 聚合不进行单位、币种或业务口径转换。聚合结果只表示指定输入值的数学聚合。

### 5.4 日期、Null、错误

- Date 是无时区日历日期。Datetime 存储为 Odoo UTC 值；派生本地日期部分、日期粒度和分组时，默认使用当前 Odoo 用户的有效 `context['tz']`/用户时区；操作可提供有效 IANA 时区覆盖。未设置有效时区时使用 UTC。相同输入和时区得到确定结果。
- 星期按 ISO-8601 周一=1 至周日=7；ISO 周与 ISO 周年共同表达跨年周。季度按自然年每三个月划分。Date 加/减整数天及日期差按日历日计算；日期差为左值本地日历日期减右值本地日历日期。Datetime 加/减天按指定时区的日历日计算后转换回 UTC；遇到 DST 导致的本地时间歧义或不存在时刻时返回技术错误，不静默猜测。Month/quarter/year 的粒度起始返回 Date（月初/季初/年初）。`year_month` 输出 ISO `YYYY-MM` Char。
- 数值 Null 在既有算术中传播；比较 Null 只遵循现有 Domain 规则。Join Null 键不匹配。输出无值写入已有 Null-preserving slot。
- Calculate 可显式使用 `coalesce` 按参数顺序取首个非 Null 值；全部为 Null 时仍为 Null。类型化常量列必须声明类型和值，并支持同类型 Null。除此之外不改变四则运算的默认 Null 传播。
- 无效 ref、字段 key、类型不兼容、未知时区、除零、数值溢出或 ORM 错误均产生结构化技术错误；不返回业务行值。输出在 savepoint 内原子提交。

## 6. 权限、隔离与生命周期

- 所有输入 `result_ref` 必须属于当前用户、当前 Run，未过期，且公司上下文兼容。每个引用均独立验证；不得用一个有效 ref 提升其他 ref 的读取范围。
- 业务查询、临时行读取及 `_read_group` 均使用当前用户 ORM 环境，不对业务数据 `sudo`。
- 运行时仅通过现有受限内部写权限创建最终 Header/Rows，并沿用直接 `owner_id` Record Rule、只读用户 ACL、Header 资源登记、30 天 TTL 和每日清理。
- 新 Header 的 owner/run/company 由 Runtime 当前上下文产生；`operations` 不得设置这些字段。
- 最终结果只向 LLM 返回 `result_ref`、Schema、行数、批次/操作摘要和耗时。不得返回完整数据行、完整 ID 列表、样本行或业务值。

## 7. 兼容策略

- `transform_result(result_ref, filter_domain, calculations, order_by)` 旧参数保持原有语义；`operations` 未提供时沿用兼容分支。
- 新组合模式使用 `input_refs` 与 `operations`。两种模式同时出现时返回参数冲突技术错误，不猜测优先级。
- `search_records` 的 sample/local 两种模式及其参数保持兼容。
- 直接模型 `create_view(model, ...)` 与 `create_view(result_ref, ...)` 保持兼容；`create_view(result_refs=[...])` 旧 ORM Recordset 并集路径不改变。

## 8. 交付与验收

中间 CC 以组件自动化测试和 Odoo 集成测试验证操作语义、按序执行、单次最终物化、ORM 权限、旧接口、Null/type/error、Header 生命周期和完整数据处理。最终集成 CC 使用真实 `odoo18e_llm`、GPT-6 Luna、当前 Runtime、Mapping/Skill 和真实 Odoo UI 执行 PVT-08 第二轮，由用户判断业务结果。

测试只验证工具与产品的技术行为，不把任务期望数据集转成 Runtime Oracle 或业务正确性门禁。本方案及其 SRS/TDD/实施计划通过评审后，才据此制定并执行 CC。
