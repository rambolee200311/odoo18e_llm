---
{
  "mapping_id": "SEM-MAP-CONTACT-01",
  "version": "1.1",
  "aliases": ["contact", "contacts", "partner", "partners", "customer", "customers", "client", "clients", "supplier", "suppliers", "vendor", "vendors", "recipient", "consignee", "ship-to", "delivery address", "联系人", "客户", "供应商", "供货方", "合作方", "业务伙伴", "收货人", "收货方", "收件人", "收货地址", "送货地址", "配送地址", "货主"]
}
---
# 联系人、公司及地址（Contact and Partner）

## 业务对象与模型角色

- Odoo 联系人和公司共享模型 `res.partner`；个人、公司、供应商、客户、收货人及地址可能是不同记录或业务角色。
- 本部署以项目 owner、入库/出库订单上的角色字段和出库送货地址关联来表达业务角色；不能只因两个字段都指向联系人就认定角色相同。
- 联系人当前地址与业务单据保存的地址快照可能来自不同时间点，用户要查哪一方取决于任务语义。

## 已确认的关联字段

- `res.partner.parent_id`（Many2one，自关联）→ 上级公司/联系人；`res.partner.child_ids`（One2many，inverse `res.partner.parent_id`）→ 下属联系人/地址。
- `res.partner.category_id`（Many2many）→ `res.partner.category`；`country_id`（Many2one）→ `res.country`；`state_id`（Many2one）→ `res.country.state`；`commercial_partner_id`（Many2one，自关联）→ 商业实体联系人。
- 本部署 `project.project.owner`（Many2one 扩展）→ `res.partner`；标准 `project.project.partner_id`（Many2one）→ `res.partner`。Owner 与标准项目客户字段不是同一关系。
- `world.depot.inbound.order.owner` 是 related Many2one 到 `project.owner`；入库订单根没有独立的“供应商/货主”必然等同字段，按实际模型字段和用户含义确定。
- `world.depot.outbound.order.unload_company`（Many2one）→ 收货/卸货联系人；`delivery_company`（Many2one）→ 承运/配送公司；`delivery_partner_id`（Many2one）→ 送货地址联系人；三者角色不同。订单 `delivery_country_id`（Many2one）→ `res.country`。
- 本部署扩展 `res.partner.source_project_id`（Many2one）→ `project.project`，可表示该送货地址记录的来源项目；不是 `project.project.owner` 的反向别名。
- 标准 `res.partner` 的联系地址层级可结合 `type` 等普通字段描述；普通字段含义与 Selection 值按需由 Retriever `describe` 获取。

## 数据粒度与特殊语义

- 公司、公司下子联系人、送货地址、商业实体、订单收货方和项目 owner 可能指向相关记录，但不是同一数据粒度。除非用户要求，不自动将父记录、所有子地址或所有后代合并。
- 本部署的出库流程可从选定 `delivery_partner_id` 将街道、城市、邮编、国家、电话等复制到出库订单字段。联系人是当前关联对象；订单复制字段是下单时快照。用户询问历史单据地址时应依据单据快照，询问联系人当前地址时依据当前 Partner。
- 本部署在 `res.partner` 增加 `shipping_line`、`truck`、`agency`、`warehouse`、`terminal` 等角色布尔字段；它们只对相应本地业务有意义，不是标准 Odoo 联系人必备字段，也不构成默认查询过滤条件。

## 使用方式

先依用户使用的业务角色选择订单/项目/联系人关系，再按需读取字段元数据。Mapping 不代替业务歧义澄清，不设置客户、供应商、收货人、地址类型或活动状态默认筛选。

## 来源

Odoo 18 `addons/base/models/res_partner.py`；`addons/worlddepot/models/my_partner.py:1-20`；`addons/worlddepot/models/outbound_order.py:19-151`；`addons/worlddepot/models/outbound_order_delivery_address.py:8-30,116-190`；`addons/wd_project_profile/models/project_project.py:7-25`；运行时关系核对见 CC-M4-07 IHR/ATR 附件。
