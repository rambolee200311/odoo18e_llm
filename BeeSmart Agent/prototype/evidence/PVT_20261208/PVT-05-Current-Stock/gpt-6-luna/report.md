# PVT-05：当前库存查询 — CC-03 最终集成验证

## 执行结论

- **结果：** Agent 完成查询并生成原生 List View，链接在真实 Odoo 浏览器中可打开。
- **用户业务核对：** 未读取库存明细行；类别、托盘及库存内容是否符合业务预期，留由用户打开页面判断。
- **View：** [打开 Sunrise 当前库存 List View](http://127.0.0.1:8091/odoo/action-1058)
- **记录数：** Agent 和本地结果集报告 674 条；浏览器分页显示 `1–80 / 674`。
- **模型与执行：** GPT-6 Luna；真实 Runtime；数据库 `odoo18e_llm`；新 Thread；用户任务提交一次，无重试。

## 固定用户任务

```text
查询 Sunrise 产品大类的产品当前仓库内数量大于 0 的实际库存。
显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。
按仓库、库位、托盘号及产品编码升序排列。
返回可直接打开的 List View 链接。
```

未添加模型、字段、Domain、关联关系或其他技术提示；未修改代码、Prompt、Mapping 或 Skill。

## 执行标识与耗时

| 项目 | 值 |
|---|---|
| 日期 | 2026-12-08（Asia/Shanghai） |
| Thread / Message | `5584` / `90` |
| Runtime Run ID | `b0dd2e7db9084e1b9dd825c94359bd12` |
| 模型 | `gpt-6-luna` |
| 用户点击提交 | 09:00:57.199 |
| Runtime 开始 / 完成 | 09:00:57.998 / 09:01:34.510 |
| Runtime 总耗时 | **36.512 秒** |
| 从 UI 点击至结束 | **37.311 秒** |
| Responses API 请求耗时合计 | **32.859 秒** |
| 本地工具耗时合计 | **0.539 秒** |
| Responses 请求 / Function Calling | **7 / 6** |
| Function Calling 失败 | **0** |
| 输入 / 缓存输入 / 输出 Token | **68,226 / 57,178 / 1,252** |
| 输入 + 输出 Token | **69,478** |

缓存 Token 是输入 Token 的子集，未重复累加。

## 实际加载的 Mapping 与 Skill

首个 Responses 请求输入正文共 16,571 字符。将首个请求中的语义上下文与当前文件逐字比对，确认实际加载：

| 类型 | 文件 | SHA-256 |
|---|---|---|
| Mapping | `mappings/product.md` | `4d1ca255f1b0066a45153e077376a944975535ad192090ed1af465287b7fa0bd` |
| Mapping | `mappings/stock.md` | `8648780460f0ffa6c69204bfc4e56271df75a7450b74e35c520e37b62a205df7` |
| Skill | `skills/stock/SKILL.md` | `da523aa20a732ee96204176807863513a335c722db4f2f1b39bfb93f65d36c00` |

Agent Runtime 源文件 SHA-256：`ab2e47ad322e6642795e21e4bd90d6f3e1157909c614eff438208bc1e889638e`；模块版本 `18.0.1.0.6`。运行日志中记录的模型为 `gpt-6-luna`。

## 逐次 Responses 请求

每次请求均返回 Function Calling 后，Runtime 执行对应工具并把工具结果交回原生 Conversation；第 7 次返回最终文本而没有工具调用，因此任务结束。下面只说明模型可见的输出；不披露内部 reasoning 内容。完整脱敏后的请求输入、工具定义、可见输出及 Token/耗时见 [runtime-trace.json](runtime-trace.json)。

| # | 输入与前序信息 | 可见输出 / 下一步 | 输入 / 缓存 / 输出 Token | API 耗时 |
|---:|---|---|---:|---:|
| 1 | 固定用户任务、当前页面上下文 `{}`、Product/Stock Mapping 与 Stock Skill；首个输入 16,571 字符 | `describe_model(stock.quant)` | 8,557 / 0 / 149 | 5.402 秒 |
| 2 | 上一工具返回的 `stock.quant` 字段元数据 | `describe_model(product.category)` | 9,078 / 8,554 / 256 | 5.689 秒 |
| 3 | `product.category` 的字段与父子类别元数据 | 搜索 `name = "Sunrise"` | 9,472 / 9,075 / 80 | 4.203 秒 |
| 4 | 上一步搜索结果 0 条 | 搜索 `name ilike "Sunrise"` | 9,600 / 9,469 / 72 | 3.625 秒 |
| 5 | 搜索命中类别 `SUNRISE`，完整名称 `All / SUNRISE`，ID 22 | 在本地定义并物化 `stock.quant` 结果集 | 9,755 / 9,597 / 503 | 5.634 秒 |
| 6 | 本地工具返回结果集引用、Schema、行数与批次信息 | `create_view`，按四个结果列升序 | 10,734 / 9,752 / 109 | 4.666 秒 |
| 7 | `create_view` 成功结果：Action 1058、674 行、字段与排序信息 | 返回打开 Action 1058 的最终答复 | 11,030 / 10,731 / 83 | 3.640 秒 |

### 链路说明

1. Runtime 首次调用 `describe_model` 检查 `stock.quant` 的库存、产品、仓库、库位、托盘、批次、单位及类别关联字段。
2. Agent 随后通过 `describe_model(product.category)` 探索类别名称与层级字段。
3. 第一次类别查找使用精确等值 `name = "Sunrise"`，返回 0 条；下一轮改用不区分大小写的 `ilike`，命中 `SUNRISE`（类别 ID 22）。这解释了前两次模型继续请求与类别查询的变化。
4. Agent 调用本地结果模式的 `search_records`，查询 `stock.quant`；674 行在 Odoo 本地物化，分 2 批完成。模型只收到 `result_ref`、Schema、行数、批次和耗时摘要，没有收到完整业务行或 ID 列表。
5. Agent 随后以该 `result_ref` 调用 `create_view`。View 创建成功后，最后一次 Responses 请求没有 Function Calling，直接向用户交付链接。

此处描述的是日志中可观察到的请求/工具控制流，不推断模型内部 reasoning。

## Function Calling 明细

| # | 所属请求 | 工具 | 参数与结果 | 工具耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | 模型 `stock.quant`；读取 `quantity, product_id, location_id, warehouse_id, lot_id, package_id, product_uom_id, product_categ_id, product_tmpl_id`。返回 9 个字段元数据；`product_id → product.product`、`product_categ_id → product.category` 等关联可用。 | 6 ms |
| 2 | 2 | `describe_model` | 模型 `product.category`；读取 `name, complete_name, parent_id, child_id`；返回字段类型和父子关系。 | 9 ms |
| 3 | 3 | `search_records` | `product.category`，Domain `name = "Sunrise"`，Order `complete_name asc`，limit 20；返回 0 条。 | 12 ms |
| 4 | 4 | `search_records` | `product.category`，Domain `name ilike "Sunrise"`，Order `complete_name asc`，limit 100；返回 1 条类别元数据 `SUNRISE / All / SUNRISE`（ID 22）。 | 5 ms |
| 5 | 5 | `search_records` | `stock.quant` 本地模式；Domain 为 `quantity > 0`、`location_id.usage = internal`、`warehouse_id != false`、`product_id.categ_id = 22`；源稳定顺序 `id asc`。 | 469 ms |
| 6 | 6 | `create_view` | `result_ref=4b1a3d6228b84c0f8625d3a403b17838`；List View；`warehouse, location, pallet, product_code` 全部升序。成功返回 Action 1058、List View 3510、Search View 3511、674 行。 | 38 ms |

第 5 次工具的 9 个投影列：

| 显示列 | ORM 来源 | 类型 |
|---|---|---|
| 仓库 | `warehouse_id.name` | char |
| 库位 | `location_id.complete_name` | char |
| 托盘号 | `package_id.name` | char |
| 产品编码 | `product_id.default_code` | char |
| 产品名称 | `product_id.name` | char |
| 批次号 | `lot_id.name` | char |
| 保质期 | `lot_id.expiration_date` | datetime |
| 库存数量 | `quantity` | float |
| 计量单位 | `product_uom_id.name` | char |

完整参数与返回结果均保存在 `runtime-trace.json`；本报告不展开业务结果集内容。

## List View 与本地资源检查

真实浏览器通过 Agent 答复中的链接打开：

- URL：`http://127.0.0.1:8091/odoo/action-1058`
- 页面标题：`[BeeSmart Agent Action] 2 Sunrise 产品大类当前正库存`
- 页面可见 9 列：仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量、计量单位。
- 分页显示 `1–80 / 674`，有上一页/下一页控件和原生搜索框。
- `create_view` 返回的 Action 顺序为仓库、库位、托盘号、产品编码，均为升序；UI 表头显示仓库升序指示。未读取或比对任何库存行值。

只读 ORM 技术检查（不读取业务行值）：

- Result Set Header ID `144`；owner `2`；Run Key 与本次 Run ID 匹配；公司上下文 `[1]`。
- Header 行数和按 Header 查询的本地 Row 计数均为 `674`；674 行的 `owner_id` 均与 Header owner 一致。
- Header 创建于 `2026-12-08 01:01:25 UTC`，于 `2027-01-07 01:01:25 UTC` 到期，TTL 为 30 天。
- Action/View/Search View 均绑定用户组 ID `143`；该用户组只有用户 ID `2`。
- 结果行模型 ACL 为可读、不可写/创建/删除；Record Rule 为 `owner_id = user.id`。

这些是资源归属、权限和生命周期检查，不代表业务结果正确性核对。明细行未检查，业务判断交由用户。

## 证据与诊断记录

- [完整逐次 Runtime Trace](runtime-trace.json)：7 次 Responses 输入、模型可见输出、Token、耗时和 6 次 Function Calling 参数/返回结果。
- [执行摘要](execution-summary.json)、[Mapping/Skill 加载核验](knowledge-load-check.json)、[浏览器 UI 摘要](browser-summary.json)、[资源权限/生命周期检查](resource-check.json)。
- 截图：[发送前](before-send.png)、[Agent 回复](final-response.png)、[List View](list-view-opened.png)。
- Runtime 日志源为 `/private/tmp/cc02-server-final.log`，按唯一 Run ID 提取并保存 22 条事件。预运行时记录到的 `debug_logs/odoo_181.log` 实际是旧日志，没有本次新增字节；切换到活动服务日志后，本次 22 条事件均齐全。无需重跑。
- 一次只读元数据检查脚本因错误使用 Odoo 字段属性名而退出；未写入数据。更正读取方式后成功取得上述资源元数据。未重新提交用户任务。

## 用户检查与后续

用户于 2026-12-08 检查并正式判定 **PVT-05 PASS**。业务结果验收决定由用户作出；本报告不包含开发侧业务行值核对。PVT-05 已正式结束，PVT-06 按用户授权另行执行。
