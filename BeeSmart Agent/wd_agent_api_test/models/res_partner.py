from odoo import api, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _agent_api_lookup_address(self, name):
        """Test-only private adapter; Odoo public RPC cannot invoke this entry."""
        self.env["wd.agent.api.access"]._check_api_access(
            "partner.lookup_address", {"name": name},
        )
        return self._api_lookup_address_impl(name)

    def _api_lookup_address_impl(self, name):
        partners = self.env["res.partner"].search(
            [("name", "ilike", name)], order="id asc", limit=1,
        )
        if not partners:
            return {}
        values = partners.read(["street", "street2", "city", "zip", "country_id"], load=False)[0]
        country_name = False
        country_code = False
        country_value = values.get("country_id")
        country_id = country_value[0] if isinstance(country_value, (list, tuple)) else country_value
        if country_id:
            countries = self.env["res.country"].browse(country_id).read(["name", "code"], load=False)
            if countries:
                country_name = countries[0].get("name") or False
                country_code = countries[0].get("code") or False
        return {
            "street": values.get("street") or False,
            "street2": values.get("street2") or False,
            "city": values.get("city") or False,
            "zip": values.get("zip") or False,
            "country_name": country_name,
            "country_code": country_code,
        }
