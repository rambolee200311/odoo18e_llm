"""验证 M3 数据收集、handoff、工作簿核验与 Candidate 生命周期。"""

import hashlib
import json
import re
from copy import deepcopy
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase

from odoo.addons.office_engine_m2.services.edit_orchestrator import dispatch_office_action
from odoo.addons.office_engine_m2.tests.support import WorkbookVersionFixtures

from ..services.dataset_collector import _read_pages, collect_export_dataset
from ..services.data_handoff import build_provider_instruction
from ..services.export_verification import verify_export_workbook


MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _nested_edge_pairs(dataset, target_key, root_key=None):
    """独立遍历测试数据集的嵌套关系，返回目标边的直接父子节点。"""
    root_entry = _root_entry(dataset, root_key)
    nodes_by_key = {"root": root_entry["root"]["records"]}
    for edge in root_entry["relations"]:
        pairs = []
        child_nodes = []
        seen = set()
        parent_nodes = {}
        for node in nodes_by_key[edge["parent_key"]]:
            parent_nodes.setdefault(node["id"], node)
        for parent_id, parent in parent_nodes.items():
            children = parent["relations"][edge["key"]]
            if edge["relation_type"] == "many2one":
                children = [] if children is None else [children]
            for child in children:
                pair = (parent_id, child["id"])
                child_nodes.append(child)
                if pair not in seen:
                    seen.add(pair)
                    pairs.append((parent, child))
        nodes_by_key[edge["key"]] = child_nodes
        if edge["key"] == target_key:
            return pairs
    raise AssertionError(f"missing test relation edge {target_key!r}")


def _root_entry(dataset, key=None):
    """从产品 roots envelope 中取指定根；单根旧测试默认读取唯一第一根。"""
    roots = dataset.get("roots")
    if not isinstance(roots, list) or not roots:
        raise AssertionError("missing roots envelope")
    if key is None:
        return roots[0]
    return next(root for root in roots if root["key"] == key)


def _nested_value(node, source_field):
    """读取测试工作表值；父字段只从边的直接父节点取值。"""
    if source_field == "id":
        return node["id"]
    return node["fields"].get(source_field)


def _multi_projection_workbook(dataset):
    """按来源节点生成仅供组件测试使用的投影工作簿和复合身份列。"""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for table in dataset["tables"]:
        source = table["source_nodes"][0]
        root_key, node_key = source["root_key"], source["node_key"]
        root_entry = _root_entry(dataset, root_key)
        if node_key == "root":
            pairs = [(None, record) for record in root_entry["root"]["records"]]
        else:
            pairs = _nested_edge_pairs(dataset, node_key, root_key)
        sheet = workbook.create_sheet(table["name"])
        identities = ["__office_root_key", "__office_node_key", "__office_record_id"]
        if node_key != "root":
            identities.append("__office_parent_id")
        sheet.append([column["label"] for column in table["columns"]] + identities)
        for parent, record in pairs:
            values = []
            for column in table["columns"]:
                ref = column["source_refs"][0]
                values.append(_nested_value(record, ref["field"]))
            row = [*values, root_key, node_key, record["id"]]
            if node_key != "root":
                row.append(parent["id"])
            sheet.append(row)
        for index in range(len(table["columns"]) + 1, len(table["columns"]) + len(identities) + 1):
            sheet.column_dimensions[get_column_letter(index)].hidden = True
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()
    return stream.getvalue()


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
        self.asserted = "<office_export_handoff>" not in kwargs["instruction"]
        self.asserted = self.asserted and len(kwargs.get("input_files", ())) == 1
        filename, file_content, content_type = kwargs["input_files"][0]
        self.asserted = self.asserted and filename == "dataset.json" and content_type == "application/json"
        if not self.asserted:
            raise AssertionError("the M3 dataset must be handed to the adapter as a mounted JSON file")
        payload = json.loads(file_content.decode("utf-8"))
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
                records = _root_entry(payload)["root"]["records"]
                pairs = [(False, row["id"], row, None) for row in records]
            else:
                pairs = [
                    (parent["id"], child["id"], child, parent)
                    for parent, child in _nested_edge_pairs(payload, table["source"])
                ]
            for parent_id, record_id, record, parent in pairs:
                visible = []
                for column in table["columns"]:
                    source_field = column["source_field"]
                    if source_field is None:
                        visible.append(None)
                    elif source_field.startswith("parent."):
                        visible.append(_nested_value(parent, source_field.removeprefix("parent.")))
                    else:
                        visible.append(_nested_value(record, source_field))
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
        """验证 Office Schema 清楚区分关系边与普通字段，并暴露导出契约。"""
        office_tools = self.env["llm.tool"].search([("name", "=", "office")])
        self.assertEqual(len(office_tools), 1)
        schema = office_tools.get_input_schema()
        self.assertEqual(
            schema["properties"]["action"]["enum"],
            ["status", "create", "edit", "accept", "reject", "finalize", "export_records"],
        )
        self.assertIn("explicit route", schema["properties"]["action"]["description"])
        for name in ("workbook_source", "source_query", "collections", "tables", "verification_profile", "sources"):
            self.assertIn(name, schema["properties"])
            self.assertIn(name, schema["required"])
        self.assertEqual(
            schema["properties"]["workbook_source"]["anyOf"][0]["enum"],
            ["new", "current", "upload"],
        )
        self.assertIn("raw XLSX upload", schema["properties"]["workbook_source"]["description"])
        self.assertEqual(schema["properties"]["effective_task"]["type"], ["string", "null"])
        self.assertNotIn("effective_task", schema["required"])
        self.assertIn("Multi-root export query plans", schema["properties"]["sources"]["anyOf"][0]["description"])
        self.assertIn("ordinary workbook edits need no tables plan", schema["properties"]["tables"]["description"])
        self.assertIn("does not query Odoo needs no source query", schema["properties"]["source_query"]["description"])
        table_column_schema = schema["properties"]["tables"]["anyOf"][0]["items"]["properties"]["columns"]["items"]
        self.assertIn("aggregate_operation", table_column_schema["properties"])
        self.assertIn("aggregate_operation", table_column_schema["required"])
        self.assertIn("parent.<field>", table_column_schema["properties"]["source_field"]["description"])
        self.assertIn({"type": "null"}, table_column_schema["properties"]["source_field"]["anyOf"])
        collection_schema = schema["properties"]["collections"]["anyOf"][0]["items"]
        self.assertIn("parent_key", collection_schema["properties"])
        self.assertNotIn("parent_key", collection_schema["required"])
        self.assertIn("earlier key", collection_schema["description"])
        root_fields_description = schema["properties"]["source_query"]["anyOf"][0]["properties"]["fields"]["description"]
        self.assertIn("One2many/Many2many data", root_fields_description)
        self.assertIn("Each item is one edge", schema["properties"]["collections"]["description"])
        self.assertIn("Declare deeper One2many/Many2many relations as separate edges", collection_schema["properties"]["fields"]["description"])

    def test_optional_output_layout_does_not_gate_single_root_collection(self):
        """验证旧布局提示不会成为单根查询和完整采集的前置条件。"""
        from ..services.dataset_collector import _validate_plan

        source_query = {
            "model": "res.partner",
            "domain": [["id", "in", [self.owner.id]]],
            "fields": ["name", "email"],
            "order": "id asc",
        }
        tables = [{
            "name": "Partners",
            "source": "root",
            "columns": [
                {"label": "Name", "source_field": "name"},
                {"label": "Generated summary", "source_field": None},
            ],
        }]

        plan = _validate_plan(
            self._owner_env(), source_query, [], tables, "record_projection"
        )
        self.assertEqual(plan["tables"], tables)
        self.assertEqual(plan["verification_profile"], "record_projection")
        missing_source = [{
            "name": "Partners",
            "source": "root",
            "columns": [{"label": "Generated summary"}],
        }]
        plan = _validate_plan(self._owner_env(), source_query, [], missing_source, None)
        self.assertEqual(plan["tables"], missing_source)
        self.assertIsNone(plan["verification_profile"])
        plan = _validate_plan(self._owner_env(), source_query, [], None, None)
        self.assertIsNone(plan["tables"])
        self.assertIsNone(plan["verification_profile"])

    def test_null_layout_creates_reviewable_candidate_without_hidden_identity(self):
        """验证无布局提示时仍完整交付数据，并允许无隐藏身份列的 XLSX 进入 Candidate。"""
        partners = self.env["res.partner"].create([
            {"name": f"M3 no-layout {index} {uuid4().hex}"} for index in range(3)
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the three synthetic contacts.")
        tool_message = self._tool(thread)

        def workbook_without_identity(_payload):
            """生成结构可读但不含辅助身份列的测试 XLSX。"""
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Output"
            sheet.append(["Result"])
            sheet.append(["Hosted result"])
            stream = BytesIO()
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        adapter = _HostedCIFixtureAdapter(workbook_factory=workbook_without_identity)
        query = {
            "model": "res.partner",
            "domain": [["id", "in", partners.ids]],
            "fields": ["name"],
            "order": "id asc",
        }
        result = execute_export_records(
            env,
            thread,
            tool_message,
            workbook_source="new",
            source_query=query,
            collections=[],
            tables=None,
            verification_profile=None,
            adapter=adapter,
            provider_client=object(),
            model="synthetic-route-b",
            limits=SimpleNamespace(),
        )

        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(result["source_record_count"], len(partners))
        self.assertTrue(result["requires_user_acceptance"])
        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        self.assertIn(candidate.state, {"verified", "partially_verified"})
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["source"]["root_count"], len(partners))
        self.assertEqual(receipt["handoff"]["record_count"], len(partners))
        self.assertEqual(receipt["workbook"]["task_verification_result"], "INSUFFICIENT_EVIDENCE")
        self.assertIsNone(receipt["workbook"]["expected_records"])
        dataset = json.loads(adapter.calls[0]["input_files"][0][1].decode("utf-8"))
        self.assertEqual(dataset["schema_version"], "office.export.multi_root_dataset.v1")
        self.assertIsNone(dataset["tables"])
        self.assertIsNone(dataset["verification_profile"])
        self.assertEqual(
            [node["id"] for node in dataset["roots"][0]["root"]["records"]],
            partners.ids,
        )
        output = load_workbook(BytesIO(candidate.output_attachment_id.raw), read_only=True)
        self.assertEqual(next(output["Output"].iter_rows(values_only=True)), ("Result",))
        output.close()

    def test_computed_column_is_carried_as_a_provider_instruction_not_local_content(self):
        """验证 handoff 只标记计算列，完整数据与实际计算仍交给 Hosted CI。"""
        payload_value = {
            "schema_version": "office.export.multi_root_dataset.v1",
            "roots": [{"key": "root", "root": {"fields": ["name"], "records": [{"id": 7, "fields": {"name": "Source row"}, "relations": {}}]}, "relations": []}],
            "root": {"fields": ["name"], "records": [{"id": 7, "fields": {"name": "Source row"}, "relations": {}}]},
            "relations": [],
            "tables": [{
                "name": "Records",
                "source": "root",
                "columns": [
                    {"label": "Name", "source_field": "name"},
                    {"label": "Generated summary", "source_field": None},
                ],
            }],
        }
        payload = json.dumps(payload_value, ensure_ascii=False, separators=(",", ":")).encode()
        handoff = build_provider_instruction(
            "Add a summary column based on the supplied related rows.",
            {"payload": payload, "payload_bytes": len(payload), "handoff_sha256": hashlib.sha256(payload).hexdigest()},
            input_sha256="0" * 64,
        )
        self.assertEqual(handoff.data_file.content, payload)
        mounted_dataset = json.loads(handoff.data_file.content.decode("utf-8"))
        computed = mounted_dataset["tables"][0]["columns"][1]
        self.assertIsNone(computed["source_field"])
        self.assertIn("Perform requested calculations and workbook formatting", handoff.instruction)
        self.assertNotIn("Source row", handoff.instruction)

    def test_explicit_edit_keeps_m2_route_even_with_nullable_export_parameters(self):
        """验证 action=edit 不会被空的 M3 导出参数改道，显式导出仍走 M3。"""
        thread = self._make_thread(self.env)
        tool_message = self._tool(thread)
        office_tool = self.env["office.mapping.tool"].with_context(message=tool_message)
        plan = {
            "model": "res.partner",
            "domain": [["id", "in", [1]]],
            "fields": ["name"],
            "order": "id asc",
        }
        tables = [{
            "name": "Records",
            "source": "root",
            "columns": [{"label": "Name", "source_field": "name"}],
        }]
        expected = {"status": "completed", "operation_status": "candidate_review_required"}

        # M3 的严格 Provider Schema 要求导出字段存在，但对 action=edit 可传 null；
        # 历史 Thread 也可能带空查询对象。两种情况都不得覆盖调用方明确选择的动作。
        m2_result = {"status": "m2_edit"}
        with patch(
            "odoo.addons.office_engine_m3.models.office_action.execute_export_records",
            return_value=expected,
        ) as export_records:
            with patch(
                "odoo.addons.office_engine_m2.models.office_mapping_tools.dispatch_office_action",
                return_value=m2_result,
            ) as dispatch_m2:
                result = office_tool.office(
                    action="edit",
                    workbook_source="upload",
                    source_query={"model": "res.partner", "domain": [], "fields": [], "order": None},
                    collections=[],
                    tables=[],
                    verification_profile="record_projection",
                    sources=None,
                    effective_task="完整的多轮业务任务，保留原始范围和最新修改。",
                )
        self.assertEqual(result, m2_result)
        dispatch_m2.assert_called_once()
        self.assertEqual(
            dispatch_m2.call_args.kwargs["effective_task"],
            "完整的多轮业务任务，保留原始范围和最新修改。",
        )
        export_records.assert_not_called()

        # 只有显式选择 export_records 才进入 Collector 与 Hosted CI 数据交接。
        with patch(
            "odoo.addons.office_engine_m3.models.office_action.execute_export_records",
            return_value=expected,
        ) as export_records:
            result = office_tool.office(
                action="export_records",
                workbook_source="current",
                source_query=plan,
                collections=[],
                tables=tables,
                verification_profile="record_projection",
                sources=None,
                effective_task="Export the original requested records and preserve all later clarifications.",
            )
        self.assertEqual(result, expected)
        export_records.assert_called_once()
        self.assertEqual(export_records.call_args.kwargs["workbook_source"], "current")
        self.assertEqual(export_records.call_args.kwargs["source_query"], plan)
        self.assertEqual(
            export_records.call_args.kwargs["effective_task"],
            "Export the original requested records and preserve all later clarifications.",
        )

    def test_uploaded_template_export_uses_collector_and_initial_candidate(self):
        """验证原始上传模板与完整 Collector 数据经同一 Route B 生成 initial Candidate。"""
        from ..services.export_orchestrator import execute_export_records

        partners = self.env["res.partner"].create([
            {"name": f"M3 upload export partner {index} {uuid4().hex[:8]}", "email": f"upload-{uuid4().hex}@example.invalid"}
            for index in range(3)
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        template_workbook = Workbook()
        template_sheet = template_workbook.active
        template_sheet.title = "CMR Template"
        template_sheet.merge_cells("A1:C1")
        template_sheet["A1"] = "User template title"
        template_sheet["A3"] = "Template content area"
        template_stream = BytesIO()
        template_workbook.save(template_stream)
        template_workbook.close()
        template_bytes = template_stream.getvalue()
        attachment = env["ir.attachment"].create({
            "name": "synthetic-template.xlsx",
            "type": "binary",
            "mimetype": MIME,
            "raw": template_bytes,
            "company_id": env.company.id,
            "public": False,
        })
        upload_message = thread.message_post(
            body="Use this workbook template.",
            llm_role="user",
            author_id=env.user.partner_id.id,
            attachment_ids=[attachment.id],
        )
        intent = self._user(thread, "Fill the uploaded workbook with the three synthetic contacts.")
        tool_message = self._tool(thread)
        query = {
            "model": "res.partner",
            "domain": [["id", "in", partners.ids]],
            "fields": ["name", "email"],
            "order": "id asc",
        }
        tables = [{
            "name": "Contacts",
            "source": "root",
            "columns": [
                {"label": "Name", "source_field": "name"},
                {"label": "Email", "source_field": "email"},
            ],
        }]
        adapter = _HostedCIFixtureAdapter()
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, object(), "synthetic-route-b", SimpleNamespace()),
        ):
            result = env["office.mapping.tool"].with_context(message=tool_message).office(
                action="export_records",
                candidate_version_id=None,
                confirmation_required=None,
                confirmation_reason=None,
                workbook_source="upload",
                source_query=query,
                collections=[],
                tables=tables,
                verification_profile="record_projection",
                sources=None,
                effective_task="Fill the uploaded workbook with the three synthetic contacts.",
            )

        session = env["office.mapping.session"].search([("thread_id", "=", thread.id)], limit=1)
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(result["workbook_source"], "upload")
        self.assertEqual(result["source_record_count"], 3)
        self.assertEqual(adapter.calls[0]["input_xlsx"], template_bytes)
        self.assertEqual(adapter.calls[0]["input_sha256"], hashlib.sha256(template_bytes).hexdigest())
        self.assertEqual(adapter.calls[0]["input_files"][0][0], "dataset.json")
        dataset = json.loads(adapter.calls[0]["input_files"][0][1].decode("utf-8"))
        self.assertEqual([record["id"] for record in dataset["roots"][0]["root"]["records"]], partners.ids)
        self.assertEqual(session.origin_kind, "uploaded")
        self.assertEqual(session.source_attachment_id, attachment)
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(candidate.version_kind, "initial")
        self.assertFalse(candidate.parent_version_id)
        self.assertEqual(candidate.source_message_id, upload_message)
        self.assertEqual(candidate.intent_message_id, intent)
        self.assertEqual(candidate.input_attachment_id, attachment)
        self.assertEqual(candidate.input_sha256, hashlib.sha256(template_bytes).hexdigest())
        self.assertEqual(candidate.output_sha256, hashlib.sha256(candidate.output_attachment_id.raw).hexdigest())
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["source"]["kind"], "upload")
        self.assertEqual(receipt["handoff"]["provider_dataset_filename"], "dataset.json")
        self.assertEqual(receipt["handoff"]["provider_input_sha256"], hashlib.sha256(template_bytes).hexdigest())
        self.assertEqual(adapter.calls[0]["operation"], "edit")

    def test_uploaded_template_export_without_source_stops_before_collector(self):
        """验证缺少原始上传时拒绝来源解析，且不创建 Session / Candidate。"""
        thread = self._make_thread(self._owner_env())
        self._user(thread, "Fill the uploaded workbook with the requested records.")
        tool_message = self._tool(thread)
        env = thread.env
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(object(), object(), "synthetic-route-b", SimpleNamespace()),
        ), patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator.collect_export_dataset"
        ) as collector:
            with self.assertRaises(AccessError):
                env["office.mapping.tool"].with_context(message=tool_message).office(
                    action="export_records",
                    workbook_source="upload",
                    source_query={"model": "res.partner", "domain": [], "fields": ["name"]},
                    collections=[],
                    tables=[{"name": "Contacts", "source": "root", "columns": []}],
                    verification_profile="record_projection",
                    sources=None,
                    effective_task="Fill the uploaded workbook with the requested records.",
                )
        collector.assert_not_called()
        self.assertFalse(env["office.mapping.session"].search([("thread_id", "=", thread.id)]))
        self.assertFalse(env["office.workbook.version"].search([("thread_id", "=", thread.id)]))

    def test_openai_provider_formats_the_effective_m3_office_schema(self):
        """验证 `test_openai_provider_formats_the_effective_m3_office_schema` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        office_tool = self.env["llm.tool"].search([("name", "=", "office")], limit=1)
        formatted = self.provider._openai_format_tool(office_tool)
        parameters = formatted["function"]["parameters"]

        self.assertIn("export_records", parameters["properties"]["action"]["enum"])
        self.assertIn("effective_task", parameters["properties"])
        self.assertNotIn("effective_task", parameters["required"])
        for name in ("workbook_source", "source_query", "collections", "tables", "verification_profile", "sources"):
            self.assertIn(name, parameters["properties"])
            self.assertIn(name, parameters["required"])
        table_column_schema = parameters["properties"]["tables"]["anyOf"][0]["items"]["properties"]["columns"]["items"]
        self.assertIn("aggregate_operation", table_column_schema["properties"])
        self.assertIn("aggregate_operation", table_column_schema["required"])
        self.assertIn("parent.<field>", table_column_schema["properties"]["source_field"]["description"])
        self.assertIn({"type": "null"}, table_column_schema["properties"]["source_field"]["anyOf"])

    def test_record_projection_handoff_requires_exact_source_cell_copy(self):
        """验证完整数据只经 dataset.json 文件交付，且不强制工作簿携带内部身份列。"""
        payload = json.dumps({
            "tables": [],
            "schema_version": "office.export.multi_root_dataset.v1",
            "roots": [{"key": "root", "root": {"fields": ["name"], "records": [{"id": 7, "fields": {"name": "Source row"}, "relations": {}}]}, "relations": []}],
            "root": {"fields": [], "records": []},
            "relations": [],
        }, separators=(",", ":")).encode()
        handoff = build_provider_instruction(
            "Export the requested records.",
            {"payload": payload, "payload_bytes": len(payload), "handoff_sha256": hashlib.sha256(payload).hexdigest()},
            input_sha256="0" * 64,
        )

        self.assertIn("/mnt/data/dataset.json", handoff.instruction)
        self.assertIn("Use the attached workbook as the source", handoff.instruction)
        self.assertNotIn(payload.decode("utf-8"), handoff.instruction)
        self.assertNotIn("Parent A", handoff.instruction)
        self.assertEqual(handoff.data_file.filename, "dataset.json")
        self.assertEqual(handoff.data_file.content_type, "application/json")
        mounted_dataset = json.loads(handoff.data_file.content.decode("utf-8"))
        self.assertEqual(handoff.data_file.content, payload)
        self.assertEqual(handoff.data_file.sha256, hashlib.sha256(payload).hexdigest())
        self.assertEqual(mounted_dataset["tables"], [])
        self.assertNotIn("provider_projection", mounted_dataset)
        self.assertIn("nested relations", handoff.instruction)
        self.assertIn("optional tables value", handoff.instruction)
        self.assertNotIn("__office_record_id", handoff.instruction)
        self.assertNotIn("__office_root_key", handoff.instruction)
        self.assertIn("User task:\nExport the requested records.", handoff.instruction)
        self.assertNotIn("compare every planned cell", handoff.instruction)
        self.assertNotIn("aggregate_operation is a metric", handoff.instruction)
        self.assertEqual(handoff.data_file.sha256, hashlib.sha256(handoff.data_file.content).hexdigest())
        self.assertEqual(len(handoff.instruction_sha256), 64)
        self.assertEqual(handoff.instruction_bytes, len(handoff.instruction.encode()))

    def test_handoff_transmits_canonical_nested_payload_without_duplicate_projection(self):
        """验证 Handoff 原样交付 Collector 字节，不再构造重复的完整关系投影。"""
        dataset = {
            "schema_version": "office.export.multi_root_dataset.v1",
            "roots": [{"key": "root", "root": {"fields": ["name"], "records": [{"id": 7, "fields": {"name": "Source row"}, "relations": {}}]}, "relations": []}],
            "root": {
                "fields": ["name", "email"],
                "records": [
                    {"id": 10, "fields": {"name": "Parent A", "email": "a@example.invalid"}, "relations": {"children": {"id": 101, "fields": {"name": "Child A"}, "relations": {}}}},
                    {"id": 20, "fields": {"name": "Parent B", "email": "b@example.invalid"}, "relations": {"children": {"id": 102, "fields": {"name": "Child B"}, "relations": {}}}},
                ],
            },
            "relations": [{"key": "children", "parent_key": "root", "relation_field": "child_ids", "relation_type": "one2many", "relation_model": "x.child", "inverse_field": "parent_id", "fields": ["name"], "record_count": 2, "pair_count": 2}],
            "tables": [
                {"name": "Parents", "source": "root", "columns": [
                    {"label": "Name", "source_field": "name"},
                ]},
                {"name": "Children", "source": "children", "columns": [
                    {"label": "Child", "source_field": "name"},
                    {"label": "Parent Email", "source_field": "parent.email"},
                ]},
                {"name": "Summary", "source": "children", "columns": [
                    {"label": "Parent Email", "source_field": "parent.email"},
                    {"label": "Count", "source_field": "name", "aggregate_operation": "count"},
                ]},
            ],
        }
        payload = json.dumps(dataset, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        handoff = build_provider_instruction(
            "Export the requested records.",
            {"payload": payload, "payload_bytes": len(payload), "handoff_sha256": hashlib.sha256(payload).hexdigest()},
            input_sha256="0" * 64,
        )
        self.assertEqual(handoff.data_file.content, payload)
        self.assertEqual(handoff.data_file.sha256, hashlib.sha256(payload).hexdigest())
        self.assertNotIn("provider_projection", handoff.instruction)
        self.assertNotIn("provider_projection", handoff.data_file.content.decode("utf-8"))
        self.assertIn("Do not omit, invent, truncate, or substitute source values", handoff.instruction)
        bad_payload = payload + b" "
        with self.assertRaisesRegex(ValidationError, "handoff digest"):
            build_provider_instruction(
                "Export the requested records.",
                {"payload": payload, "payload_bytes": len(bad_payload), "handoff_sha256": hashlib.sha256(payload).hexdigest()},
                input_sha256="0" * 64,
            )

    def test_paging_count_drift_and_duplicate_identity_are_rejected(self):
        """验证 `test_paging_count_drift_and_duplicate_identity_are_rejected` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        from odoo.exceptions import ValidationError

        class _PagedModel:
            """封装 `_PagedModel` 对应的数据或测试辅助行为，供所属模块复用。"""
            def __init__(self, pages):
                self.pages = pages

            def search_count(self, domain):
                """查询 `search_count` 所标识的输入、状态或结果。参数：`domain`：用于 ORM 查询的 Domain。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
                return 3

            def search_read(self, domain, *, fields, limit, offset, order):
                """查询 `search_read` 所标识的输入、状态或结果。参数：`domain`：用于 ORM 查询的 Domain。；`fields`：需要读取或处理的字段集合。；`limit`：本次读取的最大数量。；`offset`：分页起始偏移量。；`order`：结果排序表达式。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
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
        """验证 `test_148_records_are_collected_as_100_plus_48` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        self.assertEqual([len(_root_entry(collected["dataset"])["root"]["records"][:100]), len(_root_entry(collected["dataset"])["root"]["records"][100:])], [100, 48])
        self.assertEqual(len({row["id"] for row in _root_entry(collected["dataset"])["root"]["records"]}), 148)
        self.assertEqual(len(collected["handoff_sha256"]), 64)
        self.assertEqual(collected["source_view"], "single_odoo_transaction")
        self.assertEqual(collected["read_consistency"], "repeatable_read")
        self.assertLessEqual(collected["collection_started_at"], collected["collection_completed_at"])
        self.assertEqual(len(collected["security_scope_sha256"]), 64)

    def test_larger_bounded_dataset_spans_more_than_two_pages(self):
        """验证 `test_larger_bounded_dataset_spans_more_than_two_pages` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        records = self.env["res.partner"].create([
            {"name": f"M3 larger synthetic partner {index:03d} {uuid4().hex[:8]}"}
            for index in range(251)
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"],
            plan["verification_profile"], page_size=100,
        )
        identities = [row["id"] for row in _root_entry(collected["dataset"])["root"]["records"]]
        self.assertEqual(collected["root_count"], 251)
        self.assertEqual(collected["root_page_count"], 3)
        self.assertEqual(len(identities), 251)
        self.assertEqual(len(set(identities)), 251)

    def test_many2many_and_one2many_relations_are_batch_collected_with_parent_pairs(self):
        """验证 Many2many / One2many 批量收集保留全部父子身份边及显式排序。"""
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
                "order": "name desc",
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
        oracle_category_order = category_model.search(
            [("id", "in", categories.ids)], order="name desc, id asc"
        ).ids
        nested_category_order = [
            child["id"]
            for parent, child in _nested_edge_pairs(collected["dataset"], "categories")
            if parent["id"] == parents[0].id
        ]
        self.assertEqual(nested_category_order, oracle_category_order)
        self.assertEqual(collected["relation_record_count"], 4)
        self.assertEqual(
            {(parent["id"], child["id"]) for parent, child in _nested_edge_pairs(collected["dataset"], "categories")},
            {(parents[0].id, categories[0].id), (parents[0].id, categories[1].id), (parents[1].id, categories[0].id)},
        )
        self.assertEqual(
            [(parent["id"], child["id"]) for parent, child in _nested_edge_pairs(collected["dataset"], "children")],
            [(parents[0].id, children.id)],
        )
        root_nodes = {node["id"]: node for node in _root_entry(collected["dataset"])["root"]["records"]}
        self.assertEqual(root_nodes[parents[1].id]["relations"]["children"], [])
        self.assertEqual(
            [(parent["id"], child["id"]) for parent, child in _nested_edge_pairs(collected["dataset"], "salesperson")],
            [(parents[0].id, self.owner.id), (parents[1].id, self.owner.id)],
        )

    def test_nested_relation_graph_batches_and_preserves_mixed_relationships(self):
        """用通用 ORM fixture 验证 O2M、M2O、M2M 多层图及逐父身份边。"""
        category = self.env["res.partner.category"].create({"name": "M3 nested category " + uuid4().hex})
        root = self.env["res.partner"].create({"name": "M3 nested root " + uuid4().hex})
        child = self.env["res.partner"].create({
            "name": "M3 nested child " + uuid4().hex,
            "parent_id": root.id,
            "user_id": self.owner.id,
            "category_id": [(6, 0, category.ids)],
        })
        query = {
            "model": "res.partner",
            "domain": [["id", "=", root.id]],
            "fields": ["name"],
            "order": "id asc",
        }
        collections = [
            {"key": "children", "relation_field": "child_ids", "relation_model": "res.partner",
             "inverse_field": "parent_id", "fields": ["name"], "order": "id asc"},
            {"key": "users", "parent_key": "children", "relation_field": "user_id",
             "relation_model": "res.users", "inverse_field": None, "fields": ["name"], "order": "id asc"},
            {"key": "categories", "parent_key": "children", "relation_field": "category_id",
             "relation_model": "res.partner.category", "inverse_field": None, "fields": ["name"], "order": "id asc"},
        ]
        tables = [
            {"name": "Roots", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Users", "source": "users", "columns": [
                {"label": "Name", "source_field": "name"}, {"label": "Child", "source_field": "parent.name"},
            ]},
            {"name": "Categories", "source": "categories", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        collected = collect_export_dataset(self._owner_env(), query, collections, tables, "record_projection")
        dataset = collected["dataset"]

        self.assertEqual(dataset["schema_version"], "office.export.multi_root_dataset.v1")
        root_node = _root_entry(dataset)["root"]["records"][0]
        self.assertEqual(root_node["id"], root.id)
        nested_child = root_node["relations"]["children"][0]
        nested_user = nested_child["relations"]["users"]
        self.assertEqual(nested_child["id"], child.id)
        self.assertEqual(nested_user["id"], self.owner.id)
        self.assertEqual(nested_child["relations"]["categories"][0]["id"], category.id)
        edge_meta = {item["key"]: item for item in _root_entry(dataset)["relations"]}
        self.assertEqual(edge_meta["users"]["parent_key"], "children")
        self.assertEqual(edge_meta["children"]["pair_count"], 1)
        self.assertEqual(edge_meta["users"]["pair_count"], 1)
        self.assertEqual(edge_meta["categories"]["pair_count"], 1)
        self.assertEqual(collected["relation_record_count"], 3)
        self.assertEqual(set(collected["relation_digests"]), {"children", "users", "categories"})
        self.assertEqual(
            [(parent["id"], child_node["id"]) for parent, child_node in _nested_edge_pairs(dataset, "users")],
            [(child.id, self.owner.id)],
        )

    def test_multi_root_collects_independent_models_relations_and_composite_projection(self):
        """验证双根独立分页/混合关系收集、roots envelope、source_refs 与投影身份。"""
        ordinary_env = self._owner_env()
        self.assertEqual(ordinary_env.uid, self.owner.id)
        self.assertFalse(ordinary_env.su)
        category = self.env["res.partner.category"].create({
            "name": "M3-M06 multi root category " + uuid4().hex
        })
        root_partner = self.env["res.partner"].create({
            "name": "M3-M06 multi root parent " + uuid4().hex,
            "category_id": [(6, 0, category.ids)],
        })
        child_partner = self.env["res.partner"].create({
            "name": "M3-M06 multi root child " + uuid4().hex,
            "parent_id": root_partner.id,
        })
        sources = [
            {
                "key": "contacts",
                "source_query": {
                    "model": "res.partner", "domain": [["id", "=", root_partner.id]],
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [
                    {
                        "key": "children", "relation_field": "child_ids",
                        "relation_model": "res.partner", "inverse_field": "parent_id",
                        "fields": ["name"], "order": "id asc",
                    },
                    {
                        "key": "categories", "relation_field": "category_id",
                        "relation_model": "res.partner.category", "inverse_field": None,
                        "fields": ["name"], "order": "id asc",
                    },
                ],
            },
            {
                "key": "contact_copy",
                "source_query": {
                    "model": "res.partner", "domain": [["id", "=", root_partner.id]],
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [],
            },
            {
                "key": "category_root",
                "source_query": {
                    "model": "res.partner.category", "domain": [["id", "=", category.id]],
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [],
            },
            {
                "key": "child_contact",
                "source_query": {
                    "model": "res.partner", "domain": [["id", "=", child_partner.id]],
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [{
                    "key": "parent", "relation_field": "parent_id",
                    "relation_model": "res.partner", "inverse_field": None,
                    "fields": ["name"], "order": "id asc",
                }],
            },
        ]

        def table(name, root_key, node_key, field, label):
            """创建带单节点来源依赖的逐行投影表计划。"""
            node = {"root_key": root_key, "node_key": node_key}
            return {
                "name": name,
                "source": None,
                "source_nodes": [node],
                "columns": [{
                    "label": label,
                    "source_field": None,
                    "source_refs": [{**node, "field": field}],
                    "aggregate_operation": None,
                }],
            }

        tables = [
            table("Contacts", "contacts", "root", "name", "Name"),
            table("Children", "contacts", "children", "name", "Name"),
            table("Categories", "contacts", "categories", "name", "Name"),
            table("Contact Copy", "contact_copy", "root", "name", "Name"),
            table("Category Root", "category_root", "root", "name", "Name"),
            table("Child Contact", "child_contact", "root", "name", "Name"),
            table("Child Parent", "child_contact", "parent", "name", "Name"),
        ]
        collected = collect_export_dataset(
            ordinary_env, None, [], tables, "record_projection", sources=sources, page_size=1
        )
        without_layout = collect_export_dataset(
            ordinary_env, None, [], None, None, sources=sources, page_size=1
        )
        dataset = collected["dataset"]
        self.assertEqual(dataset["schema_version"], "office.export.multi_root_dataset.v1")
        self.assertEqual([item["key"] for item in dataset["roots"]], ["contacts", "contact_copy", "category_root", "child_contact"])
        self.assertEqual(collected["root_count"], 4)
        self.assertEqual(collected["root_receipts"][0]["record_count"], 1)
        self.assertEqual(collected["root_receipts"][1]["record_count"], 1)
        self.assertEqual(collected["root_receipts"][2]["record_count"], 1)
        self.assertEqual(
            _root_entry(dataset, "contacts")["root"]["records"][0]["id"],
            _root_entry(dataset, "contact_copy")["root"]["records"][0]["id"],
        )
        self.assertEqual(collected["relation_record_count"], 3)
        self.assertEqual(collected["relation_pair_count"], 3)
        self.assertEqual(without_layout["root_count"], collected["root_count"])
        self.assertEqual(without_layout["relation_record_count"], collected["relation_record_count"])
        self.assertEqual(without_layout["relation_pair_count"], collected["relation_pair_count"])
        self.assertIsNone(without_layout["dataset"]["tables"])
        self.assertIsNone(without_layout["dataset"]["verification_profile"])
        self.assertEqual(
            without_layout["root_identity_sha256"], collected["root_identity_sha256"]
        )
        self.assertEqual(without_layout["relation_digests"], collected["relation_digests"])
        self.assertEqual(set(collected["relation_digests"]), {
            "contacts:children", "contacts:categories", "child_contact:parent",
        })
        contact_root = _root_entry(dataset, "contacts")["root"]["records"][0]
        self.assertEqual(contact_root["id"], root_partner.id)
        self.assertEqual(contact_root["relations"]["children"][0]["id"], child_partner.id)
        self.assertEqual(contact_root["relations"]["categories"][0]["id"], category.id)
        child_root = _root_entry(dataset, "child_contact")["root"]["records"][0]
        self.assertEqual(child_root["relations"]["parent"]["id"], root_partner.id)

        workbook = _multi_projection_workbook(dataset)
        verification = verify_export_workbook(workbook, "multi-root.xlsx", collected)
        self.assertEqual(verification["result"], "VERIFIED", verification)
        self.assertEqual(verification["projected_rows"], 7)

    def test_multi_root_budget_is_shared_and_optional_layout_does_not_gate_reads(self):
        """验证多根资源预算仍有效，而可选布局引用不再阻断源数据采集。"""
        records = self.env["res.partner"].create([
            {"name": "M3-M06 budget " + uuid4().hex},
            {"name": "M3-M06 budget " + uuid4().hex},
        ])
        sources = [
            {"key": "first", "source_query": {
                "model": "res.partner", "domain": [["id", "=", records[0].id]],
                "fields": ["name"], "order": "id asc",
            }, "collections": []},
            {"key": "second", "source_query": {
                "model": "res.partner", "domain": [["id", "=", records[1].id]],
                "fields": ["name"], "order": "id asc",
            }, "collections": []},
        ]
        tables = [
            {
                "name": "First", "source": None,
                "source_nodes": [{"root_key": "first", "node_key": "root"}],
                "columns": [{"label": "Name", "source_field": None, "source_refs": [
                    {"root_key": "first", "node_key": "root", "field": "name"}
                ], "aggregate_operation": None}],
            },
            {
                "name": "Second", "source": None,
                "source_nodes": [{"root_key": "second", "node_key": "root"}],
                "columns": [{"label": "Name", "source_field": None, "source_refs": [
                    {"root_key": "second", "node_key": "root", "field": "name"}
                ], "aggregate_operation": None}],
            },
        ]
        with patch("odoo.addons.office_engine_m3.services.dataset_collector._MAX_ROOT_ROWS", 1):
            with self.assertRaisesRegex(ValidationError, "configured row limit"):
                collect_export_dataset(self.env, None, [], tables, "record_projection", sources=sources)

        bad_tables = [dict(tables[0], columns=[{
            "label": "Missing", "source_field": None, "source_refs": [{
                "root_key": "first", "node_key": "root", "field": "email"
            }], "aggregate_operation": None,
        }]), tables[1]]
        with patch(
            "odoo.addons.office_engine_m3.services.dataset_collector._read_pages",
            wraps=_read_pages,
        ) as read_pages:
            collected = collect_export_dataset(
                self.env, None, [], bad_tables, "record_projection", sources=sources
            )
        self.assertEqual(collected["root_count"], 2)
        self.assertEqual(collected["dataset"]["tables"], bad_tables)
        self.assertEqual(read_pages.call_count, 2)

    def test_multi_root_honors_ordinary_user_record_rules_for_roots_and_relations(self):
        """验证普通用户的 Record Rules 同时约束多根查询和嵌套关系读取。"""
        ordinary_env = self._owner_env()
        self.assertFalse(ordinary_env.su)
        # 使用事务内合成规则，使两个根及关系读取均有明确的可见 / 不可见 Oracle。
        self.addCleanup(self.env.registry.clear_cache)
        allowed_category = self.env["res.partner.category"].create({
            "name": "M3-M06 rule visible category " + uuid4().hex
        })
        hidden_category = self.env["res.partner.category"].create({
            "name": "M3-M06 rule hidden category " + uuid4().hex
        })
        visible_partner = self.env["res.partner"].create({
            "name": "M3-M06 rule visible partner " + uuid4().hex,
            "category_id": [(6, 0, allowed_category.ids)],
        })
        hidden_partner = self.env["res.partner"].create({
            "name": "M3-M06 rule hidden partner " + uuid4().hex,
            "category_id": [(6, 0, hidden_category.ids)],
        })
        for model_xmlid, allowed_id in (
            ("base.model_res_partner", visible_partner.id),
            ("base.model_res_partner_category", allowed_category.id),
        ):
            self.env["ir.rule"].create({
                "name": "M3-M06 synthetic visibility " + uuid4().hex,
                "model_id": self.env.ref(model_xmlid).id,
                "domain_force": "[('id', '=', %d)]" % allowed_id,
                "groups": [(6, 0, [self.group_user.id])],
                "perm_read": True,
                "perm_write": False,
                "perm_create": False,
                "perm_unlink": False,
            })

        root_domain = [("id", "in", [visible_partner.id, hidden_partner.id])]
        category_domain = [("id", "in", [allowed_category.id, hidden_category.id])]
        sources = [
            {
                "key": "partners",
                "source_query": {
                    "model": "res.partner", "domain": root_domain,
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [{
                    "key": "categories", "relation_field": "category_id",
                    "relation_model": "res.partner.category", "inverse_field": None,
                    "fields": ["name"], "order": "id asc",
                }],
            },
            {
                "key": "categories",
                "source_query": {
                    "model": "res.partner.category", "domain": category_domain,
                    "fields": ["name"], "order": "id asc",
                },
                "collections": [],
            },
        ]

        def table(name, root_key, node_key):
            """为测试表达一个确定来源，不在计划中加入规则或业务过滤行为。"""
            node = {"root_key": root_key, "node_key": node_key}
            return {
                "name": name,
                "source": None,
                "source_nodes": [node],
                "columns": [{
                    "label": "Name", "source_field": None,
                    "source_refs": [{**node, "field": "name"}],
                    "aggregate_operation": None,
                }],
            }

        collected = collect_export_dataset(
            ordinary_env,
            None,
            [],
            [
                table("Partners", "partners", "root"),
                table("Partner Categories", "partners", "categories"),
                table("Categories", "categories", "root"),
            ],
            "record_projection",
            sources=sources,
        )
        oracle_partners = ordinary_env["res.partner"].search(root_domain, order="id asc")
        oracle_categories = ordinary_env["res.partner.category"].search(category_domain, order="id asc")
        dataset = collected["dataset"]
        self.assertEqual(oracle_partners.ids, [visible_partner.id])
        self.assertEqual(oracle_categories.ids, [allowed_category.id])
        self.assertEqual(collected["root_count"], 2)
        self.assertEqual(collected["relation_record_count"], 1)
        self.assertEqual(collected["relation_pair_count"], 1)
        self.assertEqual(
            [row["id"] for row in _root_entry(dataset, "partners")["root"]["records"]],
            oracle_partners.ids,
        )
        self.assertEqual(
            [row["id"] for row in _root_entry(dataset, "categories")["root"]["records"]],
            oracle_categories.ids,
        )
        self.assertEqual(
            [(parent["id"], child["id"]) for parent, child in _nested_edge_pairs(dataset, "categories", "partners")],
            [(visible_partner.id, allowed_category.id)],
        )

    def test_multi_root_aggregate_does_not_require_or_fabricate_source_identity(self):
        """验证跨根汇总只做结构核对并保持证据不足语义，不强制身份列。"""
        partner = self.env["res.partner"].create({"name": "M3-M06 aggregate " + uuid4().hex})
        user = self.env.user
        sources = [
            {"key": "partners", "source_query": {
                "model": "res.partner", "domain": [["id", "=", partner.id]],
                "fields": ["id", "name"], "order": "id asc",
            }, "collections": []},
            {"key": "users", "source_query": {
                "model": "res.users", "domain": [["id", "=", user.id]],
                "fields": ["login"], "order": "id asc",
            }, "collections": []},
        ]
        tables = [{
            "name": "Summary",
            "source": None,
            "source_nodes": [
                {"root_key": "partners", "node_key": "root"},
                {"root_key": "users", "node_key": "root"},
            ],
            "columns": [
                {"label": "Partner count", "source_field": None, "source_refs": [
                    {"root_key": "partners", "node_key": "root", "field": "id"},
                ], "aggregate_operation": "count"},
                {"label": "Login", "source_field": None, "source_refs": [
                    {"root_key": "users", "node_key": "root", "field": "login"},
                ], "aggregate_operation": None},
            ],
        }]
        collected = collect_export_dataset(
            self.env, None, [], tables, "grouped_aggregate", sources=sources
        )
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Summary"
        sheet.append(["Partner count", "Login"])
        sheet.append([1, user.login])
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        result = verify_export_workbook(stream.getvalue(), "summary.xlsx", collected)
        self.assertEqual(result["result"], "INSUFFICIENT_EVIDENCE", result)
        self.assertIsNone(result["identity_verified"])
        self.assertIn("cross_root_aggregate", result["unverified_scope"])

    def test_many2one_empty_relation_is_nested_as_null(self):
        """验证 Many2one 无关联记录时输出 null，并保留零条关系的摘要。"""
        root = self.env["res.partner"].create({"name": "M3 empty M2O " + uuid4().hex})
        result = collect_export_dataset(
            self.env,
            {"model": "res.partner", "domain": [["id", "=", root.id]], "fields": ["name"], "order": "id asc"},
            [{
                "key": "salesperson",
                "relation_field": "user_id",
                "relation_model": "res.users",
                "inverse_field": None,
                "fields": ["name"],
                "order": "id asc",
            }],
            [
                {"name": "Roots", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
                {"name": "Salespersons", "source": "salesperson", "columns": [{"label": "Name", "source_field": "name"}]},
            ],
            "record_projection",
        )

        root_node = _root_entry(result["dataset"])["root"]["records"][0]
        self.assertIsNone(root_node["relations"]["salesperson"])
        edge = _root_entry(result["dataset"])["relations"][0]
        self.assertEqual(edge["record_count"], 0)
        self.assertEqual(edge["pair_count"], 0)
        self.assertEqual(result["relation_record_count"], 0)

    def test_invalid_relation_plans_are_rejected_before_record_reads(self):
        """验证无效关系图、字段、comodel 和 inverse 在任何 ORM 数据页读取前被拒绝。"""
        base_query = {
            "model": "res.partner",
            "domain": [],
            "fields": ["name"],
            "order": "id asc",
        }
        base_collections = [{
            "key": "children",
            "relation_field": "child_ids",
            "relation_model": "res.partner",
            "inverse_field": "parent_id",
            "fields": ["name"],
            "order": "id asc",
        }]
        base_tables = [
            {"name": "Roots", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
        ]
        invalid_plans = []
        for key, value in (
            ("parent_key", "unknown_parent"),
            ("key", "invalid/key"),
            ("relation_field", "missing_relation"),
            ("relation_model", "res.users"),
            ("inverse_field", "wrong_inverse"),
            ("fields", ["missing_child_field"]),
        ):
            collections = deepcopy(base_collections)
            collections[0][key] = value
            invalid_plans.append((f"invalid {key}", base_query, collections, base_tables))

        duplicate_key = deepcopy(base_collections)
        duplicate_key.append(deepcopy(base_collections[0]))
        invalid_plans.append(("duplicate collection key", base_query, duplicate_key, base_tables))

        forward_reference = deepcopy(base_collections)
        forward_reference[0]["parent_key"] = "declared_later"
        invalid_plans.append(("forward parent reference", base_query, forward_reference, base_tables))

        invalid_query = deepcopy(base_query)
        invalid_query["fields"] = ["name", "missing_root_field"]
        invalid_plans.append(("invalid root field", invalid_query, base_collections, base_tables))

        for label, query, collections, tables in invalid_plans:
            with self.subTest(plan=label), patch(
                "odoo.addons.office_engine_m3.services.dataset_collector._read_pages"
            ) as read_pages:
                with self.assertRaises(ValidationError):
                    collect_export_dataset(self.env, query, collections, tables, "record_projection")
                read_pages.assert_not_called()

    def test_one2many_root_field_must_be_declared_only_as_collection(self):
        """确认 One2many 关系只通过集合计划读取，并给出可供 Agent 修订的具体字段名。"""
        from odoo.exceptions import ValidationError

        parent = self.env["res.partner"].create({"name": "M4 collection-only " + uuid4().hex})
        source_query = {
            "model": "res.partner",
            "domain": [["id", "=", parent.id]],
            "fields": ["name", "child_ids"],
            "order": "id asc",
        }
        collections = [{
            "key": "children",
            "relation_field": "child_ids",
            "relation_model": "res.partner",
            "inverse_field": "parent_id",
            "fields": ["name"],
            "order": "id asc",
        }]
        tables = [
            {"name": "Parents", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
        ]

        with self.assertRaisesRegex(
            ValidationError,
            r"One2many or Many2many fields belong only in collections.*remove 'child_ids'.*declare the relation once",
        ):
            collect_export_dataset(self.env, source_query, collections, tables, "record_projection")

    def test_nested_relation_field_must_be_a_separate_collection_edge(self):
        """确认子集合中的 One2many 字段须另建关系边，错误回执给出可执行修订信息。"""
        from odoo.exceptions import ValidationError

        root = self.env["res.partner"].create({"name": "M3 nested validation " + uuid4().hex})
        query = {
            "model": "res.partner",
            "domain": [["id", "=", root.id]],
            "fields": ["name"],
            "order": "id asc",
        }
        collections = [{
            "key": "children",
            "relation_field": "child_ids",
            "relation_model": "res.partner",
            "inverse_field": "parent_id",
            "fields": ["name", "child_ids"],
            "order": "id asc",
        }]
        tables = [
            {"name": "Roots", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {"name": "Children", "source": "children", "columns": [{"label": "Name", "source_field": "name"}]},
        ]

        with self.assertRaisesRegex(
            ValidationError,
            r"Relation field 'child_ids' cannot appear in collection 'children' fields.*"
            r"separate collection edge with parent_key='children'",
        ):
            collect_export_dataset(self.env, query, collections, tables, "record_projection")

    def test_new_export_candidate_waits_for_accept_then_finalize(self):
        """验证 `test_new_export_candidate_waits_for_accept_then_finalize` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        partners = self.env["res.partner"].create([
            {"name": f"M3 lifecycle partner {index:03d}", "email": f"m3-life-{uuid4().hex}@example.invalid"}
            for index in range(148)
        ])
        env = self._owner_env()
        thread = self._make_thread(env)
        intent = self._user(thread, "Export all 148 synthetic partners with their names and emails.")
        complete_task = (
            "Export all 148 synthetic partners with their names and emails. Keep one row per partner, "
            "preserve all requested fields, and provide the generated workbook for review."
        )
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
                "effective_task": complete_task,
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
        self.assertIn("User task:\n" + complete_task, adapter.calls[0]["instruction"])
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["schema_version"], "office.data-handoff-receipt.v5")
        self.assertEqual(receipt["source"]["kind"], "new")
        self.assertEqual(receipt["source"]["root_count"], 148)
        self.assertEqual(receipt["source"]["collected_count"], 148)
        self.assertEqual(receipt["workbook"]["expected_records"], 148)
        self.assertEqual(receipt["workbook"]["matched_records"], 148)
        self.assertEqual(receipt["output_sha256"], candidate.output_sha256)
        self.assertEqual(receipt["freshness"], {"checked_at_collection": True, "requeried_before_accept": False})
        self.assertEqual(receipt["collection_window"]["source_view"], "single_odoo_transaction")
        self.assertEqual(receipt["handoff"]["profile"], "hosted_ci_multi_root_dataset_json_v1")
        self.assertEqual(receipt["handoff"]["envelope_schema"], "office.export.multi_root_dataset.v1")
        self.assertEqual(receipt["source"]["roots_count"], 1)
        self.assertEqual(receipt["handoff"]["provider_dataset_filename"], "dataset.json")
        self.assertEqual(len(receipt["handoff"]["provider_dataset_file_sha256"]), 64)
        self.assertGreater(receipt["handoff"]["provider_dataset_file_bytes"], 0)
        self.assertEqual(adapter.calls[0]["operation"], "edit")
        self.assertNotIn("<office_export_handoff>", adapter.calls[0]["instruction"])
        provider_dataset = json.loads(adapter.calls[0]["input_files"][0][1].decode("utf-8"))
        self.assertEqual(provider_dataset["schema_version"], "office.export.multi_root_dataset.v1")
        self.assertEqual(receipt["handoff"]["payload_sha256"], receipt["handoff"]["provider_dataset_file_sha256"])
        self.assertEqual(receipt["handoff"]["payload_bytes"], receipt["handoff"]["provider_dataset_file_bytes"])
        self.assertEqual(receipt["handoff"]["provider_input_sha256"], hashlib.sha256(adapter.calls[0]["input_xlsx"]).hexdigest())
        self.assertEqual(result["provider_input_sha256"], receipt["handoff"]["provider_input_sha256"])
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
        """验证 `test_current_export_uses_m2_edit_candidate_and_keeps_current_until_accept` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        env, session, thread, _source_message, _source, _request, _output, parent = self._versioned_session_fixture()
        from ..services.export_orchestrator import _write_version

        legacy_v4_receipt = {
            "schema_version": "office.data-handoff-receipt.v4",
            "source": {
                "kind": "current",
                "root_count": 1,
                "collected_count": 1,
                "identity_sha256": "1" * 64,
                "query_sha256": "2" * 64,
                "relation_pair_count": 0,
                "relation_sha256": "3" * 64,
                "relations": {},
                "security_scope_sha256": "4" * 64,
            },
            "handoff": {
                "payload_sha256": "5" * 64,
                "payload_bytes": 2,
                "provider_dataset_filename": "dataset.json",
                "provider_dataset_file_sha256": "5" * 64,
                "provider_dataset_file_bytes": 2,
                "payload_file_bytes_identical": True,
            },
            "workbook": {"profile": "record_projection", "expected_records": 1},
        }
        legacy_v4_json = json.dumps(legacy_v4_receipt, ensure_ascii=False, separators=(",", ":"))
        # 历史版本的 receipt 保持原文；新导出只为新 Candidate 写入 v5。
        _write_version(parent, {"data_integrity_receipt_json": legacy_v4_json})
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
        self.assertEqual(parent.data_integrity_receipt_json, legacy_v4_json)
        self.assertEqual(json.loads(parent.data_integrity_receipt_json), legacy_v4_receipt)
        receipt = json.loads(candidate.data_integrity_receipt_json)
        self.assertEqual(receipt["schema_version"], "office.data-handoff-receipt.v5")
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
        """验证 `test_reject_new_export_candidate_keeps_session_unmodified` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证 `test_resource_limit_fails_before_session_or_provider_dispatch` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证 `test_query_page_failure_is_reported_without_candidate_creation` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证 `test_relation_row_limit_fails_before_provider_dispatch` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证 `test_indeterminate_provider_attempt_is_not_silently_replayed` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        partner = self.env["res.partner"].create({"name": "M3 indeterminate provider " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        plan = self._root_plan([partner.id])

        class _IndeterminateAdapter:
            """封装 `_IndeterminateAdapter` 对应的数据或测试辅助行为，供所属模块复用。"""
            def __init__(self):
                self.calls = []

            def execute(self, **kwargs):
                """执行 `execute` 所标识的输入、状态或结果。参数：`kwargs`：传递给下游调用的扩展关键字参数。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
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

    def test_business_projection_mismatch_remains_reviewable_without_advancing_current(self):
        """验证本地业务投影差异仅作诊断，Candidate 仍等待用户审阅且不推进 Current。"""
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
        self.assertEqual(result["operation_status"], "candidate_review_required", result)
        self.assertEqual(len(adapter.calls), 1)
        candidate = env["office.workbook.version"].browse(result["candidate_version_id"])
        session = candidate.session_id
        self.assertIn(candidate.state, {"verified", "partially_verified"})
        self.assertEqual(result["verification_result"], "MISMATCH", result)
        self.assertTrue(result["requires_user_acceptance"])
        self.assertFalse(session.current_version_id)
        self.assertFalse(session.last_valid_version_id)
        self.assertEqual(session.document_revision, 0)

    def test_projection_verifier_rejects_missing_or_duplicate_identity(self):
        """验证 `test_projection_verifier_rejects_missing_or_duplicate_identity` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        for row in _root_entry(collected["dataset"])["root"]["records"]:
            sheet.append([row["fields"]["name"], row["fields"].get("email"), row["id"]])
        sheet.append([_root_entry(collected["dataset"])["root"]["records"][0]["fields"]["name"], None, records[0].id])
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        with self.assertRaisesRegex(Exception, "missing or extra data row"):
            verify_export_workbook(stream.getvalue(), "candidate.xlsx", collected)

    def test_projection_verifier_accepts_blank_auxiliary_columns_without_weakening_data_checks(self):
        """验证 `test_projection_verifier_accepts_blank_auxiliary_columns_without_weakening_data_checks` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        records = self.env["res.partner"].create([
            {"name": "M3 aux-column A " + uuid4().hex, "email": f"aux-a-{uuid4().hex}@example.invalid"},
            {"name": "M3 aux-column B " + uuid4().hex, "email": f"aux-b-{uuid4().hex}@example.invalid"},
        ])
        plan = self._root_plan(records.ids)
        collected = collect_export_dataset(
            self.env, plan["source_query"], plan["collections"], plan["tables"], plan["verification_profile"]
        )

        def build_book(*, parent_value=None, helper_value=None, duplicate_identity=False, wrong_email=False):
            """构建 `build_book` 所标识的输入、状态或结果。参数：`parent_value`：参与该处理的输入值，具体格式沿用现有调用约定。；`helper_value`：参与该处理的输入值，具体格式沿用现有调用约定。；`duplicate_identity`：参与该处理的输入值，具体格式沿用现有调用约定。；`wrong_email`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Records"
            sheet.append(["__office_parent_id", "Name", "Trace helper", "__office_record_id", "Email"])
            for index, row in enumerate(_root_entry(collected["dataset"])["root"]["records"]):
                email = row["fields"]["email"] + ".wrong" if wrong_email and index == 0 else row["fields"]["email"]
                sheet.append([
                    parent_value,
                    row["fields"]["name"],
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

    def test_projection_verifier_maps_empty_char_to_blank_but_preserves_boolean_false(self):
        """验证 Odoo 空 Char 可写成 XLSX 空格，同时 Boolean False 仍须精确保留。"""
        partner = self.env["res.partner"].create({
            "name": "M3 blank projection " + uuid4().hex,
            "email": False,
            "is_company": False,
        })
        source_query = {
            "model": "res.partner",
            "domain": [["id", "=", partner.id]],
            "fields": ["name", "email", "is_company"],
            "order": "id asc",
        }
        tables = [{
            "name": "Records",
            "source": "root",
            "columns": [
                {"label": "Name", "source_field": "name"},
                {"label": "Email", "source_field": "email"},
                {"label": "Is Company", "source_field": "is_company"},
            ],
        }]
        collected = collect_export_dataset(self.env, source_query, [], tables, "record_projection")
        # JSON Collector 可合法保留空 Char 为空字符串；Excel 空单元格读取为 None。
        _root_entry(collected["dataset"])["root"]["records"][0]["email"] = ""

        def build_book(active_value):
            """构造单行投影工作簿；参数为 Active 单元格值，返回 XLSX 字节。"""
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Records"
            sheet.append(["Name", "Email", "Is Company", "__office_record_id"])
            sheet.append([partner.name, None, active_value, partner.id])
            sheet.column_dimensions["D"].hidden = True
            stream = BytesIO()
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        verified = verify_export_workbook(build_book(False), "candidate.xlsx", collected)
        self.assertTrue(verified["identity_verified"])
        self.assertEqual(verified["projected_rows"], 1)
        with self.assertRaisesRegex(Exception, "selected source value"):
            verify_export_workbook(build_book(None), "candidate.xlsx", collected)

    def test_relation_projection_can_verify_selected_parent_fields_by_exact_pair(self):
        """验证关系明细可通过已验证的父子对投影父字段，且错误映射仍被精确拒绝。"""
        category = self.env["res.partner.category"].create({"name": "M4 parent projection " + uuid4().hex})
        partner = self.env["res.partner"].create({
            "name": "M4 parent projection " + uuid4().hex,
            "email": f"parent-{uuid4().hex}@example.invalid",
            "category_id": [(6, 0, [category.id])],
        })
        source_query = {
            "model": "res.partner",
            "domain": [["id", "=", partner.id]],
            "fields": ["name", "email"],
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
            {"name": "Partners", "source": "root", "columns": [{"label": "Name", "source_field": "name"}]},
            {
                "name": "Categories",
                "source": "categories",
                "columns": [
                    {"label": "Category", "source_field": "name"},
                    {"label": "Contact Email", "source_field": "parent.email"},
                ],
            },
        ]
        collected = collect_export_dataset(
            self.env, source_query, collections, tables, "record_projection"
        )

        workbook = Workbook()
        partners_sheet = workbook.active
        partners_sheet.title = "Partners"
        partners_sheet.append(["Name", "__office_record_id"])
        root = _root_entry(collected["dataset"])["root"]["records"][0]
        partners_sheet.append([root["fields"]["name"], root["id"]])
        categories_sheet = workbook.create_sheet("Categories")
        categories_sheet.append([
            "Category", "Contact Email", "__office_parent_id", "__office_record_id"
        ])
        for parent_node, category_node in _nested_edge_pairs(collected["dataset"], "categories"):
            categories_sheet.append([
                category_node["fields"]["name"],
                parent_node["fields"]["email"],
                parent_node["id"],
                category_node["id"],
            ])
        for index in (2, 3):
            categories_sheet.column_dimensions[get_column_letter(index)].hidden = True
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()

        result = verify_export_workbook(stream.getvalue(), "candidate.xlsx", collected)
        self.assertEqual(result["result"], "VERIFIED", result)
        self.assertEqual(result["projected_rows"], 2)

        bad_workbook = load_workbook(BytesIO(stream.getvalue()))
        bad_workbook["Categories"]["B2"] = "wrong@example.invalid"
        bad_stream = BytesIO()
        bad_workbook.save(bad_stream)
        bad_workbook.close()
        with self.assertRaisesRegex(
            ValidationError,
            r"worksheet 'Categories' cell B2 .*source_field 'parent.email'.*selected source value",
        ):
            verify_export_workbook(bad_stream.getvalue(), "candidate.xlsx", collected)

        # 不适用的 parent.<field> 呈现提示不能阻断合法 Collector 查询。
        collected_without_layout = collect_export_dataset(
            self.env,
            {**source_query, "fields": ["name"]},
            collections,
            tables,
            "record_projection",
        )
        self.assertEqual(collected_without_layout["root_count"], 1)
        self.assertGreater(collected_without_layout["relation_pair_count"], 0)

    def test_projection_verifier_compares_xlsx_date_as_calendar_date(self):
        """验证 XLSX 日期单元格按日历日期比较，并拒绝不同日期值。"""
        table = {
            "name": "Records",
            "source": "root",
            "columns": [{"label": "Date", "source_field": "date"}],
        }
        collected = {
            "plan": {
                "verification_profile": "record_projection",
                "tables": [table],
                "fields": ["date"],
                "field_types": {"date": "date"},
            },
            "dataset": {
                "roots": [{
                    "key": "root",
                    "root": {
                    "fields": ["id", "date"],
                    "records": [{"id": 1, "fields": {"date": date(2026, 10, 1)}, "relations": {}}],
                    },
                    "relations": [],
                }],
            },
        }

        def build_book(cell_date):
            """构建 `build_book` 所标识的输入、状态或结果。参数：`cell_date`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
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
        """验证 `test_relation_projection_rejects_missing_or_misassociated_child_rows` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        edge_metadata = next(item for item in _root_entry(dataset)["relations"] if item["key"] == "categories")
        self.assertEqual(edge_metadata["record_count"], 2)
        self.assertEqual(edge_metadata["pair_count"], 3)

        def workbook_bytes(*, omit_pair=False, misassociate=False):
            """处理 `workbook_bytes` 所标识的输入、状态或结果。参数：`omit_pair`：参与该处理的输入值，具体格式沿用现有调用约定。；`misassociate`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
            workbook = Workbook()
            root_sheet = workbook.active
            root_sheet.title = "Parents"
            root_sheet.append(["Name", "__office_record_id"])
            for row in _root_entry(dataset)["root"]["records"]:
                root_sheet.append([row["fields"]["name"], row["id"]])
            relation_sheet = workbook.create_sheet("Categories")
            relation_sheet.append(["Category", "__office_parent_id", "__office_record_id"])
            pairs = _nested_edge_pairs(dataset, "categories")
            for index, (parent_node, child_node) in enumerate(pairs):
                if omit_pair and index == len(pairs) - 1:
                    continue
                if misassociate and index == 0:
                    parent_id = parents[1].id
                else:
                    parent_id = parent_node["id"]
                relation_sheet.append([child_node["fields"]["name"], parent_id, child_node["id"]])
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
        """验证 `test_handoff_digest_mismatch_stops_before_provider_and_candidate_creation` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证 `test_provider_without_usable_candidate_is_failed_without_advancing_current` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
        partner = self.env["res.partner"].create({"name": "M3 provider no output " + uuid4().hex})
        env = self._owner_env()
        thread = self._make_thread(env)
        self._user(thread, "Export the synthetic contact.")
        tool_message = self._tool(thread)
        plan = self._root_plan([partner.id])

        class _NoOutputAdapter:
            """封装 `_NoOutputAdapter` 对应的数据或测试辅助行为，供所属模块复用。"""
            def execute(self, **_kwargs):
                """执行 `execute` 所标识的输入、状态或结果。参数：`_kwargs`：传递给下游调用的扩展关键字参数。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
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
        """验证 `test_root_and_handoff_resource_limits_accept_exact_boundary` 所表达的场景；具体通过条件由函数主体中的断言定义。返回：无返回值；测试结果通过断言或测试运行器状态呈现。"""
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
        """验证权限不可见的关联行和错误 inverse 身份均被 Collector 拒绝。"""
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
            """处理 `hide_related_rows` 所标识的输入、状态或结果。参数：`model`：目标 Odoo 模型或模型技术名。；`domain`：用于 ORM 查询的 Domain。；`fields`：需要读取或处理的字段集合。；`order`：结果排序表达式。；`kwargs`：传递给下游调用的扩展关键字参数。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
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
            """处理 `corrupt_inverse` 所标识的输入、状态或结果。参数：`model`：目标 Odoo 模型或模型技术名。；`domain`：用于 ORM 查询的 Domain。；`fields`：需要读取或处理的字段集合。；`order`：结果排序表达式。；`kwargs`：传递给下游调用的扩展关键字参数。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
            nonlocal calls
            calls += 1
            rows, count, pages = original_read_pages(model, domain, fields, order, **kwargs)
            if calls == 2:
                rows = [dict(row, parent_id=[outsider.id, outsider.name]) for row in rows]
            return rows, count, pages

        with patch("odoo.addons.office_engine_m3.services.dataset_collector._read_pages", side_effect=corrupt_inverse):
            with self.assertRaisesRegex(ValidationError, "points outside its selected parent dataset"):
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
        root_rows = _root_entry(payload)["root"]["records"]
        tables = payload["tables"]
        group_table = next(item for item in tables if any(column.get("aggregate_operation") for column in item["columns"]))
        group_columns = [column for column in group_table["columns"] if not column.get("aggregate_operation")]
        metric_columns = [column for column in group_table["columns"] if column.get("aggregate_operation")]
        groups = {}
        for record in root_rows:
            values = {**record["fields"], "id": record["id"]}
            key = tuple(values.get(column["source_field"]) for column in group_columns)
            bucket = groups.setdefault(key, {column["label"]: 0 for column in metric_columns})
            for column in metric_columns:
                value = values.get(column["source_field"])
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
                    values = {**record["fields"], "id": record["id"]}
                    worksheet.append([values.get(column["source_field"]) for column in columns] + [record["id"]])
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

    def test_grouped_aggregate_reports_missing_identity_on_detail_not_summary(self):
        """验证汇总表无需身份列，明细表缺列时回执指出具体工作表。"""
        _env, _records, _query, _tables, collected, _oracle = self._aggregate_fixture(include_detail=True)
        payload = {
            "schema_version": "office.export.multi_root_dataset.v1",
            "roots": [{
                "key": "root",
                "root": _root_entry(collected["dataset"])["root"],
                "relations": _root_entry(collected["dataset"])["relations"],
            }],
            "tables": collected["plan"]["tables"],
        }
        valid_content = self._aggregate_handoff_workbook(payload)
        valid_result = verify_export_workbook(valid_content, "summary.xlsx", collected)
        self.assertEqual(valid_result["result"], "VERIFIED", valid_result)

        workbook = load_workbook(BytesIO(valid_content))
        detail_sheet = workbook["Details"]
        identity_column = next(
            index for index, cell in enumerate(detail_sheet[1], start=1)
            if cell.value == "__office_record_id"
        )
        detail_sheet.delete_cols(identity_column)
        corrupted = BytesIO()
        workbook.save(corrupted)
        workbook.close()

        with self.assertRaisesRegex(
            ValidationError,
            "Detail worksheet 'Details' has a missing `__office_record_id` identity column",
        ):
            verify_export_workbook(corrupted.getvalue(), "summary.xlsx", collected)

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
        for row_number, row in enumerate(_root_entry(collected["dataset"])["root"]["records"], start=2):
            detail.cell(row_number, 1, row["fields"]["is_company"])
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
