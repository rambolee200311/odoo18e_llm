from odoo import http
from odoo.addons.onlyoffice_odoo.controllers.controllers import Onlyoffice_Connector


class WdAgentOnlyofficePreviewContext(Onlyoffice_Connector):
    """Load the website request context required by the existing preview layout."""

    @http.route(website=True)
    def preview(self, url, title):
        return super().preview(url, title)
