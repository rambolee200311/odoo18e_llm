# TV-OFFICE-01 — Formal Run 01 Environment Preparation

Date: 2026-12-10 (Asia/Shanghai)  
Status: **Environment ready; fixed user task not yet submitted.**

## Git release

- GitHub `main` contains commit `7a2ee51cf8c79e0a9ea41d41ab82398025430442` (`feat(wd_agent): add thread naming and user maintenance`).
- The commit is a fast-forward from the prior `main` `cbefab5151a87211e324b4fe69dbf55157b66018` and contains only the CC-THREAD-NAMING implementation, tests, SRS/CC/IHR/ATR records, and its evidence.
- `BeeSmart Agent/wd_agent/__manifest__.py` in that commit reports `18.0.1.0.18`.
- The module export came from `origin/main`; the archive SHA-256 was `f2427cf7c24fa41b85e2170a2cd09990ddcb850eaa2af1465cc43affa2dc6d32`.

## AWS test instance

| Item | Verified value |
|---|---|
| Host | `3.79.7.8`, hostname `ip-172-31-37-109` |
| OS / architecture | Ubuntu 24.04, x86_64 |
| Odoo Python | 3.11.18 |
| Database / config | `odoo18e_llm`, `/home/ubuntu/beesmart-cc03/odoo.conf` |
| Test HTTP listener | `127.0.0.1:8091` |
| Separate instance left untouched | `ginlong`, port `8069` |
| `wd_agent` source | `/home/ubuntu/beesmart-cc03/addons/wd_agent` |
| Previous source backup | `/home/ubuntu/beesmart-cc03/backups/wd_agent-18.0.1.0.17-20261210` |
| Upgrade log | `/home/ubuntu/beesmart-cc03/wd-agent-18.0.1.0.18-upgrade.log` |

### Deployment and upgrade evidence

1. Live preflight showed the 8091 listener was PID `183495`, whose command line used the dedicated `beesmart-cc03/odoo.conf`; port 8069 was PID `181611`. Both returned HTTP 200 before deployment.
2. The `.18` archive was staged separately and its checksum matched the local GitHub `main` export.
3. Only PID `183495` was stopped with `SIGTERM`. Port 8069 continued returning HTTP 200.
4. The remote `.17` module was moved to the backup path above. The `.18` module was installed from the verified archive.
5. The following module upgrade completed with exit code 0:

   ```sh
   env PYTHONPATH=/home/ubuntu/beesmart-cc03/python-lib \
     /www/wwwroot/odoo18ce/venv/bin/python \
     /www/wwwroot/odoo18ce/odoo/odoo-bin \
     -c /home/ubuntu/beesmart-cc03/odoo.conf \
     -d odoo18e_llm -u wd_agent --stop-after-init \
     --logfile=/home/ubuntu/beesmart-cc03/wd-agent-18.0.1.0.18-upgrade.log
   ```

   The log records `Module wd_agent loaded`, `Modules loaded`, and `Registry loaded`.
6. A read-only Odoo Shell check confirmed `wd_agent` state `installed`, `installed_version=18.0.1.0.18`, and `latest_version=18.0.1.0.18`; the transaction was rolled back.
7. The 8091 service was restarted as PID `198011`. Both 8091 and the untouched 8069 service returned HTTP 200.

## Worker and task preflight

- The Odoo service runs as `ubuntu`; `/usr/bin/podman` is Podman 4.9.3 and reports rootless mode.
- The existing image `localhost/wd-agent-worker:18.0.1.0.15` is present. The test database configures that image, timeout 60 seconds, memory `256m`, PIDs 64, and CPUs `1.0`.
- The same Worker path (Local Data Workspace → rootless Podman Worker → result write) passed IP-CC-03 L2 and was used by the accepted PVT-08 AWS run. No Worker or product code was changed for this deployment. No temporary Worker container remains.
- Read-only ORM `name_search` found one exact match for outbound order `OO202611092750`; no business details were read for task evaluation.
- The configured model is `gpt-6-luna`. Knowledge mode is selected per user message and will be set to Auto in the new Thread UI.
- The original template remains at `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx`, 9,167 bytes, SHA-256 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`; last-modified time remains `2026-12-03T15:44:35+0800`.
- The Codex browser is authenticated to the AWS Odoo UI and displays the BeeSmart Agent app. No Thread has been created, no attachment has been uploaded, and the fixed task has not been submitted.

## Transient environment issue resolved

An initial background SSH tunnel was reclaimed when its command exited, leaving a stale local listener and an incomplete browser asset load. I terminated only that tunnel, then established a foreground SSH forwarding session whose lifetime is managed by this Codex task. Odoo assets loaded and the authenticated Agent Chat UI opened. This was a local tunnel lifecycle issue, not an Odoo or product-code defect.

## Scope and current state

- No product code beyond the authorized `.18` release was changed; no Prompt, Mapping, Skill, Tool Schema, business record, or template was edited.
- Odoo 8091 is running; the separate 8069 instance remains running and untouched.
- The loopback SSH tunnel is active for the real UI run and will be closed after the task.
- This environment report does not assert a TV task result. The one authorized user task still needs to be submitted once.
