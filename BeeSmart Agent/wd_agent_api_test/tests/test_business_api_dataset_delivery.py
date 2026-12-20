import json
import uuid
from unittest.mock import patch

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

        # A single ORM row-read batch authorizes each eligible Header once,
        # independently of how many rows in that batch point to it.
        additional_rows = [{
            "char_01": f"ROW-{index}", "float_02": float(index), "boolean_03": bool(index % 2),
        } for index in range(100)]
        self.env["wd.agent.result.set"].with_user(self.admin)._create_rows_internal(
            header.result_ref, additional_rows, run_key=run_key,
        )
        all_row_ids = self.env["wd.agent.result.row"].sudo().search(
            [("result_set_id", "=", header.id)], order="sequence asc",
        ).ids
        rows_to_read = self.env["wd.agent.result.row"].with_user(self.admin).browse(all_row_ids)
        result_set_model = self.env["wd.agent.result.set"].with_user(self.admin)
        self.assertEqual(
            rows_to_read._candidate_header_ids_from_domain([("result_set_id", "=", header.id)]),
            {header.id},
        )
        self.assertIsNone(rows_to_read._candidate_header_ids_from_domain([
            "|", ("result_set_id", "=", header.id), ("owner_id", "=", self.admin.id),
        ]))
        original_check = result_set_model._check_source_authorization
        authorization_checks = []

        def counted_check(recordset, checked_header, _fresh=False, _force_fresh=False):
            # The public entry delegates into a fresh cursor, where the same
            # method runs with _fresh=True. Count the actual authorization
            # evaluation, not both Python frames around that single check.
            if _fresh:
                authorization_checks.append(checked_header.id)
            return original_check(checked_header, _fresh=_fresh, _force_fresh=_force_fresh)

        with patch.object(type(result_set_model), "_check_source_authorization", new=counted_check):
            values = rows_to_read.read(["char_01"])
        self.assertEqual(len(values), 102)
        self.assertEqual(values[:2][0]["char_01"], "ROW-SECRET-A")
        self.assertEqual(values[:2][1]["char_01"], "ROW-SECRET-B")
        self.assertEqual(authorization_checks, [header.id])

        # One UI page is a composite web_search_read call (search_fetch,
        # web_read and sometimes search_count). It rechecks the Header once
        # for the whole page, while a controller that already authorized the
        # Agent Action can pass that decision through only for this call.
        authorization_checks.clear()
        page_specification = {"char_01": {}, "float_02": {}, "boolean_03": {}}
        with patch.object(type(result_set_model), "_check_source_authorization", new=counted_check):
            page = rows_to_read.web_search_read(
                [("result_set_id", "=", header.id)], page_specification, limit=50,
                order="sequence asc, id asc",
            )
        self.assertEqual(len(page["records"]), 50)
        self.assertEqual(authorization_checks, [header.id])

        authorization_checks.clear()
        with patch.object(type(result_set_model), "_check_source_authorization", new=counted_check):
            result_set_model._check_source_authorization(header)
            authorization_checks.clear()
            with rows_to_read._within_authorized_header_operation({header.id}):
                page = rows_to_read.web_search_read(
                    [("result_set_id", "=", header.id)], page_specification, limit=50,
                    order="sequence asc, id asc",
                )
        self.assertEqual(len(page["records"]), 50)
        self.assertEqual(authorization_checks, [])

        runtime = self.env["wd.agent.runtime"].with_user(self.admin)
        checks_during_transform = []
        original_transform_check = result_set_model._check_source_authorization

        def counted_transform_check(recordset, checked_header, _fresh=False, _force_fresh=False):
            if _fresh:
                checks_during_transform.append(checked_header.id)
            return original_transform_check(checked_header, _fresh=_fresh, _force_fresh=_force_fresh)

        with patch.object(
            type(result_set_model), "_check_source_authorization", new=counted_transform_check,
        ):
            transformed = runtime._transform_result({"result_ref": result["result_ref"]}, run_key=run_key)
        self.assertEqual(transformed["row_count"], 102)
        self.assertEqual(transformed["batch_count"], 1)
        # One source-scope check for search_count and one for this page search;
        # the internal read of those exact, already-authorized row IDs must
        # not trigger a duplicate full-source scan.
        self.assertEqual(checks_during_transform.count(header.id), 2)
        derived_header = result_sets._get_header_internal(transformed["result_ref"], run_key=run_key)
        derived_rows = self.env["wd.agent.result.row"].with_user(self.admin).search(
            [("result_set_id", "=", derived_header.id)], order="sequence asc",
        )
        self.assertEqual(len(derived_rows), 102)

        merged = result_sets._merge_authorization_manifests([manifest])
        self.assertEqual(merged["version"], 2)
        self.assertEqual(merged["kind"], "derived")
        self.assertEqual(len(merged["business_api_scopes"]), 1)

        api.action_disable()
        with self.assertRaises(AgentInternalAccessError):
            result_sets._get_header_internal(result["result_ref"], run_key=run_key)
        with self.assertRaises(AgentInternalAccessError):
            result_sets._get_header_internal(transformed["result_ref"], run_key=run_key)
        with self.assertRaises(AgentInternalAccessError):
            stored_rows.read(["char_01"])
        with self.assertRaises(AgentInternalAccessError):
            derived_rows.read(["char_01"])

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
