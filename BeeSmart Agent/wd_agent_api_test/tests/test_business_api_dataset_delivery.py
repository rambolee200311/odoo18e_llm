import json
import uuid

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.wd_agent.models.view_generator_utils import AgentInternalAccessError
from odoo.addons.wd_agent.models.business_api_registry_model import _dataset_columns_from_schema


@tagged("post_install", "-at_install", "bapi_dataset")
class TestBusinessAPIDatasetDelivery(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref("base.user_admin")

    def setUp(self):
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_param(
            "wd_agent.local_data_workspace_enabled", "True",
        )

    def _make_dataset_api(self):
        registry = self.env["wd.agent.api.registry"].with_user(self.admin)
        api = registry.create({
            "api_code": "test.dataset_" + uuid.uuid4().hex,
            "name": "Test Dataset API",
            "description": "Return deterministic nested test rows.",
            "usage_instructions": "Use only as a test fixture.",
            "model_name": "wd.agent.api.test.state",
            "method_name": "_agent_api_test_dataset",
            "parameters_schema": json.dumps({
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
                "additionalProperties": False,
            }),
            "output_schema": json.dumps({
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "sku": {"type": "string"},
                                "qty": {"type": "number"},
                                "detail": {
                                    "type": "object",
                                    "properties": {"ok": {"type": "boolean"}},
                                    "required": ["ok"],
                                    "additionalProperties": False,
                                },
                            },
                            "required": ["sku", "qty", "detail"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["query", "items"],
                "additionalProperties": False,
            }),
        })
        api.write({
            "result_delivery_mode": "dataset",
            "result_items_pointer": "/items",
        })
        api.action_enable()
        return api

    def test_dataset_delivery_keeps_rows_local_and_rechecks_enabled_api(self):
        api = self._make_dataset_api()
        run_key = "bapi-dataset-" + uuid.uuid4().hex
        result = self.env["wd.agent.runtime"].with_user(self.admin)._execute_tool(
            api.function_name,
            {"name": "inventory-a"},
            [], [], None, {}, run_key,
        )

        encoded_result = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("ROW-SECRET-A", encoded_result)
        self.assertNotIn("ROW-SECRET-B", encoded_result)
        self.assertEqual(result["delivery"], "local_data_workspace")
        self.assertEqual(result["source"]["api_code"], api.api_code)
        self.assertEqual(result["source"]["query"], {"name": "inventory-a"})
        self.assertEqual(result["row_count"], 2)
        self.assertEqual([column["key"] for column in result["schema"]], ["sku", "qty", "detail_ok"])

        result_sets = self.env["wd.agent.result.set"].with_user(self.admin)
        header = result_sets._get_header_internal(result["result_ref"], run_key=run_key)
        manifest = header.sudo().authorization_manifest_json
        self.assertEqual(manifest["version"], 2)
        self.assertEqual(manifest["kind"], "business_api")
        self.assertEqual(manifest["business_api_scopes"][0]["api_code"], api.api_code)
        self.assertEqual(manifest["business_api_scopes"][0]["arguments"], {"name": "inventory-a"})
        self.assertEqual(len(manifest["business_api_scopes"][0]["scope_digest"]), 64)

        stored_rows = self.env["wd.agent.result.row"].with_user(self.admin).search(
            [("result_set_id", "=", header.id)], order="sequence asc",
        )
        self.assertEqual([row.char_01 for row in stored_rows], ["ROW-SECRET-A", "ROW-SECRET-B"])
        self.assertEqual([row.float_02 for row in stored_rows], [2.5, 0.0])
        self.assertEqual([row.boolean_03 for row in stored_rows], [True, False])

        merged = result_sets._merge_authorization_manifests([manifest])
        self.assertEqual(merged["version"], 2)
        self.assertEqual(merged["kind"], "derived")
        self.assertEqual(len(merged["business_api_scopes"]), 1)

        api.action_disable()
        with self.assertRaises(AgentInternalAccessError):
            result_sets._get_header_internal(result["result_ref"], run_key=run_key)

    def test_business_api_dataset_can_be_computed_by_the_local_worker(self):
        api = self._make_dataset_api()
        run_key = "bapi-dataset-worker-" + uuid.uuid4().hex
        delivered = self.env["wd.agent.runtime"].with_user(self.admin)._execute_tool(
            api.function_name,
            {"name": "inventory-worker"},
            [], [], None, {}, run_key,
        )
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("wd_agent.worker_podman_binary", "/usr/bin/podman")
        params.set_param("wd_agent.worker_image", "localhost/wd-agent-worker:ipcc03-l2-probe")
        script = """
rows = list(dataset_rows(result_refs[0]))
start_result([
    {"key": "sku", "label": "SKU", "type": "char"},
    {"key": "total_qty", "label": "Total Quantity", "type": "float"},
])
write_rows({"sku": row["sku"], "total_qty": row["qty"]} for row in rows)
finish_result()
"""
        result = self.env["wd.agent.local.script.executor"].with_user(self.admin).execute(
            [delivered["result_ref"]], script, run_key=run_key,
        )
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["dataset_rows_read"], 2)
        derived = self.env["wd.agent.result.set"].with_user(self.admin)._get_header_internal(
            result["result_ref"], run_key=run_key,
        )
        derived_rows = self.env["wd.agent.result.row"].with_user(self.admin).search(
            [("result_set_id", "=", derived.id)], order="sequence asc",
        )
        self.assertEqual(derived_rows.mapped("char_01"), ["ROW-SECRET-A", "ROW-SECRET-B"])
        self.assertEqual(derived_rows.mapped("float_02"), [2.5, 0.0])
        self.assertEqual(derived.authorization_manifest_json["kind"], "derived")
        self.assertEqual(len(derived.authorization_manifest_json["business_api_scopes"]), 1)

    def test_only_dataset_mode_requires_items_pointer_and_reauthorization_hook(self):
        registry = self.env["wd.agent.api.registry"].with_user(self.admin)
        direct = registry.create({
            "api_code": "test.direct_" + uuid.uuid4().hex,
            "name": "Direct fixture", "description": "Direct mode.",
            "usage_instructions": "Return JSON.",
            "model_name": "wd.agent.api.test.state",
            "method_name": "_agent_api_test_alternative",
            "parameters_schema": json.dumps({
                "type": "object", "properties": {"name": {"type": "string"}},
                "required": ["name"], "additionalProperties": False,
            }),
            "output_schema": json.dumps({"type": "object"}),
        })
        self.assertEqual(direct.result_delivery_mode, "direct")
        self.assertFalse(direct.result_items_pointer)
        with self.assertRaises(ValidationError):
            direct.write({"result_delivery_mode": "dataset", "result_items_pointer": "/items"})

        with self.assertRaises(AccessError):
            self.env["wd.agent.result.set"]._create_business_api_dataset_internal(
                scope={}, columns=[], rows=[], run_key="forged", summary={},
            )

    def test_nullable_nested_objects_and_empty_many2one_ids_are_projectable(self):
        schema = {
            "type": "object",
            "properties": {
                "rows": {
                    "type": "array",
                    "items": {"$ref": "#/$defs/row"},
                },
            },
            "$defs": {
                "row": {
                    "type": "object",
                    "properties": {
                        "lot_serial": {
                            "anyOf": [
                                {"$ref": "#/$defs/lot"},
                                {"type": "null"},
                            ],
                        },
                        "quantity": {"type": "number"},
                        "is_negative": {"type": "boolean"},
                    },
                },
                "lot": {
                    "type": "object",
                    "properties": {
                        "id": {
                            "anyOf": [
                                {"type": "integer"},
                                {"const": False},
                            ],
                        },
                        "name": {"type": "string"},
                    },
                },
            },
        }
        columns = _dataset_columns_from_schema(schema, "/rows")
        by_key = {column["key"]: column for column in columns}
        self.assertEqual(by_key["lot_serial_id"]["type"], "integer")
        self.assertTrue(by_key["lot_serial_id"]["nullable"])
        self.assertTrue(by_key["lot_serial_id"]["false_as_null"])
        self.assertTrue(by_key["lot_serial_name"]["nullable"])
        self.assertFalse(by_key["is_negative"]["nullable"])
