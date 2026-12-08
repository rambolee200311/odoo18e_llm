from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    wd_agent_openai_api_key = fields.Char(
        string="OpenAI API Key",
        config_parameter="wd_agent.openai_api_key",
        groups="base.group_system",
    )
    wd_agent_model = fields.Char(
        string="Model ID",
        default="gpt-6-luna",
        config_parameter="wd_agent.model_id",
        groups="base.group_system",
    )
