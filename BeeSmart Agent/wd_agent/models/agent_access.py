from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


_OPERATION_FIELDS = {
    "read": "perm_read",
    "create": "perm_create",
    "write": "perm_write",
    "unlink": "perm_unlink",
}

# These are security/configuration surfaces, not business data. A grant row
# must never turn them into Agent-readable or Agent-writable objects.
_PROTECTED_MODELS = frozenset({
    "res.users",
    "res.groups",
    "ir.model",
    "ir.model.fields",
    "ir.model.access",
    "ir.rule",
    "ir.config_parameter",
    "ir.cron",
    "ir.actions.server",
    "base.automation",
    "wd.agent.access",
    "wd.agent.api.access",
})


class AgentObjectAccessError(AccessError):
    """Access denial with a stable internal category for API diagnostics."""

    def __init__(self, error_type, message, *, model_name=None, operation=None):
        super().__init__(message)
        self.error_type = error_type
        self.model_name = model_name
        self.operation = operation


class WdAgentAccess(models.Model):
    _name = "wd.agent.access"
    _description = "BeeSmart Agent Object Access Rights"
    _rec_name = "name"
    # `ir.model.name` is translated. Keep the related display name computed
    # so this table does not store translated values in a varchar column.
    _order = "model_id, id"

    name = fields.Char(related="model_id.name", string="Name", required=True, readonly=True)
    model_id = fields.Many2one(
        "ir.model",
        string="Model",
        required=True,
        index=True,
        ondelete="cascade",
    )
    perm_read = fields.Boolean(string="Read", default=False)
    perm_create = fields.Boolean(string="Create", default=False)
    perm_write = fields.Boolean(string="Write", default=False)
    perm_unlink = fields.Boolean(string="Unlink", default=False)
    active = fields.Boolean(default=True, index=True)

    _sql_constraints = [
        (
            "model_id_unique",
            "unique(model_id)",
            "An Agent Object Access record already exists for this model.",
        ),
    ]

    @api.model
    def _check_model_operation(self, model_name, operation, records=None):
        """Check the Agent-wide grant and the current Odoo user's access.

        The method is intentionally private and is not wired into Runtime
        routes in CC-01. Later CCs can reuse it at their trusted service
        boundaries.
        """
        if not isinstance(operation, str) or operation not in _OPERATION_FIELDS:
            raise ValidationError("The requested Object Access operation is invalid.")
        if not isinstance(model_name, str) or model_name not in self.env.registry.models:
            raise AgentObjectAccessError(
                "object_agent_denied",
                "The requested Odoo model is unavailable.",
                model_name=model_name if isinstance(model_name, str) else None,
                operation=operation,
            )
        if model_name in _PROTECTED_MODELS:
            raise AgentObjectAccessError(
                "protected_object",
                "Agent access to protected configuration is denied.",
                model_name=model_name,
                operation=operation,
            )

        grant = self.sudo().search([
            ("model_id.model", "=", model_name),
            ("active", "=", True),
        ], limit=1)
        if not grant or not getattr(grant, _OPERATION_FIELDS[operation]):
            raise AgentObjectAccessError(
                "object_agent_denied",
                f"Agent Object Access denies {operation} on {model_name}.",
                model_name=model_name,
                operation=operation,
            )

        model = self.env[model_name]
        if records is None:
            target = model.browse()
        else:
            if getattr(records, "_name", None) != model_name:
                raise ValidationError("Object Access records must match the requested model.")
            # Re-browse through the caller's environment so a privileged
            # recordset cannot bypass the current user's Record Rules.
            target = model.browse(records.ids)
        try:
            target.check_access(operation)
        except AccessError as exc:
            raise AgentObjectAccessError(
                "odoo_model_access_denied",
                f"Current Odoo user access denies {operation} on {model_name}.",
                model_name=model_name,
                operation=operation,
            ) from exc
        return True
