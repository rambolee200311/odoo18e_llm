# BeeSmart Agent 部署手册

**标准部署方式：使用已打包的 Linux amd64 离线安装包。** 本手册适用于 Ubuntu 24.04 amd64、Odoo 18 CE、Python 3.12.3，并由宝塔管理 Odoo 进程的目标环境。安装器不接管 Odoo 或 Nginx 的启停。

## 当前交付包

| 项目 | 值 |
|---|---|
| 模块 | `wd_agent 18.0.1.0.51` |
| 离线包 | [BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz](../../deployment/dist/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz) |
| SHA256 | `9f198b4b11a92c8644d1a61cad4f715985013fe066ce54e0bbf15ff4c0605816` |
| 大小 | 94,362,623 bytes |
| Worker 镜像 | `localhost/wd-agent-worker:18.0.1.0.41`（复用已验证镜像） |
| 组成 | Agent 源码、16 个 CPython 3.12 Wheel、94 个 Ubuntu 24.04 amd64 `.deb`、Worker OCI 镜像及完整部署脚本 |

`.49` 是本次 `.51` 重打包使用的已验收基包；`.50` 是隔离测试库中的升级前置版本。生产部署仍须另行批准，本次验收不构成生产发布授权。

发布清单见 [`BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS`](../../deployment/BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS)；Ubuntu `.50 → .51` 验收记录及备份限制见[本版验收报告](../../deployment/BeeSmart-Agent-Offline-Package-Acceptance-18.0.1.0.51-2026-12-18.md)。

## 首次安装或升级

首次安装和版本升级都从离线包目录运行安装器。安装器根据现有模块版本、源码哈希、锁定依赖、Worker 镜像和配置生成差异计划。

### 1. 校验并解包

通过组织批准的文件传输方式取得本页列出的离线包和发布清单。在服务器上先核对归档摘要，再校验解包内容：

```sh
ARCHIVE=/var/tmp/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz
printf '%s  %s\n' '9f198b4b11a92c8644d1a61cad4f715985013fe066ce54e0bbf15ff4c0605816' "$ARCHIVE" | sha256sum -c -
test "$(tar -tzf "$ARCHIVE" | sed -n '1p')" = 'package/'
sudo mkdir -p /var/tmp/beesmart-agent-18.0.1.0.51
sudo tar -xzf "$ARCHIVE" -C /var/tmp/beesmart-agent-18.0.1.0.51
cd /var/tmp/beesmart-agent-18.0.1.0.51/package
sudo ./verify.sh --checksums-only
```

摘要或包内校验失败时停止，不继续安装。

### 2. 预检并审阅计划

```sh
sudo ./detect.sh
sudo ./install.sh
```

只有预检报告 `DEPLOYMENT_PREFLIGHT=READY` 且计划指向预期 Odoo 实例、数据库和版本时才继续。首次安装执行 `sudo ./install.sh` 审阅计划；默认升级执行 `sudo ./install.sh --upgrade` 审阅版本和组件差异。若管理员明确选择跳过备份，计划审阅命令也要包含 `--skip-backup`，以检查无备份和外部恢复提示。遇到 `BLOCKED`、降级/兼容性错误或目标不符时停止并处理原因。

### 3. 应用首次安装或实际升级

如果计划 `components_to_update` 为空，同版本执行 `--upgrade --apply` 会报告 `UPGRADE_RESULT=NO_CHANGES`，不会创建备份或要求重启 Odoo。无需停止服务。

如果计划显示要安装/升级 Odoo 模块或更改目标文件，先在宝塔面板停止目标 Odoo 进程，然后应用对应操作。首次安装：

```sh
sudo ./install.sh --apply
```

升级时执行：

```sh
sudo ./install.sh --upgrade --apply
```

在交互终端按现有提示输入目标确认文本。默认流程会先完整备份数据库、Filestore、模块源码和配置，然后只从包内安装计划标记为变化的 `.deb`、Wheel 或 Worker，并安装/升级 `wd_agent`。依赖版本相同、Worker 镜像 ID 相同、配置一致时会跳过相应组件。安装器不下载依赖、不启停 Odoo/Nginx、不修改防火墙或其他 Odoo 实例。

升级默认执行完整备份。管理员明确选择不备份时，先审阅 `sudo ./install.sh --upgrade --skip-backup`，再执行 `sudo ./install.sh --upgrade --skip-backup --apply`，并按提示输入 `UPGRADE <数据库名> WITHOUT BACKUP`。计划和日志会标明完整备份已跳过、脚本回滚不支持；安装器只写入轻量状态标记。若升级失败或需恢复，必须从外部实例镜像及其数据库/Filestore 卷恢复。此选项沿用现有目标确认流程，不增加额外确认步骤。相同版本无变化计划会直接报告 `UPGRADE_RESULT=NO_CHANGES`，不执行备份或组件变更。

安装日志位于 `/var/log/beesmart-agent/`。失败时保留日志及安装状态记录；默认备份模式可用脚本回滚，跳过备份时需外部恢复。查看失败阶段及退出码。按安装器要求使用交互式终端输入确认，不要用管道提供确认串。

### 4. 启动并验证

实际升级完成后，通过宝塔启动目标 Odoo，再从离线包目录执行：

```sh
sudo ./verify.sh
```

验证器检查包完整性、模块版本、Python/Odoo 进程环境、Worker 镜像和 Odoo 到 Worker 的通信。随后确认网页登录正常，并由管理员在 BeeSmart Agent 设置中配置 Provider Key、Base URL 和 Model ID。Hosted CI 与 Local Data Workspace 是独立能力开关，默认关闭；需启用时由管理员在运行能力设置中分别打开，并按实际运行范围接受审批。

## 回滚

先查看回滚计划：

```sh
sudo ./rollback.sh
```

通过宝塔停止目标 Odoo 后执行：

```sh
sudo ./rollback.sh --apply
```

只有确认备份时间及数据库恢复影响后才确认回滚。数据库恢复会覆盖备份之后的新写入。若安装时显式跳过备份，脚本不支持该部署的回滚，需由管理员从外部镜像恢复。

## 故障排查与开发调试

标准部署不要求逐项手工安装 Linux 包、Python Wheel、Worker 镜像或编辑 `odoo.conf`/Nginx。遇到预检阻断时优先查看安装计划和日志；人工检查及修复说明见[生产安装操作参考](../../deployment/BeeSmart-Agent-Production-Install-Operations-Guide.md)。

离线包重打包、包内容检查及部署工具定向测试仅用于开发和发布验证，见[离线发布说明](../../deployment/README.md)。这些步骤不是目标服务器的常规安装流程。当前包及其验证边界见[本版离线包验收记录](../../deployment/BeeSmart-Agent-Offline-Package-Acceptance-18.0.1.0.51-2026-12-18.md)。
