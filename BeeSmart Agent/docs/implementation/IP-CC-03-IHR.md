# IP-CC-03 — Implementation History Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-03 v1.0；L2 执行环境补充见冻结文档第 8.1 节 |
| 模块 | `wd_agent` |
| 实施版本 | `18.0.1.0.15` |
| 数据库 | `odoo18e_llm`（本机现有测试数据库，仅用于模块升级与自动化测试） |
| 日期 | 2026-12-08 |
| 状态 | L1 已通过；L2 因本机没有 Docker Desktop/Podman 环境而未执行，IP-CC-03 尚未验收关闭 |

## 目标

为现有 Python Worker 增加 Ubuntu/Linux rootless Podman 启动适配，保留 Worker API、JSON Lines IPC、Local Data Workspace、权限和 Savepoint、结果写入及 View Generator。按用户最新指示，L2 优先尝试 Docker Desktop 内的 Ubuntu 嵌套环境，但必须先通过真实 rootless Podman 最小探针；不修改产品架构来迎合外层测试容器限制。

## 实施内容

1. `local_script_executor.py` 增加 Linux 分支：由非 root Odoo 服务用户直接调用本地 Podman CLI，采用固定 argv，不使用 shell、Docker Worker 启动、`sudo`、远端 Podman socket、运行时镜像拉取或宿主 Python 回退。
2. Linux Worker 使用预先准备的本地镜像、Podman 原生执行时限、一次性容器、无网络、只读镜像根文件系统及最小化 Podman 子进程环境。Worker 仍通过既有 stdin/stdout JSON Lines 与 Odoo 父进程交换数据，不获得 ORM、数据库或 Odoo 配置。
3. 通过 Odoo 系统参数配置 Podman 可执行文件、已加载镜像、容器执行期限及可选 CPU/memory/PID 限额。可选资源限制仅在目标环境核实后配置；Podman 拒绝配置时不降级运行。
4. 明确 Worker 执行结果和容器清理结果的状态边界。只有结果完整且容器停止状态得到确认后，才允许将单独清理失败作为非致命事件记录；无法确认 Worker 成功退出时保留技术失败并由外层 Savepoint 回滚输出。
5. 新增 Linux Worker Containerfile，复用现有 `local_python_worker.py`，以 UID/GID `65532:65532` 启动。镜像构建说明要求目标环境预先准备并记录本地基础镜像及生成镜像标识。
6. 扩展 L1 测试：启动参数、最小化环境变量、rootless 配置校验、镜像/超时配置、清理异常与执行状态区分。原 macOS Worker、数据集加工、权限、回滚及 View 集成路径继续由现有套件覆盖。
7. 按用户要求调整 IP-CC-03 第 8 节，增加条件式 Docker Desktop Ubuntu 嵌套 L2 方案；L4 仍要求正式 Ubuntu 部署环境。
8. 在运行前使用 `podman image exists` 检查已配置镜像，缺失时返回 `script_worker_image_unavailable`，不尝试拉取。

## 复用组件

- `local_python_worker.py`：原脚本入口与 JSON Lines 协议。
- `WdAgentLocalScriptExecutor.execute()`：Run/用户/TTL 校验、Result Ref 范围、ORM 分页与分批写入、Savepoint 回滚及 Runtime 日志。
- `wd.agent.result.set` / `wd.agent.result.row`：现有 Local Data Workspace。
- `create_view(result_ref)`：现有原生 List View 和 Window Action 交付路径。
- 原 macOS `sandbox-exec` 启动路径保持不变。

## 交付文件

- `wd_agent/models/local_script_executor.py`
- `wd_agent/tests/test_local_script_executor.py`
- `wd_agent/tools/linux-worker/Containerfile`
- `wd_agent/tools/linux-worker/README.md`
- `wd_agent/__manifest__.py`（版本提升至 `18.0.1.0.15`）
- `docs/design/IP-CC-03-Ubuntu-Linux-Python-Worker-Adaptation-v1.0.md`（L2 环境补充）
- `docs/implementation/IP-CC-03-ATR.md`
- `docs/implementation/IP-CC-03-Execution-Report.md`
- `docs/implementation/evidence/IP-CC-03-test-summary.txt`

## 当前结果与未完成项

- `wd_agent 18.0.1.0.15` 已通过现有 Odoo UI 执行模块升级；数据库 shell 只读核对状态和已安装版本均为 `18.0.1.0.15`。
- 本机 `wd_agent` 自动化套件 L1 最终执行退出码为 0；共启动 57 项测试，1 项既有 ACL 测试因数据库没有 `base.user_demo` 按用例跳过；0 项测试失败、0 项测试错误。首次运行的一处新增测试 mock 目标错误已修正，并以完整套件重新验证。
- 当前执行宿主为 macOS；Docker CLI、Podman CLI 和 `/Applications/Docker.app` 均不可用。因此未运行 rootless Podman 最小探针、未构建 Linux Worker 镜像、未搭建嵌套 Ubuntu/Odoo/PostgreSQL 环境，也未从测试库备份恢复副本。
- 未连接生产环境，未创建或导入任何生产数据副本。没有执行模型任务、PVT、L3 或 L4。
- L2 仍待 Docker Desktop 可用且最小 rootless Podman 探针通过后执行；若探针失败，不为测试容器扩大产品代码。
