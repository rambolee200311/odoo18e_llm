import io
import json
import logging
import zipfile
from uuid import uuid4

from odoo import Command, http
from odoo.tests.common import HttpCase
from odoo.tools.safe_eval import safe_eval


_logger = logging.getLogger(__name__)


class TestWdAgentExportRecordRuleProbe(HttpCase):
    def test_native_csv_xlsx_export_with_hidden_related_country(self):
        token = uuid4().hex[:10].upper()
        legacy_column = self.env.cr.execute("""
            SELECT is_nullable FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = 'res_partner'
              AND column_name = 'autopost_bills'
        """)
        legacy_column = self.env.cr.fetchone()
        if legacy_column and legacy_column[0] == "NO":
            self.env.cr.execute("ALTER TABLE res_partner ALTER COLUMN autopost_bills SET DEFAULT 'ask'")

        country_marker = f"CC03-RESTRICTED-COUNTRY-{token}"
        contact_marker = f"CC03-EXPORT-CONTACT-{token}"
        country = self.env["res.country"].sudo().create({
            "name": country_marker,
            "code": f"Q{token[0]}",
        })
        contact = self.env["res.partner"].sudo().create({
            "name": contact_marker,
            "country_id": country.id,
        })
        user_partner = self.env["res.partner"].sudo().create({"name": f"CC03-EXPORT-USER-{token}"})
        login = f"cc03-export-probe-{token.lower()}"
        password = f"Tmp-{uuid4().hex}"
        user = self.env["res.users"].sudo().create({
            "name": f"CC03 Export Probe {token}",
            "login": login,
            "password": password,
            "partner_id": user_partner.id,
            "groups_id": [Command.set([
                self.env.ref("base.group_user").id,
                self.env.ref("base.group_partner_manager").id,
                self.env.ref("base.group_allow_export").id,
            ])],
        })

        self.env["ir.rule"].sudo().create({
            "name": f"CC03 hide export relation {token}",
            "model_id": self.env["ir.model"]._get("res.country").id,
            "domain_force": "[(\"id\", \"!=\", %d)]" % country.id,
            "global": True,
            "perm_read": True,
            "perm_write": False,
            "perm_create": False,
            "perm_unlink": False,
        })

        for model_name in ("res.partner", "res.country"):
            model_id = self.env["ir.model"]._get(model_name).id
            grant = self.env["wd.agent.access"].sudo().search([("model_id", "=", model_id)], limit=1)
            if not grant:
                grant = self.env["wd.agent.access"].sudo().create({"model_id": model_id})
            grant.write({"active": True, "perm_read": True})

        # Model ACLs remain allowed; the one related Country record is hidden
        # only by its actual Record Rule.
        self.env["res.partner"].with_user(user).check_access("read")
        self.env["res.country"].with_user(user).check_access("read")
        self.assertEqual(
            self.env["res.partner"].with_user(user).search_count([("id", "=", contact.id)]),
            1,
        )
        self.assertEqual(
            self.env["res.country"].with_user(user).search_count([("id", "=", country.id)]),
            0,
        )
        self.authenticate(login, password)

        result = self.env["wd.agent.view.generator"].with_user(user).create_view(
            name=f"CC03 Export Rule Probe {token}",
            view_type="list",
            model="res.partner",
            domain=[("id", "=", contact.id)],
            fields=["name", "country_id"],
            order="id asc",
            run_key=f"cc03-export-rule-{token.lower()}",
        )
        action = self.env["ir.actions.act_window"].sudo().browse(result["action_id"])
        context = safe_eval(action.context or "{}")
        payload = json.dumps({
            "model": "res.partner",
            "fields": [
                {"name": "name", "label": "Contact"},
                {"name": "country_id/name", "label": "Country"},
            ],
            "ids": [contact.id],
            "domain": [],
            "import_compat": False,
            "context": context,
        })
        referer = {"Referer": f"{self.base_url()}/odoo/action-{action.id}"}

        csrf_token = http.Request.csrf_token(self)
        csv_response = self.url_open(
            "/web/export/csv",
            data={"data": payload, "csrf_token": csrf_token},
            headers=referer,
        )
        csv_content = csv_response.content.decode("utf-8-sig", errors="replace")

        xlsx_response = self.url_open(
            "/web/export/xlsx",
            data={"data": payload, "csrf_token": csrf_token},
            headers=referer,
        )
        xlsx_content = xlsx_response.content.decode("utf-8", errors="replace")
        if xlsx_response.status_code == 200:
            with zipfile.ZipFile(io.BytesIO(xlsx_response.content)) as workbook:
                xlsx_content = "\n".join(
                    workbook.read(name).decode("utf-8", errors="replace")
                    for name in workbook.namelist()
                    if name.endswith(".xml")
                )

        observation = {
            "user_uid": user.id,
            "agent_model_read": "allowed",
            "odoo_partner_model_acl": "allowed",
            "odoo_country_model_acl": "allowed",
            "related_country_record_rule": "denied",
            "csv_http_status": csv_response.status_code,
            "csv_has_restricted_country": country_marker in csv_content,
            "xlsx_http_status": xlsx_response.status_code,
            "xlsx_has_restricted_country": country_marker in xlsx_content,
        }
        _logger.warning("CC03_EXPORT_RELATED_RECORD_RULE_EVIDENCE %r", observation)
        self.assertEqual(csv_response.status_code, 500, observation)
        self.assertEqual(xlsx_response.status_code, 500, observation)
        self.assertNotIn(country_marker, csv_content)
        self.assertNotIn(country_marker, xlsx_content)
