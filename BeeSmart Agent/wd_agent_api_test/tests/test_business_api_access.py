from uuid import uuid4
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase
from psycopg2 import IntegrityError

from odoo.addons.wd_agent.models.business_api_access import BusinessAPIError
from odoo.addons.wd_agent.models.view_generator_utils import SafeToolExecutionError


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
        cls.model_method_code = "test.fixture.model_method"
        cls.model_method_function = "business_api__test_fixture_model_method"
        cls.http_code = "test.fixture.http_stub"
        cls.http_function = "business_api__test_fixture_http_stub"
        cls.sudo_code = "test.fixture.controlled_sudo"
        cls.sudo_function = "business_api__test_fixture_controlled_sudo"

    def _api_row(self, code, enabled=False):
        row = self.api_model.search([("api_code", "=", code)], limit=1)
        if row:
            row.write({"enabled": enabled})
        else:
            row = self.api_model.create({"api_code": code, "enabled": enabled})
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
        self.assertEqual(partner.method_name, "api_lookup_address")

        service = self._api_row(self.service_code)
        self.assertEqual(service.api_type, "orm_service")
        self.assertFalse(service.model_name)
        self.assertFalse(service.method_name)

        http_api = self._api_row(self.http_code)
        self.assertEqual(http_api.api_type, "http_stub")
        self.assertFalse(http_api.model_name)
        self.assertFalse(http_api.method_name)

        self.assertNotIn("required_object_access_rights", self.api_model._fields)
        for field_name in ("api_type", "model_name", "method_name"):
            field = self.api_model._fields[field_name]
            self.assertFalse(field.store, field_name)
            self.assertTrue(field.readonly, field_name)

        from odoo.addons.wd_agent.models.business_api_registry import registered_business_apis
        self.assertTrue(registered_business_apis())
        self.assertTrue(all("permission_bindings" not in item for item in registered_business_apis()))

        list_arch = self.env.ref("wd_agent.view_wd_agent_business_api_access_list").arch_db
        form_arch = self.env.ref("wd_agent.view_wd_agent_business_api_access_form").arch_db
        for field_name in ("api_type", "model_name", "method_name"):
            self.assertIn(f'name="{field_name}"', list_arch)
            self.assertIn(f'name="{field_name}"', form_arch)
        self.assertNotIn('name="required_object_access_rights"', form_arch)
        self.assertNotIn("Required Object Access Rights", form_arch)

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
        with patch.object(model_class, "api_lookup_address", autospec=True) as handler:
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
        with patch.object(model_class, "api_lookup_address", autospec=True) as handler:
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
        self._allow_partner_api()
        partner = self._contact()
        user = self.env["res.users"].sudo().create({
            "name": "CC02 API ACL Denied",
            "login": f"cc02-api-no-acl-{uuid4().hex}",
            "partner_id": partner.id,
            "groups_id": [Command.set([])],
        })
        with self.assertRaises(AccessError):
            self.env["res.partner"].with_user(user).check_access("read")
        with self.assertRaises(BusinessAPIError) as denied:
            self._dispatch(self.partner_function, {"name": partner.name}, user=user)
        self.assertEqual(denied.exception.error_type, "business_api_record_access_denied")

    def test_record_rule_filters_actual_partner_query_without_prequery(self):
        self._allow_partner_api()
        group = self.env["res.groups"].sudo().create({"name": f"CC02 partner filter {uuid4().hex}"})
        internal_group = self.env.ref("base.group_user")
        partner = self._contact()
        user = self.env["res.users"].sudo().create({
            "name": "CC02 API Partner Rule",
            "login": f"cc02-api-rule-{uuid4().hex}",
            "partner_id": self._contact().id,
            "groups_id": [Command.set([internal_group.id, group.id])],
        })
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
            "groups_id": [Command.set([self.env.ref("base.group_partner_manager").id, group.id])],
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

        # This method is the API-specific entry; its direct RPC gate remains enabled.
        with self.assertRaises(BusinessAPIError) as denied:
            self.env["res.partner"].api_lookup_address("direct RPC attempt")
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
        with patch.object(model_class, "api_lookup_address", autospec=True) as handler:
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
        with self.assertRaises(BusinessAPIError) as caller_denied:
            self._dispatch(self.sudo_function, {
                "record_id": owned.id, "operation": "read",
            }, user=no_business_user)
        self.assertEqual(caller_denied.exception.error_type, "business_api_caller_denied")
