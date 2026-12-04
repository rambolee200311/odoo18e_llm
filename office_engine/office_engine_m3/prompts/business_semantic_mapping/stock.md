---
{
  "mapping_id": "SEM-MAP-STOCK-01",
  "version": "1.1",
  "aliases": ["stock", "inventory", "inventory balance", "on hand", "stock on hand", "warehouse stock", "stock level", "stock levels", "stock movement", "stock movements", "stock transaction", "仓储业务", "库存", "库存量", "现存量", "在库", "库存余额", "仓库库存", "库位库存", "库存变动", "库存流水", "出入库流水"]
}
---
# 库存与仓储数据（Stock and Warehouse Data）

## 业务对象与模型角色

- 当前库存位置：`stock.quant` 是产品、库位、批次、包装、货主等维度下的现存量快照。
- 库存需求/业务事件：`stock.move` 表示库存移动；`stock.move.line` 表示更细的实际操作行。
- 作业单：`stock.picking` 组织一次仓库操作并关联 move 与 move line。
- 仓储结构：`stock.location` 是库位及其层级；`stock.warehouse` 是仓库及其默认库位、操作类型配置。
- 产品/批次/包装：`product.product`、`stock.lot`、`stock.quant.package` 分别是产品变体、批次/序列对象、Odoo 包装容器。

## 已确认的关联字段

- `stock.quant.product_id`（Many2one）→ `product.product`；`location_id`（Many2one）→ `stock.location`；`lot_id`（Many2one）→ `stock.lot`；`package_id`（Many2one）→ `stock.quant.package`；`owner_id`（Many2one）→ `res.partner`。
- `stock.location.quant_ids`（One2many，inverse `stock.quant.location_id`）→ `stock.quant`；`stock.location.location_id`（Many2one，自关联）→ 上级 `stock.location`；`child_ids`（One2many，inverse `stock.location.location_id`）→ 子库位；`warehouse_id`（Many2one）→ `stock.warehouse`；本部署扩展 `location_type`（Many2one）→ `stock.location.type`。
- `stock.warehouse.view_location_id`、`lot_stock_id`、`wh_input_stock_loc_id`、`wh_output_stock_loc_id`（Many2one）→ `stock.location`；`in_type_id`、`out_type_id`、`int_type_id`（Many2one）→ `stock.picking.type`。
- `stock.picking.picking_type_id`、`location_id`、`location_dest_id`、`partner_id`（Many2one）→ 操作类型、源/目标库位、联系人；`move_ids`（One2many，inverse `stock.move.picking_id`）→ `stock.move`；`move_line_ids`（One2many，inverse `stock.move.line.picking_id`）→ `stock.move.line`。
- `stock.move.picking_id`（Many2one）→ `stock.picking`；`product_id`（Many2one）→ `product.product`；`move_line_ids`（One2many，inverse `stock.move.line.move_id`）→ `stock.move.line`；`location_id` / `location_dest_id`（Many2one）→ 源/目标库位；`restrict_partner_id`（Many2one）→ 货主 `res.partner`。
- `stock.move.line.move_id`（Many2one）→ `stock.move`；`stock.move.line.picking_id`（Many2one）→ `stock.picking`；`stock.move.line.product_id`（Many2one）→ `product.product`；`stock.move.line.lot_id`（Many2one）→ `stock.lot`；`stock.move.line.location_id` / `stock.move.line.location_dest_id`（Many2one）→ 源/目标 `stock.location`；`stock.move.line.package_id` / `stock.move.line.result_package_id`（Many2one）→ 来源/结果 `stock.quant.package`；`stock.move.line.owner_id`（Many2one）→ `res.partner`；`stock.move.line.product_uom_id`（Many2one）→ `uom.uom`。
- `stock.lot.product_id`（Many2one）→ `product.product`；`quant_ids`（One2many，inverse `stock.quant.lot_id`）→ `stock.quant`；`location_id`（Many2one）→ `stock.location`；`product_uom_id` 为相关 UoM 投影。自定义批次字段 `bill_of_lading`、`cntrno` 是文本值，不是额外关系。
- `stock.quant.package.location_id`、`owner_id`（Many2one）→ `stock.location`、`res.partner`；`quant_ids`（One2many，inverse `stock.quant.package_id`）→ `stock.quant`。本部署 `stock.quant.package.inbound_order_id`（Many2one）→ `world.depot.inbound.order`；`actual_inbound_pallet_id`（Many2one）→ `world.depot.inbound.order.actual.pallet`。
- 本部署 `stock.picking.inbound_order_id` / `outbound_order_id`（Many2one）→ 入库/出库业务根订单；Picking 可由订单根的 `stock_picking_id`、`picking_PICK`、`picking_Out` 等字段直接引用，须根据任务和实际操作阶段选用。
- `stock.move.inbound_order_product_pallet_id`、`outbound_order_product_id`、`transfer_order_line_id` 在本部署声明为 Integer，而非 Many2one；它们只是存储 ID 数值，不是 ORM 可遍历关系。不要据此直接查询关系字段路径。
- `product.product.product_tmpl_id`（Many2one）→ `product.template`；`categ_id`（related Many2one）→ `product.category`；`uom_id`、`uom_po_id`（Many2one）→ `uom.uom`。

## 粒度与库存业务语义

- `stock.quant` 表达读取时点的现存量；`stock.move` 和 `stock.move.line` 表达需求、调拨或已执行事件。期间入库/出库流量需要按对应事件、日期和状态读取，不能从当前 quant 倒推。
- `stock.move.line.quantity` 按该行 `product_uom_id` 的操作单位表达；产品默认 `uom_id` 与操作 UoM 可能不同。把不同单位相加前必须确认换算口径和实际字段元数据。
- Odoo `stock.quant.package` 是包装容器；自定义业务托盘行或入库订单托盘不是自动等同于此包装模型。通过包裹 `quant_ids` 获取产品库存，与订单层的 pallets/quantity 是不同数据来源和粒度。
- 库位自关联层级、内部/供应商/客户等用处及 `location_type`、`is_bonded` 扩展信息可说明库存位置语义；它们不自动添加过滤条件。
- 当前本地扩展还在 `stock.lot` 增加提单号和集装箱号；字段可用于批次语境，但不据此推定每笔移动都具有批次数据。

## 使用方式

先按用户任务区分“当前有多少库存”“期间发生了什么移动”“哪一张作业单执行”等事实，再使用对应模型及关系。需要状态、时间、字段标签或 Selection 时按需调用 Retriever `describe`。此 Mapping 不设仓库、公司、项目、状态、日期或正库存默认条件。

## 来源

Odoo 18 `addons/stock/models/stock_quant.py`、`stock_move.py`、`stock_move_line.py`、`stock_picking.py`、`stock_location.py`、`stock_warehouse.py`、批次与包装模型；`addons/worlddepot/models/my_stock.py:28-94`；`addons/stock_barcode_lite/models/stock_quant_package.py:1-30`；运行时 Registry 关系核对见 CC-M4-07 IHR/ATR 附件。
