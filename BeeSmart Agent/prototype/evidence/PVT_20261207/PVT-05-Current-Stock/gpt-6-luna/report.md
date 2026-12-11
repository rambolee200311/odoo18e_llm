# PVT-05：当前库存查询执行报告

日期：2026-12-07（Asia/Shanghai）  
状态：**链接可打开；List View 未展示全部要求字段，PVT-05 部分失败**  
数据库：`odoo18e_llm`  
模型：`gpt-6-luna`  
Thread：48；用户消息：68；Runtime Run ID：`66300d061bdf49928bca128f62321bbd`

## 用户任务

本次只提交一次，原文见 [`user_prompt.txt`](user_prompt.txt)：

> 查询 Sunrise 产品当前仓库内数量大于 0 的实际库存。  
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。  
> 按仓库、库位、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## Mapping、Skill 与环境

使用 Odoo Shell ORM 只读确认 `wd_agent.model_id = gpt-6-luna`，使用已登录的 Odoo 用户和真实 Agent Runtime，在新 Thread 中通过 UI 提交任务。没有修改代码、Prompt、Mapping、Skill、工具定义或模型配置。

首个 Responses 请求包含 Product 和 Stock 两套 Mapping。项目当前没有 Product 或 Stock Business Skill；Runtime 的 Skill 对照表只将入库、出库 Mapping 与对应 Skill 关联，这两份 Skill 不适用于本任务。因此本轮**没有 Business Skill 被加载**。没有为测试临时创建 Skill，也没有注入无关订单 Skill。

## 执行统计

| 指标 | 结果 |
|---|---:|
| 总耗时 | 74.323 秒 |
| Responses 请求 | 13 次 |
| Function Calling | 18 次：`describe_model` 6、`search_records` 9、`discover_models` 1、`create_view` 2 |
| Function Calling 成功 / 失败 | 17 / 1 |
| 输入 Token | 63,562（缓存输入 55,527） |
| 输出 Token | 4,706 |
| 输入与输出合计 | 68,268（按各次 Responses usage 累加） |
| Responses 请求耗时合计 | 71.810 秒 |
| 本地工具执行耗时合计 | 0.651 秒 |

缓存输入是输入 Token 的子集。没有查询模型收费价格，因此不报告费用。

### 每次 Responses 的 Token 与耗时

| 请求 | 输入 / 缓存输入 / 输出 Token | API 耗时 | Function Calling |
|---:|---:|---:|---|
| 1 | 1,710 / 0 / 283 | 4.586 秒 | 5 次 `describe_model` |
| 2 | 3,283 / 1,707 / 276 | 6.491 秒 | 1 次 `search_records` |
| 3 | 3,607 / 3,280 / 128 | 4.039 秒 | 1 次 `search_records` |
| 4 | 3,783 / 3,604 / 157 | 4.223 秒 | 1 次 `search_records` |
| 5 | 3,988 / 3,780 / 158 | 3.840 秒 | 1 次 `search_records` |
| 6 | 4,194 / 3,985 / 149 | 4.510 秒 | 1 次 `discover_models` |
| 7 | 4,372 / 4,191 / 207 | 4.418 秒 | 3 次 `search_records` |
| 8 | 4,830 / 4,369 / 386 | 5.160 秒 | 1 次本地 `search_records` |
| 9 | 5,269 / 4,827 / 577 | 6.605 秒 | 1 次 `describe_model` |
| 10 | 6,146 / 5,266 / 576 | 7.018 秒 | 1 次失败的 `create_view` |
| 11 | 6,747 / 6,143 / 218 | 5.207 秒 | 1 次样本 `search_records` |
| 12 | 7,634 / 6,744 / 253 | 4.480 秒 | 1 次 `create_view` |
| 13 | 7,999 / 7,631 / 1,338 | 11.233 秒 | 无工具，最终答复 |

### 完整工具调用参数摘要

| Call | Responses | 工具 | 参数摘要与结果 |
|---:|---:|---|---|
| 1 | 1 | `describe_model` | `stock.quant`: `product_id, location_id, lot_id, package_id, quantity, reserved_quantity, available_quantity, owner_id`；均返回字段元数据。 |
| 2 | 1 | `describe_model` | `stock.location`: `name, complete_name, warehouse_id, usage, location_id`；均返回字段元数据。 |
| 3 | 1 | `describe_model` | `stock.quant.package`: `name, display_name, package_type_id, inbound_order_id`；均返回字段元数据。 |
| 4 | 1 | `describe_model` | `stock.lot`: `name, product_id, expiration_date, use_date, removal_date`；均返回字段元数据。 |
| 5 | 1 | `describe_model` | `product.product`: `name, default_code, product_tmpl_id, uom_id`；返回产品与计量单位字段。 |
| 6 | 2 | `search_records` | `product.product`，Domain `product_tmpl_id.name ilike Sunrise`，`limit=100`；匹配 0。 |
| 7 | 3 | `search_records` | `product.product`，Domain `name ilike Sunrise`，`limit=100`；匹配 0。 |
| 8 | 4 | `search_records` | `product.template`，Domain `name ilike Sunrise`，`limit=100`；匹配 0。 |
| 9 | 5 | `search_records` | `res.partner`，Domain `name ilike Sunrise`，`limit=100`；匹配 0。 |
| 10 | 6 | `discover_models` | 查询短语为 Sunrise 的客户/产品归属或客户专属产品库存关系；返回 0 个候选模型。 |
| 11 | 7 | `search_records` | `product.category`，Domain `name ilike Sunrise`；匹配 1。 |
| 12 | 7 | `search_records` | `stock.warehouse`，Domain `name ilike Sunrise`；匹配 1。 |
| 13 | 7 | `search_records` | `stock.location`，Domain `name ilike Sunrise`；匹配 2。 |
| 14 | 8 | `search_records`（local） | `stock.quant`；Domain `quantity > 0`、`location_id.usage = internal`、`product_id.product_tmpl_id.categ_id = 22`；按 `location_id, package_id, product_id` 排序；只返回本地引用。 |
| 15 | 9 | `describe_model` | `stock.quant`：请求仓库、产品编码/名称、库位、包装、批次和单位候选；返回该模型可读的直接字段，包括产品、单位、库位、批次、包装和数量。 |
| 16 | 10 | `create_view`（失败） | 沿关系字段拆开展示仓库、完整库位、包装号、产品编码/名称、批次和保质期，沿用 Call 14 的本地引用；失败：当前用户无法读取请求记录/字段。 |
| 17 | 11 | `search_records` | `stock.quant`，沿用 Call 14 Domain，字段为仓库、库位、包装、产品、批次、数量和单位，`limit=5`；返回 5 条样本，工具报告匹配 674 条。 |
| 18 | 12 | `create_view`（成功） | `stock.quant`，沿用 Call 14 Domain；字段 `warehouse_id, location_id, package_id, product_id, lot_id, quantity, product_uom_id`；排序 `warehouse_id, location_id, package_id, product_id` 升序；创建 Action 990。 |

## 逐次 Responses 链路

“继续请求”的解释仅基于可观察到的 Function Calling 参数和工具结果，不推断模型内部推理。每次工具调用返回后，Runtime 将结果交给下一次 Responses；第 13 次不再要求调用工具，任务结束。

| Responses | 工具调用及结果 |
|---:|---|
| 1 | 并行 `describe_model` 5 次：`stock.quant`、`stock.location`、`stock.quant.package`、`stock.lot`、`product.product`。读取库存、库位、包装、批次、产品及计量单位相关元数据。 |
| 2 | `search_records` 查产品变体的模板名称是否含 Sunrise；返回 0 条。 |
| 3 | `search_records` 查产品变体名称是否含 Sunrise；返回 0 条。 |
| 4 | `search_records` 查产品模板名称是否含 Sunrise；返回 0 条。 |
| 5 | `search_records` 查联系人名称是否含 Sunrise；返回 0 条。 |
| 6 | `discover_models` 搜索 Sunrise 客户/产品目录/库存关系；返回 0 个模型。 |
| 7 | 并行 `search_records` 3 次：产品类别、仓库、库位名称匹配 Sunrise。工具分别报告 1、1、2 条匹配。 |
| 8 | `search_records` 本地模式查询 `stock.quant`，条件为数量大于 0、内部库位、产品类别 ID 22；返回本地 `result_ref`，没有返回完整记录集或 ID 列表。 |
| 9 | `describe_model` 再查 `stock.quant` 的仓库、产品编码/名称、库位、包装、批次、计量单位等候选字段；返回该模型可读取的直接字段。 |
| 10 | `create_view` 尝试通过关系路径拆开展示库位、包装、产品和批次字段，包括批次保质期；失败，错误为当前用户无法读取请求中的一个或多个字段。 |
| 11 | `search_records` 样本模式查询同一库存范围，`limit=5`；工具报告匹配 674 条并返回最多 5 条样本。样本内容未用于独立数据核查。 |
| 12 | `create_view` 使用本地 `result_ref` 成功创建 `/odoo/action-990`。显示字段为 `warehouse_id`、`location_id`、`package_id`、`product_id`、`lot_id`、`quantity`、`product_uom_id`；排序为仓库、库位、包装、产品升序，Runtime 追加 `id asc` 稳定排序。 |
| 13 | 无 Function Call，Agent 返回最终答复。 |

本轮没有将完整库存数据集传给模型。模型收到一次最多 5 条的样本查询结果；此前本地结果只返回执行范围内的 `result_ref`。

## 最终交付与真实浏览器结果

Agent 返回的链接为 [`http://127.0.0.1:8091/odoo/action-990`](http://127.0.0.1:8091/odoo/action-990)。我点击 Agent 的 **Open Odoo List View** 按钮，在真实浏览器中打开该页面；页面正常加载。只查看了页面标题和列标题，没有查看或比较库存记录值。

页面实际列标题为：`Warehouse`、`Location`、`Package`、`Product`、`Lot/Serial Number`、`Quantity`、`Unit of Measure`。与任务相比，保质期没有独立列；产品编码和产品名称也没有分成两列。Agent 最终答复说明它把 Sunrise 解释为产品分类，并称当前库存范围为内部库位中数量大于 0 的 `stock.quant`，共 674 条；该业务含义和记录集合未由我独立核验。截图见 [`assistant-result.png`](assistant-result.png) 和 [`list-view-opened.png`](list-view-opened.png)。

因此，本轮成功创建并打开了原生 List View，但展示字段不完整；是否按用户业务含义正确筛到 Sunrise 库存，留由用户判断。

## 结果分析

- Product/Stock Mapping 被加载，但没有对应的库存 Business Skill；这是本轮 Skill 条件的实际缺口。
- Agent 最初把 Sunrise 分别作为产品名、联系人/客户名探索，之后调用 `discover_models`，再检查产品分类、仓库和库位。任务提示没有提供技术字段或 Sunrise 的业务含义。
- Agent 用本地 `stock.quant` 查询处理完整集合，完整数据和 ID 没有进入模型上下文；之后的一次样本查询最多返回 5 条。
- 首次 `create_view` 因请求字段不可读而失败。Agent 将输出字段改为直接关系字段后创建了 View，但没有把 `lot_id.expiration_date` 放入最终字段，也没有拆分产品编码与名称。
- 最终链接在真实浏览器可用，排序参数覆盖仓库、库位、包装及产品；页面标题为 `[BeeSmart Agent Action] 2 Sunrise 产品当前库存（数量大于 0）`。

本次仅执行 PVT-05，没有进入下一项，也没有独立核对业务记录正确性。

## 证据文件

- [`environment`](preflight.json)：数据库、Mapping 哈希、Skill 可用性及运行前状态
- [`mapping-sha256.json`](mapping-sha256.json)
- [`log-start-offset.txt`](log-start-offset.txt)：本轮诊断日志起始偏移
- [`user_prompt.txt`](user_prompt.txt)
- [`assistant-result.png`](assistant-result.png)
- [`list-view-opened.png`](list-view-opened.png)
