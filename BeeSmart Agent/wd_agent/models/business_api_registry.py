"""Small in-process registry for APIs provided by trusted installed addons.

Database records can enable a registered API, but cannot define its executor,
schema, permissions, method, URL, or credentials.
"""

import copy
import re

from odoo.exceptions import ValidationError


_API_CODE_RE = re.compile(r"[a-z][a-z0-9]*(?:\.[a-z][a-z0-9_]*)+\Z")
_MODULE_RE = re.compile(r"[a-z][a-z0-9_]*\Z")
_REGISTRY = {}


def function_name_for_api(api_code):
    return "business_api__" + api_code.replace(".", "_")


def register_business_api(*, api_code, name, description, api_type, provider_module,
                          parameters, permission_bindings, effects, transaction_boundary,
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
    if not isinstance(parameters, dict) or parameters.get("type") != "object":
        raise ValidationError("Business API parameters must use an object schema.")
    if not isinstance(parameters.get("properties"), dict):
        raise ValidationError("Business API parameter properties must be declared.")
    if parameters.get("additionalProperties", False) is not False:
        raise ValidationError("Business API parameters must reject undeclared properties.")
    required = parameters.get("required", [])
    if not isinstance(required, list) or any(key not in parameters["properties"] for key in required):
        raise ValidationError("Business API required parameters must be declared properties.")
    if not isinstance(permission_bindings, (list, tuple)):
        raise ValidationError("Business API Object permission bindings must be a list.")
    normalized_bindings = []
    for binding in permission_bindings:
        if (not isinstance(binding, (list, tuple)) or len(binding) != 2
                or not all(isinstance(value, str) and value for value in binding)):
            raise ValidationError("Each Business API Object binding must contain a model and operation.")
        if binding[1] not in {"read", "create", "write", "unlink"}:
            raise ValidationError("A Business API Object binding operation is invalid.")
        normalized_bindings.append(tuple(binding))
    if api_type == "model_method":
        if (not isinstance(model, str) or not model or not isinstance(method, str)
                or not method or method.startswith("_") or handler is not None):
            raise ValidationError("A Model Method API requires a fixed model and public method.")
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
        "permission_bindings": tuple(normalized_bindings),
        "effects": tuple(effects),
        "transaction_boundary": transaction_boundary,
        "model": model,
        "method": method,
        "handler": handler,
        "external_scope_check": external_scope_check,
    }
    existing = _REGISTRY.get(api_code)
    if existing:
        stable_keys = ("function_name", "name", "description", "api_type", "provider_module",
                       "parameters", "permission_bindings", "effects", "transaction_boundary", "model", "method")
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
