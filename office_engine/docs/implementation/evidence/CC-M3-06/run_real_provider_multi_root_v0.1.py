"""使用合成多根数据验证正式 Office → Provider → Hosted CI 文件交付链。"""

import hashlib
import json
import os
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from openpyxl import load_workbook

from odoo.addons.office_engine_m2.services.workbook_version_service import _read_attachment
from odoo.addons.office_engine_m3.services.export_orchestrator import (
    _provider_dependencies,
)


EVIDENCE_DIR = Path(
    "office_engine/docs/implementation/evidence/CC-M3-06/provider_component_run_02"
).resolve()
EXPECTED_DATABASE = "odoo18e_llm"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-5.6-luna"


def _write_json(path, value):
    """以仅当前所有者可读写权限保存合成数据验收证据。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n").encode()
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    try:
        os.fchmod(fd, 0o600)
        os.write(fd, encoded)
    finally:
        os.close(fd)


def _dump_response(response):
    """将 SDK 响应转换成 JSON，供 Hosted CI 调用审计使用。"""
    if hasattr(response, "model_dump"):
        return response.model_dump(mode="json", exclude_none=True)
    if isinstance(response, dict):
        return response
    raise TypeError("The OpenAI SDK response cannot be serialized for evidence.")


class _AuditedResponses:
    """在真实 Responses 边界逐次记录请求与执行结果，不改变 Provider 行为。"""

    def __init__(self, target, shared_state):
        self._target = target
        self._shared_state = shared_state

    @property
    def calls(self):
        """返回由所有带选项 Client wrapper 共享的真实 Responses 请求计数。"""
        return self._shared_state["calls"]

    def create(self, *args, **kwargs):
        """保存合成请求及本次返回的 Hosted CI 执行代码，然后返回原始响应。"""
        self._shared_state["calls"] += 1
        call_number = self._shared_state["calls"]
        request_path = EVIDENCE_DIR / "provider_requests" / f"request_{call_number:02d}.json"
        response_path = EVIDENCE_DIR / "provider_responses" / f"response_{call_number:02d}.json"
        code_path = EVIDENCE_DIR / "hosted_ci" / f"execution_{call_number:02d}.json"
        _write_json(request_path, {"args": args, "kwargs": kwargs})
        response = self._target.create(*args, **kwargs)
        raw = _dump_response(response)
        payload = {
            key: raw[key]
            for key in ("id", "object", "created_at", "status", "model", "usage")
            if key in raw
        }
        payload["output"] = [
            item for item in raw.get("output", [])
            if item.get("type") in {"code_interpreter_call", "message"}
        ]
        _write_json(response_path, payload)
        _write_json(code_path, [
            {
                "id": item.get("id"),
                "status": item.get("status"),
                "code": item.get("code"),
                "outputs": item.get("outputs"),
            }
            for item in payload["output"]
            if item.get("type") == "code_interpreter_call"
        ])
        return response


class _AuditedClient:
    """仅包装现有 Client 的 Responses 与文件接口，继续复用真实 Adapter。"""

    def __init__(self, target, shared_state=None):
        self._target = target
        self._shared_state = shared_state or {"calls": 0}
        self.responses = _AuditedResponses(target.responses, self._shared_state)
        self.files = _AuditedFiles(target.files)

    def with_options(self, **kwargs):
        """保留 SDK timeout/retry 配置，并把审计代理应用到相同的 Client。"""
        return _AuditedClient(self._target.with_options(**kwargs), self._shared_state)

    def __getattr__(self, name):
        return getattr(self._target, name)


class _AuditedFiles:
    """在文件上传边界保存 Collector 的唯一 dataset.json 原始字节。"""

    def __init__(self, target):
        self._target = target

    def create(self, *args, **kwargs):
        """保存 dataset.json 字节后原样调用 SDK Files API。"""
        file_value = kwargs.get("file")
        if isinstance(file_value, tuple) and len(file_value) >= 2 and file_value[0] == "dataset.json":
            stream = file_value[1]
            if hasattr(stream, "read"):
                position = stream.tell() if hasattr(stream, "tell") else None
                content = stream.read()
                if position is not None and hasattr(stream, "seek"):
                    stream.seek(position)
            else:
                content = stream
            if isinstance(content, bytes):
                path = EVIDENCE_DIR / "dataset.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                os.chmod(path, 0o600)
        return self._target.create(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._target, name)


def _assert_sheet_projection(workbook, sheet_name, expected_rows, root_key, node_key, relation=False):
    """用独立 ORM Oracle 核对行身份、关系父子身份及全部可见源字段。"""
    if sheet_name not in workbook.sheetnames:
        raise AssertionError(f"Missing worksheet {sheet_name!r}.")
    sheet = workbook[sheet_name]
    header_cells = list(sheet.iter_rows(min_row=1, max_row=1, values_only=True))[0]
    headers = {value: index for index, value in enumerate(header_cells)}
    visible = ["Name", "Email"] if sheet_name == "Partners" else ["Category"] if sheet_name == "Partner Categories" else ["Category"]
    for name in visible:
        if name not in headers:
            raise AssertionError(f"{sheet_name} is missing visible column {name!r}.")
    for name in ("__office_root_key", "__office_node_key", "__office_record_id"):
        if name not in headers:
            raise AssertionError(f"{sheet_name} is missing composite identity column {name!r}.")
    if relation and "__office_parent_id" not in headers:
        raise AssertionError(f"{sheet_name} is missing its direct parent identity column.")
    expected = {}
    for row in expected_rows:
        identity = (row.get("parent_id"), row["id"]) if relation else row["id"]
        if identity in expected:
            raise AssertionError(f"Oracle contains a duplicate projection identity in {sheet_name}: {identity!r}.")
        expected[identity] = row

    actual = {}
    for cells in sheet.iter_rows(min_row=2, values_only=True):
        if not any(value is not None for value in cells):
            continue
        record_id = cells[headers["__office_record_id"]]
        parent_id = cells[headers["__office_parent_id"]] if relation else None
        identity = (parent_id, record_id) if relation else record_id
        if identity in actual:
            raise AssertionError(f"{sheet_name} contains duplicate row identity {identity!r}.")
        if cells[headers["__office_root_key"]] != root_key:
            raise AssertionError(f"{sheet_name} has an incorrect root identity.")
        if cells[headers["__office_node_key"]] != node_key:
            raise AssertionError(f"{sheet_name} has an incorrect node identity.")
        actual[identity] = cells
    if set(actual) != set(expected):
        raise AssertionError(f"{sheet_name} row count or identity set differs from the ORM Oracle.")
    for identity, source in expected.items():
        row = actual[identity]
        expected_values = {"Name": source["name"], "Email": source.get("email")} if sheet_name == "Partners" else {visible[0]: source["name"]}
        for label, value in expected_values.items():
            if row[headers[label]] != value:
                raise AssertionError(f"{sheet_name} field {label!r} differs for {identity!r}.")
    return {"rows": len(expected), "identity_set": "MATCH", "visible_fields": visible}


def run():
    """正式执行多根合成数据导出并回滚所有 Odoo 记录、Thread 与 Candidate。"""
    if env.cr.dbname != EXPECTED_DATABASE:
        raise RuntimeError("This integration is restricted to the existing odoo18e_llm development database.")
    started = datetime.now(timezone.utc)
    prefix = "CC-M3-06 synthetic " + uuid4().hex[:10]
    try:
        providers = env["llm.provider"].search([("name", "=", PROVIDER_NAME), ("service", "=", "openai")])
        if len(providers) != 1:
            raise RuntimeError("The configured OpenAI Provider is not uniquely available.")
        models = env["llm.model"].search([("name", "=", MODEL_NAME), ("provider_id", "=", providers.id)])
        if len(models) != 1:
            raise RuntimeError("The authorized GPT-5.6 Luna model is not uniquely available.")
        category_rows = env["res.partner.category"].create([
            {"name": f"{prefix} category A"},
            {"name": f"{prefix} category B"},
        ])
        partner_rows = env["res.partner"].create([
            {
                "name": f"{prefix} partner A",
                "email": f"{uuid4().hex[:12]}@example.invalid",
                "category_id": [(6, 0, category_rows[:1].ids)],
            },
            {
                "name": f"{prefix} partner B",
                "email": f"{uuid4().hex[:12]}@example.invalid",
                "category_id": [(6, 0, category_rows.ids)],
            },
        ])

        # Oracle 直接读取合成 ORM 记录与关系，独立于 Collector 输出构造期望值。
        partner_oracle = partner_rows.read(["id", "name", "email", "category_id"])
        category_oracle = category_rows.read(["id", "name"])
        categories_by_id = {row["id"]: row for row in category_oracle}
        partner_projection = [{key: row[key] for key in ("id", "name", "email")} for row in partner_oracle]
        relation_projection = []
        for row in partner_oracle:
            for category_id in row["category_id"]:
                relation_projection.append({
                    "id": category_id,
                    "name": categories_by_id[category_id]["name"],
                    "parent_id": row["id"],
                })
        category_projection = category_oracle

        thread = env["llm.thread"].create({
            "name": prefix,
            "provider_id": providers.id,
            "model_id": models.id,
        })
        thread.message_post(
            body=(
                "Create one XLSX with worksheets Partners, Partner Categories, and Categories. "
                "Preserve every supplied source value. Keep one row for each declared root record and "
                "one row per declared partner-category relationship."
            ),
            llm_role="user",
            author_id=env.user.partner_id.id,
        )
        tool_message = thread.message_post(
            body="office",
            llm_role="tool",
            author_id=False,
            body_json={"type": "tool_execution", "tool_name": "office", "status": "started"},
        )

        sources = [
            {
                "key": "partners",
                "source_query": {
                    "model": "res.partner",
                    "domain": [["id", "in", partner_rows.ids]],
                    "fields": ["name", "email"],
                    "order": "id asc",
                },
                "collections": [{
                    "key": "categories",
                    "relation_field": "category_id",
                    "relation_model": "res.partner.category",
                    "inverse_field": None,
                    "fields": ["name"],
                    "order": "id asc",
                }],
            },
            {
                "key": "categories",
                "source_query": {
                    "model": "res.partner.category",
                    "domain": [["id", "in", category_rows.ids]],
                    "fields": ["name"],
                    "order": "id asc",
                },
                "collections": [],
            },
        ]

        def projection_table(name, root_key, node_key, columns):
            """构建来源唯一且可逐行追溯的测试投影表。"""
            node = {"root_key": root_key, "node_key": node_key}
            return {
                "name": name,
                "source": None,
                "source_nodes": [node],
                "columns": [
                    {
                        "label": label,
                        "source_field": None,
                        "source_refs": [{**node, "field": field_name}],
                        "aggregate_operation": None,
                    }
                    for label, field_name in columns
                ],
            }

        tables = [
            projection_table("Partners", "partners", "root", [("Name", "name"), ("Email", "email")]),
            projection_table("Partner Categories", "partners", "categories", [("Category", "name")]),
            projection_table("Categories", "categories", "root", [("Category", "name")]),
        ]
        dependencies = _provider_dependencies(env, thread)
        if not dependencies:
            raise RuntimeError("The configured real Provider dispatch is unavailable in this Odoo process.")
        adapter, provider_client, active_model, limits = dependencies
        if active_model != MODEL_NAME:
            raise RuntimeError("The Thread resolved to a model other than the authorized GPT-5.6 Luna.")
        audited_client = _AuditedClient(provider_client)
        office_tool = env["office.mapping.tool"].with_context(message=tool_message)
        # 仅在真实 Tool 边界注入请求审计代理；Adapter、Provider Client、模型和预算均来自正式配置。
        with patch(
            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
            return_value=(adapter, audited_client, active_model, limits),
        ):
            result = office_tool.office(
                action="export_records",
                workbook_source="new",
                source_query=None,
                collections=[],
                tables=tables,
                verification_profile="record_projection",
                sources=sources,
            )
        if result.get("status") != "confirmation_required":
            raise RuntimeError("The real Hosted CI call did not produce a reviewable Candidate.")

        version = env["office.workbook.version"].browse(result["candidate_version_id"]).exists()
        receipt = json.loads(version.data_integrity_receipt_json or "{}")
        if receipt.get("schema_version") != "office.data-handoff-receipt.v5":
            raise AssertionError("The Candidate does not contain receipt v5.")
        workbook_bytes, output_sha = _read_attachment(
            env, version.output_attachment_id, expected_sha=version.output_sha256
        )
        candidate_path = EVIDENCE_DIR / "candidate_multi_root.xlsx"
        candidate_path.parent.mkdir(parents=True, exist_ok=True)
        candidate_path.write_bytes(workbook_bytes)
        os.chmod(candidate_path, 0o600)
        workbook = load_workbook(BytesIO(workbook_bytes), data_only=True, read_only=True)
        oracle = {
            "Partners": _assert_sheet_projection(workbook, "Partners", partner_projection, "partners", "root"),
            "Partner Categories": _assert_sheet_projection(
                workbook, "Partner Categories", relation_projection, "partners", "categories", relation=True
            ),
            "Categories": _assert_sheet_projection(
                workbook, "Categories", category_projection, "categories", "root"
            ),
        }
        workbook.close()

        dataset_path = EVIDENCE_DIR / "dataset.json"
        if not dataset_path.is_file():
            raise AssertionError("The formal Adapter did not upload the Collector dataset.json.")
        dataset_bytes = dataset_path.read_bytes()
        data_file_sha = hashlib.sha256(dataset_bytes).hexdigest()
        if data_file_sha != receipt["handoff"]["payload_sha256"]:
            raise AssertionError("The captured Provider file bytes differ from the Collector receipt SHA.")
        provider_result = result.get("provider") or {}
        response_payloads = [
            json.loads(path.read_text())
            for path in sorted((EVIDENCE_DIR / "provider_responses").glob("response_*.json"))
        ]
        hosted_ci_calls = sum(
            1
            for payload in response_payloads
            for item in payload.get("output", [])
            if item.get("type") == "code_interpreter_call"
        )
        manifest = {
            "database": env.cr.dbname,
            "provider": PROVIDER_NAME,
            "model": MODEL_NAME,
            "started_at_utc": started.isoformat(),
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": result.get("status"),
            "formal_tool_entrypoint": "office.mapping.tool.office(action=export_records)",
            "operation_status": result.get("operation_status"),
            "candidate_state": version.state,
            "candidate_version_id": version.id,
            "candidate_bytes": len(workbook_bytes),
            "candidate_sha256": output_sha,
            "integrity_verification": result.get("projection_verification"),
            "oracle": {"result": "PASS", "worksheets": oracle},
            "dataset": {
                "bytes": len(dataset_bytes),
                "sha256": data_file_sha,
                "root_keys": json.loads(dataset_bytes)["roots"] and [
                    root["key"] for root in json.loads(dataset_bytes)["roots"]
                ],
                "root_count": receipt["source"]["roots_count"],
                "record_count": receipt["handoff"]["record_count"],
                "relation_pair_count": receipt["handoff"]["relation_pair_count"],
            },
            "receipt": receipt,
            "provider_result": provider_result,
            "responses_request_count": audited_client.responses.calls,
            "hosted_ci_call_count": hosted_ci_calls,
            "provider_usage": provider_result.get("usage"),
            "provider_evidence": {
                "requests_dir": "provider_requests/",
                "responses_dir": "provider_responses/",
                "hosted_ci_code_dir": "hosted_ci/",
            },
            "candidate_artifact": candidate_path.name,
            "accept_or_finalize_performed": False,
            "synthetic_fixture": {
                "root_partners": len(partner_projection),
                "independent_categories_root": len(category_projection),
                "partner_category_pairs": len(relation_projection),
            },
        }
        _write_json(EVIDENCE_DIR / "integration_manifest.json", manifest)
        print(json.dumps({
            "status": manifest["status"],
            "candidate_sha256": output_sha,
            "dataset_sha256": data_file_sha,
            "responses_request_count": audited_client.responses.calls,
            "oracle": manifest["oracle"],
            "responses_request_count": manifest["responses_request_count"],
            "hosted_ci_call_count": manifest["hosted_ci_call_count"],
            "usage": manifest["provider_usage"],
            "evidence_dir": str(EVIDENCE_DIR),
        }, ensure_ascii=False, sort_keys=True, default=str))
    finally:
        # 所有合成业务记录、Thread 和 Candidate 仅存在于本次测试事务。
        env.cr.rollback()


run()
