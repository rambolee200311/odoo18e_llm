import uuid

from odoo import api, models
from odoo.exceptions import AccessError, ValidationError
from .view_generator_utils import (
    SafeToolExecutionError,
    build_list_arch,
    build_result_list_arch,
    build_result_search_arch,
    normalize_order,
)


_VIEW_PREFIX = "[BeeSmart Agent View]"
_ACTION_PREFIX = "[BeeSmart Agent Action]"
_GROUP_PREFIX = "BeeSmart Agent View User"
_RESOURCE_TTL_DAYS = 30
_DEFAULT_LIMIT = 80


class WdAgentViewGenerator(models.AbstractModel):
    _name = "wd.agent.view.generator"
    _description = "BeeSmart Agent Native View Generator"

    @api.model
    def create_view(self, name, view_type, model, domain, fields, order, run_key=None):
        """Create an owner-scoped native view and return its Odoo URL."""
        if view_type != "list":
            raise ValidationError("Only the native List View is currently supported.")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("A view name is required.")
        if not isinstance(domain, list):
            raise ValidationError("Domain must be a list.")
        if not isinstance(fields, list) or not fields or any(not isinstance(item, str) for item in fields):
            raise ValidationError("At least one readable field is required.")

        business_model = self._readable_model(model)
        selected_fields = list(dict.fromkeys(item.strip() for item in fields if item.strip()))
        relation_fields = [item for item in selected_fields if "." in item]
        if relation_fields:
            raise SafeToolExecutionError(
                "unsupported_relation_path",
                "Direct-model List Views cannot display related field paths. For readable scalar paths through Many2one fields, use search_records with result_mode='local' and columns.source, then create_dataset_view with the returned dataset result_ref. One2many and Many2many fan-out is not supported by local projection.",
                {
                    "mode": "direct_model",
                    "fields": relation_fields,
                    "alternative": {
                        "tool": "search_records",
                        "result_mode": "local",
                        "column_source_paths": True,
                        "then_tool": "create_dataset_view",
                        "reference_parameter": "result_ref",
                        "supported_relation_paths": ["many2one"],
                    },
                },
            )
        available_fields = business_model.fields_get(allfields=selected_fields, attributes=["string", "type"])
        missing_fields = [item for item in selected_fields if item not in available_fields]
        if missing_fields:
            raise SafeToolExecutionError(
                "field_unavailable",
                "One or more requested direct fields do not exist or are unavailable to the current user.",
                {"fields": missing_fields},
            )

        try:
            normalized_order = normalize_order(order)
        except ValueError as exc:
            raise SafeToolExecutionError(
                "invalid_order",
                "The requested List View order has invalid syntax.",
                {"order": order, "reason": str(exc)},
            ) from None

        try:
            order_query = business_model._where_calc(domain)
        except AccessError:
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "invalid_domain",
                "The requested List View domain is invalid for this model.",
                {"exception_type": type(exc).__name__},
            ) from None
        try:
            business_model._order_to_sql(normalized_order, order_query)
        except AccessError:
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "invalid_order",
                "The requested List View order is invalid for this model.",
                {"order": normalized_order, "exception_type": type(exc).__name__},
            ) from None

        # Search as the current user to retain ACL and record-rule checks; no
        # business record payload is read by this validation query.
        try:
            business_model.search(domain, limit=1, order=normalized_order)
        except AccessError:
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "view_query_validation_failed",
                "The List View domain and order could not be validated.",
                {"exception_type": type(exc).__name__},
            ) from None

        owner_id = self.env.uid
        title = name.strip()[:120]
        arch = build_list_arch(selected_fields, normalized_order)
        resources = self.env["ir.ui.view"].with_user(owner_id).sudo()
        actions = self.env["ir.actions.act_window"].with_user(owner_id).sudo()

        with self.env.cr.savepoint():
            owner_group = self._owner_group(owner_id)
            header = self.env["wd.agent.result.set"]._create_internal(
                run_key=run_key or uuid.uuid4().hex,
                schema_json=[],
            )
            view = resources.create({
                "name": f"{_VIEW_PREFIX} {owner_id} {title}",
                "model": business_model._name,
                "type": "list",
                "mode": "primary",
                "arch_db": arch,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            action = actions.create({
                "name": f"{_ACTION_PREFIX} {owner_id} {title}",
                "res_model": business_model._name,
                "view_mode": "list",
                "view_id": view.id,
                "domain": repr(domain),
                "context": repr({"allowed_company_ids": self.env.companies.ids}),
                "target": "current",
                "mobile_view_mode": "list",
                "limit": _DEFAULT_LIMIT,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            self.env["wd.agent.result.set"]._register_resources_internal(header.id, [
                {"model": "ir.actions.act_window", "id": action.id},
                {"model": "ir.ui.view", "id": view.id},
            ])

        return {
            "url": f"/odoo/action-{action.id}",
            "action_id": action.id,
            "view_id": view.id,
            "view_type": "list",
            "model": business_model._name,
            "fields": selected_fields,
            "order": normalized_order,
        }

    @api.model
    def create_result_view(self, name, view_type, result_ref, fields=None, order_by=None, run_key=None):
        """Create an owner-scoped native List/Search View for one local result."""
        if view_type != "list":
            raise ValidationError("Only the native List View is currently supported.")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("A view name is required.")
        if not isinstance(run_key, str) or not run_key:
            raise AccessError("The result reference is unavailable.")

        result_sets = self.env["wd.agent.result.set"]
        header = result_sets._get_header_internal(result_ref, run_key=run_key)
        stored_schema = header.schema_json or {}
        columns = stored_schema.get("columns", []) if isinstance(stored_schema, dict) else []
        if not isinstance(columns, list) or not columns:
            raise ValidationError("The result schema is unavailable.")
        by_key = {column.get("key"): column for column in columns if isinstance(column, dict)}
        if fields is None:
            selected_keys = [column["key"] for column in columns if column.get("visible", True)]
        elif isinstance(fields, list) and all(isinstance(item, str) for item in fields):
            selected_keys = list(dict.fromkeys(fields))
        else:
            raise ValidationError("Result view fields must be an array of logical column keys.")
        if not selected_keys:
            raise ValidationError("At least one visible result column is required.")
        if any(key not in by_key or not by_key[key].get("visible", True) for key in selected_keys):
            raise ValidationError("One or more requested result columns are unavailable for display.")

        requested_order = stored_schema.get("order_by", []) if order_by is None else order_by
        if not isinstance(requested_order, list):
            raise ValidationError("Result view order_by must be an array.")
        normalized_order = []
        seen_order = set()
        for item in requested_order:
            if not isinstance(item, dict) or set(item) != {"column", "direction"}:
                raise ValidationError("Each result view order needs a column and direction.")
            key, direction = item["column"], item["direction"]
            column = by_key.get(key)
            if not column or not column.get("sortable", True) or direction not in {"asc", "desc"}:
                raise ValidationError("One or more requested result order columns are unavailable.")
            if key in seen_order:
                raise ValidationError("Result view order columns must be unique.")
            seen_order.add(key)
            normalized_order.append({"column": key, "direction": direction})
        order_terms = [f"{by_key[item['column']]['slot']} {item['direction']}" for item in normalized_order]
        order_terms.extend(["sequence asc", "id asc"])
        native_order = ", ".join(order_terms)

        owner_id = self.env.uid
        title = name.strip()[:120]
        list_arch = build_result_list_arch(columns, native_order, displayed_keys=selected_keys)
        search_arch = build_result_search_arch(columns)
        resources = self.env["ir.ui.view"].with_user(owner_id).sudo()
        actions = self.env["ir.actions.act_window"].with_user(owner_id).sudo()
        row_model_name = "wd.agent.result.row"

        with self.env.cr.savepoint():
            owner_group = self._owner_group(owner_id)
            list_view = resources.create({
                "name": f"{_VIEW_PREFIX} {owner_id} {title}",
                "model": row_model_name,
                "type": "list",
                "mode": "primary",
                "arch_db": list_arch,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            search_view = resources.create({
                "name": f"{_VIEW_PREFIX} {owner_id} {title} Search",
                "model": row_model_name,
                "type": "search",
                "mode": "primary",
                "arch_db": search_arch,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            action = actions.create({
                "name": f"{_ACTION_PREFIX} {owner_id} {title}",
                "res_model": row_model_name,
                "view_mode": "list",
                "view_id": list_view.id,
                "search_view_id": search_view.id,
                "domain": repr([("result_set_id", "=", header.id)]),
                "context": repr({"allowed_company_ids": header.company_ids_json or []}),
                "target": "current",
                "mobile_view_mode": "list",
                "limit": _DEFAULT_LIMIT,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            result_sets._register_resources_internal(header.id, [
                {"model": "ir.actions.act_window", "id": action.id},
                {"model": "ir.ui.view", "id": list_view.id},
                {"model": "ir.ui.view", "id": search_view.id},
            ])

        return {
            "url": f"/odoo/action-{action.id}",
            "action_id": action.id,
            "view_id": list_view.id,
            "search_view_id": search_view.id,
            "view_type": "list",
            "model": row_model_name,
            "result_ref": result_ref,
            "row_count": header.row_count,
            "fields": selected_keys,
            "order_by": normalized_order,
        }

    @api.model
    def _readable_model(self, model_name):
        if not isinstance(model_name, str) or model_name not in self.env.registry.models:
            raise ValidationError("Model is not available.")
        record_model = self.env[model_name]
        if record_model._abstract or record_model._transient:
            raise ValidationError("The requested model cannot provide a persistent List View.")
        record_model.check_access("read")
        return record_model

    @api.model
    def _owner_group(self, owner_id):
        groups = self.env["res.groups"].with_user(owner_id).sudo()
        name = f"{_GROUP_PREFIX} {owner_id}"
        group = groups.search([("name", "=", name), ("category_id", "=", False)], limit=1)
        if group and any(user.id != owner_id for user in group.users):
            raise AccessError("The private Agent view group has unexpected members.")
        if not group:
            group = groups.create({"name": name, "users": [(6, 0, [owner_id])]})
        elif owner_id not in group.users.ids:
            group.write({"users": [(4, owner_id)]})
        return group

    @api.model
    def _cron_cleanup(self):
        """Compatibility entrypoint for the unified result resource cleanup."""
        return self.env["wd.agent.result.set"]._cron_cleanup()
