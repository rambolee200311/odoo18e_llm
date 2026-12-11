# TDD：BeeSmart Agent 临时数据集与 List View

| 项目 | 内容 |
|---|---|
| 状态 | 已批准并冻结 |
| 目标模块 | `wd_agent`，Odoo 18 CE |
| 基线 | 总体方案、SRS v0.4、Implementation Plan 均已批准并冻结 |
| 实施状态 | 未实施；本文不授权代码变更、模块升级或 PVT |

## 1. 设计目标与保持不变项

为 Agent 增加本地临时结果集、关联字段标量投影、基础计算、结果筛选/排序和原生 List View 展示。一个 Run 可创建多个独立结果集和多个 View，模型仅通过 `result_ref` 传递结果引用。

保留现有直接业务模型 `create_view(model, domain, fields, order)`、`search_records(result_mode="sample")` 及已有 Runtime、Thread、Mapping。不得修改源业务模型；不增加业务结果正确性验证、自动规划或固定行数门禁。

Join、Union、分组聚合、日期计算是后续候选，不属于当前 TDD 范围。

## 2. 物理模型

### 2.1 `wd.agent.result.set`

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | Char | 内部资源标签 |
| `result_ref` | Char，唯一、索引 | 生成的 UUID 引用，不含业务 ID |
| `owner_id` | Integer，索引 | 当前调用用户 ID，由 Runtime 写入；不关联 `res.users` |
| `run_key` | Char，索引 | 当前 Agent Run 标识，由 Runtime 写入 |
| `company_ids_json` | Json | 创建时公司 ID 列表 |
| `schema_json` | Json | 列键、标题、类型、槽位、来源/表达式、展示及排序元数据 |
| `row_count` | Integer | 完整成功物化后的行数 |
| `resource_refs_json` | Json | 此结果集生成的 Action/View 类型与 Integer ID 清单，仅 Runtime 内部管理 |
| `created_at` | Datetime | Runtime 显式写入的建立时间；Odoo `_log_access` 关闭后由此字段提供 |
| `expires_at` | Datetime，索引 | 创建时间 + 30 天 |

Header 设置 `_log_access = False`。不增加业务状态机。Header、Rows 同一事务创建；失败时回滚本次结果集并返回技术错误。

### 2.2 `wd.agent.result.row`

- `result_set_id`: Integer，保存 Header 数据库 ID，索引；仅为应用层标识，不是 Many2one 或外键。
- `owner_id`: Integer，直接保存拥有者用户 ID，索引；不依赖 Header 关系取 owner。
- `sequence`: Integer，用于稳定末级顺序。
- **32 个逻辑列位置**。每个位置静态提供 Char、Null-preserving Integer、Null-preserving Float、Date、Datetime、Boolean 类型字段槽位，共 32 个逻辑位置；动态 Schema 将每列映射到一个类型槽位。Selection 和 Many2one 展示值使用 Char。
- 不按用户任务动态创建 Model/Field，不调用 Registry 更新机制。32 列是第一阶段 Schema 容量；行数不设上限。
- 不存源 Record ID，不生成业务数据回链。结果为生成时点快照。
- Header ID 与 owner ID 之外不建关系字段；不使用数据库级联。Row 设置 `_log_access = False`，其有效期完全由 Header 管理，不单独保存到期时间。

### 2.2.1 无外键约束和访问日志

`wd.agent.result.set` 和 `wd.agent.result.row` 均不得定义 `Many2one`、`One2many`、`Many2many` 或任何 SQL Foreign Key。此约束同时适用于两张临时表相互之间，以及临时表与 `res.users`、`res.company`、`ir.actions.act_window`、`ir.ui.view` 等持久模型之间。`result_set_id`、`owner_id`、公司 ID 和生成资源 ID 使用 Integer；Run/结果引用使用 Char；Schema、公司列表和资源清单使用 Json。应用层负责校验标识及资源归属。

Odoo 18 在 `_log_access=True` 时自动加入 `create_uid`、`write_uid` Many2one 及 `create_date`、`write_date`，会破坏无外键要求。Header 与 Row 都显式设置 `_log_access = False`；Header 维护 `created_at`，Row 不需要独立建立时间，因为所有临时资源继承 Header 的有效期。组件测试须确认四个自动字段均未加入临时模型。

### 2.3 Runtime、用户和 Cron 权限

- 源 ORM search、`fields_get`、关系字段取值始终使用当前用户环境；业务模型绝不因写临时结果而 `sudo`。
- 当前用户在 Header/Row 上 ACL 为 read-only；两者分别通过直接 Integer `owner_id = user.id` Record Rule 隔离，无关系查找，无创建、修改、删除权限，无普通菜单入口。其他用户即使获知 Action 链接，也会被 Row Record Rule 隔离。
- Runtime 工具在数据读取及必要技术校验后，仅对两个临时模型内部 create/write 使用窄范围 `sudo()`；对 Header 的 `resource_refs_json` 清单仅允许受控登记其创建的 Action/View 和过期清理。不得写入或删除未登记的 Odoo 资源。`owner_id`、`run_key`、`company_ids_json`、`created_at`、`expires_at` 完全由 Runtime 当前环境产生，不由 LLM 指定。
- 每次读取 `result_ref` 时核对 Header 的 Integer owner/run/expiry，并验证 Row 的 `result_set_id`、`owner_id` 与该 Header 一致；跨用户、跨 Run、过期或不存在的引用统一返回安全的不可访问错误。
- 快照仅包含创建时当前用户 ACL、Record Rules、字段权限及公司上下文允许读取的数据。创建后，即使源权限或活动公司上下文变化，原所有者仍可在 Header 的 30 天 TTL 内只读访问；其他用户不可访问。
- Header 是唯一临时资源登记表，`resource_refs_json` 保存其生成的 Action/View。现有每日 Scheduled Action 扫描 Header 的 `expires_at`；过期后校验并清理 Header 登记的 Action/View，按 `result_set_id` 和 `owner_id` 显式删除 Rows，最后删除 Header。所有关联资源采用 Header 有效期，不设 FK、`ondelete` 或数据库级联。

## 3. 逻辑列 Schema

逻辑列示例：

```json
{
  "key": "extended_qty",
  "label": "扩展数量",
  "type": "float",
  "expression": {
    "op": "multiply",
    "left": {"column": "pack_count"},
    "right": {"column": "units_per_pack"}
  },
  "visible": true,
  "sortable": true
}
```

列定义字段：

- `key`：Schema 内唯一标识，后续筛选、计算、排序及 View 参数引用它。
- `label`：List/Search View 显示标题，由 View Generator 写入 XML 的 `string` 属性。
- `type`：`char|integer|float|date|datetime|boolean`。
- `source`：源 ORM 模型中的标量字段路径；与 `expression` 二选一。
- `expression`：有限算子 JSON，引用已经定义的列。
- `visible`、`sortable`、`searchable`：仅控制结果 View 可见和用户交互，不是业务校验门禁。
- `slot`：物理 Typed Row 字段名，由服务端根据列位置和类型生成，LLM 不提供。

## 4. Tool Contract

Schema 为逻辑草案；具体 OpenAI Function Calling JSON Schema 以保持现有调用兼容为准。

### 4.1 `search_records`

```json
{
  "model": "business.model",
  "domain": [],
  "order": "id asc",
  "result_mode": "local",
  "columns": [
    {"key":"doc_date", "label":"业务日期", "type":"date", "source":"parent_id.date"},
    {"key":"count", "label":"包装数量", "type":"float", "source":"parent_id.package_count"},
    {"key":"per_pack", "label":"单包装数量", "type":"float", "source":"quantity"},
    {"key":"extended_qty", "label":"扩展数量", "type":"float",
     "expression":{"op":"multiply", "left":{"column":"count"}, "right":{"column":"per_pack"}}}
  ],
  "order_by":[{"column":"doc_date", "direction":"asc"}]
}
```

行为：

1. 使用当前用户 ORM 校验模型、Domain 和字段访问。
2. 字段路径逐段 `fields_get` 校验；第一阶段只支持零个或多个 Many2one 跳转至标量终点。Many2one 自身可转 display name。One2many/Many2many 扇出作为不支持的技术错误返回，不默默改变数据粒度。
3. `columns` 中必须且只能给出 `source` 或 `expression`。计算列按声明顺序计算，只引用已定义列。
4. 分批从 ORM 读取并写入，持续至查询耗尽，不设记录总量上限。批次大小只控制内存，不截断结果。
5. 生成新的 Header/Typed Rows，记录 `row_count` 和列 Schema。
6. 返回 `result_ref`、Schema、源/结果行数、批次数和耗时；不返回完整行、样本行或记录 ID。

### 4.2 `transform_result`

支持同一任务内对已有 Local Result 继续本地处理：

```json
{
  "result_ref":"...",
  "filter_domain":[["extended_qty",">",0]],
  "calculations":[
    {"key":"double_qty", "label":"双倍数量", "type":"float",
     "expression":{"op":"multiply", "left":{"column":"extended_qty"}, "right":{"constant":2}}}
  ],
  "order_by":[{"column":"doc_date", "direction":"asc"}]
}
```

- 可独立选择 filter、追加计算列、重排；未提供的操作保持输入集内容/Schema不变。
- 输出新的 Header/Rows 与新的 `result_ref`；输入集不修改，多个结果集可在同一 Run 保留和复用。
- `filter_domain` 逻辑列键映射到相应 Typed Slot，过滤经当前用户 ORM 执行。
- 不接受 Python 代码、SQL 或自由函数表达式。
- 本工具不做 Join、Union、Group、Aggregate 或日期运算。

### 4.3 计算与 Null/精度规则

- 支持数值 `add/subtract/multiply/divide`。计算不执行 UoM 或币种换算。
- Odoo 18 内置 `Integer`/`Float` 转换会将 `None`/`False` 归一成 0，因此数值 Typed Slot 使用模块内局部 Null-preserving Integer/Float 字段适配器：`None`/`False` 写入 SQL NULL、cache 保存 None，记录/API 的空值表示为 `False`；数值 0 则写入并读取为数字 0。适配器以 `is None` / `is False` 判断空值，不以真值判断，以免将 0 当作空值。组件测试必须经过 ORM create/write、flush、清缓存及重新 read，使用 `assertIs(value, False)` 和数值类型断言确认空值与 0 可区分；适配器仅用于临时 Row，不改变业务字段。
- 不进行 `round`、`float_round` 或隐式固定小数位舍入。浮点 Typed Slot 使用 Odoo Float 默认 `digits=None` 的 double-precision 存储，不配置固定小数位；适配器只改变 Null 转换，不执行业务舍入；列表显示不回写格式化值。
- 源 Null 投影为 Null；任一算术输入为 Null 时结果为 Null，不把 Null 当作 0；不提供隐式 coalesce。
- Null 传播是有效计算结果，不触发失败。除零、类型不匹配、非有限/溢出数值、路径无权限或物化失败：整个当前 `search_records`/`transform_result` 新结果集回滚，不保存部分数据；返回结构化、可读技术错误，包含列键和算子/字段路径，不包含业务值及记录 ID。

### 4.4 `create_view`

- Direct 分支：保持当前 `name/view_type/model/domain/fields/order` 工具定义及行为。
- Result 分支：接受单个 `result_ref` 和可选的显示列/排序覆盖；读取 Schema，目标模型使用 `wd.agent.result.row`，Action Domain 固定包含 `result_set_id = Header.id`。
- 同一任务可多次调用，生成多个独立 Action/View；一个 Result Set 可由不同 View 使用不同展示列或默认排序。
- 列表仅包含 Schema 中 visible 字段；View Generator 不执行数据计算或核对。
- 每个 View 附一个匹配 Schema 的 Odoo 原生 Search View，用于筛选结果列。

## 5. Action、视图和清理

- View List/Search Arch 使用 Typed Slot 字段和 Schema `label`；`default_order` 由 `order_by` 映射成 Typed Slot 字段，隐藏排序列可参与排序。
- Window Action 限定 `result_set_id` 和创建时 `allowed_company_ids`；Row Record Rule 直接按 `owner_id` 隔离；使用 Odoo 原生分页和用户交互排序。
- Header 是唯一生命周期登记处，统一保存 30 天 `expires_at` 和 `resource_refs_json`。每日 Scheduled Action 扫描过期 Header，先校验并删除清单登记的 Agent Action/View，再按 Integer `result_set_id` 与 `owner_id` 显式删除 Rows，最后删 Header；无数据库外键、`ondelete` 或级联。所有关联资源沿用 Header 的有效期，不分别维护 TTL。
- 一个 Run 内可以通过多个 `result_ref` 建立独立链路；由于 Join/Union 未实施，不将不同 Schema 自动合并成一表。

## 6. 错误返回

```json
{
  "error": {
    "type":"invalid_order_column",
    "message":"列键 product_code 不可排序；当前结果 Schema 未定义该列。",
    "details":{"column":"product_code"}
  }
}
```

错误类型至少区分无效模型/路径、无字段权限、无效 Domain/Order、类型不匹配、除零、非有限/溢出数值、容量超限、无效引用、过期引用、数据写入失败和视图创建失败。Null 传播不是错误。`details` 不带记录值、记录 ID、堆栈或凭据。Runtime 诊断日志保留技术调用及耗时，但不记录完整业务行。

## 7. 第一阶段验收与 CC

### 中间 CC

每个实现增量执行组件级自动化测试及 Odoo 集成测试，覆盖：32 列 Schema/slot 映射；临时表无数据库外键（检查 PostgreSQL `pg_constraint` 中以 Header/Row 为 `conrelid` 或 `confrelid` 的全部约束）；`_log_access=False` 且无自动 `create_uid`/`write_uid` 关系字段及 `create_date`/`write_date`；Header 显式 `created_at`；多个 Result Set 同 Run；Header/Row 直接 owner Record Rule；30 天 Header TTL 和 Scheduled Action 显式清理；多层 Many2one 源字段投影；列类型和标签；四则计算；Null/除零；Integer/Float Null 与 0 经 ORM 写入、flush、失效缓存和重读后明确区分；不限总行数的分批物化；transform 筛选/计算/排序；多个 List View；原 direct-model View 回归；工具错误结构。

### 最终集成 CC

使用真实数据库 `odoo18e_llm`、GPT-6 Luna、真实 Agent Runtime 和真实 Odoo 浏览器分别执行 PVT-05 与 PVT-06。完整检查任务请求对应的 List View 链接、字段列、标题、计算结果列和排序配置；报告 Runtime 调用链、结果数量、Token、耗时、权限与清理证据。最终业务值和业务结果由用户判断，不构建或运行产品内 Oracle/正确性验证门禁。

## 8. 明确不实施

本 TDD 不实现 Join、Union、分组/聚合、日期计算、Pivot、Graph、Excel、Office、Hosted Code Interpreter、动态 Registry 管理、源业务模型改动、本地规划器或业务结果验证器。此类能力只保留为后续候选，未设置相互依赖的实施阶段。
