# Odoo Shell script: validate native provider uninstall/reinstall via ORM.
# Run only against the existing authorized odoo18e_llm development database.
Module = env["ir.module.module"].sudo()
module = Module.search([("name", "=", "wd_agent_api_test")], limit=1)
assert module and module.state == "installed", "Expected the existing test provider to be installed."
module_id = module.id
api_code = "partner.lookup_address"
access = env["wd.agent.api.access"].sudo().search([("api_code", "=", api_code)], limit=1)
assert access, "The registered fixture API must have an Access row."
registry = access.registry_id
system_group = env.ref("base.group_system")

# Establish a temporary positive grant so uninstall revocation is observable.
access.write({"enabled": True, "authorized_group_ids": [(6, 0, [system_group.id])]})
access.action_approve_security_contract()
env.cr.commit()
print("LIFECYCLE_PREPARED enabled=%s groups=%d approved=%s" % (
    access.enabled, len(access.authorized_group_ids), bool(access.approved_security_contract_version),
))

try:
    module.button_immediate_uninstall()
    module = Module.browse(module_id)
    module.invalidate_recordset(["state"])
    access.invalidate_recordset(["enabled", "authorized_group_ids", "approved_security_contract_version"])
    registry.invalidate_recordset(["registration_status"])
    print("LIFECYCLE_UNINSTALLED state=%s status=%s enabled=%s groups=%d approved=%s" % (
        module.state, registry.registration_status, access.enabled,
        len(access.authorized_group_ids), bool(access.approved_security_contract_version),
    ))
    assert module.state == "uninstalled"
    assert registry.registration_status == "provider_uninstalled"
    assert not access.enabled and not access.authorized_group_ids
    assert not access.approved_security_contract_version
finally:
    module = Module.browse(module_id)
    module.invalidate_recordset(["state"])
    if module.state == "uninstalled":
        module.button_immediate_install()

module = Module.browse(module_id)
module.invalidate_recordset(["state"])
access.invalidate_recordset(["enabled", "authorized_group_ids", "approved_security_contract_version"])
registry.invalidate_recordset(["registration_status"])
print("LIFECYCLE_REINSTALLED state=%s status=%s enabled=%s groups=%d approved=%s" % (
    module.state, registry.registration_status, access.enabled,
    len(access.authorized_group_ids), bool(access.approved_security_contract_version),
))
assert module.state == "installed"
assert registry.registration_status == "registered"
assert not access.enabled and not access.authorized_group_ids
assert not access.approved_security_contract_version
env.cr.commit()
