# PVT-06：入库订单产品明细（第二轮）

日期：2026-12-07（Asia/Shanghai）  
模型：`gpt-6-luna`；数据库：`odoo18e_llm`  
Thread：54；用户消息：80；Runtime Run ID：`b6cb35e4cf1c4b2bb1cecb94fa4bdf90`  
结果：**Action 996 已创建并在真实浏览器打开；只交付了托盘、产品、单托数量三列，数量仍未乘托盘数量，要求的订单信息列及指定排序不完整。没有检查库存/订单行值。**

## 本轮提示词修改及执行边界

第二轮只在原任务中明确了数量公式：

> 查询 Hoymiles 客户 2026 年 11 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、产品编码、产品名称、产品实际订单数量及计量单位。注意产品数量=托盘数量*单托盘上的产品数量。  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

通过真实 Odoo Agent UI 的新 Thread 只提交一次，使用 GPT-6 Luna。未加字段、模型或 Domain 技术提示，没有人工干预或重新提交。

## 实际加载的 Mapping 和 Skill

首个 Responses 输入正文为 34,725 字符；日志与本地文件核对后确认，实际加载：

- Mapping：`contact.md`、`inbound_order.md`、`product.md`、`stock.md`
- Skill：`inbound_order/SKILL.md`、`stock/SKILL.md`

没有加载 `outbound_order.md`、`project.md` 或相应的 Outbound/Project Skill。文件哈希及逐字匹配结果见 [`knowledge-load-check.json`](knowledge-load-check.json)。

## 执行统计

| 指标 | 第二轮 |
|---|---:|
| Responses 请求 | 5 |
| Function Calling | 4（成功 3，失败 1） |
| 总耗时 | 36.930 秒 |
| Responses 请求耗时合计 | 34.946 秒 |
| 工具执行耗时合计 | 0.094 秒 |
| 输入 Token | 91,283（缓存输入 71,521，已包含在输入中） |
| 输出 Token | 2,532 |
| 输入 + 输出 Token | 93,815 |
| Action / View | 996 / 3447 |

### 逐次 Responses 链路

缓存输入 Token 是输入 Token 的子集。

| 请求 | 输入 / 缓存 / 输出 Token | API 耗时 | Function Calling / 可见结果 |
|---:|---:|---:|---|
| 1 | 17,026 / 0 / 170 | 4.959 秒 | `describe_model` 探索托盘产品子行字段。 |
| 2 | 17,325 / 17,008 / 308 | 7.771 秒 | `describe_model` 查询展开明细模型中的订单、托盘、产品、编码和数量字段。 |
| 3 | 17,955 / 17,322 / 1,249 | 10.924 秒 | 首次 `create_view`，包含关联字段排序；工具拒绝该排序格式。模型收到错误后继续一次工具调用。 |
| 4 | 19,227 / 17,952 / 431 | 5.376 秒 | 第二次 `create_view` 改用直接字段排序，创建 Action 996。 |
| 5 | 19,750 / 19,224 / 374 | 5.916 秒 | 无工具调用；Agent 返回链接，并说明视图字段、数量口径及排序均不完整。 |

### Function Calling 参数与结果

| Call | 请求 | 参数摘要 | 结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `describe_model(world.depot.inbound.order.products.pallet)`；字段候选 `quantity, product_id, inbound_order_product_id` | 返回托盘产品子行的产品、单托数量及托盘组关系；1 ms。 |
| 2 | 2 | `describe_model(world.depot.inbound.order.product.details)`；字段候选 `inbound_order_id, bl_no, cntr_no, pallet_id, pallets, product_id, product_name, default_code, quantity, qty_subtotal` | 返回展开明细模型字段元数据，包括产品名称、编码、单托数量及数量小计；1 ms。 |
| 3 | 3 | `create_view`；模型 `world.depot.inbound.order.products.pallet`；过滤 Hoymiles 项目货主、2026-11-01 至 2026-12-01、入库类型、确认状态及有产品；字段 `inbound_order_product_id, product_id, quantity`；排序尝试订单日期、订单号、托盘号、产品编码关联路径。 | 失败：排序字段必须是模型上有效的字段名，工具拒绝关联路径；19 ms。 |
| 4 | 4 | `create_view`；同一模型、Domain 和字段；排序改为 `inbound_order_product_id asc, product_id asc` | 成功：链接 `/odoo/action-996`，View 3447；运行时追加 `id asc`；73 ms。 |

Runtime 报告总 Function Calling 为 4 次，其中第 3 次失败、第 4 次成功。没有 `search_records` 或 `discover_models` 调用；Agent 没有把完整业务记录集传给模型。

## List View 交付检查

Agent 返回 `/odoo/action-996`。我从 Agent 回复点击链接，真实浏览器打开成功：标题为 `[BeeSmart Agent Action] 2 Hoymiles 2026年11月已确认正常入库产品明细`。

实际表头只有 `Inbound Order Pallet`、`Product`、`Quantity`。Agent 在最终回复中也说明：当前数量仍是单托数量，没有乘托盘数；订单日期、客户参考号、计量单位没有作为列显示；排序没有明确满足订单日期、订单号、托盘号和产品编码要求。

没有查看任何业务记录行值，业务结果由用户判断。

## Agent 对本轮结果的说明

Agent 最终说明源托盘产品明细的 `quantity` 是单托数量；完整实际订单数量按用户给出的“托盘数量 × 单托数量”计算。但其选择的 List View 只能直接展示该明细模型字段，无法在 View 中完成该乘法。它仍创建了一个部分满足筛选范围的 View，并披露了字段和排序限制。

## 与第一轮对比及链路分析

| 指标 | 第一轮 | 第二轮 |
|---|---:|---:|
| 提示词 | 未明确数量公式 | 明确“托盘数量 × 单托数量” |
| Mapping / Skill | Contact、Inbound、Product、Stock；Inbound、Stock Skill | 相同，逐字加载核验通过 |
| Responses / Function Calls | 3 / 5 | 5 / 4（含 1 次工具失败） |
| 总耗时 | 22.951 秒 | 36.930 秒 |
| 输入 / 输出 / 总 Token | 54,276 / 1,813 / 56,089 | 91,283 / 2,532 / 93,815 |
| View | 未创建 | Action 996 创建并打开，但仅有三列、数量未计算、排序不完整 |

第一轮在元数据探索后直接停止，理由是数量要跨托盘计算且订单字段不在产品子行上；没有尝试 `create_view`。第二轮提示词明确公式后，模型继续探索字段并尝试交付。第一次 View 调用使用关联路径排序，被工具拒绝；模型据此改成直接模型字段排序，随后创建一个不完整的 List View。

- **业务模型理解：** 模型识别了托盘组与托盘产品子行关系，也将任务筛选放在入库订单主表关系上；通过 `inbound_order_product_id` 和 `product_id` 成功生成列表。
- **数量语义：** 提示词明确公式后，模型保留了“单托数量”作为列值，没有把它误称为总订单数量；但它没有提供计算后的数量列。
- **工具能力：** 本轮实测 `create_view` 不接受 `order` 中的关联路径；改用直接模型字段后可创建 View。计算字段、多模型字段作为独立列的能力没有在本轮实现。
- **执行结果：** 本轮由首轮的“未交付”推进到“链接可用的部分 View”，但目标字段、数量计算和完整排序仍未满足；工具失败只发生在第一次排序定义，模型随后继续并成功创建 Action。
- **核查边界：** 没有独立检查订单或产品记录，也没有验证 674/其他记录集合。本报告中的筛选及字段描述来自 Runtime 调用日志和真实浏览器表头。

## 证据文件

- [`runtime-trace.json`](runtime-trace.json)：每次请求输入、可见输出、工具参数/结果、Token 和耗时。
- [`knowledge-load-check.json`](knowledge-load-check.json)：首请求 Mapping/Skill 加载文件与哈希。
- [`execution-summary.json`](execution-summary.json)：运行、Action 和 UI 摘要。
- [`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实 Odoo UI 证据。
- [第一轮报告](../round-01/report.md)。

本轮完成并停止；没有进入 PVT-07。
