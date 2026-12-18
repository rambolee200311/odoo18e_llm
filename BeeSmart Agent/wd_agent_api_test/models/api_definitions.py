from odoo.addons.wd_agent.models.business_api_registry import register_business_api


register_business_api(
    api_code="partner.lookup_address",
    name="Partner Address Lookup (Test Only)",
    description="Read the first visible contact matching a name and return its address fields.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="res.partner",
    method="_agent_api_lookup_address",
    parameters={
        "type": "object",
        "properties": {"name": {"type": "string", "description": "Contact name to search with ilike."}},
        "required": ["name"],
        "additionalProperties": False,
    },
    effects=("read",),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
)


def _test_orm_service(env, arguments):
    state = env["wd.agent.api.test.state"].create({"value": arguments["value"]})
    if arguments["fail"]:
        raise ValueError("requested fixture failure")
    return {"id": state.id}


def _test_current_user_acl(env, _arguments):
    # The fixture model ACL is system-only; this must reach the native ORM as
    # an explicitly authorized Agent API caller and be denied by Odoo itself.
    return env["wd.agent.api.test.state"].search_read([], ["value"])


register_business_api(
    api_code="test.fixture.orm_service",
    name="ORM Service Test Fixture",
    description="Test-only ORM Service fixture; it does not access business data.",
    api_type="orm_service",
    provider_module="wd_agent_api_test",
    parameters={
        "type": "object",
        "properties": {"value": {"type": "string"}, "fail": {"type": "boolean"}},
        "required": ["value", "fail"],
        "additionalProperties": False,
    },
    effects=("create_test_fixture",),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
    handler=_test_orm_service,
)


register_business_api(
    api_code="test.fixture.user_acl",
    name="Current User ORM ACL Test Fixture",
    description="Calls the current user's ORM on a system-only test model.",
    api_type="orm_service",
    provider_module="wd_agent_api_test",
    parameters={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    effects=("read_test_fixture",),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
    handler=_test_current_user_acl,
)


register_business_api(
    api_code="test.fixture.model_method",
    name="Model Method Test Fixture",
    description="Test-only Model Method that writes only an isolated fixture row for savepoint verification.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="wd.agent.api.test.state",
    method="_agent_api_test_create_and_fail",
    parameters={
        "type": "object",
        "properties": {"value": {"type": "string"}, "fail": {"type": "boolean"}},
        "required": ["value", "fail"],
        "additionalProperties": False,
    },
    effects=("create_test_fixture",),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
)


def _test_http_stub(env, _arguments):
    # Fixed local fixture response. No network client or configurable target.
    return {"status": "stubbed", "target": "fixed-local-test"}


def _fixed_test_scope(_env, _arguments):
    return True


register_business_api(
    api_code="test.fixture.http_stub",
    name="HTTP Stub Test Fixture",
    description="Isolated fixed-response HTTP adapter fixture; performs no network request.",
    api_type="http_stub",
    provider_module="wd_agent_api_test",
    parameters={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    effects=("fixed_local_stub",),
    transaction_boundary="odoo_savepoint_external_effect_not_rollbackable",
    security_contract_version="1",
    handler=_test_http_stub,
    external_scope_check=_fixed_test_scope,
)


def _test_controlled_sudo(env, arguments):
    """Test-only API: authorize a caller and own-record scope before sudo I/O."""
    from odoo.addons.wd_agent.models.business_api_access import BusinessAPIError

    if not env.user.has_group("base.group_user"):
        raise BusinessAPIError("business_api_caller_denied", "The caller is not allowed to use this API.")
    state = env["wd.agent.api.test.state"].sudo().browse(arguments["record_id"]).exists()
    if not state or state.owner_id.id != env.user.id:
        raise BusinessAPIError("business_api_scope_denied", "The requested test record is outside this caller's scope.")
    if arguments["operation"] == "read":
        return {"value": state.value}
    if arguments["operation"] == "write":
        if not isinstance(arguments.get("value"), str):
            raise BusinessAPIError("business_api_invalid_operation", "A string value is required for this operation.")
        state.write({"value": arguments["value"]})
        return {"id": state.id, "written": True}
    raise BusinessAPIError("business_api_invalid_operation", "The requested operation is not allowed.")


register_business_api(
    api_code="test.fixture.controlled_sudo",
    name="Controlled Sudo Scope Test Fixture",
    description="Test-only API that uses sudo after explicit caller and record-owner authorization.",
    api_type="orm_service",
    provider_module="wd_agent_api_test",
    parameters={
        "type": "object",
        "properties": {
            "record_id": {"type": "integer"},
            "operation": {"type": "string", "enum": ["read", "write"]},
            "value": {"type": "string"},
        },
        "required": ["record_id", "operation"],
        "additionalProperties": False,
    },
    effects=("read_owned_test_fixture", "write_owned_test_fixture"),
    transaction_boundary="odoo_savepoint",
    security_contract_version="1",
    handler=_test_controlled_sudo,
)
