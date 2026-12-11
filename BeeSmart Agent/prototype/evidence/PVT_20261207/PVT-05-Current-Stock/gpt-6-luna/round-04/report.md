# PVT-05：当前库存查询（第四轮）

日期：2026-12-07（Asia/Shanghai）  
状态：**Agent 创建并交付可打开的原生 List View；用户判定筛选结果为空且业务范围错误。列表也未分开展示产品编码/名称，未按产品编码排序。**  
数据库：`odoo18e_llm`；模型：`gpt-6-luna`  
Thread：51；用户消息：74；Runtime Run ID：`b4f876b806aa412286cbc063932afc8e`

## 本轮实验变量及服务状态

本轮只改变 Mapping/Skill 选择方式：临时取消关键词相关性筛选，使 Runtime 将当前登记的全部六份 Mapping 和四份 Skill 放入首个 Responses 输入。模型与参数、用户任务、Mapping/Skill 文件内容、Prompt、Tool Schema、Runtime 执行循环及 View Generator 均未修改。

本轮结束后，`agent_runtime.py` 已恢复为运行前源码，SHA-256 为 `faa6856588bbba235e7eafe92d095fb61ad64604b407da61dab7095a618574c9`，并通过 Python 语法编译检查。Odoo 已再次重启以载入原关键词选择逻辑；服务当前由 PID 41473 监听 8091。未升级模块、未新建数据库。实验结果不用于确定最终知识加载架构。

运行本轮时 Odoo PID 41199 监听 8091，配置使用原 `odoo.conf` 和 `odoo18e_llm` 数据库。任务日志时间为 16:18:23.186–16:18:46.820（当地时间），耗时 23.634 秒。

## 原始用户任务

真实 Odoo Agent UI、新 Thread，只提交一次，未附加技术提示：

> 查询 Sunrise 产品当前仓库内数量大于 0 的实际库存。  
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。  
> 按仓库、库位、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## 首个请求实际加载的 Mapping 和 Skill

首个 Responses 请求输入正文为 49,658 字符。核对日志中的实际输入与运行文件后，以下十个文件全文均逐字出现在首个请求；各文件哈希见 [`knowledge-load-check.json`](knowledge-load-check.json)。

- Mapping：`contact.md`、`inbound_order.md`、`outbound_order.md`、`product.md`、`project.md`、`stock.md`
- Skill：`inbound_order/SKILL.md`、`outbound_order/SKILL.md`、`project/SKILL.md`、`stock/SKILL.md`

Contact 和 Product Mapping 没有相应 Skill 文件；其余四份为当前已登记且存在的 Skill。没有业务记录行或完整库存 ID 列表进入模型。

## 执行统计

| 指标 | 第四轮 |
|---|---:|
| Responses 请求 | 4 |
| Function Calling | 3（成功 3，失败 0） |
| 总耗时 | 23.634 秒 |
| Responses 请求耗时合计 | 19.942 秒 |
| 本地工具耗时合计 | 0.073 秒 |
| 输入 Token | 99,136（缓存 73,388，已包含在输入中） |
| 输出 Token | 1,183 |
| 输入 + 输出 Token | 100,319 |
| 模型 | `gpt-6-luna` |

### 每次 Responses 请求

缓存 Token 是输入 Token 的子集。请求使用原生 Conversation 延续先前上下文；后续请求的输入由对话上下文和对应工具结果组成。

| 请求 | 输入 / 缓存 / 输出 Token | API 耗时 | 可见输入/输出及后续动作 |
|---:|---:|---:|---|
| 1 | 23,860 / 0 / 169 | 4.550 秒 | 输入为原始任务、页面上下文 `{}`、全部六份 Mapping 与四份 Skill；输出 `describe_model(stock.quant)`，请求仓库、库位、包装、产品、批次、数量、单位及模板关联字段。 |
| 2 | 24,365 / 23,857 / 457 | 6.276 秒 | 输入包含前次 `describe_model` 返回的字段元数据；输出第二次 `describe_model(stock.quant)`，再询问编码、名称、保质期等字段候选。 |
| 3 | 25,172 / 24,362 / 458 | 5.557 秒 | 输入包含第二次字段描述结果；输出 `create_view`，按 Sunrise 名称、正库存及内部库位条件创建列表。 |
| 4 | 25,739 / 25,169 / 99 | 3.559 秒 | 输入包含 Action/View 创建结果；无工具调用，模型返回链接和视图摘要，Run 完成。 |

继续请求的可观察原因是上一轮 Function Calling 必须先把工具结果送回模型：模型先后要求两次元数据描述、一次 `create_view`，收到创建结果后结束。模型私有推理未记录为可读文本；`runtime-trace.json` 保存完整请求输入、可见输出、工具调用参数/结果和计量信息，省略加密 reasoning 项。

### Function Calling 明细

| Call | Responses | 工具及参数 | 结果与耗时 |
|---:|---:|---|---|
| 1 | 1 | `describe_model`；模型 `stock.quant`；字段 `warehouse_id, location_id, package_id, product_id, lot_id, quantity, product_uom_id, product_tmpl_id` | 成功，返回字段类型和关联元数据；3 ms。 |
| 2 | 2 | `describe_model`；模型 `stock.quant`；字段候选 `default_code, name, expiration_date, product_name, product_code, lot_expiration_date, warehouse_id, location_id, package_id, product_id, lot_id, quantity, product_uom_id` | 成功，返回该模型可用字段元数据；1 ms。 |
| 3 | 3 | `create_view`；名称 `Sunrise 当前正库存`；`list`；模型 `stock.quant`；Domain：`product_id.name ilike Sunrise`、`quantity > 0`、`location_id.usage = internal`；显示 `warehouse_id, location_id, package_id, product_id, lot_id, expiration_date, quantity, product_uom_id`；请求排序 `warehouse_id asc, location_id asc, package_id asc, product_id asc`。 | 成功：Action 994、View 3445、链接 `/odoo/action-994`；实际排序另追加 `id asc`；69 ms。 |

没有调用 `search_records` 或 `discover_models`。Agent 用 `product_id.name ilike Sunrise` 作为筛选，没有按产品类别名称筛选。该 Domain 没有被修改或重试。

## 最终交付、用户判断和单独 ORM 查询

Agent 返回 `/odoo/action-994`。真实浏览器点击链接后，新标签正常打开，标题为 `[BeeSmart Agent Action] 2 Sunrise 当前正库存`。表头为 `Warehouse`、`Location`、`Package`、`Product`、`Lot/Serial Number`、`Expiration Date`、`Quantity`、`Unit of Measure`。只查看链接、标题和表头，没有检查记录行值。

你明确判定第四轮结果为 0 条且业务范围错误。`create_view` 工具日志没有返回记录数；该业务判定来源于用户，不是本轮 Runtime 的计数或我的独立核对。

之后你明确要求用类别名 Sunrise、在手数量大于 0 查询。我单独使用 Odoo ORM，在 Thread 所属用户（用户 ID 2）权限下查询：

```python
model = product.product
domain = [('categ_id.name', 'ilike', 'sunrise'), ('qty_available', '>', 0)]
```

结果为 **82 个产品**。该查询发生在 Agent Run 结束之后，不属于 PVT-05 第四轮，不进入模型上下文，也不计入 Responses、工具调用、Token 或耗时。它与原 Agent 使用的 `product_id.name ilike Sunrise` 不同，支持你对原筛选条件错误的判断。没有展开产品记录或做其他数据核对。

列表链接可打开，但产品编码和产品名称没有分成两列；排序为 `warehouse_id, location_id, package_id, product_id, id` 升序，没有按产品编码排序。业务结果由用户判断。

## 四轮对照

| 轮次 | 实际加载的知识 | Responses / 工具调用 | 耗时 | 输入 / 输出 / 合计 Token | 结果 |
|---:|---|---:|---:|---:|---|
| 1 | Product + Stock Mapping；无 Skill | 13 / 18 | 74.323 秒 | 63,562 / 4,706 / 68,268 | Action 990；工具曾报告 674 条；产品编码/名称未拆列，缺保质期；无独立业务核对。 |
| 2 | Product + Stock Mapping；要求的 Stock、Project Skill 实际未加载 | 15 / 19 | 93.325 秒 | 106,175 / 4,281 / 110,456 | Action 992；工具曾报告 674 条；有工具错误；产品编码/名称未拆列。 |
| 3 | Product + Stock Mapping + Stock Skill；Project Mapping/Skill 未被关键词选中 | 9 / 10 | 56.384 秒 | 94,953 / 3,072 / 98,025 | Action 993；工具和 Agent 报告 0；没有独立核对。 |
| 4 | 六份 Mapping + 四份 Skill 全文均加载 | 4 / 3 | 23.634 秒 | 99,136 / 1,183 / 100,319 | Action 994；用户判定 0 条且业务范围错误；列表编码/名称未拆列、未按产品编码排序。事后按用户指定类别/在手 Domain 查到 82 个产品。 |

缓存输入 Token：R1 55,527；R2 94,294；R3 82,712；R4 73,388。每轮合计为各 Responses 输入和输出 Token 之和，缓存输入不重复计入。

相较第三轮，第四轮少 5 次 Responses、少 7 次工具调用，快 32.750 秒；输入多 4,183 Token、输出少 1,889 Token、总量多 2,294 Token。首请求从 8,231 输入 Token 增至 23,860；输入正文从约 16,566 字符增至 49,658 字符。相较第一轮，快 50.689 秒、少 15 次工具调用，但总 Token 多 32,051。

## 链路分析

- **知识加载：** 全量文件确实逐字进入首个请求，排除了“文件存在但未加载”。但工具链只查 `stock.quant` 元数据并创建该模型视图；没有对项目、入库或出库模型发出工具调用。完整供给不代表各知识都被采用。
- **业务语义：** Agent 使用产品名称包含 Sunrise，而用户期望按 Sunrise 产品大类筛选。用户随后指定类别名称与正数在手量的 ORM 查询得到 82 个产品；这支持原过滤条件错误的判定。
- **工具和数据流：** 链路为 `describe_model → describe_model → create_view → 回复`。没有搜索业务记录、没有回传完整数据集，View 链接可打开。
- **字段和排序：** 最终视图用 `product_id` 单列并按产品关联字段排序，没有产品编码独立列，也没有产品编码排序。
- **效率与 Token：** 调用数和耗时显著降低，但上下文 Token 负担高于第三轮，且用户判定筛选结果错误。速度提升没有转换成业务正确性。
- **实验边界：** 本轮用于观察全量知识供给效果，不据此决定最终知识加载设计。第四轮已结束；不进入 PVT-06。

## 证据文件

- [`runtime-trace.json`](runtime-trace.json)：逐次请求实际输入、可见模型输出、工具参数/结果、Token 和耗时。
- [`knowledge-load-check.json`](knowledge-load-check.json)：十份 Mapping/Skill 全文加载核验与哈希。
- [`execution-summary.json`](execution-summary.json)：运行统计、Action 及 UI 信息。
- [`before-send.png`](before-send.png)、[`final-response.png`](final-response.png)、[`list-view-opened.png`](list-view-opened.png)：真实 Odoo UI 截图。
- [第一轮报告](../report.md)、[第二轮报告](../round-02/report.md)、[第三轮报告](../round-03/report.md)。

