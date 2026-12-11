from uuid import uuid4

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests.common import HttpCase, JsonRpcException, TransactionCase
from odoo.tools.safe_eval import safe_eval

from ..models.agent_runtime import SafeToolExecutionError


class TestWdAgentSecurityIntegration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.token = uuid4().hex[:10]
        partner_model = cls.env["res.partner"].sudo()
        # This shared test database retains a NOT NULL column from an older
        # accounting schema that is absent from the current Registry. Give ORM
        # fixture inserts the only value present in existing rows; the DDL stays
        # inside the TransactionCase and is rolled back with the test.
        cls.env.cr.execute("""
            SELECT is_nullable FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = 'res_partner'
              AND column_name = 'autopost_bills'
        """)
        legacy_partner_column = cls.env.cr.fetchone()
        if legacy_partner_column and legacy_partner_column[0] == "NO":
            cls.env.cr.execute("ALTER TABLE res_partner ALTER COLUMN autopost_bills SET DEFAULT 'ask'")
        cls.hidden_partner = partner_model.create({"name": "CC03-HIDDEN-" + cls.token})
        cls.visible_partner = partner_model.create({
            "name": "CC03-VISIBLE-" + cls.token,
            "parent_id": cls.hidden_partner.id,
        })
        user_partner = partner_model.create({"name": "CC03-USER-" + cls.token})
        cls.user = cls.env["res.users"].sudo().create({
            "name": "CC03 Security Probe " + cls.token,
            "login": "cc03-security-" + cls.token,
            "partner_id": user_partner.id,
            "groups_id": [Command.set([
                cls.env.ref("base.group_user").id,
                cls.env.ref("base.group_partner_manager").id,
                cls.env.ref("base.group_allow_export").id,
            ])],
        })
        cls.user_without_partner_read = cls.env["res.users"].sudo().create({
            "name": "CC03 No Partner Read " + cls.token,
            "login": "cc03-no-partner-read-" + cls.token,
            "partner_id": user_partner.id,
            "groups_id": [Command.clear()],
        })
        cls.rule = cls.env["ir.rule"].sudo().create({
            "name": "CC03 isolated partner rule " + cls.token,
            "model_id": cls.env["ir.model"]._get("res.partner").id,
            "domain_force": "[('id', '=', %d)]" % cls.visible_partner.id,
            "global": True,
            "perm_read": True,
            "perm_write": False,
            "perm_create": False,
            "perm_unlink": False,
        })
        cls.runtime = cls.env["wd.agent.runtime"]
        cls.generator = cls.env["wd.agent.view.generator"]
        cls.access = cls.env["wd.agent.access"]
        cls.partner_model_id = cls.env["ir.model"]._get("res.partner").id
        cls.grant = cls.access.sudo().search([("model_id", "=", cls.partner_model_id)], limit=1)
        if not cls.grant:
            cls.grant = cls.access.sudo().create({"model_id": cls.partner_model_id})
        cls.grant.write({"active": True, "perm_read": True})

    def test_runtime_model_read_requires_both_agent_and_odoo_permissions(self):
        self.grant.write({"perm_read": False})
        with self.assertRaisesRegex(AccessError, "Agent Object Access denies read"):
            self.runtime.with_user(self.user)._model_for_read("res.partner")
        with self.assertRaisesRegex(AccessError, "Agent Object Access denies read"):
            self.runtime._model_for_read("res.partner")

        self.grant.write({"perm_read": True})
        self.assertEqual(
            self.runtime.with_user(self.user)._model_for_read("res.partner")._name,
            "res.partner",
        )
        with self.assertRaisesRegex(AccessError, "Current Odoo user access denies read"):
            self.runtime.with_user(self.user_without_partner_read)._model_for_read("res.partner")

    def test_odoo_native_relation_domain_filters_but_read_and_group_can_disclose(self):
        partner = self.env["res.partner"].with_user(self.user)
        visible_ids = partner.search([]).ids
        self.assertIn(self.visible_partner.id, visible_ids)
        self.assertNotIn(self.hidden_partner.id, visible_ids)
        self.assertEqual(
            partner.search_count([("parent_id.name", "=", self.hidden_partner.name)]),
            0,
        )

        specification = {
            "name": {},
            "parent_id": {"fields": {"display_name": {}}},
        }
        native_rows = partner.browse(self.visible_partner.id).web_read(specification)
        self.assertIn(self.token, repr(native_rows))
        with self.assertRaises(AccessError):
            self.access.with_user(self.user)._check_web_read_relations(
                "res.partner", specification, native_rows,
            )
        self.assertTrue(self.generator.with_user(self.user)._check_agent_rpc_request(
            "res.partner",
            "web_read",
            [[self.visible_partner.id], specification],
            {},
        ))
        with self.assertRaises(AccessError):
            self.generator.with_user(self.user)._check_agent_rpc_result(
                "res.partner", "web_read", [[self.visible_partner.id], specification], {}, native_rows,
            )

        native_search = partner.web_search_read(
            [("id", "=", self.visible_partner.id)], specification, limit=10,
        )
        self.assertIn(self.token, repr(native_search["records"]))
        with self.assertRaises(AccessError):
            self.access.with_user(self.user)._check_web_read_relations(
                "res.partner", specification, native_search["records"],
            )

        groups = partner.web_read_group(
            [("id", "=", self.visible_partner.id)], ["__count"], ["parent_id"], lazy=False,
        )
        self.assertIn(self.token, repr(groups))
        with self.assertRaises(AccessError):
            self.access.with_user(self.user)._check_relation_values(
                "res.partner", ["parent_id"], groups["groups"],
            )
        self.assertTrue(self.generator.with_user(self.user)._check_agent_rpc_request(
            "res.partner", "web_read_group", [[], ["__count"], ["parent_id"]], {},
        ))
        with self.assertRaises(AccessError):
            self.generator.with_user(self.user)._check_agent_rpc_result(
                "res.partner", "web_read_group", [[], ["__count"], ["parent_id"]], {}, groups,
            )

        with self.assertRaises(AccessError):
            partner.browse(self.visible_partner.id).export_data(["name", "parent_id"])

    def test_local_projection_checks_related_record_rules_before_display_name(self):
        runtime = self.runtime.with_user(self.user)
        with self.assertRaises(SafeToolExecutionError) as caught:
            runtime._materialize_projection(
                runtime.env["res.partner"],
                [("id", "=", self.visible_partner.id)],
                {
                    "columns": [{
                        "key": "parent_name",
                        "label": "Parent name",
                        "type": "char",
                        "source": "parent_id",
                    }],
                    "order_by": [],
                },
                run_key="cc03-" + self.token,
            )
        self.assertEqual(caught.exception.error_type, "business_data_access_denied")

    def test_model_view_checks_related_model_grant(self):
        self.grant.write({"perm_read": True})
        country_model = self.env["ir.model"]._get("res.country")
        country_grant = self.access.sudo().search([("model_id", "=", country_model.id)], limit=1)
        if not country_grant:
            country_grant = self.access.sudo().create({"model_id": country_model.id})
        original = country_grant.perm_read
        try:
            country_grant.write({"perm_read": False})
            with self.assertRaisesRegex(AccessError, "Agent Object Access denies read"):
                self.generator.create_view(
                    name="CC03 related model grant",
                    view_type="list",
                    model="res.partner",
                    domain=[],
                    fields=["name", "country_id"],
                    order="id asc",
                )
        finally:
            country_grant.write({"perm_read": original})

    def test_agent_action_context_deletion_uses_persisted_action_and_referer(self):
        self.grant.write({"perm_read": True})
        result = self.generator.create_view(
            name="CC03 Context Removal",
            view_type="list",
            model="res.partner",
            domain=[("id", "=", self.visible_partner.id)],
            fields=["name"],
            order="id asc",
            run_key="cc03-" + self.token,
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        action_context = safe_eval(action.context or "{}")
        stored_context = self.env["wd.agent.view.generator"]._resolve_agent_action(
            "res.partner", client_context={
                "wd_agent_header_id": action_context["wd_agent_header_id"],
                "wd_agent_action_id": action.id,
            }, referer_path=f"/odoo/action-{action.id}",
        )
        self.assertTrue(stored_context)
        # The action URL and its persisted resource_refs still identify Agent origin
        # after all Agent Context markers have been removed from the request.
        resolved_without_context = self.env["wd.agent.view.generator"]._resolve_agent_action(
            "res.partner", client_context={}, referer_path=f"/odoo/action-{action.id}",
        )
        self.assertEqual(resolved_without_context["action_id"], action.id)
        # Odoo emits unrelated background RPCs with the current page Referer.
        # A referer-only locator must not classify those as reads of this
        # action's business model; an explicit mismatching Agent marker fails.
        self.assertIsNone(self.env["wd.agent.view.generator"]._resolve_agent_action(
            "res.users", client_context={}, referer_path=f"/odoo/action-{action.id}",
        ))
        with self.assertRaisesRegex(AccessError, "Agent view resource is unavailable"):
            self.env["wd.agent.view.generator"]._resolve_agent_action(
                "res.users", client_context=action_context, referer_path=f"/odoo/action-{action.id}",
            )
        regular_action = self.env["ir.actions.act_window"].sudo().create({
            "name": "CC03 ordinary native action",
            "res_model": "res.partner",
            "view_mode": "list",
        })
        self.assertIsNone(self.env["wd.agent.view.generator"]._resolve_agent_action(
            "res.partner", client_context={}, referer_path=f"/odoo/action-{regular_action.id}",
        ))

        self.grant.write({"perm_read": False})
        with self.assertRaisesRegex(AccessError, "Agent Object Access denies read"):
            self.generator._check_agent_rpc_result(
                "res.partner", "web_search_read", [], {}, {"records": []},
            )

    def test_dataset_actions_remain_on_workspace_plan_a(self):
        self.grant.write({"perm_read": False})
        header = self.env["wd.agent.result.set"]._create_internal(
            run_key="cc03-dataset-" + self.token,
            schema_json={"columns": [{
                "key": "value", "label": "Value", "type": "char", "slot": "char_01",
                "visible": True, "sortable": True, "searchable": True,
            }]},
        )
        self.env["wd.agent.result.set"]._create_rows_internal(
            header.result_ref,
            [{"char_01": "snapshot value"}],
            run_key=header.run_key,
        )
        self.assertEqual(header.owner_id, self.env.uid)
        self.assertEqual(header.run_key, "cc03-dataset-" + self.token)
        result = self.generator.create_result_view(
            name="CC03 Dataset Plan A",
            view_type="list",
            result_ref=header.result_ref,
            run_key=header.run_key,
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        action_context = safe_eval(action.context or "{}")
        resolved = self.generator._resolve_agent_action(
            "wd.agent.result.row",
            client_context=action_context,
            referer_path=f"/odoo/action-{action.id}",
        )
        self.assertTrue(resolved["is_dataset"])
        self.assertTrue(self.generator._check_agent_rpc_result(
            "wd.agent.result.row", "web_search_read", [], {}, {"records": []},
        ))


class TestWdAgentActionRpcHttp(HttpCase):
    def test_context_removed_agent_action_referer_and_manual_rpc_boundary(self):
        admin = self.env.ref("base.user_admin").sudo()
        self.authenticate(admin.login, "cc03-test-only")
        model_id = self.env["ir.model"]._get("res.partner").id
        grant = self.env["wd.agent.access"].sudo().search([("model_id", "=", model_id)], limit=1)
        if not grant:
            grant = self.env["wd.agent.access"].sudo().create({"model_id": model_id})
        grant.write({"active": True, "perm_read": True})

        result = self.env["wd.agent.view.generator"].with_user(admin).create_view(
            name="CC03 HTTP Context Removal",
            view_type="list",
            model="res.partner",
            domain=[("id", "=", -987654321)],
            fields=["name"],
            order="id asc",
            run_key="cc03-http-context-removal",
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        agent_context = safe_eval(action.context or "{}")
        action.write({"context": repr({"allowed_company_ids": admin.company_ids.ids})})

        params = {
            "model": "res.partner",
            "method": "web_search_read",
            "args": [[("id", "=", -987654321)], {"name": {}}],
            "kwargs": {"context": {}},
        }
        referer = {"Referer": f"{self.base_url()}/odoo/action-{action.id}"}
        allowed = self.make_jsonrpc_request("/web/dataset/call_kw", params=params, headers=referer)
        self.assertEqual(allowed["records"], [])

        # Odoo's Export dialog performs a separate, context-carrying read of
        # saved export presets. It is UI metadata, not the Action's business
        # model; the subsequent /web/export/csv|xlsx request remains protected.
        export_presets = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "ir.exports",
                "method": "search_read",
                "args": [[]],
                "kwargs": {
                    "fields": ["name", "resource"],
                    "limit": 1,
                    "context": agent_context,
                },
            },
            headers=referer,
        )
        self.assertIsInstance(export_presets, list)

        grant.write({"perm_read": False})
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request("/web/dataset/call_kw", params=params, headers=referer)

        # With both Agent locators absent, standard Odoo RPC remains available
        # according to the current Odoo user's native rights.
        manual = self.make_jsonrpc_request("/web/dataset/call_kw", params=params)
        self.assertEqual(manual["records"], [])
