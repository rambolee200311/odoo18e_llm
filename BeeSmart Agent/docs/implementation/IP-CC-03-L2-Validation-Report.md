# IP-CC-03 L2 Validation Report

日期：2026-12-08
范围：2026-12-08 本机 Docker Desktop 嵌套 Podman 验证历史记录。该环境结论为 **L2 PARTIAL**；其后 2026-12-09 Ubuntu 24.04 真实 rootless Podman L2 补验通过，见[最新 Ubuntu 报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。L4 仍为 **PENDING**。本文件继续保留 Docker Desktop 环境本身的部分失败证据。

## 1. 验证边界

- 使用本机 Docker Desktop 的 Ubuntu 24.04.5 ARM64、CPython 3.11.18、Odoo 18 CE。
- Docker Odoo 直接连接宿主现有 `odoo18e_llm` PostgreSQL (`host.docker.internal:5555`) 并挂载原 Filestore；未创建数据库、复制/导出业务数据或运行 PostgreSQL 容器。
- Docker Odoo 启动前停止本机 macOS Odoo 8091；当前 Docker Odoo 保持运行于 `127.0.0.1:8070`，本机 8091 保持停止。
- 探针只用合成测试数据，不连接 DB，不挂载业务目录，不运行 LLM 生成脚本。没有真实 LLM、PVT 或生产环境访问。
- 按用户要求停止 Docker Desktop 嵌套 Podman cgroup 适配研究；没有改产品架构、改变 Worker 标准、增加 Odoo privileged 设置或降低内层 Worker 验收要求。

## 2. L2 检查结果

| 检查 | 结果 | 证据 / 说明 |
|---|---|---|
| Docker Desktop Ubuntu 镜像构建 | PASS | `local/beesmart-odoo:ubuntu24-python311-arm64` 已构建 |
| Docker Odoo 运行环境 | PASS | Ubuntu 24.04.5 LTS, aarch64, Python 3.11.18 |
| Docker Odoo 直连数据库 | PASS | Odoo Shell `SET TRANSACTION READ ONLY`; `SELECT current_database(), current_user`; 输出 `odoo18e_llm / odoo`; rollback |
| Odoo UI | PASS | HTTP `/web/login` 200；真实浏览器 `/odoo` 页面标题 `Home`、Odoo 应用菜单可见 |
| Compose 数据边界 | PASS | 默认服务只有 `odoo`; 无 PostgreSQL 容器；源代码/配置只读挂载；Filestore 复用原目录 |
| Red Hat 外 privileged、内 rootless 最小探针 | PASS | 用户明确授权后，仅隔离的 probe 容器 outer `privileged`; 普通 UID 501 的 inner Podman rootless 运行 BusyBox，子进程 UID 65532 |
| Worker 镜像构建 | PASS | 现有 Linux Worker Containerfile 构建成功，image digest 见 evidence |
| Worker UID 与 JSON Lines IPC | PASS | UID 65532；`dataset_schema`、`dataset_page`、`start_result`、`write_rows`、`finish_result` 五个 RPC，`script_completed`, `rpc_count=5` |
| Worker 网络隔离 | PASS | 内层 `--network=none` 探针得到 `network_blocked=true` |
| Docker Desktop Worker cgroup 限制 | **FAIL / 待补验** | 参数传入后 `memory.max=max`、`cpu.max=max 100000`、`pids.max=max`；实测未强制资源限制 |
| Odoo Runtime 到 Worker 的实际调用 | **BLOCKED / 待补验** | 非 privileged Odoo 容器内 `/usr/bin/podman info` 实际返回 `cannot clone: Operation not permitted`; `wd_agent.worker_image` 在数据库中未配置。没有将 Odoo 服务改为 privileged，也没有继续研究绕行 |
| Python 异常与 Savepoint 回滚 | PENDING | 未执行 Docker Odoo → Worker 链路测试 |
| 父进程/容器超时及清理 | PENDING | 未执行 Docker Odoo → Worker 链路测试 |
| `create_view(result_ref)` 集成 | PENDING | 未从 Docker Odoo 调用 Worker 写入合成 Result Set 后生成视图 |
| 正式 Ubuntu L4 | PENDING | 需在真实目标 Ubuntu 部署环境完成 |

## 3. Podman/Worker 实测

### 初次不带外 privileged

Ubuntu 24.04.5 ARM64 外层容器中的命令：

```sh
podman run --rm --pull=never --network=none --user=65532:65532 \
  docker.io/library/busybox:1.37.0 sh -ec 'test "$(id -u)" -ne 0'
```

结果：退出码 126；`crun: mount 'proc' to 'proc': Operation not permitted: OCI permission denied`。

### Red Hat 探针

根据 [Red Hat 官方文章](https://www.redhat.com/en/blog/podman-inside-container)，用户明确授权仅在本地隔离的 `podman-probe` / `worker-test` 外层 Docker 容器使用 privileged。内层 `podman` 是普通用户 UID 501，`podman info` 显示 `rootless=true`。BusyBox 成功启动，内层 UID 65532，探针退出码 0。该 privileged 配置不属于 Odoo Compose 默认服务，不进入生产部署方案。

### Worker 合成数据探针

Worker 在同一授权的外层隔离测试容器中运行，完成五项 IPC，身份与网络检查通过。参数 `--memory=256m --cpus=0.5 --pids-limit=32` 传入，但 Worker 内部 cgroup 文件仍为无限制值；wrapper 因资源检查返回 1。这个 Desktop 虚拟机限制保持记录，不再做配置研究。

实际 Odoo service 本身没有 privileged。对 Odoo 容器执行 `podman info` 返回 `cannot clone: Operation not permitted`。当前 DB system parameter `wd_agent.worker_image` 为未配置；Podman binary、timeout、CPU/memory/PID 参数也未配置。隔离测试中构建的 image tag 是 `localhost/wd-agent-worker:ipcc03-l2-probe`，并不代表该镜像已被 Odoo Runtime 配置或成功调用。

## 4. Docker Odoo 安装与问题处理

- Compose 默认只启动 Odoo，镜像为 `local/beesmart-odoo:ubuntu24-python311-arm64`，容器为 `bee-smart-ipcc03-l2-odoo-1`，宿主 `127.0.0.1:8070` 到容器 8069。
- Docker Odoo 使用既有数据库和 Filestore；没有模块升级或业务记录更改。明确执行的 SQL 检查在只读事务内完成并回滚。
- 首次 `/web/login` 请求 HTTP 500：缺少 `/var/lib/odoo/sessions`，普通 Odoo 用户不能在 root-owned 父目录创建。Docker 测试镜像预创建该目录并设置 Odoo 用户 0700 后，页面 HTTP 200。
- Odoo `logfile=/dev/stdout` 文件 handler 报错，环境入口改用 `logfile=False` 的默认 stdout logging。
- 初次 pip 解析 Odoo `requirements.txt` 中未固定的 `openai` 依赖时反复查询版本；镜像对齐当前可用环境 `openai==2.54.0`，额外模块依赖独立安装。仅调整测试环境 Docker 构建文件。
- Docker Desktop CLI `docker desktop stop` / `start` 已实际执行，Desktop 返回 running 后用 `docker compose up -d odoo` 恢复 Odoo。
- 在两个 Odoo 实例切换验证中，先停止 Docker Odoo，再以前台命令启动本机 Odoo，HTTP 8091 返回 200，Ctrl-C 停止后恢复 Docker Odoo。未同时访问共享 DB/Filestore。
- 曾运行现有 detached `scripts/start-local-odoo.sh`，脚本报告 PID 但之后进程已退出、HTTP 返回 000。未因此修改产品或环境架构；本手册采用已实测可工作的本机前台运行命令，并通过 Ctrl-C 关闭。

## 5. 待补验事项

以下项目保留为 IP-CC-03 L2 待补验，不在本次降低标准或改产品：

1. 在能够满足冻结 Worker 启动边界的 Ubuntu/Linux 环境中验证 Odoo-to-Worker 调用。
2. 通过 Odoo Savepoint 验证 Python 异常时输出回滚、输入保持不变。
3. 验证 Worker 原生时限、父进程超时、容器停止/清理行为及日志状态区分。
4. 在目标 L2 环境确认 memory/CPU/PID cgroup 约束实际生效。
5. 通过 `create_view(result_ref)` 验证合成临时结果集交付。
6. L4 在正式 Ubuntu 部署环境验证。

Docker Desktop 嵌套环境中已观测到 `cannot clone` 与 cgroup 限值未生效，记录后停止研究；outer privileged 仅保留在独立本地 probe profile。

## 6. 运行状态与证据

- 当前状态：Docker Desktop running；容器 `bee-smart-ipcc03-l2-odoo-1` running，HTTP 200；本机 Odoo 8091 stopped。
- [Docker Odoo Development Guide](../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md)
- [L2 环境 README](../../dev-env/ipcc03-l2/README.md)
- [Odoo 数据库/HTTP 健康证据](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt)
- [Odoo Home 截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)
- [Rootless Podman 诊断](../../dev-env/ipcc03-l2/evidence/rootless-probe-diagnosis.txt)
- [Privileged 外层 rootless 内层探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log)
- [Worker IPC/网络/cgroup 日志](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)
- [Odoo 容器内 Podman 失败输出](../../dev-env/ipcc03-l2/evidence/docker-odoo-podman-info.log)
- [Odoo Worker 参数与模块版本只读记录](../../dev-env/ipcc03-l2/evidence/docker-odoo-worker-config.txt)
- [既有 L1 ATR](IP-CC-03-ATR.md) 与 [IHR](IP-CC-03-IHR.md)
