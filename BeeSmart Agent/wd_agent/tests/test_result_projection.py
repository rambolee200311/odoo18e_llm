import ast
from datetime import timedelta
import uuid
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase
from odoo.tests import tagged

from odoo.addons.wd_agent.models.agent_runtime import SafeToolExecutionError
from ..models import result_set as result_set_module


@tagged("cc01", "cc02")
class TestWdAgentResultProjection(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.cr.execute("""
            SELECT is_nullable FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = 'res_partner'
              AND column_name = 'autopost_bills'
        """)
        legacy_partner_column = cls.env.cr.fetchone()
        if legacy_partner_column and legacy_partner_column[0] == "NO":
            # Compatibility for this older shared test database only. The DDL
            # runs in the test transaction and is rolled back after the suite.
            cls.env.cr.execute("ALTER TABLE res_partner ALTER COLUMN autopost_bills SET DEFAULT 'ask'")
        cls.runtime = cls.env["wd.agent.runtime"]
        cls.headers = cls.env["wd.agent.result.set"]
        cls.rows = cls.env["wd.agent.result.row"]

    def _schema_column(self, key, label, column_type, slot, **values):
        return {
            "key": key,
            "label": label,
            "type": column_type,
            "slot": slot,
            "visible": True,
            "sortable": True,
            "searchable": True,
            **values,
        }

    def _make_float_result(self, values, run_key=None):
        run_key = run_key or uuid.uuid4().hex
        header = self.headers._create_internal(
            run_key=run_key,
            schema_json={
                "columns": [self._schema_column("amount", "Amount", "float", "float_01")],
                "order_by": [],
            },
        )
        self.headers._create_rows_internal(
            header.result_ref,
            [{"float_01": value} for value in values],
            run_key=run_key,
        )
        return header, run_key

    def test_local_projection_resolves_many2one_path_and_computes_values(self):
        country = self.env["res.country"].search([("currency_id", "!=", False)], limit=1)
        if not country:
            self.skipTest("A country with a currency is required for the relation projection test.")
        partner = self.env["res.partner"].create({
            "name": "CC-local-projection-partner",
            "country_id": country.id,
        })
        run_key = uuid.uuid4().hex
        result = self.runtime._search_records({
            "model": "res.country",
            "domain": [("id", "=", partner.id)],
            "result_mode": "local",
            "order": "name asc",
            "columns": [
                {"key": "partner_name", "label": "Partner", "type": "char", "source": "name"},
                {"key": "country", "label": "Country", "type": "char", "source": "country_id.name"},
                {"key": "currency", "label": "Currency", "type": "char", "source": "country_id.currency_id.name"},
                {"key": "country_display", "label": "Country Display", "type": "char", "source": "country_id"},
                {"key": "record_id", "label": "Record ID", "type": "integer", "source": "id"},
                {"key": "double_id", "label": "Double ID", "type": "integer", "expression": {
                    "op": "multiply", "left": {"column": "record_id"}, "right": {"constant": 2},
                }},
            ],
        }, {}, run_key=run_key)

        header = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
        row = self.rows.search([("result_set_id", "=", header.id)], limit=1)
        self.assertEqual(result["result_count"], 1)
        self.assertNotIn("records", result)
        self.assertNotIn("ids", result)
        self.assertEqual(row.char_01, partner.name)
        self.assertEqual(row.char_02, partner.country_id.name)
        self.assertEqual(row.char_03, partner.country_id.currency_id.name)
        self.assertEqual(row.char_04, partner.country_id.display_name)
        self.assertEqual(row.integer_05, partner.id)
        self.assertEqual(row.integer_06, partner.id * 2)

    def test_many2one_record_rule_denial_preserves_projection_context(self):
        country = self.env["res.country"].search([("currency_id", "!=", False)], limit=1)
        if not country:
            self.skipTest("A country with a currency is required for the relation access test.")

        suffix = uuid.uuid4().hex
        partner = self.env["res.partner"].create({
            "name": "CC02-Projection-Restricted-Partner-" + suffix,
            "country_id": country.id,
            "company_id": False,
        })
        restricted_group = self.env["res.groups"].create({
            "name": "CC02 Projection Record Rule " + suffix,
        })
        user = self.env["res.users"].create({
            "name": "CC02 Projection Record Rule User " + suffix,
            "login": "cc02-projection-" + suffix,
            "company_id": self.env.company.id,
            "company_ids": [Command.set([self.env.company.id])],
            "groups_id": [Command.set([
                self.env.ref("base.group_user").id,
                restricted_group.id,
            ])],
        })
        self.env["ir.rule"].create({
            "name": "CC02 deny one relation target " + suffix,
            "model_id": self.env["ir.model"]._get("res.country").id,
            "domain_force": "[('id', '!=', %d)]" % country.id,
            "groups": [Command.link(restricted_group.id)],
            "perm_read": True,
            "perm_create": False,
            "perm_write": False,
            "perm_unlink": False,
        })

        access_model = self.env["wd.agent.access"].sudo().with_context(active_test=False)
        for model_name in ("res.partner", "res.country"):
            model_record = self.env["ir.model"]._get(model_name)
            grant = access_model.search([("model_id", "=", model_record.id)], limit=1)
            values = {
                "model_id": model_record.id,
                "active": True,
                "perm_read": True,
                "perm_create": False,
                "perm_write": False,
                "perm_unlink": False,
            }
            if grant:
                grant.write(values)
            else:
                access_model.create(values)

        source_user_model = self.env["res.partner"].with_user(user)
        source_user_model.browse(partner.id).check_access("read")
        with self.assertRaises(AccessError):
            self.env["res.country"].with_user(user).browse(country.id).check_access("read")

        run_key = uuid.uuid4().hex
        with self.assertRaises(SafeToolExecutionError) as denied:
            self.runtime.with_user(user)._search_records({
                "model": "res.partner",
                "domain": [("id", "=", partner.id)],
                "result_mode": "local",
                "order": "id asc",
                "columns": [
                    {"key": "partner", "label": "Partner", "type": "char", "source": "name"},
                    {"key": "country", "label": "Country", "type": "char", "source": "country_id.name"},
                ],
            }, {}, run_key=run_key)

        self.assertEqual(denied.exception.error_type, "business_data_access_denied")
        self.assertEqual(denied.exception.permission_context, {
            "check_layer": "odoo_check_access",
            "model": "res.country",
            "field": "country_id",
            "operation": "read",
            "denial_reason": "AccessError",
            "condition": "the current user's Odoo check_access(operation) call denied the recordset",
            "source_model": "res.partner",
            "source_field": "country_id.name",
            "target_model": "res.country",
        })
        self.assertEqual(
            self.headers.sudo().search_count([("run_key", "=", run_key)]),
            0,
            "A denied relation projection must not retain a partial Dataset.",
        )

    def test_model_read_and_many2one_projection_allow_when_target_has_no_read_rules(self):
        country = self.env["res.country"].search([("currency_id", "!=", False)], limit=1)
        if not country:
            self.skipTest("A country with a currency is required for the no-rule access test.")
        country_model = self.env["ir.model"]._get("res.country")
        active_read_rules = self.env["ir.rule"].sudo().search([
            ("model_id", "=", country_model.id),
            ("active", "=", True),
            ("perm_read", "=", True),
        ])
        self.assertFalse(active_read_rules, "res.country must have no applicable Read Record Rules in this test environment.")

        suffix = uuid.uuid4().hex
        partner = self.env["res.partner"].create({
            "name": "CC02-Projection-No-Rule-Partner-" + suffix,
            "country_id": country.id,
            "company_id": False,
        })
        user = self.env["res.users"].create({
            "name": "CC02 Projection No Rule User " + suffix,
            "login": "cc02-projection-no-rule-" + suffix,
            "company_id": self.env.company.id,
            "company_ids": [Command.set([self.env.company.id])],
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })

        access_model = self.env["wd.agent.access"].sudo().with_context(active_test=False)
        for model_name in ("res.partner", "res.country"):
            model_record = self.env["ir.model"]._get(model_name)
            grant = access_model.search([("model_id", "=", model_record.id)], limit=1)
            values = {
                "model_id": model_record.id,
                "active": True,
                "perm_read": True,
                "perm_create": False,
                "perm_write": False,
                "perm_unlink": False,
            }
            if grant:
                grant.write(values)
            else:
                access_model.create(values)

        user_country_model = self.env["res.country"].with_user(user)
        user_country_model.check_access("read")
        sample = self.runtime.with_user(user)._search_records({
            "model": "res.country",
            "domain": [("id", "=", country.id)],
            "fields": ["name"],
            "result_mode": "sample",
            "limit": 10,
            "offset": 0,
        }, {}, run_key=uuid.uuid4().hex)
        self.assertEqual(sample["count"], 1)
        self.assertEqual(sample["records"][0]["name"], country.name)

        run_key = uuid.uuid4().hex
        projected = self.runtime.with_user(user)._search_records({
            "model": "res.partner",
            "domain": [("id", "=", partner.id)],
            "result_mode": "local",
            "order": "id asc",
            "columns": [
                {"key": "partner", "label": "Partner", "type": "char", "source": "name"},
                {"key": "country", "label": "Country", "type": "char", "source": "country_id.name"},
            ],
        }, {}, run_key=run_key)
        self.assertEqual(projected["result_count"], 1)
        header = self.headers.with_user(user)._get_header_internal(projected["result_ref"], run_key=run_key)
        result_row = self.rows.sudo().search([("result_set_id", "=", header.id)], limit=1)
        self.assertEqual(result_row.char_02, country.name)

    def test_complete_projection_uses_stable_pages_larger_than_one_batch(self):
        total = 1_105
        names = ["CC02-PAGE-%04d" % (index // 2) for index in range(total)]
        thread_model = self.env["ir.model"]._get("wd.agent.thread")
        thread_grant = self.env["wd.agent.access"].sudo().search(
            [("model_id", "=", thread_model.id)], limit=1,
        )
        if not thread_grant:
            thread_grant = self.env["wd.agent.access"].sudo().create({"model_id": thread_model.id})
        thread_grant.write({"active": True, "perm_read": True})
        source_records = self.env["wd.agent.thread"].create([{"name": name} for name in names])
        expected = source_records.sorted(lambda record: (record.name, record.id))
        run_key = uuid.uuid4().hex
        result = self.runtime._search_records({
            "model": "wd.agent.thread",
            "domain": [("name", "like", "CC02-PAGE-%")],
            "result_mode": "local",
            "order": "name asc",
            "columns": [
                {"key": "name", "label": "Name", "type": "char", "source": "name"},
                {"key": "source_id", "label": "Source ID", "type": "integer", "source": "id", "visible": False},
            ],
        }, {}, run_key=run_key)

        header = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
        rows = self.rows.search([("result_set_id", "=", header.id)], order="sequence asc")
        self.assertEqual(result["source_count"], total)
        self.assertEqual(result["result_count"], total)
        self.assertEqual(result["batch_count"], 3)
        self.assertEqual(len(rows), total)
        self.assertEqual(rows.mapped("char_01"), expected.mapped("name"))
        self.assertEqual(rows.mapped("integer_02"), expected.ids)
        self.assertNotIn("records", result)
        self.assertNotIn("ids", result)

    def test_transform_filters_calculates_sorts_and_preserves_null_and_input(self):
        header, run_key = self._make_float_result([None, 0.0, 3.5, 6.0])
        original_rows = self.rows.search([("result_set_id", "=", header.id)], order="sequence asc")
        before = original_rows.read(["float_01", "sequence"])

        result = self.runtime._transform_result({
            "result_ref": header.result_ref,
            "filter_domain": [("amount", ">", 0)],
            "calculations": [
                {"key": "double", "label": "Double", "type": "float", "expression": {
                    "op": "multiply", "left": {"column": "amount"}, "right": {"constant": 2},
                }},
                {"key": "half", "label": "Half", "type": "float", "expression": {
                    "op": "divide", "left": {"column": "amount"}, "right": {"constant": 2},
                }},
                {"key": "offset", "label": "Offset", "type": "float", "expression": {
                    "op": "add", "left": {"column": "amount"}, "right": {"constant": 1},
                }},
                {"key": "difference", "label": "Difference", "type": "float", "expression": {
                    "op": "subtract", "left": {"column": "amount"}, "right": {"constant": 1},
                }},
            ],
            "order_by": [{"column": "amount", "direction": "desc"}],
        }, run_key=run_key)

        output_header = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
        output_rows = self.rows.search([("result_set_id", "=", output_header.id)], order="sequence asc")
        self.assertNotEqual(output_header.id, header.id)
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(output_header.row_count, 2)
        self.assertEqual(output_rows.mapped("float_01"), [6.0, 3.5])
        self.assertEqual(output_rows.mapped("float_02"), [12.0, 7.0])
        self.assertEqual(output_rows.mapped("float_03"), [3.0, 1.75])
        self.assertEqual(output_rows.mapped("float_04"), [7.0, 4.5])
        self.assertEqual(output_rows.mapped("float_05"), [5.0, 2.5])
        self.assertEqual(original_rows.read(["float_01", "sequence"]), before)
        self.assertEqual(header.row_count, 4)
        self.assertEqual(result["batch_count"], 1)
        self.assertNotIn("records", result)
        self.assertNotIn("ids", result)

    def test_transform_null_propagates_and_zero_division_leaves_no_header(self):
        header, run_key = self._make_float_result([None, 0.0])
        output = self.runtime._transform_result({
            "result_ref": header.result_ref,
            "calculations": [{
                "key": "twice", "label": "Twice", "type": "float", "expression": {
                    "op": "multiply", "left": {"column": "amount"}, "right": {"constant": 2},
                },
            }],
        }, run_key=run_key)
        output_header = self.headers._get_header_internal(output["result_ref"], run_key=run_key)
        output_rows = self.rows.search([("result_set_id", "=", output_header.id)], order="sequence asc")
        output_rows.flush_recordset(["float_01", "float_02"])
        output_rows.invalidate_recordset(["float_01", "float_02"])
        reread = output_rows.read(["float_01", "float_02"])
        self.assertIs(reread[0]["float_01"], False)
        self.assertIs(reread[0]["float_02"], False)
        self.assertEqual(reread[1]["float_01"], 0.0)
        self.assertEqual(reread[1]["float_02"], 0.0)

        before_count = self.headers.search_count([])
        with self.assertRaises(SafeToolExecutionError) as caught:
            self.runtime._transform_result({
                "result_ref": header.result_ref,
                "calculations": [{
                    "key": "invalid", "label": "Invalid", "type": "float", "expression": {
                        "op": "divide", "left": {"column": "amount"}, "right": {"constant": 0},
                    },
                }],
            }, run_key=run_key)
        self.assertEqual(caught.exception.error_type, "division_by_zero")
        self.assertEqual(self.headers.search_count([]), before_count)

    def test_calculation_type_and_non_finite_errors_are_structured(self):
        header, run_key = self._make_float_result([5.0])
        before_count = self.headers.search_count([])
        with self.assertRaises(SafeToolExecutionError) as type_error:
            self.runtime._transform_result({
                "result_ref": header.result_ref,
                "calculations": [{
                    "key": "fraction", "label": "Fraction", "type": "integer", "expression": {
                        "op": "divide", "left": {"column": "amount"}, "right": {"constant": 2},
                    },
                }],
            }, run_key=run_key)
        self.assertEqual(type_error.exception.error_type, "calculation_type_mismatch")
        self.assertEqual(self.headers.search_count([]), before_count)

        with self.assertRaises(SafeToolExecutionError) as non_finite:
            self.runtime._transform_result({
                "result_ref": header.result_ref,
                "calculations": [{
                    "key": "overflow", "label": "Overflow", "type": "float", "expression": {
                        "op": "multiply", "left": {"constant": 1e308}, "right": {"constant": 1e308},
                    },
                }],
            }, run_key=run_key)
        self.assertEqual(non_finite.exception.error_type, "non_finite_result")
        self.assertEqual(self.headers.search_count([]), before_count)

        error_payload = self.runtime._tool_error(non_finite.exception, tool_name="transform_result")
        self.assertEqual(error_payload["type"], "non_finite_result")
        self.assertEqual(error_payload["details"], {"column": "overflow", "operator": "multiply"})
        self.assertNotIn("records", error_payload)

    def test_result_view_has_fixed_header_domain_custom_labels_and_resources(self):
        owner = self.env.ref("base.user_admin")
        run_key = uuid.uuid4().hex
        headers = self.headers.with_user(owner)
        header = headers._create_internal(run_key=run_key, schema_json={
            "columns": [
                self._schema_column("name", "显示名称", "char", "char_01"),
                self._schema_column("qty", "数量", "float", "float_02"),
            ],
            "order_by": [{"column": "qty", "direction": "desc"}],
        })
        headers._create_rows_internal(header.result_ref, [
            {"char_01": "CC02 view row", "float_02": 0.0},
        ], run_key=run_key)
        result = self.env["wd.agent.runtime"].with_user(owner)._execute_tool("create_dataset_view", {
            "name": "CC02 result view",
            "view_type": "list",
            "result_ref": header.result_ref,
            "fields": ["name", "qty"],
        }, [], [], None, {}, run_key=run_key)

        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        list_view = self.env["ir.ui.view"].sudo().browse(result["view_id"])
        search_view = self.env["ir.ui.view"].sudo().browse(result["search_view_id"])
        self.assertTrue(result["url"].startswith("/odoo/action-"))
        self.assertEqual(action.res_model, "wd.agent.result.row")
        self.assertEqual(action.view_id.id, list_view.id)
        self.assertEqual(ast.literal_eval(action.domain), [("result_set_id", "=", header.id)])
        self.assertEqual(action.search_view_id.id, search_view.id)
        self.assertIn('string="显示名称"', list_view.arch_db)
        self.assertIn('string="数量"', list_view.arch_db)
        self.assertIn("default_order=\"float_02 desc, sequence asc, id asc\"", list_view.arch_db)
        self.assertIn('name="char_01"', search_view.arch_db)
        self.assertIn('name="float_02"', search_view.arch_db)
        self.assertEqual(list_view.priority, 9999)
        self.assertEqual(search_view.priority, 9999)
        self.assertIn('create="false"', list_view.arch_db)
        self.assertIn('edit="false"', list_view.arch_db)
        self.assertIn('delete="false"', list_view.arch_db)
        resource_models = {item["model"] for item in header.resource_refs_json["resources"]}
        self.assertEqual(resource_models, {"ir.actions.act_window", "ir.ui.view"})
        self.assertEqual(len(header.resource_refs_json["resources"]), 3)

        second = self.env["wd.agent.runtime"].with_user(owner)._execute_tool("create_dataset_view", {
            "name": "CC02 result view second",
            "view_type": "list",
            "result_ref": header.result_ref,
            "fields": ["name"],
            "order_by": [{"column": "qty", "direction": "asc"}],
        }, [], [], None, {}, run_key=run_key)
        second_action = self.env["ir.actions.act_window"].sudo().browse(second["action_id"])
        self.assertNotEqual(action.id, second_action.id)
        self.assertEqual(ast.literal_eval(second_action.domain), [("result_set_id", "=", header.id)])
        self.assertEqual(len(header.resource_refs_json["resources"]), 6)

    def test_sample_query_and_tool_schemas_remain_compatible(self):
        partner = self.env["res.partner"].search([], limit=1)
        self.assertTrue(partner)
        sample = self.runtime._search_records({
            "model": "res.partner",
            "domain": [("id", "=", partner.id)],
            "fields": ["name"],
            "limit": 1,
            "offset": 0,
            "result_mode": "sample",
        })
        self.assertEqual(sample["returned"], 1)
        self.assertEqual(sample["records"][0]["name"], partner.name)

        definitions = {tool.get("name"): tool for tool in self.runtime._tool_definitions(include_ci=False)}
        self.assertIn("transform_result", definitions)
        self.assertNotIn("export_records", definitions)
        self.assertEqual(
            {name for name in definitions if name.startswith("create_")},
            {"create_dataset_view"},
        )
        self.assertNotIn("create_view", definitions)
        self.assertNotIn("create_model_view", definitions)
        self.assertNotIn("create_recordset_view", definitions)
        dataset_view = definitions["create_dataset_view"]["parameters"]
        self.assertEqual(set(dataset_view["required"]), {"name", "view_type", "result_ref"})
        self.assertEqual(dataset_view["properties"]["result_ref"]["type"], "string")
        self.assertNotIn("result_refs", dataset_view["properties"])
        self.assertIn("fields", dataset_view["properties"])
        self.assertIn("order_by", dataset_view["properties"])
        search_records = definitions["search_records"]["parameters"]["properties"]
        self.assertIn("columns", search_records)
        self.assertIn("order_by", search_records)
        self.assertNotIn("result_field", search_records)
        self.assertNotIn("join", definitions["transform_result"]["parameters"]["properties"])

    def test_materialization_failure_logs_redacted_exception_phase_and_batch_position(self):
        partner = self.env["res.partner"].create({"name": "CC-materialization-log-partner"})
        run_key = uuid.uuid4().hex
        headers_before = self.headers.sudo().search_count([("run_key", "=", run_key)])

        with patch("odoo.addons.wd_agent.models.agent_runtime.log_runtime_event") as log_event:
            with patch.object(
                type(self.headers),
                "_create_rows_internal",
                side_effect=RuntimeError("password=secret-value\nSTATEMENT: SELECT * FROM res_partner WHERE name='Private Person'"),
            ):
                with self.assertRaises(SafeToolExecutionError) as caught:
                    self.runtime._search_records({
                        "model": "res.partner",
                        "domain": [("id", "=", partner.id)],
                        "result_mode": "local",
                        "order": "id asc",
                        "columns": [{"key": "name", "label": "Name", "type": "char", "source": "name"}],
                    }, {}, run_key=run_key)

        self.assertEqual(caught.exception.error_type, "result_materialization_failed")
        event = log_event.call_args.args[1]
        self.assertEqual(event["event"], "result_materialization_failed")
        self.assertEqual(event["phase"], "persist_result_batch")
        self.assertEqual(event["batch_index"], 1)
        self.assertEqual(event["offset"], 0)
        self.assertEqual(event["exception_type"], "RuntimeError")
        # The structured event intentionally omits exception text altogether;
        # only safe type and stack-frame metadata are logged.
        self.assertNotIn("exception_message", event)
        self.assertNotIn("secret-value", repr(event))
        self.assertNotIn("Private Person", repr(event))
        self.assertNotIn("SELECT *", repr(event))
        self.assertTrue(event["traceback"])
        self.assertTrue(all({"file", "line", "function"}.issubset(frame) for frame in event["traceback"]))
        self.assertEqual(self.headers.sudo().search_count([("run_key", "=", run_key)]), headers_before)

    def test_references_are_current_user_and_run_scoped(self):
        header, run_key = self._make_float_result([1.0])
        with self.assertRaises(SafeToolExecutionError) as caught:
            self.runtime._transform_result({"result_ref": header.result_ref}, run_key=uuid.uuid4().hex)
        self.assertEqual(caught.exception.error_type, "resource_access_denied")
        with self.assertRaises(SafeToolExecutionError) as view_error:
            self.runtime._create_view_from_tool({
                "name": "Unavailable result reference",
                "view_type": "list",
                "result_ref": header.result_ref,
            }, {}, run_key=uuid.uuid4().hex)
        self.assertEqual(view_error.exception.error_type, "resource_access_denied")

        header.sudo().write({"expires_at": fields.Datetime.now() - timedelta(seconds=1)})
        with patch.object(result_set_module._logger, "info") as expired_log:
            with self.assertRaises(SafeToolExecutionError) as expired_error:
                self.runtime._transform_result({"result_ref": header.result_ref}, run_key=run_key)
        self.assertEqual(expired_error.exception.error_type, "stale_resource")
        expired_log.assert_called_once()
        self.assertIn("WD_AGENT_RESOURCE_EXPIRED", expired_log.call_args.args[0])

        with self.assertRaises(SafeToolExecutionError) as view_error:
            self.runtime._create_view_from_tool({
                "name": "Expired result reference",
                "view_type": "list",
                "result_ref": header.result_ref,
            }, {}, run_key=run_key)
        self.assertEqual(view_error.exception.error_type, "stale_resource")

        with self.assertRaises(SafeToolExecutionError) as recordset_error:
            self.runtime._execute_tool("create_recordset_view", {
                "name": "Expired result reference",
                "view_type": "list",
                "model": "res.partner",
                "domain": [],
                "fields": ["name"],
                "order": "id asc",
                "result_refs": [header.result_ref],
            }, [], [], None, {}, run_key=run_key)
        self.assertEqual(recordset_error.exception.error_type, "unsupported_result_view_source")

        with self.assertRaises(SafeToolExecutionError) as script_error:
            self.env["wd.agent.local.script.executor"].execute(
                [header.result_ref], "pass", run_key=run_key,
            )
        self.assertEqual(script_error.exception.error_type, "stale_resource")

    def test_invalid_projection_schema_and_unsupported_fanout_fail_cleanly(self):
        with self.assertRaises(SafeToolExecutionError) as invalid_model:
            self.runtime._search_records({
                "model": "wd.agent.model.does.not.exist",
                "domain": [],
                "result_mode": "local",
            }, {}, run_key=uuid.uuid4().hex)
        self.assertEqual(invalid_model.exception.error_type, "invalid_model")

        with self.assertRaises(SafeToolExecutionError) as fanout:
            self.runtime._search_records({
                "model": "res.partner",
                "domain": [],
                "result_mode": "local",
                "order": "id asc",
                "columns": [{"key": "children", "label": "Children", "type": "char", "source": "child_ids.name"}],
            }, {}, run_key=uuid.uuid4().hex)
        self.assertEqual(fanout.exception.error_type, "unsupported_relation_fanout")

        with self.assertRaises(SafeToolExecutionError) as over_capacity:
            self.runtime._prepare_projection_columns(self.env["res.partner"], [
                {"key": "field_%02d" % index, "label": "Field %02d" % index, "type": "char", "source": "name"}
                for index in range(33)
            ])
        self.assertEqual(over_capacity.exception.error_type, "column_capacity_exceeded")

    def test_sample_results_cannot_be_promoted_to_complete_dataset_views(self):
        sample = self.runtime._search_records({
            "model": "res.partner", "domain": [], "fields": ["name"],
            "limit": 1, "offset": 0, "result_mode": "sample",
        })
        self.assertIn("records", sample)
        self.assertNotIn("result_ref", sample)
        views_before = self.env["ir.ui.view"].sudo().search_count([])
        with self.assertRaises(SafeToolExecutionError) as caught:
            self.runtime._execute_tool("create_dataset_view", {
                "name": "Sample must not become a complete result",
                "view_type": "list",
                "result_ref": sample.get("result_ref"),
            }, [], [], None, {}, run_key=uuid.uuid4().hex)
        self.assertEqual(caught.exception.error_type, "invalid_parameter_type")
        self.assertEqual(self.env["ir.ui.view"].sudo().search_count([]), views_before)

