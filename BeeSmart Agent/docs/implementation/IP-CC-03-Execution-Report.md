# IP-CC-03 — Execution Report

原 Docker Desktop 执行日期：2026-12-08；Ubuntu L2 补验日期：2026-12-09。
最新结论：用户于 2026-12-09 正式验收并关闭 IP-CC-03；L1 PASS、Ubuntu 24.04 rootless Podman L2 PASS，L4 保留 PENDING。下文原 Docker Desktop 结果作为该环境的历史证据保留；Ubuntu 最新报告见 [远端部署与 L2 验证报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。

> 范围说明：以下既有执行章节记载 2026-12-08 的 Docker Desktop 嵌套测试。该环境的 cgroup/Worker 限制结果仍保留，但不代表 2026-12-09 Ubuntu 24.04 远端 L2 结果；最新验收结论见本文末尾和[远端部署报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。

## 本轮执行范围

按用户要求先验证 [Red Hat 的 Podman-in-container 方案](https://www.redhat.com/en/blog/podman-inside-container)，再验证 Ubuntu 24.04 中现有 Worker 的启动、IPC、网络隔离和 cgroup 限制；随后独立部署 Docker Odoo，使用原有 `odoo18e_llm` 数据库及 Filestore。探针没有连接数据库或装载业务目录，没有执行模型生成脚本。本轮未调用真实 LLM，未做 PVT。

## Red Hat 官方模式探针

初始非 privileged 外层 Docker 尝试时，Podman rootless 信息与 BusyBox 拉取正常，但 `podman run --rm --pull=never --network=none --user=65532:65532 ...` 退出码 126，crun 报错：

```text
mount 'proc' to 'proc': Operation not permitted: OCI permission denied
```

用户随后明确批准仅在本地隔离探针的外层 Docker 使用 privileged。仅 Compose `probe` 与 `worker-test` 两个探针服务启用该设置；内层 Podman 仍是非 root UID 501、报告 `rootless=true`。BusyBox 在内层启动成功并以 UID 65532 运行，`ROOTLESS_PODMAN_PROBE=PASS`。Odoo 服务没有 privileged 模式、capability 或额外 seccomp 配置。未继续逐项研究 capability/seccomp 最小化配置，未把 privileged 写入产品或生产部署方案。

探针只挂载 Podman named volume；worker-test 另以只读挂载现有 Worker 工具代码。未挂载 Odoo 源代码、业务数据目录、配置、Filestore 或数据库。

## Worker 验证

| 能力 | 结果 | 证据 |
|---|---|---|
| 现有 Worker Containerfile 构建 | 通过 | `worker-l2-probe.log` |
| Worker 非 root UID 65532 | 通过 | RPC 输出 |
| JSON Lines IPC 五项操作 | 通过；`script_completed`, `rpc_count=5` | RPC：schema、page、start、write、finish |
| 外网阻断 | 通过；Worker 返回 `network_blocked=true` | 内层 `--network=none` |
| memory 限制 | 未生效；`memory.max=max` | 期望 `268435456` |
| CPU 限制 | 未生效；`cpu.max=max 100000` | 期望 `50000 100000` |
| PID 限制 | 未生效；`pids.max=max` | 期望 `32` |

Worker 脚本本身正常执行并退出 0。外层 wrapper 因 cgroup 资源断言不符合预期退出 1。此为 Docker Desktop 嵌套 rootless 环境的实测限制；没有为满足测试而改 Worker 或新增平台适配。

## Docker Odoo 部署和真实 UI 核验

- 使用 Ubuntu 24.04 ARM64 + Python 3.11.18 镜像，复用现有 Odoo 源码、自定义模块、只读宿主 `odoo.conf`、原 Filestore，并直接连接宿主 PostgreSQL `odoo18e_llm`。
- Compose 默认服务列表只有 `odoo`；没有 PostgreSQL 容器。`odoo` 服务保持非 privileged。
- 启动 Docker Odoo 前检查 `127.0.0.1:8091` 已停止，避免与 Docker Odoo 同时访问相同 DB/Filestore。Docker Odoo 目前运行在 `127.0.0.1:8070`；本机 Odoo 8091 保持停止。
- 容器内 Odoo Shell 执行 `SET TRANSACTION READ ONLY`，查询 `current_database(), current_user`，得到 `odoo18e_llm / odoo` 并 rollback。没有模块升级或业务记录更改。
- HTTP `GET /web/login` 返回 200。使用 Codex 真实浏览器读取 `http://127.0.0.1:8070/odoo`，title 为 `Home`，应用菜单正常显示。
- 首次 HTTP 500 原因：镜像缺少 `/var/lib/odoo/sessions` 且父目录为 root 所有。镜像现在预建 Odoo 用户所有、模式 `0700` 的 sessions 目录。另把测试环境入口 `logfile` 设为 `False`，避免把 `/dev/stdout` 交给不可重开的文件日志处理器。修复后 DB 只读查询及 UI HTTP 200 通过。

### 环境文件变更

- `Dockerfile`：Python/Odoo Ubuntu 镜像、依赖安装约束和可写 Odoo session 目录。
- `requirements-custom.txt`：按当前可工作的本机 venv 固定 `openai`、`anyio`、`pydantic` 等 addon 依赖，并允许 MCP 的 `idna` 版本满足当前 httpx2 依赖。
- `scripts/odoo-entrypoint.sh`：在容器中转换配置，数据库仍是 `odoo18e_llm`、端口 5555 及既有凭据；只改容器地址、路径、日志输出和 cron worker 数。
- `compose.yaml`：默认只有 Odoo 服务；探针 privileged 作用域限于 `probe` / `worker-test` profile。
- `evidence/`：保存 rootless 初次失败/授权后成功、Worker 结果、DB/HTTP/UI 证据；不含密码或业务记录。

未更改 `odoo.conf`、数据库网络设置、业务源码、`wd_agent` 产品模块、Worker 隔离架构、Prompt、Mapping、Skill 或 Tool Schema。没有创建/复制数据库，也没有 PostgreSQL 容器。

## IP-CC-03 当前验收状态

L1 自动化及模块升级通过。Docker Podman rootless 最小运行探针在用户授权的 outer-privileged 隔离容器下通过。Worker 启动、IPC、UID 与网络隔离通过，但 memory/CPU/PID cgroup 限制不符合要求。Docker Odoo 容器能连接现有 DB 并展示真实 UI。

实际 Odoo service 保持非 privileged。在该容器内执行 `/usr/bin/podman info` 返回 `cannot clone: Operation not permitted`；`wd_agent.worker_image` 系统参数当前未配置。隔离 Worker probe 的外层 privileged 成功结果不能作为 Odoo-to-Worker 集成通过的证据。

完整 Odoo-to-Worker 结果集操作、`create_view(result_ref)`、异常/超时/父进程终止/清理故障测试没有执行；这些需要从 Odoo 对数据库和结果集执行后续集成写入，且超出本次限定探针范围。由于 cgroup 限制未通过且完整集成未执行，不能宣称 IP-CC-03 L2 或 CC 整体验收通过。正式 Ubuntu L4 仍未执行。

## 证据清单

- [IHR](IP-CC-03-IHR.md)
- [ATR](IP-CC-03-ATR.md)
- [环境部署报告](IP-CC-03-Docker-Integration-Environment-Report.md)
- [复用环境说明](../../dev-env/ipcc03-l2/README.md)
- [rootless Podman 方案诊断](../../dev-env/ipcc03-l2/evidence/rootless-probe-diagnosis.txt)
- [privileged 外层/rootless 内层探针](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log)
- [Worker 启动、IPC、网络和 cgroup 结果](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)
- [Docker Odoo 数据库和服务核验](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt)
- [Docker Odoo Home 页面截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)


## 2026-12-09 Ubuntu 24.04 远端部署与 L2 补验

在经授权的 Ubuntu 24.04.5 x86_64 测试主机上，以独立配置、数据库副本和 Filestore 部署 Odoo 18 CE 测试实例，端口 8091；既有 `ginlong`/8069 服务保持未改。使用 rootless Podman 4.9.3 实际运行现有 Worker，完成合成结果集分页读取、IPC、输出写入、隔离、cgroup、异常回滚、独立容器时限以及清理失败时的结果保留验证。

Odoo 自动测试日志记录 `wd_agent: 12 tests 7.64s 315 queries`，并记录 `0 failed, 0 error(s) of 10 tests`；摘要计数存在差异，按原日志如实保留。测试日志另有旧业务模型缺表及字段参数告警，但 Registry 加载、Worker 测试和 HTTP 服务均成功；详见归档报告中的兼容性说明。

测试转储文件已在用户批准后删除；最终没有残留 Worker 容器。Ubuntu 测试实例 8091 与既有 8069 均返回 HTTP 200，按用户要求保留测试服务运行。SSH 命令已结束。完整部署、测试方法、L2 证据、版本来源、日志位置及 L4 限制见 [IP-CC-03 Ubuntu 24 远端部署与 L2 验证报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。
