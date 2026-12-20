import json
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import MagicMock, patch

from odoo import SUPERUSER_ID, Command, api
from odoo.exceptions import AccessError, ValidationError
from odoo.modules.registry import Registry
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.wd_agent.models.agent_access import AgentObjectAccessError
from odoo.addons.wd_agent.models.business_api_registry import BusinessAPIError


@tagged("post_install", "-at_install", "bapi_reg")
class TestBusinessAPIRegistry(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref("base.user_admin")
        cls.api_registry = cls.env["wd.agent.api.registry"].with_user(cls.admin)
        cls.runtime = cls.env["wd.agent.runtime"].with_user(cls.admin)
        cls.access = cls.env["wd.agent.access"].sudo()
        cls.group_user = cls.env.ref("base.group_user")

    def setUp(self):
        super().setUp()
        self._usage_run_ids = set()

    def tearDown(self):
        if self._usage_run_ids:
            with Registry(self.env.cr.dbname).cursor() as cleanup_cr:
                cleanup_env = api.Environment(cleanup_cr, SUPERUSER_ID, {})
                cleanup_env["wd.agent.usage.run"].search([
                    ("run_id", "in", list(self._usage_run_ids)),
                ]).unlink()
                cleanup_cr.commit()
        super().tearDown()

    def _make_api(self, method, *, name="Test API", description="A safe test API.",
                  input_schema=None, output_schema=None, usage="Use this API for a test.", enable=False,
                  api_code=None):
        api_code = api_code or ("test.t" + uuid4().hex)
        if input_schema is None:
            input_schema = ({
                "type": "object", "properties": {"name": {"type": "string"}},
                "required": ["name"], "additionalProperties": False,
            } if method.endswith("_alternative") or method == "_agent_api_lookup_address" else {
                "type": "object", "properties": {}, "required": [], "additionalProperties": False,
            })
        row = self.api_registry.create({
            "api_code": api_code,
            "name": name,
            "description": description,
            "model_name": "wd.agent.api.test.state" if method.startswith("_agent_api_test_") else "res.partner",
            "method_name": method,
            "parameters_schema": json.dumps(input_schema),
            "output_schema": json.dumps(output_schema or {"type": "object"}),
            "usage_instructions": usage,
        })
        if enable:
            row.action_enable()
        return row

    def _execute(self, row, arguments, *, user=None):
        return self.runtime.with_user(user or self.admin)._execute_tool(
            row.function_name, arguments, [], [], None, {}, "bapi-reg-test-run",
        )

    def _grant_registry_object_access(self):
        model = self.env["ir.model"]._get("wd.agent.api.registry")
        grant = self.access.search([("model_id", "=", model.id)], limit=1)
        values = {
            "model_id": model.id, "perm_read": True, "perm_create": True,
            "perm_write": True, "perm_unlink": True, "active": True,
        }
        if grant:
            grant.write(values)
        else:
            self.access.create(values)

    def test_method_picker_lists_and_validates_trusted_methods(self):
        api = self._make_api("_agent_api_test_alternative")
        wizard = self.env["wd.agent.api.method.wizard"].with_user(self.admin).create({
            "registry_id": api.id,
            "method_name": "_agent_api_test_alternative",
        })
        self.assertIn("_agent_api_test_alternative", wizard.available_methods.splitlines())
        wizard.write({"method_name": "_agent_api_untrusted"})
        with self.assertRaises(ValidationError):
            wizard.action_apply()
        wizard.write({"method_name": "_agent_api_test_alternative"})
        wizard.action_apply()
        self.assertEqual(api.method_name, "_agent_api_test_alternative")
        view = self.env.ref("wd_agent.view_wd_agent_api_method_wizard_form")
        self.assertIn("available_methods", view.arch_db)

    def test_api_code_default_deny_and_immutable_contract_fields(self):
        row = self._make_api("_agent_api_test_alternative")
        self.assertFalse(row.enabled)
        with self.assertRaises(AccessError):
            row.copy()
        with self.assertRaises(AccessError):
            row.unlink()
        row.action_enable()
        self.assertTrue(row.enabled)
        row.write({"description": "Updated business use description.", "usage_instructions": "Updated steps."})
        self.assertTrue(row.enabled, "Description and Usage changes are not execution-contract changes.")
        row.write({"output_schema": json.dumps({"type": "array", "items": {"type": "string"}})})
        self.assertFalse(row.enabled, "Output Schema changes revoke the current enablement.")
        with self.assertRaises(AccessError):
            row.write({"api_code": "test.changed"})

    def test_code_and_generated_function_name_are_unique_and_bounded(self):
        first = self._make_api("_agent_api_test_alternative", api_code="test.route_api")
        self.assertEqual(first.function_name, "business_api__" + first.api_code.replace(".", "_"))
        with self.assertRaises(ValidationError):
            self._make_api("_agent_api_test_alternative", api_code=first.api_code)
        with self.assertRaises(ValidationError):
            self.api_registry.create({
                "api_code": "test.route.api",
                "model_name": "wd.agent.api.test.state",
                "method_name": "_agent_api_test_alternative",
                "name": "collision", "description": "Collision", "usage_instructions": "Call.",
            })
        with self.assertRaises(ValidationError):
            self.api_registry.create({
                "api_code": "test." + ("a" * 60),
                "model_name": first.model_name,
                "method_name": first.method_name,
                "name": "too long", "description": "Too long", "usage_instructions": "Call.",
            })

    def test_provider_addon_name_must_follow_installed_module_identifier_rules(self):
        def valid_provider_method():
            return None

        def invalid_provider_method():
            return None

        valid_provider_method.__module__ = "odoo.addons.wd_agent_api_test.models.api"
        invalid_provider_method.__module__ = "odoo.addons.WD-Agent-Test.models.api"
        self.assertEqual(self.api_registry._provider_for_method(valid_provider_method), "wd_agent_api_test")
        self.assertFalse(self.api_registry._provider_for_method(invalid_provider_method))
        self.assertTrue(self.env["ir.module.module"].sudo().search_count([
            ("name", "=", "wd_agent_api_test"), ("state", "=", "installed"),
        ]))

    def test_one_trusted_method_can_have_independent_api_codes(self):
        first = self._make_api("_agent_api_test_alternative", api_code="test.invoice_lookup")
        second = self._make_api("_agent_api_test_alternative", api_code="test.invoice_summary")
        self.assertEqual(first.model_name, second.model_name)
        self.assertEqual(first.method_name, second.method_name)
        self.assertNotEqual(first.function_name, second.function_name)
        self.assertFalse(first.enabled)
        self.assertFalse(second.enabled)
        first.action_enable()
        self.assertTrue(first.enabled)
        self.assertFalse(second.enabled)

    def _run_fake_api_call(self, row, arguments):
        from odoo.addons.wd_agent.models.agent_runtime import WdAgentRuntime

        thread = self.env["wd.agent.thread"].with_user(self.admin).create({"name": "Business API log test"})
        message = self.env["wd.agent.message"].with_user(self.admin).create({
            "thread_id": thread.id, "role": "user", "body": "Run a synthetic API call.",
        })
        self.env["ir.config_parameter"].sudo().set_param("wd_agent.openai_api_key", "mock-api-key")
        self.env["ir.config_parameter"].sudo().set_param("wd_agent.model_id", "mock-model")
        call = SimpleNamespace(
            type="function_call", name=row.function_name,
            arguments=json.dumps(arguments), call_id="call-business-api-log-test",
        )
        responses = [
            SimpleNamespace(id="response-api-call", output=[call], usage=None),
            SimpleNamespace(id="response-api-final", output=[], usage=None),
        ]

        class FakeClient:
            conversations = SimpleNamespace(create=lambda: SimpleNamespace(id="conversation-api-log-test"))
            files = SimpleNamespace(delete=lambda _file_id: None)

        def fake_stream(_runtime, _client, **_kwargs):
            if False:
                yield None
            response = responses.pop(0)
            ledger = _runtime.env["wd.agent.usage.ledger"]
            ledger.start_response(_kwargs["run_id"], _kwargs["request_seq"], _kwargs["model"])
            ledger.finish_response(
                _kwargs["run_id"], _kwargs["request_seq"],
                response_status="completed", response_id=response.id,
                actual_model=_kwargs["model"], elapsed_ms=1,
                function_call_count=sum(item.type == "function_call" for item in response.output),
            )
            return response

        logged_events = []
        runtime_module = __import__("odoo.addons.wd_agent.models.agent_runtime", fromlist=["log_runtime_event"])
        with patch("openai.OpenAI", return_value=FakeClient()), \
             patch.object(WdAgentRuntime, "_stream_response", new=fake_stream), \
             patch.object(WdAgentRuntime, "_download_output_files", return_value=[]), \
             patch.object(runtime_module, "log_runtime_event", side_effect=lambda _logger, event: logged_events.append(event) or True):
            events = list(self.runtime.run_turn(thread, message))
        self.assertTrue(any(kind == "complete" for kind, _value in events))
        self._usage_run_ids.update(
            event["run_id"] for event in logged_events
            if event.get("event") == "task_started" and event.get("run_id")
        )
        return logged_events

    def test_run_function_call_logs_trace_identity_and_redacted_shapes(self):
        row = self._make_api("_agent_api_test_alternative", enable=True)
        success_logs = self._run_fake_api_call(row, {"name": "Sensitive Customer Name"})
        success = next(event for event in success_logs if event.get("event") == "function_call_completed")
        self.assertEqual(success["user_id"], self.admin.id)
        self.assertEqual(success["api_code"], row.api_code)
        self.assertEqual(success["tool_name"], row.function_name)
        self.assertEqual(success["arguments"]["parameter_names"], ["name"])
        self.assertEqual(success["arguments"]["value_types"], {"name": "str"})
        self.assertEqual(success["result"]["field_names"], ["query", "result_source"])
        self.assertGreaterEqual(success["tool_elapsed_ms"], 0)
        self.assertNotIn("Sensitive Customer Name", json.dumps(success))

        row.action_disable()
        runtime_module = __import__("odoo.addons.wd_agent.models.agent_runtime", fromlist=["log_runtime_event"])
        with self.assertLogs(runtime_module.__name__, level="ERROR") as captured:
            self._run_fake_api_call(row, {"name": "Sensitive Customer Name"})
        failure_line = next(line for line in captured.output if "WD_AGENT_FUNCTION_FAILED " in line)
        failure = json.loads(failure_line.split("WD_AGENT_FUNCTION_FAILED ", 1)[1])
        self.assertEqual(failure["user_id"], self.admin.id)
        self.assertEqual(failure["api_code"], row.api_code)
        self.assertEqual(failure["function_name"], row.function_name)
        self.assertEqual(failure["error_type"], "business_api_disabled")
        self.assertEqual(failure["parameters"]["name"]["type"], "string")
        self.assertGreaterEqual(failure["tool_elapsed_ms"], 0)
        self.assertNotIn("Sensitive Customer Name", failure_line)

    def test_native_import_export_ignores_imported_grant_and_derived_values(self):
        code = "test.import_" + uuid4().hex
        imported = self.api_registry.with_context(import_file=True).create({
            "api_code": code,
            "name": "Imported API",
            "description": "Imported description",
            "model_name": "wd.agent.api.test.state",
            "method_name": "_agent_api_test_alternative",
            "parameters_schema": json.dumps({"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}),
            "output_schema": json.dumps({"type": "object"}),
            "usage_instructions": "Call for test import.",
            "enabled": True,
            "function_name": "business_api__forged",
            "provider_module": "forged_provider",
            "registration_status": "registered",
        })
        self.assertFalse(imported.enabled)
        self.assertEqual(imported.function_name, "business_api__" + code.replace(".", "_"))
        self.assertEqual(imported.provider_module, "wd_agent_api_test")
        imported.with_context(import_file=True).write({
            "api_code": code,
            "enabled": True,
            "function_name": "business_api__forged",
            "provider_module": "forged_provider",
            "description": "Imported update",
        })
        self.assertFalse(imported.enabled)
        self.assertEqual(imported.description, "Imported update")
        with self.assertRaises(AccessError):
            imported.with_context(import_file=True).write({"api_code": "test.renamed"})

        native_code = "test.native_" + uuid4().hex[:20]
        loaded = self.api_registry.with_context(import_file=True).load(
            ["api_code", "name", "description", "model_name", "method_name", "parameters_schema",
             "output_schema", "usage_instructions", "enabled"],
            [[native_code, "Native import", "Imported through Odoo load", "wd.agent.api.test.state",
              "_agent_api_test_alternative", json.dumps({"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}),
              json.dumps({"type": "object"}), "Use after native import.", "True"]],
        )
        self.assertTrue(loaded["ids"], loaded.get("messages"))
        native_row = self.api_registry.browse(loaded["ids"][0])
        self.assertFalse(native_row.enabled)
        exported = native_row.export_data(["api_code", "name", "model_name", "method_name", "enabled"])
        self.assertEqual(exported["datas"][0][0], native_code)
        self.assertFalse(exported["datas"][0][-1])

    def test_invalid_or_arbitrary_methods_and_schemas_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.api_registry.create({
                "api_code": "test.arbitrary", "model_name": "res.partner",
                "method_name": "search", "name": "arbitrary", "description": "bad",
            })
        row = self._make_api("_agent_api_test_echo_document")
        with self.assertRaises(ValidationError):
            row.write({"parameters_schema": json.dumps({"type": "array", "items": {"type": "string"}})})
        with self.assertRaises(ValidationError):
            row.write({"output_schema": json.dumps({"$ref": "https://example.invalid/schema.json"})})

    def test_nested_json_schema_input_output_and_handler_validation(self):
        document_schema = {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {
                    "type": "object", "properties": {
                        "qty": {"type": "integer", "minimum": 0},
                        "amount": {"type": "number"},
                        "active": {"type": "boolean"},
                        "memo": {"type": ["string", "null"]},
                    }, "required": ["qty", "amount", "active", "memo"], "additionalProperties": False,
                }},
            }, "required": ["items"], "additionalProperties": False,
        }
        row = self._make_api(
            "_agent_api_test_echo_document",
            input_schema={"type": "object", "properties": {"document": document_schema},
                          "required": ["document"], "additionalProperties": False},
            output_schema={"type": "object", "properties": {"document": document_schema},
                           "required": ["document"], "additionalProperties": False},
            enable=True,
        )
        value = {"items": [{"qty": 2, "amount": 7.25, "active": True, "memo": None}]}
        self.assertEqual(self._execute(row, {"document": value}), {"document": value})
        with self.assertRaises(BusinessAPIError) as invalid:
            self._execute(row, {"document": {"items": [{"qty": True, "amount": 0, "active": True, "memo": None}]}})
        self.assertEqual(invalid.exception.error_type, "invalid_parameters")

    def test_function_discovery_uses_only_enabled_definitions_and_full_guidance(self):
        row = self._make_api(
            "_agent_api_test_alternative",
            name="Invoice search",
            description="Search invoices by user intent and explain when this API applies.",
            usage="## Rules\nCall when the user asks for a test invoice search.",
            output_schema={"type": "array", "items": {"type": "object", "properties": {"result_source": {"type": "string"}}}},
        )
        before = self.runtime._tool_definitions(include_ci=False)
        self.assertNotIn(row.function_name, {tool.get("name") for tool in before})
        row.action_enable()
        tools = self.runtime._tool_definitions(include_ci=False)
        descriptor = next(tool for tool in tools if tool.get("name") == row.function_name)
        self.assertIn(row.description, descriptor["description"])
        self.assertIn(row.usage_instructions, descriptor["description"])
        self.assertIn('"type":"array"', descriptor["description"])
        self.assertEqual(descriptor["parameters"]["type"], "object")
        from odoo.addons.wd_agent.models.agent_runtime import _INSTRUCTIONS
        self.assertIn("Input/Output Schemas, and Usage Instructions", _INSTRUCTIONS)

    def test_dispatch_denies_disabled_api_and_reports_clear_error(self):
        row = self._make_api("_agent_api_test_alternative")
        with self.assertRaises(BusinessAPIError) as denied:
            self._execute(row, {"name": "example"})
        self.assertEqual(denied.exception.error_type, "business_api_disabled")
        self.assertIn("currently unavailable", str(denied.exception))
        self.assertEqual(self.env["wd.agent.api.test.state"].sudo().search_count([]), 0)

    def test_enabled_api_dispatch_returns_declared_shape(self):
        row = self._make_api(
            "_agent_api_test_alternative",
            input_schema={"type": "object", "properties": {"name": {"type": "string"}},
                          "required": ["name"], "additionalProperties": False},
            output_schema={"type": "object", "properties": {
                "result_source": {"type": "string"}, "query": {"type": "string"},
            }, "required": ["result_source", "query"], "additionalProperties": False},
            enable=True,
        )
        result = self._execute(row, {"name": "invoice"})
        self.assertEqual(result, {"result_source": "alternative", "query": "invoice"})

    def test_analysis_reads_related_source_without_executing_business_method(self):
        api = self._make_api(
            "_agent_api_lookup_address",
            name="Partner lookup draft", description="", usage="",
            input_schema={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            output_schema={"type": "object"},
        )
        api.write({"model_name": "res.partner"})
        state_model = self.env["wd.agent.api.test.state"].sudo()
        before = state_model.search_count([])
        bundle = api._build_analysis_bundle(api.model_name, api.method_name)
        method_names = {item["method"] for item in bundle["method_sources"]}
        self.assertIn("_agent_api_lookup_address", method_names)
        self.assertIn("_api_lookup_address_impl", method_names)
        self.assertIn("res.partner", bundle["related_model_fields"])
        self.assertTrue(bundle["related_model_fields"]["res.partner"])

        generated = {
            "api_name": "Partner address lookup",
            "description": "Find a user-visible partner address.",
            "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False},
            "output_schema": {"type": "object"},
            "usage_instructions": "## Use\nSearch for a partner name.",
            "assumptions": "管理员待确认：业务匹配优先级。",
        }
        fake_client = MagicMock()
        fake_client.responses.create.return_value = SimpleNamespace(output_text=json.dumps(generated))
        self.env["ir.config_parameter"].sudo().set_param("wd_agent.openai_api_key", "mock-api-key")
        self.env["ir.config_parameter"].sudo().set_param("wd_agent.model_id", "mock-model")
        self.env["ir.config_parameter"].sudo().set_param("wd_agent.openai_base_url", "")
        wizard = self.env["wd.agent.api.analysis.wizard"].with_user(self.admin).create({
            "registry_id": api.id,
            "source_preview": "The selected method and related source will be sent.",
        })
        with patch("openai.OpenAI", return_value=fake_client):
            wizard.action_analyze()
        request_payload = fake_client.responses.create.call_args.kwargs["input"]
        self.assertIn("_api_lookup_address_impl", request_payload)
        self.assertIn("res.country", request_payload)
        self.assertEqual(state_model.search_count([]), before, "Analysis must not execute the adapter or helper.")
        self.assertFalse(api.enabled, "AI analysis must not enable the API.")
        self.assertEqual(api.name, "Partner lookup draft", "AI output remains a separate reviewable wizard draft.")
        wizard.action_apply_draft()
        self.assertEqual(api.name, generated["api_name"])
        self.assertFalse(api.enabled)

    def test_agent_cannot_manage_registry_as_admin_even_with_object_access_grant(self):
        target = self._make_api("_agent_api_test_alternative", enable=True)
        attacker = self._make_api(
            "_agent_api_test_management_attempt",
            input_schema={"type": "object", "properties": {
                "registry_id": {"type": "integer"},
                "operation": {"type": "string", "enum": ["create", "copy", "delete", "enable", "disable", "modify", "analyze", "wizard_analyze"]},
                "candidate_code": {"type": "string"},
            }, "required": ["registry_id", "operation", "candidate_code"], "additionalProperties": False},
            output_schema={"type": "object"}, enable=True,
        )
        self._grant_registry_object_access()
        before = self.api_registry.sudo().search([]).read([
            "api_code", "name", "description", "model_name", "method_name", "parameters_schema", "output_schema", "enabled",
        ])
        operations = ["create", "copy", "delete", "enable", "disable", "modify", "analyze", "wizard_analyze"]
        for operation in operations:
            candidate_code = "test.attack_" + uuid4().hex
            with self.subTest(operation=operation):
                with self.assertRaises(AccessError):
                    self._execute(attacker, {
                        "registry_id": target.id,
                        "operation": operation,
                        "candidate_code": candidate_code,
                    }, user=self.admin)
                after = self.api_registry.sudo().search([]).read([
                    "api_code", "name", "description", "model_name", "method_name", "parameters_schema", "output_schema", "enabled",
                ])
                self.assertEqual(after, before, "Rejected Agent management must leave Registry and enabled states unchanged.")
        with self.assertRaises(AgentObjectAccessError):
            self.access.with_user(self.admin)._check_model_operation("wd.agent.api.registry", "read")
        with self.assertRaises(AgentObjectAccessError):
            self.runtime._model_for_read("wd.agent.api.registry")
        with self.assertRaises(AgentObjectAccessError):
            self.runtime._model_for_read("wd.agent.api.analysis.wizard")
        with self.assertRaises(AgentObjectAccessError):
            self.runtime._model_for_read("wd.agent.api.method.wizard")

    def test_management_models_and_analysis_are_admin_only_and_agent_protected(self):
        group_user = self.env.ref("base.group_user")
        user = self.env["res.users"].with_user(self.admin).create({
            "name": "Business API Registry User",
            "login": "bapi-reg-" + uuid4().hex,
            "groups_id": [Command.set([group_user.id])],
        })
        registry = self._make_api("_agent_api_test_alternative")
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.registry"].with_user(user).search_count([])
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.registry"].with_user(user).create({
                "api_code": "test.denied_" + uuid4().hex, "model_name": "wd.agent.api.test.state",
            })
        with self.assertRaises(AccessError):
            self.env["wd.agent.api.analysis.wizard"].with_user(user).create({"registry_id": registry.id})
        self.assertNotIn("wd.agent.api.access", self.env.registry.models)
        self.assertFalse(self.env["wd.agent.access"].sudo().search_count([
            ("model_id.model", "=", "wd.agent.api.access"),
        ]))
        legacy_model = self.env["ir.model"].sudo().search([
            ("model", "=", "wd.agent.api.access"),
        ], limit=1)
        if legacy_model:
            self.assertFalse(self.env["ir.model.access"].sudo().search_count([
                ("model_id", "=", legacy_model.id),
            ]))
        for xmlid in (
            "wd_agent.action_wd_agent_business_api_access",
            "wd_agent.menu_wd_agent_business_api_access_rights",
            "wd_agent.model_wd_agent_api_access",
        ):
            self.assertFalse(self.env.ref(xmlid, raise_if_not_found=False), xmlid)

    def test_runtime_instruction_covers_autonomous_selection_and_skill_boundary(self):
        from odoo.addons.wd_agent.models.agent_runtime import _INSTRUCTIONS

        self.assertIn("natural-language task and no API Code or Skill", _INSTRUCTIONS)
        self.assertIn("A Business Skill may guide API selection but cannot grant permission", _INSTRUCTIONS)
        self.assertIn("do not repeatedly retry it", _INSTRUCTIONS)
        self.assertIn("violates the Skill's stated business rule", _INSTRUCTIONS)

    def test_existing_api_can_be_reanalyzed_without_overwriting_or_changing_enablement(self):
        row = self._make_api(
            "_agent_api_lookup_address",
            name="Existing partner API", description="Existing description", usage="Existing usage.",
            input_schema={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
            output_schema={"type": "object"}, enable=True,
        )
        before = {key: row[key] for key in (
            "name", "description", "parameters_schema", "output_schema", "usage_instructions", "enabled",
        )}
        generated = {
            "api_name": "Updated draft name",
            "description": "Updated draft description",
            "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
            "output_schema": {"type": "object", "properties": {"result_source": {"type": "string"}}},
            "usage_instructions": "## Updated usage\nCurrent method details.",
            "assumptions": "管理员待确认：排序规则。",
        }
        fake_client = MagicMock()
        fake_client.responses.create.return_value = SimpleNamespace(output_text=json.dumps(generated))
        wizard = self.env["wd.agent.api.analysis.wizard"].with_user(self.admin).create({"registry_id": row.id})
        with patch("openai.OpenAI", return_value=fake_client):
            wizard.action_analyze()
        after_analysis = {key: row[key] for key in before}
        self.assertEqual(after_analysis, before, "Repeated analysis only prepares a wizard draft.")
        wizard.action_apply_draft()
        self.assertFalse(row.enabled, "Applying a changed execution schema revokes enablement under v0.4.")
        self.assertEqual(row.name, generated["api_name"])
