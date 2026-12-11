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

    @api.model
    def _check_relation_values(self, model_name, fields_to_check, rows):
        """Check Agent and current-user access for relational values about to be returned.

        Odoo's native web_read may obtain Many2one display_name through sudo and
        web_read_group may return a related group's label without applying the
        target model's Record Rules. This helper validates the values produced
        by the native operation before a caller sends them to the client.
        """
        if model_name not in self.env.registry.models or not isinstance(fields_to_check, (list, tuple, set)):
            return True
        model = self.env[model_name]
        if isinstance(rows, dict):
            rows = rows.get("records", rows.get("groups", []))
        if not isinstance(rows, (list, tuple)):
            return True

        def related_ids(value):
            if isinstance(value, dict):
                record_id = value.get("id")
                return [record_id] if type(record_id) is int and record_id > 0 else []
            if isinstance(value, (list, tuple)):
                if value and type(value[0]) is int and value[0] > 0:
                    return [value[0]]
                result = []
                for item in value:
                    result.extend(related_ids(item))
                return result
            return [value] if type(value) is int and value > 0 else []

        for item in fields_to_check:
            field_name = item.split(":", 1)[0] if isinstance(item, str) else None
            field = model._fields.get(field_name) if field_name else None
            if not field or not field.relational or not field.comodel_name:
                continue
            target = self.env[field.comodel_name]
            self._check_model_operation(field.comodel_name, "read")
            ids = []
            for row in rows:
                if not isinstance(row, dict) or field_name not in row:
                    continue
                value = row[field_name]
                if field.type == "many2one":
                    ids.extend(related_ids(value))
                elif isinstance(value, (list, tuple)):
                    for related_value in value:
                        ids.extend(related_ids(related_value))
                else:
                    ids.extend(related_ids(value))
            ids = list(dict.fromkeys(ids))
            if ids:
                self._check_model_operation(
                    field.comodel_name,
                    "read",
                    records=target.browse(ids),
                )
        return True

    @api.model
    def _check_model_paths(self, model_name, field_paths):
        """Check Agent/Odoo model Read for explicitly traversed relation paths."""
        if model_name not in self.env.registry.models or not isinstance(field_paths, (list, tuple, set)):
            return True
        for field_path in field_paths:
            if not isinstance(field_path, str):
                continue
            model = self.env[model_name]
            for part in field_path.replace("/", ".").split("."):
                part = part.split(":", 1)[0]
                field = model._fields.get(part)
                if not field:
                    break
                if not field.relational or not field.comodel_name:
                    break
                self._check_model_operation(field.comodel_name, "read")
                model = self.env[field.comodel_name]
        return True

    @api.model
    def _check_domain_paths(self, model_name, domain):
        """Authorize relational models explicitly named by an Odoo domain."""
        if not isinstance(domain, (list, tuple)):
            return True
        paths = []
        stack = [domain]
        while stack:
            node = stack.pop()
            if not isinstance(node, (list, tuple)):
                continue
            if len(node) == 3 and isinstance(node[0], str) and node[0] not in {"&", "|", "!"}:
                paths.append(node[0])
                continue
            stack.extend(node)
        return self._check_model_paths(model_name, paths)

    @api.model
    def _check_web_read_spec_models(self, model_name, specification):
        """Authorize related model types requested by a native web_read spec."""
        if model_name not in self.env.registry.models or not isinstance(specification, dict):
            return True
        model = self.env[model_name]
        for field_name, field_spec in specification.items():
            field = model._fields.get(field_name)
            if not field or not field.relational or not field.comodel_name:
                continue
            self._check_model_operation(field.comodel_name, "read")
            nested = field_spec.get("fields") if isinstance(field_spec, dict) else None
            if isinstance(nested, dict) and nested:
                self._check_web_read_spec_models(field.comodel_name, nested)
        return True

    @api.model
    def _check_web_read_relations(self, model_name, specification, rows):
        """Recursively validate relation IDs returned by Odoo web_read methods."""
        if model_name not in self.env.registry.models or not isinstance(specification, dict):
            return True
        if isinstance(rows, dict):
            rows = rows.get("records", [])
        if not isinstance(rows, (list, tuple)):
            return True
        model = self.env[model_name]

        def ids_from(value):
            if isinstance(value, dict):
                record_id = value.get("id")
                return [record_id] if type(record_id) is int and record_id > 0 else []
            if isinstance(value, (list, tuple)):
                if value and type(value[0]) is int and value[0] > 0:
                    return [value[0]]
                result = []
                for item in value:
                    result.extend(ids_from(item))
                return result
            return [value] if type(value) is int and value > 0 else []

        for field_name, field_spec in specification.items():
            field = model._fields.get(field_name)
            if not field or not field.relational or not field.comodel_name:
                continue
            target_model = self.env[field.comodel_name]
            self._check_model_operation(field.comodel_name, "read")
            values = [row[field_name] for row in rows if isinstance(row, dict) and field_name in row]
            ids = list(dict.fromkeys(
                record_id
                for value in values
                for record_id in (
                    ids_from(value)
                    if field.type == "many2one" or not isinstance(value, (list, tuple))
                    else [record_id for related_value in value for record_id in ids_from(related_value)]
                )
            ))
            if ids:
                self._check_model_operation(
                    field.comodel_name,
                    "read",
                    records=target_model.browse(ids),
                )
            nested = field_spec.get("fields") if isinstance(field_spec, dict) else None
            if isinstance(nested, dict) and nested:
                nested_rows = []
                for value in values:
                    if isinstance(value, dict):
                        nested_rows.append(value)
                    elif isinstance(value, (list, tuple)):
                        nested_rows.extend(item for item in value if isinstance(item, dict))
                if nested_rows:
                    self._check_web_read_relations(field.comodel_name, nested, nested_rows)
        return True

    @api.model
    def _check_export_relation_fields(self, model_name, fields_to_export):
        """Check Agent/model access for each explicitly exported relation path."""
        if model_name not in self.env.registry.models or not isinstance(fields_to_export, (list, tuple)):
            return True
        for item in fields_to_export:
            field_path = item.get("name") if isinstance(item, dict) else item
            if not isinstance(field_path, str):
                continue
            parts = [part for part in field_path.replace("/", ".").split(".") if part]
            model = self.env[model_name]
            for part in parts:
                field = model._fields.get(part)
                if not field:
                    break
                if not field.relational or not field.comodel_name:
                    break
                self._check_model_operation(field.comodel_name, "read")
                model = self.env[field.comodel_name]
        return True
