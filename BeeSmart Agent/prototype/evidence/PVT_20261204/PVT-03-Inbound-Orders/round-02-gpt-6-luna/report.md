# PVT-03 入库订单查询：第2轮执行报告

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`  
Thread：`44`；Message：`60`；Run：`685776a2be4e4b3aa671b5b149752fd4`  
模型：`gpt-6-luna`

## 执行条件

本轮在新 Thread 中只提交一次任务，使用 GPT-6 Luna 和真实 Odoo Agent Runtime；首个 Responses 请求加载了与第1轮相同的三套 Mapping（`contact.md`、`project.md`、`inbound_order.md`）及 `inbound_order/SKILL.md`。System Prompt、Tool Schema、Runtime 文件和已加载 Mapping/Skill 内容哈希与第1轮相同。没有运行前修改代码或持久 `_INSTRUCTIONS`；按你的新文本改的是本轮用户任务提示。

本轮相对第1轮的任务文本变化：删去“排除服务订单及测试订单”；其余查询字段、日期口径、排序和 List View 要求按你提供的文本提交。没有额外技术提示、人工干预、模型切换或第二次任务提交。

## 结果

Agent 创建并返回 [Action 984 List View](http://localhost:8091/odoo/action-984)，真实浏览器打开成功。使用完整客户、类型、状态及11月日期条件的 `search_records` sample 查询返回0条；Agent 最终也报告0条。Agent 为探索订单范围另行查询了未加日期条件的订单，工具报告443条并仅返回10条样本。

页面列头包括 Display Name、Owner、Project、Reference、Order Date、Arrival Date、Manual Inbound Date、State。到货日期列本轮已显示。排序最终为订单日期升序、记录 ID 升序；Agent 明确说明第二排序项不等同于订单号升序。列表记录值未检查，业务结果由用户判断。

Agent 最终回复：

> [打开入库订单 List View](/odoo/action-984) 筛选条件为客户 Owner 名称包含 Hoymiles、正常入库、状态为已确认，且订单日期在 2026 年 11 月。当前查询结果为 **0 条**。视图列包含入库订单号、客户、项目、客户参考号、订单日期、到货日期、实际入库日期及订单状态。排序设为订单日期升序、记录 ID 升序；订单号字段无法作为此视图的排序键，因此第二排序项不等同于订单号升序。

## 第1轮对比

| 指标 | 第1轮 | 第2轮 | 变化 |
|---|---:|---:|---:|
| 总耗时 | 80.572 秒 | 50.554 秒 | -30.018 秒（-37.3%） |
| Responses 请求 | 12 | 9 | -3（-25.0%） |
| Function Calling | 13 | 8 | -5（-38.5%） |
| 输入 Token | 77,841 | 72,891 | -4,950（-6.4%） |
| 输出 Token | 6,055 | 2,756 | -3,299（-54.5%） |
| 缓存输入 Token | 67,682 | 61,718 | -5,964（-8.8%） |
| Search 样本行进入模型 | 0 | 15（5个联系人 + 10个订单样本） | +15 |
| 带完整日期条件的 Search | 0 条 | 0 条 | 相同工具计数 |
| View | Action 982，Agent 报告0条 | Action 984，Agent 报告0条 | 均交付空结果视图 |
| 日期列 | Agent 未找到可显示的到货日期字段 | 页面显示 Arrival Date（模型选择 `a_date`） | 第2轮显示该列 |
| 第二排序键 | Agent 使用记录 ID | Agent 使用记录 ID | 仍未按订单号升序 |

本轮另有一次未加日期条件的 sample 查询报告443条，返回10条并标记截断；另有一次 `res.partner` 查询返回5条样本。数据行只以 sample 形式传入模型，没有完整数据集传输。本轮有1次 View 创建失败；第1轮有2次。两轮都是单次任务，不据此认定任务完成度或业务正确性改善。

## 逐次 Responses 链路

| Req | API 耗时 | 输入 / 输出 / 缓存 Token | 工具调用 | 工具返回后的可见进展 |
|---:|---:|---:|---|---|
| 1 | 4.240s | 3,177 / 87 / 0 | `describe_model` ×1 | 查询入库订单的名称、客户、项目、客户参考、日期、状态及入库日期字段。|
| 2 | 3.925s | 3,523 / 127 / 3,174 | `describe_model` ×1 | 请求完整模型字段，继续探索订单编号、日期、确认和关联字段。|
| 3 | 6.199s | 7,664 / 476 / 3,520 | `search_records` ×1 | 使用 Owner、入库类型、已确认状态和11月日期条件，返回0条。|
| 4 | 4.096s | 8,192 / 190 / 7,661 | `search_records` ×1 | 搜索名称含 Hoymiles 的联系人，返回5条样本；模型继续查订单范围。|
| 5 | 4.339s | 8,656 / 217 / 8,189 | `search_records` ×1 | 去掉日期条件查询未取消前置条件的入库订单，返回443条总数、10条样本。|
| 6 | 4.891s | 9,845 / 316 / 8,653 | `create_view` ×1 | 首次建 View 因 `display_name` 不可用于 SQL 排序失败。|
| 7 | 4.979s | 10,184 / 218 / 9,842 | `create_view` ×1 | 改用 `reference` 排序，创建 Action 983。|
| 8 | 8.357s | 10,501 / 552 / 10,181 | `create_view` ×1 | 再将第二排序项改为记录 ID，创建最终 Action 984。|
| 9 | 7.259s | 11,149 / 573 / 10,498 | 无 | 回复最终链接、0条结果和排序限制。|

**继续请求的可观察原因：** 首次日期范围查询返回0后，模型查找了 Hoymiles 联系人样本，再用较宽的订单条件确认可查询的模型范围。随后它调用 `create_view`，收到排序字段错误后改用 `reference`；成功创建 Action 983 后又把排序第二项改成记录 ID，创建 Action 984 并回复。没有 `discover_models`，也没有人工输入。

## Function Calling 逐次记录

| FC | Req | 工具 | 参数及返回摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | 入库订单请求 `name, project, owner, client_reference, date_order, arrival_date, actual_inbound_date, state, status, type`；返回识别到的 `type, project, owner, state, status, actual_inbound_date`。 | 1ms |
| 2 | 2 | `describe_model` | 对同一模型请求完整字段；元数据中包括 `billno, date, a_date, i_date, reference, state, status, actual_inbound_date` 等字段。 | 4ms |
| 3 | 3 | `search_records` | Sample 查询 `world.depot.inbound.order`；Owner 名含 Hoymiles、`type=inbound`、`state=confirm`、`date` 在2026-11-01至2026-11-30；按 `date asc, reference asc`；总数0，返回0行。 | 26ms |
| 4 | 4 | `search_records` | Sample 查询 `res.partner` 名称含 Hoymiles；字段 `name,parent_id,commercial_partner_id`；总数5，返回5行样本。 | 16ms |
| 5 | 5 | `search_records` | Sample 查询入库订单；Owner 名含 Hoymiles、`type=inbound`、`state=confirm`，未加日期条件；读取 `display_name,reference,date,a_date,actual_inbound_date,state,project,owner`，limit10；总数443，返回10行，`is_truncated=true`。 | 27ms |
| 6 | 6 | `create_view` | 使用完整11月 Domain 和字段 `display_name,owner,project,reference,date,a_date,actual_inbound_date,state`；按 `date asc, display_name asc`。**失败：** `display_name` 非存储字段，不能转换为 SQL。 | 7ms |
| 7 | 7 | `create_view` | Domain 和字段不变；排序改为 `date asc, reference asc`；成功创建 Action 983，工具未返回记录总数。 | 36ms |
| 8 | 8 | `create_view` | Domain 和字段不变；排序改为 `date asc, id asc`；成功创建 Action 984，工具未返回记录总数。 | 29ms |

执行记录中的联系人和订单 sample 值已脱敏。Function Calling 的完整可见参数和结果摘要保存在 [`execution.json`](execution.json)。

## 验证范围

- 已确认 Runtime 加载了入库 Mapping 和 Skill；System Prompt、Tool Schema、模型及其他共同条件与第1轮相同。
- 已在真实浏览器打开 Action 984，并确认上述列头。没有查看订单行值，也没有运行独立 Oracle。
- Agent 报告0条，与带完整过滤条件的 Search 工具计数一致；是否符合真实业务由用户判断。
- 本轮没有修改代码、Mapping、Skill、Tool Schema 或持久 System Prompt。任务结束后停止，不进入 PVT-04。

## 证据

- [`execution.json`](execution.json)：9次 Responses 输入、可见输出、Token、耗时和8次工具调用；样本值已脱敏。
- [`integrity-check.json`](integrity-check.json)：系统提示、工具 Schema、加载的 Mapping/Skill 及共同文件哈希对比。
- [`before-send.png`](before-send.png)、[`after-send.png`](after-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实浏览器截图。
- 原始 Runtime 日志保留在 `debug_logs/odoo_181.log`，权限600。
