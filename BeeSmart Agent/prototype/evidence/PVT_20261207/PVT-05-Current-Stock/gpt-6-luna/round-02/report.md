# PVT-05：当前库存查询（第二轮）

日期：2026-12-07（Asia/Shanghai）  
结果：**Agent 已返回并在真实浏览器打开原生 List View；视图字段与排序仍未完全满足任务。业务记录正确性未核对，由用户判断。**  
数据库：`odoo18e_llm`  
模型：`gpt-6-luna`  
Thread：49；用户消息：70；Runtime Run ID：`fee67692a75f4549bbceff058784f28b`

## 验证输入与执行边界

新建 Thread，通过已登录的 Odoo Agent UI 只提交一次，任务文本与第一轮完全相同：

> 查询 Sunrise 产品当前仓库内数量大于 0 的实际库存。  
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。  
> 按仓库、库位、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

本轮模型为 `gpt-6-luna`，未更改模型参数、Skill、Mapping、Prompt、Runtime、View Generator 或工具定义。实际 Responses 请求使用 `max_output_tokens=12000`；未切换模型、未追加提示、未人工干预、未重提任务。

未读取或核对 List View 的库存行值。浏览器检查只涉及视图链接、页面标题、列标题；排序按 View Generator 返回的 Action 排序定义检查。

## Mapping 与 Skill 实际加载情况

第一条 Responses 请求的诊断日志记录了 2,445 字符的用户输入，包含 “Relevant BeeSmart business mappings” 区段和两套 Mapping：`product.md`、`stock.md`。没有 `project.md`。

请求中**没有** “Relevant BeeSmart business skills” 区段，因此本轮实际加载的 Skill 为零：Stock Skill 和 Project Skill 均未进入模型上下文。当前工作区存在这两份 Skill，Runtime 源码中也有 `stock.md → stock/SKILL.md`、`project.md → project/SKILL.md` 的对应关系；但运行时请求日志证明它们没有被实际注入。未调查或修复加载原因。

Project Mapping 的选择规则依赖用户任务中的项目相关词或当前业务模型。原始任务只提产品与库存，因此本轮未加载 Project Mapping/Skill。此处记录的是实际加载结果，不把技能文件存在等同于模型已使用。

第一轮的 `product.md`、`stock.md` 哈希与第二轮开始时相同；本轮未改动 Mapping。第一轮没有可用的 Stock/Project Skill，第二轮虽要求使用两份 Skill，但实际仍未加载。

## 执行统计

| 指标 | 第二轮 | 第一轮 | 变化 |
|---|---:|---:|---:|
| 总耗时 | 93.325 秒 | 74.323 秒 | +19.002 秒（+25.6%） |
| Responses 请求 | 15 | 13 | +2 |
| Function Calling | 19 | 18 | +1 |
| 工具成功 / 失败 | 16 / 3 | 17 / 1 | 多 2 次失败 |
| 输入 Token | 106,175 | 63,562 | +42,613 |
| 缓存输入 Token（包含在输入中） | 94,294 | 55,527 | +38,767 |
| 输出 Token | 4,281 | 4,706 | -425 |
| 输入 + 输出 Token | 110,456 | 68,268 | +42,188（+61.8%） |
| Responses 耗时合计 | 90.129 秒 | 71.810 秒 | +18.319 秒 |
| 本地工具耗时合计 | 0.332 秒 | 0.651 秒 | -0.319 秒 |

第二轮 Function Calling：`describe_model` 7 次、`search_records` 5 次、`discover_models` 2 次、`create_view` 5 次。模型响应等待占总时长绝大部分；本地工具执行时间不足 0.4 秒。

## 逐次 Responses 链路

Token 顺序为输入 / 缓存输入 / 输出；缓存输入是输入 Token 的子集。每次工具调用均由该次 Responses 返回的 Function Calling 触发，随后 Runtime 把工具结果交给下一次 Responses。

| 请求 | Token（输入 / 缓存 / 输出） | API 耗时 | Function Calling 与结果 |
|---:|---:|---:|---|
| 1 | 1,710 / 0 / 308 | 7.149 秒 | 并行 `describe_model` 6 次：`stock.quant`、`stock.location`、`stock.quant.package`、`stock.lot`、`product.product`、`stock.warehouse`。 |
| 2 | 3,246 / 1,707 / 126 | 4.839 秒 | `search_records` 查产品模板名称包含 Sunrise；0 条。 |
| 3 | 3,420 / 3,243 / 86 | 4.999 秒 | `search_records` 查产品名称或内部编码包含 Sunrise；0 条。 |
| 4 | 3,554 / 3,417 / 103 | 6.068 秒 | `discover_models` 搜索 Sunrise 客户/产品/库存关联；没有候选模型。 |
| 5 | 3,686 / 3,551 / 95 | 3.695 秒 | `search_records` 查联系人名称包含 Sunrise；0 条。 |
| 6 | 3,829 / 3,683 / 130 | 5.576 秒 | 再次 `discover_models` 搜索 3PL 客户产品目录及货主关联；没有候选模型。 |
| 7 | 3,972 / 3,826 / 137 | 5.165 秒 | `search_records` 查询 `product.template` 空 Domain，返回 100 条样本，工具报告匹配 3,088 条。该样本进入后续模型上下文；未检查样本行内容。 |
| 8 | 8,671 / 3,969 / 560 | 8.284 秒 | 本地 `search_records` 查询 `stock.quant`：产品类别 `child_of 22`、数量大于 0、内部库位；仅返回本地 `result_ref`。完整库存记录集未传给模型。 |
| 9 | 9,287 / 8,668 / 349 | 5.974 秒 | 第一次 `create_view` 使用关系路径字段及产品编码排序；失败：`Invalid field 'location_id.warehouse_id' on model 'stock.quant'`。 |
| 10 | 9,659 / 9,284 / 427 | 6.652 秒 | `create_view` 使用直接关联字段成功创建 Action 991；当时未包含仓库、保质期、计量单位等全部要求字段，Agent 继续尝试补齐。 |
| 11 | 10,188 / 9,656 / 392 | 6.084 秒 | 再次 `create_view` 尝试加入仓库、产品编码/名称、保质期等；失败：`AccessError`，请求字段对当前用户不可读。 |
| 12 | 10,605 / 10,185 / 228 | 5.988 秒 | `describe_model` 查询 `stock.quant` 候选直接字段；返回 `warehouse_id`、`product_uom_id`、`expiration_date`，未返回产品编码、名称等候选字段。 |
| 13 | 10,992 / 10,602 / 409 | 6.927 秒 | `create_view` 成功创建最终 Action 992，包含 8 个字段，排序到 `product_id asc`。 |
| 14 | 11,517 / 10,989 / 299 | 5.679 秒 | Agent 再尝试按产品编码排序，`create_view` 失败：`Invalid field 'product_id.default_code' on model 'stock.quant'`。 |
| 15 | 11,839 / 11,514 / 632 | 7.050 秒 | 无工具调用，Agent 返回 Action 992 链接，并说明产品编码与名称未拆列、排序按产品关联字段。 |

共 19 次工具调用，按执行序号：

| Call | Responses | 工具与参数摘要 | 结果 |
|---:|---:|---|---|
| 1–6 | 1 | `describe_model`：库存 Quant、库位、包装、批次、产品、仓库字段 | 均成功；工具耗时合计 24 ms。 |
| 7 | 2 | `product.template`，名称 ilike Sunrise，limit 100 | 0 条，8 ms。 |
| 8 | 3 | `product.product`，名称或内部编码 ilike Sunrise，limit 100 | 0 条，24 ms。 |
| 9 | 4 | `discover_models`：Sunrise 客户、产品、仓库库存关系 | 0 个候选，4 ms。 |
| 10 | 5 | `res.partner`，名称 ilike Sunrise，limit 100 | 0 条，13 ms。 |
| 11 | 6 | `discover_models`：客户专属产品目录、项目/货主归属关系 | 0 个候选，1 ms。 |
| 12 | 7 | `product.template`，空 Domain，字段 name/default_code/categ_id，limit 100 | 工具报告 3,088 条匹配，返回 100 条，17 ms。 |
| 13 | 8 | 本地 `stock.quant` 查询，数量大于 0、内部库位、产品类别 child_of 22 | 返回本地引用；不返回完整 ID 或记录集，52 ms。 |
| 14 | 9 | `create_view`：请求库位仓库路径、产品编码、批次保质期等关系字段 | 失败：无效字段 `location_id.warehouse_id`，3 ms。 |
| 15 | 10 | `create_view`：location/package/product/lot/quantity/reserved_quantity | 成功，Action 991，72 ms。 |
| 16 | 11 | `create_view`：尝试扩展产品编码、名称、保质期及单位等字段 | 失败：当前用户无法读取一个或多个请求字段，41 ms。 |
| 17 | 12 | `describe_model`：检查 Quant 的仓库、单位、保质期和名称/编码字段候选 | 仅返回可用直接字段元数据，2 ms。 |
| 18 | 13 | `create_view`：直接字段，排序仓库/库位/包装/产品 | 成功，Action 992，60 ms。 |
| 19 | 14 | `create_view`：把排序字段改为 `product_id.default_code` | 失败：无效字段 `product_id.default_code`，11 ms。 |

## 最终交付及真实 UI 检查

Agent 返回 [`http://127.0.0.1:8091/odoo/action-992`](http://127.0.0.1:8091/odoo/action-992)。我从最终答复点击 **Open Odoo List View**，浏览器新标签正常打开：标题为 **[BeeSmart Agent Action] 2 Sunrise 当前实际库存**。页面可访问，工具返回 Action 992、View 3443，工具报告 674 条结果；674 仅为工具执行摘要，不是独立业务核对。

真实页面的列标题为：

`Warehouse`、`Location`、`Package`、`Product`、`Lot/Serial Number`、`Expiration Date`、`Quantity`、`Unit of Measure`。

最终 Action 配置的排序为：

`warehouse_id asc, location_id asc, package_id asc, product_id asc, id asc`

仓库、库位、包装、批次、保质期、数量及计量单位均有列；`Product` 仍是一个关联字段列，未分别展示产品编码与产品名称。任务要求按产品编码升序，但最终顺序为产品关联字段升序；Agent 按 `product_id.default_code` 排序的调用被工具拒绝。用户此前明确“托盘就是 package”；本视图确实显示 `Package` 字段，但 Agent 最终答复又称包装不一定等于业务托盘，这与已提供的业务定义不一致。没有查看任何行值或判断筛选集合是否正确。

Agent 最终说明把 Sunrise 解释为产品分类，并称筛选为内部库位中正数库存。该业务解释和返回记录集合均未核对，留给用户判断。

## 与第一轮结果对照

| 项目 | 第一轮 | 第二轮 |
|---|---|---|
| Mapping 实际加载 | Product、Stock | Product、Stock |
| Skill 实际加载 | 无；当时没有适用的 Skill | 无；尽管要求使用 Stock 与 Project Skill，首条请求没有 Skills 区段 |
| Sunrise 探索 | 产品、联系人、类别/仓库/库位等探索 | 产品模板、产品变体、联系人均无匹配；两次模型发现无候选；之后搜索通用产品模板样本并采用类别 ID 22 |
| 本地库存结果 | `stock.quant` 本地结果 | `stock.quant` 本地结果引用；完整库存数据未传给模型 |
| View 创建 | 2 次，1 失败、1 成功 | 5 次，2 成功、3 失败 |
| 最终 Action | 990 | 992 |
| 视图字段 | Warehouse、Location、Package、Product、Lot/Serial、Quantity、UoM；没有保质期 | 在第一轮基础上加入 Expiration Date；产品编码和名称仍合并为 Product |
| 最终排序 | Warehouse、Location、Package、Product 升序 | Warehouse、Location、Package、Product 关联字段升序；未按产品编码字段排序 |
| 业务记录核对 | 未进行 | 未进行 |

第二轮多出保质期列，但增加了两次 Responses、一次工具调用、42,188 个总 Token 和 19.002 秒。请求上下文在第 7 次 `search_records` 后明显增长：该调用从 3,088 个匹配产品中返回 100 条样本；之后本地库存结果仍只用 `result_ref` 交接。

## 链路分析与问题归类

### 业务知识与知识加载

- Sunrise 在原始任务中没有说明是客户、项目货主、产品分类还是其他业务对象。Agent 最初搜索产品名称、内部编码和联系人均无结果，再以两次 `discover_models` 探索；最后转向产品类别筛选并报告 Sunrise 类别。我们没有独立验证该解释。
- 用户要求使用 Stock 与 Project Skill，但实际首个 Responses 输入没有任何 Skill 内容。Project Mapping 也未加载。因而本次不能证明 Skill 改善了客户/项目货主归属理解；模型甚至把 Package 与业务托盘的关系重新表述为“不一定相等”，没有沿用用户已确认的定义。
- 可确认的是“Skill 未进入模型请求”；具体运行环境为何未读取现有 Skill 文件，本轮没有改动或诊断。

### 工具能力边界

- `search_records` 本地结果模式成功把完整 Quant 查询保留在 Odoo 本地并返回 `result_ref`。模型没有收到完整库存 ID 列表或完整库存数据集。
- 同一次任务中的通用产品模板搜索返回 100 条样本，后续 Responses 输入 Token 从 3,972 增至 8,671。该样本不是完整业务数据集，但增加了模型上下文体积。
- 本次 `create_view` 三次失败均有工具诊断：Odoo 模型字段不接受 `location_id.warehouse_id` 路径；扩展字段调用返回当前用户不可读字段错误；`product_id.default_code` 作为排序字段被判为 `stock.quant` 无效字段。
- 最终可交付 View 只能采用当前调用成功的 Quant 直接字段，导致产品编码/名称未分列，且产品编码排序未实现。

### 模型执行

- Agent 在同一个 Run 内执行多轮自主探索，没有人工干预或外部重试。前半段重复试探 Sunrise 对应的实体；随后使用通用产品样本并确定类别过滤。
- 第一次 `create_view` 成功后，Agent 继续尝试补字段；字段扩展失败后又查一次元数据并创建 Action 992；Action 创建后还尝试修正产品编码排序，失败后才结束。
- 最终答复明确披露产品编码/名称未分列及排序依据，这两项未满足任务要求；保质期字段则在最终 View 中补上。

本轮到此结束。不自动修复、不重复查询、不进入 PVT-06。

## 证据

- 第一轮报告：[report.md](../report.md)
- 提交前：[before-send.png](before-send.png)
- Agent 最终答复：[final-response.png](final-response.png)
- 最终 List View：[list-view-opened.png](list-view-opened.png)
- 结构化统计：[execution-summary.json](execution-summary.json)
