"""通过现有 Odoo ORM 与 M3 Collector 重建版本 1113 的 Provider 输入。

应由项目 venv 中的 ``odoo-bin shell -c odoo.conf -d odoo18e_llm`` 执行。
脚本只读 Odoo 记录及版本附件，不写数据库；本地保存经 SHA 对照的 JSON、
空白载体、原始 Provider 候选、指令和脱敏请求回执，供独立 Shell TV 复核。
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from odoo.addons.office_engine_m3.services.dataset_collector import collect_export_dataset
from odoo.addons.office_engine_m3.services.data_handoff import build_provider_instruction
from odoo.addons.office_engine_m2.services.edit_orchestrator import _message_text


EVIDENCE_ROOT = Path(
    "office_engine/docs/implementation/evidence/CC-M4-05/HVR04_05/rca_version_1113"
).resolve()
VERSION_ID = 1113
EXPECTED_PROVIDER_INPUT_SHA256 = "8765c9813e9a3917b518b7cdbd933dde62ed0215e44e5088e42f7b0e5d40bde6"
EXPECTED_DATASET_SHA256 = "4f8d1a620af277e8efce1a47696c145e7abee8b37b48b937d329e22087b481e0"
EXPECTED_INSTRUCTION_SHA256 = "c531162a10ebbffee5ef523bb615b5944a7d545a3165765fe7e23125db9f87d3"
EXPECTED_CANDIDATE_SHA256 = "0a560851390e1fc697ea1987e94ba06fd40dc95a6d4237d5d6262972c37025c6"


def sha256(data: bytes) -> str:
    """计算字节的 SHA-256。"""
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    """读取真实版本、重建交接文件，并验证与原 Provider 回执一致。"""
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
    version = env["office.workbook.version"].browse(VERSION_ID).exists()
    if not version:
        raise RuntimeError(f"Configured development database has no version {VERSION_ID}.")

    source_query = {
        "model": "world.depot.inbound.order",
        "domain": [
            ["project", "=", 1],
            ["type", "=", "inbound"],
            ["state", "=", "confirm"],
            ["date", ">=", "2026-06-01"],
            ["date", "<=", "2026-09-30"],
        ],
        "fields": ["billno", "reference", "date", "pallets"],
        "order": "date asc, billno asc",
    }
    tables = [{
        "name": "入库订单",
        "source": "root",
        "columns": [
            {"label": "订单编号", "source_field": "billno"},
            {"label": "Ref", "source_field": "reference"},
            {"label": "订单日期", "source_field": "date"},
            {"label": "托盘数量", "source_field": "pallets"},
        ],
    }]
    collected = collect_export_dataset(env, source_query, [], tables, "record_projection")
    carrier = Path("office_engine/office_engine_m3/static/blank_carrier.xlsx").read_bytes()
    carrier_sha = sha256(carrier)
    if carrier_sha != EXPECTED_PROVIDER_INPUT_SHA256:
        raise RuntimeError("The checked-in blank carrier does not match the original Provider input SHA.")

    user_instruction = _message_text(version.intent_message_id)
    handoff = build_provider_instruction(user_instruction, collected, input_sha256=carrier_sha)
    dataset_sha = sha256(handoff.data_file.content)
    if dataset_sha != EXPECTED_DATASET_SHA256:
        raise RuntimeError("Reconstructed dataset does not byte-match the original Provider dataset SHA.")
    if handoff.instruction_sha256 != EXPECTED_INSTRUCTION_SHA256:
        raise RuntimeError("Reconstructed instruction does not match the original Provider instruction SHA.")

    (EVIDENCE_ROOT / "dataset.json").write_bytes(handoff.data_file.content)
    (EVIDENCE_ROOT / "blank_carrier_input.xlsx").write_bytes(carrier)
    (EVIDENCE_ROOT / "provider_instruction_1113.txt").write_text(handoff.instruction, encoding="utf-8")

    candidate_attachment = version.output_attachment_id
    if not candidate_attachment:
        raise RuntimeError("Version 1113 has no stored failed candidate attachment.")
    candidate_bytes = base64.b64decode(candidate_attachment.datas)
    candidate_sha = sha256(candidate_bytes)
    if candidate_sha != EXPECTED_CANDIDATE_SHA256 or candidate_sha != version.output_sha256:
        raise RuntimeError("Stored failed candidate does not match its original SHA.")
    (EVIDENCE_ROOT / "provider_candidate_1113.xlsx").write_bytes(candidate_bytes)

    # Version 1113 failed before an integrity receipt could be written, so these
    # per-call IDs and hashes come from the expanded, persisted Odoo Tool result.
    provider_metadata = {
        "evidence_scope": "Original Tool result plus read-only ORM version and attachments.",
        "version_id": version.id,
        "thread_id": version.thread_id.id,
        "session_id": version.session_id.id,
        "version_state": version.state,
        "error_code": version.error_code,
        "intent_message_id": version.intent_message_id.id,
        "intent_text": user_instruction,
        "provider_model": version.provider_model,
        "provider_response_id_on_version": version.provider_response_id,
        "provider_tool_call_id_on_version": version.provider_tool_call_id,
        "provider_file_id_on_version": version.provider_file_id,
        "provider_usage_json_on_version": version.provider_usage_json,
        "provider_request_id": "req_173fa7065c224adf880b1859b332a36f",
        "provider_response_id": "resp_0a59c94a09423de9016b065b85661087d0aa4924540e02db2a",
        "container_id": "cntr_6b065b89245881918d40ccfccb591e790c127a34531e50e9",
        "provider_output_file_id": "cfile_6b065bd1e7488191bbdb60df9afa81b8",
        "provider_input_file_id": "file-69mEtnPJfpcP3wYjpZ2k4d",
        "provider_download_request_id": "req_66adda2b8ff64ebfb52621413bba7e73",
        "provider_tool_call_ids": [
            "ci_0a59c94a09423de9016b065b8d034487d0b65497a503860a1f",
            "ci_0a59c94a09423de9016b065b8f276087d0802256a69be2a5af",
            "ci_0a59c94a09423de9016b065b9106f087d0b95e89972e20622a",
            "ci_0a59c94a09423de9016b065b93190887d09ae038273ec0091e",
            "ci_0a59c94a09423de9016b065b94dff887d099826457db935565",
            "ci_0a59c94a09423de9016b065b96e69887d0a347f69dfd353cbb",
            "ci_0a59c94a09423de9016b065b98f46487d0800be4b7a6fc5cd0",
            "ci_0a59c94a09423de9016b065b9b03f487d0bd1132418245615b",
            "ci_0a59c94a09423de9016b065b9cd96087d087744e2e0cf8f2a1",
            "ci_0a59c94a09423de9016b065b9f06c487d0a7e4bbf2946ea9e3",
            "ci_0a59c94a09423de9016b065ba0ecac87d0af7375bb5eaa468f",
            "ci_0a59c94a09423de9016b065ba2af8487d09d059378eb9ccbee",
            "ci_0a59c94a09423de9016b065ba5443c87d09b630b8edf34e351",
            "ci_0a59c94a09423de9016b065ba81e7487d09cf37331e48049f1",
            "ci_0a59c94a09423de9016b065bab4f2c87d087ac92ef5e1e00ab",
            "ci_0a59c94a09423de9016b065bafb76487d0891b180e6eecca4a",
            "ci_0a59c94a09423de9016b065bb5386887d09dcf10c3b6dae636",
            "ci_0a59c94a09423de9016b065bb8ca6887d0baa5c46b06b32987",
            "ci_0a59c94a09423de9016b065bbb441c87d09995aee66c9b53b3",
            "ci_0a59c94a09423de9016b065bc481ac87d0b528a1867228b168",
            "ci_0a59c94a09423de9016b065bc7504887d0b6f164647a29cc2a",
            "ci_0a59c94a09423de9016b065bced6e487d0af74698fc6ff7e9c",
        ],
        "provider_usage": {
            "input_tokens": 37030,
            "output_tokens": 3547,
            "total_tokens": 40577,
            "reasoning_tokens": 2732,
            "duration_ms": 82661,
        },
        "source_query": source_query,
        "collector_record_count": collected["root_count"],
        "collector_page_count": collected["root_page_count"],
        "collector_payload_bytes": collected["payload_bytes"],
        "collector_payload_sha256": collected["handoff_sha256"],
        "provider_input_sha256": carrier_sha,
        "provider_dataset_file_bytes": len(handoff.data_file.content),
        "provider_dataset_file_sha256": dataset_sha,
        "provider_instruction_bytes": handoff.instruction_bytes,
        "provider_instruction_sha256": handoff.instruction_sha256,
        "provider_candidate_bytes": len(candidate_bytes),
        "provider_candidate_sha256": candidate_sha,
        "hosted_ci_execution_code_status": (
            "NOT_PERSISTED: the adapter submits store=false and deletes the remote container and uploaded files "
            "in its finally block after downloading the candidate; no execution code was saved in the version record."
        ),
    }
    (EVIDENCE_ROOT / "provider_receipt_1113.json").write_text(
        json.dumps(provider_metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "version_id": version.id,
        "collector_records": collected["root_count"],
        "collector_pages": collected["root_page_count"],
        "collector_payload_sha256": collected["handoff_sha256"],
        "dataset_bytes": len(handoff.data_file.content),
        "dataset_sha256": dataset_sha,
        "instruction_sha256": handoff.instruction_sha256,
        "candidate_sha256": candidate_sha,
        "saved": [
            "dataset.json",
            "blank_carrier_input.xlsx",
            "provider_instruction_1113.txt",
            "provider_candidate_1113.xlsx",
            "provider_receipt_1113.json",
        ],
    }, ensure_ascii=False, indent=2))


main()
