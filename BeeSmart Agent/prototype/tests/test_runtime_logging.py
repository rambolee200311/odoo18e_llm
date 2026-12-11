import importlib.util
import io
import json
import logging
from pathlib import Path
from types import SimpleNamespace
import unittest


_MODULE_PATH = Path(__file__).parents[2] / "wd_agent" / "models" / "runtime_logging.py"
_SPEC = importlib.util.spec_from_file_location("runtime_logging", _MODULE_PATH)
_RUNTIME_LOGGING = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_RUNTIME_LOGGING)


class TestRuntimeLogging(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.handler = logging.StreamHandler(self.stream)
        self.logger = logging.getLogger(f"test.runtime.logging.{id(self)}")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.logger.addHandler(self.handler)

    def tearDown(self):
        self.logger.removeHandler(self.handler)
        self.handler.close()

    def test_event_is_written_as_json_and_redacts_sensitive_values(self):
        _RUNTIME_LOGGING.log_runtime_event(self.logger, {
            "event": "responses_completed",
            "request_seq": 3,
            "model": "gpt-6-luna",
            "input": {"content": "Contact user@example.com; key sk-proj-12345678901234567890"},
            "tool_result": {"email": "person@example.com", "name": "Example product"},
            "usage": {"input_tokens": 100, "output_tokens": 12, "cached_input_tokens": 30},
        })
        line = self.stream.getvalue().strip()
        self.assertTrue(line.startswith("WD_AGENT_RUNTIME "))
        event = json.loads(line.removeprefix("WD_AGENT_RUNTIME "))
        self.assertEqual(event["request_seq"], 3)
        self.assertEqual(event["model"], "gpt-6-luna")
        self.assertEqual(event["usage"], {"input_tokens": 100, "output_tokens": 12, "cached_input_tokens": 30})
        self.assertIn("[REDACTED]", event["input"]["content"])
        self.assertEqual(event["tool_result"]["email"], "[REDACTED]")
        self.assertEqual(event["tool_result"]["name"], "Example product")
        self.assertTrue(event["logged_at"].endswith("+00:00"))

    def test_event_redacts_credentials_inside_exception_text(self):
        _RUNTIME_LOGGING.log_runtime_event(self.logger, {
            "event": "responses_request_failed",
            "exception": "request rejected: api_key=arbitrary-secret-value, status=401",
        })
        event = json.loads(self.stream.getvalue().strip().removeprefix("WD_AGENT_RUNTIME "))
        self.assertNotIn("arbitrary-secret-value", event["exception"])
        self.assertIn("[REDACTED]", event["exception"])

    def test_event_survives_an_unrelated_transaction_failure(self):
        try:
            _RUNTIME_LOGGING.log_runtime_event(self.logger, {
                "event": "function_call_completed",
                "tool_name": "search_records",
                "arguments": {"model": "res.partner", "domain": []},
                "result": {"count": 2},
            })
            raise RuntimeError("simulate a later business transaction rollback")
        except RuntimeError:
            pass
        self.assertIn("function_call_completed", self.stream.getvalue())

    def test_response_usage_includes_cached_tokens(self):
        response = SimpleNamespace(usage=SimpleNamespace(
            input_tokens=321,
            output_tokens=45,
            input_tokens_details=SimpleNamespace(cached_tokens=123),
        ))
        self.assertEqual(_RUNTIME_LOGGING.response_usage(response), {
            "input_tokens": 321,
            "output_tokens": 45,
            "cached_input_tokens": 123,
        })

    def test_response_output_keeps_function_call_arguments(self):
        response = SimpleNamespace(output=[SimpleNamespace(
            type="function_call",
            name="search_records",
            arguments='{"model":"res.partner","domain":[]}',
            model_dump=lambda **kwargs: {
                "type": "function_call",
                "name": "search_records",
                "arguments": '{"model":"res.partner","domain":[]}',
            },
        )])
        self.assertEqual(_RUNTIME_LOGGING.response_output(response), [{
            "type": "function_call",
            "name": "search_records",
            "arguments": '{"model":"res.partner","domain":[]}',
        }])


if __name__ == "__main__":
    unittest.main()
