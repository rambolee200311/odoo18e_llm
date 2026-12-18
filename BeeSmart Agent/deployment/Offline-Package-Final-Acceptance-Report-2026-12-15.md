# BeeSmart Agent 离线安装包最终验收报告

日期：2026-12-15（Asia/Shanghai）  
模块：`wd_agent 18.0.1.0.41`  
范围：部署工具修正、离线包构建、AWS 隔离环境首次安装、升级、运行验证和回滚。未连接或操作生产服务器，未修改防火墙、Security Group、Zgate 或其他 Odoo 实例。

## 验收结论

**最终离线包在隔离测试环境通过首次安装、同版本升级、运行验证及回滚。** 检查器确认包内摘要有效，Worker 以 `www` Rootless Podman 运行，Odoo Local Script Executor 能调用 Worker。系统依赖和 Python Wheelhouse 均从包内提供；验证期间未发起模型请求。

## 最终安装包

- 文件：[BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-final-r3-20261215.tar.gz](dist/BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-final-r3-20261215.tar.gz)
- SHA256：`b282c2914f331cf55ddfa3796fa208d670fa2a539dfaa5b791e9e6dbfdb6cf36`
- 大小：约 90 MiB；包含 `wd_agent 18.0.1.0.41`、16 个 CPython 3.12 Wheel、94 个 Ubuntu 24.04 amd64 `.deb`、Linux amd64 Worker Image 及 detect/install/verify/rollback 工具。
- 快速重打包使用 `--repack --include-deployment-tools`，耗时 **2.591 秒**。基础包与最终包的 111 个 Deb、Wheel、Worker Image 文件 SHA256 完全相同。
- 包内 `version.json` 记录来源提交 `1bab8a2db10a5505dd1c3221ad6475e3294a66d4`，构建工作树为修改状态；这是可追溯验收包，不是干净 Git Tag 发布物。

## 环境及影响范围

- AWS 隔离测试主机：Ubuntu 24.04.5 LTS、amd64；测试 Odoo 使用复制的 `/www/wwwroot/odoo-18.0`、Python 3.12.3 venv、数据库 `bsa_deploy_validation_20261215` 和临时 HTTP/gevent 端口 18069/18072。
- 测试目标用户为 `www`/UID 1001。安装时脚本按确认计划启用 linger 并启动现有 `user@1001` 会话；回滚恢复了安装前 linger 关闭、会话停止的状态。
- 既有 `odoo18ce` 和 `beesmart-cc03` Odoo 进程在验证前后均存活；既有 8069 监听仍在。临时测试 Odoo 使用独立配置和端口，回滚后已停止。
- 测试数据库回滚到安装前状态，保留 `base` 与 `onlyoffice_odoo`，不含 `wd_agent`。测试 venv、依赖和主机级共享系统包保留，符合安装器不盲目卸载共享依赖的规则。

## 验证结果

| 项目 | 结果 | 实际证据 |
|---|---|---|
| 本地定向测试 | PASS，29/29 | `py_compile` 通过；`test_deployment_tool.py` 29 项通过。覆盖包预检、离线 APT 模拟、www 会话配置/回滚、进程识别、Worker 备份和 `--repack`。 |
| `detect.sh` | PASS | 生产基线要求的 94 个系统包版本全部匹配；APT 离线模拟为 `NOT_REQUIRED`；首次安装前识别到 `www` 会话可在确认后配置；最终输出 `DEPLOYMENT_PREFLIGHT=READY`。 |
| 最终包完整性 | PASS | AWS 主机 SHA256 与本地文件一致；`verify.sh` 报告 `package_checksums: PASS`。 |
| 首次安装 | PASS | 最终 r3 包在隔离数据库从未安装状态执行；按计划配置 www 用户会话、导入并探测 Worker、安装 `wd_agent 18.0.1.0.41`。安装前备份完整。 |
| 同版本升级 | PASS | 计划显示 `module_action: upgrade`；已存在 Worker 镜像成功写入安装备份，Wheel 锁定依赖无需变更，模块升级完成。 |
| Odoo 运行及 Worker 调用 | PASS | `/web/login` 返回 HTTP 200；`verify.sh` 检查模块、OnlyOffice Connector、Python 3.12.3、Podman 4.9.3、Rootless amd64 镜像及资源参数；现有 Local Script Executor 调用 Worker 成功，耗时 2.019 秒。 |
| 首装回滚 | PASS | 第二次逐字确认后恢复数据库、Filestore、配置和源码；移除本次导入的 Worker 镜像；撤销本次新增的 www linger/user-session 设置。最终数据库没有 `wd_agent`，测试 Worker 镜像不存在，`/opt/beesmart-agent/addons/wd_agent` 已恢复为不存在。 |
| 现有实例隔离 | PASS | 验证前后 `odoo18ce` 与 `beesmart-cc03` 进程仍运行，8069 仍监听；没有操作其数据库或配置。 |
| Nginx 站点修改 | 未在 AWS 验收 | 隔离测试配置将 `nginx_edit=false`，没有编辑或重载既有 Nginx 站点。Nginx 修改函数的范围及幂等性由 29 项定向测试覆盖；本轮未运行目标站点的 `nginx -t`。 |
| Provider / 真实模型 | 未调用 | 测试库未配置 API Key、Base URL、Model ID；没有 Responses API 调用或模型费用。 |

## 部署调用链路

1. `detect.sh` 校验发行包摘要、Ubuntu/amd64 基线、系统包版本、禁用下载的 APT 模拟、目标 Odoo Python、`www` subuid/subgid 与 Rootless Podman 会话状态。
2. `install.sh --apply` 展示完整计划并要求管理员输入数据库确认串。安装前记录数据库、Filestore、Odoo/Nginx 配置、模块源码、Python freeze、Worker 镜像及 www 会话状态。
3. 缺失 Linux 依赖只从包内 `.deb` 安装，并使用 `apt-get --no-download`；Python 依赖只从包内 Wheelhouse 安装并使用 `pip --no-index`；Worker 从包内 OCI 归档导入，协议检查禁用容器网络。
4. 安装器调用目标 Python 3.12.3 的 Odoo CLI 安装或升级模块。安装器不接管 Odoo/Nginx 进程。
5. 在隔离测试运行中，Odoo 由 `www` 以生产要求的 `HOME`、`XDG_RUNTIME_DIR` 和 user bus 环境启动；验证器从精确的 Odoo Python 进程读取这些值，再通过现有 Local Script Executor 调用 Worker。
6. `rollback.sh` 在 Odoo 停止后按管理员分别确认回滚和数据库恢复，恢复部署前状态；共享 OS/Python 依赖不自动卸载。

## 问题与处理记录

1. `runuser` 子进程最初因 PATH 不含 `/usr/sbin` 无法启动；工具改为使用解析出的绝对路径。
2. 后续测试发现 `www` 子进程继承了管理员 SSH 工作目录 `/home/ubuntu`；工具改为从 `/` 启动服务用户命令。
3. 首次运行验证把 root 的 `runuser` 包装进程误认为 Odoo；进程识别现在仅接受目标配置对应的 Odoo Python 进程，并新增定向用例。
4. 首次升级验证发现 www 无权把已有 Worker 镜像直接写入 root 私有备份目录。工具改为先写入仅 www 可访问的临时目录，再由安装器移入私有备份并设为 `0600`。新增单元测试；最终包上的升级和回滚均通过。

这些失败均保留在执行历史中；最终结果以本报告中的 r3 包验收为准。

## 验收边界

- 测试机未运行宝塔面板，因此 Worker 验收使用手工启动的隔离 Odoo 进程，并验证了与生产配置一致的用户身份和运行环境；未验证宝塔自身保存启动环境变量的 UI 操作。生产 Odoo 仍按既有宝塔管理方式运行，部署工具不创建或接管 Odoo 服务。
- 测试服务器上已有系统包版本与离线清单完全一致，故本轮 AWS 安装没有安装 `.deb`。断网环境的 `.deb` 安装及 APT 修复阶段已在此前隔离容器验证中通过，详见[历史测试报告](Offline-Package-Test-Report-2026-12-15.md)。
- 本轮不操作正式服务器，不变更任何生产网络策略，也不构成正式生产安装批准。
