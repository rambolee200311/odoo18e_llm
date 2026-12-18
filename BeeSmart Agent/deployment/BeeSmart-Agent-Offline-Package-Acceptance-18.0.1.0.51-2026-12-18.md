# BeeSmart Agent 18.0.1.0.51 离线升级验收

日期：2026-12-18（Asia/Shanghai）
验收目标：Ubuntu `3.79.7.8` 上既有 `.50` 隔离测试数据库
结论：**通过**。`.50 → .51` 差异升级、显式 `--skip-backup`、同版本无变化检查及部署后验证均通过。

本次没有新建数据库或测试环境，没有创建 `.51` 全量升级备份，没有访问生产数据库、修改现有业务数据或调用真实 LLM。生产部署未执行，也未获生产发布批准。

## 离线包与构建

| 项目 | 验收值 |
|---|---|
| 离线包 | `BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz` |
| SHA256 | `9f198b4b11a92c8644d1a61cad4f715985013fe066ce54e0bbf15ff4c0605816` |
| 大小 | 94,362,623 bytes |
| 模块源码树 SHA256 | `4c045d68bfa2a869cf679ebbf985d1c5e268fd6ac1df292685bd7526e836f71c` |
| 安装器 SHA256 | `0e4b6769422a64140415b0250663173d7be0bc14d05c9dea53d706f6b13a85b2` |
| version.json source commit | `c94ffca` |
| Worker 镜像 | `localhost/wd-agent-worker:18.0.1.0.41`，image ID `768293bff2657572f4d4b946ceaeed28c00c1a1c32c1266b3fa4c15e52f3044c` |
| 重打包耗时 | 2.589 秒 |

重打包基包为已验收 `.49` 离线包，SHA256 `53bb2fe5de8041d961da54ec8c9ec8f4ef97dbc312157ba33e86ba79ae13e807`。使用现有 `prepare.sh --repack --include-deployment-tools`，未下载或重建依赖及 Worker。`.51` 包内 `verify.sh --checksums-only` 在本地及 Ubuntu 验收机均通过。94 个 `.deb`、16 个 Wheel 和 Worker 镜像制品与 `.49` 基包相同。

相对 `.50` 测试包，模块仍为 103 个文件，没有新增或删除文件。7 个变化文件为：

- `__manifest__.py`
- `controllers/main.py`
- `static/src/js/wd_agent_action.js`
- `static/src/xml/wd_agent_action.xml`
- `static/tests/chat_display_utils.test.js`
- `tests/test_agent_capabilities.py`
- `tests/test_security_integration.py`

差异升级实际应用的 `.51` 包与最终归档之间只有 `version.json` 的 source commit/build 时间及其校验清单随最终测试提交更新；实际应用包与最终包的模块源码树 SHA256、`deployment_tool.py` SHA256、依赖制品及 Worker 镜像均一致。最终归档另行完成包校验、同版本无变化和完整 `verify.sh` 验证。

## 测试隔离边界

- 复用已有数据库 `bsa_ccsec01_4950_20261218`，升级前由 Odoo ORM 确认 `wd_agent` 为 `18.0.1.0.50`。没有创建数据库或重建测试环境。
- 安装配置、addons、venv、Filestore 路径均沿用 `/tmp/bsa-ccsec01-upgrade-20261218/work` 下原隔离目录；临时 Odoo 端口为 `18069/18072`。
- 验收前后，既有 Odoo `8069` PID `181611` 与 `8091` PIDs `267658/267667/267669/267670` 保持不变；Nginx 与 PostgreSQL 均为 active。没有停止或重启这些服务。
- Odoo 隔离实例只为部署后验证启动，登录页 HTTP 200、验证通过后已停止；验收结束时 `18069/18072` 无监听进程。
- `ubuntu` linger 始终为 `no`；此次没有改变会话设置。
- 所有数据库状态及哨兵复核均通过 Odoo ORM；没有执行 SQL 或数据库管理命令。

## 安装器自动化回归

运行 `python3 BeeSmart Agent/deployment/test_deployment_tool.py`：**48/48 PASS，0.864 秒**；`py_compile` 及 `git diff --check` 通过。

新增回归覆盖：

- `--upgrade --skip-backup --apply` 可执行差异更新；不调用全量备份、数据库/Filestore 空间估算，计划说明未保存备份及脚本回滚限制，日志记录 skip-backup 状态。
- 首次安装显式 `--skip-backup` 既有行为保持。
- 默认 `--upgrade --apply` 仍调用完整备份路径，并保留常规 `UPGRADE <database>` 确认文本。
- `--upgrade --skip-backup` 使用既有 skip-backup 确认，不引入额外确认步骤。

## Ubuntu 执行记录

| 项目 | 结果 |
|---|---|
| 包内校验 | PASS；最终 `.51` SHA256 与本地一致 |
| `detect.sh` | `DEPLOYMENT_PREFLIGHT=READY`；91/94 系统包版本完全匹配，另 3 个已安装包保留主机较新版本，无缺失，不执行 APT |
| `.50 → .51` 计划 | `module_action=upgrade`；仅更新 `module source`、`Odoo module` |
| 差异升级实际命令 | `sudo ./install.sh --config /tmp/bsa-ccsec01-upgrade-20261218/work/deployment-test.conf --upgrade --skip-backup --apply` |
| 差异升级结果 | PASS；安装器总耗时 15.7 秒，其中原有交互确认等待 8.5 秒；无额外确认流程 |
| 最终包同版本检查 | PASS；`UPGRADE_RESULT=NO_CHANGES`，1.8 秒；不备份、不改组件、不重启服务 |
| 部署后验证 | PASS；最终包 `verify.sh` PASS，模块、运行环境、包校验通过；隔离 Odoo `/web/login` HTTP 200 |

计划中的跳过项和执行日志中的实际结果一致：

- **更新**：`wd_agent` 模块源码；通过 Odoo 原生模块升级将安装版本从 `.50` 更新至 `.51`。
- **跳过**：系统依赖、Python 锁定依赖、Worker 镜像、Rootless 会话设置、Odoo 配置、Worker 参数、Nginx。安装器没有重启 Odoo/Nginx。
- Worker image ID 保持 `768293bff2657572f4d4b946ceaeed28c00c1a1c32c1266b3fa4c15e52f3044c`。目标现有系统依赖中 `libsubid4`、`passwd`、`uidmap` 版本比离线清单更新，保持原版本。

## 备份、回滚及数据保持

本次 `.51` 差异升级**没有创建全量备份**。升级前后测试备份目录仍是既有的 2 个；新增的 1 个 `*-NO-BACKUP-*` 目录只是安装器状态标记，`full_backup=false`，未包含数据库、Filestore 或源码快照。`.50` 同版本无变化执行没有新增标记或备份。

执行计划、安装器输出与部署结果记录均标明 `backup_skipped=true`、`script_rollback_supported=false`、`external_restore_required=true`。因此，本次 `.51` 安装不支持 `rollback.sh` 脚本回滚；若需恢复，只能从管理员另行保存的外部实例镜像及数据库/Filestore 卷恢复。本次未制造失败或尝试回滚，也未验证外部恢复流程。

升级后通过 Odoo ORM 核实：

- `wd_agent` 为 `installed / 18.0.1.0.51`；`onlyoffice_odoo` 仍为 `18.0.5.3.0`。
- 参数哨兵 `bsa_ccsec01.acceptance_sentinel=preserve-20261218` 保持。
- 联系人 ID `42` 名称 `CC-SEC-01 upgrade sentinel 20261218` 保持。
- 用户 ID `8` 仍属于 `base.group_user`。
- 隔离 Odoo 配置 SHA256 仍为 `e85f6502ef1023db286fe66f3a2b75cf7b54ac41a6bc3c0f431fdba3ced20a0e`。

## 证据位置

Ubuntu 验收机保留本次运行日志及状态记录：

- 最终安装器执行日志：`/var/log/beesmart-agent/install-20261218-075602.log`
- `.50 → .51` 计划：`/tmp/bsa-ccsec01-upgrade-20261218/work/logs/upgrade51-plan-final.log`
- 最终包同版本执行日志：`/var/log/beesmart-agent/install-20261218-080041.log`
- 最终包完整部署验证：`/tmp/bsa-ccsec01-upgrade-20261218/work/logs/verify51-final.log`
- skip-backup 结果标记：`/tmp/bsa-ccsec01-upgrade-20261218/work/backups/20261218T065612Z-bsa_ccsec01_4950_20261218-NO-BACKUP-a80ba936/`

验收数据库及隔离目录按原任务约定保留，以便后续核查。`.51` 可作为正式离线交付包；本次结果不构成生产部署或生产发布批准。
