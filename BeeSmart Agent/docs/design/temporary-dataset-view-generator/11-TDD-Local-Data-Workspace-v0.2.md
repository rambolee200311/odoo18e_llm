# TDD：Local Data Workspace 组合变换

| 项目 | 内容 |
|---|---|
| 状态 | 已批准并冻结（2026-12-08）；不授权代码修改、模块升级或 PVT |
| 版本 | v0.2 |
| 模块 | `wd_agent`，Odoo 18 CE |
| 需求基线 | SRS-BeeSmart-Agent v0.5、总体方案 v0.2；均已批准并冻结 |
| 既有基线 | SRS v0.4 与 CC-01～CC-03 已冻结内容保持不变 |

## 1. 设计约束

- 扩展现有 `transform_result`，不新增每种运算一个独立 Function。
- Function 接受固定结构的 `input_refs` 与 `operations` 数组。单操作是长度为 1 的数组；多操作按给定顺序运行。
- 本地逐项执行固定操作处理器，不生成、优化或重排执行计划，不解析任意 DSL/表达式语言。
- 一次调用最终只创建一个 Header 和对应 Typed Rows。变换中间态不写临时表；输入 Header/Rows 不修改。
- 复用 `search_records`、Header/Typed Row、`create_view`、owner/run/TTL/清理。无 SQL、Pandas、DuckDB、任意 Python 执行或源模型修改。
- 保留全部旧工具调用兼容性；参数冲突明确报错，不做猜测性转换。

## 2. `transform_result` 工具契约

### 2.1 新组合模式

```json
{
  "input_refs": ["ref_monthly_inbound", "ref_monthly_outbound"],
  "operations": [
    {
      "op": "join",
      "right_input": 1,
      "type": "full",
      "keys": [
        {"left": "month", "right": "month"},
        {"left": "product_key", "right": "product_key"}
      ],
      "columns": [
        {"key": "month_in", "label": "入库月份", "type": "char", "side": "left", "source": "month"},
        {"key": "product_in", "label": "入库产品", "type": "integer", "side": "left", "source": "product_key"},
        {"key": "in_qty", "label": "入库数量", "type": "float", "side": "left", "source": "in_qty"},
        {"key": "month_out", "label": "出库月份", "type": "char", "side": "right", "source": "month"},
        {"key": "product_out", "label": "出库产品", "type": "integer", "side": "right", "source": "product_key"},
        {"key": "out_qty", "label": "出库数量", "type": "float", "side": "right", "source": "out_qty"}
      ]
    },
    {"op": "calculate", "columns": [
      {"key": "zero_qty", "label": "零数量", "type": "float",
       "expression": {"op": "constant", "value": {"type": "float", "value": 0.0}}},
      {"key": "month", "label": "月份", "type": "char",
       "expression": {"op": "coalesce", "values": [{"column": "month_in"}, {"column": "month_out"}]}},
      {"key": "product_key", "label": "产品", "type": "integer",
       "expression": {"op": "coalesce", "values": [{"column": "product_in"}, {"column": "product_out"}]}},
      {"key": "inbound_qty", "label": "入库数量", "type": "float",
       "expression": {"op": "coalesce", "values": [{"column": "in_qty"}, {"column": "zero_qty"}]}},
      {"key": "outbound_qty", "label": "出库数量", "type": "float",
       "expression": {"op": "coalesce", "values": [{"column": "out_qty"}, {"column": "zero_qty"}]}},
      {"key": "net", "label": "净数量", "type": "float",
       "expression": {"op": "subtract", "left": {"column": "inbound_qty"}, "right": {"column": "outbound_qty"}}}
    ]},
    {"op": "sort", "order_by": [
      {"column": "month", "direction": "asc"},
      {"column": "product_key", "direction": "asc"}
    ]}
  ]
}
```

示例中的两个输入已经分别按月份和产品汇总，且都保留 `month`、`product_key` 作为逻辑列。先按两个键作 full join，再显式合并左右键，最后归一化缺失数量为 0 并计算净数量。这个单一工作集序列不在一次调用中分支处理两个原始明细集。

契约规则：

1. `input_refs[0]` 是初始当前工作集，至少一个；其余引用由操作通过 `right_input`、`inputs` 等固定整数索引引用。索引从 0 开始。
2. 每个操作是一个闭合对象，`op` 只允许支持列表中的固定值；额外/缺失/错型参数返回技术错误。
3. 操作按数组顺序作用于当前工作集，输出 Schema 成为下一步输入 Schema。Union 可读取多个附加输入；Join 读取一个附加输入。Join/Union 不改变这些输入本身。
4. 输出 Schema 列数不得超过 32。最终 Schema/行数摘要只在全部操作成功后返回。
5. 参数中的逻辑列名必须在当前步骤 Schema 中存在。输出列 key 必须唯一；覆盖同名 key 只有操作明确允许时才行。
6. 模式中不得含 Python、SQL、函数源码、任意表达式字符串或用户可执行内容。

### 2.2 旧模式兼容

若 `operations` 未提供，旧 `result_ref`、`filter_domain`、`calculations`、`order_by` 走现有兼容处理，结果行为不变。新模式与旧字段同次出现时返回 `conflicting_transform_modes`。旧的 `transform_result` 单一结果返回和 View 链接链路不变。

### 2.3 固定操作参数

Function 参数只允许下表中固定的操作对象。实现直接按 `op` 分派到对应处理器；不把操作数组转换为另一种通用语言，也不据此生成执行计划。

| `op` | 必需参数 | 输出行为 |
|---|---|---|
| `date_calculate` | `columns[]`: `key`, `label`, `type`, `source`, `function`；`timezone`、`days` 或第二来源列按函数需要提供 | 追加声明的日期/日期衍生列；列顺序按声明顺序 |
| `calculate` | `columns[]`: `key`, `label`, `type`, `expression` | 追加受限数值表达式、显式 coalesce 或类型化常量列 |
| `filter` | `domain` | 保留当前 Schema，仅筛除不匹配行 |
| `sort` | `order_by[]`: `column`, `direction` | 保留 Schema，按给定字段稳定重排 |
| `union` | `inputs[]`（当前集外的输入索引）、`mode`、`columns[]`（共同逻辑 key、标题、类型） | 按逻辑 key 对齐输入并追加；输出仅含声明列 |
| `join` | `right_input`, `type`, `keys[]`、`columns[]`（输出 key、label、type、side、source） | 等值关联并按输出列定义投影 |
| `group_aggregate` | `group_by[]`（输入 key、输出 key、label）、`aggregates[]`（key、label、function，适用时 source） | 输出分组列和聚合列；类型从来源类型/函数规则确定 |

操作数组可组合任意支持的操作顺序。每一步仅在所需输入列、类型或参数缺失时返回对应结构化技术错误，不设置固定的操作顺序模板。工具 Schema 对每个 `op` 采用封闭参数集合；未知 op/参数名不执行。

示例 `group_aggregate`：

```json
{
  "op": "group_aggregate",
  "group_by": [{"source": "month", "key": "month", "label": "月份"}],
  "aggregates": [
    {"key": "in_qty", "label": "入库数量", "function": "sum", "source": "quantity"},
    {"key": "lines", "label": "行数", "function": "count_rows"}
  ]
}
```

示例 Union：

```json
{
  "op": "union",
  "inputs": [1, 2],
  "mode": "all",
  "columns": [
    {"key": "month", "label": "月份", "type": "char"},
    {"key": "product", "label": "产品", "type": "integer"},
    {"key": "quantity", "label": "数量", "type": "float"}
  ]
}
```

Union 的 `columns[].key` 必须在当前集和每个附加输入中均存在且类型匹配；该 key 可直接作为共同对齐键，不做猜测性字段别名匹配。

## 3. 本地工作集及原子物化

1. 解析每个 Header，校验 `result_ref`、当前 owner、当前 Run、未过期、公司上下文相容；逐个 ORM 读取可访问 Typed Rows。任何输入失败则不执行变换。
2. 工作集使用逻辑 Schema + Row iterator / Python row mapping 表示。行内存只存当前组合操作所需的逻辑值，不存源业务 Recordset/业务 ID。
3. 每个固定处理器消费前一步工作集并输出新工作集。Filter、date/calculation、Union 可迭代；Join 建哈希索引并保留重复值列表；Group 维护聚合状态；全局 sort 使用稳定排序。不得在步骤之间调用 Header 创建或 Row 批量写入。
4. Group handler 使用固定适用条件：当前工作集仍直接对应持久化 Typed Row、且列与聚合可映射至静态物理槽时，调用当前用户 ORM 的 `read_group` 或 `_read_group`；以 `result_set_id`、`owner_id` 域限定输入并映射逻辑 key 到物理 slot。组结果按稳定顺序读取，不设总组数上限。其他情况直接用 Python 聚合状态；不建设聚合优化器、执行计划或额外双路径框架。
5. 所有操作完成后，在单一 savepoint 内创建一个 Header 并分批写入最终 Row。若校验、迭代、运算或写入失败，回滚该 Header 及其全部 Row，输入保持不变。
6. 工具返回 `result_ref`、最终 Schema、输入/输出行数、处理操作数、批次、耗时等技术摘要。禁止返回行值、样本、业务 ID 或完整 ID 列表。

## 4. 操作语义

### 4.1 Filter、Calculate、Sort

- `filter` 沿用当前 Domain 语法，以逻辑 key 校验后对当前工作集过滤；不在旧输入模型上静默改写 Domain。
- `calculate` 复用 `_validate_expression`、`_evaluate_expression` 和类型转换逻辑，支持 add/subtract/multiply/divide，计算列按数组声明顺序可引用此前已有列/计算列。
- 类型化常量列使用 `{"op":"constant","value":{"type":"float","value":0.0}}` 形式；常量 type 必须与输出列 type 相同。支持 `char|integer|float|date|datetime|boolean` 和同类型 Null。Integer 接受整数且不接受 Boolean，数值在 Odoo Integer 范围内；Float 接受有限 JSON 数值且不接受 Boolean；Char 必须是字符串；Boolean 必须是 JSON 布尔值；Date 使用 ISO `YYYY-MM-DD`；Datetime 使用带 offset 或 `Z` 的 ISO 时间并转成 UTC 保存。其他类型错配返回 `invalid_typed_constant`。
- 显式 coalesce 使用 `{"op":"coalesce","values":[{"column":"a"},{"column":"fallback"}]}`；参数非空，全部参数的逻辑类型必须相同，返回按顺序遇到的第一个非 Null 值；全 Null 返回 Null。可在 values 中使用 `{"constant":{"type":"float","value":0.0}}`。
- 既有 add/subtract/multiply/divide 默认继续 Null 传播；只有明确写出 coalesce 才以回退值代替 Null。除零、类型冲突和非有限结果失败整次新输出，不隐式舍入/换算。旧的数值常量操作数语法继续兼容。
- `sort` 支持多列稳定排序，tie-break 保持进入 sort 时的行序。为跨 Python/Odoo 读取路径确定一致的 Null 顺序：Null 始终排在非 Null 之后；方向只反转非 Null 比较。每步原始顺序由 Typed Row `sequence` 或前步稳定输出序确定。

### 4.2 Date/Datetime

允许 date/date-time 输入，输出只允许 `date|datetime|integer|char`，支持：

- `year`、`quarter`、`month`、`day`、`weekday`、`iso_year`、`iso_week` 数值提取；weekday 为 ISO-8601 周一=1 至周日=7，ISO 周应与 ISO 周年一起表达；
- `year_month` 输出 `YYYY-MM`；
- `start_of` 的 `day|month|quarter|year`，返回 Date；
- `add_days`，右操作数为整数列或整数常量，保留 Date/Datetime 类型；
- `difference_days`，两个值转为指定时区的日历日期后相减，输出整数。

Date 不作时区转换。Datetime 的 naive ORM 值解释为 UTC；默认时区取当前 Odoo 用户有效 `env.context['tz']`/用户时区，可由操作指定有效 IANA tz。Datetimes 转本地时区后再提取日历部分；`add_days` 按本地日历天加减，再转换为 UTC naive ORM 值，以处理 DST。若目标本地时间因 DST 重复或不存在，返回技术错误，不静默猜测。季度按自然年每三个月划分；`difference_days(left, right)` 是左值本地日历日期减右值本地日历日期。未知时区为 `invalid_timezone`。日期 Null 按 Null 传播。

### 4.3 Union

- 采用 `union`，当前工作集视为首输入，`inputs` 指定额外输入索引。`mode` 为 `all` 或 `distinct`，默认 `all`。
- 输出列定义按逻辑 key 对齐；所有输入必须存在相同 key，且列类型精确相同。Schema 列顺序以操作给出的输出列列表为准。标题由输出列定义确定。
- All 顺序为当前工作集行在前、附加输入按声明次序追加，并保留源 sequence 顺序。Distinct 保留每种完整行首次出现者；Null 值按相等处理。
- 不做隐式类型提升、数值舍入、单位换算或币种转换。输入不兼容返回 `union_schema_mismatch`。

### 4.4 Join

- `type` 限定 `inner|left|right|full`。Join 为一组等值键，支持复合键；无键返回技术错误，不退化成笛卡尔积。
- Null 键不匹配，包括 Null 对 Null；复合键任一分量 Null 即视为不匹配。
- 哈希索引 value 是匹配行列表；重复键产生全部组合。匹配结果以左输入顺序及右侧同键原顺序稳定输出。
- Left/right/full 未匹配行对另一侧输出列写 Null。Full 的未匹配右行按右输入顺序追加。
- Join 输出列必须显式指定逻辑 key、标题、类型、来源侧及源 key；重复 key、缺字段、类型冲突返回明确技术错误。
- 支持 compatible 的相同逻辑类型键。Datetime 键使用 UTC 瞬间值，不应用显示时区后比较；Date 对 Date；Integer 与 Float 不隐式混合。

### 4.5 Group/Aggregate

- 输入 `group_by` 列产生的 Null 值同属一组。组输出顺序按 group key 稳定升序，Null 置后。
- 支持 `count_rows`、`count`、`count_distinct`、`sum`、`min`、`max`、`avg`。Count 可用于任何类型；sum/avg 仅用于数值列；min/max 仅用于同类型可排序列。Count distinct 忽略 Null；其他聚合忽略 Null。
- 空输入且有分组键输出 0 行。无分组键的空集输出一行：`count_rows=0`、`count(column)=0`、`count_distinct=0`，sum/min/max/avg 为 Null。
- 全 Null 分组的 sum/min/max/avg 为 Null。Avg 输出 Float；整数 sum/count 超出 Odoo Integer 范围返回 `integer_overflow`。浮点不 round。
- 当前工作集仍是原始 Typed Row 且请求列/聚合可由 ORM 直接表达时，Group handler 使用 `_read_group`；其他情况使用 Python 聚合。此为固定适用条件，不创建聚合优化器或复杂双路径框架。时间分组使用 Odoo `context['tz']`，结果语义保持一致。

## 5. 存储、权限及性能

- 复用现有 Header/Typed Row；固定 32 逻辑列，无动态 Model/Field，无数据库外键，`_log_access=False`。
- 所有输入必须同 owner、同 Run、未过期、相容 company context。多输入校验失败不返回哪些业务值或记录。
- Header/Rows 只读 ACL、直接 owner Record Rule、Runtime 窄范围内部写权限、统一资源登记、30 天 TTL、每日清理均沿用现有实现。
- 读取和写入按 ORM 分页；操作本身不以固定行数停止。Union 可迭代；Join hash index、Group state、Sort 对内存的占用随匹配键基数/分组数/总行数变化，应在组件测试测量。
- 高基数内存消耗不得转化为人为固定业务行数上限或业务结果拒绝规则。若单次运行因 Odoo/Python 技术资源错误失败，返回实际技术错误并回滚输出。
- 不重读源业务模型来核对变换值；结果源数据均为输入快照。

## 6. 错误类型

至少返回：`invalid_result_ref`、`expired_result_ref`、`cross_run_result_ref`、`incompatible_company_context`、`invalid_operation`、`unknown_column_key`、`invalid_column_type`、`invalid_typed_constant`、`invalid_coalesce_arguments`、`coalesce_type_mismatch`、`union_schema_mismatch`、`invalid_join_key`、`invalid_join_type`、`invalid_timezone`、`ambiguous_local_datetime`、`nonexistent_local_datetime`、`division_by_zero`、`integer_overflow`、`non_finite_number`、`orm_access_denied`、`result_write_failed`。

错误消息说明失败操作/列/参数及可操作技术原因，不包含业务行值、完整记录 ID、堆栈或凭据。底层 ACL 拒绝与 Schema/操作错误保持区分。

## 7. 自动化组件与 Odoo 集成测试

1. Tool schema/dispatcher：单 op、多 op、数组顺序严格保留、未知 op/错参数、双模式冲突、旧参数回归。
2. 物化：N 步复合调用只创建 1 个新 Header，写入一次最终结果；中间不创建 Header/Rows；故障时新 Header/Rows 全回滚、输入不变；完整分页处理超过页大小的数据。
3. 日期：Date/Datetime 所有粒度、year-month、add_days、difference_days、UTC 和用户 tz、DST 春/秋切换、Null、无效 IANA tz。
4. Union：Schema key 对齐、输出排序、all 保留重复、distinct 全列去重与 Null、类型不匹配。
5. Join：inner/left/right/full；复合键；Null key 不匹配；N×M 重复键；未匹配 Null 补列；稳定次序；类型/key 错误。
6. Group：Null group、count rows/non-null/distinct、sum/min/max/avg、空输入和全 Null、Integer overflow、Float 无舍入；对比 `_read_group` 路径与 Python 路径语义。
7. 计算：四则运算默认 Null 传播；coalesce 首非 Null、全 Null、空/类型不匹配参数；typed constant 的全部支持类型、Null、格式、整数范围和非有限 Float 错误；Domain/排序的复合顺序、Null 顺序、稳定平局、异常回滚及旧接口兼容。
8. 安全：每个输入 ref 的 owner/run/company/expiry 校验；用户不能扩大结果范围；完整行/ID 不出现在 Function 结果；用户只读 Record Rule 及 TTL 清理仍生效。
9. 视图回归：`create_view(result_ref)` 展示最终 Schema、排序及分页；direct-model 和旧 Recordset `result_refs` 保持行为。

## 8. 不在 TDD 范围

不实现独立查询/报表引擎、SQL/Python 代码执行、任意 DSL、规划器、执行计划器、工作流、Oracle、业务正确性验证门禁、新数据库表、额外生命周期或 View 类型。Pivot、Graph、Excel、Office 不属于本 TDD。
