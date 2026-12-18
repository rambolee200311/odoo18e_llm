"""Small in-process registry for APIs provided by trusted installed addons.

Database records can enable a registered API, but cannot define its executor,
schema, caller policy, method, URL, or credentials.
"""

import copy
import math
import re

from odoo.exceptions import ValidationError


_API_CODE_RE = re.compile(r"[a-z][a-z0-9]*(?:\.[a-z][a-z0-9_]*)+\Z")
_MODULE_RE = re.compile(r"[a-z][a-z0-9_]*\Z")
_CONTRACT_VERSION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_SCALAR_TYPES = {"string", "integer", "number", "boolean"}
_REGISTRY = {}


def function_name_for_api(api_code):
    return "business_api__" + api_code.replace(".", "_")


def _validate_parameter_schema(parameters):
    """Accept only the fully validated object/scalar subset used by Dispatcher."""
    if not isinstance(parameters, dict):
        raise ValidationError("Business API parameters must use an object schema.")
    if set(parameters) - {"type", "properties", "required", "additionalProperties", "description"}:
        raise ValidationError("Business API parameter schema contains an unsupported keyword.")
    if parameters.get("type") != "object" or not isinstance(parameters.get("properties"), dict):
        raise ValidationError("Business API parameters must declare an object schema and properties.")
    if parameters.get("additionalProperties") is not False:
        raise ValidationError("Business API parameters must explicitly reject undeclared properties.")
    if "description" in parameters and not isinstance(parameters["description"], str):
        raise ValidationError("Business API parameter schema description must be text.")
    required = parameters.get("required", [])
    if (not isinstance(required, list)
            or any(not isinstance(key, str) for key in required)
            or len(set(required)) != len(required)
            or any(key not in parameters["properties"] for key in required)):
        raise ValidationError("Business API required parameters must be unique declared properties.")
    for name, definition in parameters["properties"].items():
        if not isinstance(name, str) or not name or not isinstance(definition, dict):
            raise ValidationError("Business API parameter definitions must be named objects.")
        if set(definition) - {"type", "description", "enum"}:
            raise ValidationError("Business API property schema contains an unsupported keyword.")
        value_type = definition.get("type")
        if value_type not in _SCALAR_TYPES:
            raise ValidationError("Business API properties must use supported scalar types.")
        if "description" in definition and not isinstance(definition["description"], str):
            raise ValidationError("Business API property descriptions must be text.")
        if "enum" in definition:
            values = definition["enum"]
            if not isinstance(values, list) or not values:
                raise ValidationError("Business API scalar enum must be a non-empty list.")
            for value in values:
                if value_type == "boolean":
                    valid = type(value) is bool
                elif value_type == "integer":
                    valid = type(value) is int
                elif value_type == "number":
                    valid = type(value) in (int, float) and math.isfinite(value)
                else:
                    valid = type(value) is str
                if not valid:
                    raise ValidationError("Business API enum values must match the property scalar type.")


def register_business_api(*, api_code, name, description, api_type, provider_module,
                          parameters, effects, transaction_boundary, security_contract_version,
                          model=None, method=None, handler=None, external_scope_check=None):
    """Register one static server-side API definition from addon source."""
    if not isinstance(api_code, str) or not _API_CODE_RE.fullmatch(api_code):
        raise ValidationError("Business API Code has an invalid format.")
    if not isinstance(provider_module, str) or not _MODULE_RE.fullmatch(provider_module):
        raise ValidationError("Business API provider module is invalid.")
    if api_type not in {"model_method", "orm_service", "http_stub"}:
        raise ValidationError("Business API type is unsupported.")
    if not isinstance(effects, (list, tuple)) or not all(isinstance(item, str) and item for item in effects):
        raise ValidationError("Business API effects must be declared as a list of strings.")
    if transaction_boundary not in {"odoo_savepoint", "odoo_savepoint_external_effect_not_rollbackable"}:
        raise ValidationError("Business API transaction boundary is invalid.")
    if not isinstance(name, str) or not name.strip() or not isinstance(description, str):
        raise ValidationError("Business API name and description are required.")
    if not isinstance(security_contract_version, str) or not _CONTRACT_VERSION_RE.fullmatch(security_contract_version):
        raise ValidationError("Business API security_contract_version must be explicitly declared.")
    _validate_parameter_schema(parameters)
    if api_type == "model_method":
        if (not isinstance(model, str) or not model
                or not isinstance(method, str) or not method.startswith("_agent_api_")
                or handler is not None):
            raise ValidationError("A Model Method API must bind a fixed private _agent_api_* adapter.")
    elif not callable(handler) or model or method:
        raise ValidationError("A Service or HTTP Stub API requires one fixed server-side handler.")
    if api_type == "http_stub" and not callable(external_scope_check):
        raise ValidationError("An HTTP Stub API requires a fixed external-scope check.")
    if api_type != "http_stub" and external_scope_check is not None:
        raise ValidationError("Only an HTTP Stub API may declare an external-scope check.")

    descriptor = {
        "api_code": api_code,
        "function_name": function_name_for_api(api_code),
        "name": name.strip(),
        "description": description,
        "api_type": api_type,
        "provider_module": provider_module,
        "parameters": copy.deepcopy(parameters),
        "effects": tuple(effects),
        "transaction_boundary": transaction_boundary,
        "security_contract_version": security_contract_version,
        "model": model,
        "method": method,
        "handler": handler,
        "external_scope_check": external_scope_check,
    }
    existing = _REGISTRY.get(api_code)
    if existing:
        stable_keys = ("function_name", "name", "description", "api_type", "provider_module",
                       "parameters", "effects", "transaction_boundary", "security_contract_version",
                       "model", "method")
        if any(existing.get(key) != descriptor.get(key) for key in stable_keys):
            raise ValidationError(f"Business API Code '{api_code}' is already registered differently.")
        return copy.copy(existing)
    if any(item["function_name"] == descriptor["function_name"] for item in _REGISTRY.values()):
        raise ValidationError("Business API Function name is already registered.")
    _REGISTRY[api_code] = descriptor
    return copy.copy(descriptor)


def registered_business_apis():
    return [copy.deepcopy(descriptor) for descriptor in _REGISTRY.values()]


def registered_api(api_code):
    descriptor = _REGISTRY.get(api_code)
    return copy.deepcopy(descriptor) if descriptor else None


def registered_api_for_function(function_name):
    for descriptor in _REGISTRY.values():
        if descriptor["function_name"] == function_name:
            return copy.deepcopy(descriptor)
    return None
