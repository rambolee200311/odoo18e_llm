# IP-CC-03 — Implementation History Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-03 v1.0；L2 执行环境补充见冻结文档第 8.1 节及后续用户指示 |
| 模块 | `wd_agent` |
| 实施版本 | `18.0.1.0.15` |
| 数据库 | Ubuntu L2 使用独立恢复的 `odoo18e_llm` 测试副本；既有 `ginlong` 未修改；无 PostgreSQL 容器 |
| 日期 | 2026-12-08 至 2026-12-09 |
| 状态 | IP-CC-03 L1 PASS、L2 PASS；本 CC 开发及组件集成验证结束；L4 保留 PENDING，转由 IP-CC-04 验收 |

> 状态注记（2026-12-09）：本记录早期执行结果中的 Docker Desktop 嵌套 Podman 及其 cgroup 失败仅代表该本地测试承载环境。Ubuntu 24.04 远端 L2 已通过，当前状态以文末“Ubuntu L2 补充记录”和[远端报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)为准。

## 目标

为现有 Python Worker 增加 Ubuntu/Linux rootless Podman 启动适配，保留 Worker API、JSON Lines IPC、Local Data Workspace、权限和 Savepoint、结果写入及 View Generator。使用 Docker Desktop 内 Ubuntu 24.04 ARM64 完成授权的隔离探针及 Odoo 环境验证。不修改产品架构来迎合外层容器限制。

## 实施内容

1. `local_script_executor.py` 增加 Linux 分支，由非 root Odoo 服务用户直接调用 Podman CLI，使用固定 argv，不使用 shell、Docker Worker 启动、`sudo`、远端 Podman socket、运行时拉取或宿主 Python 回退。
2. Linux Worker 使用预加载本地镜像、Podman 原生执行时限、一次性容器、无网络、只读镜像根文件系统及最小化 Podman 子进程环境。Worker 通过既有 stdin/stdout JSON Lines 与 Odoo 父进程交换数据，不获得 ORM、数据库或 Odoo 配置。
3. 通过 Odoo 系统参数配置 Podman 可执行文件、已加载镜像、容器执行期限及可选 CPU/memory/PID 限额；Podman 拒绝要求的配置时不降级运行。
4. 明确 Worker 结果和容器清理结果的状态边界。Worker 结果完整且停止状态确认后，单独清理失败作为非致命事件记录；无法确认成功退出时保留技术失败，并由外层 Savepoint 回滚输出。
5. 新增 Linux Worker Containerfile，复用 `local_python_worker.py`，以 UID/GID `65532:65532` 启动；文档要求目标环境预先准备并记录本地基础镜像与生成镜像标识。
6. 扩展 L1 测试覆盖启动参数、最小化环境变量、rootless 配置校验、镜像/超时配置、清理异常与执行状态区分；macOS Worker、数据集加工、权限、回滚及 View 集成路径继续由现有套件覆盖。
7. 在 IP-CC-03 第 8 节增加条件式 Docker Desktop Ubuntu 嵌套 L2 方案；L4 仍需在正式 Ubuntu 部署环境确认。
8. 新增可复用 Docker Desktop Ubuntu 部署文件，挂载现有 Odoo 源码、自定义模块、宿主 Odoo 配置与 Filestore；无 PostgreSQL 服务，不创建、复制、导出或导入数据库。
9. 运行前通过 `podman image exists` 检查已配置镜像；镜像缺失时返回 `script_worker_image_unavailable`，不尝试拉取。

## 复用组件

- `local_python_worker.py`：现有脚本入口与 JSON Lines 协议。
- `WdAgentLocalScriptExecutor.execute()`：Run/用户/TTL 校验、Result Ref 范围、ORM 分页与分批写入、Savepoint 回滚及 Runtime 日志。
- `wd.agent.result.set` / `wd.agent.result.row`：现有 Local Data Workspace。
- `create_view(result_ref)`：现有原生 List View 和 Window Action 交付路径。
- 原 macOS `sandbox-exec` 启动路径保持不变。

## 产品代码交付

- `wd_agent/models/local_script_executor.py`
- `wd_agent/tests/test_local_script_executor.py`
- `wd_agent/tools/linux-worker/Containerfile`
- `wd_agent/tools/linux-worker/README.md`
- `wd_agent/__manifest__.py`（`18.0.1.0.15`）
- `docs/design/IP-CC-03-Ubuntu-Linux-Python-Worker-Adaptation-v1.0.md`

本次追加的 Docker Odoo `sessions` 目录所有权和标准 stdout 日志调整只在 `BeeSmart Agent/dev-env/ipcc03-l2/` 测试环境文件中，不改产品模块、宿主配置或 Worker 架构。

## 执行结果与限制

- L1：`wd_agent 18.0.1.0.15` 已通过现有 Odoo UI 升级。自动化套件 57 项启动，1 项既有 ACL 用例因缺少 `base.user_demo` 按用例跳过，0 失败、0 错误，进程退出码 0；摘要见 [ATR](IP-CC-03-ATR.md)。
- Red Hat 方案的隔离探针：初次不带 privileged 的外层 Docker 运行以退出码 126 失败，错误为 `crun: mount 'proc' to 'proc': Operation not permitted`。按用户明确授权，仅为隔离测试的 `podman-probe` 和 `worker-test` 外层容器启用 `privileged: true`；普通用户 UID 501 内的 rootless Podman 4.9.3 随后成功运行 BusyBox，内层 UID 为 65532。Docker Odoo 服务保持非 privileged。Red Hat 方法来源：[How to use Podman inside of a container](https://www.redhat.com/en/blog/podman-inside-container)。
- Worker 探针：现有 Containerfile 成功构建；静态合成数据 IPC 的五个 RPC 完成，`script_completed`、Worker UID 65532 和无网络检查通过。传入 memory/cpu/pids 限值后，Worker 内对应 cgroup 文件仍为 `max`、`max 100000`、`max`；测试脚本因此退出 1。未继续研究 capability/seccomp 最小配置或增加 cgroup 绕行适配。
- Docker Odoo：Ubuntu 24.04 ARM64 / Python 3.11.18 已运行，`127.0.0.1:8070/web/login` HTTP 200；真实浏览器打开 `127.0.0.1:8070/odoo` 后显示 Odoo Home 和应用菜单。Docker Odoo Shell 在只读事务执行 `SELECT current_database(), current_user` 并回滚，结果为 `odoo18e_llm / odoo`。复用源码、自定义模块、既有宿主 `odoo.conf` 和原 Filestore；Compose 仅显示 Odoo 默认服务，不包含 PostgreSQL。
- Docker Odoo 启动中首次 HTTP 500 的具体原因是 `/var/lib/odoo/sessions` 不存在，普通服务用户不能在 root-owned 父目录下创建。只在测试镜像中预建该目录并设 Odoo 用户 0700 后，HTTP 200。另将测试入口 `logfile` 设为 `False`，避免把 `/dev/stdout` 当作需重新打开的文件。
- Docker Odoo 运行前已停止本机 8091 Odoo；目前 Docker Odoo 运行中，本机 8091 保持停止，避免同时访问同一数据库/Filestore。数据库未复制/新建，无模块升级；明确执行的 DB shell 查询是只读，未改业务记录。
- Docker Odoo 容器内 `podman info` 实测返回 `cannot clone: Operation not permitted`；数据库中的 `wd_agent.worker_image` 参数未设置。未从 Odoo Runtime 调用 Worker、未向 Worker 传业务数据、未写入 Local Data Workspace 或创建 `create_view(result_ref)`。真实 LLM、PVT、L3/L4 均未执行。Worker cgroup 失败且 Odoo-to-Worker 集成未通过，IP-CC-03 不能宣称整体 L2 或 CC 已通过/关闭。

## 证据

- [初次非 privileged 探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-probe.log)
- [按用户授权的 Red Hat 方案探针日志](../../dev-env/ipcc03-l2/evidence/rootless-podman-privileged-probe.log)
- [Worker IPC、网络隔离与 cgroup 实测](../../dev-env/ipcc03-l2/evidence/worker-l2-probe.log)
- [探针诊断与范围说明](../../dev-env/ipcc03-l2/evidence/rootless-probe-diagnosis.txt)
- [Docker Odoo 健康检查](../../dev-env/ipcc03-l2/evidence/docker-odoo-health.txt)
- [Docker Odoo Home 页面截图](../../dev-env/ipcc03-l2/evidence/docker-odoo-home.png)
- [Docker L2 可复用环境说明](../../dev-env/ipcc03-l2/README.md)


## 2026-12-09 Ubuntu L2 补充记录

在授权的 Ubuntu 24.04.5 x86_64 测试主机上，用独立 Odoo 配置和 `odoo18e_llm` 测试恢复副本完成了真实 Odoo Runtime → rootless Podman Worker → Local Data Workspace → View Generator 的合成数据集成验证。`wd_agent` 版本为 `18.0.1.0.15`。结果覆盖 IPC、隔离、cgroup 实效、异常回滚、父进程 SIGKILL 后 Podman 原生超时、清理失败时保留完整结果等。测试实例 8091 HTTP 200；原有 8069/`ginlong` 未修改。转储文件已清除，无 Worker 容器遗留。

此前 Docker Desktop 嵌套环境的 cgroup 不生效仍是该本地承载环境的历史结果；本次 Ubuntu 主机的 cgroup 实际值满足测试设置。L4 仍为 PENDING。完整事实及日志位置见 [Ubuntu 24 远端部署与 L2 验证报告](IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。
