---
name: beesmart-agent-offline-release
description: Build, verify, install, upgrade, and document BeeSmart Agent Linux offline releases using this repository's existing packaging and deployment tools.
---

# BeeSmart Agent 离线发布

在 BeeSmart Agent 产品版本发布、离线安装包制作、部署手册更新、安装器维护或 Ubuntu 安装/升级验收时使用本 Skill。优先复用下列仓库资产；不要另建打包、安装、差异检测或回滚机制。

## 工程资产

- 构建入口：[prepare.sh](../../../deployment/prepare.sh) 委托给 [deployment_tool.py](../../../deployment/deployment_tool.py)。包内容和目标版本来自 [deployment.conf](../../../deployment/deployment.conf)。
- 安装器和检查器：[install.sh](../../../deployment/install.sh)、[detect.sh](../../../deployment/detect.sh)、[verify.sh](../../../deployment/verify.sh)、[rollback.sh](../../../deployment/rollback.sh)。按实际参数以 `--help`、对应部署手册和脚本为准。
- 依赖输入：[requirements-python312.txt](../../../deployment/requirements-python312.txt)、[requirements-python312-constraints.txt](../../../deployment/requirements-python312-constraints.txt)、[system-packages.txt](../../../deployment/system-packages.txt)。Worker 配置与 OCI 构建输入也在 `deployment/`。
- 产品部署步骤：[BeeSmart-Agent-Deployment-Guide.md](../../../docs/product/BeeSmart-Agent-Deployment-Guide.md)；发布构建说明：[README.md](../../../deployment/README.md)。主验收记录：[BeeSmart-Agent-Offline-Package-Acceptance-2026-12-18.md](../../../deployment/BeeSmart-Agent-Offline-Package-Acceptance-2026-12-18.md)；早期基线验收：[Offline-Package-Final-Acceptance-Report-2026-12-15.md](../../../deployment/Offline-Package-Final-Acceptance-Report-2026-12-15.md)。
- 已验收重打包基包为 [18.0.1.0.49 离线包](../../../deployment/dist/BeeSmart-Agent-18.0.1.0.49-linux-amd64-offline-cc-sec-01-20261218.tar.gz)，SHA256 `53bb2fe5de8041d961da54ec8c9ec8f4ef97dbc312157ba33e86ba79ae13e807`。当前离线交付包为 [18.0.1.0.51](../../../deployment/dist/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz)，SHA256 `9f198b4b11a92c8644d1a61cad4f715985013fe066ce54e0bbf15ff4c0605816`；Ubuntu `.50 → .51` 验收见 [本版报告](../../../deployment/BeeSmart-Agent-Offline-Package-Acceptance-18.0.1.0.51-2026-12-18.md)。`.50`（SHA256 `1315890aa9fed507ff416eac549f8b7ee25febaa9ec3f227c9fe2a1311fec869`）仅为隔离升级前置版本，不是正式交付包。
- `.51` 发布清单：[BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS](../../../deployment/BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS)。每个新版本都要确认并更新相应的版本清单和验收记录。

开始前检查当前工作树、目标版本、已有包及报告；不要覆盖用户或其他任务已有的变更。版本、哈希和基包均要从 manifest、发布清单及包内校验信息交叉确认，不凭文件名或 `dist/` 中“最新”文件猜测。

## 构建发布包

1. 先确定版本号以及上一份**已验收且兼容**的基包。本次准备过程中发生过基包误选；最终验收记录只保留纠正后的 `.49` 正式包，未记下误选包的文件名和 SHA256，因此不要补猜。防止复发：从正式验收清单锁定 `.49` 文件及其哈希，再从包内 manifest 核对版本；旧 `.41` 历史包和 `.50` 测试包都不是当前正式基包。每次都记录基包文件名、版本、SHA256 和来源验收报告。
2. 同步检查 `wd_agent/__manifest__.py`、`deployment.conf`、源码版本信息、包版本清单及发布文档。更改模块版本但未同步构建配置会导致包版本不一致；构建后必须复核包内识别到的版本。
3. 只在 Python 依赖清单、系统包、Worker 构建输入/镜像兼容性均未变化时使用已验证包快速重打包，例如：

   ```sh
   cd "BeeSmart Agent/deployment"
   ./prepare.sh --repack --include-deployment-tools \
     --base-package dist/<已验收基包>.tar.gz \
     --output dist/<新版本包名>.tar.gz \
     --source-commit <commit> --source-dirty-state <clean或dirty>
   ```

   重打包器会校验兼容输入和复用制品哈希；拒绝重打包或任何依赖/Worker 输入变化时，使用现有完整构建模式 `./prepare.sh --build`，不要绕过检查或临时联网补包。
4. 检查源码差异、版本、模块清单、依赖清单、Worker 镜像、包内来源信息及 SHA256 覆盖。确认未变化的 `.deb`、Wheel 和 Worker 文件与基包逐项相同；生成并验证新包 SHA256。测试包与正式包分开命名，测试包不得混进正式校验清单。

## Ubuntu 安装与升级验收

系统级验收目标为用户提供的 Ubuntu 主机 `3.79.7.8`。用实际 SSH 访问条件连接。先只读盘点 OS、服务、数据库、Odoo 路径及端口，写明隔离边界；优先复用任务明确授权的现有隔离测试库、配置、addons 和数据路径。不得新建数据库或测试环境，除非用户针对该任务明确授权；不得触碰既有业务库、服务或数据。Docker/单元测试可用于快速检查，不能替代目标 Ubuntu 安装验收。

按 [部署手册](../../../docs/product/BeeSmart-Agent-Deployment-Guide.md) 和包内安装器完成校验、`detect.sh` 预检及计划审阅。首次安装用 `install.sh`；升级先审阅 `install.sh --upgrade` 计划。默认执行 `install.sh --upgrade --apply` 并创建完整备份；任务明确要求无备份时，可执行 `install.sh --upgrade --skip-backup --apply`，沿用既有目标确认流程。计划和日志必须明确完整备份已跳过、脚本回滚不受支持及需外部恢复。命令选项和备份行为以当前包内安装器为准，不要向确认提示管道输入文本。

至少核验：

- 新旧模块版本、兼容性、源码树哈希和实际变更文件；只对计划标为变化的模块、依赖或 Worker 执行更新。
- 未变化的系统包、Python 锁定依赖、Worker 镜像、配置及其他组件应在计划和日志中明确跳过；模块升级后确认 Odoo 模块版本。
- 完整备份模式下，备份已创建且可定位；显式跳过备份时，日志/报告记录跳过状态及不支持脚本回滚。核验配置、数据库哨兵、用户权限及关键业务数据保持；安装器没有未计划地重启 Odoo/Nginx。按部署手册由验收人员控制需要的临时测试实例启停。
- 使用包内 `verify.sh`，检查 Odoo 登录、Worker 探针及安装后状态。再次对同一版本运行 `--upgrade`，应报告无变化，不新建升级备份、不写入组件、不重启服务。
- 记录实际更新/跳过项、逐阶段耗时、命令、人工确认/操作、异常修复、测试未覆盖路径及回滚证据。验收数据库与历史失败证据按报告策略保留或清理。

本项目曾因 Python 临时 venv 通过 `.pth` 暴露重复发行包，导致版本盘点误把旧副本识别为待更新依赖。现有工具按 `sys.path` 优先级选取实际导入的发行包版本。审阅计划时若同一依赖仍被重复升级，先核查真实导入路径与盘点实现，再修正并回归安装器；不要因此重装全部 Wheel 或改变业务模块依赖。

## 手册、发布与边界

- 部署手册始终以离线包为正式主路径：包获取与 SHA 校验、解包、预检、差异审阅、确认安装/升级、部署后检查、备份和回滚。手工逐项装依赖只作为开发调试或故障排查补充。更新时核对命令和参数确实存在于当前 `install.sh` / `deployment_tool.py`，并同步包名、版本、哈希及报告引用。
- 发布前对照源码版本、安装器版本/哈希、包内 manifest、正式 SHA 清单、依赖/Worker 清单、部署手册、验收报告和 GitHub 目标提交/制品逐项核对。只提交本次授权的文件；未经本次明确授权，不推送、不创建 GitHub Release、不部署生产。版本验收通过不等于生产发布批准。
- 报告明确区分目标 Ubuntu 已验证、仅本地自动化验证和未验证项目。不要把 Docker 结果写成 Ubuntu 系统级通过，也不要把隔离测试数据库结果推广为生产数据验收。

详细命令、固定环境值及历史证据以链接的部署手册、README 和验收报告为准；本 Skill 不复制整份操作手册，也不授权生产变更。
