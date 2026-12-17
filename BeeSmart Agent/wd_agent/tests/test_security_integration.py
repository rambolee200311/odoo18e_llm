from datetime import timedelta
from uuid import uuid4

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests.common import HttpCase, JsonRpcException, TransactionCase
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from ..models.agent_runtime import SafeToolExecutionError


@tagged("cc01", "cc02")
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

    def test_dataset_projection_checks_related_model_grant(self):
        self.grant.write({"perm_read": True})
        country_model = self.env["ir.model"]._get("res.country")
        country_grant = self.access.sudo().search([("model_id", "=", country_model.id)], limit=1)
        if not country_grant:
            country_grant = self.access.sudo().create({"model_id": country_model.id})
        original = country_grant.perm_read
        try:
            country_grant.write({"perm_read": False})
            with self.assertRaises(SafeToolExecutionError) as caught:
                self.runtime.with_user(self.user)._search_records({
                    "model": "res.partner",
                    "domain": [],
                    "order": "id asc",
                    "result_mode": "local",
                    "columns": [{
                        "key": "country", "label": "Country", "type": "char",
                        "source": "country_id.name",
                    }],
                }, {}, run_key="cc02-related-grant-" + self.token)
            self.assertEqual(caught.exception.error_type, "relation_access_denied")
            self.assertEqual(
                caught.exception.permission_context["check_layer"],
                "agent_object_access_relation_model",
            )
        finally:
            country_grant.write({"perm_read": original})

    def test_agent_action_context_deletion_uses_persisted_action_and_referer(self):
        self.grant.write({"perm_read": True})
        run_key = "cc02-context-removal-" + self.token
        header = self.env["wd.agent.result.set"]._create_internal(run_key=run_key, schema_json={"columns": [{
            "key": "name", "label": "Name", "type": "char", "slot": "char_01",
            "visible": True, "sortable": True, "searchable": True,
        }]})
        self.env["wd.agent.result.set"]._create_rows_internal(header.result_ref, [{"char_01": "context row"}], run_key=run_key)
        result = self.generator.create_result_view(
            name="CC02 Context Removal", view_type="list", result_ref=header.result_ref, run_key=run_key,
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        action_context = safe_eval(action.context or "{}")
        stored_context = self.env["wd.agent.view.generator"]._resolve_agent_action(
            "wd.agent.result.row", client_context={
                "wd_agent_header_id": action_context["wd_agent_header_id"],
                "wd_agent_action_id": action.id,
            }, referer_path=f"/odoo/action-{action.id}",
        )
        self.assertTrue(stored_context)
        # The action URL and its persisted resource_refs still identify Agent origin
        # after all Agent Context markers have been removed from the request.
        resolved_without_context = self.env["wd.agent.view.generator"]._resolve_agent_action(
            "wd.agent.result.row", client_context={}, referer_path=f"/odoo/action-{action.id}",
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


@tagged("cc01", "cc02")
class TestWdAgentActionRpcHttp(HttpCase):
    def test_migrated_legacy_source_action_stops_before_source_model_fallback(self):
        owner = self.env.ref("base.user_admin").sudo()
        owner.password = "cc02-legacy-action-test"
        self.authenticate(owner.login, "cc02-legacy-action-test")
        run_key = "cc02-legacy-action-" + uuid4().hex
        header = self.env["wd.agent.result.set"].with_user(owner)._create_internal(
            run_key=run_key, schema_json={"columns": []},
        )
        old_view = self.env["ir.ui.view"].with_user(owner).sudo().create({
            "name": f"[BeeSmart Agent View] {owner.id} historical direct list",
            "model": "res.partner", "type": "list", "mode": "primary",
            "arch_db": '<list create="false" edit="false" delete="false"><field name="name"/></list>',
        })
        old_action = self.env["ir.actions.act_window"].with_user(owner).sudo().create({
            "name": f"[BeeSmart Agent Action] {owner.id} historical direct action",
            "res_model": "res.partner", "view_mode": "list", "view_id": old_view.id,
            "domain": "[]",
        })
        self.env["wd.agent.result.set"].with_user(owner)._register_resources_internal(header.id, [
            {"model": "ir.actions.act_window", "id": old_action.id},
            {"model": "ir.ui.view", "id": old_view.id},
        ])
        self.env["wd.agent.view.generator"]._migrate_legacy_direct_actions()
        referer = {"Referer": f"{self.base_url()}/odoo/action-{old_action.id}"}

        with self.assertRaises(JsonRpcException) as action_load:
            self.make_jsonrpc_request(
                "/web/action/load", params={"action_id": old_action.id, "context": {}}, headers=referer,
            )
        self.assertEqual(action_load.exception.code, 200)
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "res.partner", "method": "web_search_read",
                    "args": [[], {"name": {}}], "kwargs": {"context": {}},
                },
                headers=referer,
            )
        self.assertEqual(old_action.res_model, "res.partner")
        self.assertFalse(old_view.active)

    def test_dataset_action_referer_and_read_only_rpc_boundary(self):
        admin = self.env.ref("base.user_admin").sudo()
        admin.password = "cc02-dataset-http-test"
        self.authenticate(admin.login, "cc02-dataset-http-test")

        run_key = "cc02-dataset-http-" + uuid4().hex
        result_sets = self.env["wd.agent.result.set"].with_user(admin)
        header = result_sets._create_internal(run_key=run_key, schema_json={"columns": [{
            "key": "value", "label": "Value", "type": "char", "slot": "char_01",
            "visible": True, "sortable": True, "searchable": True,
        }]})
        result_sets._create_rows_internal(header.result_ref, [{"char_01": "http read-only row"}], run_key=run_key)
        row = self.env["wd.agent.result.row"].sudo().search([("result_set_id", "=", header.id)], limit=1)
        view = self.env["wd.agent.view.generator"].with_user(admin).create_result_view(
            name="CC02 HTTP read-only",
            view_type="list",
            result_ref=header.result_ref,
            run_key=run_key,
        )
        action = self.env["ir.actions.act_window"].sudo().browse(view["action_id"])
        self.assertEqual(action.res_model, "wd.agent.result.row")
        self.assertEqual(action.view_id.id, view["view_id"])
        action.write({"context": repr({"allowed_company_ids": admin.company_ids.ids})})
        referer = {"Referer": f"{self.base_url()}/odoo/action-{action.id}"}

        loaded = self.make_jsonrpc_request(
            "/web/action/load", params={"action_id": action.id, "context": {}}, headers=referer,
        )
        self.assertEqual(loaded["id"], action.id)
        params = {
            "model": "wd.agent.result.row",
            "method": "web_search_read",
            "args": [[("result_set_id", "=", header.id)], {"char_01": {}}],
            "kwargs": {"context": {}},
        }
        result = self.make_jsonrpc_request("/web/dataset/call_kw", params=params, headers=referer)
        self.assertEqual(result["records"], [{"id": row.id, "char_01": "http read-only row"}])

        for method, args in (
            ("create", [{"result_set_id": header.id, "owner_id": admin.id, "sequence": 99, "char_01": "forged"}]),
            ("write", [[row.id], {"char_01": "tampered"}]),
            ("unlink", [[row.id]]),
        ):
            with self.assertRaises(JsonRpcException):
                self.make_jsonrpc_request(
                    "/web/dataset/call_kw",
                    params={"model": "wd.agent.result.row", "method": method, "args": args, "kwargs": {}},
                    headers=referer,
                )

        row.invalidate_recordset(["char_01"])
        self.assertEqual(row.char_01, "http read-only row")
        self.assertEqual(self.env["wd.agent.result.row"].sudo().search_count([("result_set_id", "=", header.id)]), 1)
        ordinary_action = self.env["ir.actions.act_window"].sudo().create({
            "name": "CC02 ordinary native action",
            "res_model": "res.partner",
            "view_mode": "list",
        })
        loaded_ordinary = self.make_jsonrpc_request(
            "/web/action/load", params={"action_id": ordinary_action.id, "context": {}},
        )
        self.assertEqual(loaded_ordinary["id"], ordinary_action.id)

    def test_native_action_load_direct_url_rpc_and_dataset_owner_paths(self):
        owner = self.env.ref("base.user_admin").sudo()
        owner_password = "cc01-native-owner-test"
        owner.password = owner_password

        self.env.cr.execute("""
            SELECT is_nullable FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = 'res_partner'
              AND column_name = 'autopost_bills'
        """)
        legacy_partner_column = self.env.cr.fetchone()
        if legacy_partner_column and legacy_partner_column[0] == "NO":
            self.env.cr.execute("ALTER TABLE res_partner ALTER COLUMN autopost_bills SET DEFAULT 'ask'")

        owner_partner = self.env["res.partner"].sudo().create({"name": "CC01 Action Owner"})
        other_partner = self.env["res.partner"].sudo().create({"name": "CC01 Action Other"})
        other_password = "cc01-native-other-test"
        other = self.env["res.users"].sudo().create({
            "name": "CC01 Action Other",
            "login": f"cc01-action-other-{uuid4().hex}",
            "password": other_password,
            "partner_id": other_partner.id,
            "groups_id": [Command.set([self.env.ref("base.group_user").id])],
        })
        owner.write({"partner_id": owner_partner.id})

        run_key = "cc01-native-owner-" + uuid4().hex
        result_sets = self.env["wd.agent.result.set"].with_user(owner)
        header = result_sets._create_internal(run_key=run_key, schema_json={"columns": [{
            "key": "value", "label": "Value", "type": "char", "slot": "char_01",
            "visible": True, "sortable": True, "searchable": True,
        }]})
        result_sets._create_rows_internal(
            header.result_ref, [{"char_01": "private row"}], run_key=run_key,
        )
        row = self.env["wd.agent.result.row"].sudo().search([("result_set_id", "=", header.id)], limit=1)
        result = self.env["wd.agent.view.generator"].with_user(owner).create_result_view(
            name="CC01 Native owner path",
            view_type="list",
            result_ref=header.result_ref,
            run_key=run_key,
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        owner_group = action.groups_id
        self.assertEqual(len(owner_group), 1)
        owner_group.sudo().write({"users": [Command.link(other.id)]})
        self.assertIn(other, owner_group.users)

        # Odoo's direct URL opens the SPA shell; its native Action Load request
        # must authorize the persisted owner before returning the Action.
        self.authenticate(owner.login, owner_password)
        owner_action = self.make_jsonrpc_request(
            "/web/action/load",
            params={"action_id": action.id, "context": {}},
            headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
        )
        self.assertEqual(owner_action["id"], action.id)
        owner_rows = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "wd.agent.result.row", "method": "web_read",
                "args": [[row.id], {"char_01": {}}], "kwargs": {},
            },
        )
        self.assertEqual(owner_rows[0]["char_01"], "private row")
        owner_row_search = self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "wd.agent.result.row", "method": "search_read",
                "args": [[("id", "=", row.id)]],
                "kwargs": {"fields": ["char_01"]},
            },
        )
        self.assertEqual(owner_row_search, [{"id": row.id, "char_01": "private row"}])

        self.authenticate(other.login, other_password)
        forged_context = {
            "wd_agent_header_id": header.id + 98765,
            "wd_agent_action_id": action.id,
            "allowed_company_ids": owner.company_ids.ids,
        }
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id, "context": forged_context},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
            )
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id + 98765, "context": forged_context},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id + 98765}"},
            )
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "ir.actions.act_window", "method": "read",
                    "args": [[action.id], ["name", "res_model", "view_id", "groups_id"]],
                    "kwargs": {},
                },
            )
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "ir.actions.act_window", "method": "search_read",
                    "args": [[("id", "=", action.id)]],
                    "kwargs": {"fields": ["name", "res_model", "view_id"]},
                },
            )
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "wd.agent.result.row", "method": "web_read",
                    "args": [[row.id], {"char_01": {}}], "kwargs": {},
                },
            )
        self.assertEqual(self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "wd.agent.result.row", "method": "search_read",
                "args": [[("id", "=", row.id)]],
                "kwargs": {"fields": ["char_01"]},
            },
        ), [])
        self.assertEqual(self.make_jsonrpc_request(
            "/web/dataset/call_kw",
            params={
                "model": "wd.agent.result.set", "method": "search_read",
                "args": [[("id", "=", header.id)]],
                "kwargs": {"fields": ["result_ref", "owner_id"]},
            },
        ), [])
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                "/web/dataset/call_kw",
                params={
                    "model": "wd.agent.result.set", "method": "read",
                    "args": [[header.id], ["result_ref", "owner_id", "run_key"]],
                    "kwargs": {},
                },
            )

        # The owner must still prove the exact Action/View/Header linkage and a
        # current resource lifetime. A valid Action ID alone is insufficient.
        self.authenticate(owner.login, owner_password)
        original_refs = header.sudo().resource_refs_json
        action_refs = [
            item for item in original_refs["resources"]
            if item["model"] == "ir.actions.act_window"
        ]
        view_refs = [
            item for item in original_refs["resources"]
            if item["model"] == "ir.ui.view"
        ]
        with self.assertRaises(JsonRpcException):
            header.sudo().write({
                "resource_refs_json": {"resources": view_refs},
            })
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id, "context": {}},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
            )
        header.sudo().write({"resource_refs_json": original_refs})

        with self.assertRaises(JsonRpcException):
            header.sudo().write({"run_key": ""})
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id, "context": {}},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
            )
        header.sudo().write({"run_key": run_key})

        with self.assertRaises(JsonRpcException):
            header.sudo().write({"resource_refs_json": {"resources": action_refs}})
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id, "context": {}},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
            )
        header.sudo().write({"resource_refs_json": original_refs})
        self.assertTrue(view_refs)

        with self.assertRaises(JsonRpcException):
            header.sudo().write({"expires_at": fields.Datetime.now() - timedelta(seconds=1)})
            self.make_jsonrpc_request(
                "/web/action/load",
                params={"action_id": action.id, "context": {}},
                headers={"Referer": f"{self.base_url()}/odoo/action-{action.id}"},
            )
