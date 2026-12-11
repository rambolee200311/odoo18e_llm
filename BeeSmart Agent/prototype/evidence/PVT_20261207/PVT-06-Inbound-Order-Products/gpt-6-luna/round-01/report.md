# PVT-06：入库订单产品明细

日期：2026-12-07（Asia/Shanghai）  
模型：`gpt-6-luna`；数据库：`odoo18e_llm`  
Thread：53；用户消息：78；Runtime Run ID：`e40b4e9e6b014030a63edb2d1cbbc17b`  
结果：**未完成交付。Agent 没有创建 View，也没有返回 List View 链接；它在字段探索后自行结束。没有工具报错，也没有读取订单或产品明细记录。**

## 原始用户任务与执行规范

在真实 Odoo Agent UI 的新 Thread 中只提交一次，内容如下：

> 查询 Hoymiles 客户 2026 年 11 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、产品编码、产品名称、产品实际订单数量及计量单位。  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

使用 `gpt-6-luna`。未附加技术字段、Domain 或模型名提示，未人工干预、未重试、未切换模型。遵守项目 AGENTS.md：使用真实 Odoo Runtime 和浏览器、由 Agent 自主探索；业务数据正确性留给用户判断。

## 实际加载的 Mapping 与 Skill

首个 Responses 输入正文长 34,703 字符。运行日志中的实际请求文本与工作区文件逐字核验后，确认加载：

- Mapping：`contact.md`、`inbound_order.md`、`product.md`、`stock.md`
- Skill：`inbound_order/SKILL.md`、`stock/SKILL.md`

未加载 `outbound_order.md`、`project.md`、Outbound Order Skill 或 Project Skill。各文件哈希和首请求包含性见 [`knowledge-load-check.json`](knowledge-load-check.json)。

## 执行统计

| 指标 | 结果 |
|---|---:|
| Responses 请求 | 3 |
| Function Calling | 5，全部成功 |
| 工具报错 | 0 |
| 总耗时 | 22.951 秒 |
| Responses 请求耗时合计 | 21.171 秒 |
| 本地工具执行耗时合计 | 0.017 秒 |
| 输入 Token | 54,276（缓存输入 35,404，已包含在输入中） |
| 输出 Token | 1,813 |
| 输入 + 输出 Token | 56,089 |
| List View / Action | 未创建 |

### 逐次 Responses 与工具调用链

缓存输入 Token 是输入 Token 的子集。下一次 Responses 接收前次字段描述结果；最后一次请求在模型输出结束时没有再调用工具。

| 请求 | 输入 / 缓存 / 输出 Token | API 耗时 | 调用及结果 |
|---:|---:|---:|---|
| 1 | 17,011 / 0 / 478 | 6.470 秒 | 并行发出 4 次 `describe_model`，分别探索托盘产品子行、托盘组、入库订单主表，以及系统中的展开明细模型。 |
| 2 | 18,399 / 17,008 / 438 | 6.183 秒 | 1 次 `describe_model`，继续检查展开明细模型是否有订单号、参考号、日期、托盘号、产品单位及相关字段；该次返回空字段列表。 |
| 3 | 18,866 / 18,396 / 897 | 8.518 秒 | 无工具调用；Agent 说明无法满足全部要求，未创建 View，结束任务。 |

### Function Calling 明细

| Call | Responses | 工具与参数 | 结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `describe_model(world.depot.inbound.order.products.pallet)`；字段候选 `inbound_order_product_id, product_id, quantity, product_uom_id, uom_id` | 返回托盘产品子行的订单产品关系、产品及 `quantity` 字段；4 ms。 |
| 2 | 1 | `describe_model(world.depot.inbound.order.product)`；字段候选 `inbound_order_id, pallet_no, pallets, inbound_order_product_pallet_ids` | 返回入库订单关系、托盘号、托盘数量及子行关系；3 ms。 |
| 3 | 1 | `describe_model(world.depot.inbound.order)`；字段候选 `billno, reference, date, state, type, owner, project` | 返回入库单号、客户参考号、订单日期、状态、类型、货主和项目元数据；8 ms。 |
| 4 | 1 | `describe_model(world.depot.inbound.order.product.details)`；字段候选 `inbound_order_id, bl_no, cntr_no, pallet_id, pallets, product_id, product_name, default_code, quantity, qty_subtotal` | 返回展开明细模型的订单、托盘、产品名、编码、数量等字段元数据；2 ms。 |
| 5 | 2 | `describe_model(world.depot.inbound.order.product.details)`；字段候选 `billno, reference, date, state, type, pallet_no, uom_id, product_uom_id, inbound_order_product_id, owner` | 所有候选字段均未在该模型直接返回；0 ms。 |

没有调用 `search_records`、`discover_models` 或 `create_view`。本轮没有查询业务记录，也没有将订单/产品数据集传给模型。

## Agent 的最终答复与失败原因

Agent 最终答复为：

> 目前无法生成符合全部要求的 List View 链接。源订单产品子行的 `quantity` 是单托数量，实际订单数量需按 `quantity × 托盘组.pallets` 计算；原生 List View 无法在此视图中完成该计算。订单日期、订单号、客户参考号和产品计量单位也不都是子行上的直接字段。虽然系统有展开明细模型，但它是按需生成、可能留有旧数据的派生表，不适合作为这次跨订单查询的可靠数据来源。因此我没有用它创建可能不准确的视图。若能接受显示单托数量，或能提供一个可实时计算订单数量并带齐所需字段的报表模型，我可以继续生成链接。

真实浏览器显示该最终回复，没有 View 链接；由于 Agent 未返回链接，本轮没有可打开的 List View 页面。

以上数量口径、展开明细模型可能留有旧数据，以及 List View 无法满足计算的说法，均是模型的最终解释。本轮只检查了字段元数据，没有独立检查源代码、展开明细表或任何业务记录，因此不把这些解释报告为独立 Oracle 验证结果。

## 链路分析

- **三层模型探索：** Agent 从入库订单主表探索到订单产品/托盘组，再到托盘产品子行；同时检查了 `world.depot.inbound.order.product.details` 展开明细模型。工具返回的字段将订单日期/单号/客户参考号放在主表，托盘号和托盘数量放在托盘组，产品与单托 `quantity` 放在更下层子行。
- **数量口径判断：** Agent 判断业务所需实际订单数量需要跨托盘组计算 `quantity × pallets`。它没有尝试把 `qty_subtotal` 放入 View，也没有尝试 `create_view`；因此“工具不能表达该计算”是模型的判断，不是一次失败的 View Generator 调用。
- **字段完整性判断：** 第二次 `describe_model` 显示候选主表字段不在展开明细模型直接字段中。模型据此未使用该派生模型作为跨模型查询来源。
- **工具能力边界：** 本轮真实证据显示 `describe_model` 能逐个发现上述模型字段；尚未验证 `create_view` 对跨模型关系字段、计算字段或该展开模型的实际支持情况，因为 Agent 没有调用它。不能把未尝试的能力认定为工具错误。
- **最终结果：** 任务失败在 Agent 未能形成一个它认可的查询模型/数量口径，未进入 View Generator。没有 Function Calling 错误、没有产品运行时数据核对、没有重试或人工修复。

## 证据

- [`runtime-trace.json`](runtime-trace.json)：逐次实际输入、可见模型输出、Function Calling 参数/结果、Token 和耗时；移除了加密 reasoning 项。
- [`knowledge-load-check.json`](knowledge-load-check.json)：实际加载 Mapping/Skill 文件及哈希。
- [`execution-summary.json`](execution-summary.json)：运行与交付状态摘要。
- [`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)：真实 Agent UI 的提交前与最终答复。

本轮完成并停止；没有进入 PVT-07。
