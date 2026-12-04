"""使用当前开发库的合成联系人，实测嵌套 JSON 文件到 Hosted CI 的交付链。"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from io import BytesIO

from openpyxl import load_workbook

from odoo.addons.office_engine_m2.services.workbook_version_service import _read_attachment
from odoo.addons.office_engine_m3.services.export_orchestrator import (
    _provider_dependencies,
    execute_export_records,
)


EVIDENCE_DIR = Path("office_engine/docs/implementation/evidence/CC-M3-05").resolve()
EXPECTED_DATABASE = "odoo18e_llm"
PROVIDER_NAME = "OpenAI GPT-5.6 Luna"
MODEL_NAME = "gpt-5.6-luna"


def _write_json(path, value):
    """以仅所有者可读写权限保存合成 Provider 证据。"""
    encoded = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n").encode()
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    try:
        os.fchmod(fd, 0o600)
        os.write(fd, encoded)
    finally:
        os.close(fd)


def _dump_response(response):
    """把 SDK 响应转换为 JSON 形式，以便检查 Hosted CI 执行证据。"""
    if hasattr(response, "model_dump"):
        return response.model_dump(mode="json", exclude_none=True)
    if isinstance(response, dict):
        return response
    raise TypeError("The OpenAI SDK response cannot be serialized for evidence.")


class _AuditedResponses:
    """观察真实 Responses 请求及响应，不改变 SDK 参数和返回对象。"""

    def __init__(self, target, request_path, response_path, code_path):
        self._target = target
        self._request_path = request_path
        self._response_path = response_path
        self._code_path = code_path

    def create(self, *args, **kwargs):
        """记录 Provider 收到的合成请求，并保留原始 SDK 响应。"""
        _write_json(self._request_path, {"args": args, "kwargs": kwargs})
        response = self._target.create(*args, **kwargs)
        raw_response = _dump_response(response)
        # 仅保留执行代码、最终文件引用和用量；Provider reasoning 字段不进入工程证据。
        payload = {
            key: raw_response[key]
            for key in ("id", "object", "created_at", "status", "model", "usage")
            if key in raw_response
        }
        payload["output"] = [
            item for item in raw_response.get("output", [])
            if item.get("type") in {"code_interpreter_call", "message"}
        ]
        _write_json(self._response_path, payload)
        code_items = []
        for item in payload.get("output", []):
            if item.get("type") == "code_interpreter_call":
                code_items.append({
                    "id": item.get("id"),
                    "status": item.get("status"),
                    "code": item.get("code"),
                    "outputs": item.get("outputs"),
                })
        _write_json(self._code_path, code_items)
        return response


class _AuditedClient:
    """代理现有 OpenAI Client，仅在 Responses 边界保存本次合成验收证据。"""

    def __init__(self, target, evidence_dir):
        self._target = target
        self._evidence_dir = evidence_dir
        self.files = _AuditedFiles(target.files, evidence_dir / "dataset.json")
        self.responses = _AuditedResponses(
            target.responses,
            evidence_dir / "provider_request.json",
            evidence_dir / "provider_response.json",
            evidence_dir / "hosted_ci_execution.json",
        )

    def with_options(self, **kwargs):
        """保留 SDK 原有 timeout 与 retry 参数，返回相同审计包装。"""
        return _AuditedClient(self._target.with_options(**kwargs), self._evidence_dir)

    def __getattr__(self, name):
        return getattr(self._target, name)


class _AuditedFiles:
    """在实际文件上传边界保存此次合成 JSON，不读取或修改其他资源。"""

    def __init__(self, target, dataset_path):
        self._target = target
        self._dataset_path = dataset_path

    def create(self, *args, **kwargs):
        """原样转发 SDK 文件上传，并保留传入的 dataset.json 字节。"""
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
                self._dataset_path.write_bytes(content)
                os.chmod(self._dataset_path, 0o600)
        return self._target.create(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._target, name)


def _sheet_projection(workbook, sheet_name, rows, parent_rows=None):
    """用独立 Oracle 检查工作表身份、可见字段值与直接父子关系。"""
    sheet = workbook[sheet_name]
    headers = {cell.value: index for index, cell in enumerate(sheet[1])}
    if "__office_record_id" not in headers:
        raise AssertionError(f"{sheet_name} is missing the required record identity column")
    if parent_rows is not None and "__office_parent_id" not in headers:
        raise AssertionError(f"{sheet_name} is missing the required parent identity column")
    if sheet.max_row - 1 != len(rows):
        raise AssertionError(f"{sheet_name} row count differs from the independent Oracle")

    actual = {}
    for cells in sheet.iter_rows(min_row=2, values_only=True):
        record_id = cells[headers["__office_record_id"]]
        parent_id = cells[headers["__office_parent_id"]] if parent_rows is not None else None
        identity = (parent_id, record_id) if parent_rows is not None else record_id
        if identity in actual:
            raise AssertionError(f"{sheet_name} contains duplicate identity {identity}")
        actual[identity] = cells

    expected = {}
    for row in rows:
        record_id = row["id"]
        parent_id = row.get("parent_id") if parent_rows is not None else None
        identity = (parent_id, record_id) if parent_rows is not None else record_id
        expected[identity] = row
    if set(actual) != set(expected):
        raise AssertionError(f"{sheet_name} identities or parent-child pairs differ from the independent Oracle")

    for identity, oracle_row in expected.items():
        values = actual[identity]
        for field_name in ("name", "email"):
            if field_name not in headers or values[headers[field_name]] != oracle_row[field_name]:
                raise AssertionError(f"{sheet_name} field {field_name!r} differs for {identity}")
        if parent_rows is not None:
            parent_email = parent_rows[oracle_row["parent_id"]]["email"]
            if values[headers["Parent email"]] != parent_email:
                raise AssertionError(f"{sheet_name} parent field differs for {identity}")
    return {"rows": len(expected), "identities": len(expected), "fields": ["name", "email"]}


def run():
    """运行受限的 Provider 组件集成，并在结束时回滚所有合成 Odoo 数据。"""
    if env.cr.dbname != EXPECTED_DATABASE:
        raise RuntimeError("The Provider integration is restricted to the existing odoo18e_llm database.")

    prefix = "CC-M3-05 synthetic " + uuid4().hex[:10]
    started = datetime.now(timezone.utc)
    try:
        providers = env["llm.provider"].search([
            ("name", "=", PROVIDER_NAME), ("service", "=", "openai"),
        ])
        if len(providers) != 1:
            raise RuntimeError("The authorized OpenAI Provider is not uniquely configured.")
        provider = providers
        models = env["llm.model"].search([
            ("name", "=", MODEL_NAME), ("provider_id", "=", provider.id),
        ])
        if len(models) != 1:
            raise RuntimeError("The authorized GPT-5.6 Luna model is not uniquely configured.")
        model = models

        root_rows = env["res.partner"].create([
            {"name": f"{prefix} root {index}", "email": f"root{index}@example.invalid"}
            for index in (1, 2)
        ])
        child_rows = env["res.partner"].create([
            {
                "name": f"{prefix} child {index}",
                "email": f"child{index}@example.invalid",
                "parent_id": root_rows[index - 1].id,
            }
            for index in (1, 2)
        ])
        grandchild_rows = env["res.partner"].create([
            {
                "name": f"{prefix} grandchild {index}",
                "email": f"grandchild{index}@example.invalid",
                "parent_id": child_rows[index - 1].id,
            }
            for index in (1, 2)
        ])

        # Oracle 直接从合成 ORM 记录构造，不从 Collector 输出复制期望结果。
        roots_oracle = env["res.partner"].browse(root_rows.ids).read(["id", "name", "email"])
        children_oracle = env["res.partner"].browse(child_rows.ids).read(["id", "name", "email", "parent_id"])
        grandchildren_oracle = env["res.partner"].browse(grandchild_rows.ids).read(
            ["id", "name", "email", "parent_id"]
        )
        roots_by_id = {row["id"]: row for row in roots_oracle}
        children_by_id = {row["id"]: row for row in children_oracle}
        expected = {
            "root": roots_oracle,
            "children": [
                {**row, "parent_id": row["parent_id"][0]}
                for row in children_oracle
            ],
            "grandchildren": [
                {**row, "parent_id": row["parent_id"][0]}
                for row in grandchildren_oracle
            ],
        }

        thread = env["llm.thread"].create({
            "name": prefix,
            "provider_id": provider.id,
            "model_id": model.id,
        })
        user_message = thread.message_post(
            body=(
                "Create one XLSX with worksheets named Parents, Children, and Grandchildren. "
                "Use the declared columns and preserve every supplied value. Keep one row per declared node."
            ),
            llm_role="user",
            author_id=env.user.partner_id.id,
        )
        tool_message = thread.message_post(
            body="office",
            llm_role="tool",
            author_id=False,
            body_json={"type": "tool_execution", "tool_name": "office", "status": "completed"},
        )

        source_query = {
            "model": "res.partner",
            "domain": [["id", "in", root_rows.ids]],
            "fields": ["name", "email"],
            "order": "id asc",
        }
        collections = [
            {
                "key": "children", "parent_key": "root", "relation_field": "child_ids",
                "relation_model": "res.partner", "inverse_field": "parent_id",
                "fields": ["name", "email"], "order": "id asc",
            },
            {
                "key": "grandchildren", "parent_key": "children", "relation_field": "child_ids",
                "relation_model": "res.partner", "inverse_field": "parent_id",
                "fields": ["name", "email"], "order": "id asc",
            },
        ]
        tables = [
            {"name": "Parents", "source": "root", "columns": [
                {"label": "name", "source_field": "name"},
                {"label": "email", "source_field": "email"},
            ]},
            {"name": "Children", "source": "children", "columns": [
                {"label": "Parent email", "source_field": "parent.email"},
                {"label": "name", "source_field": "name"},
                {"label": "email", "source_field": "email"},
            ]},
            {"name": "Grandchildren", "source": "grandchildren", "columns": [
                {"label": "Parent email", "source_field": "parent.email"},
                {"label": "name", "source_field": "name"},
                {"label": "email", "source_field": "email"},
            ]},
        ]
        dependencies = _provider_dependencies(env, thread)
        if not dependencies:
            raise RuntimeError("The configured real Provider dispatch is not available in this process.")
        adapter, provider_client, active_model, limits = dependencies
        if active_model != MODEL_NAME:
            raise RuntimeError("The Thread resolved to a different Provider model than the authorized model.")
        audited_client = _AuditedClient(provider_client, EVIDENCE_DIR)

        result = execute_export_records(
            env,
            thread,
            tool_message,
            workbook_source="new",
            source_query=source_query,
            collections=collections,
            tables=tables,
            verification_profile="record_projection",
            adapter=adapter,
            provider_client=audited_client,
            model=active_model,
            limits=limits,
        )
        if result.get("status") != "confirmation_required":
            raise RuntimeError("Hosted CI did not return a reviewable Candidate: " + json.dumps(result, default=str))

        version = env["office.workbook.version"].browse(result["candidate_version_id"]).exists()
        receipt = json.loads(version.data_integrity_receipt_json or "{}")
        workbook_bytes, workbook_sha = _read_attachment(
            env, version.output_attachment_id, expected_sha=version.output_sha256
        )
        workbook_path = EVIDENCE_DIR / "candidate_nested_dataset.xlsx"
        workbook_path.write_bytes(workbook_bytes)
        os.chmod(workbook_path, 0o600)
        workbook = load_workbook(BytesIO(workbook_bytes), data_only=True, read_only=True)
        oracle_result = {
            "Parents": _sheet_projection(workbook, "Parents", expected["root"]),
            "Children": _sheet_projection(
                workbook, "Children", expected["children"], roots_by_id
            ),
            "Grandchildren": _sheet_projection(
                workbook, "Grandchildren", expected["grandchildren"], children_by_id
            ),
        }
        workbook.close()

        if not (EVIDENCE_DIR / "dataset.json").is_file():
            raise AssertionError("The real Adapter did not upload the Collector dataset.json file.")
        provider_result = result.get("provider") or {}
        manifest = {
            "database": env.cr.dbname,
            "provider": PROVIDER_NAME,
            "model": MODEL_NAME,
            "run_started_utc": started.isoformat(),
            "run_finished_utc": datetime.now(timezone.utc).isoformat(),
            "outcome": result.get("operation_status"),
            "candidate_version_state": version.state,
            "candidate_output_sha256": workbook_sha,
            "candidate_output_bytes": len(workbook_bytes),
            "projection_result": result.get("projection_verification", {}).get("result"),
            "oracle": {"result": "PASS", "sheets": oracle_result},
            "receipt": receipt,
            "provider": provider_result,
            "hosted_ci_execution_code_artifact": "hosted_ci_execution.json",
            "candidate_artifact": workbook_path.name,
            "accept_or_finalize_performed": False,
            "synthetic_records": {
                "root_count": len(roots_oracle),
                "child_count": len(children_oracle),
                "grandchild_count": len(grandchildren_oracle),
                "relationship_pairs": len(children_oracle) + len(grandchildren_oracle),
            },
        }
        _write_json(EVIDENCE_DIR / "provider_component_manifest.json", manifest)
        print(json.dumps({
            "status": result.get("status"),
            "operation_status": result.get("operation_status"),
            "candidate_version_state": version.state,
            "provider": provider_result,
            "oracle": manifest["oracle"],
            "candidate_sha256": workbook_sha,
            "evidence": str(EVIDENCE_DIR),
        }, ensure_ascii=False, sort_keys=True, default=str))
    finally:
        env.cr.rollback()


run()
