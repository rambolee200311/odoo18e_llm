from odoo import api, fields, models


class WdAgentThread(models.Model):
    _name = "wd.agent.thread"
    _description = "BeeSmart Agent Thread"
    _order = "write_date desc, id desc"

    name = fields.Char(required=True, default="New Agent Thread")
    user_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, index=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company, index=True)
    active = fields.Boolean(default=True, index=True)
    message_ids = fields.One2many("wd.agent.message", "thread_id", string="Messages")
    openai_conversation_id = fields.Char(copy=False, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        """把用户和公司绑定到当前会话，避免客户端指定其他所有者。"""
        for vals in vals_list:
            vals["user_id"] = self.env.uid
            vals.setdefault("company_id", self.env.company.id)
        return super().create(vals_list)
