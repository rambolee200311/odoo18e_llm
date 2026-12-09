# IP-CC-03 — Acceptance and Test Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-03 v1.0 + 用户批准的 Ubuntu 24.04 远端 L2 验证；Docker Desktop 探针为历史记录 |
| 模块版本 | `18.0.1.0.15` |
| 数据库 | L2 在 Ubuntu 上使用 `odoo18e_llm` 独立恢复副本；既有 `ginlong` 未修改；没有 PostgreSQL 容器 |
| 日期 | 2026-12-08 至 2026-12-09 |
| 结论 | IP-CC-03 L1 PASS、L2 PASS；开发及组件集成验证结束；L4 保留 PENDING，转由 IP-CC-04 验收 |

> 状态注记（2026-12-09）：本 ATR 后续原有 Docker Desktop 小节保留为该环境的历史验证结果；Ubuntu 24.04 rootless Podman 的完整 Odoo-to-Worker L2 集成已通过，当前验收结论及证据见文末“L2 补验”和[远端报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。

## L1 自动化

命令：

```text
./venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent --stop-after-init \
  --http-port=8092 --logfile=/private/tmp/ipcc03-l1-final.log
```

最终运行结果：退出码 `0`；57 项测试启动；1 项既有 ACL 用例因数据库没有 `base.user_demo` 按用例定义跳过；0 失败、0 错误。第一次测试发现新增 mock 针对不可变 Odoo recordset 实例；改为 patch Registry 模型类后完整重跑。

覆盖内容包括 Linux Podman argv 与隔离参数、只读根文件系统、最小 Worker 环境变量、非 root 执行、本地镜像与超时校验、执行/清理状态区分，以及既有 macOS Worker、Result Ref 隔离、分页/分批、完整性、Savepoint 回滚和 `create_view(result_ref)` 集成回归。最终摘要见 [L1 测试摘要](evidence/IP-CC-03-test-summary.txt)。

## Odoo 模块升级

- 通过现有 Odoo Apps UI 升级 `wd_agent`。
- 数据库 shell 只读核对 `ir.module.module`：`state=installed`，`installed_version=18.0.1.0.15`，`latest_version=18.0.1.0.15`。
- 模块升级证据见 [升级截图](evidence/IP-CC-03-module-upgraded.png)。

## L2 — Ubuntu 嵌套 rootless Podman 与 Worker 探针

### 环境

- Docker Desktop `4.101.0`、Docker Engine `29.10.1` Linux ARM64、Compose `5.8.1`。
- 外层 Ubuntu `24.04` ARM64，Linux kernel `7.0.14-linuxkit`。
- Podman `4.9.3`、`crun 1.14.1`、cgroup v2/cgroupfs。
- Podman 普通用户 UID/GID `501:1000`，报告 `rootless=true`。UID/GID 映射的 subordinate 范围从 100000 起、长度 65536。

### Red Hat 官方方案探针

初次不带外层 privileged 的命令：

```sh
podman run --rm --pull=never --network=none --user=65532:65532 \
  docker.io/library/busybox:1.37.0 sh -ec 'test "$(id -u)" -ne 0'
```

退出码为 `126`，错误为 `crun: mount 'proc' to 'proc': Operation not permitted: OCI permission denied`。按用户明确授权，随后仅将外层 Docker `privileged: true` 用于隔离的 `podman-probe` / `worker-test` 服务，内层 Podman 仍由普通 UID 501 用户以 rootless 运行。BusyBox `1.37.0` 成功启动，子进程 UID 为 `65532`，探针输出 `ROOTLESS_PODMAN_PROBE=PASS`，退出码 `0`。原始输出见 [privileged 外层探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log)；首次失败见 [非 privileged 探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-probe.log)。

### 现有 Worker 静态探针

在隔离的 worker-test 容器内，现有 Linux Worker Containerfile 构建成功。使用本地合成 schema/两行 synthetic 数据，通过 JSON Lines IPC 依次调用 `dataset_schema`、`dataset_page`、`start_result`、`write_rows`、`finish_result`；Worker 输出 `script_completed`、`rpc_count=5`，退出码 `0`，身份 UID `65532`。网络探测字段为 `network_blocked=true`，符合内层 `--network=none`。

Podman 启动参数包括 `--read-only`、`--cap-drop=all`、`--security-opt=no-new-privileges`、`--memory=256m`、`--pids-limit=32`、`--cpus=0.5`。但容器内实际 cgroup 值为：

| 文件 | 实测 | 期望 |
|---|---|---|
| `memory.max` | `max` | `268435456` |
| `cpu.max` | `max 100000` | `50000 100000` |
| `pids.max` | `max` | `32` |

因此 Worker 启动、IPC、UID 和网络隔离通过，cgroup 资源限制没有生效。测试包装器因限额断言退出 `1`，不代表 IPC Worker 脚本失败。没有继续研究外层 capability/seccomp 最小方案或扩大平台适配。完整原始记录见 [Worker 探针日志](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)。

探针只挂载 Podman named volume；Worker 工具目录只读挂载给 worker-test。没有业务目录、Odoo 配置、Filestore 或数据库挂载，没有数据库连接、没有真实用户业务数据、没有模型生成脚本或 LLM 请求。

## L2 — Docker Odoo 环境与真实 UI

- Docker Odoo 使用 Ubuntu 24.04 ARM64、CPython `3.11.18` (`aarch64`)；源码、addons、宿主配置和现有 Filestore 直接复用。Compose 默认只运行 `odoo` 服务，无 PostgreSQL 服务。
- Docker Odoo Shell 执行 `SET TRANSACTION READ ONLY`，再运行 `SELECT current_database(), current_user`，输出 `DOCKER_ODOO_READONLY_DB_PROBE=PASS database=odoo18e_llm user=odoo`，最后回滚事务，验证了容器侧实际 PostgreSQL 认证。
- HTTP `GET /web/login` 返回 200；真实浏览器读取 `http://127.0.0.1:8070/odoo`，标题 `Home`，显示当前 Odoo 工作区和应用菜单。截图及命令摘要见 [Docker Odoo 健康证据](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt) 与 [首页截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)。
- 首次页面请求返回 500，根因是普通用户无法创建 `/var/lib/odoo/sessions`。测试镜像现在预建该目录并设为 Odoo 用户 `0700`。另外入口改为 `logfile=False`，使用 Odoo 默认 stdout logging，避免 `/dev/stdout` 文件处理器创建报错。均为本地测试环境适配。
- Docker Odoo 运行前已停止本机 8091 Odoo；当前 Docker Odoo 在 `127.0.0.1:8070` 运行，本机 Odoo 保持停止。两者未并行访问相同的数据库/Filestore。
- 没有对数据库执行模块升级，没有创建/复制数据库，没有修改业务记录；显式执行的 SQL 验证仅为只读查询与回滚。

## 未完成及验收边界

- Docker Odoo 服务内执行 `podman info` 返回 `cannot clone: Operation not permitted`，且 `wd_agent.worker_image` 未配置。因此未从 Docker Odoo 服务调用实际 `local_script_executor`，未以 Odoo ORM 构造临时结果集并写回，也未通过 Odoo `create_view(result_ref)` 展示合成结果。这些数据写入集成用例未执行。
- Worker cgroup 资源限制未生效；不能声称完整 L2 通过或关闭 IP-CC-03。正式 Ubuntu L4 仍需在目标部署环境验证。
- 未调用真实 LLM，未执行 PVT 或完整产品端到端任务；没有 Runtime 业务核对器。

## 证据索引

- [Red Hat 方案探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log)
- [Worker 启动/IPC/网络/cgroup 日志](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)
- [环境诊断与完整时间线](../../dev-env/ipcc03-l2/evidence/rootless-probe-diagnosis.txt)
- [Docker Odoo 数据库与浏览器检查](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt)
- [Docker Odoo Home 截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)


## L2 补验：Ubuntu 24.04 真实 Odoo Runtime 集成（2026-12-09）

| 验收项 | 结果 | 证据摘要 |
|---|---|---|
| Odoo ORM / Local Data Workspace 到 Worker | PASS | 3 行合成输入、2 页、6 次 IPC RPC，成功写入 3 行新结果，约 472 ms |
| Worker 隔离 | PASS | 普通 rootless Podman；UID 65532；无 Odoo 配置、数据库凭据、宿主测试路径写权限或网络 |
| cgroup | PASS | `memory.max=268435456`、`cpu.max=100000 100000`、`pids.max=64` |
| 脚本错误与超时 | PASS | Savepoint 回滚部分输出并保留输入；超时被记录，测试事件约 4.36 秒 |
| 父进程被 SIGKILL | PASS | 30 秒脚本由 Podman 独立 8 秒时限限制；Worker 容器约 8.5 秒后退出/消失 |
| 清理异常 | PASS | 注入清理失败后完整结果仍可读，并成功经过原 View Generator 技术路径 |
| Odoo 测试 | PASS | `wd_agent` 测试日志：12 tests / 7.64 s / 315 queries；另记录 0 failed、0 error（result 汇总为 10 tests，保留日志计数差异） |

环境事实、已解决依赖问题、旧业务模型 Registry 告警、版本来源和原始日志位置见 [Ubuntu 24 远端部署与 L2 验证报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。Docker Desktop L2 旧记录保留在[历史验证报告](IP-CC-03-L2-Validation-Report.md)。
