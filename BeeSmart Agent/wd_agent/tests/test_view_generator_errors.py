from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase

from odoo.addons.wd_agent.models.agent_runtime import SafeToolExecutionError


class TestWdAgentViewGeneratorErrors(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.runtime = cls.env["wd.agent.runtime"]
        cls.generator = cls.env["wd.agent.view.generator"]

    def _create_partner_view(self, **values):
        arguments = {
            "name": "View Generator error classification test",
            "view_type": "list",
            "model": "res.partner",
            "domain": [],
            "fields": ["name"],
            "order": "name asc",
        }
        arguments.update(values)
        return self.generator.create_view(**arguments)

    def test_direct_view_reports_related_paths_and_local_projection_alternative(self):
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._create_partner_view(fields=["country_id.name"])

        error = caught.exception
        self.assertEqual(error.error_type, "unsupported_relation_path")
        self.assertEqual(error.details["fields"], ["country_id.name"])
        self.assertEqual(error.details["alternative"]["tool"], "search_records")
        self.assertEqual(error.details["alternative"]["result_mode"], "local")
        self.assertEqual(error.details["alternative"]["reference_parameter"], "result_ref")
        payload = self.runtime._tool_error(error, tool_name="create_view")
        self.assertEqual(payload["type"], "unsupported_relation_path")
        self.assertIn("Many2one", payload["message"])
        self.assertEqual(payload["details"]["fields"], ["country_id.name"])

    def test_direct_view_reports_missing_or_unavailable_field_separately(self):
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._create_partner_view(fields=["wd_agent_missing_direct_field"])

        self.assertEqual(caught.exception.error_type, "field_unavailable")
        self.assertEqual(caught.exception.details["fields"], ["wd_agent_missing_direct_field"])
        payload = self.runtime._tool_error(caught.exception, tool_name="create_view")
        self.assertEqual(payload["type"], "field_unavailable")

    def test_invalid_order_syntax_and_field_are_classified_as_order_errors(self):
        with self.assertRaises(SafeToolExecutionError) as syntax_error:
            self._create_partner_view(order="name sideways")
        self.assertEqual(syntax_error.exception.error_type, "invalid_order")
        self.assertEqual(syntax_error.exception.details["order"], "name sideways")

        with self.assertRaises(SafeToolExecutionError) as missing_order_field:
            self._create_partner_view(order="wd_agent_missing_order_field asc")
        self.assertEqual(missing_order_field.exception.error_type, "invalid_order")
        self.assertIn("exception_type", missing_order_field.exception.details)

    def test_invalid_domain_is_not_misreported_as_an_order_error(self):
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._create_partner_view(domain=[("wd_agent_missing_domain_field", "=", "x")])
        self.assertEqual(caught.exception.error_type, "invalid_domain")

    def test_real_model_access_denial_remains_access_denied(self):
        user = self.env.ref("base.user_demo", raise_if_not_found=False)
        if not user:
            self.skipTest("The database has no base demo user for the ACL regression test.")

        with self.assertRaises(AccessError) as caught:
            self.generator.with_user(user).create_view(
                name="View Generator ACL regression test",
                view_type="list",
                model="ir.config_parameter",
                domain=[],
                fields=["key"],
                order="id asc",
            )
        payload = self.runtime.with_user(user)._tool_error(caught.exception, tool_name="create_view")
        self.assertEqual(payload["type"], "access_denied")
