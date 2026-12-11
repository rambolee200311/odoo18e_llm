# PVT-03 入库订单查询：执行报告

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`  
Thread：`43`；Message：`58`；Run：`b66a9bf7cfa24c8599a7f9847d7f9a14`  
模型：`gpt-6-luna`

## 用户任务

> 查询 Hoymiles 客户 2026 年 11 月份已确认的正常入库订单，以订单日期为准，排除服务订单及测试订单。显示入库订单号、客户、项目、客户参考号、订单日期、到货日期、实际入库日期及订单状态。按订单日期及订单号升序排列。返回可直接打开的 List View 链接。

本轮只提交一次任务，未提供技术提示或人工干预。新 Thread 首个 Responses 输入加载了 `contact.md`、`project.md`、`inbound_order.md` 和 `inbound_order/SKILL.md`。没有加载其他 Mapping 或出库 Skill。模型、数据库和 Runtime 与验证规范一致；客户端超时180秒、自动重试0次，Responses 输出上限12,000 Token。

## 执行结果

Agent 创建并返回 [Action 982 List View](http://localhost:8091/odoo/action-982)，真实浏览器打开成功。工具报告本地结果 **0条**，Agent 表示视图为空。页面列头为 Display Name、Owner、Project、Reference、Order Date、Stock Picking、Manual Inbound Date、State；没有展示单独的到货日期列。

Agent 最终答复还说明：未能可靠识别测试订单标记，且未找到可直接显示的到货日期字段。该答复与列表页面是本轮可见结果；没有独立 Oracle 查询，也没有读取订单行值。业务结果由用户判断。

Agent 最终回复：

> [打开 Hoymiles 2026 年 11 月已确认入库订单 List View](/odoo/action-982) 按客户（项目 Owner 为 Hoymiles）、订单日期、正常入库类型及已确认状态筛选后，查询结果为 **0 条**，因此该视图当前为空。有两项口径限制需要说明：入库订单模型未显示可确认的测试单标记，故无法可靠地排除测试订单；同时未找到可直接显示的到货日期字段。视图中包含入库订单显示名称、客户、项目、客户参考号、订单日期、关联仓库作业、实际入库日期及订单状态，按订单日期和显示名称升序排列。

## 指标

| 指标 | 结果 |
|---|---:|
| 总耗时 | 80.572 秒 |
| Responses 请求 | 12 次 |
| Function Calling | 13 次：`describe_model` 5、`discover_models` 1、`search_records` 2、`create_view` 5 |
| 工具结果 | 11次成功，2次失败（均为 `create_view`） |
| Token | 输入77,841；输出6,055；缓存输入67,682（缓存 Token 已包含在输入 Token 中） |
| Responses 请求耗时合计 | 78.577 秒 |
| 本地工具执行耗时合计 | 249 毫秒 |
| Search 返回记录行 | 0；sample 查询和本地结果查询都返回0条 |
| List View | Action 982；工具报告0条；浏览器已打开 |

## 逐次 Responses 链路

| Req | 请求耗时 | 输入 / 输出 / 缓存 Token | 模型调用工具 | 工具返回后的可见进展 |
|---:|---:|---:|---|---|
| 1 | 4.472s | 3,185 / 120 / 0 | `describe_model` ×1 | 读取入库订单字段与关系。|
| 2 | 5.661s | 3,679 / 376 / 3,182 | `describe_model` ×1 | 在同一模型继续查订单号、到货日期、测试标记等字段。|
| 3 | 5.353s | 4,195 / 251 / 3,676 | `discover_models` ×1 | 搜索订单号、计划到货日期和测试标记相关模型。|
| 4 | 4.910s | 4,475 / 197 / 4,192 | `describe_model` ×1 | 对入库模型继续探索可能的编号、日期和测试字段。|
| 5 | 7.244s | 4,753 / 559 / 4,472 | `describe_model` ×2；`search_records` ×1 | 查看仓库作业和项目关系；用完整任务条件查询订单，返回0条。|
| 6 | 11.471s | 5,936 / 1,350 / 4,750 | `create_view` ×1 | 首次建 View 请求失败，当前用户不能访问一个或多个请求字段。|
| 7 | 5.756s | 7,311 / 402 / 5,933 | `create_view` ×1 | 调整字段后再建 View，仍因 `display_name` 为非存储字段而无法用于 SQL 排序。|
| 8 | 4.517s | 7,736 / 280 / 7,308 | `create_view` ×1 | 创建 Action 980；没有 `record_count` 返回。|
| 9 | 7.651s | 8,107 / 632 / 7,733 | `search_records` ×1 | 以本地模式再次查询任务条件，返回0源记录和0结果记录。|
| 10 | 7.016s | 8,797 / 636 / 8,104 | `create_view` ×1 | 用本地空结果引用创建 Action 981，报告0条。|
| 11 | 6.301s | 9,541 / 476 / 8,794 | `create_view` ×1 | 再次以本地引用创建最终 Action 982，报告0条。|
| 12 | 8.225s | 10,126 / 776 / 9,538 | 无 | 根据 Action 982 回复，并说明测试标记及到货日期限制。|

失败工具响应返回 Runtime 后，模型在同一个 Thread 中自行继续请求；没有再次提交用户任务或人工修改参数。

## Function Calling 逐次记录

| FC | Req | 工具 | 参数与返回摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | `world.depot.inbound.order`；请求订单号、Owner、项目、类型、状态、订单日期、到货/实际入库日期、客户参考、测试标记及仓库作业字段。返回 `type, date, project, owner, reference, state, status, stock_picking_id, actual_inbound_date`。 | 23ms |
| 2 | 2 | `describe_model` | 同一模型，继续请求可能的订单编号、计划到货、测试标记、确认日期字段。返回 `reference, display_name, create_date, actual_inbound_date`。 | 1ms |
| 3 | 3 | `discover_models` | 查询“入库订单的订单号、计划到货日期/到货日期，以及用于标识测试订单的字段”。 | 5ms |
| 4 | 4 | `describe_model` | `world.depot.inbound.order`；继续请求可能的编号、日期及 test flag 字段。返回 `date, id`。 | 1ms |
| 5 | 5 | `describe_model` | `stock.picking`；请求入库订单关联、计划日期、实际日期、状态、名称等。返回 `name, state, scheduled_date, date, date_done, inbound_order_id`。 | 18ms |
| 6 | 5 | `describe_model` | `project.project`；请求 `name, owner, partner_id`。返回三字段。 | 3ms |
| 7 | 5 | `search_records` | Sample 查询 `world.depot.inbound.order`：项目 Owner 名称含 Hoymiles、订单日期在2026-11-01至2026-11-30、`type = inbound`、`state = confirm`；按 `date asc`，limit100。 | 返回0条；无记录行进入模型 | 24ms |
| 8 | 6 | `create_view` | 建 `world.depot.inbound.order` 列表；同客户、日期、类型和状态条件；字段含 `stock_picking_id.scheduled_date`，按日期和 `display_name` 排序。 | **失败：** 一个或多个字段对当前用户不可用（`AccessError`）。 | 1ms |
| 9 | 7 | `create_view` | 移除关联日期字段、改用 `owner.name`，仍按 `display_name` 排序。 | **失败：** `world.depot.inbound.order.display_name` 非存储，不能转换为 SQL（`ValueError`）。 | 8ms |
| 10 | 8 | `create_view` | 建 Action 980；同客户、日期、类型和确认状态 Domain；显示 `reference, owner, project, date, actual_inbound_date, state`。 | 成功，`/odoo/action-980`。 | 44ms |
| 11 | 9 | `search_records` | Local 查询同日期、类型、确认状态和 `project.owner.name ilike Hoymiles` Domain。 | 本地 `result_ref`；0源记录、0结果记录。 | 14ms |
| 12 | 10 | `create_view` | 传入 FC11 的空结果引用；Domain 为空；字段含显示名、Owner、项目、Reference、订单日期、仓库作业、实际入库日期、状态。 | 成功，Action 981；报告0条。 | 13ms |
| 13 | 11 | `create_view` | 再次传同一空结果引用，Domain 为空；按日期及显示名称排序。 | 成功，Action 982；报告0条。 | 94ms |

## 验收观察与边界

- Agent 最终创建了直接可打开的 List View，但查询结果为0条，且没有提供独立的到货日期列；Agent 自己说明无法可靠排除测试订单。
- 首次 Search 的字段探索涉及订单号、日期、测试标记；模型没有找到可确认的测试标记字段。`create_view` 两次失败后，模型继续尝试，最终通过 `result_refs` 将本地空结果交付为 Action 982。
- 本轮没有完整业务数据传给模型；Search 工具没有返回任何业务行。未人工修改 Domain、字段或排序，没有运行第二次任务。
- 浏览器链接验证只确认 Action 页面可打开及列表字段；没有对业务记录进行核对。业务是否正确由用户判断。

## 证据文件

- [`execution.json`](execution.json)：逐次 Responses 输入、可见模型输出、工具 Schema、Token、请求耗时，以及13次工具参数/结果；本轮没有业务记录行。
- [`before-send.png`](before-send.png)、[`after-send.png`](after-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实浏览器截图。
- `debug_logs/odoo_181.log`：原始 Runtime 诊断日志；可能包含运行时数据，权限600。

本轮结束后停止，不进入 PVT-04。
