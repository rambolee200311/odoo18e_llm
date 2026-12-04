"""Keep generated Office outputs immutable and private after delivery."""

from odoo import _, models
from odoo.exceptions import AccessError


class IrAttachment(models.Model):
    """封装 `IrAttachment` 对应的功能、状态或数据结构。"""
    _inherit = "ir.attachment"

    def _office_engine_output_records(self):
        return self.filtered(
            lambda attachment: attachment.res_model == "office.document.request" and bool(attachment.res_id)
        )

    def write(self, vals):
        '写入 `write` 所标识的输入、状态或结果。参数：`vals`：需要写入的字段值。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。'
        if self._office_engine_output_records() and not self.env.su:
            raise AccessError(_("Generated Office result attachments are immutable."))
        return super().write(vals)

    def unlink(self):
        """解除关联 `unlink` 所标识的输入、状态或结果。返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
        if self._office_engine_output_records() and not self.env.su:
            raise AccessError(_("Generated Office result attachments cannot be deleted."))
        return super().unlink()
