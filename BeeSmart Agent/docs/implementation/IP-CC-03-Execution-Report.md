# IP-CC-03 — Execution Report

## 结论

IP-CC-03 v1.0 的 Linux rootless Podman 适配已完成代码实现、Odoo 模块升级和本机 L1 自动化验证。`wd_agent` 版本为 `18.0.1.0.15`。用户提出的 Docker Desktop 嵌套 Ubuntu L2 方案已补入 CC 文档，但当前电脑没有 Docker Desktop、Docker CLI 或 Podman CLI，故最小 Podman 探针无法启动，L2 未完成；IP-CC-03 不能宣称整体验收通过或关闭。

## 实际变更

- `local_script_executor.py`：增加 Ubuntu/Linux rootless Podman 启动路径、受限配置、原生超时、无网络/只读运行参数、最小化子进程环境以及执行状态和清理状态区分。原 macOS 路径与业务数据处理链路保留。
- `tools/linux-worker/Containerfile` 和 `README.md`：提供现有 Python Worker 的最小 Linux 镜像定义及管理员准备说明。
- `test_local_script_executor.py`：新增 Linux 命令、环境、配置和退出/清理边界的组件测试。
- Linux 启动前执行本地 `podman image exists`，预加载镜像缺失时返回明确技术错误且不拉取镜像。
- `__manifest__.py`：提升到 `18.0.1.0.15`。
- IP-CC-03 文档：补充条件式 Docker Desktop Ubuntu 嵌套 L2 环境方案，并明确 Docker 只承载测试环境，产品 Worker 仍由 Podman 启动；测试数据库限用本地测试库备份/副本，L4 仍需正式 Ubuntu 环境。

## 验证结果

- Python 编译与 `git diff --check`：通过。
- Odoo Apps UI 模块升级：执行完成；shell 只读核对安装版本和最新版本均为 `18.0.1.0.15`。
- `wd_agent` L1 自动化：57 项启动，1 项既有 ACL 测试跳过，0 项失败、0 项测试错误，进程退出码 0。
- 现有 macOS Worker 的端到端组件测试仍覆盖临时结果集读取、脚本加工、结果写入和原生 List View 生成；此项不是 Linux L2 证据。
- L2 rootless Podman 探针：未执行。本机无 Docker CLI、Docker Desktop 和 Podman CLI。没有构建或启动嵌套 Ubuntu 环境，没有复制测试数据库。
- 未连接生产环境，未调用 LLM，未执行 PVT、L3 或 L4。

## 限制及后续条件

1. 需要 Docker Desktop 或可用 Ubuntu rootless Podman 集成主机，方可执行 L2。按用户指定，Docker Desktop 路径必须先通过非 root 用户的最小 Podman 运行探针；只有探针通过后，才准备完整 Odoo/PostgreSQL 环境及本地测试数据库备份/副本。
2. 即便嵌套环境 L2 通过，也不验证正式 Ubuntu systemd 服务配置、生产 cgroup 委派及 L4 部署条件。L4 仍留在正式 Ubuntu 环境完成。
3. 未知主机上的 memory/PID/CPU 配额没有设置生产数值，也没有宣称实际生效。配置的 optional Podman limits 若被目标主机拒绝，会使执行失败，不会静默降级。

## 相关证据

- [实施历史](IP-CC-03-IHR.md)
- [验收与测试记录](IP-CC-03-ATR.md)
- [L1 与环境核查摘要](evidence/IP-CC-03-test-summary.txt)
- [wd_agent 模块升级界面](evidence/IP-CC-03-module-upgraded.png)
