from odoo.addons.wd_agent.models.business_api_registry import register_business_api


register_business_api(
    api_code="partner.lookup_address",
    name="Partner Address Lookup (Test Only)",
    description="Read the first visible contact matching a name and return its address fields.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="res.partner",
    method="api_lookup_address",
    parameters={
        "type": "object",
        "properties": {"name": {"type": "string", "description": "Contact name to search with ilike."}},
        "required": ["name"],
        "additionalProperties": False,
    },
    permission_bindings=(("res.partner", "read"), ("res.country", "read")),
    effects=("read",),
    transaction_boundary="odoo_savepoint",
)


def _test_orm_service(env, arguments):
    state = env["wd.agent.api.test.state"].create({"value": arguments["value"]})
    if arguments["fail"]:
        raise ValueError("requested fixture failure")
    return {"id": state.id}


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
    permission_bindings=(("wd.agent.api.test.state", "create"),),
    effects=("create_test_fixture",),
    transaction_boundary="odoo_savepoint",
    handler=_test_orm_service,
)


register_business_api(
    api_code="test.fixture.model_method",
    name="Model Method Test Fixture",
    description="Test-only Model Method that writes only an isolated fixture row for savepoint verification.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="wd.agent.api.test.state",
    method="api_test_create_and_fail",
    parameters={
        "type": "object",
        "properties": {"value": {"type": "string"}, "fail": {"type": "boolean"}},
        "required": ["value", "fail"],
        "additionalProperties": False,
    },
    permission_bindings=(("wd.agent.api.test.state", "create"),),
    effects=("create_test_fixture",),
    transaction_boundary="odoo_savepoint",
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
    permission_bindings=(),
    effects=("fixed_local_stub",),
    transaction_boundary="odoo_savepoint_external_effect_not_rollbackable",
    handler=_test_http_stub,
    external_scope_check=_fixed_test_scope,
)
