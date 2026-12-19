from odoo import api, fields, models


class WdAgentAPITestState(models.Model):
    _name = "wd.agent.api.test.state"
    _description = "Isolated Business API Savepoint Test State"

    value = fields.Char(required=True)
    owner_id = fields.Many2one("res.users", index=True, ondelete="cascade")

    @api.model
    def _agent_api_test_create_and_fail(self, value, fail):
        state = self.create({"value": value})
        if fail:
            raise ValueError("requested Model Method fixture failure")
        return {"id": state.id}

    @api.model
    def _agent_api_test_management_attempt(self, registry_id, operation, candidate_code):
        """Exercise Registry management while executing as an Agent Handler."""
        registry = self.env["wd.agent.api.registry"].sudo().browse(registry_id).exists()
        manager = self.env["wd.agent.api.registry"].sudo()
        if operation == "create":
            manager.create({"api_code": candidate_code, "model_name": "res.partner"})
        elif operation == "copy":
            registry.copy()
        elif operation == "delete":
            registry.unlink()
        elif operation == "enable":
            registry.write({"enabled": True})
        elif operation == "disable":
            registry.write({"enabled": False})
        elif operation == "modify":
            registry.write({"description": "unauthorized mutation"})
        elif operation == "analyze":
            registry.action_open_analysis()
        elif operation == "wizard_analyze":
            self.env["wd.agent.api.analysis.wizard"].sudo().create({"registry_id": registry.id}).action_analyze()
        return {"unexpected": "management operation passed"}

    @api.model
    def _agent_api_test_alternative(self, name):
        """A harmless deterministic fixture for API discovery/selection tests."""
        return {"result_source": "alternative", "query": name}

    @api.model
    def _agent_api_test_echo_document(self, document):
        """Return a JSON document unchanged for nested JSON Schema validation tests."""
        return {"document": document}

    @api.model
    def _agent_api_test_dataset(self, name):
        """Return nested deterministic rows for Local Data Workspace integration tests."""
        return {
            "query": name,
            "items": [
                {"sku": "ROW-SECRET-A", "qty": 2.5, "detail": {"ok": True}},
                {"sku": "ROW-SECRET-B", "qty": 0.0, "detail": {"ok": False}},
            ],
        }

    @api.model
    def _agent_api_test_dataset_authorize_dataset(self, name):
        """Return a minimal current-user/query scope for Dataset reauthorization tests."""
        self.env["wd.agent.access"]._check_agent_capability("agent.use")
        return {"user_id": self.env.uid, "query": name}
