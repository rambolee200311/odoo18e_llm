# PVT-06：入库订单产品明细（第三轮）

日期：2026-12-07（Asia/Shanghai）  
模型：`gpt-6-luna`；数据库：`odoo18e_llm`  
Thread：55；用户消息：82；Runtime Run ID：`cad0b7a6d48e443e93c3b0cddd25da70`  
结果：**Action 997 已创建并在真实浏览器打开。列表包含订单、托盘组、托盘号、产品和单托数量，但没有计算实际订单数量，也缺少订单参考号、独立产品编码和计量单位。没有核查业务行值。**

## 本轮提示词与执行边界

本轮使用用户修订的 2026 年 8 月任务，并保留上一轮明确的数量公式：

> 查询 Hoymiles 客户 2026 年 8月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、产品编码、产品名称、产品实际订单数量及计量单位。注意产品数量=托盘数量*单托盘上的产品数量。  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

通过真实 Odoo Agent UI 在新 Thread 中只提交一次，使用 GPT-6 Luna。未追加技术字段或 Domain 提示，没有人工干预、重试或切换模型。

## 实际加载的 Mapping 与 Skill

首个 Responses 输入正文为 34,723 字符；逐字核验确认加载：

- Mapping：`contact.md`、`inbound_order.md`、`product.md`、`stock.md`
- Skill：`inbound_order/SKILL.md`、`stock/SKILL.md`

未加载 Outbound Order 和 Project Mapping/Skill。哈希及首请求包含性见 [`knowledge-load-check.json`](knowledge-load-check.json)。

## 执行统计

| 指标 | 第三轮 |
|---|---:|
| Responses 请求 | 4 |
| Function Calling | 6（成功 6，失败 0） |
| 总耗时 | 30.967 秒 |
| Responses 请求耗时合计 | 29.591 秒 |
| 工具执行耗时合计 | 0.059 秒 |
| 输入 Token | 72,469（缓存输入 52,622，已包含在输入中） |
| 输出 Token | 1,998 |
| 输入 + 输出 Token | 74,467 |
| Action / View | 997 / 3448 |

### 逐次 Responses 链路

缓存输入 Token 是输入 Token 的子集。

| 请求 | 输入 / 缓存 / 输出 Token | API 耗时 | Function Calling / 结果 |
|---:|---:|---:|---|
| 1 | 17,025 / 0 / 239 | 6.220 秒 | `discover_models` 搜索订单子行是否有任务所需的日期、订单号、托盘、产品和计算后数量字段；0 个候选。 |
| 2 | 17,293 / 17,022 / 218 | 5.572 秒 | 并行 `describe_model` 4 次：托盘产品子行、托盘组、入库订单主表、产品模型。 |
| 3 | 18,313 / 17,290 / 1,413 | 12.670 秒 | `create_view` 成功创建 Action 997。 |
| 4 | 19,838 / 18,310 / 128 | 5.129 秒 | 无工具调用；Agent 返回链接并声明数量及字段限制。 |

### Function Calling 参数与结果

| Call | 请求 | 工具及参数 | 结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `discover_models`；查询入库托盘产品子行是否有订单号、参考号、日期、托盘号、产品编码/名称、托盘乘单托计算数量及计量单位 | 返回 0 个候选；2 ms。 |
| 2 | 2 | `describe_model(world.depot.inbound.order.products.pallet)`；字段候选 `inbound_order_product_id, product_id, quantity, inbound_order_id, billno, reference, date, pallet_no, pallets, qty_subtotal, product_uom_id, uom_id` | 返回托盘关系、产品、单托数量、关联入库单和托盘号字段；1 ms。 |
| 3 | 2 | `describe_model(world.depot.inbound.order.product)`；字段 `inbound_order_id, pallet_no, pallets, inbound_order_product_pallet_ids` | 返回入库订单关系、托盘号、托盘数和产品子行关系；4 ms。 |
| 4 | 2 | `describe_model(world.depot.inbound.order)`；字段 `billno, reference, date, state, type, owner, inbound_order_product_ids` | 返回订单号、客户参考号、订单日期、状态、类型、货主和托盘组关系；12 ms。 |
| 5 | 2 | `describe_model(product.product)`；字段 `default_code, name, uom_id` | 返回产品编码、名称和计量单位字段；9 ms。 |
| 6 | 3 | `create_view`；模型 `world.depot.inbound.order.products.pallet`；Domain：`inbound_order_id.owner.name = Hoymiles`、订单日期 `>= 2026-08-01` 且 `< 2026-09-01`、状态 `confirm`、类型 `inbound`、产品不为空；字段 `inbound_order_id, inbound_order_product_id, pallet_no, product_id, quantity`；排序 `inbound_order_id.date asc, inbound_order_id asc, pallet_no asc, product_id asc` | 成功：Action 997、View 3448、链接 `/odoo/action-997`；实际排序在末尾追加 `id asc`；31 ms。 |

没有调用 `search_records`，没有把任何订单或产品行数据传给模型。本轮没有工具失败。

## List View 交付检查

Agent 返回 `/odoo/action-997`。点击 Agent 回复中的链接后，真实浏览器成功打开，页面标题为 `[BeeSmart Agent Action] 2 Hoymiles 2026年8月已确认正常入库订单产品明细`。

实际列头为 `Inbound Order`、`Inbound Order Pallet`、`Pallet No`、`Product`、`Quantity`。未查看记录行值。Agent 明确说明 `Quantity` 是单托数量，列表未计算“单托数量 × 托盘数量”；客户参考号、独立产品编码和计量单位也未展示。

## Agent 最终说明

Agent 表示筛选已按订单日期、Hoymiles 客户、已确认和正常入库设置；但源明细视图只提供单托数量，不支持列表中计算乘法，也无法将订单参考号、独立产品编码和计量单位作为该模型的直接列展示。因此链接没有完全满足字段和总数量要求。

## 与前两轮对比

| 指标 | 第一轮（11 月，无显式公式） | 第二轮（11 月，增加公式） | 第三轮（8 月，保留公式） |
|---|---:|---:|---:|
| Responses / Function Calls | 3 / 5 | 5 / 4（1 次失败） | 4 / 6 |
| 总耗时 | 22.951 秒 | 36.930 秒 | 30.967 秒 |
| 输入 / 输出 / 总 Token | 54,276 / 1,813 / 56,089 | 91,283 / 2,532 / 93,815 | 72,469 / 1,998 / 74,467 |
| List View | 未创建 | Action 996，3 列，数量未计算 | Action 997，5 列，数量未计算 |
| 实际知识加载 | Contact、Inbound、Product、Stock Mapping；Inbound、Stock Skill | 相同 | 相同 |

- 第一轮在模型元数据探索后未创建 View。第二轮提示词明确数量公式后，Agent 尝试 View；关系路径排序失败后改用直接字段并创建不完整视图。第三轮使用 8 月文本，先调用模型发现（0 个候选），再描述四个相关模型，最终成功创建五列 View。
- 第三轮相比第二轮少 1 次 Responses、耗时少 5.963 秒、输入和输出合计 Token 少 19,348；工具调用多 2 次且没有失败。不同月份和任务文本意味着不能把变化全部归因于单一因素。
- 三轮都没有把完整业务数据集传给模型，也没有独立检查业务记录。Link 是否对应正确业务结果由用户判断。

## 链路分析

- **模型关系：** Agent 使用 `world.depot.inbound.order.products.pallet` 作为列表模型，通过关联入库订单与货主筛选 Hoymiles、月份、确认状态和入库类型；然后描述托盘组、入库订单主表及产品模型字段。
- **View 字段选择：** 最终仅放入五个字段：订单、托盘组、托盘号、产品和 `quantity`。因此订单号/日期只以关联订单列展示，客户参考号、产品编码、计量单位没有独立列。
- **数量计算：** 虽然 Prompt 明确了乘法口径，工具并未提供计算表达式字段；模型仍选择源子行的单托 `quantity`，并在最终回复中披露这一限制。
- **工具能力与模型行为：** `discover_models` 未找到候选；`describe_model` 后，模型没有继续使用 `qty_subtotal` 或构造本地计算，而是直接用该子行字段创建 View。没有 `create_view` 错误。
- **最终状态：** 链接成功打开，但列和计算结果仍不完整；这不是数据正确性验证，也没有核对 8 月具体订单范围。

## 证据文件

- [`runtime-trace.json`](runtime-trace.json)：逐请求输入、可见输出、工具参数/结果、Token 和耗时。
- [`knowledge-load-check.json`](knowledge-load-check.json)：首个请求中 Mapping/Skill 文件及哈希。
- [`execution-summary.json`](execution-summary.json)：运行、Action 和浏览器摘要。
- [`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实 Odoo UI 证据。
- [第一轮报告](../round-01/report.md)、[第二轮报告](../round-02/report.md)。

本轮完成并停止；没有进入 PVT-07。
