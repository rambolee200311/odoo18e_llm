"""通过 Odoo shell 调用当前目录下的 CC-M4-04 Provider 验收脚本。"""

import json
import runpy


result = runpy.run_path(
    "office_engine/docs/implementation/evidence/CC-M4-04/run_agent_receipt_states.py"
)["run"](env)
print(json.dumps({
    "run_id": result["run_id"],
    "database": result["database"],
    "provider": result["provider"],
    "model": result["model"],
    "provider_request_count": result["provider_request_count"],
    "provider_response_count": result["provider_response_count"],
    "provider_error_count": result["provider_error_count"],
    "scenarios": [
        {
            "state": scenario["state"],
            "thread_id": scenario["thread_id"],
            "provider_requests": scenario["provider_requests_for_thread"],
            "provider_responses": scenario["provider_responses_for_thread"],
            "response": scenario["assistant_message"]["body"] if scenario["assistant_message"] else None,
            "execution_error": scenario["execution_error"],
        }
        for scenario in result["scenarios"]
    ],
}, ensure_ascii=False, indent=2))
