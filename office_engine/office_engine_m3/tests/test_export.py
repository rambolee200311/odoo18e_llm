"""验证 M3 数据收集、handoff、工作簿核验与 Candidate 生命周期。"""

import hashlib
import json
import re
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from odoo.tests import TransactionCase

from odoo.addons.office_engine_m2.services.edit_orchestrator import dispatch_office_action
from odoo.addons.office_engine_m2.tests.support import WorkbookVersionFixtures

from ..services.dataset_collector import _read_pages, collect_export_dataset
from ..services.data_handoff import build_provider_instruction
from ..services.export_verification import verify_export_workbook


MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class _HostedCIFixtureAdapter:
    """为导出集成测试提供确定性的 Hosted Code Interpreter 替身。"""
    def __init__(self, *, root_parent_identity=False, root_parent_value=None, workbook_factory=None):
        self.calls = []
        self.root_parent_identity = root_parent_identity
        self.root_parent_value = root_parent_value
        self.workbook_factory = workbook_factory

    def execute(self, **kwargs):
        """解析交接数据并返回合成 Candidate；可由工作簿工厂按收集结果生成测试文件。"""
        self.calls.append(kwargs)
        self.asserted = True
        match = re.search(r"<office_export_handoff>(.*?)</office_export_handoff>", kwargs["instruction"], re.S)
        envelope = json.loads(match.group(1))
        payload = envelope["dataset"]
        if self.workbook_factory:
            content = self.workbook_factory(payload)
            return SimpleNamespace(
                operation_status="candidate_received",
                candidate_bytes=content,
                candidate_sha256=hashlib.sha256(content).hexdigest(),
                input_sha256=kwargs.get("input_sha256"),
                provider_response_id="synthetic-response",
                request_id="synthetic-request",
                tool_call_ids=("synthetic-tool-call",),
                provider_file_ids=("synthetic-file",),
                provider_filename="export.xlsx",
                usage={"input_tokens": 100, "output_tokens": 50},
                duration_ms=25,
                cleanup_state="completed",
                error=None,
                to_dict=lambda: {"operation_status": "candidate_received", "candidate_present": True},
            )
        workbook = Workbook()
        workbook.remove(workbook.active)
        for table in payload["tables"]:
            sheet = workbook.create_sheet(table["name"])
            labels = [column["label"] for column in table["columns"]]
            identity_headers = (["__office_parent_id", "__office_record_id"] if self.root_parent_identity else [
                "__office_record_id"
            ]) if table["source"] == "root" else [
                "__office_parent_id", "__office_record_id"
            ]
            sheet.append(labels + identity_headers)
            if table["source"] == "root":
                records = payload["root"]["records"]
                pairs = [(False, row["id"], row) for row in records]
            else:
                relation = payload["relations"][table["source"]]
                by_id = {row["id"]: row for row in relation["records"]}
                pairs = [(parent_id, record_id, by_id[record_id]) for parent_id, record_id in relation["pairs"]]
            for parent_id, record_id, record in pairs:
                visible = [record.get(column["source_field"]) for column in table["columns"]]
                if table["source"] == "root":
                    sheet.append(visible + ([self.root_parent_value, record_id] if self.root_parent_identity else [record_id]))
                else:
                    sheet.append(visible + [parent_id, record_id])
            for index in range(len(labels) + 1, len(labels) + len(identity_headers) + 1):
                sheet.column_dimensions[get_column_letter(index)].hidden = True
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        content = stream.getvalue()
        return SimpleNamespace(
            operation_status="candidate_received",
            candidate_bytes=content,
            candidate_sha256=hashlib.sha256(content).hexdigest(),
            input_sha256=kwargs.get("input_sha256"),
            provider_response_id="synthetic-response",
            request_id="synthetic-request",
            tool_call_ids=("synthetic-tool-call",),
            provider_file_ids=("synthetic-file",),
            provider_filename="export.xlsx",
            usage={"input_tokens": 100, "output_tokens": 50},
            duration_ms=25,
            cleanup_state="completed",
            error=None,
            to_dict=lambda: {"operation_status": "candidate_received", "candidate_present": True},
        )


class TestM3Export(WorkbookVersionFixtures, TransactionCase):
    """覆盖 M3 导出收集、交接、结果核验及 Candidate 状态的事务测试。"""
    def _owner_env(self):
        return self.env(user=self.owner.id, context={"allowed_company_ids": [self.owner.company_id.id]})

    def _make_thread(self, env):
        return env["llm.thread"].create({
            "name": "M3 export " + uuid4().hex,
            "provider_id": self.provider.id,
            "model_id": self.model.id,
        })

    def _user(self, thread, text):
        return thread.message_post(body=text, llm_role="user", author_id=thread.env.user.partner_id.id)

    def _tool(self, thread):
        return thread.message_post(
            body="office",
            llm_role="tool",
            author_id=False,
            body_json={"type": "tool_execution", "tool_name": "office", "status": "completed"},
        )

    def _store_result(self, tool_message, result):
        tool_message.write({"body_json": {
            "type": "tool_execution",
            "tool_name": "office",
            "status": "completed",
            "result": result,
        }})

    @staticmethod
    def _root_plan(record_ids, *, page_size=100):
        return {
            "source_query": {
                "model": "res.partner",
                "domain": [["id", "in", record_ids]],
                "fields": ["name", "email"],
                "order": "id asc",
            },
            "collections": [],
            "tables": [{
                "name": "Records",
                "source": "root",
                "columns": [
                    {"label": "Name", "source_field": "name"},
                    {"label": "Email", "source_field": "email"},
                ],
            }],
            "verification_profile": "record_projection",
            "page_size": page_size,
        }

    def test_existing_office_tool_schema_adds_export_records(self):
        office_tools = self.env["llm.tool"].search([("name", "=", "office")])
        self.assertEqual(len(office_tools), 1)
        schema = office_tools.get_input_schema()
        self.assertEqual(
            schema["properties"]["action"]["enum"],
            ["status", "create", "edit", "accept", "reject", "finalize", "export_records"],
        )
        for name in ("workbook_source", "source_query", "collections", "tables", "verification_profile"):
            self.assertIn(name, schema["properties"])
            self.assertIn(name, schema["required"])
        table_column_schema = schema["properties"]["tables"]["anyOf"][0]["items"]["properties"]["columns"]["items"]
        self.assertIn("aggregate_operation", table_column_schema["properties"])
        self.assertNotIn("aggregate_operation", table_column_schema["required"])

    def test_openai_provider_formats_the_effective_m3_office_schema(self):
        office_tool = self.env["llm.tool"].search([("name", "=", "office")], limit=1)
        formatted = self.provider._openai_format_tool(office_tool)
        parameters = formatted["function"]["parameters"]

        self.assertIn("export_records", parameters["properties"]["action"]["enum"])
        for name in ("workbook_source", "source_query", "collections", "tables", "verification_profile"):
            self.assertIn(name, parameters["properties"])
            self.assertIn(name, parameters["required"])
        table_column_schema = parameters["properties"]["tables"]["anyOf"][0]["items"]["properties"]["columns"]["items"]
        self.assertIn("aggregate_operation", table_column_schema["properties"])
        self.assertNotIn("aggregate_operation", table_column_schema["required"])

    def test_record_projection_handoff_requires_exact_source_cell_copy(self):
        payload = json.dumps({"tables": [], "root": {"records": []}}, separators=(",", ":")).encode()
        instruction, digest, instruction_bytes = build_provider_instruction(
            "Export the requested records.",
            {"payload": payload, "handoff_sha256": hashlib.sha256(payload).hexdigest()},
            input_sha256="0" * 64,
        )

        self.assertIn("copy the value directly from the exact source record", instruction)
        self.assertIn("Do not perform business calculations", instruction)
        self.assertIn("compare every planned cell, row identity, and parent-child identity", instruction)
        self.assertIn("each planned column with aggregate_operation is a metric", instruction)
        self.assertIn("each planned column without aggregate_operation is a grouping key", instruction)
        self.assertEqual(len(digest), 64)
        self.assertEqual(instruction_bytes, len(instruction.encode()))

    def test_paging_count_drift_and_duplicate_identity_are_rejected(self):
        from odoo.exceptions import ValidationError

        class _PagedModel:
            def __init__(self, pages):
                self.pages = pages

            def search_count(self, domain):
                return 3

            def search_read(self, domain, *, fields, limit, offset, order):
                return self.pages.get(offset, [])

        cases = [
            (
                _PagedModel({0: [{"id": 1}, {"id": 2}], 2: []}),
                "no progress",
            ),
            (
                _PagedModel({0: [{"id": 1}, {"id": 2}], 2: [{"id": 2}, {"id": 3}]}),
                "missing or duplicate record identity",
            ),
        ]
        for model, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(ValidationError, error):
                _read_pages(model, [], ["name"], "id asc", page_size=2, max_rows=10)

    def test_148_records_are_collected_as_100_plus_48(self):
        records = self.env["res.partner"].create([
            {"name": f"M3 synthetic partner {index:03d}", "email": f"m3-{uuid4().hex}@example.invalid"}
            for index in range(148)
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env,
            plan["source_query"],
            plan["collections"],
            plan["tables"],
            plan["verification_profile"],
            page_size=100,
        )
        self.assertEqual(collected["root_count"], 148)
        self.assertEqual(collected["root_page_count"], 2)
        self.assertEqual([len(collected["dataset"]["root"]["records"][:100]), len(collected["dataset"]["root"]["records"][100:])], [100, 48])
        self.assertEqual(len({row["id"] for row in collected["dataset"]["root"]["records"]}), 148)
        self.assertEqual(len(collected["handoff_sha256"]), 64)
        self.assertEqual(collected["source_view"], "single_odoo_transaction")
        self.assertEqual(collected["read_consistency"], "repeatable_read")
        self.assertLessEqual(collected["collection_started_at"], collected["collection_completed_at"])
        self.assertEqual(len(collected["security_scope_sha256"]), 64)

    def test_larger_bounded_dataset_spans_more_than_two_pages(self):
        records = self.env["res.partner"].create([
            {"name": f"M3 larger synthetic partner {index:03d} {uuid4().hex[:8]}"}
            for index in range(251)
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"],
            plan["verification_profile"], page_size=100,
        )
        identities = [row["id"] for row in collected["dataset"]["root"]["records"]]
        self.assertEqual(collected["root_count"], 251)
        self.assertEqual(collected["root_page_count"], 3)
        self.assertEqual(len(identities), 251)
        self.assertEqual(len(set(identities)), 251)

    def test_many2many_and_one2many_relations_are_batch_collected_with_parent_pairs(self):
        env = self._owner_env()
        category_model = self.env["res.partner.category"]
        categories = category_model.create([{"name": "M3 Cat A " + uuid4().hex}, {"name": "M3 Cat B " + uuid4().hex}])
        parents = self.env["res.partner"].create([
            {"name": "M3 Parent A " + uuid4().hex},
            {"name": "M3 Parent B " + uuid4().hex},
        ])
        parents[0].write({"category_id": [(6, 0, categories.ids)]})
        parents[1].write({"category_id": [(6, 0, categories[:1].ids)]})
        parents.write({"user_id": self.owner.id})
        children = self.env["res.partner"].create([
            {"name": "M3 Child " + uuid4().hex, "parent_id": parents[0].id},
        ])
        source_query = {
            "model": "res.partner",
            "domain": [["id", "in", parents.ids]],
            "fields": ["name"],
            "order": "id asc",
        }
        collections = [
            {
                "key": "categories",
                "relation_field": "category_id",
                "relation_model": "res.partner.category",
                "inverse_field": None,
                "fields": ["name"],
                "order": "id asc",
            },
            {
                "key": "children",
                "relation_field": "child_ids",
                "relation_model": "res.partner",
                "inverse_field": "parent_id",
                "fields": ["name"],
                "order": "id asc",
            },
            {
                "key": "salesperson",
                "relation_field": "user_id",
                "relation_model": "res.users",
                "inverse_field": None,
                "fields": ["name"],
                "order": "id asc",
            },
        ]
        tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Categories", "source": "categories", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Salespersons", "source": "salesperson", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        collected = collect_export_dataset(env, source_query, collections, tables, "record_projection", page_size=2)
        self.assertEqual(collected["relation_pair_count"], 6)
        self.assertEqual(
            {tuple(pair) for pair in collected["dataset"]["relations"]["categories"]["pairs"]},
            {(parents[0].id, categories[0].id), (parents[0].id, categories[1].id), (parents[1].id, categories[0].id)},
        )
        self.assertEqual(collected["dataset"]["relations"]["children"]["pairs"], [[parents[0].id, children.id]])
        self.assertEqual(
            collected["dataset"]["relations"]["salesperson"]["pairs"],
            [[parents[0].id, self.owner.id], [parents[1].id, self.owner.id]],
        )

    def test_new_export_candidate_waits_for_accept_then_finalize(self):
        partners = self.env["res.partner"].create([
            {"name": f"M3 lifecycle partner {index:03d}", "email": f"m3-life-{uuid4().hex}@example.invalid"}
            for index in range(148)
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        intent = self._user(thread, "Export all 148 synthetic partners with their names and emails.")
        tool_message = self._tool(thread)
        plan = self._root_plan(partners.ids)
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self._store_result(tool_message, result)
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(result["workbook_source"], "new")
        self.assertEqual(result["source_record_count"], 148)
        self.assertEqual(result["projection_verification"]["projected_rows"], 148)
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)
        self.assertEqual(candidate.state, "partially_verified")
        self.assertFalse(candidate.input_attachment_id)
        self.assertFalse(candidate.input_sha256)
        self.assertEqual(candidate.intent_message_id, intent)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["schema_version"], "office.data-handoff-receipt.v3")
        self.assertEqual(receipt["source"]["kind"], "new")
        self.assertEqual(receipt["source"]["root_count"], 148)
        self.assertEqual(receipt["source"]["collected_count"], 148)
        self.assertEqual(receipt["workbook"]["expected_records"], 148)
        self.assertEqual(receipt["workbook"]["matched_records"], 148)
        self.assertEqual(receipt["output_sha256"], candidate.output_sha256)
        self.assertEqual(receipt["freshness"], {"checked_at_collection": True, "requeried_before_accept": False})
        self.assertEqual(receipt["collection_window"]["source_view"], "single_odoo_transaction")
        self.assertEqual(receipt["handoff"]["profile"], "hosted_ci_instruction_json_v1")
        self.assertEqual(adapter.calls[0]["operation"], "edit")
        envelope = json.loads(re.search(
            r"<office_export_handoff>(.*?)</office_export_handoff>", adapter.calls[0]["instruction"], re.S
        ).group(1))
        self.assertEqual(envelope["carrier_sha256"], hashlib.sha256(adapter.calls[0]["input_xlsx"]).hexdigest())
        self.assertEqual(receipt["handoff"]["provider_input_sha256"], envelope["carrier_sha256"])
        self.assertEqual(result["provider_input_sha256"], envelope["carrier_sha256"])
        carrier = load_workbook(BytesIO(adapter.calls[0]["input_xlsx"]), read_only=True)
        self.assertEqual(carrier.sheetnames, ["Sheet1"])
        self.assertIsNone(next(carrier["Sheet1"].iter_rows(values_only=True), None))
        carrier.close()

        accept_intent = self._user(thread, "接受")
        accept_tool = self._tool(thread)
        accepted = dispatch_office_action(
            env, thread, accept_tool, "accept", candidate_version_id=candidate.id
        )
        self._store_result(accept_tool, accepted)
        session.invalidate_recordset()
        candidate.invalidate_recordset()
        self.assertEqual(accepted["operation_status"], "accepted_current", accepted)
        self.assertEqual(candidate.state, "accepted_current")
        self.assertEqual(session.current_version_id, candidate)
        self.assertEqual(session.last_valid_version_id, candidate)
        self.assertEqual(candidate.acceptance_authorization_message_id, accept_intent)
        self.assertEqual(session.document_revision, 1)
        self._user(thread, "交付最终文件")
        finalize_tool = self._tool(thread)
        finalized = dispatch_office_action(env, thread, finalize_tool, "finalize")
        session.invalidate_recordset()
        candidate.invalidate_recordset()
        self.assertEqual(finalized["operation_status"], "finalized", finalized)
        self.assertEqual(candidate.state, "finalized")
        self.assertEqual(candidate.final_attachment_id, candidate.output_attachment_id)
        self.assertEqual(hashlib.sha256(candidate.final_attachment_id.raw).hexdigest(), candidate.output_sha256)
        self.assertEqual(session.current_version_id, candidate)
        self.assertEqual(session.last_valid_version_id, candidate)
        self.assertEqual(session.document_revision, 1)

    def test_current_export_uses_m2_edit_candidate_and_keeps_current_until_accept(self):
        env, session, thread, _source_message, _source, _request, _output, parent = self._versioned_session_fixture()
        partners = self.env["res.partner"].create([
            {"name": f"M3 current export contact {i:03d} {uuid4().hex[:8]}", "email": f"m3-cur-{uuid4().hex}@example.invalid"}
            for i in range(3)
        ])
        self._user(thread, "Add all three synthetic contacts to the current workbook.")
        tool_message = self._tool(thread)
        plan = self._root_plan(partners.ids)
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "current",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self._store_result(tool_message, result)
        session.invalidate_recordset()
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(candidate.version_kind, "edit")
        self.assertEqual(candidate.parent_version_id, parent)
        self.assertEqual(candidate.input_attachment_id, parent.output_attachment_id)
        self.assertEqual(candidate.input_sha256, parent.output_sha256)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["source"]["kind"], "current")
        self.assertEqual(receipt["handoff"]["provider_input_sha256"], parent.output_sha256)
        self.assertEqual(session.current_version_id, parent)
        self.assertEqual(session.document_revision, 1)

        self._user(thread, "接受")
        accept_tool = self._tool(thread)
        accepted = dispatch_office_action(
            env, thread, accept_tool, "accept", candidate_version_id=candidate.id
        )
        self._store_result(accept_tool, accepted)
        session.invalidate_recordset()
        candidate.invalidate_recordset()
        self.assertEqual(accepted["operation_status"], "accepted_current", accepted)
        self.assertEqual(session.current_version_id, candidate)
        self.assertEqual(session.document_revision, 2)
        self._user(thread, "交付最终文件")
        finalize_tool = self._tool(thread)
        finalized = dispatch_office_action(env, thread, finalize_tool, "finalize")
        session.invalidate_recordset()
        candidate.invalidate_recordset()
        self.assertEqual(finalized["operation_status"], "finalized", finalized)
        self.assertEqual(candidate.state, "finalized")
        self.assertEqual(candidate.final_attachment_id, candidate.output_attachment_id)
        self.assertEqual(hashlib.sha256(candidate.final_attachment_id.raw).hexdigest(), candidate.output_sha256)
        self.assertEqual(session.current_version_id, candidate)
        self.assertEqual(session.last_valid_version_id, candidate)
        self.assertEqual(session.document_revision, 2)

    def test_reject_new_export_candidate_keeps_session_unmodified(self):
        partner = self.env["res.partner"].create({
            "name": "M3 rejected export contact " + uuid4().hex,
            "email": f"m3-reject-{uuid4().hex}@example.invalid",
        })
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self._store_result(tool_message, result)
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(candidate.state, "partially_verified")
        before = (session.current_version_id.id, session.last_valid_version_id.id, session.document_revision)
        self.assertEqual(before, (False, False, 0))

        self._user(thread, "拒绝")
        reject_tool = self._tool(thread)
        rejected = dispatch_office_action(
            env, thread, reject_tool, "reject", candidate_version_id=candidate.id
        )
        self._store_result(reject_tool, rejected)
        session.invalidate_recordset()
        candidate.invalidate_recordset()
        self.assertEqual(rejected["operation_status"], "candidate_rejected", rejected)
        self.assertEqual(candidate.state, "rejected")
        self.assertEqual(
            (session.current_version_id.id, session.last_valid_version_id.id, session.document_revision),
            before,
        )

    def test_resource_limit_fails_before_session_or_provider_dispatch(self):
        partners = self.env["res.partner"].create([
            {"name": "M3 over-limit " + uuid4().hex},
            {"name": "M3 over-limit " + uuid4().hex},
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the bounded synthetic contacts.")
        tool_message = self._tool(thread)
        plan = self._root_plan(partners.ids)
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with (
            patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_ROOT_ROWS", 1),
            patch(
                "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
            ),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(result["operation_status"], "export_rejected", result)
        self.assertFalse(adapter.calls)
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", thread.id)]))

        byte_thread = self._make_thread(env)
        self._user(byte_thread, "Export the contacts within the payload budget.")
        byte_tool_message = self._tool(byte_thread)
        byte_adapter = _HostedCIFixtureAdapter()
        with (
            patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_HANDOFF_BYTES", 1),
            patch(
                "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                return_value=(byte_adapter, object(), "synthetic-route-b", SimpleNamespace()),
            ),
        ):
            byte_result = office_tool.with_context(message=byte_tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(byte_result["operation_status"], "export_rejected", byte_result)
        self.assertFalse(byte_adapter.calls)
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", byte_thread.id)]))

    def test_query_page_failure_is_reported_without_candidate_creation(self):
        from odoo.exceptions import ValidationError

        partner = self.env["res.partner"].create({"name": "M3 query failure " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with (
            patch("odoo.addons.office_engine_m3.services.dataset_collector._read_pages", side_effect=ValidationError("Synthetic page failure")),
            patch(
                "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
            ),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(result["operation_status"], "export_rejected", result)
        self.assertFalse(adapter.calls)
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", thread.id)]))

    def test_handoff_fault_fails_closed_before_session_provider_or_candidate(self):
        """验证普通用户 Thread 的隔离 handoff 故障会在 Hosted CI 前停止。"""
        partner = self.env["res.partner"].create({"name": "M4 handoff fault " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("office_engine.m4_tv.test_fault", json.dumps({
            "fault": "handoff_interruption",
            "thread_id": thread.id,
        }))

        with TemporaryDirectory() as directory:
            audit_path = Path(directory) / "faults.jsonl"
            with (
                patch.dict("os.environ", {
                    "OFFICE_M4_TV_TEST_HOOKS": "1",
                    "OFFICE_M4_TV_FAULT_AUDIT_PATH": str(audit_path),
                }),
                patch(
                    "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                    return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
                ),
            ):
                result = office_tool.with_context(message=tool_message).execute({
                    "action": "export_records",
                    "candidate_version_id": None,
                    "confirmation_required": None,
                    "confirmation_reason": None,
                    "workbook_source": "new",
                    "source_query": plan["source_query"],
                    "collections": [],
                    "tables": plan["tables"],
                    "verification_profile": plan["verification_profile"],
                })

            fault_rows = [json.loads(line) for line in audit_path.read_text().splitlines() if line.strip()]

        self.assertEqual(result["operation_status"], "export_rejected", result)
        self.assertIn("interrupted before Hosted Code Interpreter handoff", result["message"])
        self.assertFalse(adapter.calls)
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", thread.id)]))
        self.assertFalse(env["office.workbook.version"].search([("thread_id", "=", thread.id)]))
        self.assertFalse(params.get_param("office_engine.m4_tv.test_fault"))
        self.assertEqual(len(fault_rows), 1)
        self.assertEqual(fault_rows[0]["thread_id"], thread.id)
        self.assertEqual(fault_rows[0]["stage"], "after_complete_collection_before_hosted_ci")

    def test_relation_row_limit_fails_before_provider_dispatch(self):
        categories = self.env["res.partner.category"].create([
            {"name": "M3 relation cap A " + uuid4().hex},
            {"name": "M3 relation cap B " + uuid4().hex},
        ])
        partners = self.env["res.partner"].create([
            {"name": "M3 relation cap parent A " + uuid4().hex},
            {"name": "M3 relation cap parent B " + uuid4().hex},
        ])
        partners[0].write({"category_id": [(6, 0, categories.ids)]})
        partners[1].write({"category_id": [(6, 0, categories[:1].ids)]})
        source_query = {
            "model": "res.partner",
            "domain": [["id", "in", partners.ids]],
            "fields": ["name"],
            "order": "id asc",
        }
        collections = [{
            "key": "categories",
            "relation_field": "category_id",
            "relation_model": "res.partner.category",
            "inverse_field": None,
            "fields": ["name"],
            "order": "id asc",
        }]
        tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Categories", "source": "categories", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic parents and related categories.")
        tool_message = self._tool(thread)
        adapter = _HostedCIFixtureAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with (
            patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_RELATION_ROWS", 1),
            patch(
                "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
            ),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": source_query,
                "collections": collections,
                "tables": tables,
                "verification_profile": "record_projection",
            })
        self.assertEqual(result["operation_status"], "export_rejected", result)
        self.assertFalse(adapter.calls)
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", thread.id)]))

    def test_indeterminate_provider_attempt_is_not_silently_replayed(self):
        partner = self.env["res.partner"].create({"name": "M3 indeterminate provider " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        plan = self._root_plan([partner.id])

        class _IndeterminateAdapter:
            def __init__(self):
                self.calls = []

            def execute(self, **kwargs):
                self.calls.append(kwargs)
                result = SimpleNamespace(
                    operation_status="indeterminate",
                    candidate_bytes=None,
                    error=SimpleNamespace(category="provider_connection_or_timeout", retry_decision="not_automatic"),
                    to_dict=lambda: {"operation_status": "indeterminate", "candidate_present": False},
                )
                return result

        adapter = _IndeterminateAdapter()
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            first_tool_message = self._tool(thread)
            first = office_tool.with_context(message=first_tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
            second_tool_message = self._tool(thread)
            second = office_tool.with_context(message=second_tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(first["operation_status"], "provider_export_unavailable", first)
        self.assertEqual(second["operation_status"], "provider_outcome_unknown", second)
        self.assertEqual(len(adapter.calls), 1)
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        version = env["office.workbook.version"].search([("session_id", "=", session.id)], limit=1)
        self.assertEqual(version.state, "verifying")
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)

    def test_invalid_provider_projection_is_failed_without_advancing_current(self):
        partner = self.env["res.partner"].create({"name": "M3 invalid projection " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])
        adapter = _HostedCIFixtureAdapter(root_parent_identity=True, root_parent_value=partner.id)
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(result["operation_status"], "export_integrity_failed", result)
        self.assertEqual(len(adapter.calls), 1)
        candidate = env["office.workbook.version"].browse(result["version_id"])
        session = candidate.session_id
        self.assertEqual(candidate.state, "failed")
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)

    def test_projection_verifier_rejects_missing_or_duplicate_identity(self):
        records = self.env["res.partner"].create([
            {"name": "M3 verify A " + uuid4().hex},
            {"name": "M3 verify B " + uuid4().hex},
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
        )
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Records"
        sheet.append(["Name", "Email", "__office_record_id"])
        for row in collected["dataset"]["root"]["records"]:
            sheet.append([row["name"], row["email"], row["id"]])
        sheet.append([collected["dataset"]["root"]["records"][0]["name"], None, records[0].id])
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        with self.assertRaisesRegex(Exception, "missing or extra data row"):
            verify_export_workbook(stream.getvalue(), "candidate.xlsx", collected)

    def test_projection_verifier_accepts_blank_auxiliary_columns_without_weakening_data_checks(self):
        records = self.env["res.partner"].create([
            {"name": "M3 aux-column A " + uuid4().hex, "email": f"aux-a-{uuid4().hex}@example.invalid"},
            {"name": "M3 aux-column B " + uuid4().hex, "email": f"aux-b-{uuid4().hex}@example.invalid"},
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
        )

        def build_book(*, parent_value=None, helper_value=None, duplicate_identity=False, wrong_email=False):
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Records"
            sheet.append(["__office_parent_id", "Name", "Trace helper", "__office_record_id", "Email"])
            for index, row in enumerate(collected["dataset"]["root"]["records"]):
                email = row["email"] + ".wrong" if wrong_email and index == 0 else row["email"]
                sheet.append([
                    parent_value,
                    row["name"],
                    helper_value,
                    records[0].id if duplicate_identity and index == 1 else row["id"],
                    email,
                ])
            stream = BytesIO()
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        result = verify_export_workbook(build_book(), "candidate.xlsx", collected)
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["projected_rows"], 2)
        with self.assertRaisesRegex(Exception, "unplanned helper columns"):
            verify_export_workbook(build_book(helper_value="unexpected"), "candidate.xlsx", collected)
        with self.assertRaisesRegex(Exception, "parent identity column must be blank"):
            verify_export_workbook(build_book(parent_value=records[0].id), "candidate.xlsx", collected)
        with self.assertRaisesRegex(Exception, "missing, duplicate, or misassociated identity"):
            verify_export_workbook(build_book(duplicate_identity=True), "candidate.xlsx", collected)
        with self.assertRaisesRegex(Exception, "selected source value"):
            verify_export_workbook(build_book(wrong_email=True), "candidate.xlsx", collected)

    def test_projection_verifier_compares_xlsx_date_as_calendar_date(self):
        table = {
            "name": "Records",
            "source": "root",
            "columns": [{"label": "Date", "source_field": "date"}],
        }
        collected = {
            "plan": {
                "verification_profile": "record_projection",
                "tables": [table],
                "field_types": {"date": "date"},
            },
            "dataset": {
                "root": {
                    "fields": ["id", "date"],
                    "records": [{"id": 1, "date": date(2026, 10, 1)}],
                },
            },
        }

        def build_book(cell_date):
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Records"
            sheet.append(["Date", "__office_record_id"])
            sheet.append([cell_date, 1])
            stream = BytesIO()
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        result = verify_export_workbook(
            build_book(datetime(2026, 10, 1)), "candidate.xlsx", collected
        )
        self.assertTrue(result["identity_verified"])
        with self.assertRaisesRegex(Exception, "selected source value"):
            verify_export_workbook(build_book(datetime(2026, 10, 2)), "candidate.xlsx", collected)

    def test_relation_projection_rejects_missing_or_misassociated_child_rows(self):
        categories = self.env["res.partner.category"].create([
            {"name": "M3 relation verifier A " + uuid4().hex},
            {"name": "M3 relation verifier B " + uuid4().hex},
        ])
        parents = self.env["res.partner"].create([
            {"name": "M3 relation verifier parent A " + uuid4().hex},
            {"name": "M3 relation verifier parent B " + uuid4().hex},
        ])
        parents[0].write({"category_id": [(6, 0, categories.ids)]})
        parents[1].write({"category_id": [(6, 0, categories[:1].ids)]})
        source_query = {
            "model": "res.partner",
            "domain": [["id", "in", parents.ids]],
            "fields": ["name"],
            "order": "id asc",
        }
        collections = [{
            "key": "categories",
            "relation_field": "category_id",
            "relation_model": "res.partner.category",
            "inverse_field": None,
            "fields": ["name"],
            "order": "id asc",
        }]
        tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Categories", "source": "categories", "columns": [{"label": "Category", "source_field": "name"}]},
        ]
        with patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_RELATION_ROWS", 3):
            collected = collect_export_dataset(
                self.env, source_query, collections, tables, "record_projection"
            )
        dataset = collected["dataset"]
        self.assertEqual(dataset["relations"]["categories"]["record_count"], 2)
        self.assertEqual(dataset["relations"]["categories"]["pair_count"], 3)

        def workbook_bytes(*, omit_pair=False, misassociate=False):
            workbook = Workbook()
            root_sheet = workbook.active
            root_sheet.title = "Parents"
            root_sheet.append(["Name", "__office_record_id"])
            for row in dataset["root"]["records"]:
                root_sheet.append([row["name"], row["id"]])
            relation_sheet = workbook.create_sheet("Categories")
            relation_sheet.append(["Category", "__office_parent_id", "__office_record_id"])
            child_by_id = {row["id"]: row for row in dataset["relations"]["categories"]["records"]}
            pairs = dataset["relations"]["categories"]["pairs"]
            for index, (parent_id, child_id) in enumerate(pairs):
                if omit_pair and index == len(pairs) - 1:
                    continue
                if misassociate and index == 0:
                    parent_id = parents[1].id
                relation_sheet.append([child_by_id[child_id]["name"], parent_id, child_id])
            stream = BytesIO()
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        self.assertEqual(verify_export_workbook(workbook_bytes(), "relations.xlsx", collected)["projected_rows"], 5)
        with self.assertRaisesRegex(Exception, "missing or extra data row"):
            verify_export_workbook(workbook_bytes(omit_pair=True), "relations.xlsx", collected)
        with self.assertRaisesRegex(Exception, "misassociated identity"):
            verify_export_workbook(workbook_bytes(misassociate=True), "relations.xlsx", collected)

    def test_handoff_digest_mismatch_stops_before_provider_and_candidate_creation(self):
        from odoo.exceptions import ValidationError
        from ..services.export_orchestrator import execute_export_records

        partner = self.env["res.partner"].create({"name": "M3 bad handoff digest " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])
        collected = collect_export_dataset(
            env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
        )
        tampered = dict(collected, handoff_sha256="0" * 64)
        adapter = _HostedCIFixtureAdapter()
        with (
            patch("odoo.addons.office_engine_m3.services.export_orchestrator.collect_export_dataset", return_value=tampered),
            self.assertRaisesRegex(ValidationError, "handoff digest"),
        ):
            execute_export_records(
                env, thread, tool_message,
                workbook_source="new",
                source_query=plan["source_query"],
                collections=plan["collections"],
                tables=plan["tables"],
                verification_profile=plan["verification_profile"],
                adapter=adapter,
                provider_client=object(),
                model="synthetic-route-b",
                limits=SimpleNamespace(),
            )
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        self.assertTrue(session)
        self.assertFalse(env["office.workbook.version"].search([("session_id", "=", session.id)]))
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)
        self.assertFalse(adapter.calls)

    def test_provider_without_usable_candidate_is_failed_without_advancing_current(self):
        partner = self.env["res.partner"].create({"name": "M3 provider no output " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])

        class _NoOutputAdapter:
            def execute(self, **_kwargs):
                return SimpleNamespace(
                    operation_status="failed",
                    candidate_bytes=None,
                    error=SimpleNamespace(category="xlsx_output_missing_or_ambiguous"),
                    to_dict=lambda: {"operation_status": "failed", "candidate_present": False},
                )

        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(_NoOutputAdapter(), object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": plan["source_query"],
                "collections": plan["collections"],
                "tables": plan["tables"],
                "verification_profile": plan["verification_profile"],
            })
        self.assertEqual(result["operation_status"], "provider_export_unavailable", result)
        version = env["office.workbook.version"].browse(result["version_id"])
        session = version.session_id
        self.assertEqual(version.state, "failed")
        self.assertFalse(version.output_attachment_id)
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)

    def test_root_and_handoff_resource_limits_accept_exact_boundary(self):
        from odoo.exceptions import ValidationError

        partners = self.env["res.partner"].create([
            {"name": "M3 resource boundary A " + uuid4().hex},
            {"name": "M3 resource boundary B " + uuid4().hex},
        ])
        plan = self._root_plan(partners.ids)
        initial = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
        )
        with patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_ROOT_ROWS", 2):
            at_root_limit = collect_export_dataset(
                self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
            )
        self.assertEqual(at_root_limit["root_count"], 2)
        with patch(
            "odoo.addons.office_engine_m3.services.dataset_collector._MAX_HANDOFF_BYTES",
            initial["payload_bytes"],
        ):
            at_payload_limit = collect_export_dataset(
                self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
            )
        self.assertEqual(at_payload_limit["payload_bytes"], initial["payload_bytes"])
        with patch(
            "odoo.addons.office_engine_m3.services.dataset_collector._MAX_HANDOFF_BYTES",
            initial["payload_bytes"] - 1,
        ), self.assertRaisesRegex(ValidationError, "configured handoff byte limit"):
            collect_export_dataset(
                self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
            )

    def test_collector_fails_closed_for_missing_related_rows_and_wrong_inverse(self):
        from odoo.exceptions import ValidationError
        from ..services import dataset_collector

        category = self.env["res.partner.category"].create({"name": "M3 inaccessible category " + uuid4().hex})
        m2m_parent = self.env["res.partner"].create({"name": "M3 invisible relation parent " + uuid4().hex})
        m2m_parent.write({"category_id": [(6, 0, category.ids)]})
        m2m_query = {
            "model": "res.partner", "domain": [["id", "in", m2m_parent.ids]],
            "fields": ["name"], "order": "id asc",
        }
        m2m_collections = [{
            "key": "categories", "relation_field": "category_id", "relation_model": "res.partner.category",
            "inverse_field": None, "fields": ["name"], "order": "id asc",
        }]
        m2m_tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Categories", "source": "categories", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        original_read_pages = dataset_collector._read_pages

        def hide_related_rows(model, domain, fields, order, **kwargs):
            if model._name == "res.partner.category":
                return [], 0, 1
            return original_read_pages(model, domain, fields, order, **kwargs)

        with patch("odoo.addons.office_engine_m3.services.dataset_collector._read_pages", side_effect=hide_related_rows):
            with self.assertRaisesRegex(ValidationError, "related records visible to this user"):
                collect_export_dataset(self.env, m2m_query, m2m_collections, m2m_tables, "record_projection")

        o2m_parent = self.env["res.partner"].create({"name": "M3 inverse parent " + uuid4().hex})
        outsider = self.env["res.partner"].create({"name": "M3 inverse outsider " + uuid4().hex})
        self.env["res.partner"].create({
            "name": "M3 inverse child " + uuid4().hex,
            "parent_id": o2m_parent.id,
        })
        o2m_query = {
            "model": "res.partner", "domain": [["id", "in", o2m_parent.ids]],
            "fields": ["name"], "order": "id asc",
        }
        o2m_collections = [{
            "key": "children", "relation_field": "child_ids", "relation_model": "res.partner",
            "inverse_field": "parent_id", "fields": ["name"], "order": "id asc",
        }]
        o2m_tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        calls = 0

        def corrupt_inverse(model, domain, fields, order, **kwargs):
            nonlocal calls
            calls += 1
            rows, count, pages = original_read_pages(model, domain, fields, order, **kwargs)
            if calls == 2:
                rows = [dict(row, parent_id=[outsider.id, outsider.name]) for row in rows]
            return rows, count, pages

        with patch("odoo.addons.office_engine_m3.services.dataset_collector._read_pages", side_effect=corrupt_inverse):
            with self.assertRaisesRegex(ValidationError, "points outside the selected root dataset"):
                collect_export_dataset(self.env, o2m_query, o2m_collections, o2m_tables, "record_projection")

    def _aggregate_fixture(self, *, include_detail=False):
        """创建由普通用户可读的合成联系人，并返回查询计划和独立 Oracle。

        ``include_detail`` 控制是否同时建立逐行表，供明细加汇总和公式测试使用。
        """
        env = self._owner_env()
        records = self.env["res.partner"].create([
            {"name": f"M4 synthetic aggregation {index} {uuid4().hex[:8]}", "is_company": is_company}
            for index, is_company in enumerate([False, True, False, True], start=1)
        ])
        tables = []
        if include_detail:
            tables.append({
                "name": "Details", "source": "root", "columns": [
                    {"label": "Company", "source_field": "is_company"},
                    {"label": "Number", "source_field": "id"},
                ],
            })
        tables.append({
            "name": "Summary", "source": "root", "columns": [
                {"label": "Company", "source_field": "is_company"},
                {"label": "Record count", "source_field": "id", "aggregate_operation": "COUNT"},
                {"label": "ID total", "source_field": "id", "aggregate_operation": "SUM"},
            ],
        })
        source_query = {
            "model": "res.partner", "domain": [["id", "in", records.ids]],
            "fields": ["id", "is_company"], "order": "id asc",
        }
        collected = collect_export_dataset(env, source_query, [], tables, "grouped_aggregate")
        # Oracle 独立从当前普通用户 ORM 读取，不复用 Collector 输出作为期望值。
        oracle_rows = env["res.partner"].browse(records.ids).read(["id", "is_company"])
        oracle = {}
        for row in oracle_rows:
            group = row["is_company"]
            bucket = oracle.setdefault(group, {"count": 0, "sum": 0})
            bucket["count"] += 1
            bucket["sum"] += row["id"]
        return env, records, source_query, tables, collected, oracle

    def _execute_grouped_candidate(self, *, include_detail, formulas=False):
        """经现有 office Tool、Collector、Route B 和 Candidate 路径执行合成聚合导出。"""
        records = self.env["res.partner"].create([
            {"name": f"M4 route aggregate {index} {uuid4().hex[:8]}", "is_company": is_company}
            for index, is_company in enumerate([False, True, False, True], start=1)
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        intent = self._user(thread, "Export the synthetic rows and group them by their company flag with count and total.")
        tool_message = self._tool(thread)
        source_query = {
            "model": "res.partner", "domain": [["id", "in", records.ids]],
            "fields": ["id", "is_company"], "order": "id asc",
        }
        tables = []
        if include_detail:
            tables.append({
                "name": "Details", "source": "root", "columns": [
                    {"label": "Company", "source_field": "is_company"},
                    {"label": "Identifier", "source_field": "id"},
                ],
            })
        tables.append({
            "name": "Summary", "source": "root", "columns": [
                {"label": "Company", "source_field": "is_company"},
                {"label": "Row count", "source_field": "id", "aggregate_operation": "count"},
                {"label": "Identifier total", "source_field": "id", "aggregate_operation": "sum"},
            ],
        })
        adapter = _HostedCIFixtureAdapter(
            workbook_factory=lambda payload: self._aggregate_handoff_workbook(payload, formulas=formulas)
        )
        office_tool = env["llm.tool"].search([("name", "=", "office")], limit=1)
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = office_tool.with_context(message=tool_message).execute({
                "action": "export_records",
                "candidate_version_id": None,
                "confirmation_required": None,
                "confirmation_reason": None,
                "workbook_source": "new",
                "source_query": source_query,
                "collections": [],
                "tables": tables,
                "verification_profile": "grouped_aggregate",
            })
        self._store_result(tool_message, result)
        candidate = env["office.workbook.version"].browse(result.get("candidate_version_id"))
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        oracle_rows = env["res.partner"].browse(records.ids).read(["id", "is_company"])
        oracle = {}
        for row in oracle_rows:
            key = row["is_company"]
            aggregate = oracle.setdefault(key, {"count": 0, "sum": 0})
            aggregate["count"] += 1
            aggregate["sum"] += row["id"]
        return env, thread, intent, records, tables, adapter, result, candidate, session, oracle

    @staticmethod
    def _aggregate_workbook(tables, oracle, *, wrong_metric=False, omit_group=False):
        """按计划生成合成 XLSX；可注入已知差异供验证器检测。"""
        workbook = Workbook()
        workbook.remove(workbook.active)
        for table in tables:
            sheet = workbook.create_sheet(table["name"])
            columns = table["columns"]
            sheet.append([column["label"] for column in columns] + (["__office_record_id"] if table["name"] == "Details" else []))
            if table["name"] == "Summary":
                groups = sorted(oracle, key=lambda value: bool(value))
                if omit_group and groups:
                    groups = groups[:-1]
                for index, group in enumerate(groups):
                    values = [group, oracle[group]["count"], oracle[group]["sum"]]
                    if wrong_metric and index == 0:
                        values[1] += 1
                    sheet.append(values)
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        return stream.getvalue()

    @staticmethod
    def _aggregate_handoff_workbook(payload, *, formulas=False):
        """为完整 Office 调用构造合成 Hosted CI 输出，不参与产品计算逻辑。"""
        from openpyxl.utils import get_column_letter, quote_sheetname

        workbook = Workbook()
        workbook.remove(workbook.active)
        root_rows = payload["root"]["records"]
        tables = payload["tables"]
        group_table = next(item for item in tables if any(column.get("aggregate_operation") for column in item["columns"]))
        group_columns = [column for column in group_table["columns"] if not column.get("aggregate_operation")]
        metric_columns = [column for column in group_table["columns"] if column.get("aggregate_operation")]
        groups = {}
        for record in root_rows:
            key = tuple(record.get(column["source_field"]) for column in group_columns)
            bucket = groups.setdefault(key, {column["label"]: 0 for column in metric_columns})
            for column in metric_columns:
                value = record.get(column["source_field"])
                if column["aggregate_operation"] == "count" and value not in (None, False, ""):
                    bucket[column["label"]] += 1
                elif column["aggregate_operation"] == "sum" and value not in (None, False, ""):
                    bucket[column["label"]] += value

        for table in tables:
            worksheet = workbook.create_sheet(table["name"])
            worksheet.append([column["label"] for column in table["columns"]])
            is_aggregate = any(column.get("aggregate_operation") for column in table["columns"])
            if is_aggregate:
                for row_number, (key, values) in enumerate(groups.items(), start=2):
                    rendered = list(key)
                    for column in metric_columns:
                        operation = column["aggregate_operation"]
                        if not formulas:
                            rendered.append(values[column["label"]])
                            continue
                        source_table = next(item for item in tables if item["name"] != table["name"])
                        source_group = next(column for column in source_table["columns"] if column["source_field"] == group_columns[0]["source_field"])
                        metric_source_field = column["source_field"]
                        source_metric = next(item for item in source_table["columns"] if item["source_field"] == metric_source_field)
                        group_ref = f"{quote_sheetname(source_table['name'])}!${get_column_letter(source_table['columns'].index(source_group) + 1)}$2:${get_column_letter(source_table['columns'].index(source_group) + 1)}${len(root_rows) + 1}"
                        criteria_ref = f"{get_column_letter(group_columns.index(group_columns[0]) + 1)}{row_number}"
                        if operation == "count":
                            rendered.append(f"=COUNTIF({group_ref},{criteria_ref})")
                        else:
                            value_column = get_column_letter(source_table["columns"].index(source_metric) + 1)
                            value_ref = f"{quote_sheetname(source_table['name'])}!${value_column}$2:${value_column}${len(root_rows) + 1}"
                            rendered.append(f"=SUMIF({group_ref},{criteria_ref},{value_ref})")
                    worksheet.append(rendered)
            else:
                columns = table["columns"]
                for record in root_rows:
                    worksheet.append([record.get(column["source_field"]) for column in columns] + [record["id"]])
                worksheet.cell(1, len(columns) + 1, "__office_record_id")
                worksheet.column_dimensions[get_column_letter(len(columns) + 1)].hidden = True
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        return stream.getvalue()

    def test_grouped_aggregate_matches_ordinary_user_orm_oracle(self):
        """验证明确分组键、COUNT 和 SUM 与普通用户 ORM Oracle 一致。"""
        env, _records, _query, tables, collected, oracle = self._aggregate_fixture()
        self.assertEqual(
            [column.get("aggregate_operation") for column in collected["plan"]["tables"][0]["columns"]],
            [None, "count", "sum"],
        )
        content = self._aggregate_workbook(tables, oracle)
        result = verify_export_workbook(content, "summary.xlsx", collected)
        self.assertEqual(result["result"], "VERIFIED", result)
        self.assertEqual(result["table_results"][0]["verified_group_count"], 2)
        self.assertEqual(result["identity_verified"], None)

    def test_detail_and_formula_summary_through_office_candidate_route(self):
        """验证明细加公式汇总经 Office Tool 后完整核验并保持 Candidate 待确认。"""
        import os
        import shutil

        if not (os.environ.get("OFFICE_ENGINE_SOFFICE_PATH") or shutil.which("soffice")):
            self.skipTest("可选公式重算器在本次环境不可用；公式能力由隔离重算单测覆盖。")
        env, thread, intent, records, tables, adapter, result, candidate, session, oracle = self._execute_grouped_candidate(
            include_detail=True, formulas=True
        )
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(result["verification_result"], "VERIFIED", result)
        self.assertTrue(candidate)
        self.assertEqual(candidate.state, "partially_verified")
        self.assertEqual(candidate.intent_message_id, intent)
        self.assertFalse(session.current_version_id)
        self.assertEqual(session.document_revision, 0)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["workbook"]["task_verification_result"], "VERIFIED")
        self.assertEqual(receipt["source"]["collected_count"], len(records))
        self.assertEqual(receipt["handoff"]["record_count"], len(records))
        self.assertIn("explicit_group_keys", receipt["workbook"]["verified_scope"])
        output_bytes = candidate.output_attachment_id.raw
        self.assertEqual(hashlib.sha256(output_bytes).hexdigest(), candidate.output_sha256)
        formulas_book = load_workbook(BytesIO(output_bytes), data_only=False)
        self.assertTrue(formulas_book["Summary"]["B2"].data_type == "f")
        self.assertTrue(formulas_book["Summary"]["C2"].data_type == "f")
        formulas_book.close()
        self.assertEqual(set(oracle), {False, True})
        self.assertTrue(adapter.calls)

    def test_pure_aggregate_through_office_candidate_route_omits_fake_source_identity(self):
        """验证纯聚合输出经 Office Tool 核验，不要求虚构逐行身份列。"""
        env, thread, intent, records, tables, adapter, result, candidate, session, oracle = self._execute_grouped_candidate(
            include_detail=False, formulas=False
        )
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(result["verification_result"], "VERIFIED", result)
        self.assertTrue(candidate)
        self.assertEqual(candidate.state, "partially_verified")
        self.assertEqual(candidate.intent_message_id, intent)
        self.assertFalse(session.current_version_id)
        self.assertEqual(session.document_revision, 0)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["workbook"]["task_verification_result"], "VERIFIED")
        self.assertEqual(receipt["source"]["collected_count"], len(records))
        self.assertEqual(receipt["handoff"]["record_count"], len(records))
        self.assertTrue(oracle)
        workbook = load_workbook(BytesIO(candidate.output_attachment_id.raw), data_only=True)
        sheet = workbook["Summary"]
        headers = [cell.value for cell in sheet[1]]
        self.assertNotIn("__office_record_id", headers)
        for row_number, group in enumerate(sorted(oracle, key=bool), start=2):
            self.assertEqual(sheet.cell(row_number, 1).value, group)
            self.assertEqual(sheet.cell(row_number, 2).value, oracle[group]["count"])
            self.assertEqual(sheet.cell(row_number, 3).value, oracle[group]["sum"])
        workbook.close()
        self.assertTrue(adapter.calls)

    def test_grouped_aggregate_mismatch_and_insufficient_evidence_are_distinct(self):
        """验证聚合错误返回 MISMATCH，而未覆盖的操作返回 INSUFFICIENT_EVIDENCE。"""
        _env, _records, _query, tables, collected, oracle = self._aggregate_fixture()
        mismatch = verify_export_workbook(
            self._aggregate_workbook(tables, oracle, wrong_metric=True), "summary.xlsx", collected
        )
        self.assertEqual(mismatch["result"], "MISMATCH", mismatch)
        self.assertEqual(mismatch["mismatches"][0]["metric"], "Record count")

        incomplete = verify_export_workbook(
            self._aggregate_workbook(tables, oracle, omit_group=True), "summary.xlsx", collected
        )
        self.assertEqual(incomplete["result"], "MISMATCH", incomplete)

        unsupported = dict(collected)
        unsupported["plan"] = dict(collected["plan"])
        unsupported["plan"]["tables"] = [dict(tables[0], columns=[
            dict(column, aggregate_operation="median") if column.get("aggregate_operation") == "sum" else column
            for column in tables[0]["columns"]
        ])]
        unsupported_result = verify_export_workbook(
            self._aggregate_workbook(tables, oracle), "summary.xlsx", unsupported
        )
        self.assertEqual(unsupported_result["result"], "INSUFFICIENT_EVIDENCE", unsupported_result)

    def test_many2one_display_name_collision_is_not_claimed_as_verified(self):
        """验证同名 Many2one 分组不会被显示名合并后误报 VERIFIED。"""
        parent_a, parent_b = self.env["res.partner"].create([
            {"name": "M4 same display parent " + uuid4().hex},
            {"name": "M4 same display parent " + uuid4().hex},
        ])
        # 用同一显示名刻意构造不同外键，测试的是通用关系语义而非特定模型规则。
        shared_name = "M4 duplicate display " + uuid4().hex
        parent_a.name = shared_name
        parent_b.name = shared_name
        children = self.env["res.partner"].create([
            {"name": "M4 aggregate child A " + uuid4().hex, "parent_id": parent_a.id},
            {"name": "M4 aggregate child B " + uuid4().hex, "parent_id": parent_b.id},
        ])
        env = self._owner_env()
        source_query = {
            "model": "res.partner", "domain": [["id", "in", children.ids]],
            "fields": ["id", "parent_id"], "order": "id asc",
        }
        tables = [{
            "name": "Summary", "source": "root", "columns": [
                {"label": "Parent", "source_field": "parent_id"},
                {"label": "Count", "source_field": "id", "aggregate_operation": "count"},
            ],
        }]
        collected = collect_export_dataset(env, source_query, [], tables, "grouped_aggregate")
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Summary"
        sheet.append(["Parent", "Count"])
        sheet.append([shared_name, 2])
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        result = verify_export_workbook(stream.getvalue(), "ambiguous.xlsx", collected)
        self.assertEqual(result["result"], "INSUFFICIENT_EVIDENCE", result)
        self.assertIn("ambiguous", result["verification_gaps"][0]["reason"])

    def test_detail_and_formula_aggregate_are_verified_on_an_isolated_recalculated_copy(self):
        """验证明细投影与 SUMIF/COUNTIF 公式结果，并确认原始 XLSX 字节不变。"""
        import os
        import shutil
        import tempfile

        env, records, source_query, tables, collected, oracle = self._aggregate_fixture(include_detail=True)
        # Collector 的列计划与 Provider 输入保持同一请求，Oracle 仅用于独立判断和构造测试文件。
        content = self._aggregate_workbook(tables, oracle)
        workbook = load_workbook(BytesIO(content))
        detail = workbook["Details"]
        detail.append([None, None, None])
        # 用真实 Collector 行替换测试构造器的空明细表，保持明细身份和值与普通用户查询一致。
        for row_number, row in enumerate(collected["dataset"]["root"]["records"], start=2):
            detail.cell(row_number, 1, row["is_company"])
            detail.cell(row_number, 2, row["id"])
            detail.cell(row_number, 3, row["id"])
        summary = workbook["Summary"]
        summary.delete_rows(2, summary.max_row)
        for row_number, group in enumerate(sorted(oracle, key=lambda value: bool(value)), start=2):
            summary.cell(row_number, 1, group)
            summary.cell(row_number, 2, f'=COUNTIF(Details!$A$2:$A${len(records) + 1},A{row_number})')
            summary.cell(row_number, 3, f'=SUMIF(Details!$A$2:$A${len(records) + 1},A{row_number},Details!$B$2:$B${len(records) + 1})')
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        original = stream.getvalue()
        original_sha = hashlib.sha256(original).hexdigest()

        recalculator = os.environ.get("OFFICE_ENGINE_SOFFICE_PATH") or shutil.which("soffice")
        temporary_root = Path(tempfile.gettempdir())
        temporary_dirs_before = set(temporary_root.glob("office-export-verify-*"))
        result = verify_export_workbook(original, "summary.xlsx", collected)
        temporary_dirs_after = set(temporary_root.glob("office-export-verify-*"))
        self.assertEqual(temporary_dirs_after, temporary_dirs_before)
        self.assertEqual(hashlib.sha256(original).hexdigest(), original_sha)
        if recalculator and Path(recalculator).is_file():
            self.assertEqual(result["result"], "VERIFIED", result)
            self.assertTrue(result["recalculated_temporary_copy"])
            self.assertEqual(result["projected_rows"], len(records))

            bad_workbook = load_workbook(BytesIO(original))
            bad_workbook["Summary"]["C2"] = "=SUM(0)"
            bad_stream = BytesIO()
            bad_workbook.save(bad_stream)
            bad_workbook.close()
            bad_content = bad_stream.getvalue()
            self.assertEqual(
                verify_export_workbook(bad_content, "summary.xlsx", collected)["result"],
                "MISMATCH",
            )
        else:
            self.assertEqual(result["result"], "INSUFFICIENT_EVIDENCE", result)
            self.assertFalse(result.get("recalculated_temporary_copy"))
        with patch.dict(os.environ, {"OFFICE_ENGINE_SOFFICE_PATH": "/nonexistent/soffice"}):
            unavailable = verify_export_workbook(original, "summary.xlsx", collected)
        self.assertEqual(unavailable["result"], "INSUFFICIENT_EVIDENCE", unavailable)
        self.assertEqual(hashlib.sha256(original).hexdigest(), original_sha)

        unknown_workbook = load_workbook(BytesIO(original))
        unknown_workbook["Summary"]["C2"] = "=UNKNOWN_TEST_FUNCTION(1)"
        unknown_stream = BytesIO()
        unknown_workbook.save(unknown_stream)
        unknown_workbook.close()
        with patch(
            "odoo.addons.office_engine_m3.services.export_verification._recalculate_copy"
        ) as recalculate:
            unknown = verify_export_workbook(unknown_stream.getvalue(), "summary.xlsx", collected)
        self.assertEqual(unknown["result"], "INSUFFICIENT_EVIDENCE", unknown)
        self.assertIn("safe recalculation boundary", unknown["reason"])
        recalculate.assert_not_called()

    def test_semantic_transform_without_explicit_rules_is_insufficient_evidence(self):
        """验证语义转换未表达独立规则时不会被文件可读性冒充为正确。"""
        collected = {
            "plan": {"verification_profile": "semantic_transform", "tables": []},
            "dataset": {"root": {"fields": [], "records": []}, "relations": {}},
        }
        workbook = Workbook()
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        result = verify_export_workbook(stream.getvalue(), "transformed.xlsx", collected)
        self.assertEqual(result["result"], "INSUFFICIENT_EVIDENCE")
        self.assertIn("semantic_transform", result["unverified_scope"])

    def test_semantic_verification_receipt_never_auto_advances_current(self):
        """验证 MISMATCH/证据不足经现有回执返回，且不自动推进 Current。"""
        from ..services.export_orchestrator import execute_export_records

        for verification_result in ("MISMATCH", "INSUFFICIENT_EVIDENCE"):
            with self.subTest(verification_result=verification_result):
                partner = self.env["res.partner"].create({"name": "M4 receipt " + uuid4().hex})
                env = self._owner_env()
                thread = self._make_thread(env)
                self._user(thread, "Export the synthetic contact with its name and email.")
                tool_message = self._tool(thread)
                plan = self._root_plan([partner.id])
                adapter = _HostedCIFixtureAdapter()
                verification = {
                    "result": verification_result,
                    "identity_verified": None,
                    "verified_scope": [],
                    "unverified_scope": ["synthetic_test_scope"],
                    "mismatches": [{"reason": "synthetic controlled difference"}] if verification_result == "MISMATCH" else [],
                }
                with patch(
                    "odoo.addons.office_engine_m3.services.export_orchestrator.verify_export_workbook",
                    return_value=verification,
                ):
                    result = execute_export_records(
                        env, thread, tool_message,
                        workbook_source="new",
                        source_query=plan["source_query"],
                        collections=plan["collections"],
                        tables=plan["tables"],
                        verification_profile=plan["verification_profile"],
                        adapter=adapter,
                        provider_client=object(),
                        model="synthetic-route-b",
                        limits=SimpleNamespace(),
                    )
                candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
                session = candidate.session_id
                receipt = json.loads(candidate.data_integrity_receipt_json)
                self.assertEqual(result["verification_result"], verification_result)
                self.assertTrue(result["requires_user_acceptance"])
                self.assertFalse(session.current_version_id)
                self.assertEqual(receipt["workbook"]["task_verification_result"], verification_result)
                self.assertIn(verification_result, {"MISMATCH", "INSUFFICIENT_EVIDENCE"})
                self.assertIn("unverified scope" if verification_result == "INSUFFICIENT_EVIDENCE" else "mismatch", result["message"].lower())
