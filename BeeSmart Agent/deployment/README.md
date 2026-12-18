# BeeSmart Agent 离线发布与安装包

## 当前正式离线交付包

- 版本：`wd_agent 18.0.1.0.51`
- 文件：[`dist/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz`](dist/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz)
- 大小：94,362,623 bytes
- SHA256：`9f198b4b11a92c8644d1a61cad4f715985013fe066ce54e0bbf15ff4c0605816`
- 正式基包：[18.0.1.0.49 离线包](dist/BeeSmart-Agent-18.0.1.0.49-linux-amd64-offline-cc-sec-01-20261218.tar.gz)，SHA256 `53bb2fe5de8041d961da54ec8c9ec8f4ef97dbc312157ba33e86ba79ae13e807`。
- 内容：Agent 源码、16 个 CPython 3.12 Wheel、94 个 Ubuntu 24.04 amd64 `.deb`、Rootless Worker OCI 镜像、安装/预检/验证/回滚脚本及包内校验清单。
- Worker 镜像继续使用 `localhost/wd-agent-worker:18.0.1.0.41`。

正式包摘要见 [`BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS`](BeeSmart-Agent-Offline-Release-18.0.1.0.51-2026-12-18.SHA256SUMS)。Ubuntu `.50 → .51` 隔离升级记录见 [`BeeSmart-Agent-Offline-Package-Acceptance-18.0.1.0.51-2026-12-18.md`](BeeSmart-Agent-Offline-Package-Acceptance-18.0.1.0.51-2026-12-18.md)。`.50` 仅为隔离升级前置版本，不是正式交付包。

本版以 `.49` 已验收基包重打包，来源提交 `c94ffca`，构建耗时 2.589 秒。构建命令：

```sh
./prepare.sh --repack --include-deployment-tools \
  --base-package dist/BeeSmart-Agent-18.0.1.0.49-linux-amd64-offline-cc-sec-01-20261218.tar.gz \
  --output dist/BeeSmart-Agent-18.0.1.0.51-linux-amd64-offline-cc-sec-01-20261218.tar.gz \
  --source-commit c94ffca --source-dirty-state clean
```

## 最小差异测试版本

`wd_agent 18.0.1.0.50` 是仅供本次隔离升级验收的测试版本，不作为生产部署包。它只修改一处 Python 注释及模块版本标识；源码比较确认其他模块文件相同。测试包：

- `dist/BeeSmart-Agent-18.0.1.0.50-linux-amd64-offline-minimal-diff-test-20261218.tar.gz`
- SHA256：`1315890aa9fed507ff416eac549f8b7ee25febaa9ec3f227c9fe2a1311fec869`
- 大小：94,359,946 bytes

`.50` 包复用了 `.49` 的全部 94 个 Debian 包、16 个 Wheel 和 Worker 镜像归档。它还包含升级差异检查修正：当 Python 环境通过 `.pth` 同时暴露多个同名发行包时，按实际导入路径优先级比较版本，避免把基础环境的旧副本误判为待升级依赖。

## 构建方式

本次沿用现有快速重打包机制，不重新下载或重建依赖和 Worker：

```sh
./prepare.sh --repack --include-deployment-tools \
  --base-package dist/BeeSmart-Agent-18.0.1.0.49-linux-amd64-offline-cc-sec-01-20261218.tar.gz \
  --output dist/BeeSmart-Agent-18.0.1.0.50-linux-amd64-offline-minimal-diff-test-20261218.tar.gz \
  --source-commit 6ea939c --source-dirty-state dirty
```

重打包器检查目标模块版本、依赖清单、Worker 构建上下文及 OCI 镜像，并重新生成包内来源、版本和 SHA256 信息。系统包、Wheel 或 Worker 输入发生变化时，不得使用快速重打包规避兼容性验证。

## 安装和升级

目标主机使用 `.51` 正式离线包，并按[产品部署手册](../docs/product/BeeSmart-Agent-Deployment-Guide.md)操作：

- 首次安装：`./install.sh` 审阅计划，然后 `./install.sh --apply`。
- 默认升级：`./install.sh --upgrade` 审阅差异，然后 `./install.sh --upgrade --apply`，执行完整备份。
- 显式跳过备份：`./install.sh --upgrade --skip-backup --apply`。跳过完整备份并写入小型状态标记；失败时脚本回滚不受支持，须从外部实例镜像及其数据库/Filestore 卷恢复。仍只更新差异组件。
- 无变化升级：安装器报告 `UPGRADE_RESULT=NO_CHANGES`，不创建备份、不要求重启。

安装器只使用包内离线依赖，不接管 Odoo/Nginx 服务；实际有变更时，由管理员通过既有宝塔流程停止/启动目标 Odoo。

## 验收边界

`.49 → .50` 的历史验收见 `BeeSmart-Agent-Offline-Package-Acceptance-2026-12-18.md`。`.50 → .51` 已在 Ubuntu 上的既有隔离测试库完成差异升级、显式跳过备份、同版本无变化及部署后检查；结果和回滚限制见本版验收记录。该记录不构成生产验收或生产部署批准。

测试没有调用真实 LLM，也没有访问生产数据库或改变既有 Odoo 服务。`.50` 不构成发布包；`.51` 的 Ubuntu 隔离验收通过也不等同于生产部署批准。
