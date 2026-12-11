# PVT-03 入库订单查询：第2轮（2026年9月）执行报告

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`  
Thread：`45`；Message：`62`；Run：`9874f603b54041059d1d5e377ebbfddf`  
模型：`gpt-6-luna`

## 执行任务

本轮新建 Thread，仅提交一次以下用户任务：

> 查询 Hoymiles 客户 2026 年 9 月份已确认的正常入库订单，以订单日期为准。  
> 显示入库订单号、客户、项目、客户参考号、订单日期、到货日期、实际入库日期及订单状态。  
> 按订单日期及订单号升序排列。  
> 返回可直接打开的 List View 链接。

使用真实 Odoo Agent Runtime 和 GPT-6 Luna。没有添加技术提示、修改持久 Prompt、人工改工具参数、再次提交任务或切换模型。Runtime 自动重试设为0次。与第1轮相比，本次任务文本按用户本轮原文改为9月，且没有提出排除服务订单及测试订单；模型指令、工具 Schema、Mapping/Skill 上下文和 12,000 Token 输出上限均与第1轮一致。

## 执行结果

Agent 创建并返回 [Action 985 List View](http://localhost:8091/odoo/action-985)。通过真实浏览器打开后，页面可正常加载。`create_view` 返回40条，Agent 回复40条；用户确认“40条订单的业务范围正确”。本报告没有自行核对订单行值。

视图字段为 Display Name、Owner、Project Name、Reference、Order Date、Stock Picking、Manual Inbound Date、State。Agent 将 Display Name 作为入库订单号展示，但没有独立的到货日期列；Stock Picking 的计划日期无法作为该列表的直接字段。最终视图按订单日期升序，同日默认以记录 ID 排序，未实现用户要求的订单号升序作为第二排序键。因此业务范围经用户确认正确，字段和排序仍有未满足项。

Agent 最终答复：

> [打开 Hoymiles 2026 年 9 月已确认正常入库订单 List View](/odoo/action-985) 视图筛选了客户 Hoymiles、正常入库、已确认，订单日期范围为 2026-09-01 至 2026-09-30，共 40 条。已显示订单号、客户、项目、客户参考号、订单日期、实际入库日期及状态；“入库单”列提供关联的 Picking。有两项限制：入库订单上未找到可直接显示的独立到货日期字段；关联 Picking 的计划日期无法作为此订单列表的直接列显示。视图按订单日期升序，系统在同日记录间默认按记录 ID 排序，未能设置订单号作为第二排序字段。

## 执行指标

| 指标 | 结果 |
|---|---:|
| 总耗时 | 97.438 秒 |
| Responses 请求 | 17 次 |
| Function Calling | 16 次：`describe_model` 8、`search_records` 4、`create_view` 4；未调用 `discover_models` |
| 工具失败 | 5 次，均为同一 `display_name` 非存储排序字段错误 |
| Token | 输入 113,100；输出 6,365；缓存输入 102,826（包含于输入 Token） |
| Responses 请求耗时合计 | 95.487 秒 |
| 本地工具耗时合计 | 149 毫秒 |
| sample 查询返回模型的行数 | 5 行样本；完整40条没有传给模型 |
| 本地查询 | `source_count=40`，`result_count=40`，模型只接收本地引用及计数 |
| List View | Action 985；工具返回40条；真实浏览器已打开 |

第1轮的总耗时为80.572秒、12次 Responses、13次 Function Calling、输入/输出/缓存 Token 为77,841/6,055/67,682。两轮月份和任务文本不同，这些数字只作运行量参考，不据此归因任务表现变化。

## 逐次 Responses 链路

| Req | API耗时 | 输入 / 输出 / 缓存 Token | 工具调用 | 本次可见进展 |
|---:|---:|---:|---|---|
| 1 | 4.065s | 3,177 / 109 / 0 | `describe_model` | 从入库订单 Mapping 指定的模型开始，查询任务字段。|
| 2 | 4.102s | 3,545 / 187 / 3,174 | `describe_model` | 继续尝试订单编号、客户参考及到货日期字段。|
| 3 | 5.387s | 3,875 / 227 / 3,542 | `describe_model` | 继续探索编号和日期候选字段。|
| 4 | 5.086s | 4,160 / 321 / 3,872 | `describe_model` | 扩展到货日期候选字段查询。|
| 5 | 6.801s | 4,508 / 580 / 4,157 | `describe_model` | 继续查询预计到货日期的候选字段。|
| 6 | 5.390s | 5,115 / 377 / 4,505 | `describe_model` | 找到订单日期、Reference、Project、Stock Picking、实际入库日期等字段。|
| 7 | 4.096s | 5,712 / 103 / 5,112 | `describe_model` | 查询 `stock.picking` 的计划日期及入库关联字段。|
| 8 | 5.163s | 6,110 / 336 / 5,709 | `search_records` | 首次本地查询按 `display_name` 排序失败，错误指出该字段非存储字段。|
| 9 | 4.314s | 6,469 / 157 / 6,107 | `search_records` | 以相同任务条件读取5条样本；查询总数40。|
| 10 | 3.900s | 7,167 / 175 / 6,466 | `search_records` | 再次带 `display_name` 排序的样本查询失败。|
| 11 | 9.371s | 7,365 / 959 / 7,164 | `search_records` | 本地执行完整查询，返回本地结果引用及40条计数，没有回传完整记录。|
| 12 | 4.876s | 8,383 / 291 / 7,362 | `create_view` | 首次建视图失败，原因仍是 `display_name` 排序不可转换为 SQL。|
| 13 | 5.254s | 8,697 / 324 / 8,380 | `describe_model` | 再次检查预计到货日期候选字段，没有发现匹配字段。|
| 14 | 6.253s | 9,048 / 537 / 8,694 | `create_view` | 改用 Stock Picking 关联字段后仍按 `display_name` 排序，继续失败。|
| 15 | 4.422s | 9,608 / 221 / 9,045 | `create_view` | 移除不可用到货日期字段并改按日期排序，创建 Action 985，返回40条。|
| 16 | 5.749s | 9,935 / 268 / 9,605 | `create_view` | 再尝试加 `display_name` 为第二排序键，失败；Action 985 保持有效。|
| 17 | 11.258s | 10,226 / 1,193 / 9,932 | 无 | 回复 Action 985、40条结果及到货日期和第二排序项限制。|

**调用继续原因：** 模型先后尝试多个订单号、到货日期字段名；查询工具明确返回非存储排序字段错误后，模型继续提交新工具调用。它之后尝试从 `stock.picking` 关联字段显示计划日期，但视图工具不接受该关联日期作为当前列表字段；随后改用订单已有字段生成视图。Action 成功后，模型又尝试设置订单号排序并收到同类错误，最终仍交付已有的 Action 985。整个过程是一条用户任务，不是人工或 Runtime 重发；未添加额外提示。

## Function Calling 逐次记录

| FC | Req | 工具 | 参数及结果摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | `world.depot.inbound.order`；查询订单号、客户、项目、客户参考、日期、状态、到货和入库日期候选。识别到 `type, project, owner, state, status, actual_inbound_date`。 | 1ms |
| 2 | 2 | `describe_model` | 同一模型尝试 `display_name, order_number, reference, client_reference` 等；识别到 `date, project_name, reference, display_name`。 | 0ms |
| 3 | 3 | `describe_model` | 尝试编号及日期候选字段；仅识别到 `project`。 | 0ms |
| 4 | 4 | `describe_model` | 再查一批计划到货/预计到货字段候选；没有字段匹配。 | 0ms |
| 5 | 5 | `describe_model` | 再查 estimated/expected arrival 候选；没有字段匹配。 | 1ms |
| 6 | 6 | `describe_model` | 请求 `stock_picking_id,date,display_name,project_name,reference,actual_inbound_date`；全部识别。 | 2ms |
| 7 | 7 | `describe_model` | 查询 `stock.picking` 的 `scheduled_date,date_deadline,date,date_done,inbound_order_id`；识别到5个关联日期/状态字段。 | 15ms |
| 8 | 8 | `search_records` | 本地查询 Hoymiles Owner、正常入库、已确认、`date >= 2026-09-01` 且 `< 2026-10-01`；排序 `date asc, display_name asc`。**失败：** `display_name` 非存储，不能转换为 SQL。 | 7ms |
| 9 | 9 | `search_records` | 同一 Domain，sample 查询字段 `display_name,owner,project_name,reference,date,actual_inbound_date,state,stock_picking_id`，排序 `date asc`、limit 5；总数40，返回5行样本。 | 50ms |
| 10 | 10 | `search_records` | 同一 Domain，加入 `stock_picking_id.scheduled_date` 并按 `display_name` 排序。**失败：** 非存储排序字段。 | 6ms |
| 11 | 11 | `search_records` | 同一 Domain 用 `result_mode=local`、排序 `date asc`；创建本地 `result_ref`，40条源记录及40条结果记录。 | 4ms |
| 12 | 12 | `create_view` | 尝试显示 `stock_picking_id.scheduled_date`，按 `date asc, display_name asc`。**失败：** `display_name` 非存储，不能转换为 SQL。 | 1ms |
| 13 | 13 | `describe_model` | 查询更多 appointment/expected-arrival 等字段名；没有字段匹配。 | 0ms |
| 14 | 14 | `create_view` | 字段改为 `stock_picking_id` 关系本身，但排序仍含 `display_name`。**失败：** 非存储排序字段。 | 2ms |
| 15 | 15 | `create_view` | 使用 `display_name,owner,project_name,reference,date,stock_picking_id,actual_inbound_date,state`，排序 `date asc` 和本地结果引用；成功创建 Action 985，`record_count=40`，最终排序为 `date asc, id asc`。 | 46ms |
| 16 | 16 | `create_view` | 再次请求 `date asc, display_name asc` 以满足单号排序。**失败：** 非存储排序字段。 | 14ms |

`execution.json` 保存了每次 Responses 的实际输入、可见输出、Token、耗时，以及每次 Function Calling 的完整工具参数和结果。5条 sample 记录值已从交付证据中脱敏；完整40条没有传给模型。原始诊断日志仍保留在 `debug_logs/odoo_181.log`，文件权限为600。

## 范围与验收边界

- 首个 Responses 请求的 Mapping/Skill 内容与第1轮逐字一致：`contact.md`、`project.md`、`inbound_order.md` 和 `inbound_order/SKILL.md`。模型直接使用 `world.depot.inbound.order`，没有调用 `discover_models`。
- 用户确认本轮40条订单的业务范围正确。没有进行独立 Oracle 或逐行业务数据核对。
- 浏览器确认 Action 985 页面可打开。视图未包含独立到货日期；单号未能作为日期之后的第二排序键。
- 本轮没有修改代码、持久 Prompt、Mapping、Skill、Tool Schema 或模型配置。PVT-03 第2轮至此结束，没有进入下一项。

## 证据

- [`execution.json`](execution.json)：逐次 API 与工具链路；样本行值脱敏。
- [`integrity-check.json`](integrity-check.json)：第1轮与本轮的模型、指令、Tool Schema、Mapping/Skill 内容及输出 Token 上限对照。
- [`user_prompt.txt`](user_prompt.txt)、[`browser-summary.json`](browser-summary.json)：提交文本及浏览器交付状态。
- [`before-send.png`](before-send.png)、[`after-send.png`](after-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实界面证据。
- 原始 Runtime 日志：`debug_logs/odoo_181.log`，文件权限600。
