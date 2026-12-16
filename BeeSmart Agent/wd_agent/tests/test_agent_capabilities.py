import uuid
from unittest.mock import patch

from odoo import Command
from odoo.tests.common import TransactionCase
from odoo.tests import tagged

from ..models.agent_access import (
    AgentCapabilityAccessError,
    AgentCapabilityConfigurationError,
    WdAgentAccess,
)
from ..models.agent_runtime import WdAgentRuntime
from ..models import agent_access as agent_access_module
from ..models.knowledge_catalog import _is_knowledge_admin


@tagged("cc01")
class TestWdAgentCapabilities(TransactionCase):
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
            cls.env.cr.execute("ALTER TABLE res_partner ALTER COLUMN autopost_bills SET DEFAULT 'ask'")
        cls.partner = cls.env["res.partner"].sudo().create({
            "name": "CC01 Capability User " + uuid.uuid4().hex[:8],
        })
        cls.user = cls.env["res.users"].sudo().create({
            "name": "CC01 Capability User",
            "login": "cc01-capability-" + uuid.uuid4().hex,
            "partner_id": cls.partner.id,
            "groups_id": [Command.set([cls.env.ref("base.group_portal").id])],
        })
        cls.access = cls.env["wd.agent.access"]

    def test_capability_union_includes_direct_and_implied_group_grants(self):
        admin = self.env.ref("base.user_admin")
        self.assertTrue(admin.has_group("base.group_user"))  # implied by base.group_system
        capabilities = self.access._get_agent_capabilities(user=admin)
        self.assertIsInstance(capabilities, frozenset)
        self.assertEqual(capabilities, frozenset({
            "agent.use", "analytics.view_self", "budget.submit",
            "analytics.view_all", "knowledge.manage", "pricing.manage", "budget.manage",
        }))

    def test_capability_resolution_is_live_after_group_membership_changes(self):
        self.assertEqual(self.access._get_agent_capabilities(user=self.user), frozenset())
        self.user.write({"groups_id": [Command.set([self.env.ref("base.group_user").id])]})
        self.assertIn("agent.use", self.access._get_agent_capabilities(user=self.user))
        self.user.write({"groups_id": [Command.set([self.env.ref("base.group_portal").id])]})
        self.assertEqual(self.access._get_agent_capabilities(user=self.user), frozenset())

    def test_knowledge_administrator_gate_uses_the_shared_capability_resolver(self):
        administrator_env = self.access.with_user(self.env.ref("base.user_admin")).env
        ordinary_env = self.access.with_user(self.user).env
        self.assertTrue(_is_knowledge_admin(administrator_env))
        self.assertFalse(_is_knowledge_admin(ordinary_env))

    def test_has_and_check_methods_only_delegate_to_the_previous_layer(self):
        with patch.object(WdAgentAccess, "_get_agent_capabilities", return_value=frozenset({"probe.read"})) as resolver:
            self.assertTrue(self.access._has_agent_capability("probe.read", self.user))
            resolver.assert_called_once_with(self.user)

        with patch.object(WdAgentAccess, "_has_agent_capability", return_value=True) as checker:
            self.assertTrue(self.access._check_agent_capability("probe.read", self.user))
            checker.assert_called_once_with("probe.read", self.user)

        with patch.object(WdAgentAccess, "_has_agent_capability", return_value=False) as checker, \
             patch.object(agent_access_module._logger, "info") as logged:
            with self.assertRaises(AgentCapabilityAccessError) as caught:
                self.access._check_agent_capability("probe.write", self.user)
            checker.assert_called_once_with("probe.write", self.user)
            self.assertEqual(caught.exception.permission_context["denial_reason"], "capability_not_granted")
        logged.assert_called_once()
        self.assertIn("WD_AGENT_CAPABILITY_DENIED", logged.call_args.args[0])

    def test_invalid_static_group_mapping_logs_and_fails_closed(self):
        runtime_logger = agent_access_module.__name__
        with patch.object(agent_access_module, "_CAPABILITY_GROUPS", {"missing.group.xmlid": frozenset({"agent.use"})}), \
             self.assertLogs(runtime_logger, level="ERROR") as captured:
            with self.assertRaises(AgentCapabilityConfigurationError):
                self.access._get_agent_capabilities(user=self.user)
        self.assertIn("WD_AGENT_CAPABILITY_CONFIGURATION_ERROR", "\n".join(captured.output))

    def test_function_exposure_and_dispatch_apply_the_live_capability(self):
        runtime = self.env["wd.agent.runtime"].with_user(self.user)
        self.assertEqual(runtime._tool_definitions(include_ci=True), [])
        with self.assertRaises(AgentCapabilityAccessError):
            runtime._execute_tool("search_records", {}, [], [], None, {}, "cc01-run")

        self.user.write({"groups_id": [Command.set([self.env.ref("base.group_user").id])]})
        definitions = runtime._tool_definitions(include_ci=False)
        self.assertIn("search_records", {item.get("name") for item in definitions})
        self.user.write({"groups_id": [Command.set([self.env.ref("base.group_portal").id])]})
        with self.assertRaises(AgentCapabilityAccessError):
            runtime._execute_tool("search_records", {}, [], [], None, {}, "cc01-run")

    def test_capability_resolver_rejects_invalid_user_record(self):
        with self.assertRaises(AgentCapabilityConfigurationError):
            self.access._get_agent_capabilities(user=self.env["res.users"].browse([]))
