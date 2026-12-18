import configparser
import contextlib
import ast
import io
import json
import os
import pwd
import tempfile
import threading
import time
import unittest
import stat
from unittest.mock import patch
from pathlib import Path

import deployment_tool as tool
import nginx_site


class ProcessDetectionTests(unittest.TestCase):
    def test_ignores_privilege_wrapper_and_matches_odoo_python_process(self):
        config = "/tmp/bsa-deployment-validation/odoo.conf"
        wrapper = ["/usr/sbin/runuser", "-u", "www", "--", "env", "HOME=/home/www",
                   "/www/venv/bin/python", "/www/odoo/odoo-bin", "-c", config]
        odoo = ["/www/venv/bin/python", "/www/odoo/odoo-bin", "-c", config]
        self.assertFalse(tool._is_odoo_config_argv(wrapper, config))
        self.assertTrue(tool._is_odoo_config_argv(odoo, config))


class OdooConfigPatchTests(unittest.TestCase):
    def test_patch_preserves_existing_options_and_is_idempotent(self):
        original = """[options]
db_name = odoo180
data_dir = /data/datas/odoo18i
addons_path = /data/mymodules,/www/odoo/addons
workers = 8
limit_time_real = 120
proxy_mode = False
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "odoo.conf"
            path.write_text(original)
            before, updated = tool._patch_odoo_conf(path, Path(directory) / "agent-addons", 1800)
            self.assertEqual(before, original)
            self.assertIn("addons_path = " + str((Path(directory) / "agent-addons").resolve()) + ",/data/mymodules,/www/odoo/addons", updated)
            self.assertIn("workers = 8", updated)
            self.assertIn("db_name = odoo180", updated)
            self.assertIn("limit_time_real = 1800", updated)
            self.assertIn("proxy_mode = True", updated)
            path.write_text(updated)
            again_before, again = tool._patch_odoo_conf(path, Path(directory) / "agent-addons", 1800)
            self.assertEqual(again_before, updated)
            self.assertEqual(again, updated)

    def test_conf_patch_refuses_ambiguous_options(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "odoo.conf"
            path.write_text("[options]\naddons_path=/a\naddons_path=/b\n")
            with self.assertRaises(tool.DeploymentError):
                tool._patch_odoo_conf(path, Path(directory) / "agent", 1800)

    def test_target_python_preserves_venv_entrypoint_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "python3"
            venv_python = root / "venv" / "bin" / "python"
            venv_python.parent.mkdir(parents=True)
            real.write_text("#!/bin/sh\nexit 0\n")
            real.chmod(0o755)
            venv_python.symlink_to(real)
            config = configparser.ConfigParser()
            config.read_dict({
                "production": {
                    "python": str(venv_python), "odoo_bin": str(real), "odoo_conf": str(root / "odoo.conf"),
                    "data_dir": str(root / "data"), "current_addons_directory": str(root / "addons"),
                    "isolated_addons_directory": str(root / "agent-addons"), "backup_root": str(root / "backup"),
                },
                "nginx": {"site_configuration": str(root / "nginx.conf")},
            })
            selected = tool._target_paths(config, root / "deployment.conf")["odoo_python"]
            self.assertEqual(selected, venv_python.absolute())
            self.assertTrue(selected.is_symlink())


class NginxPatchTests(unittest.TestCase):
    SAMPLE = """server {
    listen 443 ssl;
    server_name panexwms.beesecure.eu;
    location / {
        proxy_pass http://127.0.0.1:8069;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
server {
    listen 8088;
    server_name other.example;
    location / { return 404; }
}
"""

    def test_sse_patch_is_scoped_and_idempotent(self):
        patched = nginx_site.patch_text(self.SAMPLE, "panexwms.beesecure.eu", "/wd_agent/send", 8069)
        self.assertIn("location = /wd_agent/send", patched)
        self.assertIn("proxy_buffering off;", patched)
        self.assertIn("proxy_cache off;", patched)
        self.assertIn("proxy_read_timeout 1800s;", patched)
        self.assertIn("location / {\n        proxy_pass http://127.0.0.1:8069;", patched)
        self.assertEqual(patched.count("server_name other.example;"), 1)
        self.assertEqual(nginx_site.patch_text(patched, "panexwms.beesecure.eu", "/wd_agent/send", 8069), patched)

    def test_sse_patch_fails_closed_when_upstream_is_ambiguous(self):
        sample = self.SAMPLE.replace("proxy_pass http://127.0.0.1:8069;", "proxy_pass http://upstream_pool;")
        with self.assertRaises(nginx_site.NginxEditError):
            nginx_site.patch_text(sample, "panexwms.beesecure.eu", "/wd_agent/send", 8069)


class SafetyTests(unittest.TestCase):
    def test_test_sandbox_refuses_mutation_paths_outside_tmp(self):
        cfg = configparser.ConfigParser()
        cfg.read_dict({"test": {"enabled": "true", "sandbox_root": "/tmp/bsa-safe-test"}})
        with self.assertRaisesRegex(tool.DeploymentError, "outside its sandbox"):
            tool._require_admin(cfg, Path("/etc/odoo/odoo.conf"))

    def test_checksum_verification_rejects_path_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            (root / "SHA256SUMS.txt").write_text("0" * 64 + "  ../outside\n")
            with self.assertRaises(tool.DeploymentError):
                tool._verify_checksums(root)

    def test_prepare_parser_accepts_full_build_and_repack_options(self):
        args = tool._build_parser().parse_args([
            "prepare", "--build", "--repack", "--base-package", "base.tar.gz",
            "--output", "new.tar.gz", "--include-deployment-tools",
        ])
        self.assertTrue(args.build)
        self.assertTrue(args.repack)
        self.assertEqual(args.base_package, "base.tar.gz")
        self.assertEqual(args.output, "new.tar.gz")
        self.assertTrue(args.include_deployment_tools)

    def test_install_parser_accepts_explicit_skip_backup_mode(self):
        args = tool._build_parser().parse_args(["install", "--apply", "--skip-backup"])
        self.assertTrue(args.apply)
        self.assertTrue(args.skip_backup)
        default_args = tool._build_parser().parse_args(["install", "--apply"])
        self.assertFalse(default_args.skip_backup)
        self.assertFalse(default_args.upgrade)

    def test_install_parser_accepts_explicit_upgrade_mode(self):
        args = tool._build_parser().parse_args(["install", "--upgrade", "--apply"])
        self.assertTrue(args.upgrade)
        self.assertTrue(args.apply)

    def test_install_parser_accepts_upgrade_with_skip_backup(self):
        args = tool._build_parser().parse_args(["install", "--upgrade", "--skip-backup", "--apply"])
        self.assertTrue(args.upgrade)
        self.assertTrue(args.skip_backup)
        self.assertTrue(args.apply)


class InstallProgressTests(unittest.TestCase):
    def test_log_is_private_and_redacts_password_and_api_key(self):
        cfg = configparser.ConfigParser()
        with tempfile.TemporaryDirectory() as directory:
            progress = tool.InstallProgress(Path(directory), cfg)
            progress._register_secrets({
                "ODOO_DB_PASSWORD": "db-pass-test-42",
                "OPENAI_API_KEY": "sk-proj-1234567890abcdefghijkl",
            })
            progress.open()
            capture = io.StringIO()
            stream = tool._TeeStream(capture, progress, "stdout")
            stream.write("db_pass")
            stream.write("word=db-pass-test-42\nOPENAI_API_KEY=sk-proj-")
            stream.write("1234567890abcdefghijkl\n")
            progress.finish("PASS")
            log = progress.log_path
            self.assertIsNotNone(log)
            contents = log.read_text(encoding="utf-8")
            self.assertNotIn("db-pass-test-42", contents)
            self.assertNotIn("sk-proj-1234567890abcdefghijkl", contents)
            self.assertIn("[REDACTED]", contents)
            self.assertEqual(stat.S_IMODE(log.stat().st_mode), 0o600)

    def test_long_silent_stage_emits_elapsed_heartbeat(self):
        cfg = configparser.ConfigParser()
        with tempfile.TemporaryDirectory() as directory:
            progress = tool.InstallProgress(Path(directory), cfg)
            progress.open()
            capture = io.StringIO()
            with patch.object(tool, "INSTALL_HEARTBEAT_SECONDS", 0.03):
                with contextlib.redirect_stdout(tool._TeeStream(capture, progress, "stdout")):
                    progress.start_stage("silent work")
                    time.sleep(0.09)
                    progress.finish_stage()
                    progress.finish("PASS")
            self.assertIn("STAGE 01 RUNNING name=silent work elapsed=", capture.getvalue())
            self.assertIn("INSTALL_TOTAL_DURATION=", capture.getvalue())
            self.assertIn("result=PASS duration=", capture.getvalue())

    def test_failed_stage_reports_phase_exit_code_and_log_path(self):
        cfg = configparser.ConfigParser()
        with tempfile.TemporaryDirectory() as directory:
            progress = tool.InstallProgress(Path(directory), cfg)
            progress.open()
            capture = io.StringIO()
            with contextlib.redirect_stdout(tool._TeeStream(capture, progress, "stdout")):
                progress.start_stage("failing dependency install")
                progress.fail_active_stage(tool.DeploymentError("Command failed (17): api_key=top-secret-value"))
                progress.record_failure(tool.DeploymentError("Command failed (17): api_key=top-secret-value"))
                progress.finish("FAIL")
            output = capture.getvalue()
            contents = progress.log_path.read_text(encoding="utf-8")
            self.assertIn("stage=01:failing dependency install", output)
            self.assertIn("exit_code=2 command_exit_code=17", output)
            self.assertIn(f"log={progress.log_path}", output)
            self.assertNotIn("top-secret-value", contents)
            self.assertIn("INSTALL_TOTAL_DURATION=", contents)

    def test_child_stdout_is_forwarded_before_child_exit(self):
        cfg = configparser.ConfigParser()
        with tempfile.TemporaryDirectory() as directory:
            progress = tool.InstallProgress(Path(directory), cfg)
            progress.open()
            event = threading.Event()
            completed = threading.Event()

            class SignalStream(io.StringIO):
                def write(self, text):
                    result = super().write(text)
                    if "LIVE-CHILD-OUTPUT" in text:
                        event.set()
                    return result

                def flush(self):
                    pass

            capture = SignalStream()
            tee = tool._TeeStream(capture, progress, "stdout")
            stderr_tee = tool._TeeStream(capture, progress, "stderr")
            previous = tool._ACTIVE_INSTALL_PROGRESS
            try:
                with contextlib.redirect_stdout(tee), contextlib.redirect_stderr(stderr_tee):
                    tool._ACTIVE_INSTALL_PROGRESS = progress
                    progress.start_stage("child command")
                    def run_child():
                        tool._run([
                            os.sys.executable, "-c",
                            "import sys,time;print('LIVE-CHILD-OUTPUT',flush=True);print('LIVE-CHILD-ERROR',file=sys.stderr,flush=True);time.sleep(.5);print('CHILD-DONE',flush=True)",
                        ], timeout=3)
                        completed.set()
                    runner = threading.Thread(target=run_child)
                    runner.start()
                    self.assertTrue(event.wait(2), "child output was not forwarded promptly")
                    self.assertFalse(completed.is_set(), "child exited before output was observed")
                    runner.join(timeout=3)
                    self.assertFalse(runner.is_alive())
                    progress.finish_stage()
                    progress.finish("PASS")
            finally:
                tool._ACTIVE_INSTALL_PROGRESS = previous
            self.assertIn("CHILD-DONE", capture.getvalue())
            self.assertIn("LIVE-CHILD-ERROR", capture.getvalue())


class InstallBackupModeTests(unittest.TestCase):
    def test_skip_backup_install_does_not_call_full_backup_or_database_space_checks(self):
        self._assert_apply(upgrade=False, skip_backup=True)

    def test_upgrade_skip_backup_updates_components_without_full_backup(self):
        self._assert_apply(upgrade=True, skip_backup=True)

    def test_default_upgrade_still_creates_full_backup(self):
        self._assert_apply(upgrade=True, skip_backup=False)

    def _assert_apply(self, upgrade, skip_backup):
        cfg, conf_path = tool._load_config(str(Path(__file__).parent / "deployment.conf"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "__init__.py").write_text("# test addon\n")
            package = root / "package"
            package.mkdir()
            odoo_conf = root / "odoo.conf"
            odoo_conf.write_text("[options]\n")
            paths = {
                "odoo_conf": odoo_conf,
                "isolated_addons": root / "addons",
                "backup_root": root / "backups",
                "nginx_conf": root / "nginx.conf",
                "data_dir": root / "data",
            }
            facts = {"paths": paths}
            target_state = {"state": "installed", "version": tool._value(cfg, "release", "version")}
            prior_state = {"state": "installed", "version": "18.0.1.0.50"}
            module_states = iter([prior_state, target_state, target_state] if upgrade else [None, target_state, target_state])
            plans = (
                {
                    "no_changes": False,
                    "module_action": "upgrade" if upgrade else "install",
                    "module_source_update_required": True,
                    "odoo_config_action": "skip",
                    "worker_image_action": "skip",
                    "worker_configuration": "skip",
                    "nginx_action": "skip; target site already compliant",
                    "components_to_update": ["module source", "Odoo module"],
                    "components_to_skip": [],
                },
                {"rows": [], "simulation_output": "", "blocking_changes": [], "missing": [], "ready": True},
                {"session_ready": True, "can_configure": True},
                {"requirements": [], "missing": [], "requirements_to_install": []},
            )
            args = type("Args", (), {"apply": True, "skip_backup": skip_backup, "upgrade": upgrade})()
            full_backup_path = root / "full-backup"
            full_backup_path.mkdir()
            (full_backup_path / "manifest.json").write_text(json.dumps({"user_session": {}}))
            output = io.StringIO()
            printed_plans = []
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(tool, "INSTALL_LOG_ROOT", root / "install-logs"))
                stack.enter_context(patch.object(tool, "_verify_package", return_value=(package, source)))
                stack.enter_context(patch.object(tool, "_validate_configuration", return_value=facts))
                stack.enter_context(patch.object(tool, "_database_exists", return_value=True))
                stack.enter_context(patch.object(tool, "_module_state", side_effect=lambda *a, **k: next(module_states, target_state)))
                stack.enter_context(patch.object(tool, "_build_install_plan", return_value=plans))
                stack.enter_context(patch.object(tool, "_print_pairs", side_effect=lambda title, pairs: printed_plans.append(dict(pairs))))
                confirm = stack.enter_context(patch.object(tool, "_confirm"))
                stack.enter_context(patch.object(tool, "_require_admin"))
                marker_writer = stack.enter_context(patch.object(tool, "_write_backup_skipped_marker", wraps=tool._write_backup_skipped_marker))
                backup_target = stack.enter_context(patch.object(tool, "_backup_target", return_value=full_backup_path))
                worker_backup = stack.enter_context(patch.object(tool, "_backup_worker_image_state"))
                database_size = stack.enter_context(patch.object(tool, "_database_size", return_value=0))
                filestore_size = stack.enter_context(patch.object(tool, "_filestore_size", return_value=0))
                free_bytes = stack.enter_context(patch.object(tool, "_free_bytes", return_value=10**12))
                stack.enter_context(patch.object(tool, "_install_system_dependencies"))
                stack.enter_context(patch.object(tool, "_configure_rootless_user_session", return_value={"session_ready": True}))
                stack.enter_context(patch.object(tool, "_install_python_dependencies"))
                stack.enter_context(patch.object(tool, "_install_worker_image", return_value={"result": "PASS"}))
                stack.enter_context(patch.object(tool, "_worker_image_inspect", return_value={"result": "PASS"}))
                stack.enter_context(patch.object(tool, "_change_owner"))
                stack.enter_context(patch.object(tool, "_patch_odoo_conf", return_value=("same", "same")))
                stack.enter_context(patch.object(tool, "_run_module_install"))
                stack.enter_context(patch.object(tool, "_set_worker_config"))
                stack.enter_context(patch.object(tool, "_worker_parameters", return_value={}))
                stack.enter_context(patch.object(tool, "_expected_worker_parameters", return_value={}))
                stack.enter_context(patch.object(tool, "_patch_nginx"))
                with contextlib.redirect_stdout(output):
                    result = tool.install(cfg, conf_path, args)

            self.assertEqual(result, 0)
            operation = "UPGRADE" if upgrade else "INSTALL"
            expected_confirmation = f"{operation} odoo180 WITHOUT BACKUP" if skip_backup else f"{operation} odoo180"
            self.assertEqual(confirm.call_args.args[0], expected_confirmation)
            self.assertEqual(len(printed_plans), 1)
            self.assertEqual(printed_plans[0]["components_to_update"], ["module source", "Odoo module"])
            if skip_backup:
                self.assertEqual(marker_writer.call_count, 1, str(marker_writer.call_args_list))
                backup_target.assert_not_called()
                worker_backup.assert_not_called()
                database_size.assert_not_called()
                filestore_size.assert_not_called()
                free_bytes.assert_not_called()
                marker_dirs = list(paths["backup_root"].glob("*-NO-BACKUP-*"))
                self.assertEqual(len(marker_dirs), 1, str(marker_dirs))
                marker = json.loads((marker_dirs[0] / "manifest.json").read_text())
                self.assertFalse(marker["full_backup"])
                self.assertTrue(marker["backup_skipped"])
                self.assertEqual(marker["install_result"], "installed")
                self.assertIn("SKIP FULL BACKUP", printed_plans[0]["backup_policy"])
                self.assertIn("use existing target confirmation", printed_plans[0]["backup_policy"])
                self.assertIn("full backup explicitly skipped", printed_plans[0]["database_pre_install_state"])
                self.assertIn("not captured", printed_plans[0]["backup_contents"])
                self.assertIn("UNSUPPORTED", printed_plans[0]["script_rollback"])
                self.assertIn("SCRIPT_ROLLBACK=UNSUPPORTED", output.getvalue())
            else:
                self.assertEqual(marker_writer.call_count, 0)
                backup_target.assert_called_once()
                database_size.assert_called_once()
                filestore_size.assert_called_once()
                free_bytes.assert_called_once()
                self.assertEqual(printed_plans[0]["backup_policy"], "CREATE FULL PRE-UPGRADE APPLICATION BACKUP")
                self.assertIn("available from this install backup", printed_plans[0]["script_rollback"])
                self.assertNotIn("SCRIPT_ROLLBACK=UNSUPPORTED", output.getvalue())

    def test_skipped_backup_marker_rejects_script_rollback(self):
        with self.assertRaisesRegex(tool.DeploymentError, "script rollback is unsupported"):
            tool._assert_script_rollback_supported({"backup_skipped": True, "full_backup": False})

    def test_base_archive_accepts_historical_package_final_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "package-final"
            source.mkdir()
            (source / "manifest.txt").write_text("verified\n")
            archive_path = root / "base.tar.gz"
            with tool.tarfile.open(archive_path, "w:gz") as archive:
                archive.add(source, arcname="package-final")
            extracted = tool._extract_base_package(archive_path, root / "out")
            self.assertEqual(extracted.name, "package-final")
            self.assertEqual((extracted / "manifest.txt").read_text(), "verified\n")

    def test_artifact_hash_paths_are_normalized_through_temp_directory_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            package_root = Path(directory) / "package"
            wheels = package_root / "wheelhouse"
            debs = package_root / "system-debs"
            wheels.mkdir(parents=True)
            debs.mkdir()
            (wheels / "agent.whl").write_bytes(b"wheel")
            (debs / "podman.deb").write_bytes(b"deb")
            (package_root / "worker.tar").write_bytes(b"image")
            cfg = configparser.ConfigParser()
            cfg.read_dict({"package": {
                "wheel_directory": str(wheels),
                "system_deb_directory": str(debs),
                "worker_image_archive": str(package_root / "worker.tar"),
            }})
            hashes = tool._package_artifact_hashes(package_root, cfg, package_root / "deployment.conf")
            self.assertEqual(set(hashes), {
                "wheelhouse/agent.whl", "system-debs/podman.deb", "worker.tar",
            })

    def test_release_copy_omits_macos_metadata_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "module.py").write_text("value = 1\n")
            (source / ".DS_Store").write_bytes(b"finder")
            (source / "._module.py").write_bytes(b"resource fork")
            destination = root / "target" / "module"
            tool._safe_copy_tree(source, destination)
            self.assertTrue((destination / "module.py").is_file())
            self.assertFalse((destination / ".DS_Store").exists())
            self.assertFalse((destination / "._module.py").exists())

    def test_service_environment_is_passed_to_subprocess(self):
        user = pwd.getpwuid(os.geteuid()).pw_name
        result = tool._run_as_user(
            user, {"BSA_TEST_ENV_SENTINEL": "passed"},
            [__import__("sys").executable, "-c", "import os;print(os.environ['BSA_TEST_ENV_SENTINEL'])"],
        )
        self.assertEqual(result.stdout.strip(), "passed")

    def test_root_privilege_switch_uses_absolute_runuser_path(self):
        account = type("Account", (), {"pw_uid": 1001})()
        completed = tool.subprocess.CompletedProcess(["/usr/sbin/runuser"], 0, "ok\n")
        with patch.object(tool.os, "geteuid", return_value=0), \
                patch.object(tool.pwd, "getpwnam", return_value=account), \
                patch.object(tool.shutil, "which", return_value="/usr/sbin/runuser"), \
                patch.object(tool, "_run", return_value=completed) as run:
            result = tool._run_as_user("www", {"PATH": "/usr/bin:/bin"}, ["true"])
        self.assertEqual(result.stdout, "ok\n")
        self.assertEqual(run.call_args.args[0][0], "/usr/sbin/runuser")
        self.assertEqual(run.call_args.kwargs["cwd"], Path("/"))


class SystemPackageInstallTests(unittest.TestCase):
    def test_preflight_compares_versions_and_uses_offline_apt_simulation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "system-debs").mkdir()
            (root / "system-debs" / "podman.deb").write_bytes(b"offline deb")
            (root / "SYSTEM-PACKAGES.tsv").write_text("podman\t4.9.3\tamd64\tpodman.deb\n")
            apt_args = []

            def fake_run(argv, *, check=True, **kwargs):
                apt_args.append(argv)
                return tool.subprocess.CompletedProcess(argv, 0, "Inst podman (4.9.3 local-deb)\n")

            with patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool, "_query_system_package", return_value=None), \
                    patch.object(tool.shutil, "which", return_value="/usr/bin/apt-get"), \
                    patch.object(tool, "_run", side_effect=fake_run):
                result = tool._system_package_preflight(root)

            self.assertEqual(result["rows"][0]["result"], "MISSING")
            self.assertEqual(result["simulation_status"], "PASS")
            self.assertTrue(result["ready"])
            self.assertEqual(len(apt_args), 1)
            self.assertIn("--print-uris", apt_args[0])
            self.assertNotIn("--no-download", apt_args[0])
            self.assertIn("-s", apt_args[0])
            self.assertIn(str(root / "system-debs" / "podman.deb"), apt_args[0])

    def test_preflight_blocks_external_archive_uris_without_download(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "system-debs").mkdir()
            (root / "system-debs" / "podman.deb").write_bytes(b"offline deb")
            (root / "SYSTEM-PACKAGES.tsv").write_text("podman\t4.9.3\tamd64\tpodman.deb\n")
            apt = tool.subprocess.CompletedProcess(
                ["apt-get"], 0,
                "Inst podman (4.9.3 local-deb)\n"
                "'https://archive.ubuntu.com/ubuntu/pool/main/x/extra.deb' extra.deb 123 SHA256:abc\n",
            )
            with patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool, "_query_system_package", return_value=None), \
                    patch.object(tool.shutil, "which", return_value="/usr/bin/apt-get"), \
                    patch.object(tool, "_run", return_value=apt) as run:
                result = tool._system_package_preflight(root)
            self.assertIn("--print-uris", run.call_args.args[0])
            self.assertEqual(result["simulation_status"], "BLOCKED_EXTERNAL_PACKAGE_URI")
            self.assertFalse(result["ready"])
            self.assertEqual(len(result["remote_uris"]), 1)

    def test_preflight_retains_an_installed_version_difference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "SYSTEM-PACKAGES.tsv").write_text("podman\t4.9.3\tamd64\tpodman.deb\n")
            installed = {"status": "install ok installed", "version": "4.9.2", "architecture": "amd64"}
            with patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool, "_query_system_package", return_value=installed), \
                    patch.object(tool, "_run") as run:
                result = tool._system_package_preflight(root)
            self.assertEqual(result["rows"][0]["result"], "INSTALLED_VERSION_RETAINED")
            self.assertEqual(result["simulation_status"], "NOT_REQUIRED")
            self.assertTrue(result["ready"])
            run.assert_not_called()

    def test_preflight_blocks_offline_apt_changes_to_installed_shared_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "system-debs").mkdir()
            (root / "system-debs" / "helper.deb").write_bytes(b"offline deb")
            (root / "SYSTEM-PACKAGES.tsv").write_text("helper\t1.0\tamd64\thelper.deb\n")
            installed_shared = {"status": "install ok installed", "version": "2.1", "architecture": "amd64"}
            def package_query(name):
                return installed_shared if name == "libc6" else None
            apt = tool.subprocess.CompletedProcess(
                ["apt-get"], 0, "Inst libc6 [2.1] (2.2 Ubuntu)\nInst helper (1.0 local-deb)\n",
            )
            with patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool, "_query_system_package", side_effect=package_query), \
                    patch.object(tool.shutil, "which", return_value="/usr/bin/apt-get"), \
                    patch.object(tool, "_run", return_value=apt):
                result = tool._system_package_preflight(root)
            self.assertEqual(result["simulation_status"], "BLOCKED_SHARED_PACKAGE_CHANGE")
            self.assertFalse(result["ready"])
            self.assertEqual(len(result["blocking_changes"]), 1)

    def test_detect_prints_an_explicit_ready_or_blocked_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            addons = root / "addons"
            (addons / "onlyoffice_odoo").mkdir(parents=True)
            (addons / "onlyoffice_odoo" / "__manifest__.py").write_text("{}\n")
            odoo_conf = root / "odoo.conf"
            odoo_conf.write_text(
                f"[options]\ndb_name=isolated\nhttp_port=18069\ngevent_port=18072\n"
                f"data_dir={root / 'data'}\naddons_path={addons}\n"
            )
            cfg = configparser.ConfigParser()
            cfg.read_dict({
                "release": {"module": "wd_agent", "version": "18.0.1.0.49"},
                "production": {
                    "name": "isolated", "database": "isolated", "odoo_conf": str(odoo_conf),
                    "python": "/opt/python", "http_port": "18069", "gevent_port": "18072",
                },
                "runtime": {"podman_binary": "podman"},
                "nginx": {"binary": "nginx", "site_configuration": str(root / "missing-nginx.conf")},
                "package": {"directory": str(root / "package")},
            })
            conf_path = root / "deployment.conf"
            conf_path.write_text("[unused]\n")
            package_state = {
                "matches": 2, "inventory_count": 2, "installed_version_differences": [],
                "missing": [], "rows": [], "simulation_status": "NOT_REQUIRED",
                "simulation_output": "", "remote_uris": [], "blocking_changes": [], "platform_compatible": True,
                "ready": True,
            }
            session_state = {
                "session_ready": True, "can_configure": True, "rootless_info": True,
                "podman_available": True, "user": "test", "uid": 1000,
            }
            for system_ready, expected in ((True, "DEPLOYMENT_PREFLIGHT=READY"),
                                           (False, "DEPLOYMENT_PREFLIGHT=BLOCKED")):
                package_state["ready"] = system_ready
                output = io.StringIO()
                with patch.object(tool, "_protected_snapshot", return_value={"enabled": False}), \
                        patch.object(tool, "_os_release", return_value={"PRETTY_NAME": "Ubuntu 24.04", "VERSION_ID": "24.04"}), \
                        patch.object(tool, "_machine", return_value="amd64"), \
                        patch.object(tool, "_python_version", return_value="3.12.3"), \
                        patch.object(tool, "_processes_for_config", return_value=[]), \
                        patch.object(tool, "_verify_package", return_value=(root / "package", root / "source")), \
                        patch.object(tool, "_system_package_preflight", return_value=package_state), \
                        patch.object(tool, "_rootless_session_snapshot", return_value=session_state), \
                        patch("sys.stdout", output):
                    status = tool.detect(cfg, conf_path)
                self.assertEqual(status, 0 if system_ready else 2)
                self.assertIn("SYSTEM_PACKAGE_COMPARISON=2/2", output.getvalue())
                self.assertIn("APT_OFFLINE_SIMULATION=NOT_REQUIRED", output.getvalue())
                self.assertIn("ROOTLESS_USER_SESSION=READY", output.getvalue())
                self.assertIn(expected, output.getvalue())

    def test_offline_install_matches_no_recommends_bundle(self):
        cfg = configparser.ConfigParser()
        cfg.read_dict({"runtime": {"skip_system_dependency_install": "false"}})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            debs = root / "system-debs"
            debs.mkdir()
            (debs / "podman.deb").write_bytes(b"test")
            (root / "SYSTEM-PACKAGES.tsv").write_text("podman\t1.0\tamd64\tpodman.deb\n")
            apt_calls = []
            dpkg_calls = []
            package_installed = False

            def fake_run(argv, *, check=True, **kwargs):
                nonlocal package_installed
                if argv[0] == "dpkg-query":
                    if package_installed:
                        return tool.subprocess.CompletedProcess(argv, 0, "install ok installed\t1.0\tamd64")
                    return tool.subprocess.CompletedProcess(argv, 1, "")
                if argv[0] == "apt-get":
                    apt_calls.append(argv)
                    return tool.subprocess.CompletedProcess(argv, 0, "")
                if argv[0] == "dpkg":
                    dpkg_calls.append(argv)
                    package_installed = True
                    return tool.subprocess.CompletedProcess(argv, 0, "")
                raise AssertionError(f"Unexpected command: {argv}")

            def fake_mkdtemp(**kwargs):
                stage = root / "stage"
                stage.mkdir()
                return str(stage)

            with patch.object(tool, "_test_mode", return_value=False), \
                    patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool.tempfile, "mkdtemp", side_effect=fake_mkdtemp), \
                    patch.object(tool, "_run", side_effect=fake_run):
                tool._install_system_dependencies(cfg, root)

            self.assertEqual(len(apt_calls), 2)
            self.assertTrue(all("--no-install-recommends" in call for call in apt_calls))
            self.assertIn("--print-uris", apt_calls[0])
            self.assertNotIn("--no-download", apt_calls[0])
            self.assertIn("--no-download", apt_calls[1])
            self.assertIn("-s", apt_calls[0])
            self.assertIn("-f", apt_calls[1])
            self.assertEqual(len(dpkg_calls), 1)
            self.assertIn("-i", dpkg_calls[0])

    def test_offline_install_refuses_external_archive_uri_before_dpkg(self):
        cfg = configparser.ConfigParser()
        cfg.read_dict({"runtime": {"skip_system_dependency_install": "false"}})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            debs = root / "system-debs"
            debs.mkdir()
            (debs / "podman.deb").write_bytes(b"test")
            (root / "SYSTEM-PACKAGES.tsv").write_text("podman\t1.0\tamd64\tpodman.deb\n")
            dpkg_calls = []

            def fake_run(argv, *, check=True, **kwargs):
                if argv[0] == "dpkg-query":
                    return tool.subprocess.CompletedProcess(argv, 1, "")
                if argv[0] == "apt-get":
                    self.assertIn("--print-uris", argv)
                    return tool.subprocess.CompletedProcess(
                        argv, 0,
                        "Inst podman (1.0 local-deb)\n"
                        "'https://archive.ubuntu.com/ubuntu/pool/main/x/extra.deb' extra.deb 123 SHA256:abc\n",
                    )
                if argv[0] == "dpkg":
                    dpkg_calls.append(argv)
                    return tool.subprocess.CompletedProcess(argv, 0, "")
                raise AssertionError(f"Unexpected command: {argv}")

            def fake_mkdtemp(**kwargs):
                stage = root / "stage"
                stage.mkdir()
                return str(stage)

            with patch.object(tool, "_test_mode", return_value=False), \
                    patch.object(tool, "_machine", return_value="amd64"), \
                    patch.object(tool, "_os_release", return_value={"VERSION_ID": "24.04"}), \
                    patch.object(tool.tempfile, "mkdtemp", side_effect=fake_mkdtemp), \
                    patch.object(tool, "_run", side_effect=fake_run):
                with self.assertRaisesRegex(tool.DeploymentError, "external package archives"):
                    tool._install_system_dependencies(cfg, root)

            self.assertEqual(dpkg_calls, [])

    def test_package_readme_is_for_installing_the_bundle(self):
        readme = tool._package_readme("18.0.1.0.49")
        self.assertIn("./detect.sh", readme)
        self.assertIn("./install.sh --apply", readme)
        self.assertIn("./verify.sh", readme)
        self.assertIn("宝塔", readme)
        self.assertNotIn("prepare.sh --build", readme)


class RootlessSessionAndRollbackTests(unittest.TestCase):
    def _session_config(self, runtime_directory: str) -> configparser.ConfigParser:
        account = pwd.getpwuid(os.geteuid())
        cfg = configparser.ConfigParser()
        cfg.read_dict({
            "production": {"user": account.pw_name, "uid": str(account.pw_uid)},
            "runtime": {
                "runtime_directory": runtime_directory,
                "dbus_address": "",
                "subuid_range": "165536:65536",
                "subgid_range": "165536:65536",
                "podman_binary": "podman",
            },
        })
        return cfg

    @staticmethod
    def _manager_state(*, linger: bool, active: bool, sessions: str = ""):
        return {
            "loginctl_available": True,
            "loginctl_ok": True,
            "systemctl_available": True,
            "linger_known": True,
            "linger": linger,
            "user_service_active": active,
            "sessions": sessions,
        }

    def test_existing_worker_image_is_staged_as_service_user_then_moved_to_private_backup(self):
        account = pwd.getpwuid(os.geteuid())
        cfg = configparser.ConfigParser()
        cfg.read_dict({
            "runtime": {"podman_binary": __import__("sys").executable},
            "release": {"worker_image": "localhost/wd-agent-worker:test"},
        })
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory) / "backup"
            backup.mkdir()
            (backup / "manifest.json").write_text(json.dumps({
                "worker_image": "localhost/wd-agent-worker:test",
                "worker_image_existed": None,
            }))
            staged_dirs = []

            def fake_run_as_user(user, env, argv, **kwargs):
                if "exists" in argv:
                    return tool.subprocess.CompletedProcess(argv, 0, "")
                output = Path(argv[argv.index("--output") + 1])
                staged_dirs.append(output.parent)
                self.assertEqual(output.parent.stat().st_uid, account.pw_uid)
                output.write_bytes(b"saved worker image")
                return tool.subprocess.CompletedProcess(argv, 0, "")

            with patch.object(tool, "_service_user_environment", return_value=(account.pw_name, {"HOME": account.pw_dir})), \
                    patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
                tool._backup_worker_image_state(cfg, backup)

            archive = backup / "previous-worker-image.tar"
            self.assertEqual(archive.read_bytes(), b"saved worker image")
            self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
            self.assertTrue(staged_dirs)
            self.assertFalse(staged_dirs[0].exists())
            manifest = json.loads((backup / "manifest.json").read_text())
            self.assertIs(manifest["worker_image_existed"], True)

    def test_missing_login_session_uses_systemd_linger_marker_as_preflight_state(self):
        loginctl_error = tool.subprocess.CompletedProcess(["loginctl"], 1, "Failed to get user: not logged in or lingering\n")
        logind_active = tool.subprocess.CompletedProcess(["systemctl"], 0, "active\n")
        user_unit_inactive = tool.subprocess.CompletedProcess(["systemctl"], 3, "inactive\n")
        with patch.object(tool.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"), \
                patch.object(tool.Path, "is_dir", return_value=True), \
                patch.object(tool, "_linger_marker_exists", return_value=False), \
                patch.object(tool, "_run", side_effect=[loginctl_error, logind_active, user_unit_inactive]):
            state = tool._user_manager_state("www", 1001)
        self.assertTrue(state["loginctl_ok"])
        self.assertTrue(state["loginctl_state_inferred"])
        self.assertTrue(state["linger_known"])
        self.assertFalse(state["linger"])
        self.assertFalse(state["user_service_active"])

    def test_install_configures_only_the_target_user_session_after_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            cfg = self._session_config(directory)
            account = pwd.getpwuid(os.geteuid())
            backup = Path(directory) / "backup"
            backup.mkdir()
            manifest_path = backup / "manifest.json"
            manifest_path.write_text(json.dumps({
                "user_session": {
                    "user": account.pw_name,
                    "linger": False,
                    "linger_before": False,
                    "user_service_active": False,
                    "user_service_active_before": False,
                    "subuid_ok": True,
                    "subgid_ok": True,
                }
            }))
            ready_snapshot = {
                "session_ready": True, "subuid_ok": True, "subgid_ok": True,
                "runtime_directory": directory,
            }
            commands = []

            def fake_run(argv, *, check=True, **kwargs):
                commands.append(argv)
                return tool.subprocess.CompletedProcess(argv, 0, "")

            with patch.object(tool, "_user_manager_state", side_effect=[
                    self._manager_state(linger=False, active=False),
                    self._manager_state(linger=False, active=False),
                    self._manager_state(linger=False, active=False),
                ]), \
                    patch.object(tool, "_rootless_session_snapshot", return_value=ready_snapshot), \
                    patch.object(tool, "_run", side_effect=fake_run), \
                    patch.object(tool, "_run_as_user", return_value=tool.subprocess.CompletedProcess(["podman"], 0, "true\n")), \
                    patch.object(tool.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"):
                result = tool._configure_rootless_user_session(cfg, backup)

            self.assertTrue(result["session_ready"])
            self.assertEqual(commands, [
                ["/usr/bin/loginctl", "enable-linger", account.pw_name],
                ["/usr/bin/systemctl", "start", f"user@{account.pw_uid}.service"],
            ])
            recorded = json.loads(manifest_path.read_text())["user_session"]
            self.assertTrue(recorded["linger_enable_attempted"])
            self.assertTrue(recorded["linger_enabled_by_installer"])
            self.assertTrue(recorded["user_service_start_attempted"])
            self.assertTrue(recorded["user_service_started_by_installer"])
            self.assertTrue(recorded["post_install_rootless_podman"])

    def test_rollback_restores_new_session_settings_but_preserves_existing_login(self):
        with tempfile.TemporaryDirectory() as directory:
            cfg = self._session_config(directory)
            account = pwd.getpwuid(os.geteuid())
            manifest = {"user_session": {
                "user": account.pw_name,
                "linger": False,
                "linger_before": False,
                "user_service_active": False,
                "user_service_active_before": False,
                "linger_enable_attempted": True,
                "linger_enabled_by_installer": True,
                "user_service_start_attempted": True,
                "user_service_started_by_installer": True,
            }}
            states = [
                self._manager_state(linger=True, active=True, sessions="7"),
                self._manager_state(linger=False, active=True, sessions="7"),
            ]
            commands = []

            def fake_run(argv, *, check=True, **kwargs):
                commands.append(argv)
                return tool.subprocess.CompletedProcess(argv, 0, "")

            with patch.object(tool, "_user_manager_state", side_effect=states), \
                    patch.object(tool, "_run", side_effect=fake_run), \
                    patch.object(tool.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"):
                output = tool._restore_rootless_user_session(cfg, manifest)

            self.assertIn("LINGER_RESTORED", output)
            self.assertEqual(commands, [["/usr/bin/loginctl", "disable-linger", account.pw_name]])

    def test_unknown_worker_image_state_is_never_removed_during_rollback(self):
        cfg = self._session_config("/run/user/1000")
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory)
            with patch.object(tool, "_run_as_user") as run:
                output = tool._restore_worker_image(cfg, backup, {
                    "worker_image": "localhost/test-worker:1",
                    "worker_image_existed": None,
                })
            self.assertIn("PRESERVED", output)
            run.assert_not_called()

    def test_new_worker_image_is_removed_when_backup_proves_it_was_absent(self):
        cfg = self._session_config("/run/user/1000")
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(tool, "_run_as_user", return_value=tool.subprocess.CompletedProcess(["podman"], 0, "")) as run:
                output = tool._restore_worker_image(cfg, Path(directory), {
                    "worker_image": "localhost/test-worker:1",
                    "worker_image_existed": False,
                })
            self.assertIn("newly added image removed", output)
            self.assertEqual(run.call_args.args[2][-3:], ["image", "rm", "localhost/test-worker:1"])


class LiveWorkerProbeTests(unittest.TestCase):
    def test_probe_uses_captured_odoo_process_home_and_runtime_environment(self):
        account = pwd.getpwuid(os.geteuid())
        cfg = configparser.ConfigParser()
        cfg.read_dict({
            "production": {"user": account.pw_name, "database": "isolated_test"},
            "runtime": {"runtime_directory": "/run/user/1000"},
        })
        facts = {"paths": {
            "odoo_python": Path("/opt/venv/bin/python"),
            "odoo_bin": Path("/opt/odoo/odoo-bin"),
            "odoo_conf": Path("/opt/odoo/odoo.conf"),
        }}
        process_env = {"HOME": account.pw_dir, "XDG_RUNTIME_DIR": "/run/user/1000", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus"}
        captured = {}

        def fake_run_as_user(user, env, argv, **kwargs):
            captured.update(user=user, env=env, argv=argv, input_text=kwargs.get("input_text", ""))
            return tool.subprocess.CompletedProcess(argv, 0, "BSA_LIVE_ODOO_ENV_WORKER_CALL=PASS\n")

        with patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
            result = tool._verify_worker_via_odoo_process_environment(cfg, facts, process_env)

        self.assertEqual(result["result"], "PASS")
        self.assertEqual(captured["env"]["HOME"], process_env["HOME"])
        self.assertEqual(captured["env"]["XDG_RUNTIME_DIR"], process_env["XDG_RUNTIME_DIR"])
        self.assertEqual(captured["env"]["DBUS_SESSION_BUS_ADDRESS"], process_env["DBUS_SESSION_BUS_ADDRESS"])
        self.assertEqual(captured["argv"][-3:], ["-d", "isolated_test", "--no-http"])
        self.assertIn("executor._run_worker", captured["input_text"])


class AgentRuntimeDependencyTests(unittest.TestCase):
    def test_python_direct_requirements_ignores_comments(self):
        with tempfile.TemporaryDirectory() as directory:
            requirements = Path(directory) / "requirements.txt"
            requirements.write_text("# installer comment\n-c constraints.txt\n\nopenai==2.54.0\n # indented comment\n")
            self.assertEqual(tool._direct_python_requirements(requirements), ["openai==2.54.0"])

    def test_python_dependency_plan_passes_offline_constraints_to_pip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wheelhouse").mkdir()
            (root / "requirements-lock.txt").write_text("openai==2.54.0\n")
            (root / "requirements-python312.txt").write_text("-c requirements-python312-constraints.txt\nopenai==2.54.0\n")
            constraints = root / "requirements-python312-constraints.txt"
            constraints.write_text("typing_extensions~=4.14.0\n")
            cfg = configparser.ConfigParser()
            cfg.read_dict({"runtime": {"skip_python_dependency_install": "false"}})
            facts = {"paths": {"odoo_python": Path("/fake/odoo-python")}}
            calls = []

            def fake_run_as_user(user, env, argv, **kwargs):
                calls.append(argv)
                if argv[1] == "-c":
                    return tool.subprocess.CompletedProcess(argv, 0, '{"typing-extensions":"4.14.1"}')
                report_path = Path(argv[argv.index("--report") + 1])
                report_path.write_text(json.dumps({"install": [{"metadata": {"name": "openai", "version": "2.54.0"}}]}))
                return tool.subprocess.CompletedProcess(argv, 0, "")

            with patch.object(tool, "_service_user_environment", return_value=("www", {})), \
                 patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
                plan = tool._python_dependency_plan(cfg, root, facts)

            self.assertEqual(plan["missing"], ["openai==2.54.0"])
            self.assertIn("--constraint", calls[1])
            self.assertEqual(calls[1][calls[1].index("--constraint") + 1], str(constraints))

    def test_python_upgrade_plan_selects_only_locked_version_differences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wheelhouse").mkdir()
            (root / "requirements-lock.txt").write_text("openai==2.54.0\nhttpx==0.29.0\n")
            (root / "requirements-python312.txt").write_text("-c requirements-python312-constraints.txt\nopenai==2.54.0\n")
            (root / "requirements-python312-constraints.txt").write_text("typing_extensions~=4.14.0\n")
            cfg = configparser.ConfigParser()
            cfg.read_dict({"runtime": {"skip_python_dependency_install": "false"}})
            facts = {"paths": {"odoo_python": Path("/fake/odoo-python")}}
            calls = []

            def fake_run_as_user(user, env, argv, **kwargs):
                calls.append(argv)
                if argv[1] == "-c":
                    return tool.subprocess.CompletedProcess(argv, 0, '{"openai":"2.54.0","httpx":"0.28.0"}')
                report_path = Path(argv[argv.index("--report") + 1])
                report_path.write_text(json.dumps({"install": [{"metadata": {"name": "httpx", "version": "0.29.0"}}]}))
                return tool.subprocess.CompletedProcess(argv, 0, "")

            with patch.object(tool, "_service_user_environment", return_value=("ubuntu", {})), \
                 patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
                plan = tool._python_dependency_plan(cfg, root, facts)

            self.assertEqual(plan["requirements_to_install"], ["httpx==0.29.0"])
            self.assertEqual(plan["install"], ["httpx==0.29.0"])
            self.assertNotIn("openai==2.54.0", calls[1])

    def test_python_upgrade_plan_skips_all_matching_locked_versions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wheelhouse").mkdir()
            (root / "requirements-lock.txt").write_text("openai==2.54.0\n")
            (root / "requirements-python312.txt").write_text("openai==2.54.0\n")
            (root / "requirements-python312-constraints.txt").write_text("typing_extensions~=4.14.0\n")
            cfg = configparser.ConfigParser()
            cfg.read_dict({"runtime": {"skip_python_dependency_install": "false"}})
            facts = {"paths": {"odoo_python": Path("/fake/odoo-python")}}
            calls = []

            def fake_run_as_user(user, env, argv, **kwargs):
                calls.append(argv)
                return tool.subprocess.CompletedProcess(argv, 0, '{"openai":"2.54.0"}')

            with patch.object(tool, "_service_user_environment", return_value=("ubuntu", {})), \
                 patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
                plan = tool._python_dependency_plan(cfg, root, facts)

            self.assertEqual(plan["requirements_to_install"], [])
            self.assertEqual(len(calls), 1)

    def test_upgrade_version_rejects_downgrade_and_release_line_change(self):
        tool._check_upgrade_version("18.0.1.0.49", "18.0.1.0.50")
        with self.assertRaisesRegex(tool.DeploymentError, "downgrade"):
            tool._check_upgrade_version("18.0.1.0.50", "18.0.1.0.49")
        with self.assertRaisesRegex(tool.DeploymentError, "incompatible"):
            tool._check_upgrade_version("18.0.1.0.49", "18.0.2.0.50")

    def test_module_upgrade_plan_uses_version_and_source_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "package-source"
            source.mkdir()
            (source / "__manifest__.py").write_text("version='18.0.1.0.50'\n")
            addons = root / "installed-addons"
            module = addons / "wd_agent"
            module.mkdir(parents=True)
            (module / "__manifest__.py").write_text("version='18.0.1.0.49'\n")
            cfg = configparser.ConfigParser()
            cfg.read_dict({
                "release": {"module": "wd_agent", "version": "18.0.1.0.50"},
                "production": {"isolated_addons_directory": str(addons)},
            })
            plan = tool._module_component_plan(cfg, root / "deployment.conf", source,
                                               {"state": "installed", "version": "18.0.1.0.49"})
            self.assertEqual(plan["module_action"], "upgrade")
            self.assertEqual(plan["module_source_action"], "update")
            self.assertTrue(plan["module_update_required"])

            (module / "__manifest__.py").write_text("version='18.0.1.0.50'\n")
            same = tool._module_component_plan(cfg, root / "deployment.conf", source,
                                               {"state": "installed", "version": "18.0.1.0.50"})
            self.assertEqual(same["module_action"], "skip")
            self.assertEqual(same["module_source_action"], "skip")

    def test_python_dependency_install_passes_offline_constraints_to_pip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "wheelhouse").mkdir()
            constraints = root / "requirements-python312-constraints.txt"
            constraints.write_text("typing_extensions~=4.14.0\n")
            cfg = configparser.ConfigParser()
            cfg.read_dict({"runtime": {"skip_python_dependency_install": "false"}})
            facts = {"paths": {"odoo_python": Path("/fake/odoo-python")}}
            captured = {}

            def fake_run_as_user(user, env, argv, **kwargs):
                captured["argv"] = argv
                return tool.subprocess.CompletedProcess(argv, 0, "")

            plan = {"skipped": False, "missing": ["openai==2.54.0"]}
            with patch.object(tool, "_service_user_environment", return_value=("www", {})), \
                 patch.object(tool, "_run_as_user", side_effect=fake_run_as_user):
                tool._install_python_dependencies(cfg, root, facts, plan)

            self.assertIn("--constraint", captured["argv"])
            self.assertEqual(captured["argv"][captured["argv"].index("--constraint") + 1], str(constraints))

    def test_agent_does_not_require_or_import_pyjwt(self):
        deployment_dir = Path(__file__).resolve().parent
        module_root = deployment_dir.parent / "wd_agent"
        requirements = deployment_dir / "requirements-python312.txt"
        direct_names = {
            line.split("[", 1)[0].split("=", 1)[0].strip().lower().replace("_", "-")
            for line in requirements.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertNotIn("pyjwt", direct_names)
        imports = []
        for source in module_root.rglob("*.py"):
            tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.extend(alias.name.split(".", 1)[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module.split(".", 1)[0])
        self.assertNotIn("jwt", imports)


if __name__ == "__main__":
    unittest.main()
