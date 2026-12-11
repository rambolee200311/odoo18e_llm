# PVT-02 第九轮执行报告

日期：2026-12-04（Asia/Shanghai）  
数据库：`odoo18e_llm`  
Thread：`41`；Run：`0d067842455949978ca22cede9a2f596`  
模型：`gpt-6-luna`  
最终结果：创建并在真实浏览器打开 Odoo 原生 List View，Action 978，页面分页器显示 `1–80 / 129`。业务记录集合和字段值由用户在视图中判断；本轮没有做独立 Oracle 或二次业务数据核对。

## 执行条件

- 新建 Thread，使用第八轮原始用户任务，不附加提示或技术答案。
- 首个 Responses 请求中加载了 `contact.md`、`product.md`、`inbound_order.md`、`stock.md`、`outbound_order.md` 和入库、出库两份 Skill；发送前已检查。
- 模型参数保持原值：输出 Token 上限12,000、客户端超时180秒、客户端重试0次。只提交一次任务，没有人工干预、追加提示、重试或切换模型。
- 用户任务：

> 查询 Hoymiles 客户未取消的正常出入库订单中出现过，或者当前存在正数库存的所有有效产品。产品不得重复。显示产品编码、产品名称、产品类别、计量单位、条形码、重量、体积及 HS Code，按产品编码升序排列。返回可直接打开的 List View 链接。

## 执行总览

| 指标 | 结果 |
|---|---:|
| 总耗时 | 46.166 秒 |
| Responses 请求 | 6 次 |
| Function Calling | 16 次：`describe_model` 6、`search_records` 9、`create_view` 1 |
| 工具调用结果 | 成功14次、失败2次（两次查询无效的 `name` 字段） |
| Token | 输入52,038；输出3,047；缓存输入41,117（缓存 Token 已包含在输入 Token 中） |
| Responses 请求耗时合计 | 41.061 秒 |
| 本地工具执行耗时合计 | 2.133 秒 |
| Sample 业务记录进入模型上下文 | 20行；字段为 `id`、`owner_id`、`product_id`、`quantity` |
| 本地模式源记录 | 成功本地查询所报告的源记录共124,072行；完整记录没有传给模型 |
| View | `product.product`，Action 978，工具报告129条，浏览器打开成功 |

上面的20行是一次 sample 查询返回的实际记录样本，随其工具结果进入第4次 Responses 请求。保存的 `execution.json` 对这些值做了脱敏，但保留样本行数和字段名。本地模式只把引用、模型名及计数返回给模型。

## 逐次 Responses 链路

| Req | 请求耗时 | Token 输入 / 输出 / 缓存 | 本次模型输出的工具调用 | 本次输入含业务行 | 本次之后的可观察进展 |
|---:|---:|---:|---|---:|---|
| 1 | 7.864s | 5,495 / 515 / 0 | `describe_model` ×6 | 0 | 探索入库单、入库托盘子行、出库单、出库产品行、库存和产品字段关系；没有调用 `discover_models`。|
| 2 | 8.735s | 7,116 / 960 / 5,492 | `search_records` ×3 | 0 | 三个本地查询均使用客户名称严格相等条件，结果计数均为0；模型随后继续探索。|
| 3 | 6.493s | 8,241 / 397 / 7,113 | `search_records` ×3 | 0 | 两个订单头 sample 查询因 `name` 字段不存在而失败；库存 sample 查询报告匹配数120,282、返回20行并截断。|
| 4 | 6.505s | 9,772 / 569 / 8,238 | `search_records` ×3 | 20 | 使用更宽松的 `ilike` 订单客户条件和具体子行模型，三条查询均返回本地结果引用及计数，没有返回数据行或 ID 列表。|
| 5 | 5.643s | 10,508 / 294 / 9,769 | `create_view` ×1 | 0 | 将三个本地结果引用提交给 View Generator，合并去重并创建原生 List View。|
| 6 | 5.821s | 10,906 / 312 / 10,505 | 无 | 0 | 根据已返回的 Action 链接回复用户，未再调用工具。|

### 逐次工具调用

以下是当次请求可见的 Function Calling 参数和返回摘要。结果引用以别名表示；完整结构化输入/输出见同目录 `execution.json`。sample 记录值已脱敏。

| FC | Req | 工具 | 参数摘要 | 返回摘要 | 工具耗时 |
|---:|---:|---|---|---|---:|
| 1 | 1 | `describe_model` | `world.depot.inbound.order`：`project, type, state, inbound_order_product_ids` | 返回4个字段；项目关联、单据类型/状态和入库产品行关系 | 12ms |
| 2 | 1 | `describe_model` | `world.depot.inbound.order.products.pallet`：`inbound_order_product_id, product_id` | 返回2个关系字段，分别连订单产品行、`product.product` | 14ms |
| 3 | 1 | `describe_model` | `world.depot.outbound.order`：`project, type, state, outbound_order_product_ids` | 返回4个字段，包含项目、类型、状态和出库产品行关系 | 7ms |
| 4 | 1 | `describe_model` | `world.depot.outbound.order.product`：`outbound_order_id, product_id` | 返回2个关系字段，分别连出库单和 `product.product` | 2ms |
| 5 | 1 | `describe_model` | `stock.quant`：`product_id, quantity, owner_id, location_id` | 返回4个字段，包含产品、数量、货主、库位关系 | 2ms |
| 6 | 1 | `describe_model` | `product.product`：`active, default_code, name, product_tmpl_id, barcode, weight, volume, categ_id, uom_id, hs_code` | 返回10个字段，包括状态、编码、名称、单位、类别和 HS Code | 10ms |
| 7 | 2 | `search_records` | 入库托盘行；客户路径 `...project.owner.name = Hoymiles`、入库类型、未取消、产品非空；local 投影 `product_id` | `local_result_01`：0源行、0目标产品 | 38ms |
| 8 | 2 | `search_records` | 出库产品行；客户路径 `...project.owner.name = Hoymiles`、出库类型、未取消、产品非空；local 投影 `product_id` | `local_result_02`：0源行、0目标产品 | 18ms |
| 9 | 2 | `search_records` | `stock.quant`；`owner_id.name = Hoymiles`、`quantity > 0`；local 投影 `product_id` | `local_result_03`：0源行、0目标产品 | 8ms |
| 10 | 3 | `search_records` | `world.depot.inbound.order`；项目 Owner `ilike Hoymiles`；字段含 `name, project, owner, type, state`；sample limit 20 | 失败。诊断日志指明根模型不存在 `name` 字段；工具响应仅为通用 ValueError | 4ms |
| 11 | 3 | `search_records` | `world.depot.outbound.order`；相同的根单据字段查询 | 失败。诊断日志指明根模型不存在 `name` 字段；工具响应仅为通用 ValueError | 27ms |
| 12 | 3 | `search_records` | `stock.quant`；`owner_id.name ilike Hoymiles`、`quantity > 0`；读取 `owner_id, product_id, quantity`；`id desc`、limit 20 | 总数120,282，返回20行，已截断。20行值进入下一请求上下文 | 138ms |
| 13 | 4 | `search_records` | 入库托盘行；`inbound_order_product_id.inbound_order_id.project.owner.name ilike Hoymiles`、类型 inbound、状态不为 cancel、产品非空；local 投影 `product_id` | `local_result_04`：839源行，投影127个产品 | 37ms |
| 14 | 4 | `search_records` | 出库产品行；`outbound_order_id.project.owner.name ilike Hoymiles`、类型 outbound、状态不为 cancel、产品非空；local 投影 `product_id` | `local_result_05`：2,951源行，投影116个产品 | 47ms |
| 15 | 4 | `search_records` | `stock.quant`；`owner_id = 36`、`quantity > 0`；local 投影 `product_id` | `local_result_06`：120,282源行，投影120个产品 | 1,723ms |
| 16 | 5 | `create_view` | `product.product`；`result_refs=[local_result_04, local_result_05, local_result_06]`；`active = true`；字段为任务要求8项；按 `default_code asc, name asc` | 创建 List View 和 Action 978；工具报告129条，最终顺序为 `default_code asc, name asc, id asc`；返回 `/odoo/action-978` | 46ms |

**调用链原因（按可观察输入/输出描述）：** 第2次请求的三个本地查询均返回0；第3次请求改查单据头时遇到无效字段，同时库存 sample 提供了20行样本；第4次请求转而使用订单产品明细/托盘子行关系，并通过本地模式获取三个结果引用；第5次请求将引用交给 `create_view`；第6次请求基于创建结果完成回复。这里记录模型下一步实际发出的工具调用，不推测隐藏推理过程。

## 交付与浏览器确认

Agent 最终回复创建了“Hoymiles有效产品（订单或正库存）”视图，附 Action 978 链接。通过真实浏览器打开 [Odoo List View](http://localhost:8091/odoo/action-978) 成功。页面显示 `1–80 / 129`，并显示内部参考、名称、产品类别、计量单位、条码、重量、体积、HS Code 列。此处仅确认链接和视图可用，不检查产品行值，也不判定业务集合是否符合任务；记录正确性由用户判断。

截图：[`before-send.png`](before-send.png)、[`list-view-opened.png`](list-view-opened.png)。

## 与第八轮对比

| 指标 | 第八轮 | 第九轮 | 变化 |
|---|---:|---:|---:|
| 总耗时 | 48.543s | 46.166s | -2.377s（约-4.9%） |
| Responses | 5 | 6 | +1（+20%） |
| Function Calling | 14 | 16 | +2（约+14.3%） |
| 输入 Token | 46,018 | 52,038 | +6,020（约+13.1%） |
| 输出 Token | 3,386 | 3,047 | -339（约-10.0%） |
| 缓存输入 Token | 27,007 | 41,117 | +14,110 |
| 返回模型的 Search 行实例 | 305 | 20 | -285（约-93.4%） |
| 本地源记录查询 | 不支持完整本地集合 | 124,072 | 第九轮由 Odoo 本地搜索/投影处理 |
| List View | 未创建 | Action 978，129条，浏览器打开 | 第九轮完成技术交付 |

运行只有一次，且工具能力改变；这些变化是本轮观察结果，不能单独归因于 Prompt、Mapping、Skill 或模型能力。技术交付成功不等同于业务数据正确性结论。

## 实施与测试记录

本轮前完成了最小通用实现：`search_records` 增加 `result_mode="local"`、可选 `result_field` 和执行期 `result_ref`；`create_view` 接受多个 `result_refs` 并在 Odoo 本地合并、去重、按目标模型 ACL/Rule 重新查询及应用目标 Domain；Tool Description、`_INSTRUCTIONS` 和入库/出库 Skill 均已更新。没有新增查询引擎、持久化结果模型、本地规划器、业务验证器或额外门禁。

- Python 编译检查通过。
- Odoo `wd_agent` 模块测试：3项通过，覆盖101条以上本地查询不受 sample 上限影响、关系投影与多引用本地去重/筛选、结果引用执行期隔离。
- 原型已有纯单元测试：9项通过。
- 在现有 `odoo18e_llm` 数据库上升级模块成功；模块版本为 `18.0.1.0.4`。没有创建数据库。
- Odoo 测试注册表启动时另有环境日志 `Model column.filter.field.info has no table.`；这是本次测试之外的现存模块注册错误信息，`wd_agent` 测试仍全部通过，本轮没有改动该模块。

逐次输入输出及参数保存在 [`execution.json`](execution.json)；原始 Odoo 诊断日志保留在 `debug_logs/odoo_181.log`（权限600），执行 JSON 和截图也设为权限600。原始日志可能含 sample 业务记录值，因此本报告不展开这些值。

## 停止点

第九轮已结束。没有重跑，没有进入 PVT-03；等待评审。
