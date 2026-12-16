from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase
from odoo.tests import tagged

from odoo.addons.wd_agent.models.agent_runtime import SafeToolExecutionError


@tagged("cc01")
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

    def _execute_view_function(self, function_name, arguments, local_results=None, run_key=None):
        return self.runtime._execute_tool(
            function_name, arguments, [], [], None, local_results or {}, run_key=run_key,
        )

    def test_direct_view_reports_related_paths_and_local_projection_alternative(self):
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._create_partner_view(fields=["country_id.name"])

        error = caught.exception
        self.assertEqual(error.error_type, "unsupported_relation_path")
        self.assertEqual(error.details["fields"], ["country_id.name"])
        self.assertEqual(error.details["alternative"]["tool"], "search_records")
        self.assertEqual(error.details["alternative"]["result_mode"], "local")
        self.assertEqual(error.details["alternative"]["reference_parameter"], "result_ref")
        self.assertEqual(error.details["alternative"]["then_tool"], "create_dataset_view")
        payload = self.runtime._tool_error(error, tool_name="create_model_view")
        self.assertEqual(payload["type"], "unsupported_relation_path")
        self.assertIn("Many2one", payload["message"])
        self.assertEqual(payload["details"]["fields"], ["country_id.name"])

    def test_direct_view_reports_missing_or_unavailable_field_separately(self):
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._create_partner_view(fields=["wd_agent_missing_direct_field"])

        self.assertEqual(caught.exception.error_type, "field_unavailable")
        self.assertEqual(caught.exception.details["fields"], ["wd_agent_missing_direct_field"])
        payload = self.runtime._tool_error(caught.exception, tool_name="create_model_view")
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

    def test_real_model_access_denial_keeps_protected_object_classification(self):
        user = self.env["res.users"].search([("share", "=", False)]).filtered(
            lambda candidate: candidate.has_group("base.group_user")
            and not candidate.has_group("base.group_system")
        )[:1]
        if not user:
            partner = self.env["res.partner"].sudo().search([
                ("user_ids", "=", False), ("company_id", "=", False),
            ], limit=1)
            if not partner:
                self.skipTest("An unassigned test contact is required to create an internal test user.")
            user = self.env["res.users"].create({
                "name": "CC View ACL regression user",
                "login": f"wd-agent-view-acl-{self.env.cr.dbname}@example.invalid",
                "partner_id": partner.id,
                "groups_id": [(6, 0, [self.env.ref("base.group_user").id])],
            })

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
        self.assertEqual(payload["type"], "protected_object")

        with self.assertRaises(AccessError):
            self.runtime.with_user(user)._execute_tool("create_model_view", {
                "name": "View Function ACL regression test",
                "view_type": "list",
                "model": "ir.config_parameter",
                "domain": [],
                "fields": ["key"],
                "order": "id asc",
            }, [], [], None, {})

    def test_view_function_reports_missing_and_wrongly_typed_parameters(self):
        with self.assertRaises(SafeToolExecutionError) as missing:
            self._execute_view_function("create_model_view", {"name": "Missing contract values"})
        self.assertEqual(missing.exception.error_type, "missing_parameters")
        self.assertEqual(missing.exception.details["missing_parameters"], ["domain", "fields", "model", "order", "view_type"])
        self.assertIn("model", str(missing.exception))
        self.assertEqual(
            self.runtime._tool_error(missing.exception, tool_name="create_model_view")["details"]["missing_parameters"],
            ["domain", "fields", "model", "order", "view_type"],
        )

        with self.assertRaises(SafeToolExecutionError) as wrong_domain:
            self._execute_view_function("create_model_view", {
                "name": "Wrong domain type",
                "view_type": "list",
                "model": "res.partner",
                "domain": "not-an-array",
                "fields": ["name"],
                "order": "name asc",
            })
        self.assertEqual(wrong_domain.exception.error_type, "invalid_parameter_type")
        self.assertEqual(wrong_domain.exception.details, {
            "parameter": "domain", "expected_type": "array", "actual_type": "str",
        })
        self.assertEqual(
            self.runtime._tool_error(wrong_domain.exception, tool_name="create_model_view")["type"],
            "invalid_parameter_type",
        )

        with self.assertRaises(SafeToolExecutionError) as wrong_field:
            self._execute_view_function("create_model_view", {
                "name": "Wrong field element type",
                "view_type": "list",
                "model": "res.partner",
                "domain": [],
                "fields": [2],
                "order": "name asc",
            })
        self.assertEqual(wrong_field.exception.error_type, "invalid_parameter_type")
        self.assertEqual(wrong_field.exception.details["parameter"], "fields[0]")

        with self.assertRaises(SafeToolExecutionError) as wrong_recordset_refs:
            self._execute_view_function("create_recordset_view", {
                "name": "Wrong Recordset references type",
                "view_type": "list",
                "model": "res.partner",
                "domain": [],
                "fields": ["name"],
                "order": "name asc",
                "result_refs": "not-an-array",
            })
        self.assertEqual(wrong_recordset_refs.exception.error_type, "invalid_parameter_type")
        self.assertEqual(wrong_recordset_refs.exception.details["parameter"], "result_refs")

        with self.assertRaises(SafeToolExecutionError) as wrong_dataset_ref:
            self._execute_view_function("create_dataset_view", {
                "name": "Wrong dataset reference type",
                "view_type": "list",
                "result_ref": 123,
            })
        self.assertEqual(wrong_dataset_ref.exception.error_type, "invalid_parameter_type")
        self.assertEqual(wrong_dataset_ref.exception.details["parameter"], "result_ref")

    def test_dataset_view_rejects_recordset_reference_and_reports_supported_function(self):
        recordset_ref = "in-memory-country-set"
        local_results = {recordset_ref: self.env["res.country"].browse([])}
        with self.assertRaises(SafeToolExecutionError) as caught:
            self._execute_view_function("create_dataset_view", {
                "name": "Wrong dataset reference type",
                "view_type": "list",
                "result_ref": recordset_ref,
            }, local_results)
        self.assertEqual(caught.exception.error_type, "result_reference_type_mismatch")
        self.assertEqual(caught.exception.details["expected_reference_type"], "local_data_workspace_dataset")
        self.assertEqual(caught.exception.details["actual_reference_type"], "odoo_recordset")
        self.assertEqual(caught.exception.details["use_function"], "create_recordset_view")
        self.assertEqual(
            self.runtime._tool_error(caught.exception, tool_name="create_dataset_view")["type"],
            "result_reference_type_mismatch",
        )

    def test_dataset_order_by_contract_reports_nested_missing_and_type_errors(self):
        base = {"name": "Dataset sort contract", "view_type": "list", "result_ref": "dataset-ref"}
        with self.assertRaises(SafeToolExecutionError) as missing:
            self._execute_view_function("create_dataset_view", {**base, "order_by": [{"column": "name"}]})
        self.assertEqual(missing.exception.error_type, "missing_parameters")
        self.assertEqual(missing.exception.details["missing_parameters"], ["order_by[0].direction"])

        with self.assertRaises(SafeToolExecutionError) as wrong_type:
            self._execute_view_function("create_dataset_view", {**base, "order_by": "name asc"})
        self.assertEqual(wrong_type.exception.error_type, "invalid_parameter_type")
        self.assertEqual(wrong_type.exception.details["parameter"], "order_by")
