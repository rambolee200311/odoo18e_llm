"""本模块实现 Office Engine 中 `office_workbook_version` 对应的 Odoo 模型扩展与业务处理。"""
from odoo import fields, models


class OfficeWorkbookVersionM3(models.Model):
    """封装 `OfficeWorkbookVersionM3` 对应的功能、状态或数据结构。"""
    _inherit = "office.workbook.version"

    data_integrity_receipt_json = fields.Text(readonly=True, copy=False)
