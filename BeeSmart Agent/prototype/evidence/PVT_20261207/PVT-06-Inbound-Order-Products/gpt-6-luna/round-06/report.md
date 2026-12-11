# PVT-06 第六轮：入库订单产品明细

日期：2026-12-07（Asia/Shanghai）  
数据库：`odoo18e_llm`；Odoo 端口：8091；模型：GPT-6 Luna  
Thread 58 / Message 88；Run ID：`edc3b4f95a6948b2b4d9de608dcb581f`

## 结果

Agent 创建了原生 List View Action 999 并返回链接。真实浏览器成功打开 `http://127.0.0.1:8091/odoo/action-999`。交付不完整：视图只显示订单、托盘组、托盘号、产品和 `quantity` 五列；没有单独展示订单日期、客户参考号、托盘数量、产品编码、单托产品名称、单位或数量小计。最终排序也没有按指定的日期、订单号、托盘号及产品编码验证。Agent 在回复中明确说明了这些限制。

未检查任何业务行值，也没有判断记录集合是否正确。`search_records` 曾以默认 sample 模式返回总数 51 中的一条样本记录给模型；原始行值已从此证据副本中省略。完整 Runtime 原日志仍保存在 `debug_logs/odoo_181.log`，本轮起始字节偏移记录在 [log-start-offset.txt](log-start-offset.txt)。

## 本轮条件和知识加载

使用真实 Odoo Agent UI，在新 Thread 中一次性提交用户第六轮原始任务；没有追加技术答案、人工干预、重试或切换模型。模型由 Runtime 日志确认为 `gpt-6-luna`。Odoo 服务 PID 为 44461。

首个 Responses 输入实际加载：

- Mapping：Contact、Inbound Order、Product、Stock。
- Skill：Inbound Order、Stock。

没有加载 Project、Outbound Order Mapping 或对应 Skill。加载证据通过首个实际 Responses 输入中分隔的 Mapping/Skill 区段与文件内容匹配；明细见 [knowledge-load-check.json](knowledge-load-check.json)。本轮没有修改 Skill、Mapping、Prompt、Runtime 或工具定义。Inbound Skill 与上一轮相同，SHA-256：`d4ed268d06109d36158eb85942ffdc8e99bf98901ba88e50f94898677338ffb6`。

## 用户任务

> 查询 名称包含Hoymiles的 客户 2026 年 9 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、托盘数量，单托盘产品编码、单托盘产品名称、单托盘产品订单数量及计量单位，数量小计=托盘数量*单个托盘上的产品订单数量  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## 执行统计

| 指标 | 实际值 |
|---|---:|
| Responses 请求 | 6 |
| Function Calling | 7（成功5，失败2）|
| Responses API 耗时合计 | 45.575秒 |
| 本地工具执行耗时合计 | 0.139秒 |
| Runtime 总耗时 | 47.731秒 |
| UI 点击 Send 至读到最终回复 | 81.365秒 |
| 输入 Token | 117,783（缓存输入 96,246，已包含在输入中）|
| 输出 Token | 3,968 |
| 输入 + 输出 Token | 121,751 |
| Odoo Conversation 创建 | 1次 HTTP 请求；不计入 Responses 次数 |

完整逐次摘要和 Function 参数/结果见 [runtime-trace.json](runtime-trace.json)；执行汇总见 [execution-summary.json](execution-summary.json)。

## 逐次 Responses 链路

| # | 输入 / 缓存 / 输出 Token | API 耗时 | 后续动作 |
|---:|---:|---:|---|
| 1 | 17,170 / 0 / 308 | 7.094秒 | 三次并行 `describe_model`：托盘产品子行、托盘组和入库订单。没有调用 `discover_models`。|
| 2 | 18,113 / 17,167 / 1,696 | 13.225秒 | `create_view` 首次失败：排序字段含无效关系路径 `inbound_order_product_id.pallet_no`。|
| 3 | 19,832 / 18,110 / 352 | 5.186秒 | `search_records` 默认 sample 模式，按同一业务 Domain 取 `limit=1`；工具摘要为总数 51、返回1条、已截断。|
| 4 | 20,319 / 19,829 / 485 | 5.493秒 | `create_view` 再次以相同无效关系路径排序，失败。|
| 5 | 20,827 / 20,316 / 587 | 8.223秒 | 改用直接关系字段排序，`create_view` 成功，创建 Action 999。|
| 6 | 21,522 / 20,824 / 540 | 6.354秒 | 不再调用工具；回复链接并说明字段与排序限制。|

缓存输入是输入 Token 的子集，不重复加到总 Token。调用过程未把完整业务数据集或完整 ID 列表传给模型；但第3次 Responses 会收到 `search_records` 返回的一条样本记录。

## Function Calling 参数与结果

| # | 请求 | 工具及参数摘要 | 结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `describe_model(world.depot.inbound.order.products.pallet)`；候选字段含 `quantity`、`product_id`、`pallets`、`default_code`、`uom_id`、`qty_subtotal` 等。| Registry 返回直接字段 `inbound_order_product_id`、`product_id`、`quantity`、`inbound_order_id`、`pallet_no`；1ms。|
| 2 | 1 | `describe_model(world.depot.inbound.order.product)`；查询订单、`pallet_no`、`pallets`、托盘产品子行关系。| 返回托盘组的 `pallets` 及子行关系；0ms。|
| 3 | 1 | `describe_model(world.depot.inbound.order)`；查询 `billno`、`reference`、`date`、`state`、`type`、`project`。| 返回订单类型、订单号、日期、项目、客户参考号及状态元数据；1ms。|
| 4 | 2 | `create_view`；目标为托盘产品子行，Domain 使用客户名称 `ilike Hoymiles`、正常入库、已确认、订单日期 2026-09-01 至 2026-10-01；指定日期/订单号/托盘号/产品编码关系排序。| 失败：`Invalid field 'inbound_order_product_id.pallet_no' on model 'world.depot.inbound.order.products.pallet'`；10ms。|
| 5 | 3 | `search_records`；同一模型和 Domain，字段为订单、托盘组、托盘号、产品、数量，`order=id asc`、`limit=1`。| 成功；工具报告总数51、返回1条、`is_truncated=true`；57ms。样本字段值未复制到报告或 Trace。|
| 6 | 4 | `create_view`；保留业务 Domain，排序改为产品直接字段，但仍含 `inbound_order_product_id.pallet_no`。| 同一无效字段错误；2ms。|
| 7 | 5 | `create_view`；同一业务 Domain，字段 `inbound_order_id, inbound_order_product_id, pallet_no, product_id, quantity`；排序 `inbound_order_id asc, inbound_order_product_id asc, product_id asc`。| 成功，Action 999 / View 3450；工具返回排序还附加 `id asc`；68ms。|

## 最终回复及浏览器交付

Agent 最终回复说明链接按客户名称包含 Hoymiles、正常入库、已确认及 2026年9月订单日期筛选，并明确表示：当前子行模型没有可直接展示的订单日期、客户参考号、托盘数量、产品编码/计量单位和计算后小计；视图只能展示订单/托盘组/产品关联及单托数量。它还说明排序没有按请求的字段顺序通过工具验证，不能保证满足要求。

最终链接：`http://127.0.0.1:8091/odoo/action-999`。真实浏览器打开成功，页面标题为 `[BeeSmart Agent Action] 2 Hoymiles 2026年9月已确认正常入库产品明细`；列标题为 `Inbound Order`、`Inbound Order Pallet`、`Pallet No`、`Product`、`Quantity`。没有读取或比较行值。浏览器核验见 [browser-check.json](browser-check.json)，最终 Agent 回复截图见 [final-response.png](final-response.png)，提交前截图见 [before-send.png](before-send.png)。

## 链路分析

1. Agent 根据 Mapping/Skill 直接描述目标模型，没有进行模型目录发现；元数据表明父托盘组有 `pallets`，托盘产品子行有单托 `quantity`，订单层另有参考号和日期。
2. Agent 首次创建视图时尝试按关联模型路径排序，工具两次都拒绝 `inbound_order_product_id.pallet_no`。排序问题造成两次失败和额外 Responses。
3. Agent 在第一次排序失败后查询了一个样本记录；该次工具总数为51、实际返回1条，而不是完整数据集。报告不对这条样本的业务值作判断。
4. 最终视图仍以托盘产品子行为粒度，直接显示现有字段。虽然 Skill 中已有托盘数与每托产品数的计算口径，但 View Generator 交付的列里没有托盘数量和计算后的小计，也没有把产品编码及单位作为独立字段展示。
5. Agent 通过放弃用户指定的关联排序创建了可打开的 Action，但最终顺序不能保证与请求一致。因此链接可用不等于本轮完整完成。
6. 与第5轮相比，本轮提示词明确拆分托盘数量、单托产品信息和数量小计；模型本轮进一步执行 sample 查询并创建 View，交付从“无链接”变为“部分视图”。由于提示词内容变化，Token 和链路差异不能归因于 Skill 单一因素。

## 证据文件

- [逐请求 Trace](runtime-trace.json)
- [执行摘要](execution-summary.json)
- [Mapping / Skill 首请求加载核验](knowledge-load-check.json)
- [浏览器 Action 核验](browser-check.json)
- [用户提示词](user_prompt.txt)
- [提交前截图](before-send.png)
- [最终回复截图](final-response.png)

第六轮已结束；没有重试、切换模型、修改代码/Prompt/Mapping/Skill/工具定义，也没有进入 PVT-07。
