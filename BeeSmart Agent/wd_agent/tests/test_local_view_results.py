import ast
import uuid

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestWdAgentLocalViewResults(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.runtime = cls.env["wd.agent.runtime"]

    def test_local_search_has_no_fixed_cap_and_returns_only_reference_metadata(self):
        candidates = self.env["res.partner"].create([
            {"name": "CC-local-result-cap-%03d" % index}
            for index in range(101)
        ])
        self.assertEqual(len(candidates), 101)
        local_results = {}

        result = self.runtime._search_records({
            "model": "res.partner",
            "domain": [("id", "in", candidates.ids)],
            "result_mode": "local",
        }, local_results)

        self.assertEqual(result["model"], "res.partner")
        self.assertEqual(result["source_count"], 101)
        self.assertEqual(result["result_count"], 101)
        self.assertEqual(set(result), {"result_ref", "model", "source_count", "result_count"})
        self.assertNotIn("records", result)
        self.assertNotIn("ids", result)
        self.assertEqual(len(local_results[result["result_ref"]]), 101)

    def test_relation_projection_and_multiple_refs_are_merged_deduplicated_locally(self):
        country = self.env["res.country"].search([], limit=1)
        self.assertTrue(country, "Base country records are required for the relation test.")
        partner = self.env["res.partner"].create({
            "name": "CC-recordset-merge-partner",
            "country_id": country.id,
        })
        country = partner.country_id
        local_results = {}
        projected = self.runtime._search_records({
            "model": "res.partner",
            "domain": [("id", "=", partner.id)],
            "result_mode": "local",
            "result_field": "country_id",
        }, local_results)
        direct = self.runtime._search_records({
            "model": "res.country",
            "domain": [("id", "=", country.id)],
            "result_mode": "local",
        }, local_results)

        self.assertEqual(projected["model"], "res.country")
        self.assertEqual(projected["result_count"], 1)
        view = self.runtime._execute_tool("create_recordset_view", {
            "name": "Local result test",
            "view_type": "list",
            "model": "res.country",
            "result_refs": [projected["result_ref"], direct["result_ref"]],
            "domain": [("id", "=", country.id)],
            "fields": ["name"],
            "order": "name asc",
        }, [], [], None, local_results)

        self.assertEqual(view["record_count"], 1)
        self.assertNotIn("records", view)
        self.assertNotIn("ids", view)
        action = self.env["ir.actions.act_window"].sudo().browse(view["action_id"])
        self.assertEqual(ast.literal_eval(action.domain), [("id", "in", [country.id])])

    def test_recordset_view_requires_recordset_references_and_reports_dataset_reference_type(self):
        run_key = uuid.uuid4().hex
        header = self.env["wd.agent.result.set"]._create_internal(run_key=run_key)
        with self.assertRaises(ValidationError) as caught:
            self.runtime._execute_tool("create_recordset_view", {
                "name": "Wrong reference type",
                "view_type": "list",
                "model": "res.partner",
                "domain": [],
                "fields": ["name"],
                "order": "name asc",
                "result_refs": [header.result_ref],
            }, [], [], None, {}, run_key=run_key)

        error = caught.exception
        self.assertEqual(error.error_type, "result_reference_type_mismatch")
        self.assertEqual(error.details["expected_reference_type"], "odoo_recordset")
        self.assertEqual(error.details["actual_reference_type"], "local_data_workspace_dataset")
        self.assertEqual(error.details["use_function"], "create_dataset_view")

    def test_result_references_are_scoped_to_the_current_execution(self):
        with self.assertRaises(ValidationError):
            self.runtime._create_view_from_tool({
                "name": "Unavailable local result",
                "view_type": "list",
                "model": "res.partner",
                "result_refs": [uuid.uuid4().hex],
                "domain": [],
                "fields": ["name"],
                "order": "name asc",
            }, {})

