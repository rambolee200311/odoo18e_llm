from odoo import api, fields, models


class WdAgentAPITestState(models.Model):
    _name = "wd.agent.api.test.state"
    _description = "Isolated Business API Savepoint Test State"

    value = fields.Char(required=True)
    owner_id = fields.Many2one("res.users", index=True, ondelete="cascade")

    @api.model
    def _agent_api_test_create_and_fail(self, value, fail):
        self.env["wd.agent.api.access"]._check_api_access(
            "test.fixture.model_method", {"value": value, "fail": fail},
        )
        state = self.create({"value": value})
        if fail:
            raise ValueError("requested Model Method fixture failure")
        return {"id": state.id}
