from uuid import uuid4
from unittest.mock import patch

from odoo import Command, api
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import HttpCase, JsonRpcException, TransactionCase
from odoo.tests import tagged
from odoo.modules.registry import Registry
from psycopg2 import IntegrityError

from odoo.addons.wd_agent.models.business_api_access import BusinessAPIError
from odoo.addons.wd_agent.models.agent_access import AgentCapabilityAccessError
from odoo.addons.wd_agent.models.view_generator_utils import SafeToolExecutionError
from odoo.addons.wd_agent.models.business_api_registry import register_business_api


@tagged("ccsec01")
class TestBusinessAPIAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref("base.user_admin")
        cls.api_model = cls.env["wd.agent.api.access"].sudo()
        cls.object_access = cls.env["wd.agent.access"].sudo()
        cls.runtime = cls.env["wd.agent.runtime"]
        cls.partner_code = "partner.lookup_address"
        cls.partner_function = "business_api__partner_lookup_address"
        cls.service_code = "test.fixture.orm_service"
        cls.service_function = "business_api__test_fixture_orm_service"
        cls.user_acl_code = "test.fixture.user_acl"
        cls.user_acl_function = "business_api__test_fixture_user_acl"
        cls.model_method_code = "test.fixture.model_method"
        cls.model_method_function = "business_api__test_fixture_model_method"
        cls.http_code = "test.fixture.http_stub"
        cls.http_function = "business_api__test_fixture_http_stub"
        cls.sudo_code = "test.fixture.controlled_sudo"
        cls.sudo_function = "business_api__test_fixture_controlled_sudo"

    def _api_row(self, code, enabled=False, groups=None):
        row = self.api_model.search([("api_code", "=", code)], limit=1)
        if row:
            values = {"enabled": enabled}
            if groups is not None:
                values["authorized_group_ids"] = [Command.set(groups)]
            elif enabled and not row.authorized_group_ids:
                values["authorized_group_ids"] = [Command.set([
                    self.env.ref("base.group_user").id,
                    self.env.ref("base.group_system").id,
                ])]
            row.write(values)
        else:
            values = {"api_code": code, "enabled": enabled}
            if enabled:
                values["authorized_group_ids"] = [Command.set(groups or [
                    self.env.ref("base.group_user").id,
                    self.env.ref("base.group_system").id,
                ])]
            row = self.api_model.create(values)
        if enabled and row.authorized_group_ids:
            row.action_approve_security_contract()
        return row

    def _grant(self, model_name, operation, enabled=True):
        model_id = self.env["ir.model"]._get(model_name).id
        values = {"model_id": model_id, "perm_read": False, "perm_create": False,
                  "perm_write": False, "perm_unlink": False}
        values[{"read": "perm_read", "create": "perm_create", "write": "perm_write", "unlink": "perm_unlink"}[operation]] = enabled
        row = self.object_access.search([("model_id", "=", model_id)], limit=1)
        if row:
            row.write(values)
        else:
            row = self.object_access.create(values)
        return row

    def _allow_partner_api(self):
        self._api_row(self.partner_code, True)

    def _dispatch(self, function, arguments, *, user=None):
        runtime = self.runtime.with_user(user or self.admin)
        return runtime._execute_tool(function, arguments, [], [], None, {}, "cc02-test-run")

    def _contact(self, name=None, country=None):
        return self.env["res.partner"].with_user(self.admin).create({
            "name": name or f"CC02-API-{uuid4().hex}",
            "street": "1 Test Street",
            "street2": "Suite 2",
            "city": "Test City",
            "zip": "T0 0ST",
            "country_id": country.id if country else False,
        })

    def test_new_cursor_observes_business_api_authorization_revocation(self):
        """A stale RR transaction must not use a Business API grant after revocation."""
        dbname = self.env.cr.dbname
        admin_id = self.admin.id
        api_code = f"test.fixture.concurrent_{uuid4().hex}"
        arguments = {"name": "CCSEC concurrent authorization probe"}
        register_business_api(
            api_code=api_code,
            name="Concurrent Revocation Test Fixture",
            description="Isolated test API for fresh-cursor revocation verification.",
            api_type="model_method",
            provider_module="wd_agent_api_test",
            model="res.partner",
            method="_agent_api_lookup_address",
            parameters={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
                "additionalProperties": False,
            },
            effects=("read",),
            transaction_boundary="odoo_savepoint",
            security_contract_version="1",
        )
        with Registry(dbname).cursor() as setup_cr:
            setup_env = api.Environment(setup_cr, admin_id, {})
            model = setup_env["wd.agent.api.access"].sudo()
            row = model.search([("api_code", "=", api_code)], limit=1)
            prior = ({
                "enabled": row.enabled,
                "authorized_group_ids": [(6, 0, row.authorized_group_ids.ids)],
                "approved_security_contract_version": row.approved_security_contract_version,
            } if row else None)
            if not row:
                row = model.create({"api_code": api_code})
            row.write({
                "enabled": True,
                "authorized_group_ids": [(6, 0, [setup_env.ref("base.group_system").id])],
            })
            row.action_approve_security_contract()
            row_id = row.id

        try:
            with Registry(dbname).cursor() as reader_cr:
                reader_env = api.Environment(reader_cr, admin_id, {})
                api_access = reader_env["wd.agent.api.access"]
                self.assertEqual(api_access._check_api_access(api_code, arguments)[0]["api_code"], api_code)

                with Registry(dbname).cursor() as revoke_cr:
                    revoke_env = api.Environment(revoke_cr, 1, {})
                    revoke_env["wd.agent.api.access"].sudo().browse(row_id).write({
                        "enabled": False,
                        "authorized_group_ids": [(5, 0, 0)],
                    })

                reader_env.invalidate_all()
                # This long RR transaction still sees its original snapshot.
                self.assertEqual(api_access._check_api_access(api_code, arguments)[0]["api_code"], api_code)
                # Invocation uses a fresh authorization cursor and sees revocation.
                with self.assertRaises(BusinessAPIError) as caught:
                    api_access._check_api_access_fresh(api_code, arguments, _force_fresh=True)
                self.assertEqual(caught.exception.error_type, "business_api_disabled")
        finally:
            with Registry(dbname).cursor() as restore_cr:
                restore_env = api.Environment(restore_cr, 1, {})
                row = restore_env["wd.agent.api.access"].sudo().browse(row_id).exists()
                if prior is None:
                    row.unlink()
                elif row:
                    row.write(prior)

    def test_authorized_inflight_api_may_complete_after_later_revocation(self):
        """Treat the successful fresh check as the in-flight operation's authorization point."""
        dbname = self.env.cr.dbname
        admin_id = self.admin.id
        with Registry(dbname).cursor() as setup_cr:
            setup_env = api.Environment(setup_cr, admin_id, {})
            model = setup_env["wd.agent.api.access"].sudo()
            row = model.search([("api_code", "=", self.service_code)], limit=1)
            prior = ({
                "enabled": row.enabled,
                "authorized_group_ids": [(6, 0, row.authorized_group_ids.ids)],
                "approved_security_contract_version": row.approved_security_contract_version,
            } if row else None)
            if not row:
                row = model.create({"api_code": self.service_code})
            row.write({
                "enabled": True,
                "authorized_group_ids": [(6, 0, [setup_env.ref("base.group_system").id])],
            })
            row.action_approve_security_contract()
            row_id = row.id
            setup_cr.commit()

        try:
            api_access = self.env["wd.agent.api.access"]
            original_checker = api_access._check_api_access_fresh
            model_class = type(api_access)
            state_model = self.env["wd.agent.api.test.state"].sudo()
            initial_count = state_model.search_count([("value", "=", "CCSEC in-flight fixture")])

            def check_then_revoke(_records, api_code, arguments, _force_fresh=False):
                checked = original_checker(api_code, arguments, _force_fresh=True)
                with Registry(dbname).cursor() as revoke_cr:
                    revoke_env = api.Environment(revoke_cr, 1, {})
                    revoke_env["wd.agent.api.access"].sudo().browse(row_id).write({
                        "enabled": False,
                        "authorized_group_ids": [(5, 0, 0)],
                    })
                    revoke_cr.commit()
                return checked

            with patch.object(model_class, "_check_api_access_fresh", new=check_then_revoke):
                result = self._dispatch(self.service_function, {
                    "value": "CCSEC in-flight fixture", "fail": False,
                })

            self.assertIn("id", result)
            self.assertEqual(
                state_model.search_count([("value", "=", "CCSEC in-flight fixture")]),
                initial_count + 1,
                "The handler began after a fresh allow decision and completed its already-authorized operation.",
            )

            def fresh_checker(_records, api_code, arguments, _force_fresh=False):
                return original_checker(api_code, arguments, _force_fresh=True)

            with patch.object(model_class, "_check_api_access_fresh", new=fresh_checker):
                with self.assertRaises(BusinessAPIError) as caught:
                    self._dispatch(self.service_function, {
                        "value": "CCSEC must remain denied", "fail": False,
                    })
            self.assertEqual(caught.exception.error_type, "business_api_disabled")
            self.assertEqual(
                state_model.search_count([("value", "=", "CCSEC must remain denied")]), 0,
                "A new operation after revocation must not reach the Handler.",
            )
        finally:
            with Registry(dbname).cursor() as restore_cr:
                restore_env = api.Environment(restore_cr, 1, {})
                restored_row = restore_env["wd.agent.api.access"].sudo().browse(row_id).exists()
                if prior is None:
                    restored_row.unlink()
                elif restored_row:
                    restored_row.write(prior)
                restore_cr.commit()

    def test_access_record_is_default_deny_registered_only_and_unique(self):
        record = self._api_row(self.partner_code, False)
        self.assertFalse(record.enabled)
        self.assertEqual(record.api_name, "Partner Address Lookup (Test Only)")
        self.assertIn("first visible contact", record.description)
        self.assertFalse(self.api_model._fields["api_name"].store)
        with self.assertRaises(BusinessAPIError):
            self.api_model.create({"api_code": "partner.unregistered", "enabled": True})
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.api_model.create({"api_code": self.partner_code, "enabled": True})

    def test_registered_api_details_are_readonly_and_derived_from_trusted_registry(self):
        partner = self._api_row(self.partner_code)
        self.assertEqual(partner.api_type, "model_method")
        self.assertEqual(partner.model_name, "res.partner")
        self.assertEqual(partner.method_name, "_agent_api_lookup_address")
        self.assertEqual(partner.security_contract_version, "1")

        service = self._api_row(self.service_code)
        self.assertEqual(service.api_type, "orm_service")
        self.assertFalse(service.model_name)
        self.assertFalse(service.method_name)

        http_api = self._api_row(self.http_code)
        self.assertEqual(http_api.api_type, "http_stub")
        self.assertFalse(http_api.model_name)
        self.assertFalse(http_api.method_name)

        self.assertNotIn("required_object_access_rights", self.api_model._fields)
        for field_name in ("api_type", "model_name", "method_name", "security_contract_version"):
            field = self.api_model._fields[field_name]
            self.assertFalse(field.store, field_name)
            self.assertTrue(field.readonly, field_name)

        from odoo.addons.wd_agent.models.business_api_registry import registered_business_apis
        self.assertTrue(registered_business_apis())
        self.assertTrue(all("permission_bindings" not in item for item in registered_business_apis()))

        list_arch = self.env.ref("wd_agent.view_wd_agent_business_api_access_list").arch_db
        form_arch = self.env.ref("wd_agent.view_wd_agent_business_api_access_form").arch_db
        for field_name in ("api_type", "model_name", "method_name", "security_contract_version"):
            self.assertIn(f'name="{field_name}"', list_arch)
            self.assertIn(f'name="{field_name}"', form_arch)
        self.assertNotIn('name="required_object_access_rights"', form_arch)
        self.assertNotIn("Required Object Access Rights", form_arch)
        self.assertIn('name="authorized_group_ids"', form_arch)
        self.assertIn('name="action_approve_security_contract"', form_arch)

    def test_admin_only_configuration_acl(self):
        row = self._api_row(self.partner_code, False)
        partner = self._contact()
        ordinary = self.env["res.users"].sudo().create({
            "name": "CC02 API Configuration User",
            "login": f"cc02-api-config-{uuid4().hex}",
            "partner_id": partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.access"].with_user(ordinary).search_count([])
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.access"].with_user(ordinary).browse(row.id).write({"enabled": True})

    def test_enabled_function_is_exposed_and_disabling_it_preserves_other_functions(self):
        self._api_row(self.partner_code, False)
        before = {tool.get("name") for tool in self.runtime._tool_definitions(include_ci=False)}
        self.assertNotIn(self.partner_function, before)
        self._api_row(self.partner_code, True)
        enabled_tools = {tool.get("name") for tool in self.runtime._tool_definitions(include_ci=False)}
        self.assertIn(self.partner_function, enabled_tools)
        self.assertTrue(before.issubset(enabled_tools))
        self._api_row(self.partner_code, False)
        disabled_tools = {tool.get("name") for tool in self.runtime._tool_definitions(include_ci=False)}
        self.assertNotIn(self.partner_function, disabled_tools)
        self.assertEqual(before, disabled_tools)
        model_class = type(self.env["res.partner"])
        with patch.object(model_class, "_agent_api_lookup_address", autospec=True) as handler:
            with self.assertRaises(BusinessAPIError) as caught:
                self._dispatch(self.partner_function, {"name": "never matches"})
            self.assertEqual(caught.exception.error_type, "business_api_disabled")
            handler.assert_not_called()

    def test_function_schema_and_api_logs_do_not_include_address_values(self):
        self._allow_partner_api()
        tools = {tool["name"]: tool for tool in self.runtime._tool_definitions(include_ci=False)}
        definition = tools[self.partner_function]
        self.assertEqual(definition["parameters"]["required"], ["name"])
        self.assertFalse(definition["parameters"]["additionalProperties"])
        summary = self.env["wd.agent.api.access"]._function_trace_summary(
            {"name": "Private Contact Name"}, {"street": "Private Street", "zip": "00000"},
        )
        self.assertNotIn("Private Contact Name", str(summary))
        self.assertNotIn("Private Street", str(summary))
        self.assertEqual(summary["arguments"]["parameter_names"], ["name"])

    def test_schema_and_registration_reject_before_handler(self):
        self._allow_partner_api()
        model_class = type(self.env["res.partner"])
        with patch.object(model_class, "_agent_api_lookup_address", autospec=True) as handler:
            with self.assertRaises(SafeToolExecutionError) as missing:
                self._dispatch(self.partner_function, {})
            self.assertEqual(missing.exception.error_type, "missing_parameters")
            with self.assertRaises(SafeToolExecutionError) as wrong_type:
                self._dispatch(self.partner_function, {"name": 17})
            self.assertEqual(wrong_type.exception.error_type, "invalid_parameter_type")
            with self.assertRaises(SafeToolExecutionError) as extra:
                self._dispatch(self.partner_function, {"name": "x", "model": "res.users"})
            self.assertEqual(extra.exception.error_type, "unexpected_parameters")
            handler.assert_not_called()

    def test_unregistered_schema_shapes_are_rejected_at_registration(self):
        from odoo.addons.wd_agent.models.business_api_registry import _validate_parameter_schema
        invalid_schemas = [
            {"type": "object", "properties": {"nested": {"type": "object", "properties": {}}},
             "required": [], "additionalProperties": False},
            {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "string"}}},
             "required": [], "additionalProperties": False},
            {"type": "object", "properties": {"value": {"type": "integer", "default": 1}},
             "required": [], "additionalProperties": False},
            {"type": "object", "properties": {"value": {"type": "string"}}, "required": []},
        ]
        for schema in invalid_schemas:
            with self.subTest(schema=schema), self.assertRaises(ValidationError):
                _validate_parameter_schema(schema)

    def test_runtime_scalar_validator_rejects_boolean_coercion_and_nonfinite_numbers(self):
        schema = {
            "type": "object",
            "properties": {
                "integer": {"type": "integer"},
                "number": {"type": "number"},
                "boolean": {"type": "boolean"},
            },
            "required": [],
            "additionalProperties": False,
        }
        self.assertEqual(self.api_model._validate_arguments(schema, {
            "integer": 7, "number": 1.25, "boolean": True,
        }), {"integer": 7, "number": 1.25, "boolean": True})
        for arguments in (
            {"integer": True},
            {"number": True},
            {"number": float("nan")},
            {"number": float("inf")},
            {"boolean": 1},
        ):
            with self.subTest(arguments=arguments), self.assertRaises(SafeToolExecutionError):
                self.api_model._validate_arguments(schema, arguments)

    def test_api_authorization_uses_explicit_group_union_and_agent_capability(self):
        allowed_group = self.env["res.groups"].sudo().create({"name": f"CCSEC API allowed {uuid4().hex}"})
        other_group = self.env["res.groups"].sudo().create({"name": f"CCSEC API other {uuid4().hex}"})
        api_row = self._api_row(self.partner_code, True, groups=[allowed_group.id])
        partner = self._contact()
        matching_user = self.env["res.users"].sudo().create({
            "name": "CCSEC API Group Match", "login": f"ccsec-api-match-{uuid4().hex}",
            "partner_id": partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id, other_group.id, allowed_group.id])],
        })
        nonmatching_user = self.env["res.users"].sudo().create({
            "name": "CCSEC API Group No Match", "login": f"ccsec-api-nomatch-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id, other_group.id])],
        })
        descriptors = self.api_model.with_user(matching_user)._enabled_descriptors()
        self.assertIn(self.partner_code, {item["api_code"] for item in descriptors})
        self.assertNotIn(self.partner_code, {
            item["api_code"] for item in self.api_model.with_user(nonmatching_user)._enabled_descriptors()
        })
        self.assertEqual(
            self._dispatch(self.partner_function, {"name": partner.name}, user=matching_user)["street"],
            partner.street or False,
        )
        with self.assertRaises(BusinessAPIError) as denied:
            self._dispatch(self.partner_function, {"name": partner.name}, user=nonmatching_user)
        self.assertEqual(denied.exception.error_type, "business_api_caller_denied")
        self.assertTrue(api_row.authorized_group_ids == allowed_group)

        no_agent_user = self.env["res.users"].sudo().create({
            "name": "CCSEC API No Agent Capability", "login": f"ccsec-api-nocap-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([allowed_group.id])],
        })
        self.assertNotIn(self.partner_code, {
            item["api_code"] for item in self.api_model.with_user(no_agent_user)._enabled_descriptors()
        })
        with self.assertRaises(AgentCapabilityAccessError):
            self._dispatch(self.partner_function, {"name": partner.name}, user=no_agent_user)

    def test_api_authorized_group_can_be_inherited_through_odoo_group_implication(self):
        authorized_group = self.env["res.groups"].sudo().create({"name": f"CCSEC API implied target {uuid4().hex}"})
        assigning_group = self.env["res.groups"].sudo().create({
            "name": f"CCSEC API implied source {uuid4().hex}",
            "implied_ids": [Command.set([authorized_group.id])],
        })
        self._api_row(self.partner_code, True, groups=[authorized_group.id])
        user = self.env["res.users"].sudo().create({
            "name": "CCSEC API Implied User", "login": f"ccsec-api-implied-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id, assigning_group.id])],
        })
        self.assertIn(authorized_group.id, user.groups_id.ids)
        self.assertIn(self.partner_code, {
            item["api_code"] for item in self.api_model.with_user(user)._enabled_descriptors()
        })

    def test_contract_change_and_provider_uninstall_clear_approval_and_groups(self):
        row = self._api_row(self.partner_code, True)
        row.sudo().write({"approved_security_contract_version": "previous-version"})
        self.assertNotIn(self.partner_code, {
            item["api_code"] for item in self.api_model._enabled_descriptors()
        })
        with self.assertRaises(BusinessAPIError) as contract_denied:
            self._dispatch(self.partner_function, {"name": "x"})
        self.assertEqual(contract_denied.exception.error_type, "business_api_security_contract_unapproved")

        from odoo.addons.wd_agent_api_test import uninstall_hook
        uninstall_hook(self.env)
        row.invalidate_recordset(["enabled", "authorized_group_ids", "approved_security_contract_version"])
        self.assertFalse(row.enabled)
        self.assertFalse(row.authorized_group_ids)
        self.assertFalse(row.approved_security_contract_version)
        self._api_row(self.partner_code, True)
        self.assertTrue(row.approved_security_contract_version)

    def test_enabled_legacy_api_with_empty_group_set_remains_denied(self):
        row = self._api_row(self.partner_code, True)
        row.write({"authorized_group_ids": [Command.clear()]})
        self.assertNotIn(self.partner_code, {
            item["api_code"] for item in self.api_model._enabled_descriptors()
        })
        with self.assertRaises(BusinessAPIError) as denied:
            self._dispatch(self.partner_function, {"name": "x"})
        self.assertEqual(denied.exception.error_type, "business_api_caller_denied")

    def test_business_api_is_independent_of_agent_object_crud_grants(self):
        self._api_row(self.partner_code, True)
        self._grant("res.partner", "read", False)
        self._grant("res.country", "read", False)
        partner = self._contact(name=f"CC02-No-Object-Grant-{uuid4().hex}")
        result = self._dispatch(self.partner_function, {"name": partner.name})
        self.assertEqual(result["street"], partner.street)
        with self.assertRaisesRegex(AccessError, "Agent Object Access denies read"):
            self.env["wd.agent.access"]._check_model_operation("res.partner", "read")

    def test_current_user_acl_denial_is_enforced_by_handler_orm(self):
        partner = self._contact()
        user = self.env["res.users"].sudo().create({
            "name": "CC01 API ACL Denied",
            "login": f"ccsec01-api-no-acl-{uuid4().hex}",
            "partner_id": partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        self._api_row(self.user_acl_code, True, groups=[self.env.ref("base.group_user").id])
        with self.assertRaises(BusinessAPIError) as denied:
            self._dispatch(self.user_acl_function, {}, user=user)
        self.assertEqual(denied.exception.error_type, "business_api_record_access_denied")

    def test_record_rule_filters_actual_partner_query_without_prequery(self):
        group = self.env["res.groups"].sudo().create({"name": f"CC02 partner filter {uuid4().hex}"})
        internal_group = self.env.ref("base.group_user")
        partner = self._contact()
        user = self.env["res.users"].sudo().create({
            "name": "CC02 API Partner Rule",
            "login": f"cc02-api-rule-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([internal_group.id, group.id])],
        })
        self._api_row(self.partner_code, True, groups=[group.id])
        self.env["ir.rule"].sudo().create({
            "name": f"CC02 hide partner {uuid4().hex}",
            "model_id": self.env["ir.model"]._get("res.partner").id,
            "domain_force": "[(\"id\", \"=\", False)]",
            "groups": [Command.set([group.id])],
            "perm_read": True,
            "perm_write": False,
            "perm_create": False,
            "perm_unlink": False,
        })
        self.env["res.partner"].with_user(user).check_access("read")
        result = self._dispatch(self.partner_function, {"name": partner.name}, user=user)
        self.assertEqual(result, {})

    def test_record_rule_on_country_filters_country_read(self):
        self._allow_partner_api()
        country = self.env.ref("base.us")
        partner = self._contact(country=country)
        group = self.env["res.groups"].sudo().create({"name": f"CC02 country filter {uuid4().hex}"})
        user = self.env["res.users"].sudo().create({
            "name": "CC02 API Country Rule",
            "login": f"cc02-country-rule-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([
                self.env.ref("base.group_user").id,
                self.env.ref("base.group_partner_manager").id,
                group.id,
            ])],
        })
        self.env["ir.rule"].sudo().create({
            "name": f"CC02 hide country {uuid4().hex}",
            "model_id": self.env["ir.model"]._get("res.country").id,
            "domain_force": "[(\"id\", \"=\", False)]",
            "groups": [Command.set([group.id])],
            "perm_read": True,
            "perm_write": False,
            "perm_create": False,
            "perm_unlink": False,
        })
        try:
            result = self._dispatch(self.partner_function, {"name": partner.name}, user=user)
        except BusinessAPIError as denied:
            # Odoo may filter the country record or reject its actual read.
            self.assertEqual(denied.error_type, "business_api_record_access_denied")
            result = None
        if result is not None:
            self.assertEqual(result["country_name"], False)
            self.assertEqual(result["country_code"], False)

    def test_api_disabled_only_blocks_agent_api_entry_not_ordinary_odoo_methods(self):
        self._allow_partner_api()
        no_match = self._dispatch(self.partner_function, {"name": f"missing-{uuid4().hex}"})
        self.assertEqual(no_match, {})
        self._api_row(self.partner_code, False)

        partner = self._contact()
        ordinary = self.env["res.users"].sudo().create({
            "name": "CC02 Ordinary Odoo Business Path",
            "login": f"cc02-ordinary-path-{uuid4().hex}",
            "partner_id": partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        ordinary_rows = self.env["res.partner"].with_user(ordinary).search_read(
            [("id", "=", partner.id)], ["name"],
        )
        self.assertEqual(ordinary_rows[0]["name"], partner.name)

        # The private adapter is callable only inside trusted server code; its
        # own check still fails when the API is disabled.
        with self.assertRaises(BusinessAPIError) as denied:
            self.env["res.partner"]._agent_api_lookup_address("direct internal attempt")
        self.assertEqual(denied.exception.error_type, "business_api_disabled")

    def test_orm_service_and_http_stub_are_fixed_and_savepoint_rolls_back(self):
        self._api_row(self.service_code, True)
        service_before = self.env["wd.agent.api.test.state"].sudo().search_count([])
        with self.assertRaises(SafeToolExecutionError) as failed:
            self._dispatch(self.service_function, {"value": "rollback", "fail": True})
        self.assertEqual(failed.exception.error_type, "business_api_execution_failed")
        self.assertEqual(self.env["wd.agent.api.test.state"].sudo().search_count([]), service_before)
        result = self._dispatch(self.service_function, {"value": "commit", "fail": False})
        self.assertTrue(result.get("id"))
        self.assertEqual(self.env["wd.agent.api.test.state"].sudo().search_count([]), service_before + 1)

        self._api_row(self.model_method_code, True)
        method_before = self.env["wd.agent.api.test.state"].sudo().search_count([])
        with self.assertRaises(SafeToolExecutionError) as failed_method:
            self._dispatch(self.model_method_function, {"value": "method rollback", "fail": True})
        self.assertEqual(failed_method.exception.error_type, "business_api_execution_failed")
        self.assertEqual(self.env["wd.agent.api.test.state"].sudo().search_count([]), method_before)
        method_result = self._dispatch(self.model_method_function, {"value": "method commit", "fail": False})
        self.assertTrue(method_result.get("id"))
        self.assertEqual(self.env["wd.agent.api.test.state"].sudo().search_count([]), method_before + 1)

        self._api_row(self.http_code, True)
        self.assertEqual(self._dispatch(self.http_function, {}), {"status": "stubbed", "target": "fixed-local-test"})
        with self.assertRaises(SafeToolExecutionError) as invalid:
            self._dispatch(self.http_function, {"url": "https://example.invalid"})
        self.assertEqual(invalid.exception.error_type, "unexpected_parameters")

    def test_old_function_list_is_rechecked_after_disable_and_restore(self):
        self._allow_partner_api()
        stale_tool = {"name": self.partner_function}
        model_class = type(self.env["res.partner"])
        with patch.object(model_class, "_agent_api_lookup_address", autospec=True) as handler:
            self._api_row(self.partner_code, False)
            with self.assertRaises(BusinessAPIError) as denied:
                self._dispatch(stale_tool["name"], {"name": "x"})
            self.assertEqual(denied.exception.error_type, "business_api_disabled")
            handler.assert_not_called()
        self._api_row(self.partner_code, True)
        name = f"CC02-Restore-{uuid4().hex}"
        contact = self._contact(name=name)
        result = self._dispatch(stale_tool["name"], {"name": name})
        self.assertEqual(result["street"], contact.street or False)

        row = self.api_model.search([("api_code", "=", self.partner_code)], limit=1)
        row.write({"authorized_group_ids": [Command.clear()]})
        with patch.object(type(self.env["res.partner"]), "_agent_api_lookup_address", autospec=True) as handler:
            with self.assertRaises(BusinessAPIError) as group_revoked:
                self._dispatch(stale_tool["name"], {"name": name})
            self.assertEqual(group_revoked.exception.error_type, "business_api_caller_denied")
            handler.assert_not_called()

    def test_controlled_sudo_api_authorizes_caller_records_and_read_write_scope(self):
        self._api_row(self.sudo_code, True)
        user_partner = self._contact()
        user = self.env["res.users"].sudo().create({
            "name": "CC02 Controlled Sudo Owner",
            "login": f"cc02-sudo-owner-{uuid4().hex}",
            "partner_id": user_partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        other_partner = self._contact()
        other_user = self.env["res.users"].sudo().create({
            "name": "CC02 Controlled Sudo Other",
            "login": f"cc02-sudo-other-{uuid4().hex}",
            "partner_id": other_partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        owned = self.env["wd.agent.api.test.state"].sudo().create({
            "value": "private-owned-value", "owner_id": user.id,
        })
        other = self.env["wd.agent.api.test.state"].sudo().create({
            "value": "private-other-value", "owner_id": other_user.id,
        })
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.test.state"].with_user(user).browse(owned.id).read(["value"])

        self.assertEqual(
            self._dispatch(self.sudo_function, {
                "record_id": owned.id, "operation": "read",
            }, user=user),
            {"value": "private-owned-value"},
        )
        self.assertEqual(
            self._dispatch(self.sudo_function, {
                "record_id": owned.id, "operation": "write", "value": "updated-owned-value",
            }, user=user),
            {"id": owned.id, "written": True},
        )
        self.assertEqual(owned.value, "updated-owned-value")
        with self.assertRaises(BusinessAPIError) as out_of_scope:
            self._dispatch(self.sudo_function, {
                "record_id": other.id, "operation": "read",
            }, user=user)
        self.assertEqual(out_of_scope.exception.error_type, "business_api_scope_denied")
        with self.assertRaises(BusinessAPIError) as write_out_of_scope:
            self._dispatch(self.sudo_function, {
                "record_id": other.id, "operation": "write", "value": "unauthorized-change",
            }, user=user)
        self.assertEqual(write_out_of_scope.exception.error_type, "business_api_scope_denied")
        self.assertEqual(other.value, "private-other-value")

        no_business_user_partner = self._contact()
        no_business_user = self.env["res.users"].sudo().create({
            "name": "CC02 Controlled Sudo Unauthenticated",
            "login": f"cc02-sudo-no-group-{uuid4().hex}",
            "partner_id": no_business_user_partner.id,
            "groups_id": [Command.set([])],
        })
        with self.assertRaises(AgentCapabilityAccessError):
            self._dispatch(self.sudo_function, {
                "record_id": owned.id, "operation": "read",
            }, user=no_business_user)


@tagged("ccsec01")
class TestBusinessAPIPrivateAdapterHttp(HttpCase):
    def test_api_configuration_never_gates_ordinary_odoo_business_rpc(self):
        partner = self.env["res.partner"].sudo().create({"name": "CCSEC01 ordinary RPC " + uuid4().hex})
        group = self.env["res.groups"].sudo().create({
            "name": "CCSEC01 partner RPC only",
            "category_id": self.env.ref("base.module_category_hidden").id,
        })
        self.env["ir.model.access"].sudo().create({
            "name": "CCSEC01 partner read only",
            "model_id": self.env["ir.model"]._get("res.partner").id,
            "group_id": group.id,
            "perm_read": True,
            "perm_create": False,
            "perm_write": False,
            "perm_unlink": False,
        })
        user_partner = self.env["res.partner"].sudo().create({"name": "CCSEC01 RPC user " + uuid4().hex})
        password = "ccsec01-ordinary-rpc-test"
        user = self.env["res.users"].sudo().create({
            "name": "CCSEC01 Ordinary RPC User",
            "login": "ccsec01-ordinary-rpc-" + uuid4().hex,
            "password": password,
            "partner_id": user_partner.id,
            "groups_id": [Command.set([group.id])],
        })
        self.assertFalse(self.env["wd.agent.access"]._has_agent_capability("agent.use", user=user))

        api_row = self.env["wd.agent.api.access"].sudo().search(
            [("api_code", "=", "partner.lookup_address")], limit=1,
        )
        prior = ({
            "enabled": api_row.enabled,
            "authorized_group_ids": [Command.set(api_row.authorized_group_ids.ids)],
        } if api_row else None)
        if api_row:
            api_row.write({"enabled": False, "authorized_group_ids": [Command.clear()]})

        self.authenticate(user.login, password)
        returned = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "res.partner", "method": "search_read",
                "args": [[("id", "=", partner.id)]],
                "kwargs": {"fields": ["name"]},
            },
        )
        self.assertEqual(returned, [{"id": partner.id, "name": partner.name}])
        # Enabled API configuration is then changed without changing the
        # ordinary Odoo ACL. The same ERP RPC remains governed by that ACL.
        if api_row:
            api_row.write({"enabled": True, "authorized_group_ids": [Command.clear()]})
        returned_when_enabled_but_unauthorized = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "res.partner", "method": "search_read",
                "args": [[("id", "=", partner.id)]],
                "kwargs": {"fields": ["name"]},
            },
        )
        self.assertEqual(returned_when_enabled_but_unauthorized, returned)
        if api_row and prior:
            api_row.write(prior)

    def test_non_admin_rpc_cannot_change_agent_or_odoo_security_configuration(self):
        user_partner = self.env["res.partner"].sudo().create({"name": "CCSEC01 Config user " + uuid4().hex})
        password = "ccsec01-config-denial-test"
        user = self.env["res.users"].sudo().create({
            "name": "CCSEC01 Config Denial User",
            "login": "ccsec01-config-denial-" + uuid4().hex,
            "password": password,
            "partner_id": user_partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        api_code = "partner.lookup_address"
        api_row = self.env["wd.agent.api.access"].sudo().search([("api_code", "=", api_code)], limit=1)
        before_api = (api_row.enabled, tuple(api_row.authorized_group_ids.ids)) if api_row else None
        object_row = self.env["wd.agent.access"].sudo().search(
            [("model_id", "=", self.env["ir.model"]._get("res.partner").id)], limit=1,
        )
        before_object = (object_row.perm_read, object_row.perm_create, object_row.perm_write, object_row.perm_unlink) if object_row else None
        rule = self.env["ir.rule"].sudo().search([("model_id.model", "=", "res.partner")], limit=1)
        self.authenticate(user.login, password)

        attacks = [
            ("wd.agent.api.access", "search_read", [[("api_code", "=", api_code)]], {"fields": ["enabled"]}),
            ("wd.agent.api.access", "write", [[api_row.id] if api_row else [1], {"enabled": True} ], {}),
            ("wd.agent.api.access", "create", [[{"api_code": "ccsec01.forbidden.rpc", "enabled": True}]], {}),
            ("wd.agent.access", "write", [[object_row.id] if object_row else [1], {"perm_unlink": True}], {}),
            ("wd.agent.access", "create", [[{"model_id": self.env["ir.model"]._get("res.partner").id, "perm_read": True}]], {}),
            ("ir.model.access", "create", [[{"name": "forged", "model_id": self.env["ir.model"]._get("res.partner").id, "perm_unlink": True}]], {}),
            ("ir.rule", "write", [[rule.id] if rule else [1], {"domain_force": "[]"}], {}),
            ("res.groups", "write", [[self.env.ref("base.group_user").id], {"users": [Command.link(user.id)]}], {}),
        ]
        for model, method, args, kwargs in attacks:
            with self.subTest(model=model, method=method), self.assertRaises(JsonRpcException):
                self.make_jsonrpc_request(
                    "/web/dataset/call_kw",
                    params={"model": model, "method": method, "args": args, "kwargs": kwargs},
                )

        if api_row and before_api:
            api_row.invalidate_recordset(["enabled", "authorized_group_ids"])
            self.assertEqual((api_row.enabled, tuple(api_row.authorized_group_ids.ids)), before_api)
        if object_row and before_object:
            object_row.invalidate_recordset(["perm_read", "perm_create", "perm_write", "perm_unlink"])
            self.assertEqual((object_row.perm_read, object_row.perm_create, object_row.perm_write, object_row.perm_unlink), before_object)
        self.assertEqual(self.env["wd.agent.api.access"].sudo().search_count([
            ("api_code", "=", "ccsec01.forbidden.rpc"),
        ]), 0)

    def test_private_business_api_adapter_is_not_callable_over_generic_jsonrpc(self):
        admin = self.env.ref("base.user_admin").sudo()
        admin.password = "ccsec01-private-adapter-test"
        self.authenticate(admin.login, "ccsec01-private-adapter-test")
        partner_model = self.env["res.partner"].sudo()
        before = partner_model.search_count([])
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "res.partner",
                    "method": "_agent_api_lookup_address",
                    "args": ["untrusted direct RPC"],
                    "kwargs": {},
                },
            )
        self.assertEqual(partner_model.search_count([]), before)
        ordinary = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "res.partner", "method": "search_count",
                "args": [[]], "kwargs": {"limit": 1},
            },
        )
        self.assertIsInstance(ordinary, int)
