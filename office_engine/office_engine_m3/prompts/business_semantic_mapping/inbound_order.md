---
{
  "mapping_id": "SEM-MAP-INBOUND-01",
  "version": "1.1",
  "aliases": ["inbound order", "inbound orders", "receiving order", "receiving", "goods receipt", "warehouse receipt", "inbound", "入库", "入库订单", "入库单", "收货", "收货单", "到货单"]
}
---
# 入库订单（Inbound Order）

## 业务对象与模型角色

- 根订单：`world.depot.inbound.order`，表示入库业务单据。源码中的 `type` 包含 `inbound`、`service`、`transfer`；按用户任务判断范围，不自行添加类型过滤。
- 父级产品/托盘行：`world.depot.inbound.order.product`。表示订单上的父层产品或托盘行，不能默认每行都有产品。
- 托盘子产品行：`world.depot.inbound.order.products.pallet`。记录托盘层的具体产品及每托盘数量；父行的 `product_id` 为空时，产品身份可能只在此层。
- 序列号行：`world.depot.inbound.order.product.serial.number`，粒度为父产品行下的序列号记录。
- 仓库执行对象：`stock.picking`、`stock.move`、`stock.move.line` 表示实际仓库作业及移动，不等同于业务订单或计划产品行。

## 已确认的关联字段

下列箭头均为实际 ORM 关系；`related Many2one` 表示相关字段投影，不是另一条独立业务关系。

- `world.depot.inbound.order.project` — `project`（Many2one）→ `project.project`。
- `world.depot.inbound.order` — `inbound_order_product_ids`（One2many，inverse `world.depot.inbound.order.product.inbound_order_id`）→ `world.depot.inbound.order.product`；反向 `inbound_order_id`（Many2one）→ 入库订单。
- `world.depot.inbound.order.product` — `inbound_order_product_pallet_ids`（One2many，inverse `world.depot.inbound.order.products.pallet.inbound_order_product_id`）→ `world.depot.inbound.order.products.pallet`；子行反向 `inbound_order_product_id`（Many2one）→ 父产品行。
- `world.depot.inbound.order.product` — `product_serial_number_ids`（One2many，inverse `world.depot.inbound.order.product.serial.number.inbound_order_product_id`）→ `world.depot.inbound.order.product.serial.number`；序列行反向 `inbound_order_product_id`（Many2one）→ 父产品行。
- `world.depot.inbound.order.products.pallet` — `inbound_order_id`（related Many2one，经 `inbound_order_product_id.inbound_order_id`）→ `world.depot.inbound.order`。
- `world.depot.inbound.order` — `stock_picking_id`（Many2one）→ `stock.picking`；反向扩展字段 `stock.picking.inbound_order_id`（Many2one）→ 入库订单。
- `stock.picking` — `move_ids`（One2many，inverse `stock.move.picking_id`）→ `stock.move`；`move_line_ids`（One2many，inverse `stock.move.line.picking_id`）→ `stock.move.line`。
- `stock.move` — `move_line_ids`（One2many，inverse `stock.move.line.move_id`）→ `stock.move.line`；移动与明细分别关联 `product_id`（Many2one）→ `product.product`、`location_id` / `location_dest_id`（Many2one）→ `stock.location`。移动明细另有 `lot_id`（Many2one）→ `stock.lot`、`package_id` / `result_package_id`（Many2one）→ `stock.quant.package`、`product_uom_id`（Many2one）→ `uom.uom`。
- `product.product` — `product_tmpl_id`（Many2one）→ `product.template`；`categ_id`（related Many2one）→ `product.category`；`uom_id` / `uom_po_id`（Many2one）→ `uom.uom`。
- 项目扩展：`project.project.category`（Many2one）→ `product.category`；`owner`（Many2one）→ `res.partner`；`warehouse`（Many2one）→ `stock.warehouse`；`inbound_pick_type`（Many2one）→ `stock.picking.type`。订单的 `project_category_id`、`owner` 为项目关系的 related Many2one 投影；订单 `pick_type`（Many2one）及 `warehouse`（Many2one）是订单自己的关联字段。
- 标准 Stock 关系可从 `stock.location.quant_ids`（One2many，inverse `stock.quant.location_id`）到 `stock.quant`，再由 quant 的 `product_id`、`location_id`、`lot_id`、`package_id`、`owner_id`（均 Many2one）分别连接产品、库位、批次、包装及 `res.partner` 货主。

## 数据粒度与特殊计算口径

- 订单、父产品/托盘行、托盘子产品行、序列号、库存移动及库存移动明细是不同粒度。要保持每单一行时，应收集所需子数据但由输出计划维持订单行粒度。
- 源码在父行 `_compute_quantity` 中按以下口径计算父行总产品数量：`父行.quantity = Σ(每条托盘子产品行.quantity × 父行.pallets)`。子行 quantity 表示每托盘产品数量，父行 pallets 是乘数。汇总时不要同时再加父行已计算总量与子行展开量，避免重复计算。
- 父行 `product_id` 可为空；只有托盘子产品行拥有产品关联时，仍须从子行取得产品和数量。空的父层产品字段不表示订单没有产品。
- 父行 `weight_total` 源码按 `Σ(子行.weight × 子行.quantity × 父行.pallets)` 计算，单位 kg；子行 `weight_subtotal` 为单托盘子行数量乘产品重量。勿混用父总量、每托盘量和产品行数量。
- 计划订单日期、计划到货日期、实际入库日期及 Picking 完成时间代表不同事件。若用户未明确日期口径而选择会改变结果，应以普通字段元数据及业务澄清确定，不从 Mapping 添加默认日期条件。
- Project 的 `package_generation_mode`、`pallet_structure_mode` 影响托盘/包装生成语境；仅在任务涉及该业务含义时参考，不自动当作筛选条件。

## 使用方式

匹配当前任务时可直接使用上述已知关系；普通字段标签、Selection、字段类型及未列出的关系按需通过 `odoo_record_retriever.describe` 获取。Mapping 不添加类型、状态、日期、公司或项目过滤条件；当前用户的明确任务决定范围。

## 来源

`addons/worlddepot/models/inbound_order.py:10-105,592-675,737-825,962-982`；`addons/worlddepot/models/my_stock.py:35-94`；`addons/stock_barcode_lite/models/stock_quant_package.py:1-30`；`addons/wd_project_profile/models/project_project.py:7-30`；Odoo 标准 Stock/Product 模型。运行时 Registry 关系核对记录见 CC-M4-07 IHR/ATR 的关系证据附件。
