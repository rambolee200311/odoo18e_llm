import ast
import json
import os
import uuid
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from odoo import fields
from odoo.tests.common import TransactionCase

from odoo.addons.wd_agent.models import local_script_executor
from odoo.addons.wd_agent.models.view_generator_utils import SafeToolExecutionError


class TestWdAgentLocalScriptExecutor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.executor = cls.env["wd.agent.local.script.executor"]
        cls.headers = cls.env["wd.agent.result.set"]
        cls.rows = cls.env["wd.agent.result.row"]
        cls.runtime = cls.env["wd.agent.runtime"]

    def _make_source_result(self, rows=None, run_key=None):
        run_key = run_key or uuid.uuid4().hex
        header = self.headers._create_internal(
            run_key=run_key,
            schema_json={
                "columns": [
                    {"key": "name", "label": "Name", "type": "char", "slot": "char_01",
                     "visible": True, "sortable": True, "searchable": True},
                    {"key": "amount", "label": "Amount", "type": "float", "slot": "float_02",
                     "visible": True, "sortable": True, "searchable": True},
                    {"key": "day", "label": "Day", "type": "date", "slot": "date_03",
                     "visible": True, "sortable": True, "searchable": True},
                ],
                "order_by": [],
            },
        )
        self.headers._create_rows_internal(
            header.result_ref,
            rows if rows is not None else [
                {"char_01": "Null amount", "float_02": None, "date_03": "2026-09-01"},
                {"char_01": "Zero amount", "float_02": 0.0, "date_03": "2026-09-02"},
                {"char_01": "Positive amount", "float_02": 12.5, "date_03": "2026-09-03"},
            ],
            run_key=run_key,
        )
        return header, run_key

    def test_script_reads_local_rows_computes_result_and_generates_native_view(self):
        source, run_key = self._make_source_result()
        script = """
rows = list(dataset_rows(result_refs[0], page_size=2))
assert len(rows) == 3
assert rows[0]["amount"] is None
assert rows[1]["amount"] == 0.0
assert dataset_schema(result_refs[0])[0]["key"] == "name"
start_result(
    [
        {"key": "product", "label": "Product", "type": "char"},
        {"key": "amount", "label": "Amount", "type": "float"},
        {"key": "amount_double", "label": "Amount x 2", "type": "float"},
        {"key": "total", "label": "Local Total", "type": "float"},
        {"key": "day", "label": "Day", "type": "date"},
    ],
    order_by=[{"column": "amount", "direction": "desc"}],
)
total = sum(row["amount"] or 0 for row in rows)
write_rows({
    "product": row["name"],
    "amount": row["amount"],
    "amount_double": None if row["amount"] is None else row["amount"] * 2,
    "total": total,
    "day": row["day"],
} for row in rows)
finish_result()
"""

        try:
            result = self.executor.execute([source.result_ref], script, run_key=run_key)
        except SafeToolExecutionError as exc:
            self.fail(f"{exc.error_type}: {exc.details}")
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["dataset_rows_read"], 3)
        self.assertEqual(result["dataset_pages_read"], 2)
        self.assertNotIn("rows", result)
        self.assertNotIn("ids", result)
        self.assertNotIn("records", result)

        output = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
        output_rows = self.rows.search([("result_set_id", "=", output.id)], order="sequence asc")
        self.assertEqual(output.row_count, 3)
        self.assertEqual(output_rows.mapped("char_01"), ["Null amount", "Zero amount", "Positive amount"])
        self.assertIs(output_rows[0].float_02, False)
        self.assertEqual(output_rows[1].float_02, 0.0)
        self.assertEqual(output_rows[2].float_02, 12.5)
        self.assertIs(output_rows[0].float_03, False)
        self.assertEqual(output_rows.mapped("float_03")[1:], [0.0, 25.0])
        self.assertEqual(output_rows.mapped("float_04"), [12.5, 12.5, 12.5])
        self.assertEqual(output_rows.mapped("date_05"), [
            fields.Date.to_date("2026-09-01"),
            fields.Date.to_date("2026-09-02"),
            fields.Date.to_date("2026-09-03"),
        ])

        view = self.runtime._create_view_from_tool({
            "name": "Prototype-01 Local Script Output",
            "view_type": "list",
            "result_ref": result["result_ref"],
            "fields": ["product", "amount", "amount_double", "total", "day"],
            "order_by": [{"column": "amount", "direction": "desc"}],
        }, {}, run_key=run_key)
        self.assertTrue(view["url"].startswith("/odoo/action-"))
        self.assertEqual(view["model"], "wd.agent.result.row")
        self.assertEqual(view["row_count"], 3)
        action = self.env["ir.actions.act_window"].sudo().browse(view["action_id"])
        list_view = self.env["ir.ui.view"].sudo().browse(view["view_id"])
        self.assertEqual(action.res_model, "wd.agent.result.row")
        self.assertEqual(ast.literal_eval(action.domain), [("result_set_id", "=", output.id)])
        self.assertIn('string="Amount x 2"', list_view.arch_db)
        self.assertIn('string="Local Total"', list_view.arch_db)
        self.assertIn('default_order="float_02 desc, sequence asc, id asc"', list_view.arch_db)

    def test_script_over_64k_is_passed_to_the_existing_worker_without_a_new_length_cap(self):
        source, run_key = self._make_source_result(rows=[])
        script = "#" + ("x" * (64 * 1024 + 1)) + "\npass\n"
        received = []

        def fake_worker(executor, worker_script, result_refs, state, worker_run_key):
            received.append(worker_script)
            frame = BytesIO()
            executor._write_frame(frame, {
                "type": "start", "script": worker_script, "result_refs": result_refs,
            })
            self.assertGreater(len(frame.getvalue()), 64 * 1024)
            columns = [{
                "key": "status", "label": "Status", "type": "char", "slot": "char_01",
                "visible": True, "sortable": True, "searchable": True,
            }]
            header = executor.env["wd.agent.result.set"]._create_internal(
                run_key=worker_run_key,
                schema_json={"columns": columns, "order_by": []},
            )
            executor.env["wd.agent.result.set"]._create_rows_internal(
                header.result_ref, [{"char_01": "accepted"}], run_key=worker_run_key,
            )
            state.update({
                "output_header": header,
                "columns": columns,
                "row_count": 1,
                "finished": True,
            })

        with patch.object(type(self.executor), "_run_worker", new=fake_worker):
            result = self.executor.execute([source.result_ref], script, run_key=run_key)

        self.assertGreater(len(script.encode("utf-8")), 64 * 1024)
        self.assertEqual(received, [script])
        self.assertEqual(result["row_count"], 1)
        self.assertEqual(result["schema"][0]["key"], "status")

    def test_result_reference_scope_and_script_errors_do_not_leave_partial_output(self):
        source, run_key = self._make_source_result()
        before = self.headers.search_count([("run_key", "=", run_key)])
        with self.assertRaises(SafeToolExecutionError) as unavailable:
            self.executor.execute([source.result_ref], "dataset_schema('not-supplied')", run_key=run_key)
        self.assertEqual(unavailable.exception.error_type, "script_execution_failed")
        self.assertEqual(self.headers.search_count([("run_key", "=", run_key)]), before)

        script = """
start_result([{"key": "value", "label": "Value", "type": "integer"}])
write_rows([{"value": 7}])
raise RuntimeError("deliberate rollback check")
"""
        with self.assertRaises(SafeToolExecutionError) as failed:
            self.executor.execute([source.result_ref], script, run_key=run_key)
        self.assertEqual(failed.exception.error_type, "script_execution_failed")
        self.assertEqual(self.headers.search_count([("run_key", "=", run_key)]), before)

    def test_worker_cannot_read_application_config_write_files_or_use_network(self):
        source, run_key = self._make_source_result(rows=[])
        blocked_file = Path("/private/tmp/beesmart-agent-sandbox-probe-%s" % uuid.uuid4().hex)
        blocked_file.unlink(missing_ok=True)
        config_path = str(Path(__file__).resolve().parents[3] / "odoo.conf")
        script = """
import errno
import os
import socket

def denied(call):
    try:
        call()
        return False
    except OSError:
        return True

file_read_denied = denied(lambda: open(%(config_path)s, "r").read())
file_write_denied = denied(lambda: open(%(blocked_path)s, "w").write("probe"))
def try_network():
    client = socket.socket()
    client.settimeout(0.5)
    try:
        client.connect(("127.0.0.1", 1))
    finally:
        client.close()
network_denied = denied(try_network)
secret_env_present = any(key in os.environ for key in ("PGPASSWORD", "DB_PASSWORD", "OPENAI_API_KEY", "ODOO_RC"))
start_result([
    {"key": "file_read_denied", "label": "Config read denied", "type": "boolean"},
    {"key": "file_write_denied", "label": "File write denied", "type": "boolean"},
    {"key": "network_denied", "label": "Network denied", "type": "boolean"},
    {"key": "secret_env_present", "label": "Secret env present", "type": "boolean"},
])
write_rows([{
    "file_read_denied": file_read_denied,
    "file_write_denied": file_write_denied,
    "network_denied": network_denied,
    "secret_env_present": secret_env_present,
}])
finish_result()
""" % {
            "config_path": json.dumps(config_path),
            "blocked_path": json.dumps(str(blocked_file)),
        }
        try:
            result = self.executor.execute([source.result_ref], script, run_key=run_key)
            output = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
            row = self.rows.search([("result_set_id", "=", output.id)], limit=1)
            self.assertTrue(row.boolean_01, "The worker must not read Odoo's configuration file.")
            self.assertTrue(row.boolean_02, "The worker must not write outside its IPC channel.")
            self.assertTrue(row.boolean_03, "The worker must not open network connections.")
            self.assertFalse(row.boolean_04, "The worker must not inherit database or API credentials.")
            self.assertFalse(blocked_file.exists())
        finally:
            blocked_file.unlink(missing_ok=True)

    def test_worker_resource_limits_and_wall_timeout(self):
        source, run_key = self._make_source_result(rows=[])
        script = """
import resource
start_result([
    {"key": "cpu_soft", "label": "CPU soft limit", "type": "integer"},
    {"key": "open_files_soft", "label": "Open files soft limit", "type": "integer"},
    {"key": "file_size_soft", "label": "File size soft limit", "type": "integer"},
    {"key": "core_soft", "label": "Core size soft limit", "type": "integer"},
])
write_rows([{
    "cpu_soft": resource.getrlimit(resource.RLIMIT_CPU)[0],
    "open_files_soft": resource.getrlimit(resource.RLIMIT_NOFILE)[0],
    "file_size_soft": resource.getrlimit(resource.RLIMIT_FSIZE)[0],
    "core_soft": resource.getrlimit(resource.RLIMIT_CORE)[0],
}])
finish_result()
"""
        result = self.executor.execute([source.result_ref], script, run_key=run_key)
        output = self.headers._get_header_internal(result["result_ref"], run_key=run_key)
        row = self.rows.search([("result_set_id", "=", output.id)], limit=1)
        self.assertGreater(row.integer_01, 0)
        self.assertLessEqual(row.integer_01, 30)
        self.assertGreater(row.integer_02, 0)
        self.assertLessEqual(row.integer_02, 32)
        self.assertEqual(row.integer_03, 0)
        self.assertEqual(row.integer_04, 0)

        headers_before = self.headers.search_count([("run_key", "=", run_key)])
        with patch.object(local_script_executor, "_SCRIPT_WALL_SECONDS", 1):
            with self.assertRaises(SafeToolExecutionError) as timed_out:
                self.executor.execute(
                    [source.result_ref],
                    "import time\ntime.sleep(5)",
                    run_key=run_key,
                )
        self.assertEqual(timed_out.exception.error_type, "script_timeout")
        self.assertEqual(self.headers.search_count([("run_key", "=", run_key)]), headers_before)

    def test_tool_schema_exposes_script_function_without_removing_existing_tools(self):
        definitions = {tool.get("name"): tool for tool in self.runtime._tool_definitions(include_ci=False)}
        self.assertIn("execute_local_script", definitions)
        self.assertIn("search_records", definitions)
        self.assertIn("create_dataset_view", definitions)
        self.assertIn("create_model_view", definitions)
        self.assertIn("create_recordset_view", definitions)
        self.assertNotIn("create_view", definitions)
        self.assertEqual(set(definitions["execute_local_script"]["parameters"]["required"]), {"result_refs", "script"})
        self.assertNotIn("python", definitions["transform_result"]["parameters"]["properties"])

    def test_linux_worker_command_uses_rootless_one_shot_isolation_and_optional_limits(self):
        config = {
            "podman_binary": "/usr/bin/podman",
            "image": "localhost/wd-agent-worker:test",
            "timeout_seconds": 75,
            "memory_limit": "512m",
            "pids_limit": "64",
            "cpus_limit": "1.5",
        }
        command = self.executor._build_linux_worker_command(config, "wd-agent-worker-test")

        self.assertEqual(command[0:3], ["/usr/bin/podman", "run", "--rm"])
        self.assertIn("--pull=never", command)
        self.assertIn("--network=none", command)
        self.assertIn("--read-only", command)
        self.assertIn("--cap-drop=all", command)
        self.assertIn("--security-opt=no-new-privileges", command)
        self.assertEqual(command[command.index("--timeout") + 1], "75")
        self.assertEqual(command[command.index("--memory") + 1], "512m")
        self.assertEqual(command[command.index("--pids-limit") + 1], "64")
        self.assertEqual(command[command.index("--cpus") + 1], "1.5")
        self.assertEqual(command[-1], config["image"])
        self.assertNotIn("--privileged", command)
        self.assertNotIn("--volume", command)
        self.assertNotIn("--mount", command)
        self.assertNotIn("--read-only-tmpfs=false", command)

    def test_linux_podman_environment_does_not_inherit_secrets_or_remote_connection(self):
        with patch.dict(os.environ, {
            "HOME": "/srv/odoo",
            "XDG_RUNTIME_DIR": "/run/user/1001",
            "PGPASSWORD": "should-not-pass",
            "OPENAI_API_KEY": "should-not-pass",
            "CONTAINER_HOST": "unix:///tmp/podman.sock",
        }, clear=True):
            child_env = self.executor._podman_environment("/usr/bin/podman")

        self.assertEqual(set(child_env), {"PATH", "LANG", "HOME", "XDG_RUNTIME_DIR"})
        self.assertEqual(child_env["HOME"], "/srv/odoo")
        self.assertEqual(child_env["XDG_RUNTIME_DIR"], "/run/user/1001")
        self.assertNotIn("PGPASSWORD", child_env)
        self.assertNotIn("OPENAI_API_KEY", child_env)
        self.assertNotIn("CONTAINER_HOST", child_env)

    def test_linux_missing_preloaded_worker_image_is_reported_explicitly(self):
        config = {"podman_binary": "/usr/bin/podman", "image": "localhost/wd-agent-worker:missing"}
        with patch.object(local_script_executor.subprocess, "run", return_value=SimpleNamespace(returncode=1)) as run:
            with self.assertRaises(SafeToolExecutionError) as missing_image:
                self.executor._require_local_worker_image(config)

        self.assertEqual(missing_image.exception.error_type, "script_worker_image_unavailable")
        self.assertEqual(run.call_args.args[0], ["/usr/bin/podman", "image", "exists", config["image"]])

    def test_linux_worker_config_requires_non_root_preloaded_image_and_finite_timeout(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("wd_agent.worker_podman_binary", "/bin/sh")
        params.set_param("wd_agent.worker_image", "localhost/wd-agent-worker:test")
        params.set_param("wd_agent.worker_container_timeout_seconds", "75")
        params.set_param("wd_agent.worker_memory_limit", "512m")
        params.set_param("wd_agent.worker_pids_limit", "64")
        params.set_param("wd_agent.worker_cpus_limit", "1.5")

        with patch.object(local_script_executor.os, "geteuid", return_value=1001):
            config = self.executor._linux_worker_config()
        self.assertEqual(config["podman_binary"], "/bin/sh")
        self.assertEqual(config["image"], "localhost/wd-agent-worker:test")
        self.assertEqual(config["timeout_seconds"], 75)
        self.assertEqual(config["memory_limit"], "512m")
        self.assertEqual(config["pids_limit"], "64")
        self.assertEqual(config["cpus_limit"], "1.5")

        params.set_param("wd_agent.worker_container_timeout_seconds", "0")
        with patch.object(local_script_executor.os, "geteuid", return_value=1001):
            with self.assertRaises(SafeToolExecutionError) as invalid_timeout:
                self.executor._linux_worker_config()
        self.assertEqual(invalid_timeout.exception.error_type, "script_sandbox_unavailable")

        with patch.object(local_script_executor.os, "geteuid", return_value=0):
            with self.assertRaises(SafeToolExecutionError) as root_user:
                self.executor._linux_worker_config()
        self.assertEqual(root_user.exception.error_type, "script_sandbox_unavailable")

    def test_linux_worker_cleanup_failure_preserves_only_confirmed_success(self):
        config = {"podman_binary": "/usr/bin/podman"}
        clean_container = {"exists": True, "running": False, "exit_code": 0}
        executor_class = type(self.executor)
        with patch.object(executor_class, "_inspect_linux_worker", return_value=clean_container), \
             patch.object(executor_class, "_remove_linux_worker", return_value=False), \
             patch.object(local_script_executor, "log_runtime_event") as log_event:
            status = self.executor._finish_linux_worker(config, "wd-agent-worker-x", 125, "run-x")

        self.assertEqual(status, "remove_failed_result_preserved")
        self.assertEqual(log_event.call_args.args[1]["event"], "local_script_container_cleanup_failed")
        self.assertTrue(log_event.call_args.args[1]["result_preserved"])

        with patch.object(executor_class, "_inspect_linux_worker", return_value={
            "exists": False, "running": False, "exit_code": None,
        }):
            with self.assertRaises(SafeToolExecutionError) as unknown_exit:
                self.executor._finish_linux_worker(config, "wd-agent-worker-x", 125, "run-x")
        self.assertEqual(unknown_exit.exception.error_type, "script_worker_failed")

        with patch.object(executor_class, "_inspect_linux_worker", return_value={
            "exists": True, "running": False, "exit_code": 1,
        }):
            with self.assertRaises(SafeToolExecutionError) as failed_worker:
                self.executor._finish_linux_worker(config, "wd-agent-worker-x", 1, "run-x")
        self.assertEqual(failed_worker.exception.error_type, "script_worker_failed")

        with patch.object(executor_class, "_inspect_linux_worker", return_value=clean_container), \
             patch.object(executor_class, "_remove_linux_worker", return_value=False), \
             patch.object(local_script_executor, "log_runtime_event") as log_event:
            self.executor._best_effort_cleanup_linux_worker(config, "wd-agent-worker-x", "run-x")
        self.assertEqual(log_event.call_args.args[1]["event"], "local_script_container_cleanup_failed")
        self.assertFalse(log_event.call_args.args[1]["result_preserved"])
