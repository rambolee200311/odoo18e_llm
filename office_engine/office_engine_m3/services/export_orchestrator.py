"""One-call export orchestration over the current user's ORM and M2 Route B."""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from odoo import _
from odoo.exceptions import AccessError, ValidationError

from odoo.addons.office_engine_m2.services.candidate_validator import (
    validate_fileless_created_workbook,
    validate_workbook_candidate,
)
from odoo.addons.office_engine_m2.services.edit_orchestrator import (
    XLSX_MIME,
    _initial_session,
    _latest_user_message,
    _message_text,
    _provider_dependencies,
    _resolve_current,
    _resolve_initial_source,
)
from odoo.addons.office_engine_m2.services.mapping_service import create_fileless_session
from odoo.addons.office_engine_m2.services.workbook_version_service import (
    MAX_VERSION_BYTES,
    _read_attachment,
    _require_session,
    _require_version,
    _write_version,
    fail_export_edit_attempt,
    fail_fileless_creation_request,
    register_initial_candidate,
    register_export_edit_attempt,
    register_fileless_creation_request,
    store_export_edit_attempt_output,
    store_fileless_creation_output,
)

from .data_handoff import build_provider_instruction, canonical_json, sha256_hex
from .dataset_collector import collect_export_dataset
from .export_verification import verify_export_workbook
from .m4_tv_test_hooks import corrupt_output_identity, raise_handoff_interruption


_logger = logging.getLogger(__name__)
_CARRIER_PATH = Path(__file__).resolve().parents[1] / "static" / "blank_carrier.xlsx"


def _blank_carrier_bytes():
    """处理 `_blank_carrier_bytes` 所标识的输入、状态或结果。返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    try:
        content = _CARRIER_PATH.read_bytes()
    except OSError as exc:
        raise ValidationError(_("The static XLSX carrier is unavailable.")) from exc
    if not content or len(content) > 64_000:
        raise ValidationError(_("The static XLSX carrier is invalid."))
    return content


def _safe_provider_metadata(result):
    cleanup = getattr(result, "cleanup_state", "unknown")
    cleanup_state = {
        "not_required": "not_applicable",
        "completed": "complete",
        "cleanup_pending": "pending",
        "unknown": "pending",
    }.get(cleanup, "pending")
    return {
        "provider_response_id": getattr(result, "provider_response_id", False),
        "provider_tool_call_id": (getattr(result, "tool_call_ids", ()) or (False,))[0],
        "provider_file_id": (getattr(result, "provider_file_ids", ()) or (False,))[0],
        "provider_usage_json": getattr(result, "usage", {}) or {},
        "provider_cleanup_state": cleanup_state,
    }


def _write_integrity_receipt(
    version, source_kind, provider_input_sha256, collected, instruction_sha, instruction_bytes,
    data_file_sha256, data_file_bytes, verification
):
    """把源集、handoff、文件和任务核验范围写入现有 Candidate 回执。

    返回：写入后的回执字典。该回执记录内部验证语义，不推进 Candidate 生命周期。
    """
    if (
        data_file_sha256 != collected["handoff_sha256"]
        or data_file_bytes != collected["payload_bytes"]
    ):
        raise ValidationError(_("The mounted dataset file does not match the Collector payload bytes."))
    plan_sha = sha256_hex(canonical_json(collected["plan"]).encode("utf-8"))
    relation_sha = sha256_hex(canonical_json(collected["relation_digests"]).encode("utf-8"))
    is_projection = collected["plan"]["verification_profile"] == "record_projection"
    expected_rows = collected["root_count"] + collected["relation_pair_count"] if is_projection else None
    root_receipts = []
    for root in collected["dataset"]["roots"]:
        root_key = root["key"]
        root_summary = next(item for item in collected["root_receipts"] if item["key"] == root_key)
        edge_receipts = []
        for edge in root["relations"]:

            digest = collected["relation_digests"].get(
                f"{root_key}:{edge['key']}",
                collected["relation_digests"].get(edge["key"]),
            )
            edge_receipts.append({
                "key": edge["key"],
                "parent_key": edge["parent_key"],
                "relation_field": edge["relation_field"],
                "relation_type": edge["relation_type"],
                "relation_model": edge["relation_model"],
                "record_count": edge["record_count"],
                "pair_count": edge["pair_count"],
                **digest,
            })
        root_receipts.append({
            "root_key": root_key,
            "model": root["root"]["model"],
            "query_plan_sha256": root_summary["query_plan_sha256"],
            "page_count": root_summary["page_count"],
            "record_count": root["root"]["record_count"],
            "identity_sha256": root_summary["identity_sha256"],
            "relations": edge_receipts,
        })
    receipt = {
        "schema_version": "office.data-handoff-receipt.v5",
        "source": {
            "kind": source_kind,
            "query_sha256": plan_sha,
            "root_count_total": collected["root_count"],
            "root_count": collected["root_count"],
            "collected_count": collected["root_count"],
            "identity_sha256": collected["root_identity_sha256"],
            "roots_count": len(root_receipts),
            "roots": root_receipts,
            "relation_pair_count": collected["relation_pair_count"],
            "relation_sha256": relation_sha,
            "relation_record_count": collected["relation_record_count"],
            "security_scope_sha256": collected["security_scope_sha256"],
        },
        "handoff": {
            "profile": "hosted_ci_multi_root_dataset_json_v1",
            "envelope_schema": collected["dataset"]["schema_version"],
            "payload_bytes": collected["payload_bytes"],
            "payload_sha256": collected["handoff_sha256"],
            "record_count": collected["root_count"] + collected["relation_record_count"],
            "relation_pair_count": collected["relation_pair_count"],
            "submitted": True,
            "provider_dataset_filename": "dataset.json",
            "provider_dataset_file_sha256": data_file_sha256,
            "provider_dataset_file_bytes": data_file_bytes,
            "payload_file_bytes_identical": True,
            "provider_input_sha256": provider_input_sha256,
            "provider_instruction_sha256": instruction_sha,
            "provider_instruction_bytes": instruction_bytes,
        },
        "workbook": {
            "profile": collected["plan"]["verification_profile"],
            "integrity_validation": "verified",
            "task_computation": "provider_generated",
            "semantic_verification": (
                "projection_verified"
                if is_projection
                else "task_result_checked"
                if verification.get("result") in {"VERIFIED", "MISMATCH"}
                else "not_independently_recomputed"
            ),
            "task_verification_result": verification.get("result", "INSUFFICIENT_EVIDENCE"),
            "verified_scope": verification.get("verified_scope", []),
            "unverified_scope": verification.get("unverified_scope", []),
            "expected_records": expected_rows,
            "matched_records": verification.get("projected_rows") if is_projection else None,
            "projection": verification,
        },
        "collection_window": {
            "started_at": collected["collection_started_at"],
            "completed_at": collected["collection_completed_at"],
            "page_count": collected["total_page_count"],
            "source_view": collected["source_view"],
            "read_consistency": collected["read_consistency"],
        },
        "freshness": {"checked_at_collection": True, "requeried_before_accept": False},
        "candidate_version_id": version.id,
        "output_sha256": version.output_sha256,
    }
    encoded = canonical_json(receipt)
    if len(encoded.encode("utf-8")) > 16_384:
        raise ValidationError(_("The export integrity receipt exceeds its bound."))
    _write_version(version, {"data_integrity_receipt_json": encoded})
    return receipt


def _result(status, operation_status, **values):
    return {
        "status": status,
        "operation_status": operation_status,
        "operation_executed": False,
        "artifact_state": "not_presented",
        "delivery_state": "not_finalized",
        "action": "export_records",
        **values,
    }


def _candidate_result(version, session, collected, verification, *, provider_result=None, receipt=None):
    """返回仍待用户审阅的 Candidate 及任务验证范围。

    参数：``version``、``session``、``collected`` 和 ``verification`` 分别是现有
    版本、会话、完整收集结果及三态核验回执；Provider 参数用于审计显示。
    返回：遵循现有 Office Tool 响应结构的 Candidate 结果，不执行 Accept/Finalize。
    """
    attachment = version.output_attachment_id
    attachment.check("read")
    unverified = []
    verification_result = verification.get("result", "INSUFFICIENT_EVIDENCE")
    if verification_result == "MISMATCH":
        unverified.append("结果验证发现与已收集源数据或明确计划不一致的内容；未确认前不得称为正确结果。")
    elif verification_result == "INSUFFICIENT_EVIDENCE":
        unverified.append("部分业务结果缺少独立验证证据；文件本身不因此被判定为错误。")
    elif version.validation_result == "PARTIALLY_VERIFIED":
        unverified.append("源记录身份及计划字段已逐行核对；M2 的 XLSX 结构验证等级仍为 PARTIALLY_VERIFIED。")
    message = (
        "The Candidate contains a measurable result mismatch. Current was not changed. Explain the mismatch before "
        "offering the existing user review decision."
        if verification_result == "MISMATCH"
        else "Some requested result aspects lack independent evidence. The file is not thereby proven wrong; explain "
        "the unverified scope before offering the existing user review decision."
        if verification_result == "INSUFFICIENT_EVIDENCE"
        else "The export Candidate passed the checks listed in its receipt. Current was not changed. Review and explicitly accept or reject it."
    )
    return _result(
        "confirmation_required",
        "candidate_review_required",
        candidate_version_id=version.id,
        candidate_state=version.state,
        validation_result=version.validation_result,
        candidate_filename=attachment.name,
        candidate_download_url=f"/web/content/{attachment.id}?download=true",
        candidate_output_sha256=version.output_sha256,
        session_id=session.id,
        current_version_id=session.current_version_id.id or False,
        last_valid_version_id=session.last_valid_version_id.id or False,
        document_revision=session.document_revision,
        workbook_source=(receipt.get("source", {}).get("kind") if receipt else None),
        provider_input_sha256=(receipt.get("handoff", {}).get("provider_input_sha256") if receipt else None),
        source_record_count=collected["root_count"],
        source_relation_record_count=collected["relation_record_count"],
        source_relation_pair_count=collected["relation_pair_count"],
        handoff_sha256=collected["handoff_sha256"],
        handoff_bytes=collected["payload_bytes"],
        projection_verification=verification,
        verification_result=verification_result,
        requires_user_acceptance=True,
        provider=provider_result.to_dict() if provider_result else None,
        unverified_aspects=unverified,
        message=message,
    )


def _fail_candidate(version, error_code):
    """处理 `_fail_candidate` 所标识的输入、状态或结果。参数：`version`：参与该处理的输入值，具体格式沿用现有调用约定。；`error_code`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：无显式返回值；通过现有副作用或状态更新完成处理。"""
    if version.state in {"verified", "partially_verified"}:
        _write_version(version, {"state": "failed", "error_code": error_code})


def _run_candidate_checks(env, session, version, collected):
    """执行 M2 文件校验，并将 M3 业务结果核验作为不阻断的诊断。

    参数：``env``、``session``、``version`` 和 ``collected`` 分别是当前 ORM 环境、
    Office 会话、候选版本及已收集数据。返回 M3 诊断结果与已核验 SHA 的文件字节；
    M2 文件有效性、附件访问和 SHA/大小绑定失败仍按原契约抛出异常。
    """
    version.invalidate_recordset()
    if version.state == "candidate_received":
        if session.origin_kind == "fileless" and version.version_kind == "initial":
            validate_fileless_created_workbook(env, session.id, version.id)
        else:
            validate_workbook_candidate(env, session.id, version.id)
        version.invalidate_recordset()
        session.invalidate_recordset()
    if version.state not in {"verified", "partially_verified"}:
        return None, None
    content, actual_sha = _read_attachment(env, version.output_attachment_id, expected_sha=version.output_sha256)
    if actual_sha != version.output_sha256 or len(content) != version.file_size:
        raise ValidationError(_("The Candidate file changed before output verification."))
    try:
        verification = verify_export_workbook(content, version.filename, collected)
    except ValidationError as exc:
        # M2 已确认文件本身有效；此处 ValidationError 表示可选的业务投影诊断不匹配。
        # 将事实保留在 Candidate 回执中，但不把它升级成技术文件失败。
        _logger.info(
            "M3 business-result diagnostic found a mismatch (version_id=%s): %s",
            version.id,
            exc,
        )
        verification = {
            "result": "MISMATCH",
            "identity_verified": None,
            "reason": str(exc),
            "mismatches": [{"reason": str(exc)}],
            "unverified_scope": ["business_result"],
        }
    except Exception as exc:
        # 本地业务投影核验只提供诊断；不能把 Agent 生成的布局或语义差异升级成
        # 技术文件失败。M2 已在此之前验证 XLSX 可读性与 Candidate 文件结构。
        _logger.info(
            "M3 business-result diagnostic is unavailable (version_id=%s): %s",
            version.id,
            exc,
        )
        verification = {
            "result": "INSUFFICIENT_EVIDENCE",
            "identity_verified": None,
            "reason": "The optional local business-result diagnostic could not evaluate this workbook.",
            "unverified_scope": ["business_result"],
        }
    return verification, content


def execute_export_records(
    env,
    thread,
    tool_message,
    *,
    workbook_source,
    source_query,
    collections,
    tables,
    verification_profile,
    sources=None,
    adapter=None,
    provider_client=None,
    model=None,
    limits=None,
    page_size=None,
    effective_task=None,
):
    """完整收集数据、调用 Hosted Code Interpreter，并留下待用户审阅的 Candidate。

    参数：``env``、``thread`` 和 ``tool_message`` 确定当前 Odoo 用户与会话；
    其余参数是 Agent 已选择的工作簿来源、查询、关系、列和验证类型；
    ``effective_task`` 是可选的自包含任务文本，旧调用回退到已验证的当前用户消息。
    返回：Office Tool 结果；此函数不会自动 Accept 或 Finalize。触发消息身份仍由原流程绑定。
    """
    if workbook_source not in {"new", "current", "upload"}:
        raise ValidationError(_("workbook_source must be new, current, or upload."))
    dependencies = None
    if adapter is None or provider_client is None or not model or limits is None:
        dependencies = _provider_dependencies(env, thread)
        if not dependencies:
            return _result(
                "blocked", "provider_dispatch_disabled",
                error_code="external_file_processing_not_authorized",
                message="External file processing is disabled by trusted server configuration; no Provider request was sent.",
            )
        adapter, provider_client, model, limits = dependencies

    user_message = _latest_user_message(env, thread)
    user_instruction = (
        effective_task.strip()
        if isinstance(effective_task, str) and effective_task.strip()
        else _message_text(user_message)
    )
    current_context = None
    upload_context = None
    if workbook_source == "current":
        current_context = _resolve_current(env, thread)
        if current_context["user_message"] != user_message:
            raise AccessError(_("The export intent is not the current user message."))
    elif workbook_source == "upload":
        # 复用 M2 对当前 Thread 上传件、当前用户和原始字节的既有解析，
        # 让 Collector 导出直接以该 XLSX 为 Route B 输入，而不伪造 Current。
        upload_context = _resolve_initial_source(env, thread)
        if upload_context["user_message"] != user_message:
            raise AccessError(_("The export intent is not the current user message."))

    collected = collect_export_dataset(
        env,
        source_query,
        collections,
        tables,
        verification_profile,
        sources=sources,
        page_size=page_size,
        test_thread_id=thread.id,
    )
    raise_handoff_interruption(env, thread.id)
    if workbook_source == "new":
        input_bytes = _blank_carrier_bytes()
        source_sha = sha256_hex(input_bytes)
        session_context = create_fileless_session(
            env, thread_id=thread.id, intent_message_id=user_message.id
        )
        session = _require_session(env, session_context["session_id"], write=True)
        current = False
        parent_version_id = False
    elif workbook_source == "current":
        input_bytes = current_context["input_bytes"]
        source_sha = current_context["input_sha256"]
        session = current_context["session"]
        current = current_context["current"]
        parent_version_id = current.id
    else:
        input_bytes = upload_context["input_bytes"]
        source_sha = upload_context["input_sha256"]
        session = _initial_session(env, upload_context)
        current = False
        parent_version_id = False

    plan_digest = sha256_hex(canonical_json(collected["plan"]).encode("utf-8"))
    facts = {
        "thread_id": thread.id,
        "owner_id": env.uid,
        "session_id": session.id,
        "intent_message_id": user_message.id,
        "workbook_source": workbook_source,
        "plan_sha256": plan_digest,
        "handoff_sha256": collected["handoff_sha256"],
        "effective_task_sha256": sha256_hex(user_instruction.encode("utf-8")),
        "input_sha256": source_sha,
        "provider_model": model,
    }
    facts_bytes = canonical_json(facts).encode("utf-8")
    request_digest = sha256_hex(facts_bytes)
    idempotency_key = "m3-export:" + request_digest[:48]
    provider_handoff = build_provider_instruction(
        user_instruction, collected, input_sha256=source_sha
    )
    instruction = provider_handoff.instruction
    instruction_sha = provider_handoff.instruction_sha256
    instruction_bytes = provider_handoff.instruction_bytes

    if workbook_source == "new":
        version, created = register_fileless_creation_request(
            env,
            session.id,
            intent_message_id=user_message.id,
            idempotency_key=idempotency_key,
            request_digest=request_digest,
            model=model,
        )
    elif workbook_source == "current":
        version, created = register_export_edit_attempt(
            env,
            session.id,
            parent_version_id=parent_version_id,
            expected_document_revision=session.document_revision,
            intent_message_id=user_message.id,
            idempotency_key=idempotency_key,
            request_digest=request_digest,
            provider_model=model,
        )
    else:
        # M2 原始上传 edit 的首次生成由 register_initial_candidate 在 Provider
        # 返回真实工作簿后登记；不先造一个 Current 或 fileless request。
        version = False
        created = True
        existing = env["office.workbook.version"].search(
            [("session_id", "=", session.id), ("idempotency_key", "=", idempotency_key)],
            limit=1,
        )
        if existing:
            receipt = {}
            try:
                receipt = json.loads(existing.data_integrity_receipt_json or "{}")
            except (TypeError, ValueError):
                receipt = {}
            if (
                existing.version_kind == "initial"
                and not existing.parent_version_id
                and existing.input_attachment_id == session.source_attachment_id
                and existing.input_sha256 == source_sha
                and existing.request_digest == request_digest
                and existing.intent_message_id == user_message
                and existing.state in {"verified", "partially_verified"}
                and existing.validation_result in {"VERIFIED", "PARTIALLY_VERIFIED"}
                and receipt.get("schema_version") == "office.data-handoff-receipt.v5"
            ):
                verification = receipt.get("workbook", {}).get("projection") or {
                    "result": receipt.get("workbook", {}).get(
                        "task_verification_result", "INSUFFICIENT_EVIDENCE"
                    ),
                    "verified_scope": receipt.get("workbook", {}).get("verified_scope", []),
                    "unverified_scope": receipt.get("workbook", {}).get("unverified_scope", []),
                }
                return _candidate_result(
                    existing, session, collected, verification, receipt=receipt
                )
            return _result(
                "failed", "idempotent_existing_candidate",
                candidate_version_id=existing.id,
                candidate_state=existing.state,
                current_version_id=session.current_version_id.id or False,
                message="An existing Candidate for this upload export is not reviewable; no new Provider request was sent.",
            )

    provider_result = None
    if created:
        try:
            provider_result = adapter.execute(
                provider_client=provider_client,
                model=model,
                input_xlsx=input_bytes,
                instruction=instruction,
                input_files=((
                    provider_handoff.data_file.filename,
                    provider_handoff.data_file.content,
                    provider_handoff.data_file.content_type,
                ),),
                limits=limits,
                operation="edit",
                input_sha256=source_sha,
                correlation_id=request_digest[:64],
            )
        except Exception:
            _logger.exception("M3 export Provider outcome is unknown (thread_id=%s, request=%s)", thread.id, request_digest[:12])
            return _result(
                "indeterminate", "provider_outcome_unknown",
                version_id=version.id if version else False,
                request_digest=request_digest,
                provider_input_sha256=source_sha,
                error_code="provider_outcome_unknown",
                current_version_id=session.current_version_id.id or False,
                message="The Provider outcome is unknown. This request is recorded and will not be automatically repeated.",
            )
        provider_status = getattr(provider_result, "operation_status", None)
        output_bytes = getattr(provider_result, "candidate_bytes", None)
        if provider_status != "candidate_received" or not isinstance(output_bytes, bytes) or not output_bytes:
            if provider_status != "indeterminate":
                error_code = getattr(getattr(provider_result, "error", None), "category", "provider_export_failed")
                safe_error = error_code if isinstance(error_code, str) and error_code.isidentifier() else "provider_export_failed"
                if workbook_source == "new":
                    fail_fileless_creation_request(env, version.id, safe_error)
                elif workbook_source == "current":
                    fail_export_edit_attempt(env, version.id, safe_error)
            return _result(
                "indeterminate" if provider_status == "indeterminate" else "failed",
                "provider_export_unavailable",
                version_id=version.id if version else False,
                request_digest=request_digest,
                source_record_count=collected["root_count"],
                source_relation_record_count=collected["relation_record_count"],
                source_relation_pair_count=collected["relation_pair_count"],
                handoff_sha256=collected["handoff_sha256"],
                handoff_bytes=collected["payload_bytes"],
                provider_instruction_sha256=instruction_sha,
                provider_input_sha256=source_sha,
                error_code=getattr(getattr(provider_result, "error", None), "category", "provider_result_unavailable"),
                provider=provider_result.to_dict(),
                current_version_id=session.current_version_id.id or False,
                message="The Provider did not return a usable XLSX Candidate; Current was not advanced.",
            )
        output_bytes = corrupt_output_identity(env, thread.id, output_bytes, collected["plan"])
        filename = getattr(provider_result, "provider_filename", None)
        if not isinstance(filename, str) or not filename.lower().endswith(".xlsx"):
            filename = "export.xlsx"
        provider_fields = _safe_provider_metadata(provider_result)
        if workbook_source == "new":
            store_fileless_creation_output(
                env,
                version.id,
                content=output_bytes,
                filename=filename,
                mimetype=XLSX_MIME,
                **provider_fields,
            )
        elif workbook_source == "current":
            store_export_edit_attempt_output(
                env,
                version.id,
                content=output_bytes,
                filename=filename,
                mimetype=XLSX_MIME,
                **provider_fields,
            )
        else:
            # 原始上传首次导出的 Candidate 直接绑定上传附件和真实输出字节。
            version = register_initial_candidate(
                env,
                session.id,
                candidate_bytes=output_bytes,
                filename=filename,
                mimetype=XLSX_MIME,
                idempotency_key=idempotency_key,
                request_digest=request_digest,
                intent_message_id=user_message.id,
                **provider_fields,
            )

    if version:
        version = _require_version(env, session, version.id, write=True)
    else:
        raise ValidationError(_("The uploaded-template export did not register a Candidate."))
    session.invalidate_recordset()
    version.invalidate_recordset()
    if version.state == "verifying" and not version.output_attachment_id:
        return _result(
            "indeterminate", "provider_outcome_unknown",
            version_id=version.id,
            request_digest=request_digest,
            current_version_id=session.current_version_id.id or False,
            message="A Provider attempt is still recorded without a persisted output. It will not be silently repeated.",
        )
    if version.state == "failed":
        return _result(
            "failed", "export_attempt_failed", version_id=version.id,
            error_code=version.error_code or "export_candidate_failed",
            current_version_id=session.current_version_id.id or False,
            message="The export attempt failed; Current remains unchanged.",
        )
    try:
        verification, _output = _run_candidate_checks(env, session, version, collected)
    except AccessError:
        raise
    except ValidationError as exc:
        _logger.info("M3 export verification failed (version_id=%s): %s", version.id, exc)
        _fail_candidate(version, "export_integrity_failed")
        return _result(
            "failed", "export_integrity_failed", version_id=version.id,
            candidate_state="failed", current_version_id=session.current_version_id.id or False,
            error_code="export_integrity_failed",
            source_record_count=collected["root_count"],
            source_relation_record_count=collected["relation_record_count"],
            source_relation_pair_count=collected["relation_pair_count"],
            handoff_sha256=collected["handoff_sha256"],
            handoff_bytes=collected["payload_bytes"],
            provider_instruction_sha256=instruction_sha,
            provider_dataset_file_sha256=provider_handoff.data_file.sha256,
            provider_dataset_file_bytes=len(provider_handoff.data_file.content),
            provider_input_sha256=source_sha,
            provider=provider_result.to_dict() if provider_result else None,
            message=str(exc),
        )
    if not verification:
        return _result(
            "failed", "export_candidate_not_reviewable", version_id=version.id,
            candidate_state=version.state, current_version_id=session.current_version_id.id or False,
            error_code=version.error_code or "export_candidate_not_reviewable",
            message="The generated workbook did not reach a reviewable validation state.",
        )
    receipt = _write_integrity_receipt(
        version,
        workbook_source,
        source_sha,
        collected,
        instruction_sha,
        instruction_bytes,
        provider_handoff.data_file.sha256,
        len(provider_handoff.data_file.content),
        verification,
    )
    session.invalidate_recordset()
    version.invalidate_recordset()
    return _candidate_result(
        version, session, collected, verification, provider_result=provider_result, receipt=receipt
    )
