import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

from .business_api_registry import (
    registered_api_for_function,
    registered_business_apis,
)
from .agent_access import AgentCapabilityAccessError
from .view_generator_utils import SafeToolExecutionError

_API_TYPE_LABELS = [
    ("model_method", "Model Method"),
    ("orm_service", "ORM Service"),
    ("http_stub", "HTTP API (Stub)"),
]


class BusinessAPIError(AccessError):
    def __init__(self, error_type, message, details=None, permission_context=None):
        super().__init__(message)
        self.error_type = error_type
        self.details = details or {}
        self.permission_context = permission_context or None


class WdAgentAPIAccess(models.Model):
    _name = "wd.agent.api.access"
    _description = "BeeSmart Agent Business API Access Rights"
    _order = "api_code, id"

    api_code = fields.Selection(
        selection="_selection_registered_api_codes",
        required=True,
        index=True,
        copy=False,
        string="API Code",
    )
    enabled = fields.Boolean(default=False, index=True)
    authorized_group_ids = fields.Many2many(
        "res.groups", "wd_agent_api_access_group_rel", "access_id", "group_id",
        string="Authorized Odoo Groups",
        help="An Agent API caller must belong to at least one explicitly authorized group.",
    )
    security_contract_version = fields.Char(compute="_compute_registration_info", readonly=True)
    approved_security_contract_version = fields.Char(readonly=True, copy=False, groups="base.group_system")
    api_name = fields.Char(compute="_compute_registration_info", string="API Name", readonly=True)
    description = fields.Text(compute="_compute_registration_info", readonly=True)
    api_type = fields.Selection(
        selection=_API_TYPE_LABELS,
        compute="_compute_registration_info",
        string="API Type",
        readonly=True,
    )
    model_name = fields.Char(compute="_compute_registration_info", string="Model", readonly=True)
    method_name = fields.Char(compute="_compute_registration_info", string="Method", readonly=True)
    _sql_constraints = [
        ("api_code_unique", "unique(api_code)", "A Business API Access record already exists for this API Code."),
    ]

    @api.model
    def _installed_provider_names(self):
        states = ("installed", "to install", "to upgrade")
        providers = {item["provider_module"] for item in registered_business_apis()}
        if not providers:
            return set()
        modules = self.env["ir.module.module"].sudo().search([
            ("name", "in", sorted(providers)),
            ("state", "in", states),
        ])
        return set(modules.mapped("name"))

    @api.model
    def _available_registrations(self):
        installed = self._installed_provider_names()
        return {
            item["api_code"]: item
            for item in registered_business_apis()
            if item["provider_module"] in installed
        }

    @api.model
    def _selection_registered_api_codes(self):
        return [(code, code) for code in sorted(self._available_registrations())]

    @api.depends("api_code")
    def _compute_registration_info(self):
        registrations = self._available_registrations()
        for record in self:
            descriptor = registrations.get(record.api_code) or {}
            record.api_name = descriptor.get("name", "")
            record.description = descriptor.get("description", "")
            record.api_type = descriptor.get("api_type") or False
            record.security_contract_version = descriptor.get("security_contract_version") or False
            is_model_method = descriptor.get("api_type") == "model_method"
            record.model_name = descriptor.get("model") if is_model_method else False
            record.method_name = descriptor.get("method") if is_model_method else False

    @api.model
    def _descriptor(self, api_code):
        descriptor = self._available_registrations().get(api_code)
        if not descriptor:
            raise BusinessAPIError(
                "business_api_not_registered",
                "This Business API is not registered by an installed trusted addon.",
                {"api_code": api_code if isinstance(api_code, str) else None},
            )
        return descriptor

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            api_code = vals.get("api_code")
            if not api_code:
                raise ValidationError("API Code is required.")
            self._descriptor(api_code)
            # Approval is a distinct, explicit administrator action.
            vals["approved_security_contract_version"] = False
            if not vals.get("enabled"):
                vals["enabled"] = False
        return super().create(vals_list)

    def write(self, vals):
        if "approved_security_contract_version" in vals and not self.env.su:
            raise AccessError("Business API security contract approval is managed by the approval action.")
        if "api_code" in vals:
            self._descriptor(vals["api_code"])
        return super().write(vals)

    def action_approve_security_contract(self):
        self.ensure_one()
        if not self.env.user.has_group("base.group_system"):
            raise AccessError("Only a system administrator can approve a Business API security contract.")
        descriptor = self._descriptor(self.api_code)
        if not self.enabled or not self.authorized_group_ids:
            raise BusinessAPIError(
                "business_api_approval_requires_authorization",
                "Enable this API and choose at least one authorized group before approving its security contract.",
                {"api_code": self.api_code},
            )
        self.sudo().write({"approved_security_contract_version": descriptor["security_contract_version"]})
        return True

    @api.model
    def _enabled_descriptors(self):
        registrations = self._available_registrations()
        if not self.env["wd.agent.access"]._has_agent_capability("agent.use"):
            return []
        rows = self.sudo().search([
            ("api_code", "in", sorted(registrations)), ("enabled", "=", True),
        ]) if registrations else self.browse()
        rows_by_code = {row.api_code: row for row in rows}
        descriptors = []
        for code in sorted(registrations):
            row = rows_by_code.get(code)
            if row and self._api_row_authorizes_user(row, registrations[code], self.env.user):
                descriptors.append(registrations[code])
        return descriptors

    @api.model
    def _enabled_descriptors_fresh(self):
        return self.env["wd.agent.access"]._run_fresh_authorization_check(
            self._name, "_enabled_descriptors",
        )

    @api.model
    def _api_row_authorizes_user(self, row, descriptor, user):
        """Evaluate current API state and Odoo group membership for exposure/dispatch."""
        row.invalidate_recordset([
            "enabled", "authorized_group_ids", "approved_security_contract_version",
        ])
        user_record = self.env["res.users"].browse(user.id).exists()
        if not user_record:
            return False
        user_record.invalidate_recordset(["groups_id"])
        user_admin_view = user_record.sudo()
        if not row.enabled:
            return False
        if row.approved_security_contract_version != descriptor.get("security_contract_version"):
            return False
        if not row.authorized_group_ids:
            return False
        # Odoo stores implied memberships on users. Include the transitive
        # relation explicitly so multi-group authorization is an effective
        # permission union even for legacy or partially normalized users.
        groups = user_admin_view.groups_id
        effective_group_ids = set(groups.ids) | set(groups.mapped("trans_implied_ids").ids)
        if not effective_group_ids.intersection(row.authorized_group_ids.ids):
            return False
        try:
            self.env["wd.agent.access"]._check_agent_capability("agent.use", user=user_record)
        except AgentCapabilityAccessError:
            return False
        return True

    @api.model
    def _require_api_caller_authorization(self, api_code, row, descriptor, user=None):
        user = user or self.env.user
        if not row.enabled:
            raise BusinessAPIError(
                "business_api_disabled",
                "This Business API is disabled or has no enabled access record.",
                {"api_code": api_code},
                {
                    "check_layer": "business_api_enabled_registry", "model": self._name,
                    "field": "enabled", "operation": "invoke",
                    "denial_reason": "api_not_enabled",
                    "condition": "wd.agent.api.access must contain this api_code with enabled=true",
                },
            )
        if row.approved_security_contract_version != descriptor.get("security_contract_version"):
            raise BusinessAPIError(
                "business_api_security_contract_unapproved",
                "This Business API security contract changed and requires administrator review.",
                {"api_code": api_code},
                {
                    "check_layer": "business_api_contract_approval", "model": self._name,
                    "field": "approved_security_contract_version", "operation": "invoke",
                    "denial_reason": "approved_contract_version_mismatch",
                    "condition": "the saved administrator-approved contract version must equal the trusted registration version",
                },
            )
        if not row.authorized_group_ids:
            raise BusinessAPIError(
                "business_api_caller_denied",
                "This Business API has no authorized caller groups.",
                {"api_code": api_code},
                {
                    "check_layer": "business_api_caller_group", "model": self._name,
                    "field": "authorized_group_ids", "operation": "invoke",
                    "denial_reason": "empty_authorized_group_set",
                    "condition": "at least one Odoo group must be explicitly authorized for this API",
                },
            )
        if not self._api_row_authorizes_user(row, descriptor, user):
            capabilities = self.env["wd.agent.access"]._get_agent_capabilities(user=user)
            if "agent.use" not in capabilities:
                raise BusinessAPIError(
                    "agent_capability_denied", "The current user is not authorized to use Agent APIs.",
                    {"api_code": api_code},
                    {
                        "check_layer": "agent_capability", "model": None,
                        "field": "agent.use", "operation": "invoke",
                        "denial_reason": "agent_use_capability_missing",
                        "condition": "the user's effective Agent capability set must contain agent.use",
                    },
                )
            raise BusinessAPIError(
                "business_api_caller_denied",
                "The current user is not a member of an authorized Odoo group for this API.",
                {"api_code": api_code},
                {
                    "check_layer": "business_api_caller_group", "model": self._name,
                    "field": "authorized_group_ids", "operation": "invoke",
                    "denial_reason": "no_authorized_group_matches_effective_user_groups",
                    "condition": "the user's effective Odoo groups must intersect authorized_group_ids",
                },
            )
        return True

    @api.model
    def _deactivate_provider_apis(self, provider_module):
        """Clear persisted API authorization when a trusted provider is removed."""
        codes = [
            item["api_code"] for item in registered_business_apis()
            if item["provider_module"] == provider_module
        ]
        if not codes:
            return 0
        rows = self.sudo().search([("api_code", "in", codes)])
        if rows:
            rows.write({
                "enabled": False,
                "authorized_group_ids": [(5, 0, 0)],
                "approved_security_contract_version": False,
            })
        return len(rows)

    @api.model
    def _is_registered_function(self, function_name):
        descriptor = registered_api_for_function(function_name)
        return bool(descriptor and descriptor["api_code"] in self._available_registrations())

    @api.model
    def _check_api_access(self, api_code, arguments):
        """Recheck static registration, enablement, adapter and schema."""
        descriptor = self._descriptor(api_code)
        if descriptor["api_type"] == "model_method":
            if descriptor["model"] not in self.env.registry.models:
                raise BusinessAPIError("business_api_invalid_adapter", "The registered Model Method model is unavailable.")
            try:
                method = getattr(self.env[descriptor["model"]], descriptor["method"])
            except AttributeError:
                method = None
            if not callable(method):
                raise BusinessAPIError("business_api_invalid_adapter", "The registered Model Method is unavailable.")
        elif descriptor["api_type"] == "orm_service" and not callable(descriptor["handler"]):
            raise BusinessAPIError("business_api_invalid_adapter", "The registered ORM Service is unavailable.")
        elif descriptor["api_type"] == "http_stub" and (
                not callable(descriptor["handler"]) or not callable(descriptor["external_scope_check"])):
            raise BusinessAPIError("business_api_invalid_adapter", "The registered HTTP Stub is unavailable.")
        row = self.sudo().search([("api_code", "=", api_code)], limit=1)
        if not row:
            raise BusinessAPIError(
                "business_api_disabled",
                "This Business API is disabled or has no enabled access record.",
                {"api_code": api_code},
                {
                    "check_layer": "business_api_enabled_registry",
                    "model": descriptor.get("model"),
                    "field": None,
                    "operation": "invoke",
                    "denial_reason": "no_enabled_access_record_for_registered_api",
                    "condition": "wd.agent.api.access must contain this api_code with enabled=true",
                },
            )
        row.invalidate_recordset([
            "enabled", "authorized_group_ids", "approved_security_contract_version",
        ])
        user = self.env.user
        user.invalidate_recordset(["groups_id"])
        self._require_api_caller_authorization(api_code, row, descriptor, user=user)
        clean_arguments = self._validate_arguments(descriptor["parameters"], arguments)
        return descriptor, clean_arguments

    @api.model
    def _check_api_access_fresh(self, api_code, arguments, _force_fresh=False):
        return self.env["wd.agent.access"]._run_fresh_authorization_check(
            self._name, "_check_api_access", api_code, arguments,
            _force_fresh=_force_fresh,
        )

    @api.model
    def _validate_arguments(self, schema, arguments):
        if not isinstance(arguments, dict):
            raise SafeToolExecutionError(
                "invalid_parameter_type", "Function arguments must be a JSON object.",
                {"parameter": "arguments", "expected_type": "object", "actual_type": type(arguments).__name__},
            )
        properties = schema["properties"]
        required = set(schema.get("required", []))
        missing = sorted(required - arguments.keys())
        if missing:
            raise SafeToolExecutionError("missing_parameters", "Required Business API parameters are missing.", {"missing_parameters": missing})
        unexpected = sorted(arguments.keys() - properties.keys())
        if unexpected:
            raise SafeToolExecutionError("unexpected_parameters", "Business API parameters are not accepted.", {"unexpected_parameters": unexpected})
        import math

        types = {"string": str, "integer": int, "number": (int, float), "boolean": bool}
        for key, value in arguments.items():
            expected = properties[key].get("type")
            expected_type = types.get(expected)
            actual_type_valid = (
                type(value) is bool if expected == "boolean" else
                type(value) is int if expected == "integer" else
                type(value) in (int, float) if expected == "number" else
                type(value) is str if expected == "string" else False
            )
            if expected_type is None or not actual_type_valid or (
                    expected == "number" and (not math.isfinite(value))):
                raise SafeToolExecutionError(
                    "invalid_parameter_type",
                    f"Business API parameter '{key}' must be {expected or 'a supported type'}.",
                    {"parameter": key, "expected_type": expected, "actual_type": type(value).__name__},
                )
            enum = properties[key].get("enum")
            if enum is not None and value not in enum:
                raise SafeToolExecutionError("invalid_parameter_value", f"Business API parameter '{key}' is invalid.", {"parameter": key, "allowed_values": enum})
        return dict(arguments)

    @api.model
    def _dispatch_function(self, function_name, arguments):
        descriptor = registered_api_for_function(function_name)
        if not descriptor:
            raise BusinessAPIError("business_api_not_registered", "This Business API Function is not registered.")
        descriptor, clean_arguments = self._check_api_access_fresh(descriptor["api_code"], arguments)
        try:
            with self.env.cr.savepoint():
                api_type = descriptor["api_type"]
                if api_type == "model_method":
                    result = getattr(self.env[descriptor["model"]], descriptor["method"])(**clean_arguments)
                elif api_type in {"orm_service", "http_stub"}:
                    if api_type == "http_stub" and not descriptor["external_scope_check"](self.env, clean_arguments):
                        raise BusinessAPIError(
                            "business_api_external_scope_denied",
                            "The fixed external operation is not authorized.",
                            {"api_code": descriptor["api_code"]},
                            {
                                "check_layer": "business_api_external_scope_check",
                                "model": descriptor.get("model"),
                                "field": None,
                                "operation": "invoke",
                                "denial_reason": "registered_external_scope_check_returned_false",
                                "condition": "the trusted API's fixed external_scope_check returned false",
                            },
                        )
                    result = descriptor["handler"](self.env, clean_arguments)
                else:
                    raise BusinessAPIError("business_api_invalid_adapter", "The registered Business API adapter is invalid.")
                json.dumps(result, ensure_ascii=False)
                return result
        except (BusinessAPIError, SafeToolExecutionError):
            raise
        except AccessError as exc:
            raise BusinessAPIError(
                "business_api_record_access_denied",
                "The current Odoo user cannot access one or more target records through this API.",
                {"api_code": descriptor["api_code"]},
                {
                    "check_layer": "business_api_handler_odoo_access",
                    "model": descriptor.get("model"),
                    "field": None,
                    "operation": "invoke",
                    "denial_reason": "trusted_handler_raised_odoo_access_error",
                    "condition": "the registered API handler's current-user Odoo ORM operation raised AccessError",
                },
            ) from exc
        except Exception as exc:
            raise SafeToolExecutionError(
                "business_api_execution_failed",
                "The Business API execution failed; its Odoo savepoint was rolled back.",
                {"exception_type": type(exc).__name__},
            ) from exc

    @api.model
    def _function_trace_summary(self, arguments, result=None):
        """Keep contact values out of transaction-external diagnostic logs."""
        if isinstance(arguments, dict):
            argument_summary = {
                "parameter_names": sorted(arguments),
                "value_types": {key: type(value).__name__ for key, value in arguments.items()},
            }
        else:
            argument_summary = {"argument_type": type(arguments).__name__}
        summary = {"arguments": argument_summary}
        if result is not None:
            summary["result"] = {
                "result_type": type(result).__name__,
                "field_names": sorted(result) if isinstance(result, dict) else None,
            }
        return summary
