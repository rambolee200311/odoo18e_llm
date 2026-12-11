"""Run one approved PVT task turn through the real BeeSmart Agent runtime.

The script uses the existing odoo18e_llm database and ORM only. It creates
temporary wd_agent threads/messages/attachments; it does not write business
records. PVT files are read from the existing Office Engine evidence set.
"""

import argparse
import base64
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parent
SOURCE = REPO / "office_engine" / "docs" / "verification" / "evidence" / "PVT_20261203"
EVIDENCE = ROOT / "prototype" / "evidence" / "PVT_20261204"
DB = "odoo18e_llm"
UID = 2
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pvt", required=True, choices=[f"PVT-{i:02d}" for i in range(1, 11)])
    parser.add_argument("--model", required=True, choices=["gpt-6-luna", "gpt-6-sol"])
    parser.add_argument("--prompt", help="Exact approved user turn; defaults to the source task input.")
    parser.add_argument("--attachment", action="append", default=[], help="Attachment override; may be repeated.")
    parser.add_argument("--thread-id", type=int, help="Continue a previous turn in the same PVT thread.")
    return parser.parse_args()


def case_data(pvt_id):
    return json.loads((SOURCE / f"pvt{int(pvt_id[-2:]):02d}.json").read_text(encoding="utf-8"))


def source_attachments(data, overrides):
    paths = overrides or [item["path"] for item in data.get("attachments", [])]
    result = []
    for value in paths:
        path = Path(value).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        result.append(path)
    return result


def load_prompt(data, override):
    if override:
        return override
    if data.get("prompt"):
        return data["prompt"]
    if data.get("turns"):
        return data["turns"][0]
    raise ValueError("PVT task has no prompt")


def main():
    args = parse_args()
    data = case_data(args.pvt)
    prompt = load_prompt(data, args.prompt)
    attachment_paths = source_attachments(data, args.attachment)

    sys.path.insert(0, str(REPO))
    import odoo
    from odoo.api import Environment
    from odoo.modules.registry import Registry
    from odoo.tools import config

    addons = "odoo/addons,addons,queue,odoo-llm,office_engine,BeeSmart Agent"
    config.parse_config(["-c", "odoo.conf", "-d", DB, "--no-http", f"--addons-path={addons}"])

    task_dir = EVIDENCE / args.pvt / args.model
    task_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    manifest = {
        "pvt_id": args.pvt,
        "title": data.get("title"),
        "database": DB,
        "uid": UID,
        "model": args.model,
        "reasoning_effort": "none",
        "thread_id": args.thread_id,
        "started_at_utc": started.isoformat(),
        "prompt": prompt,
        "source_attachments": [],
        "responses_requests": 0,
        "tool_calls": [],
        "code_interpreter_events": [],
        "usage": {"input_tokens": 0, "output_tokens": 0},
        "messages": [],
        "outputs": [],
        "elapsed_seconds": None,
        "error": None,
    }

    with Registry(DB).cursor() as cr:
        env = Environment(cr, UID, {})
        thread_model = env["wd.agent.thread"]
        if args.thread_id:
            thread = thread_model.search(
                [("id", "=", args.thread_id), ("user_id", "=", env.uid)], limit=1
            )
            if not thread:
                raise ValueError(f"Thread {args.thread_id} is not available to uid {env.uid}")
        else:
            thread = thread_model.create({"name": f"BeeSmart {args.pvt} {args.model}"})
            manifest["thread_id"] = thread.id

        message = env["wd.agent.message"].create({
            "thread_id": thread.id,
            "role": "user",
            "body": prompt,
            "context_snapshot": "{}",
        })
        for path in attachment_paths:
            content = path.read_bytes()
            attachment = env["ir.attachment"].create({
                "name": path.name,
                "type": "binary",
                "datas": base64.b64encode(content),
                "mimetype": MIME_XLSX if path.suffix.lower() == ".xlsx" else "application/octet-stream",
                "res_model": "wd.agent.message",
                "res_id": message.id,
                "public": False,
            })
            message.write({"attachment_ids": [(4, attachment.id)]})
            manifest["source_attachments"].append({
                "id": attachment.id,
                "name": attachment.name,
                "sha256": hashlib.sha256(content).hexdigest(),
                "bytes": len(content),
            })
        cr.commit()

        params = env["ir.config_parameter"].sudo()
        previous_model = params.get_param("wd_agent.model_id")
        params.set_param("wd_agent.model_id", args.model)
        runtime = env["wd.agent.runtime"]
        manifest["business_mappings"] = [
            {
                "file": item["file"],
                "characters": len(item["content"]),
                "sha256": hashlib.sha256(item["content"].encode("utf-8")).hexdigest(),
            }
            for item in runtime._business_mappings_for(message)
        ]
        runtime_type = type(runtime)
        original_stream = runtime_type._stream_response
        original_execute = runtime_type._execute_tool
        counters = {"responses_requests": 0}

        def traced_stream(self, *call_args, **kwargs):
            counters["responses_requests"] += 1
            return (yield from original_stream(self, *call_args, **kwargs))

        def traced_execute(self, name, arguments, *call_args, **kwargs):
            result = original_execute(self, name, arguments, *call_args, **kwargs)
            manifest["tool_calls"].append({
                "name": name,
                "model": result.get("model"),
                "record_count": result.get("record_count", result.get("returned")),
                "truncated": result.get("truncated"),
            })
            return result

        runtime_type._stream_response = traced_stream
        runtime_type._execute_tool = traced_execute
        started_perf = time.monotonic()
        final = None
        try:
            for kind, payload in runtime.run_turn(thread, message):
                if kind == "complete":
                    final = payload
                elif kind == "tool" and payload.get("name") == "code_interpreter":
                    manifest["code_interpreter_events"].append(payload.get("status"))
            if final is None:
                raise RuntimeError("Runtime produced no completed result")
            manifest["usage"] = final.get("usage") or manifest["usage"]
            assistant = env["wd.agent.message"].create({
                "thread_id": thread.id,
                "role": "assistant",
                "body": final.get("text") or ("文件已生成并附在此消息中。" if final.get("attachments") else "任务已完成。"),
                "provider_response_id": final.get("response_id"),
                "model_id": final.get("model"),
                "usage_json": json.dumps(final.get("usage") or {}, ensure_ascii=False),
            })
            for output in final.get("attachments") or []:
                content = output["content"]
                saved = env["ir.attachment"].create({
                    "name": output["name"],
                    "type": "binary",
                    "datas": base64.b64encode(content),
                    "mimetype": output.get("mimetype") or MIME_XLSX,
                    "res_model": "wd.agent.message",
                    "res_id": assistant.id,
                    "public": False,
                })
                assistant.write({"attachment_ids": [(4, saved.id)]})
                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", saved.name or "output.xlsx")
                output_path = task_dir / f"message-{message.id}-{safe_name}"
                output_path.write_bytes(content)
                manifest["outputs"].append({
                    "attachment_id": saved.id,
                    "name": saved.name,
                    "path": str(output_path),
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "bytes": len(content),
                })
            manifest["messages"].append({
                "user_message_id": message.id,
                "assistant_message_id": assistant.id,
                "assistant_text": assistant.body,
                "response_id": assistant.provider_response_id,
            })
            manifest["error"] = None
        except Exception as exc:
            manifest["error"] = type(exc).__name__
            assistant = env["wd.agent.message"].create({
                "thread_id": thread.id,
                "role": "assistant",
                "body": f"请求未完成（{type(exc).__name__}）。",
            })
            manifest["messages"].append({
                "user_message_id": message.id,
                "assistant_message_id": assistant.id,
                "assistant_text": assistant.body,
            })
        finally:
            runtime_type._stream_response = original_stream
            runtime_type._execute_tool = original_execute
            if previous_model:
                params.set_param("wd_agent.model_id", previous_model)
            else:
                params.search([("key", "=", "wd_agent.model_id")]).unlink()
            manifest["responses_requests"] = counters["responses_requests"]
            manifest["elapsed_seconds"] = round(time.monotonic() - started_perf, 2)
            thread.invalidate_recordset(["openai_conversation_id"])
            manifest["conversation_id"] = thread.openai_conversation_id
            cr.commit()

    manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    path = task_dir / f"turn-{message.id}.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)
    print(f"EVIDENCE={path}", flush=True)


if __name__ == "__main__":
    main()
