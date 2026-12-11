"""Run a two-turn synthetic Odoo/Responses/Code Interpreter prototype check.

Uses the existing odoo18e_llm database, creates only temporary wd_agent rows
through ORM, and removes those rows in a finally block. It never creates a DB.
"""
import base64
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

import odoo
from openai import OpenAI
from openpyxl import Workbook, load_workbook
from odoo.api import Environment
from odoo.modules.registry import Registry
from odoo.tools import config


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "prototype" / "evidence"
DB = "odoo18e_llm"
ADDONS = "odoo/addons,addons,queue,odoo-llm,office_engine,BeeSmart Agent"


def make_template():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Agent Threads"
    sheet["A1"] = "BeeSmart Synthetic ORM Task"
    sheet["A4"] = "ID"
    sheet["B4"] = "Thread Name"
    sheet["C4"] = "Active"
    sheet["E2"] = "Records"
    sheet["F2"] = "=COUNTA(B5:B50)"
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def verify_file(content, expected_names, label):
    workbook = load_workbook(BytesIO(content), data_only=False)
    sheet = workbook["Agent Threads"]
    names = {str(sheet.cell(row, 2).value) for row in range(5, 51) if sheet.cell(row, 2).value}
    checks = {
        "title_preserved": sheet["A1"].value == "BeeSmart Synthetic ORM Task",
        "headers_preserved": [sheet.cell(4, col).value for col in range(1, 4)] == ["ID", "Thread Name", "Active"],
        "formula_preserved": sheet["F2"].value == "=COUNTA(B5:B50)",
        "expected_rows_match": set(expected_names) == names,
    }
    path = EVIDENCE / f"odoo-runtime-{label}.xlsx"
    path.write_bytes(content)
    return checks, path


def main():
    config.parse_config([
        "-c", "odoo.conf", "-d", DB, "--no-http", f"--addons-path={ADDONS}",
    ])
    token = uuid.uuid4().hex[:10]
    prefix = f"BSASYN-{token}"
    user_id = None
    thread_ids = []
    output_attachment_ids = []
    conversation_id = None
    container_ids = set()
    trace = []
    receipt = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": DB,
        "data_classification": "synthetic_only",
        "model": "gpt-6-luna",
        "turns": [],
        "cleanup": {},
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    client = None
    try:
        with Registry(DB).cursor() as cr:
            env = Environment(cr, odoo.SUPERUSER_ID, {})
            params = env["ir.config_parameter"].sudo()
            api_key = params.get_param("wd_agent.openai_api_key")
            if not api_key:
                raise RuntimeError("wd_agent OpenAI key is not configured")
            client = OpenAI(api_key=api_key, timeout=180, max_retries=0)
            group_user = env.ref("base.group_user")
            candidates = env["res.users"].search([("active", "=", True), ("share", "=", False)])
            user = next((
                u for u in candidates
                if group_user in u.groups_id
                and u.id != odoo.SUPERUSER_ID
                and not u.has_group("base.group_system")
            ), None)
            if not user:
                raise RuntimeError("No non-superuser internal user is available for the ORM test")
            user_id = user.id
            receipt["user_id"] = user_id
    
            thread_model = env["wd.agent.thread"].with_user(user)
            first_rows = thread_model.create([
                {"name": f"{prefix}-A"},
                {"name": f"{prefix}-B"},
            ])
            chat = thread_model.create({"name": f"BeeSmart Runtime Test {token}"})
            thread_ids.extend(first_rows.ids + [chat.id])
            cr.commit()
    
            runtime_type = type(env["wd.agent.runtime"])
            original_execute = runtime_type._execute_tool
            original_download = runtime_type._download_output_files
    
            def traced_execute(self, name, arguments, *args, **kwargs):
                result = original_execute(self, name, arguments, *args, **kwargs)
                trace.append({
                    "name": name,
                    "record_count": result.get("record_count", result.get("returned")),
                    "model": result.get("model"),
                })
                return result
    
            def traced_download(self, provider_client, response):
                for item in getattr(response, "output", []) or []:
                    if getattr(item, "type", None) == "code_interpreter_call" and getattr(item, "container_id", None):
                        container_ids.add(item.container_id)
                    for part in getattr(item, "content", []) or []:
                        for annotation in getattr(part, "annotations", []) or []:
                            if getattr(annotation, "type", None) == "container_file_citation" and getattr(annotation, "container_id", None):
                                container_ids.add(annotation.container_id)
                return original_download(self, provider_client, response)
    
            runtime_type._execute_tool = traced_execute
            runtime_type._download_output_files = traced_download
    
            def send_turn(body, attachments=None, context=None):
                message = env["wd.agent.message"].with_user(user).create({
                    "thread_id": chat.id,
                    "role": "user",
                    "body": body,
                    "context_snapshot": json.dumps(context or {}, ensure_ascii=False),
                })
                for filename, mimetype, content in attachments or []:
                    attachment = env["ir.attachment"].with_user(user).create({
                        "name": filename,
                        "type": "binary",
                        "datas": base64.b64encode(content),
                        "mimetype": mimetype,
                        "res_model": "wd.agent.message",
                        "res_id": message.id,
                        "public": False,
                    })
                    message.with_user(user).write({"attachment_ids": [(4, attachment.id)]})
                cr.commit()
                final = None
                events = {"text_deltas": 0, "tool_events": 0}
                try:
                    for kind, data in env["wd.agent.runtime"].with_user(user).run_turn(chat.with_user(user), message.with_user(user)):
                        if kind == "complete":
                            final = data
                        elif kind == "text":
                            events["text_deltas"] += 1
                        elif kind == "tool":
                            events["tool_events"] += 1
                except Exception as exc:
                    provider_error = exc.__context__ or exc.__cause__
                    trace.append({
                        "runtime_error": type(exc).__name__,
                        "provider_error": type(provider_error).__name__ if provider_error else None,
                        "status": getattr(provider_error, "status_code", None),
                        "code": getattr(provider_error, "code", None),
                        "param": getattr(provider_error, "param", None),
                    })
                    raise
                if final is None:
                    raise RuntimeError("runtime did not return a completed turn")
                assistant = env["wd.agent.message"].with_user(user).create({
                    "thread_id": chat.id,
                    "role": "assistant",
                    "body": final["text"] or "Generated workbook attached.",
                    "provider_response_id": final.get("response_id"),
                    "model_id": final.get("model"),
                    "usage_json": json.dumps(final.get("usage") or {}, default=str),
                })
                written = []
                for file_data in final["attachments"]:
                    attachment = env["ir.attachment"].with_user(user).create({
                        "name": file_data["name"],
                        "type": "binary",
                        "datas": base64.b64encode(file_data["content"]),
                        "mimetype": file_data["mimetype"],
                        "res_model": "wd.agent.message",
                        "res_id": assistant.id,
                        "public": False,
                    })
                    assistant.with_user(user).write({"attachment_ids": [(4, attachment.id)]})
                    written.append({"name": attachment.name, "content": file_data["content"], "id": attachment.id})
                    output_attachment_ids.append(attachment.id)
                cr.commit()
                if not written:
                    raise RuntimeError("runtime completed without a downloadable file")
                return final, written[0], events
    
            try:
                first_context = {
                    "active_model": "wd.agent.thread",
                    "active_id": first_rows[0].id,
                    "active_ids": first_rows.ids,
                }
                first_prompt = (
                    f"First call discover_models with the query 'Agent Thread' to find the model for Agent threads; "
                    f"then describe that model. Search for every "
                    f"thread whose name contains '{prefix}', with fields id, name, active, and export the complete "
                    "result set as the JSON dataset file. Use Hosted Code Interpreter to fill the attached "
                    "template.xlsx in place from that dataset. Keep A1, row 4 headers, and the formula in F2; "
                    "write all matching records starting at row 5 and return the edited .xlsx workbook."
                )
                first_final, first_file, first_events = send_turn(
                    first_prompt,
                    [("template.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", make_template())],
                    first_context,
                )
                conversation_id = chat.openai_conversation_id
                if not any(call["name"] == "discover_models" for call in trace):
                    raise RuntimeError("the model did not use discover_models for the discovery task")
                first_checks, first_path = verify_file(first_file["content"], [row.name for row in first_rows], "turn-1")
                receipt["turns"].append({
                    "actual_model": first_final.get("model"),
                    "response_id": first_final.get("response_id"),
                    "usage": first_final.get("usage"),
                    "attachment": first_file["name"],
                    "attachment_sha256": hashlib.sha256(first_file["content"]).hexdigest(),
                    "evidence_path": str(first_path.relative_to(ROOT)),
                    "events": first_events,
                    "checks": first_checks,
                })
                if not all(first_checks.values()):
                    raise RuntimeError("first workbook checks failed")
    
                followup = thread_model.create({"name": f"{prefix}-FOLLOWUP"})
                thread_ids.append(followup.id)
                cr.commit()
                followup_name = followup.name
                second_prompt = (
                    f"Use Odoo ORM tools to discover and export the Agent thread whose exact name is '{followup_name}'. "
                    "Use the latest attached workbook from this conversation, append that record after the existing "
                    "rows, preserve all prior rows, A1, row 4 headers, and F2 formula, then return the edited .xlsx file."
                )
                second_final, second_file, second_events = send_turn(second_prompt)
                final_checks, final_path = verify_file(
                    second_file["content"], [row.name for row in first_rows] + [followup_name], "turn-2"
                )
                receipt["turns"].append({
                    "actual_model": second_final.get("model"),
                    "response_id": second_final.get("response_id"),
                    "usage": second_final.get("usage"),
                    "attachment": second_file["name"],
                    "attachment_sha256": hashlib.sha256(second_file["content"]).hexdigest(),
                    "evidence_path": str(final_path.relative_to(ROOT)),
                    "events": second_events,
                    "checks": final_checks,
                })
                if not all(final_checks.values()):
                    raise RuntimeError("second workbook checks failed")
                receipt["tool_calls"] = trace
                receipt["overall"] = "passed"
            finally:
                conversation_id = chat.openai_conversation_id or conversation_id
                runtime_type._execute_tool = original_execute
                runtime_type._download_output_files = original_download
    
    except Exception as exc:
        receipt["overall"] = "failed"
        receipt["error"] = {"category": type(exc).__name__}
        raise
    finally:
        if conversation_id:
            try:
                client.conversations.delete(conversation_id)
                receipt["cleanup"]["conversation"] = "deleted"
            except Exception as exc:
                receipt["cleanup"]["conversation"] = f"delete failed ({type(exc).__name__})"
        if client:
            for container_id in container_ids:
                try:
                    client.containers.delete(container_id)
                    receipt["cleanup"].setdefault("containers", []).append({"status": "deleted"})
                except Exception as exc:
                    receipt["cleanup"].setdefault("containers", []).append({"status": f"delete failed ({type(exc).__name__})"})
        try:
            with Registry(DB).cursor() as cleanup_cr:
                cleanup_env = Environment(cleanup_cr, odoo.SUPERUSER_ID, {})
                if user_id and thread_ids:
                    cleanup_user = cleanup_env["res.users"].browse(user_id).exists()
                    messages = cleanup_env["wd.agent.message"].with_user(cleanup_user).search([("thread_id", "in", thread_ids)])
                    attachments = cleanup_env["ir.attachment"].with_user(cleanup_user).search([
                        ("res_model", "=", "wd.agent.message"), ("res_id", "in", messages.ids),
                    ])
                    attachment_count = len(attachments)
                    attachments.unlink()
                    cleanup_env["wd.agent.thread"].with_user(cleanup_user).browse(thread_ids).exists().unlink()
                    cleanup_cr.commit()
                    receipt["cleanup"]["synthetic_orm_rows"] = "deleted via ORM"
                    receipt["cleanup"]["attachments"] = attachment_count
        except Exception as exc:
            receipt["cleanup"]["synthetic_orm_rows"] = f"cleanup failed ({type(exc).__name__})"
        receipt["tool_calls"] = trace
        receipt["written_attachment_ids"] = output_attachment_ids
        (EVIDENCE / "odoo-runtime-verification.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8"
        )
    return receipt


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
