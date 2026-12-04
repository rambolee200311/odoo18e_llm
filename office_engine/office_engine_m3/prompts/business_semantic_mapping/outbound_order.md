---
{
  "mapping_id": "SEM-MAP-OUTBOUND-01",
  "version": "1.1",
  "aliases": ["outbound order", "outbound orders", "dispatch order", "dispatch", "shipping order", "shipment", "delivery order", "outbound", "出库", "出库订单", "出库单", "发货", "发货单", "发运", "配送单"]
}
---
# 出库订单（Outbound Order）

## 业务对象与模型角色

- 根订单：`world.depot.outbound.order`；源码中的 `type` 为 `outbound`、`service` 或 `transfer`。按用户任务识别订单种类，不自行添加默认筛选。
- 订单产品行：`world.depot.outbound.order.product`，每条产品行通过 `outbound_order_id` 归属于根订单。
- 包装信息：`world.depot.outbound.order.pack.info` 表示包装单元/包装记录；其子模型 `world.depot.outbound.order.pack.product` 表示包装内产品。
- 序列/批次明细：`world.depot.outbound.order.product.serial.number` 可关联订单产品行或根订单，并连接产品、批次及 Picking。
- `stock.picking`、`stock.move`、`stock.move.line` 是仓库执行记录；Picking 阶段记录与实际出库阶段不是同一概念。

## 已确认的关联字段

箭头格式为“来源模型 — 字段（关系类型）→ 目标模型”。One2many 同时注明目标模型上的反向 Many2one。

- `world.depot.outbound.order` — `project`（Many2one）→ `project.project`。
- 根订单 — `outbound_order_product_ids`（One2many，inverse `world.depot.outbound.order.product.outbound_order_id`）→ `world.depot.outbound.order.product`；产品行反向 `outbound_order_id`（Many2one）→ 根订单。
- 根订单 — `outbound_order_pack_ids`（One2many，inverse `world.depot.outbound.order.pack.info.outbound_order_id`）→ `world.depot.outbound.order.pack.info`；包装信息 — `pack_product_ids`（One2many，inverse `world.depot.outbound.order.pack.product.pack_info_id`）→ `world.depot.outbound.order.pack.product`。
- 包装产品 — `pack_info_id`（Many2one）→ 包装信息；`product_id`（Many2one）→ `product.product`；`uom_id`（related Many2one）→ `uom.uom`。
- 产品行 — `product_id`（Many2one）→ `product.product`；`outbound_order_product_serial_numbers`（One2many，inverse `world.depot.outbound.order.product.serial.number.outbound_order_product_id`）→ 序列行。
- 根订单 — `outbound_order_product_serial_numbers`（One2many，inverse `world.depot.outbound.order.product.serial.number.outbound_order_id`）→ 可直接挂在订单上的汇总序列行。序列模型的 `outbound_order_product_id`、`outbound_order_id` 均为可空 Many2one，不能假设每条序列数据同时有两个父级。
- 根订单 — `picking_PICK`、`picking_Out`、`whole_pallet_picking_id`、`partial_pallet_picking_id`（各 Many2one）→ `stock.picking`。这些是不同用途/阶段的独立引用，不应互相替代或假设都指向同一 Picking。
- 根订单 — `outgoing_picking_lines`（One2many，inverse `stock.picking.outbound_order_id`）→ `stock.picking`；Picking 的 `move_ids`（One2many，inverse `stock.move.picking_id`）→ `stock.move`，`move_line_ids`（One2many，inverse `stock.move.line.picking_id`）→ `stock.move.line`。`stock.move.move_line_ids` 另以 `move_id` 为反向 Many2one。
- Picking — `inbound_order_id` / `outbound_order_id`（Many2one 扩展字段）→ 对应的入库/出库根订单。
- Root `project` 关联项目；`owner` 为 related Many2one 到 `project.owner`。项目扩展 `category` → `product.category`、`owner` → `res.partner`、`warehouse` → `stock.warehouse`、`outbound_pick_type` → `stock.picking.type`。订单自己的 `warehouse` 和 `pick_type` 也是独立 Many2one，不要把它们当作项目字段的别名。
- 根订单 `unload_company`、`delivery_company`、`delivery_partner_id`（Many2one）→ `res.partner`；`delivery_country_id`（Many2one）→ `res.country`。交付地址模型扩展 `res.partner.source_project_id`（Many2one）→ `project.project`；联系人常规的 `parent_id`（Many2one）和 `child_ids`（One2many，inverse `parent_id`）表达联系人/地址层级。
- 托盘子产品/订单产品 — `product_id`（Many2one）→ `product.product`；产品 — `product_tmpl_id`（Many2one）→ `product.template`，`uom_id` / `uom_po_id`（Many2one）→ `uom.uom`，`categ_id`（related Many2one）→ `product.category`。
- `world.depot.outbound.order.pack.product.lot_id` 源码声明目标为 `stock.production.lot`，但当前运行时 Registry 将该 comodel 解析为 `_unknown`，而系统已有的标准模型是 `stock.lot`。因此此字段当前不能作为已确认可遍历的 `stock.lot` 关系；需要批次/序列时，使用 Registry 确认有效的产品序列明细 `lot_id` 或 Stock 移动明细关系。

## 数据粒度与特殊业务口径

- 订单、订单产品行、包装信息、包装内产品、序列号、Stock move 与 move line 是不同粒度。一个产品可能同时出现在订单行和包装结构中；对同一业务指标不要把两套表示直接相加，先按用户要的业务口径选取来源。
- 产品行 `quantity` 是产品数量；`pallets` 是托盘数，含义不同。源码的 `weight_subtotal = (product.weight or 0) × (quantity or 0)`，重量单位 kg；不要用 pallets 代替产品数量。
- 包装信息 `count` 表示相同包装记录的包装件数；源码 `total_quantity` 仅为 `Σ(pack_product.quantity)`，并未乘 `count`。需要按包装件数展开的总件数时，须依据任务口径和真实数据确认，不能把字段名当成已乘包装数。
- `picking_PICK` 与 `picking_Out` 分别表示 Picking/出库阶段关联；实际完成时间可能来自各自 Picking 的完成时间，业务订单日期、计划日期及实际出库日期需按用户指定口径区分。
- `delivery_partner_id` 是当前关联的联系人/送货地址；`delivery_street`、`delivery_city`、`delivery_zip`、`delivery_country_id` 等订单字段是选择地址时复制到订单的快照。用户要求订单当时的送货地址时，不能以联系人当前地址替代订单快照。
- 项目 `stock_report_date_mode` 区分业务订单日期与 Picking 验证时间的报表口径；它只在任务涉及该报表日期语义时作为依据，不自动增加日期筛选。

## 使用方式

任务需要时可直接采用这里的已知关系。普通字段标签、Selection、状态值及未列出的字段按需通过 `odoo_record_retriever.describe` 获取。Mapping 不添加类型、状态、日期、项目、公司或仓库过滤条件。

## 来源

`addons/worlddepot/models/outbound_order.py:19-151,1557-1682,1795-1820`；`addons/worlddepot/models/outbound_order_pack_info.py:1-188`；`addons/worlddepot/models/outbound_order_delivery_address.py:8-30,116-190`；`addons/worlddepot/models/my_stock.py:53-94`；`addons/wd_project_profile/models/project_project.py:7-30`；运行时 Registry 对 `stock.production.lot`/`stock.lot` 的差异记录见 CC-M4-07 IHR/ATR 关系证据。
