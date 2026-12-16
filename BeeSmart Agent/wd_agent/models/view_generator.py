import logging
import re
import uuid
from urllib.parse import urlparse

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError
from odoo.tools.safe_eval import safe_eval
from .view_generator_utils import (
    AgentInternalAccessError,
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
_logger = logging.getLogger(__name__)
_ACTION_CONTEXT_HEADER_KEY = "wd_agent_header_id"
_ACTION_CONTEXT_ACTION_KEY = "wd_agent_action_id"
_ACTION_REFERER_PATTERN = re.compile(r"/odoo/action-(\d+)(?:/)?$")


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
        try:
            available_fields = business_model.fields_get(allfields=selected_fields, attributes=["string", "type"])
        except AccessError as exc:
            exc.permission_context = {
                "check_layer": "odoo_fields_get_visibility",
                "model": model, "field": selected_fields,
                "operation": "read", "denial_reason": type(exc).__name__,
                "condition": "fields_get(allfields=selected_fields) raised AccessError for the current user",
            }
            raise
        missing_fields = [item for item in selected_fields if item not in available_fields]
        if missing_fields:
            raise SafeToolExecutionError(
                "field_unavailable",
                "One or more requested direct fields do not exist or are unavailable to the current user.",
                {"fields": missing_fields},
                permission_context={
                    "check_layer": "odoo_fields_get_visibility",
                    "model": model,
                    "field": missing_fields,
                    "operation": "read",
                    "denial_reason": "requested_fields_missing_from_fields_get_result",
                    "condition": "fields_get(allfields=selected_fields) did not return every requested field",
                },
            )
        access = self.env["wd.agent.access"]
        access._check_domain_paths(model, domain)
        for field_name in selected_fields:
            field = business_model._fields[field_name]
            if field.relational and field.comodel_name:
                access._check_model_operation(field.comodel_name, "read", field_name=field_name)

        try:
            normalized_order = normalize_order(order)
        except ValueError as exc:
            raise SafeToolExecutionError(
                "invalid_order",
                "The requested List View order has invalid syntax.",
                {"order": order, "reason": str(exc)},
            ) from exc
        access._check_model_paths(
            model,
            [term.strip().split()[0] for term in normalized_order.split(",") if term.strip()],
        )

        try:
            order_query = business_model._where_calc(domain)
        except AccessError as exc:
            exc.permission_context = {
                "check_layer": "odoo_list_view_domain_check",
                "model": model, "field": None, "operation": "read",
                "denial_reason": type(exc).__name__,
                "condition": "the current user's Odoo domain compilation raised AccessError",
            }
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "invalid_domain",
                "The requested List View domain is invalid for this model.",
                {"exception_type": type(exc).__name__},
            ) from exc
        try:
            business_model._order_to_sql(normalized_order, order_query)
        except AccessError as exc:
            exc.permission_context = {
                "check_layer": "odoo_list_view_order_check",
                "model": model,
                "field": [term.strip().split()[0] for term in normalized_order.split(",") if term.strip()],
                "operation": "read",
                "denial_reason": type(exc).__name__,
                "condition": "the current user's Odoo order validation raised AccessError",
            }
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "invalid_order",
                "The requested List View order is invalid for this model.",
                {"order": normalized_order, "exception_type": type(exc).__name__},
            ) from exc

        # Search as the current user to retain ACL and record-rule checks; no
        # business record payload is read by this validation query.
        try:
            business_model.search(domain, limit=1, order=normalized_order)
        except AccessError as exc:
            exc.permission_context = {
                "check_layer": "odoo_list_view_query_validation",
                "model": model,
                "field": selected_fields,
                "operation": "read",
                "denial_reason": type(exc).__name__,
                "condition": "the current user's search(domain, limit=1, order) used to validate the view raised AccessError",
            }
            raise
        except Exception as exc:
            raise SafeToolExecutionError(
                "view_query_validation_failed",
                "The List View domain and order could not be validated.",
                {"exception_type": type(exc).__name__},
            ) from exc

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
                "context": repr({
                    "allowed_company_ids": self.env.companies.ids,
                    _ACTION_CONTEXT_HEADER_KEY: header.id,
                }),
                "target": "current",
                "mobile_view_mode": "list",
                "limit": _DEFAULT_LIMIT,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            action.write({
                "context": repr({
                    "allowed_company_ids": self.env.companies.ids,
                    _ACTION_CONTEXT_HEADER_KEY: header.id,
                    _ACTION_CONTEXT_ACTION_KEY: action.id,
                })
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
                "context": repr({
                    "allowed_company_ids": header.company_ids_json or [],
                    _ACTION_CONTEXT_HEADER_KEY: header.id,
                }),
                "target": "current",
                "mobile_view_mode": "list",
                "limit": _DEFAULT_LIMIT,
                "groups_id": [(6, 0, [owner_group.id])],
            })
            action.write({
                "context": repr({
                    "allowed_company_ids": header.company_ids_json or [],
                    _ACTION_CONTEXT_HEADER_KEY: header.id,
                    _ACTION_CONTEXT_ACTION_KEY: action.id,
                })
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
        self.env["wd.agent.access"]._check_model_operation(model_name, "read")
        return record_model

    @api.model
    def _resolve_agent_action(self, model_name, client_context=None, referer_path=None):
        """Resolve an Agent action locator, then authorize from persisted resources.

        Client context and Referer only locate an action. The Header owner, TTL,
        resource registration, action model and user group are the authority.
        A request with no Agent locator is a normal Odoo RPC and remains governed
        by native Odoo permissions.
        """
        context = client_context if isinstance(client_context, dict) else {}

        def positive_id(value):
            if type(value) is int and value > 0:
                return value
            if isinstance(value, str) and value.isdecimal() and int(value) > 0:
                return int(value)
            return None

        action_hint = positive_id(context.get(_ACTION_CONTEXT_ACTION_KEY))
        header_hint = positive_id(context.get(_ACTION_CONTEXT_HEADER_KEY))
        referer_id = None
        if isinstance(referer_path, str):
            path = urlparse(referer_path).path
            match = _ACTION_REFERER_PATTERN.search(path)
            if match:
                referer_id = int(match.group(1))
        if (context.get(_ACTION_CONTEXT_ACTION_KEY) and not action_hint) or (
            context.get(_ACTION_CONTEXT_HEADER_KEY) and not header_hint
        ):
            raise AccessError("The Agent view resource is unavailable.")
        if action_hint and referer_id and action_hint != referer_id:
            raise AccessError("The Agent view resource is unavailable.")
        action_id = action_hint or referer_id
        if not action_id:
            if header_hint:
                raise AccessError("The Agent view resource is unavailable.")
            return None

        action = self.env["ir.actions.act_window"].sudo().browse(action_id).exists()
        is_agent_hint = bool(action_hint or header_hint)
        if not action:
            if action_hint or header_hint:
                raise AccessError("The Agent view resource is unavailable.")
            return None
        # The current Odoo page Referer accompanies unrelated background RPCs
        # too (for example user preferences or installed addon data stores).
        # Only interpret a Referer-only locator as an Agent action when the
        # requested model is the action's own model. Explicit Agent Context
        # still fails closed on a model mismatch below.
        if action.res_model != model_name and not is_agent_hint:
            return None

        try:
            action_context = safe_eval(action.context or "{}")
        except Exception:
            action_context = {}
        if not isinstance(action_context, dict):
            action_context = {}
        stored_header_id = positive_id(action_context.get(_ACTION_CONTEXT_HEADER_KEY))
        stored_action_id = positive_id(action_context.get(_ACTION_CONTEXT_ACTION_KEY))
        if stored_action_id and stored_action_id != action.id:
            raise AccessError("The Agent view resource is unavailable.")
        if action_hint and stored_action_id and action_hint != stored_action_id:
            raise AccessError("The Agent view resource is unavailable.")
        if header_hint and stored_header_id and header_hint != stored_header_id:
            raise AccessError("The Agent view resource is unavailable.")

        result_sets = self.env["wd.agent.result.set"].sudo()
        header = result_sets.browse(stored_header_id).exists() if stored_header_id else result_sets.browse([])
        # Existing Agent actions created before the context marker was added
        # are resolved from the already persisted resource_refs registry.
        if not header and not stored_header_id and action.name and action.name.startswith(
            f"{_ACTION_PREFIX} {self.env.uid} "
        ):
            resource_item = {"model": "ir.actions.act_window", "id": action.id}
            candidates = result_sets.search([], order="id desc")
            header = next((candidate for candidate in candidates if result_sets._is_owned_generated_resource(
                action, resource_item, self.env.uid, header=candidate,
            )), result_sets.browse([]))

        if not header:
            if is_agent_hint:
                raise AccessError("The Agent view resource is unavailable.")
            return None
        now = fields.Datetime.now()
        if (
            header.owner_id != self.env.uid
            or not header.expires_at
            or header.expires_at <= now
            or (header_hint and header_hint != header.id)
            or action.res_model != model_name
        ):
            raise AccessError("The Agent view resource is unavailable.")
        resources = header.resource_refs_json or {}
        refs = resources.get("resources", []) if isinstance(resources, dict) else []
        if not any(
            isinstance(ref, dict)
            and ref.get("model") == "ir.actions.act_window"
            and ref.get("id") == action.id
            for ref in refs
        ):
            raise AccessError("The Agent view resource is unavailable.")
        if not action.groups_id or not (action.groups_id & self.env.user.groups_id):
            raise AccessError("The Agent view resource is unavailable.")
        self._check_agent_action_access(action.id)
        return {
            "action_id": action.id,
            "header_id": header.id,
            "model": action.res_model,
            "is_dataset": action.res_model == "wd.agent.result.row",
        }

    @api.model
    def _check_agent_action_access(self, action_id):
        """Authorize a persisted Agent Action at the Odoo-native load boundary.

        Returns False for ordinary Odoo actions. Agent resource identity comes
        from the exact Header registration, never from group membership alone.
        """
        if type(action_id) is not int or action_id <= 0:
            return False
        action = self.env["ir.actions.act_window"].sudo().browse(action_id).exists()
        if not action:
            return False

        result_sets = self.env["wd.agent.result.set"].sudo()
        registered = []
        expired_match = False
        for header in result_sets.search([], order="id desc"):
            data = header.resource_refs_json or {}
            refs = data.get("resources", []) if isinstance(data, dict) else []
            if any(
                isinstance(ref, dict)
                and ref.get("model") == "ir.actions.act_window"
                and ref.get("id") == action.id
                for ref in refs
            ):
                if header.expires_at and header.expires_at <= fields.Datetime.now():
                    expired_match = True
                else:
                    registered.append(header)

        if len(registered) > 1:
            _logger.error("WD_AGENT_RESOURCE_CONFIGURATION_ERROR %s", {
                "check_layer": "agent_resource_registration",
                "model": "ir.actions.act_window",
                "resource_id": action.id,
                "denial_reason": "action_registered_by_multiple_headers",
                "user_id": self.env.uid,
            })
            raise AgentInternalAccessError(
                "The Agent view resource is unavailable.",
                model="wd.agent.result.set", field="resource_refs_json", operation="read",
                check_layer="agent_resource_registration",
                denial_reason="action_registered_by_multiple_headers",
                condition="an Agent Action must be registered by exactly one result Header",
            )
        if not registered:
            if expired_match:
                _logger.info("WD_AGENT_RESOURCE_EXPIRED %s", {
                    "model": "ir.actions.act_window", "resource_id": action.id,
                    "user_id": self.env.uid,
                })
                raise AgentInternalAccessError(
                    "The Agent view resource has expired.",
                    model="wd.agent.result.set", field="expires_at", operation="read",
                    check_layer="agent_resource_ttl", denial_reason="resource_expired",
                    condition="the registered result Header expiry is at or before the current time",
                )
            if action.name and action.name.startswith(_ACTION_PREFIX):
                _logger.error("WD_AGENT_RESOURCE_CONFIGURATION_ERROR %s", {
                    "check_layer": "agent_resource_registration",
                    "model": "ir.actions.act_window",
                    "resource_id": action.id,
                    "denial_reason": "agent_action_missing_header_registration",
                    "user_id": self.env.uid,
                })
                raise AgentInternalAccessError(
                    "The Agent view resource is unavailable.",
                    model="ir.actions.act_window", field="resource_refs_json", operation="read",
                    check_layer="agent_resource_registration",
                    denial_reason="agent_action_missing_header_registration",
                    condition="an Agent-prefixed Action must have an exact Header resource reference",
                )
            return False

        header = registered[0]
        if header.owner_id != self.env.uid:
            _logger.warning("WD_AGENT_RESOURCE_ACCESS_DENIED %s", {
                "check_layer": "agent_resource_owner",
                "model": "ir.actions.act_window",
                "resource_id": action.id,
                "owner_id": header.owner_id,
                "user_id": self.env.uid,
                "denial_reason": "resource_owner_mismatch",
            })
            raise AgentInternalAccessError(
                "The Agent view resource is unavailable.",
                model="wd.agent.result.set", field="owner_id", operation="read",
                check_layer="agent_resource_owner", denial_reason="resource_owner_mismatch",
                condition="the current Odoo user must match the registered Header owner_id",
            )
        if not header.run_key:
            _logger.error("WD_AGENT_RESOURCE_CONFIGURATION_ERROR %s", {
                "check_layer": "agent_resource_run", "model": "wd.agent.result.set",
                "resource_id": action.id, "denial_reason": "registered_run_key_missing",
                "user_id": self.env.uid,
            })
            raise AgentInternalAccessError(
                "The Agent view resource is unavailable.",
                model="wd.agent.result.set", field="run_key", operation="read",
                check_layer="agent_resource_run", denial_reason="registered_run_key_missing",
                condition="a registered temporary resource must belong to a nonempty Run key",
            )
        refs = (header.resource_refs_json or {}).get("resources", [])
        view_ids = {ref.get("id") for ref in refs if isinstance(ref, dict) and ref.get("model") == "ir.ui.view"}
        linked_view_ids = {view_id for view_id in (action.view_id.id, action.search_view_id.id) if view_id}
        if not linked_view_ids.issubset(view_ids):
            _logger.error("WD_AGENT_RESOURCE_CONFIGURATION_ERROR %s", {
                "check_layer": "agent_resource_registration", "model": "ir.ui.view",
                "resource_id": action.id, "denial_reason": "action_view_missing_header_registration",
                "user_id": self.env.uid,
            })
            raise AgentInternalAccessError(
                "The Agent view resource is unavailable.",
                model="ir.ui.view", field="resource_refs_json", operation="read",
                check_layer="agent_resource_registration",
                denial_reason="action_view_missing_header_registration",
                condition="every View bound to the Agent Action must be registered by the same Header",
            )
        if not action.groups_id or not (action.groups_id & self.env.user.groups_id):
            _logger.warning("WD_AGENT_RESOURCE_ACCESS_DENIED %s", {
                "check_layer": "agent_action_group_visibility", "model": "ir.actions.act_window",
                "resource_id": action.id, "user_id": self.env.uid,
                "denial_reason": "native_action_group_not_effective",
            })
            raise AgentInternalAccessError(
                "The Agent view resource is unavailable.",
                model="ir.actions.act_window", field="groups_id", operation="read",
                check_layer="agent_action_group_visibility",
                denial_reason="native_action_group_not_effective",
                condition="the current user's effective Odoo groups must satisfy the Action groups_id restriction",
            )
        return True

    @api.model
    def _check_agent_rpc_result(self, model_name, method, args, kwargs, result):
        """Apply Agent and Odoo access checks to related values before RPC output."""
        if model_name == "wd.agent.result.row":
            return True
        access = self.env["wd.agent.access"]
        access._check_model_operation(model_name, "read")
        options = kwargs if isinstance(kwargs, dict) else {}
        positional = args if isinstance(args, (list, tuple)) else []
        if method in {"web_read", "web_search_read"}:
            specification = options.get("specification")
            if not isinstance(specification, dict):
                specification = next((item for item in reversed(positional) if isinstance(item, dict)), {})
            rows = result.get("records", []) if method == "web_search_read" and isinstance(result, dict) else result
            access._check_web_read_relations(model_name, specification, rows)
        elif method == "web_read_group":
            groupby = options.get("groupby")
            if not isinstance(groupby, (list, tuple)):
                groupby = positional[2] if len(positional) > 2 else []
            rows = result.get("groups", []) if isinstance(result, dict) else []
            access._check_relation_values(model_name, groupby, rows)
        return True

    @api.model
    def _check_agent_rpc_request(self, model_name, method, args, kwargs):
        """Authorize root and explicitly requested relation models before RPC reads."""
        if model_name == "wd.agent.result.row":
            return True
        access = self.env["wd.agent.access"]
        access._check_model_operation(model_name, "read")
        options = kwargs if isinstance(kwargs, dict) else {}
        positional = args if isinstance(args, (list, tuple)) else []
        if method in {"web_read", "web_search_read"}:
            specification = options.get("specification")
            if not isinstance(specification, dict):
                if method == "web_search_read" and len(positional) > 1:
                    specification = positional[1]
                elif method == "web_read" and len(positional) > 1:
                    specification = positional[1]
            if not isinstance(specification, dict):
                specification = {}
            access._check_web_read_spec_models(model_name, specification)
            if method == "web_search_read":
                access._check_domain_paths(model_name, options.get("domain", positional[0] if positional else []))
            order = options.get("order")
            if order is None and method == "web_search_read" and len(positional) > 4:
                order = positional[4]
            if isinstance(order, str):
                access._check_model_paths(
                    model_name,
                    [term.strip().split()[0] for term in order.split(",") if term.strip()],
                )
        elif method == "web_read_group":
            domain = options.get("domain", positional[0] if positional else [])
            groupby = options.get("groupby")
            if groupby is None and len(positional) > 2:
                groupby = positional[2]
            access._check_domain_paths(model_name, domain)
            access._check_model_paths(model_name, groupby or [])
        return True

    @api.model
    def _owner_group(self, owner_id):
        groups = self.env["res.groups"].with_user(owner_id).sudo()
        name = f"{_GROUP_PREFIX} {owner_id}"
        group = groups.search([("name", "=", name), ("category_id", "=", False)], limit=1)
        if not group:
            group = groups.create({"name": name, "users": [(6, 0, [owner_id])]})
        elif owner_id not in group.users.ids:
            raise AgentInternalAccessError(
                "The private Agent Action group is not available to its owner.",
                model="res.groups", field="users", operation="read",
                check_layer="agent_action_group_visibility",
                denial_reason="owner_missing_from_agent_action_group",
                condition="the owner must already be a member of the owner-specific UI group; existing membership is not rewritten",
            )
        return group

    @api.model
    def _cron_cleanup(self):
        """Compatibility entrypoint for the unified result resource cleanup."""
        return self.env["wd.agent.result.set"]._cron_cleanup()
