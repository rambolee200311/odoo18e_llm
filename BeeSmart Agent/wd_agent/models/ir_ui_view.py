from odoo import api, models


_AGENT_VIEW_PREFIX = "[BeeSmart Agent View]"


class IrUiView(models.Model):
    _inherit = "ir.ui.view"

    @api.model
    def default_view(self, model, view_type):
        """Keep generated Agent views out of Odoo's implicit default selection."""
        view = self.search([
            ("model", "=", model),
            ("type", "=", view_type),
            ("mode", "=", "primary"),
            ("name", "not like", f"{_AGENT_VIEW_PREFIX}%"),
        ], limit=1)
        return view.id
