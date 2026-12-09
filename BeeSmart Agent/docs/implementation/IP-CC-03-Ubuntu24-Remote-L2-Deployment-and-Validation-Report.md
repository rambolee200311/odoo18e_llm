# IP-CC-03 Ubuntu 24 远端部署与 L2 验证报告

| 属性 | 内容 |
|---|---|
| 日期 | 2026-12-09 |
| 验证环境 | 经授权的 Ubuntu 24.04.5 测试主机，AWS x86_64 |
| 数据库 | 独立恢复的 `odoo18e_llm` 测试库；原有 `ginlong` 未修改 |
| Odoo | Odoo 18 CE，Python 3.11.18；`wd_agent` 18.0.1.0.15 |
| 结论 | **用户于 2026-12-09 正式验收并关闭 IP-CC-03；L1 PASS、L2 PASS。L4 正式部署验收保留 PENDING。** |

## 1. 执行摘要

在 Ubuntu 24.04.5 x86_64 测试主机上部署了独立的 Odoo 18 CE 测试实例，连接现有 PostgreSQL 的 `odoo18e_llm` 独立恢复副本，并复用该副本对应的 Filestore。既有 Odoo `ginlong` 服务继续运行在 8069；本次测试实例使用独立配置、数据目录和 8091 端口。

在真实 Odoo Runtime 中运行了现有 `wd_agent` Local Script Executor 和 rootless Podman Worker。验证覆盖临时结果集分页读取、Worker IPC、结果写入、`create_view` 路径、失败回滚、时限、父进程异常终止、清理失败处理及资源限制。L2 测试使用合成数据，没有真实 LLM、PVT 或业务数据核对。

测试转储文件最初由 PostgreSQL 用户拥有；在用户批准使用 sudo 后已删除，并确认文件不再存在。测试后没有遗留 `wd-agent-worker-*` Podman 容器。Odoo 测试服务保持运行，8091 与既有 8069 均返回 HTTP 200。SSH 命令均已结束，没有保留 Codex SSH 会话。

## 2. 验证边界

- 目标仅为授权的 Ubuntu 测试主机，不是生产环境。未访问或修改未经授权的生产环境。
- 在远端建立 `odoo18e_llm` 的独立测试恢复副本；未覆盖现有 `ginlong` 数据库及其 Odoo 服务。
- 复用宿主已安装的 PostgreSQL 16，监听 `127.0.0.1:5555`；没有新建 PostgreSQL 服务或容器。
- 没有调用真实模型、没有提交 PVT 用户任务、没有执行浏览器业务验收。
- Worker 输入均为本地合成结果集；完整业务数据及数据库连接未交给 Worker。
- 不修改 Prompt、Mapping、Skill、Tool Schema 或业务模型。本轮不引入新的 Worker 架构。

## 3. 环境部署记录

### 3.1 主机与运行环境

| 项目 | 实测值 |
|---|---|
| 系统 | Ubuntu 24.04.5 LTS |
| 架构 / 内核 | x86_64 / Linux 7.0.0-1018-aws |
| Odoo 现有安装 | `/www/wwwroot/odoo18ce` |
| Python | `/www/wwwroot/odoo18ce/venv/bin/python`，Python 3.11.18 |
| PostgreSQL | PostgreSQL 16，`127.0.0.1:5555` |
| Podman | 4.9.3，rootless，cgroup v2，systemd cgroup manager |
| Odoo 测试配置 | `/home/ubuntu/beesmart-cc03/odoo.conf`，权限 0600 |
| 测试数据目录 | `/home/ubuntu/beesmart-cc03/data` |
| Filestore | `/home/ubuntu/beesmart-cc03/data/filestore/odoo18e_llm` |
| 补充 addons | `/home/ubuntu/beesmart-cc03/addons` |
| Python 依赖隔离目录 | `/home/ubuntu/beesmart-cc03/python-lib` |
| Worker 镜像构建目录 | `/home/ubuntu/beesmart-cc03-worker` |
| Odoo 服务日志 | `/home/ubuntu/beesmart-cc03/service.log`、`odoo.log` |
| 测试日志 | `/home/ubuntu/beesmart-cc03/cc03-l2-tests.log` |
| 测试实例 HTTP | `127.0.0.1:8091`（仅绑定远端 loopback） |
| 既有 Odoo HTTP | `127.0.0.1:8069`，数据库 `ginlong` |

Odoo 测试实例复用远端既有 Odoo 18 CE 程序和虚拟环境，以独立配置、数据目录、数据库筛选和 HTTP 端口运行。本次以独立 Odoo 进程运行，没有创建新的 systemd unit；最终检查时 PID 文件记录 PID `155092`。服务仅绑定远端 loopback。没有并行启动另一套 PostgreSQL。

### 3.2 数据库和 Filestore

- 远端原本没有 `odoo18e_llm`，只有既有 `ginlong` 测试服务。创建了独立 `odoo18e_llm` 测试数据库，owner 为 `odoo18ce`；数据库编码为 UTF-8。
- 从本地已有测试库备份恢复该测试副本。远端恢复期间的临时归档文件大小为 166,482,117 bytes；恢复数据库约 2,043 MB。原始本地数据库约 2,254 MB。
- Filestore 经 `rsync --checksum --delete --delete-excluded --exclude='._*'` 校验同步；最终 3,856 个文件，共 826,687,203 bytes。AppleDouble 元数据已排除。
- 临时归档最初归 `postgres:postgres` 所有，普通 SSH 用户不能删除。用户批准后用 `sudo -n rm` 清理，并确认 `/var/tmp/odoo18e_llm.restore.dump` 已不存在。
- `ginlong` 数据库及其 8069 服务没有被本次恢复覆盖或修改。

### 3.3 代码与版本来源

- 远端 Odoo Community 源码位于 `/www/wwwroot/odoo18ce`，当前基线 commit `36467a7c`（2026-12-01）。
- Odoo Enterprise 源码来自本地 `odoo18_tms` checkout，commit `2d5da5864`（2026-09-17）。
- `wd_agent` 模块版本为 `18.0.1.0.15`。本次把缺失的本地 addon 源目录复制到测试环境 addon 路径；这些目录不属于单一 Git 仓库提交，无法为整个复制树提供一个共同 commit。
- 因此报告明确记录代码版本来源，但不宣称远端完整多仓库源码树与宿主机有统一 Git SHA。后续 L4 部署需按目标部署版本重新核对并锁定各源码仓库 revision。

### 3.4 Odoo 启动与模块测试命令

独立测试实例采用的 Odoo 程序与配置：

```sh
/www/wwwroot/odoo18ce/venv/bin/python \
  /www/wwwroot/odoo18ce/odoo-bin \
  -c /home/ubuntu/beesmart-cc03/odoo.conf \
  --logfile=/home/ubuntu/beesmart-cc03/service.log
```

针对 Worker 集成的模块升级与自动化测试执行了以下命令，真实命令及完整 Odoo 输出保存在远端：

```sh
/www/wwwroot/odoo18ce/venv/bin/python \
  /www/wwwroot/odoo18ce/odoo-bin \
  -c /home/ubuntu/beesmart-cc03/odoo.conf \
  -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent:TestWdAgentLocalScriptExecutor \
  --stop-after-init \
  --logfile=/home/ubuntu/beesmart-cc03/cc03-l2-tests.log
```

完整 Odoo 输出保存在远端：

```text
/home/ubuntu/beesmart-cc03/cc03-l2-tests.log
```

配置文件只保留在远端受限权限目录，报告不包含数据库密码或其他凭据。

## 4. Rootless Podman 与 Worker 环境

- Podman `/usr/bin/podman` 4.9.3，以 `ubuntu` 普通用户运行，`podman info` 确认 `rootless=True`。
- 主机启用 cgroup v2，cgroup manager 为 systemd；rootless subordinate UID/GID 范围已配置。
- Worker 镜像：`localhost/wd-agent-worker:18.0.1.0.15`，Linux amd64，Python 3.11，容器内 Worker UID 65532。
- 容器实际观测的资源限制：`memory.max=268435456`（256 MiB）、`cpu.max=100000 100000`（1 CPU）、`pids.max=64`。
- Worker 在无网络、只读根文件系统、无 Odoo 配置/数据库挂载的容器中运行；通过 JSON Lines IPC 从 Odoo 父进程读取临时结果并写回新的临时结果集。
- 测试 Odoo 的 Worker 参数仅存入该测试数据库，通过 ORM 读取或修改；常规 Worker timeout 恢复为 60 秒。父进程 SIGKILL 探针临时设为 8 秒，验证后通过 ORM 恢复到 60 秒；资源参数验证值为 memory 256 MiB、CPU 1 核、PID 64。没有输出数据库凭据。

## 5. L2 验证结果

| 验证点 | 结果 | 实际证据 |
|---|---|---|
| 真实 Ubuntu rootless Podman | PASS | Podman 4.9.3，普通用户，`rootless=True`，cgroup v2 |
| Worker 镜像构建及启动 | PASS | 本地预构建镜像，无运行时拉取；Worker UID 65532 |
| Odoo ORM → 临时数据集 → Worker → 新结果集 | PASS | 合成输入 3 行、分 2 页读取，完成结果 3 行；6 次 IPC RPC；Worker 执行约 472 ms |
| 数据库/凭据隔离 | PASS | Worker 无 ORM Environment、数据库凭据、Odoo 配置或业务数据库连接 |
| 文件与网络边界 | PASS | 测试确认 Worker 无法访问 Odoo 配置、不能写入宿主测试路径、网络不可达 |
| cgroup 资源限制 | PASS | 256 MiB、1 CPU、64 PIDs 的容器内 cgroup 值实际生效 |
| 异常及 Savepoint 回滚 | PASS | 注入脚本技术异常/超时，输出回滚，输入结果集保留；运行日志标记 `script_timeout`，测试事件约 4.36 秒 |
| Odoo 父进程被 SIGKILL | PASS | 临时设置 Podman 原生 8 秒执行时限；运行 30 秒脚本时杀死父进程，Worker 容器约 8.5 秒后自动退出/消失 |
| 清理失败与成功结果 | PASS | 注入容器清理失败后，完整输出仍保留；`wd.agent.result.row` 1 行可读，List Action URL 技术格式有效；测试事务随后回滚 |
| View Generator 集成 | PASS（技术调用） | 通过现有 `_create_view_from_tool`/`create_view(result_ref)` 路径生成 `wd.agent.result.row` List View/Action，合成结果行可读 |
| 真实浏览器业务验收 | 未执行 | 不属于本次 L2；没有真实用户业务数据核对、LLM 或 PVT |

### 自动化及组件集成测试摘要

远端 Odoo 日志最后记录：`wd_agent: 12 tests 7.64s 315 queries`，随后记录 `0 failed, 0 error(s) of 10 tests`。日志中的统计计数存在 `12` 与 `10` 的差异，本报告保留原始两个摘要，不自行归一。测试选择为 `TestWdAgentLocalScriptExecutor`，执行退出码为 0。

### 父进程终止测试

通过隔离测试子进程创建已提交的合成 Result Set，再由实际 Odoo Runtime 启动 rootless Podman Worker。测试 Worker 执行 30 秒脚本，监督进程强制终止 Odoo 父进程；Podman `--timeout` 独立限制 Worker，容器约 8.5 秒后停止并由生命周期配置清理。证据日志：

```text
/home/ubuntu/beesmart-cc03/parent-kill-call.log
/home/ubuntu/beesmart-cc03/parent_kill_supervisor.py
```

### 清理失败注入

在隔离的 Odoo 测试事务中临时注入 `_remove_linux_worker` 清理失败，Worker 本身已成功完成，Runtime 保留输出并继续调用 View Generator。1 行合成结果可读，Action URL 检查通过，事务随后回滚；停用的测试容器已人工清除。证据日志：

```text
/home/ubuntu/beesmart-cc03/cleanup-failure-probe.log
/home/ubuntu/beesmart-cc03/cleanup_failure_probe.py
```

## 6. 已解决问题与环境告警

### 已解决

1. **第三方依赖冲突**：将所需依赖安装到独立 `/home/ubuntu/beesmart-cc03/python-lib`，不修改共享 Odoo 虚拟环境。发现 `pyOpenSSL`/`cryptography` 版本冲突后，去掉覆盖共享 venv 兼容版本的包，并使用现有兼容版本后 Registry 正常加载。
2. **恢复数据库缺少自定义模块源码**：从本地当前 addon 源树复制 89 个缺失模块目录到独立 addon 路径；Registry 随后可加载 `wd_agent`。数据库生成的 `studio_customization` 没有源代码目录。
3. **敏感临时归档**：恢复成功后删除 root 拥有的 `/var/tmp/odoo18e_llm.restore.dump`，最终确认文件不存在。
4. **Worker 残留容器**：最终 `podman ps -a --filter name=wd-agent-worker-` 无结果，未遗留测试 Worker 容器。

### 遗留但不阻断本次 Worker 测试的 Odoo Registry 告警

测试日志包含旧业务模块的字段参数告警，例如 `tracking`、`stored`、`stock`、`oldname`、`ondelete` 等参数未被当前 Registry 接受；还出现以下模型缺表错误：

```text
world.depot.stocktake.result
world.depot.stocktake.order
column.filter.field.info
```

Registry 最终记录 `Modules loaded`，Worker 集成测试 0 failed/0 error，测试及常驻 Odoo 的 `/web/login` 均返回 HTTP 200。这些告警属于当前恢复数据库与远端模块源码组合的兼容性问题；本轮没有修改无关业务模块或数据库结构。L4 部署前需对照被选定的源码 revision 复核。

## 7. 最终运行状态与清理

- 测试 Odoo：独立进程，PID 文件记录 PID `155092`，使用独立配置和数据库；`127.0.0.1:8091/web/login` 返回 HTTP 200，按本次请求保留运行。没有新建 systemd unit。
- 既有 Odoo：`127.0.0.1:8069/web/login` 返回 HTTP 200；本轮未停止或改动它。
- PostgreSQL：既有 PostgreSQL 服务继续运行，无新增数据库容器。
- Worker 容器：0 个残留。
- 恢复转储：`/var/tmp/odoo18e_llm.restore.dump` 不存在。
- SSH：每条远程命令均已结束，没有保持 Codex SSH 会话；远端 Odoo 服务作为独立系统服务继续运行。

## 8. 验收结论与后续边界

本次在真实 Ubuntu 24.04.5 x86_64 + rootless Podman 环境完成 IP-CC-03 所需的 L1/L2 Worker 技术验证，结果 PASS。此前 Docker Desktop 嵌套 Podman 的 cgroup 不生效及 Odoo 容器内 `cannot clone` 属于另一种本地测试承载环境的历史结果，不代表本次真实 Ubuntu 主机的 L2 结果；详见[历史 Docker Desktop L2 报告](IP-CC-03-L2-Validation-Report.md)。

L4 仍为 PENDING：尚未在正式目标生产主机的真实 systemd Odoo 服务身份、发布流程及生产资源预算下验收；本次测试实例是独立进程，不代替 systemd 生命周期验证。本报告不宣称生产就绪或 BeeSmart Agent v1.0 整体验收通过；IP-CC-03 当前范围的开发及 L1/L2 组件集成验证已结束，L4 留给 IP-CC-04。

## 9. 归档证据索引

本地原始验收日志已同步至 [`evidence/ip-cc-03-ubuntu24/`](evidence/ip-cc-03-ubuntu24/)，SHA-256 校验值见 [`SHA256SUMS.txt`](evidence/ip-cc-03-ubuntu24/SHA256SUMS.txt)；远端测试机也保留以下日志副本：

- [`cc03-l2-tests.log`](evidence/ip-cc-03-ubuntu24/cc03-l2-tests.log) — 模块测试、Worker Runtime 及 Registry 日志；远端副本 `/home/ubuntu/beesmart-cc03/cc03-l2-tests.log`。
- [`parent-kill-call.log`](evidence/ip-cc-03-ubuntu24/parent-kill-call.log) — 父进程终止探针记录；远端副本 `/home/ubuntu/beesmart-cc03/parent-kill-call.log`。
- [`cleanup-failure-probe.log`](evidence/ip-cc-03-ubuntu24/cleanup-failure-probe.log) — 清理失败注入、结果保留和 View 生成记录；远端副本 `/home/ubuntu/beesmart-cc03/cleanup-failure-probe.log`。
- [`service.log`](evidence/ip-cc-03-ubuntu24/service.log)、[`odoo.log`](evidence/ip-cc-03-ubuntu24/odoo.log) — Odoo 服务和 Runtime 原始日志；远端路径分别为 `/home/ubuntu/beesmart-cc03/service.log`、`/home/ubuntu/beesmart-cc03/odoo.log`。
- `/home/ubuntu/beesmart-cc03/odoo.conf` — 测试配置，权限受限；不得复制其凭据到文档或聊天。

配套记录：[IHR](IP-CC-03-IHR.md)、[ATR](IP-CC-03-ATR.md)、[执行报告](IP-CC-03-Execution-Report.md)、[Docker Desktop 环境报告](IP-CC-03-Docker-Integration-Environment-Report.md)。
