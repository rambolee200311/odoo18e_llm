# Agent 自主发现业务 Action 并生成完整 URL — 方案 v0.2 Frozen

状态：**v0.2 Frozen，已批准实施**  
范围：运行上下文、Mapping Action 元数据、Local Dataset 查询窗口；沿用既有 URL Transform、Widget 与权限边界。

## 1. 目标

让 Agent 在不向用户询问 Base URL、Action ID 或链接公式的情况下，基于受信任 Runtime 公共上下文及现有 Business Mapping，生成如下 Dataset URL：

```text
{base_url}/odoo/action-{action_id}/{record_id}
```

同时使 TV02 的“最近完成 20 张”可以直接通过当前用户 ORM 查询排序、限制并完整物化 Dataset，不依赖 Local Python Worker。

## 2. 源码确认的现状

### 2.1 Base URL 和业务 Action

- `wd_agent/models/agent_runtime.py::_tool_definitions()` 暴露 `discover_models`、`describe_model`、`search_records` 等既有 Function，没有 Odoo Base URL 或 `ir.actions.act_window` 元数据 Function。
- `_describe_model()` 通过 `_model_for_read()` 检查当前用户模型读取权限，只返回 `fields_get()` 字段信息。
- `_discover_models()` 只返回当前用户可读模型名和标签。
- `agent_runtime.py` 中读取的 `wd_agent.openai_base_url` 是 Provider endpoint，不能用于 Odoo 页面链接。
- `wd_agent/static/src/js/wd_agent_action.js::_captureBusinessContext()` 仅发送 `active_model`、`active_id`、`active_ids` 和页面 domain；`controllers/main.py::_clean_context()` 也只保留这些项目。因此当前页面上下文没有 Odoo 实例 Origin 或 Action ID。
- 当前 Inbound/Outbound Business Mapping 已映射模型和业务关系，但未映射导航 Action。Odoo 源码存在可跨环境引用的 XML ID：`worlddepot.action_inbound_order`、`worlddepot.action_outbound_order`。对应 `res_model` 分别是 `world.depot.inbound.order` 和 `world.depot.outbound.order`，且均支持 List/Form。

### 2.2 TV02 的 ORM 排序、限制及 Worker 依赖

- `search_records` Function Schema 已包含 `order`、`limit`、`offset`。
- Sample 模式的 `_search_records()` 以当前用户 ORM `search_read(domain, order, limit, offset)` 执行，但 `limit` 最大限制为 100；Sample 不会形成供 List View 使用的持久 Dataset。
- Local 模式的 `_materialize_projection()` 也通过当前用户 `source_model.search(domain, order, offset, limit)` 排序、分批完整读取；但它目前固定按 500 行分页，忽略调用中的 `limit` 与 `offset`，直到全量物化完成。
- Runtime 要求 List View 来源必须是 Local Dataset。现有 `transform_result` 能筛选、计算、排序，但没有 top-N 截断。因此对 1029 条候选结果取最近 20 条时，模型只能先全量物化再调用 Python Worker 排序/取前 20；上次 TV02 Worker 执行失败即导致没有 List View。
- 入库根单 `world.depot.inbound.order.state` 的值为 `new/confirm/cancel`，`status` 的值为 `planning/arrive/inbound`。实际仓库作业完成事实位于关联 `stock_picking_id.state == done`，时间为 `stock_picking_id.date_done`。根单 `i_datetime` 会由已有更新逻辑从 Picking `date_done` 写入，但更新可延后。TV02 的“最近完成”应按已完成 Picking 的 `date_done` 排序；该字段含义及历史空值覆盖在实施验收中核实，不使用计划订单日期替代。

## 3. 最小实施方案

### A. Runtime 公共上下文注入 Base URL

在每次 Run 的可信 Runtime 指令上下文中，由服务端规范化当前认证 Odoo Request 的 Origin 为有效 HTTP(S) Origin（协议、Host、可选端口），去掉路径、查询和尾部斜杠。不得读取或使用 `wd_agent.openai_base_url`；不得从用户消息、业务页面 POST 字段或 LLM 参数接受 Base URL。Request Origin 不可用时才使用规范化的 `web.base.url`。

当 `web.base.url` 与当前 Odoo Request Origin 不一致时，Runtime 记录两个有效 Origin 和本次采用的 Request Origin；不擅自修改 `web.base.url`。开始真实验收前核对该差异，并在浏览器实际打开生成链接验证有效性。两者都缺失或格式无效时不提供猜测值，Runtime 明确说明当前实例链接地址不可用。

Base URL 仅用于生成 URL 数据，不改变访问权限。实际点击仍由 Odoo Action/Record 加载及现有 ACL、Record Rules、Object Access 判定。

### B. `describe_model` 返回限定的导航元数据

扩展现有 `describe_model` 的返回结构，新增 `navigation_actions` 列表，每项包含 `mapping_code`、`scenario`、`action_id`、`action_name`、`model` 和 `view_mode`。仍由原 Function 接收模型名，不新增 Function、不授予 `ir.actions.*` 通用 ORM/RPC 读取权限。

Action XML ID 配置在其具体 Business Mapping 中，不配置在全局模型目录。Mapping 可为同一模型列出多条带业务 `scenario` 的 Action XML ID；不同 Mapping 也可映射同一模型，服务端将匹配模型的候选项全部返回，让 Agent 按业务场景选择。Inbound/Outbound Mapping 示例分别包含常规与 SUNRISE 场景 Action。使用 XML ID 而非环境相关数值 ID；服务端解析为当前环境数值 ID并验证：

1. 调用方对目标业务模型通过现有 `_model_for_read()` 权限检查。
2. XML ID 存在且确实指向 `ir.actions.act_window`。
3. Action 的 `res_model` 与被描述模型严格相等，包含 Form 视图且对当前用户可见。
4. 映射缺失、失效、模型不符、不可见或解析歧义时，不返回 Action ID；不猜测、不创建替代 Action。

若模型没有 Mapping 或候选 Action 无效，不返回 Action 元数据，不自动扫描并选择其他 Action。只向模型提供生成链接所需的最小字段，不返回 Action domain、context、groups 或其他完整 Action 结构。Action ID 是导航数据，不是权限凭证，也不执行 Action。

配置格式为 Mapping Markdown 中唯一、严格解析的 `wd_agent_actions` JSON fenced block（这是 Mapping 元数据，不是 URL Skill）：

```wd_agent_actions
[
  {"model": "world.depot.inbound.order", "scenario": "non-SUNRISE inbound orders", "action_xmlid": "worlddepot.action_inbound_order"},
  {"model": "world.depot.inbound.order", "scenario": "SUNRISE inbound orders", "action_xmlid": "stock_barcode_lite.action_stock_barcode_lite_sunrise_inbound_order"}
]
```

### C. Local Dataset 查询尊重 ORM `limit`

在既有 `search_records(result_mode="local")` → `_materialize_projection()` 路径中实现可选 `limit`（及已有 Schema 中的 `offset`）语义：

- 先用当前用户 ORM 按 `order` 排序；每页请求 `min(_PAGE_SIZE, remaining_limit)`。
- 达到 `limit` 即结束，并将该 `(order, limit, offset)` 查询窗口的全部行视为完整 Dataset；Header `schema_json` 和 Function 返回值均保留调用时的 `order`、`limit`、`offset`、规范化排序和完整性范围。完整性标记区分无界查询的全部匹配结果与有界/偏移查询窗口，不把前 N 行误称为全量匹配记录。
- 不传 `limit` 时保留当前全量分页行为。
- 原有 Object Access、字段/Domain/排序字段权限、Record Rules、来源授权清单、Owner、Run、TTL、公司范围及后续派生权限保持原样。`limit` 不绕过记录权限，只限制同一已授权搜索的结果数。

TV02 可通过已有 Function 以当前用户查询已完成入库单，按 `stock_picking_id.date_done desc, id desc` 排序并直接 Local 物化 20 条，再创建 List View。该过程不需要 Worker 对业务来源 Dataset 排序或截断。Agent 仍自主选择查询字段和调用参数，不增加 TV 专用 Function、固定流程或硬编码路由。

## 4. 权限与信任边界

- Runtime Base URL 由服务端生成，不采用客户端提交值。
- Action XML ID 来自受信任 Business Mapping；服务端只解析并校验一个被允许的既有 Window Action，不提供任意 Action 读取工具。
- `describe_model` 在 Action 解析前继续执行当前用户模型读取检查。元数据返回不授权读取 Action 所覆盖的业务记录。
- URL 仍走既有 `transform_result`/URL Schema 校验与 URL widget；只允许既定 HTTP(S) 或站内 URL 形态，不使用 URL 参数执行 Action。
- 业务查询仍使用当前用户 ORM，保留现有字段、Domain、记录及派生 Dataset 新鲜授权检查。

## 5. 定向测试计划

### 自动化

1. 认证 Request Origin 被规范化为 Origin；记录 `web.base.url` 与 Request Origin 差异，用户伪造 `business_context.base_url`、Prompt 字符串及 Provider endpoint 都不能覆盖 Runtime 值；没有有效来源时不注入猜测值。
2. 多个 Mapping Action XML ID 在不同数据库中解析出当前环境数值 ID；验证 Inbound/Outbound 常规及 SUNRISE `res_model`；未知 XML ID、错误 Action 类型、错误模型、不可见 Action 不返回 ID；不创建或执行 Action。
3. 普通用户缺少模型读取权限时，`describe_model` 不返回字段或 Action 元数据；Action ID 不能令无权用户读取 Record。
4. Local `search_records` 依 `order`、`limit=20`、offset 完成 ORM 分页；恰好返回 20 行且不读取后续页；Header 和派生 Transform Dataset 保留查询窗口信息；未指定 limit 时既有全量物化结果不变。确认排序字段 ACL/Record Rules 与本地 Dataset 来源授权仍执行。
5. 同等 ORM 条件生成的 Dataset List View 与 SQL/直接数据库检查无关；测试数据仅用 ORM/TransactionCase；确认执行路径未调用 Local Python Worker。

### 原始真实 Agent 验收（实施、自动化通过后）

保持用户给出的 TV01、TV02、TV03 原始提示词，不提供 Base URL、Action ID、链接公式，不加载 URL Skill；每项独立新 Thread、Knowledge Auto。核对 Dataset 完整性、返回行数、Action/Record 目标一致性、空关联留空语义，并在浏览器打开链接。逐项记录实际 Function、Worker、Responses、Token/耗时和失败原因；TV02 必须由 ORM 有序有限查询完成而非 Worker 后处理。

## 6. 本次不做

- 不新增 URL Function、Action/配置模型、管理界面或通用 Action 读取能力。
- 不创建业务 Action、不更改用户/组授权、Object Access、ACL 或 Record Rules。
- 不建立 URL 专用 Skill、不向 TV 提示增加技术参数。
- 不重构 Local Python Worker，不引入新的查询/表达式/权限框架。

## 7. 冻结决策

本方案按 v0.2 Frozen 实施。Action XML ID 归属具体 Business Mapping 并支持模型内多个场景；Origin 不一致只记录和验证，不改系统参数；Local Dataset 持久保留有序查询窗口及完整性语义。
