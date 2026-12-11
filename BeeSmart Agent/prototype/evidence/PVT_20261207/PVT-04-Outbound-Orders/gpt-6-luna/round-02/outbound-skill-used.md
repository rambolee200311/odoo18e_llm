# 出库订单 Business Skill

当任务涉及出库订单、出库产品明细、包装内容或出库相关库存记录时使用本 Skill。

## 业务模型与数据粒度

- `world.depot.outbound.order` 是出库根订单。`project` 关联 `project.project`；项目的 `owner` 表示业务货主。根订单的 `owner` 关联到 `project.owner`。
- 根订单的 `outbound_order_product_ids` 是源订单产品行（`world.depot.outbound.order.product`）。每行通过 `outbound_order_id` 关联根订单，通过 `product_id` 关联产品变体；`quantity` 和 `pallets` 是不同数量口径。
- 根订单的 `outbound_order_pack_ids` 是包装记录（`world.depot.outbound.order.pack.info`）；其 `pack_product_ids` 是包装内容行（`world.depot.outbound.order.pack.product`）。包装内容和源订单行是不同表示，不要当作两套独立需求直接相加。
- `stock.picking`、`stock.move`、`stock.move.line` 表示不同阶段的仓库执行记录。根订单有不同 Picking 引用，包括 `picking_PICK`、`picking_Out`；`stock.picking.outbound_order_id` 关联根订单。自定义字段 `stock.move.outbound_order_product_id` 是 Integer ID，不是可继续点选的 Many2one 关系。
- `unload_company` 是卸货/收货公司，`delivery_company` 是运输服务商。若任务询问业务归属，应使用项目 `owner` 关系，不能用上述角色替代。

## 出库根订单核心字段及业务语义

`world.depot.outbound.order` 的常用业务字段：

| 业务含义 | 技术字段 | 说明 |
|---|---|---|
| 出库订单号 | `billno` | 系统生成的订单编号，模型 `_rec_name`，可直接展示、查询和排序 |
| 客户/货主 | `owner` | 关联项目 Owner |
| 项目 | `project` | Many2one，关联 `project.project` |
| 项目名称 | `project_name` | 项目名称关联字段 |
| 客户参考号 | `reference` | 货主提供的订单参考号 |
| 订单日期 | `date` | Order Date |
| 计划出库日期 | `p_date` | Planning Date |
| 出库日期 | `o_date` | Outbound Date |
| 实际出库时间 | `actual_outbound_datetime` | Actual Outbound Datetime |
| 收货公司 | `unload_company` | Unload Company/Recipient |
| 送货地址联系人 | `delivery_partner_id` | 送货地址关联联系人，以当前模型元数据为准 |
| 运输服务商 | `delivery_company` | 提供配送服务的公司 |
| 送货街道 | `delivery_street` | 订单保存的送货地址 |
| 送货城市 | `delivery_city` | 订单保存的送货城市 |
| 送货邮编 | `delivery_zip` | 订单保存的送货邮编 |
| 送货国家 | `delivery_country_id` | Many2one，关联 `res.country` |
| 订单类型 | `type` | outbound、service、transfer |
| 订单状态 | `state` | new、confirm、cancel |
| 作业状态 | `status` | planning、picking、outbound |

### 出库订单查询规则

- 订单号使用 `billno`，不要使用非存储字段 `display_name` 代替订单号进行 SQL 排序。
- 按订单日期及订单号升序排列时，使用 `date asc, billno asc`。
- 客户归属可以直接通过根订单的 `owner.name` 或 `project.owner.name` 筛选。
- 已确认订单使用 `state = confirm`；正常出库订单使用 `type = outbound`。
- 以订单日期为准时使用 `date`，不要使用计划出库日期、实际出库日期或确认时间代替。
- 查询送货城市、国家及地址时，优先使用订单自身保存的送货地址字段，不要使用货主或运输服务商的地址代替。
- 当查询范围及展示字段可以直接通过出库根订单表达时，直接使用 `create_view` 生成原生 List View，无需预先读取订单样本或创建本地结果引用。

## 查询方法

1. 先使用 Business Mapping 已提供的模型和关系。仅在字段或关系目标仍不明确时调用一次 `describe_model`；只有 Mapping 和现有元数据都不足以定位模型时才调用 `discover_models`。
2. 客户/货主归属以业务订单的项目 Owner 为准：订单 `project.owner` 关联 `res.partner`，可通过 `project.owner.name` 识别订单客户。根订单可按 `project.owner.name` 过滤；出库产品行可沿 `outbound_order_id.project.owner.name` 过滤。不要把项目 `partner_id`、收货/卸货方、配送公司、仓库或库存 Quant 货主当作订单客户；也不要自动推断当前库存 `stock.quant.owner_id` 与项目 Owner 相同。
3. 区分订单 `type`、订单 `state` 和作业 `status`。模型中的 `type` 包含 `outbound`、`service`、`transfer`；`state` 包含 `cancel`；`status` 表示作业进度。正常出库范围按 `type` 筛选，取消单按 `state` 排除。
4. 查询源订单产品时，从 `world.depot.outbound.order.outbound_order_product_ids` 读取产品行的 `product_id`。仅当任务明确询问已包装内容时，才查包装内容行。不要只用库存移动代替源订单行：订单可能早于仓库移动存在，且 `stock.move` 上的自定义订单行字段是 Integer 而非 ORM 关系。
5. 产品行 `quantity` 表示产品数量，`pallets` 表示托盘数。包装记录 `count` 表示相同包装件数；模型的 `total_quantity` 是包装内容行 `quantity` 之和，不乘 `count`。统计前选择一种粒度和数量口径。

## 产品集合、筛选与统计

- 产品身份是 `product.product` 变体记录。按产品记录 ID 去重；同一变体出现在多条订单行中仍是一个产品。
- 若 ORM Domain 能表达关联范围，先筛订单再查产品明细。字段只取 `product_id` 和确认范围所必需的字段。如果 `product.product` 无法沿现有关系表达筛选，再查最窄的源明细模型，并用 `search_records` 的 `result_mode="local"`、`result_field="product_id"` 将关联产品留在 Odoo 本地。使用源订单产品行；只有任务明确询问已包装内容时才查包装内容行。
- 默认 `search_records` 的 sample 模式最多向模型返回 100 条记录；这是样本上限，不是本地 ORM 查询上限。完整集合用 local 模式查询，工具只返回本次执行有效的 `result_ref`、目标模型及数量，不传回记录值或 ID。不要为把大批订单行传给模型而反复分页。
- 若查询多个来源模型，将每个来源分别筛选并投影到同一个目标模型，再将 `result_refs` 传给 `create_view`。Runtime 会在 Odoo 本地合并、按记录 ID 去重并应用目标模型 Domain。不要声称执行了未实际调用的分组或统计。
- 需要原生产品列表时，在 `product.product` 上调用 `create_view` 并提供所需显示字段和排序；有本地结果引用时用 `result_refs` 交付，无需把完整产品 Domain 或 ID 列表传入模型。工具只返回链接及摘要；Odoo 负责列表查询和分页。
- 基础出库订单模型没有通用的测试单标记。应通过当前模型元数据确认扩展字段；除非用户给出规则，不要仅凭参考号文本推断测试单。
