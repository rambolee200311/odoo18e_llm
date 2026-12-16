import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

from .business_api_registry import (
    registered_api_for_function,
    registered_business_apis,
)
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
            if not vals.get("enabled"):
                vals["enabled"] = False
        return super().create(vals_list)

    def write(self, vals):
        if "api_code" in vals:
            self._descriptor(vals["api_code"])
        return super().write(vals)

    @api.model
    def _enabled_descriptors(self):
        registrations = self._available_registrations()
        enabled_codes = set(self.sudo().search([("enabled", "=", True)]).mapped("api_code"))
        return [registrations[code] for code in sorted(enabled_codes) if code in registrations]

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
        row = self.sudo().search([("api_code", "=", api_code), ("enabled", "=", True)], limit=1)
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
        clean_arguments = self._validate_arguments(descriptor["parameters"], arguments)
        return descriptor, clean_arguments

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
        types = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list}
        for key, value in arguments.items():
            expected = properties[key].get("type")
            expected_type = types.get(expected)
            if expected_type is None or not isinstance(value, expected_type) or (expected == "integer" and isinstance(value, bool)):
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
        descriptor, clean_arguments = self._check_api_access(descriptor["api_code"], arguments)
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
