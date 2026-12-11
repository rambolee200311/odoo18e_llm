# PVT-05：当前库存查询（第五轮，修订提示）

日期：2026-12-07（Asia/Shanghai）  
模型：`gpt-6-luna`；数据库：`odoo18e_llm`  
Thread：52；用户消息：76；Runtime Run ID：`0ab1f360153541c3b88c1013fe08822c`  
结果：**Agent 创建并交付 674 条 `stock.quant` 记录的原生 List View；链接可打开。产品编码与名称没有拆成单独列，排序没有用产品编码字段。没有检查库存行值，业务准确性由用户判断。**

## 提示词修改

本轮按用户新给的文本提交。相较前四轮，明确将 Sunrise 作为“产品大类”，不再只说 Sunrise 产品：

> 查询 Sunrise 产品大类的产品当前仓库内数量大于 0 的实际库存。  
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。  
> 按仓库、库位、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

在真实 Odoo Agent UI 的新 Thread 中只提交一次。运行模型为 GPT-6 Luna；未附加技术提示或人工干预，没有重试。

## Runtime 与知识加载

本轮 Odoo 服务 PID 41473 监听 8091。运行恢复了常规关键词选择逻辑，没有修改代码、Mapping、Skill、Prompt 模板、工具定义或 View Generator。`agent_runtime.py` SHA-256 为 `faa6856588bbba235e7eafe92d095fb61ad64604b407da61dab7095a618574c9`。

首个 Responses 输入正文长 16,571 字符，完整包含：

- Mapping：`product.md`、`stock.md`
- Skill：`stock/SKILL.md`

其余四份 Mapping 和三份其他 Skill 没有进入本次模型上下文。Product Mapping 没有关联 Skill。输入文件内容已逐字与工作区文件核对，哈希见 [`knowledge-load-check.json`](knowledge-load-check.json)。

## 执行统计

| 指标 | 第五轮 |
|---|---:|
| Responses 请求 | 5 |
| Function Calling | 8（成功 8，失败 0） |
| 总耗时 | 33.479 秒 |
| Responses 请求耗时合计 | 31.582 秒 |
| 工具执行耗时合计 | 0.141 秒 |
| 输入 Token | 48,505（缓存 37,402，已包含在输入中） |
| 输出 Token | 2,064 |
| 输入 + 输出 Token | 50,569 |

### 逐次 Responses 链路

缓存输入是总输入 Token 的子集。后续请求接续原生 Conversation，并包含相应工具结果。

| 请求 | 输入 / 缓存 / 输出 Token | API 耗时 | Function Calling 与可见结果 |
|---:|---:|---:|---|
| 1 | 8,235 / 0 / 166 | 6.491 秒 | 并行调用 `describe_model(stock.quant)` 和 `search_records(product.category)`；第一个查库存字段，第二个用类别名称精确匹配 Sunrise，返回 0 条。 |
| 2 | 8,808 / 8,232 / 456 | 5.879 秒 | 并行调用 4 个工具：类别名称 `ilike Sunrise` 找到 1 个类别（工具结果名称 `SUNRISE`、完整名称 `All / SUNRISE`、ID 22）；查询 `stock.quant`、`stock.lot` 和 `product.product` 元数据，了解库存直接字段、批次保质期及产品编码/名称字段。 |
| 3 | 9,862 / 8,805 / 591 | 7.232 秒 | `search_records` 以 `product_categ_id child_of 22`、内部库位、`quantity > 0` 在本地查询 `stock.quant`，返回本地 `result_ref`，工具报告 674 条。完整记录集没有传给模型。 |
| 4 | 10,509 / 9,859 / 466 | 6.461 秒 | `create_view` 用本地 `result_ref` 创建 Action 995，工具返回 674 条 Quant、视图字段和排序。 |
| 5 | 11,091 / 10,506 / 385 | 5.519 秒 | 无工具调用；模型回复 Action 995 链接及字段限制，Run 完成。 |

每次继续请求都是把前次 Function Calling 的工具结果交回模型；第 5 次收到 `create_view` 结果后，模型直接回复用户。模型私有推理不可见，不对其内部思考作推断。

### Function Calling 参数和结果

| Call | 请求 | 工具及参数 | 结果 / 耗时 |
|---:|---:|---|---|
| 1 | 1 | `describe_model(stock.quant)`；字段 `product_id, location_id, warehouse_id, package_id, lot_id, quantity, product_uom_id, product_categ_id, on_hand` | 返回 9 个相关字段元数据；5 ms。 |
| 2 | 1 | `search_records(product.category)`；Domain `name = Sunrise`；字段 `name, complete_name, parent_id`；排序 `complete_name asc`；limit 100 | 0 条；2 ms。 |
| 3 | 2 | `search_records(product.category)`；Domain `name ilike Sunrise`；同上字段和排序 | 1 条，工具返回类别 `SUNRISE`、`All / SUNRISE`、ID 22；2 ms。 |
| 4 | 2 | `describe_model(stock.quant)`；请求 `default_code, product_name, product_code, expiration_date, warehouse_id, location_id, package_id, lot_id, quantity, product_uom_id` | 返回可读的 Quant 直接字段元数据；0 ms。 |
| 5 | 2 | `describe_model(stock.lot)`；字段 `name, expiration_date` | 返回批次号及保质期字段；3 ms。 |
| 6 | 2 | `describe_model(product.product)`；字段 `default_code, name, display_name` | 返回产品编码、名称和显示名称字段元数据；0 ms。 |
| 7 | 3 | `search_records` 本地模式；`stock.quant`；Domain `product_categ_id child_of 22`、`location_id.usage = internal`、`quantity > 0`；Order `warehouse_id asc, location_id asc, package_id asc, product_id asc` | 生成 `result_ref`；工具报告 `source_count = result_count = 674`；69 ms。无完整 ID 列表或记录行回传。 |
| 8 | 4 | `create_view`；`stock.quant`；同一类别/内部库位/正数量 Domain；字段 `warehouse_id, location_id, package_id, product_id, lot_id, expiration_date, quantity, product_uom_id`；Order 同上；使用 `result_refs` | 成功：Action 995、View 3446，工具报告 674 条；实际顺序再追加 `id asc`；60 ms。 |

## 最终交付与 UI 检查

Agent 返回 `/odoo/action-995`。通过真实浏览器点击 Agent 的链接后成功打开，页面标题为 `[BeeSmart Agent Action] 2 Sunrise 产品当前正数库存`。

浏览器表头为：`Warehouse`、`Location`、`Package`、`Product`、`Lot/Serial Number`、`Expiration Date`、`Quantity`、`Unit of Measure`。只检查链接、页面标题和列头，没有读取库存行值。

Agent 明确说明列表模型没有独立产品编码列：编码与名称未拆分展示，且按 `product_id` 关联字段排序，不是产品编码字段排序。故本轮完成了列表链接交付，但展示字段和排序仍未全部满足文字要求。

## 用户指定的独立 ORM 查询

在第四轮结束后，你要求使用产品类别名称包含 Sunrise、在手数量大于 0 查询。我另以 Thread 用户 ID 2 的权限，用 Odoo ORM 执行：

```python
model = product.product
domain = [('categ_id.name', 'ilike', 'sunrise'), ('qty_available', '>', 0)]
```

返回 82 个 `product.product`。此查询发生在 Agent Run 外，没有输入模型上下文。它查询的是在手产品数量；第五轮 Agent 查询的是 `stock.quant` 库存明细，工具报告 674 条 Quant，两者模型粒度不同。没有进一步比较或展开记录行。

## 与前四轮对照

| 轮次 | 用户任务文本 / 实际知识上下文 | Responses / 工具 | 耗时 | 输入 / 输出 / 总 Token | 结果摘要 |
|---:|---|---:|---:|---:|---|
| 1 | Sunrise 产品；Product + Stock Mapping，无 Skill | 13 / 18 | 74.323 秒 | 63,562 / 4,706 / 68,268 | Action 990；工具曾报告 674 条；缺保质期，产品编码/名称未拆列。 |
| 2 | 同第一轮；Product + Stock Mapping；Skill 文件未实际加载 | 15 / 19 | 93.325 秒 | 106,175 / 4,281 / 110,456 | Action 992；工具曾报告 674 条；多次工具错误。 |
| 3 | 同第一轮；Product + Stock Mapping + Stock Skill | 9 / 10 | 56.384 秒 | 94,953 / 3,072 / 98,025 | Action 993；工具和 Agent 报告 0 条。 |
| 4 | 同第一轮；全部六份 Mapping + 四份 Skill | 4 / 3 | 23.634 秒 | 99,136 / 1,183 / 100,319 | Action 994；你判定结果 0 条且范围错误；Agent 按产品名称匹配 Sunrise。 |
| 5 | 明确 Sunrise 是产品大类；Product + Stock Mapping + Stock Skill | 5 / 8 | 33.479 秒 | 48,505 / 2,064 / 50,569 | Action 995；工具报告类别 22 下有 674 条正库存 Quant；链接可打开。 |

缓存输入分别为：R1 55,527；R2 94,294；R3 82,712；R4 73,388；R5 37,402。缓存数已包含在输入 Token 内。

第五轮与第四轮比较时，提示词、Mapping/Skill 选择范围同时不同，因此不能把差异归因于单一因素。第五轮与第三轮使用同样的 Product/Stock Mapping 和 Stock Skill，主要变化是任务明确写出“产品大类”；第五轮 Agent 随后查询 `product.category`，通过 `child_of 22` 执行库存集合查询。第四轮全量上下文显著缩短了工具链，但用户判定结果错误；第五轮更长，但类别查询和本地库存查询都得到工具返回结果。

## 链路分析

- **提示词语义：** 加上“产品大类”后，Agent 从类别模型查找 `Sunrise`，而不是将 Sunrise 当作产品名称。精确匹配先返回 0，接着大小写不敏感匹配找到 SUNRISE 类别，再使用类别及子类别 Domain 查询。
- **知识加载：** Product/Stock Mapping 与 Stock Skill 的实际文件内容进入了本次请求。没有加载 Project、Inbound 或 Outbound Mapping/Skill。完整文件由 `knowledge-load-check.json` 记录。
- **工具和数据流：** 调用链是“描述库存字段并查类别 → 扩展类别匹配并发现相关字段 → 本地查 674 个 Quant → 创建 View → 回复”。完整 Quant 行集保留在 Odoo，本地 `result_ref` 交给 View Generator，没有传给模型。
- **模型输出：** 5 次 Responses、8 个工具调用，未发生工具错误。模型探索了精确/不区分大小写两种类别名匹配、库存字段、批次/产品字段，然后一次建立 View。
- **交付边界：** Action 可打开，工具提供 674 条记录数；我未核对任何库存值。产品编码独立列与产品编码排序仍未实现，由用户判断整体业务结果。

本轮只执行修订后的 PVT-05；没有进入 PVT-06。

## 证据文件

- [`runtime-trace.json`](runtime-trace.json)：逐请求输入、可见输出、工具调用参数/结果及 Token/耗时。
- [`knowledge-load-check.json`](knowledge-load-check.json)：首个请求中的 Mapping/Skill 文件及哈希核验。
- [`execution-summary.json`](execution-summary.json)：统计、Action 和浏览器信息。
- [`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：Odoo UI 截图。
- [第四轮报告](../round-04/report.md)及其四轮比较；[第三轮报告](../round-03/report.md)。
