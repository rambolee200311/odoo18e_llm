from datetime import timedelta
import uuid

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from .view_generator_utils import AgentInternalAccessError


_RESULT_TTL_DAYS = 30
_ROW_BATCH_SIZE = 500
_RESOURCE_PREFIXES = {
    "ir.actions.act_window": "[BeeSmart Agent Action]",
    "ir.ui.view": "[BeeSmart Agent View]",
}


class NullableInteger(fields.Integer):
    """Integer storage which keeps SQL NULL distinct from numeric zero."""

    def convert_to_column(self, value, record, values=None, validate=True):
        if value is None or value is False:
            return None
        return int(value)

    def convert_to_cache(self, value, record, validate=True):
        if value is None or value is False:
            return None
        return int(value)

    def convert_to_record(self, value, record):
        return False if value is None else value


class NullableFloat(fields.Float):
    """Double-precision storage which keeps SQL NULL distinct from zero."""

    def convert_to_column(self, value, record, values=None, validate=True):
        if value is None or value is False:
            return None
        return float(value)

    def convert_to_cache(self, value, record, validate=True):
        if value is None or value is False:
            return None
        return float(value)

    def convert_to_record(self, value, record):
        return False if value is None else value


class WdAgentResultSet(models.Model):
    _name = "wd.agent.result.set"
    _description = "BeeSmart Agent Temporary Result Set"
    _log_access = False
    _order = "id"

    result_ref = fields.Char(required=True, index=True, copy=False)
    owner_id = fields.Integer(required=True, index=True, copy=False)
    run_key = fields.Char(required=True, index=True, copy=False)
    company_ids_json = fields.Json(required=True, default=list, copy=False)
    schema_json = fields.Json(required=True, default=list, copy=False)
    row_count = fields.Integer(required=True, default=0, copy=False)
    resource_refs_json = fields.Json(required=True, default=list, copy=False)
    created_at = fields.Datetime(required=True, index=True, copy=False)
    expires_at = fields.Datetime(required=True, index=True, copy=False)

    _sql_constraints = [
        ("result_ref_unique", "unique(result_ref)", "Result references must be unique."),
    ]

    @api.model
    def _create_internal(self, run_key=None, schema_json=None, result_ref=None):
        """Create a result header for the current user through the internal path."""
        if not run_key:
            run_key = uuid.uuid4().hex
        if not isinstance(run_key, str):
            raise ValidationError("A result run key must be text.")
        if result_ref is not None and not isinstance(result_ref, str):
            raise ValidationError("A result reference must be text.")

        created_at = fields.Datetime.now()
        if isinstance(schema_json, dict) and isinstance(schema_json.get("columns"), list):
            stored_schema = schema_json
        else:
            schema_columns = schema_json if schema_json is not None else []
            stored_schema = {"columns": schema_columns}
        values = {
            "result_ref": result_ref or uuid.uuid4().hex,
            "owner_id": self.env.uid,
            "run_key": run_key,
            "company_ids_json": self.env.companies.ids,
            # Odoo's Json converter maps every falsey value (including []) to SQL NULL.
            "schema_json": stored_schema,
            "row_count": 0,
            "resource_refs_json": {"resources": []},
            "created_at": created_at,
            "expires_at": created_at + timedelta(days=_RESULT_TTL_DAYS),
        }
        return self.sudo().create(values)

    @api.model
    def _get_header_internal(self, result_ref, run_key=None):
        """Resolve only the current user's unexpired result for this run."""
        if not isinstance(result_ref, str) or not result_ref:
            raise AgentInternalAccessError(
                "The result reference is unavailable.",
                model=self._name, field="result_ref", operation="read",
                check_layer="local_data_workspace_reference_validation",
                denial_reason="result_reference_is_empty_or_not_text",
                condition="result_ref must be a nonempty string",
            )
        domain = [
            ("result_ref", "=", result_ref),
            ("owner_id", "=", self.env.uid),
            ("expires_at", ">", fields.Datetime.now()),
        ]
        if run_key is not None:
            domain.append(("run_key", "=", run_key))
        header = self.sudo().search(domain, limit=1)
        if not header:
            raise AgentInternalAccessError(
                "The result reference is unavailable.",
                model=self._name, field="result_ref,owner_id,expires_at,run_key",
                operation="read", check_layer="local_data_workspace_owner_scope",
                denial_reason="no_header_matched_the_owner_run_and_expiry_domain",
                condition=(
                    "result_ref matches, owner_id equals the current Odoo user, "
                    "expires_at is in the future"
                    + (", and run_key equals the current task" if run_key is not None else "")
                ),
            )
        return header

    @api.model
    def _create_rows_internal(self, result_ref, rows, run_key=None):
        """Persist rows for one current-user result set without exposing row IDs."""
        if not isinstance(result_ref, str) or not isinstance(rows, list):
            raise ValidationError("A result reference and a row list are required.")
        header = self._get_header_internal(result_ref, run_key=run_key)

        row_model = self.env["wd.agent.result.row"].sudo()
        slot_fields = {
            f"{kind}_{position:02d}"
            for kind in ("char", "integer", "float", "date", "datetime", "boolean")
            for position in range(1, 33)
        }
        sequence = row_model.search_count([
            ("result_set_id", "=", header.id),
            ("owner_id", "=", header.owner_id),
        ])
        for offset in range(0, len(rows), _ROW_BATCH_SIZE):
            batch = rows[offset:offset + _ROW_BATCH_SIZE]
            values_list = []
            for index, row_values in enumerate(batch):
                if not isinstance(row_values, dict) or set(row_values) - slot_fields:
                    raise ValidationError("Result rows may only contain typed column slots.")
                values_list.append({
                    **row_values,
                    "result_set_id": header.id,
                    "owner_id": header.owner_id,
                    "sequence": sequence + offset + index,
                })
            if values_list:
                row_model.create(values_list)

        new_count = sequence + len(rows)
        header.write({"row_count": new_count})
        return {"result_ref": result_ref, "row_count": new_count}

    @api.model
    def _register_resources_internal(self, header_id, resources):
        """Register only generated Action/View IDs on a current-user header."""
        if not isinstance(resources, list):
            raise ValidationError("Generated resources must be a list.")
        header = self.sudo().browse(header_id).exists()
        if not header or (self.env.uid != 1 and header.owner_id != self.env.uid):
            raise AgentInternalAccessError(
                "The result reference is unavailable.",
                model=self._name, field="owner_id", operation="write",
                check_layer="local_data_workspace_resource_registration",
                denial_reason=("header_missing" if not header else "header_owner_differs_from_current_user"),
                condition="header must exist and be owned by the current user (UID 1 is the internal exception)",
            )

        stored_resources = header.resource_refs_json or {}
        current = list(stored_resources.get("resources", [])) if isinstance(stored_resources, dict) else list(stored_resources)
        seen = {(item.get("model"), item.get("id")) for item in current if isinstance(item, dict)}
        for item in resources:
            if not isinstance(item, dict):
                raise ValidationError("A generated resource reference is invalid.")
            model_name, record_id = item.get("model"), item.get("id")
            if model_name not in _RESOURCE_PREFIXES or type(record_id) is not int or record_id <= 0:
                raise ValidationError("Only generated Action and View IDs may be registered.")
            key = (model_name, record_id)
            if key not in seen:
                current.append({"model": model_name, "id": record_id})
                seen.add(key)
        header.write({"resource_refs_json": {"resources": current}})

    @api.model
    def _cron_cleanup(self):
        """Clean expired, registered resources, rows and headers in that order."""
        now = fields.Datetime.now()
        headers = self.sudo().search([("expires_at", "<=", now)], order="id")
        actions_model = self.env["ir.actions.act_window"].sudo()
        views_model = self.env["ir.ui.view"].sudo()
        row_model = self.env["wd.agent.result.row"].sudo()
        menus_model = self.env["ir.ui.menu"].sudo()
        cleaned_headers = 0
        cleaned_rows = 0
        cleaned_resources = 0

        for header in headers:
            stored_resources = header.resource_refs_json or {}
            refs = stored_resources.get("resources", []) if isinstance(stored_resources, dict) else stored_resources
            action_refs = [item for item in refs if isinstance(item, dict) and item.get("model") == "ir.actions.act_window"]
            view_refs = [item for item in refs if isinstance(item, dict) and item.get("model") == "ir.ui.view"]
            blocked = False

            for item in action_refs:
                record = actions_model.browse(item.get("id", 0)).exists()
                if not record:
                    continue
                if not self._is_owned_generated_resource(record, item, header.owner_id):
                    blocked = True
                    continue
                menu_ref = f"ir.actions.act_window,{record.id}"
                if menus_model.search_count([("action", "=", menu_ref)]):
                    blocked = True
                    continue
                record.unlink()
                cleaned_resources += 1

            for item in view_refs:
                record = views_model.browse(item.get("id", 0)).exists()
                if not record:
                    continue
                if not self._is_owned_generated_resource(record, item, header.owner_id):
                    blocked = True
                    continue
                if record.inherit_children_ids:
                    blocked = True
                    continue
                action_refs_count = actions_model.search_count([("view_id", "=", record.id)])
                action_view_refs_count = self.env["ir.actions.act_window.view"].sudo().search_count([
                    ("view_id", "=", record.id),
                ])
                if action_refs_count or action_view_refs_count:
                    blocked = True
                    continue
                record.unlink()
                cleaned_resources += 1

            if blocked:
                continue

            expired_rows = row_model.search([
                ("result_set_id", "=", header.id),
                ("owner_id", "=", header.owner_id),
            ])
            cleaned_rows += len(expired_rows)
            expired_rows.unlink()
            owner_id = header.owner_id
            header.unlink()
            cleaned_headers += 1
            self._cleanup_owner_group(owner_id)

        return {
            "headers": cleaned_headers,
            "rows": cleaned_rows,
            "resources": cleaned_resources,
        }

    @api.model
    def _is_owned_generated_resource(self, record, item, owner_id):
        prefix = _RESOURCE_PREFIXES.get(item.get("model"))
        expected_name = f"{prefix} {owner_id} "
        if not prefix or not isinstance(record.name, str) or not record.name.startswith(expected_name):
            return False
        group = self.env["res.groups"].sudo().search([
            ("name", "=", f"BeeSmart Agent View User {owner_id}"),
            ("category_id", "=", False),
        ], limit=1)
        return bool(group and group.users.ids == [owner_id] and group in record.groups_id)

    @api.model
    def _cleanup_owner_group(self, owner_id):
        group = self.env["res.groups"].sudo().search([
            ("name", "=", f"BeeSmart Agent View User {owner_id}"),
            ("category_id", "=", False),
        ], limit=1)
        if not group or group.users.ids != [owner_id]:
            return
        action_used = self.env["ir.actions.act_window"].sudo().search_count([("groups_id", "in", [group.id])])
        view_used = self.env["ir.ui.view"].sudo().search_count([("groups_id", "in", [group.id])])
        if not action_used and not view_used:
            group.unlink()


class WdAgentResultRow(models.Model):
    _name = "wd.agent.result.row"
    _description = "BeeSmart Agent Temporary Result Row"
    _log_access = False
    _order = "sequence, id"

    result_set_id = fields.Integer(required=True, index=True, copy=False)
    owner_id = fields.Integer(required=True, index=True, copy=False)
    sequence = fields.Integer(required=True, index=True, copy=False)

    for _position in range(1, 33):
        locals()[f"char_{_position:02d}"] = fields.Char(copy=False)
        locals()[f"integer_{_position:02d}"] = NullableInteger(copy=False)
        locals()[f"float_{_position:02d}"] = NullableFloat(copy=False)
        locals()[f"date_{_position:02d}"] = fields.Date(copy=False)
        locals()[f"datetime_{_position:02d}"] = fields.Datetime(copy=False)
        locals()[f"boolean_{_position:02d}"] = fields.Boolean(copy=False)
    del _position
