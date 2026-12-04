---
{
  "mapping_id": "SEM-MAP-PROJECT-01",
  "version": "1.1",
  "aliases": ["project", "projects", "customer project", "project profile", "project settings", "project configuration", "项目", "项目档案", "客户项目", "项目配置", "项目设置", "项目资料", "项目编号"]
}
---
# 项目（Project）

## 业务对象与模型角色

- 项目模型：`project.project`。本部署扩展该模型保存项目类别、负责人、仓库和出入库操作类型等配置。
- 入库根订单 `world.depot.inbound.order` 与出库根订单 `world.depot.outbound.order` 均通过各自的 `project` 字段关联项目。名称相似不代表存在业务关联。
- 项目配置与分析账户、产品类别、货主联系人、仓库及 Picking 类型是不同业务实体，不可混用。

## 已确认的关联字段

格式为“来源模型 — 字段（关系类型）→ 目标模型”。

- `project.project.category`（Many2one，本部署扩展）→ `product.category`。
- `project.project.owner`（Many2one，本部署扩展）→ `res.partner`。
- `project.project.warehouse`（Many2one，本部署扩展）→ `stock.warehouse`。
- `project.project.inbound_pick_type`（Many2one，本部署扩展）→ `stock.picking.type`；`project.project.outbound_pick_type`（Many2one，本部署扩展）→ `stock.picking.type`。
- `project.project.partner_id`（标准 Many2one）→ `res.partner`；`account_id`（标准 Many2one）→ `account.analytic.account`。标准客户/联系人和项目 owner 是不同关系角色。
- `project.project.allowed_user_ids`（Many2many，本部署扩展）→ `res.users`，表示允许用户关系，不是项目成员/业务订单明细的替代。
- `world.depot.inbound.order.project`（Many2one）→ `project.project`；订单 `project_category_id`、`owner` 为 related Many2one 项目属性投影。订单根另有自己的 `warehouse`（Many2one）→ `stock.warehouse`、`pick_type`（Many2one）→ `stock.picking.type`。
- `world.depot.outbound.order.project`（Many2one）→ `project.project`；`owner` 是 related Many2one 到 `project.owner`。订单根自己的 `warehouse`、`pick_type` 分别是 Many2one → `stock.warehouse`、`stock.picking.type`。
- 从项目配置可继续到仓库：`stock.warehouse.view_location_id`、`lot_stock_id`、`wh_input_stock_loc_id`、`wh_output_stock_loc_id`（Many2one）→ `stock.location`；`in_type_id`、`out_type_id`、`int_type_id`（Many2one）→ `stock.picking.type`。具体字段是否与任务相关再按需使用。
- 从项目产品类别可关联产品：`product.product.categ_id`（related Many2one）→ `product.category`；`product.product.product_tmpl_id`（Many2one）→ `product.template`。产品类别关联不等于已选订单产品集合。

## 特殊配置语义

- `package_generation_mode` 的源代码选项为 `inbound`、`picking`、`none`，描述包装记录生成方式；`pallet_structure_mode` 为 `known` / `unknown`，描述托盘结构是否已知。源码约束 unknown 托盘结构需配 inbound 包装生成模式。这些配置帮助解释项目处理方式，不自动作为数据过滤或用户需求。
- `stock_report_date_mode` 的选项为 `business`（按订单业务日期）及 `validation`（按 Picking 验证时间）；相关库存/费用报表依该值选取周期日期。普通订单 `date`、实际操作日期和 Picking 完成时间仍是不同事实，任务日期含义不清楚时不能凭该配置改写用户指定口径。
- `inbound_cmr_template_file`、`outbound_cmr_template_file` 是项目报告模板附件，不表示普通 Excel 导出必须使用该模板。
- 项目 owner、partner_id、货主和仓库联系人可能分别代表不同角色。仅在用户任务需要时加载相应关系。

## 使用方式

明确指定项目时通过真实订单 `project` 关系取得相关订单；不要仅凭名字相似将其他项目并入。普通字段、状态、Selection 和查询条件按需通过 Retriever `describe` 获取。Mapping 不提供默认项目、订单类型、日期、状态、仓库或类别过滤。

## 来源

`addons/wd_project_profile/models/project_project.py:7-30`；`addons/worlddepot/models/inbound_order.py:24-49`；`addons/worlddepot/models/outbound_order.py:31-48`；`addons/wd_outbound_payable/models/inbound_order_payable.py:21-25`、`outbound_order_payable.py:38-48`；Odoo Project/Analytic/Stock/Product 标准模型。运行时关系核对见 CC-M4-07 IHR/ATR 附件。
