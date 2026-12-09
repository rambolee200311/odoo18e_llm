# IP-CC-03 Docker Linux 集成环境部署报告

日期：2026-12-08
状态：Docker Odoo 环境已运行并连通现有数据库；Podman/Worker 探针已有部分通过，cgroup 限制未生效，完整 L2 尚未通过。

## 环境与数据边界

| 项目 | 实测 |
|---|---|
| Docker Desktop / Engine | 4.101.0 / 29.10.1 Linux ARM64 |
| Docker Compose | 5.8.1 |
| 容器系统 | Ubuntu 24.04 ARM64 |
| Python | CPython 3.11.18 |
| Odoo 容器架构 | aarch64 |
| 默认 Compose 服务 | 仅 `odoo`，无 PostgreSQL 服务 |
| Odoo 地址 | `http://127.0.0.1:8070` |
| 数据库 | 宿主现有 `odoo18e_llm`，直接连接；无创建或复制 |

Docker 复用仓库 Odoo 源码、自定义模块、宿主 `odoo.conf` 和原 Filestore。宿主配置及源码只读挂载，容器入口从只读配置派生 runtime config，仅改数据库主机地址为 `host.docker.internal`、容器目录、监听地址/端口、日志输出和 `max_cron_threads=0`。密码未输出，也未另存于 Docker 环境目录。

启动前已停止本地 Odoo 8091，避免同一数据库和 Filestore 被两个 Odoo 实例并行使用。当前 Docker Odoo 在 8070 运行，本地 Odoo 8091 保持停止。

Docker Odoo 容器内通过 Odoo Shell 执行只读事务：

```text
DOCKER_ODOO_READONLY_DB_PROBE=PASS database=odoo18e_llm user=odoo
```

操作为 `SET TRANSACTION READ ONLY`、`SELECT current_database(), current_user`，随后 rollback。HTTP `/web/login` 返回 200。Codex 内置浏览器实际读取 `/odoo`，标题 `Home`，显示 Odoo 应用菜单。没有执行模块升级、创建数据库、复制数据库或修改业务记录。详情见 [Docker Odoo 健康证据](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt) 和 [截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)。

## 启动时问题及处理

1. 首次网页请求返回 HTTP 500：`PermissionError: /var/lib/odoo/sessions`。原因是普通 Odoo 用户不能在 root-owned 数据目录下创建缺失子目录。Dockerfile 现在预建由 Odoo 用户拥有、权限 0700 的 sessions 子目录。之后 HTTP 200、真实 UI 可用。
2. `logfile=/dev/stdout` 触发 Odoo 文件日志 handler 错误并回退 stdout。入口现设 `logfile=False`，使用 Odoo 的默认 stdout logging。没有修改宿主 `odoo.conf`。
3. Odoo requirements 的 `openai` 未固定，pip 曾尝试广泛解析。Docker build 按宿主已工作的 OpenAI SDK 版本加 `openai==2.54.0` constraint；额外模块依赖另装，并固定实际工作环境中依赖约束所需版本。上述均属于本地 Docker 镜像依赖适配，不改产品源码或系统包。

## Podman 探针

依据 [Red Hat 官方文章](https://www.redhat.com/en/blog/podman-inside-container)，仅在隔离的本地 `probe` / `worker-test` Compose profile 服务启用 outer Docker privileged；普通外层 Podman 用户 UID 501 执行 inner rootless Podman。探针外层不挂业务数据、数据库配置或 Filestore，也不执行模型脚本。Odoo service 保持非 privileged；此设置不进入生产方案。

- 首次非 privileged outer 容器：实际 Podman run 以退出码 126 失败，`crun mount 'proc' ... Operation not permitted`。
- 用户授权外层 privileged 后：Ubuntu 24.04 ARM64、Podman 4.9.3、crun 1.14.1、cgroup v2/cgroupfs；Podman 报告 rootless=true，BusyBox 内层以 UID 65532 成功启动，探针退出码 0。
- Worker static probe：现有 Worker Containerfile 构建成功，五项 JSONL IPC 操作完成，Worker UID 65532，`network_blocked=true`。`--memory=256m`、`--cpus=0.5`、`--pids-limit=32` 传入后，内层读到 `memory.max=max`、`cpu.max=max 100000`、`pids.max=max`。资源限制未生效，wrapper 以退出码 1 报告；没有继续扩大 macOS/Docker cgroup 适配。

根因现象及逐项证据见 [探针诊断](../../dev-env/ipcc03-l2/evidence/rootless-probe-diagnosis.txt)、[授权后的 rootless Podman 原始日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log) 和 [Worker 探针原始日志](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)。

## 文件

- `../../dev-env/ipcc03-l2/Dockerfile`
- `../../dev-env/ipcc03-l2/compose.yaml`
- `../../dev-env/ipcc03-l2/requirements-custom.txt`
- `../../dev-env/ipcc03-l2/scripts/`
- [可复用操作说明](../../dev-env/ipcc03-l2/README.md)
- `../../dev-env/ipcc03-l2/evidence/`（本机忽略，不保存 DB 凭据或业务记录）

## 未完成项

- Worker 的启动、IPC、UID 和网络隔离通过；memory/CPU/PID cgroup 强制执行失败。
- 非 privileged Docker Odoo 内执行 `podman info` 实测返回 `cannot clone: Operation not permitted`，DB 中 `wd_agent.worker_image` 未配置。未从 Docker Odoo Runtime 调用 Linux Worker，未运行 Odoo ORM 临时结果集写入及 `create_view(result_ref)` 集成验证。
- 未调用真实 LLM，未执行 PVT、L3 用户任务或正式 Ubuntu L4 验收。
- IP-CC-03 L2 仅部分完成，不能据此关闭 CC。当前可复用的 Docker Odoo 服务保持运行。
