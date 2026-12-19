"""Retire Business API Access and revoke all legacy API-level grants via ORM."""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

_LEGACY_XMLIDS = (
    "action_wd_agent_business_api_access",
    "view_wd_agent_business_api_access_list",
    "view_wd_agent_business_api_access_form",
    "menu_wd_agent_business_api_access_rights",
    "access_wd_agent_api_access_admin",
)


def _unlink_legacy_xmlid(env, name):
    data = env["ir.model.data"].sudo().search([
        ("module", "=", "wd_agent"), ("name", "=", name),
    ], limit=1)
    if not data:
        return
    model_name = data.model
    if model_name in env.registry.models:
        record = env[model_name].sudo().browse(data.res_id).exists()
        if record:
            record.unlink()
        else:
            data.unlink()
    else:
        data.unlink()


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    registry = env["wd.agent.api.registry"].sudo()
    legacy_rows = registry.search([])
    snapshot = legacy_rows.read(["api_code", "enabled"])
    _logger.info(
        "CC-BAPI-REG-01 migration baseline: registry_count=%s enabled_count=%s api_codes=%s",
        len(snapshot), sum(bool(row["enabled"]) for row in snapshot),
        sorted(row["api_code"] for row in snapshot if row.get("api_code")),
    )
    registry._migration_backfill_registry()
    legacy_rows.invalidate_recordset(["enabled", "registration_status", "function_name", "provider_module"])
    if legacy_rows:
        legacy_rows.write({"enabled": False})

    for xmlid in _LEGACY_XMLIDS:
        _unlink_legacy_xmlid(env, xmlid)

    # The Access model is removed from Python's active Odoo registry. Retire
    # its Object Access grants. Odoo refuses to unlink module-owned ir.model
    # metadata during a module upgrade, so do not manually delete that core
    # catalog row; remove only the obsolete external identifier.
    legacy_model = env["ir.model"].sudo().search([("model", "=", "wd.agent.api.access")], limit=1)
    if legacy_model:
        env["wd.agent.access"].sudo().search([("model_id", "=", legacy_model.id)]).unlink()
    legacy_model_xmlid = env["ir.model.data"].sudo().search([
        ("module", "=", "wd_agent"), ("name", "=", "model_wd_agent_api_access"),
    ], limit=1)
    if legacy_model_xmlid:
        legacy_model_xmlid.unlink()

    remaining = registry.search([("enabled", "=", True)])
    if remaining:
        raise RuntimeError("CC-BAPI-REG-01 migration failed to disable every legacy Business API.")
    if "wd.agent.api.access" in env.registry.models:
        raise RuntimeError("The retired wd.agent.api.access Odoo model is still registered.")
    _logger.info(
        "CC-BAPI-REG-01 migration complete: registry_count=%s all_disabled=true access_model_unregistered=true",
        registry.search_count([]),
    )
