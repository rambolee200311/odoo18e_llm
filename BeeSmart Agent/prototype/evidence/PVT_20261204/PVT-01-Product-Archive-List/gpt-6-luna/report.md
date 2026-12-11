# PVT-01：产品档案查询执行报告

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`（现有数据库）  
模型：`gpt-6-luna`  
Thread / Message：32 / 37  
Run ID：`039a29726cd0474f8a112af912a8237b`

## 结果

Agent 通过真实 Runtime 创建并返回了 Odoo 原生 List View。真实浏览器打开了 [产品列表](http://localhost:8091/odoo/action-974)，页面加载成功，标题为 `[BeeSmart Agent Action] 2 有效产品（重量大于0且已维护条形码）`。截图保存在 [`list-view-opened.png`](list-view-opened.png)。

按项目验证规范，本次没有检查产品记录集合、数量或字段值；业务结果留给用户判断。

Agent 交给 `create_view` 的定义如下：

- Model：`product.product`
- Domain：`active = true`、`weight > 0`、`barcode != false`
- Fields：`default_code, name, categ_id, uom_id, barcode, weight, volume`
- Order：`default_code asc`
- View Generator 返回：List View，Action `974`，View `3425`，链接 `/odoo/action-974`，最终顺序 `default_code asc, id asc`

## 执行统计

| 指标 | 结果 |
|---|---:|
| Runtime 耗时 | 37.736 秒 |
| Responses 请求 | 7 |
| Function Calling | 6 |
| 输入 Token | 9,413 |
| 输出 Token | 582 |
| 输入 + 输出 Token | 9,995 |
| Cached input Token | 5,478（已包含在输入 Token 中） |
| 工具调用分布 | `discover_models` × 4，`describe_model` × 1，`create_view` × 1 |
| 工具错误 / 异常终止 | 0 / 0 |

Runtime 任务时间为 2026-12-04 08:22:46.378–08:23:24.114 UTC（Asia/Shanghai 16:22:46.378–16:23:24.114）。7 次 Responses 的请求耗时合计 32.147 秒；其余时间包括 Conversation 创建和本地处理。

## 逐次 Responses 输入、输出与用量

完整请求对象、原始输入项、可用工具定义及响应输出均保存在 [`execution.json`](execution.json)。下表概括模型每次收到的输入和输出；所有请求均使用 GPT-6 Luna、相同的恢复版 `_INSTRUCTIONS` 和相同工具定义。

| # | 输入 | 模型输出 / 后续原因 | 请求耗时 | 输入 / 输出 / 缓存 Token |
|---|---|---|---:|---:|
| 1 | 用户任务、空页面上下文及自动注入的 Product Business Mapping | `discover_models` 查询产品模板/变体及任务字段；工具返回空列表。 | 5.206 秒 | 839 / 136 / 0 |
| 2 | 上一工具的空列表结果 | `discover_models` 改用英文描述查询；工具仍返回空列表。 | 3.064 秒 | 1,004 / 56 / 0 |
| 3 | 第二次空列表结果 | `discover_models("products")`；工具返回 4 个入库/出库/客户库存相关模型。 | 3.959 秒 | 1,089 / 33 / 0 |
| 4 | 上述 4 个模型 | `discover_models("product template")`；工具返回 3 个产品模板属性模型。 | 7.069 秒 | 1,252 / 30 / 1,086 |
| 5 | 3 个模板属性模型 | `describe_model(product.product)`，查询名称、编码、条形码、重量、体积、有效状态、类别、单位等字段。 | 5.010 秒 | 1,367 / 71 / 1,249 |
| 6 | `product.product` 字段元数据 | 调用 `create_view`，使用 `active=true`、重量大于 0、条形码非空的 Domain。工具成功返回 Action/View 链接。 | 4.221 秒 | 1,782 / 208 / 1,364 |
| 7 | `create_view` 成功结果和链接 | Agent 回复已创建 List View，附 `/odoo/action-974`，随后任务结束。 | 3.618 秒 | 2,080 / 48 / 1,779 |

### 首次请求的完整任务输入

> 查询所有有效产品中，重量大于 0 且已维护条形码的产品。  
> 显示产品编码、产品名称、产品类别、计量单位、条形码、重量、体积，按产品编码升序排列。  
> 返回可直接打开的 List View 链接。

Runtime 自动附带的 Product Mapping 指出 `product.template` 是产品模板、`product.product` 是产品变体，并描述模板类别、计量单位及变体关系。人工没有提供模型名、字段名、Domain 或其他额外技术答案。

## Function Calling 明细

| # | 工具 | 参数 | 返回结果 | 本地耗时 |
|---|---|---|---|---:|
| 1 | `discover_models` | `产品模板和产品变体，查找有效/启用状态、产品编码、名称、产品类别、计量单位、条形码、重量和体积字段，支持按产品编码筛选排序` | `models=[]`，数量 0。 | 5 毫秒 |
| 2 | `discover_models` | `product variants and product templates with active status, internal reference/default code, barcode, weight, volume, category, and unit of measure` | `models=[]`，数量 0。 | 3 毫秒 |
| 3 | `discover_models` | `products` | 返回 4 个模型：`world.depot.inbound.order.products.pallet`、`world.depot.outbound.order.pack.product`、`world.depot.store.report.hoymiles.products`、`world.depot.store.report.linglong.products`。 | 12 毫秒 |
| 4 | `discover_models` | `product template` | 返回 3 个产品模板属性模型：`product.template.attribute.exclusion`、`product.template.attribute.line`、`product.template.attribute.value`。 | 8 毫秒 |
| 5 | `describe_model` | `product.product`；`name, default_code, barcode, weight, volume, active, product_tmpl_id, categ_id, uom_id, uom_name` | 返回 `default_code`、`active`、`product_tmpl_id`、`barcode`、`volume`、`weight`、`name`、`categ_id`、`uom_id`、`uom_name` 的字段元数据。 | 64 毫秒 |
| 6 | `create_view` | `product.product`；Domain：`[["active","=",true],["weight",">",0],["barcode","!=",false]]`；Fields：`default_code, name, categ_id, uom_id, barcode, weight, volume`；Order：`default_code asc`。 | 成功，返回 `/odoo/action-974`、Action 974、View 3425。 | 74 毫秒 |

最终 Agent 文本为：“已创建 List View，筛选条件为有效产品、重量大于 0 且已维护条形码，并按产品编码升序排列：[打开产品列表](/odoo/action-974)”。

## 链路分析

1. 任务按要求只提交一次，实际模型为 GPT-6 Luna；没有切换模型、人工重试或提交第二次任务。
2. Agent 输入包含现有 Product Mapping，但仍连续调用 4 次 `discover_models`。前两次返回空列表，后两次返回的是业务行/库存报表模型和模板属性模型，没有直接找到标准产品模型。
3. Agent 随后直接对 `product.product` 执行一次 `describe_model`，得到所需字段以及 `categ_id`、`uom_id` 关系；未进一步描述关系模型，也未读取产品记录。
4. Agent 将查询条件和展示字段交给 `create_view`。工具成功创建视图并返回可打开链接；之后只发起最后一次 Responses 请求整理结果，没有再调用工具。
5. 本次暴露出模型发现链路成本较高：Mapping 已明确标准模板与产品变体模型，但 Agent 仍进行了 4 次不同措辞的发现搜索。该观察只记录为链路分析，不在本次修改 Prompt、Mapping、Tool Schema 或代码。

首次任务提交时，项目内尚无 `BeeSmart Agent/AGENTS.md`。用户在运行期间提供通用规范后，已创建 [`AGENTS.md`](../../../../../AGENTS.md)；运行没有重发。后续验证遵循该文件。

## 验证边界

- 使用现有 `odoo18e_llm`、真实 Agent Runtime 和真实 Odoo 浏览器。
- 没有将完整业务数据集传给模型；没有调用 `search_records`。
- 只确认 List View 页面加载；没有执行产品记录或字段正确性核对。
- 没有修改 Prompt、Mapping、Tool Schema 或产品功能；没有启动 PVT-02。
- 提供商返回的不可读加密 reasoning blob 未写入 JSON 报告；可读输出、请求输入、工具参数/返回值、Token 和耗时均保留。Conversation 标识依 Runtime 日志规则脱敏。
