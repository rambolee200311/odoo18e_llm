from odoo import fields, models


class WdAgentMessage(models.Model):
    _name = "wd.agent.message"
    _description = "BeeSmart Agent Message"
    _order = "id"

    thread_id = fields.Many2one("wd.agent.thread", required=True, ondelete="cascade", index=True)
    role = fields.Selection([("user", "User"), ("assistant", "Assistant")], required=True, index=True)
    body = fields.Text()
    context_snapshot = fields.Text()
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "wd_agent_message_attachment_rel",
        "message_id",
        "attachment_id",
        string="Attachments",
    )
    provider_response_id = fields.Char(readonly=True)
    model_id = fields.Char(readonly=True)
    usage_json = fields.Text(readonly=True)
    action_url = fields.Char(copy=False, readonly=True)
