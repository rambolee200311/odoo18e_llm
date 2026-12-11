# AWS Ubuntu PVT-02 / PVT-08 环境准备报告

更新时间：2026-12-09（Asia/Shanghai）  
状态：**环境核验完成；PVT-02 Auto + Manual 已提交一次并以技术失败结束；PVT-08 未执行。**

## 结论

已通过 SSH Agent 连接用户指定的 AWS Ubuntu 测试主机，并将独立测试 Odoo 的 `wd_agent` 从 `18.0.1.0.15` 对齐至本地 `18.0.1.0.16`。`odoo18e_llm` 模块升级成功，测试服务已恢复并返回 HTTP 200。Knowledge Catalog、测试业务数据、GPT-6 Luna 配置及 Rootless Podman Worker 均与已有验收基线一致。

本报告主体记录此前完成的环境准备。其后用户授权提交 PVT-02 Auto + Manual，已在 AWS 真实 Agent UI 中提交一次；任务未完成，详细证据见 [PVT-02 AWS Run-02 报告](../PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-02/report.md)。PVT-08 未执行，IP-CC-03 L4 仍为 PENDING。

## 目标与边界

| 项目 | 实测值 |
|---|---|
| 主机 | `ip-172-31-37-109`，Ubuntu 24.04.5 LTS / x86_64 |
| Odoo 源码 | `/www/wwwroot/odoo18ce/odoo/odoo-bin` |
| Odoo Python | `/www/wwwroot/odoo18ce/venv/bin/python`，Python 3.11.18 |
| 测试配置 | `/home/ubuntu/beesmart-cc03/odoo.conf`（权限 0600；未读取或输出凭据值） |
| 测试数据库 | `odoo18e_llm`，PostgreSQL `127.0.0.1:5555`，角色 `odoo18ce` |
| 测试 addons | `/home/ubuntu/beesmart-cc03/addons` |
| 测试 Odoo | 仅绑定 `127.0.0.1:8091`；`/web/login` 返回 HTTP 200 |
| 测试 Filestore | `/home/ubuntu/beesmart-cc03/data` |

本次只操作 `odoo18e_llm` 对应的测试实例。另一进程监听 `8069`；本次没有访问其 HTTP 服务、连接其数据库或修改该实例。没有创建或复制数据库，没有执行 sudo。

## 产品代码对齐

本地 `.16` 相对 `.15` 仅包含 Manifest 版本变更和此前已经修复的 Manual Knowledge checkbox 回调；Runtime、ORM、Local Data Workspace 和 Worker 源码未变。

| 文件 | 本地 `.16` SHA-256 | AWS 测试 addons SHA-256 |
|---|---|---|
| `wd_agent/__manifest__.py` | `7466a26508195314dabbf0c1ef021b8e28df03a46a2d2608e1441a2bc420b9e7` | 一致 |
| `wd_agent/static/src/xml/wd_agent_action.xml` | `d27a0cfad182d45839f30db71431f7df3b6f44f6fa3d0bae9c4de08da9dad8e6` | 一致 |

远端 Odoo Registry 检查结果：`wd_agent` 状态 `installed`，数据库 `latest_version` 为 `18.0.1.0.16`。模块升级命令退出码为 0，日志显示 `Modules loaded` 和 `Registry loaded`。

升级日志 `/home/ubuntu/beesmart-cc03/wd-agent-18.0.1.0.16-upgrade.log` 另有 `column.filter.field.info`、`world.depot.stocktake.result` 和 `world.depot.stocktake.order` 的 “Model has no table” 错误行。它们是本次升级启动时观察到的其他模型日志；升级仍以退出码 0 完成。随后常驻测试 Odoo 启动日志 `/home/ubuntu/beesmart-cc03/service.log` 显示模块及 Registry 加载完成，没有 ERROR/CRITICAL/Traceback，测试登录页返回 HTTP 200。以上日志项原样记录，不把它们归因为 `wd_agent`。

已将远端旧版两个文件备份至：

`/home/ubuntu/beesmart-cc03/upgrade-backups/wd_agent-18.0.1.0.15/`

## Knowledge、模型及数据核验

- Runtime 模型参数：`gpt-6-luna`。
- OpenAI API 凭据配置存在；仅检查布尔状态，没有输出凭据值。
- Catalog 有 11 份启用、已发布的 v1 知识文档（6 Mapping、5 Skill）。每份 `content_sha256` 均与本地 Mapping/Skill 文件 SHA-256 一致。
- 数据数量通过 Odoo ORM `search_count` 查询，使用 `active_test=False`；没有读取或核对业务字段和值。

| Odoo 模型 | 记录数 |
|---|---:|
| `product.product` | 3,229 |
| `world.depot.inbound.order` | 1,675 |
| `world.depot.outbound.order` | 3,227 |
| `world.depot.inbound.order.products.pallet` | 7,229 |
| `world.depot.outbound.order.product` | 6,894 |
| `stock.quant` | 301,836 |

完整知识哈希和先前的 Catalog 基线见 [PVT-02 Ubuntu 复验环境检查](../PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual/revalidation-environment-check.md)；本次只读重查确认同一组知识版本及哈希。

## Python Worker 核验

本次没有调用 Worker 或执行脚本；只检查当前主机配置及既有已验收镜像。

| 项目 | 当前值 |
|---|---|
| Podman | 4.9.3，`rootless=true`，cgroup v2 |
| Podman 可执行文件 | `/usr/bin/podman` |
| Worker 镜像标签 | `localhost/wd-agent-worker:18.0.1.0.15` |
| Worker Image ID | `768293bff2657572f4d4b946ceaeed28c00c1a1c32c1266b3fa4c15e52f3044c` |
| 单次执行超时 | 60 秒 |
| 内存限制 | 256m |
| CPU 限制 | 1.0 |
| PID 限制 | 64 |

Worker 镜像和 `.16` Runtime 之间没有 Worker 源码改动；该镜像此前已通过 IP-CC-03 L2。**本次未重新运行 Worker 联调**，PVT-08 的真实任务仍需按冻结验收契约验证完整链路。

## 本次操作和验证记录

以下命令均在用户授权的测试主机范围内执行；密码、API Key 和私钥内容未进入命令或报告。

1. 使用 `ssh -o BatchMode=yes ubuntu@3.79.7.8` 连接测试主机；只读确认源文件、测试 Odoo PID、端口及目标配置。
2. 将本地两个 `.16` 文件通过 `scp` 暂存到远端 `/tmp/`，逐项核验 SHA-256 与本地一致。
3. 仅向测试 Odoo 原进程 PID `155092` 发 `TERM`，确认 `8091` 端口释放；备份原 `.15` 两个文件后安装 `.16` 两个文件。另一 Odoo 实例未停止。
4. 在测试库升级模块：

   ```sh
   env PYTHONPATH=/home/ubuntu/beesmart-cc03/python-lib \
     /www/wwwroot/odoo18ce/venv/bin/python \
     /www/wwwroot/odoo18ce/odoo/odoo-bin \
     -c /home/ubuntu/beesmart-cc03/odoo.conf \
     -d odoo18e_llm -u wd_agent --stop-after-init \
     --logfile=/home/ubuntu/beesmart-cc03/wd-agent-18.0.1.0.16-upgrade.log
   ```

   执行结果：退出码 0；模块和 Registry 加载完成。

5. 按原测试实例配置恢复常驻 Odoo：

   ```sh
   nohup env PYTHONPATH=/home/ubuntu/beesmart-cc03/python-lib \
     /www/wwwroot/odoo18ce/venv/bin/python \
     /www/wwwroot/odoo18ce/odoo/odoo-bin \
     -c /home/ubuntu/beesmart-cc03/odoo.conf \
     --logfile=/home/ubuntu/beesmart-cc03/service.log \
     </dev/null >/dev/null 2>&1 &
   ```

   执行结果：`127.0.0.1:8091` 恢复监听，`/web/login` HTTP 200。

6. 通过 Odoo Shell 的 `BEGIN READ ONLY` 事务核对已安装模块版本、Luna 参数、11 份知识版本/哈希、ORM 记录数及 Worker 参数；完成后 rollback。
7. 核对 Podman 版本、rootless 和 cgroup 模式及 Worker Image ID。移除了本轮 `/tmp/` 暂存文件，保留 `.15` 回滚文件和升级日志。

## 当前准备状态与后续

| 验收项 | 状态 |
|---|---|
| AWS 测试主机可由当前 Thread 非交互 SSH 访问 | PASS |
| 测试 Odoo 源码与数据库模块版本 `.16` 一致 | PASS |
| Mapping/Skill Catalog 与本地正文哈希一致 | PASS |
| GPT-6 Luna 与测试业务数据可用 | PASS（配置和数量核验；未发模型请求、未核对业务值） |
| Rootless Podman 与既有 Worker 镜像配置 | PASS（配置/镜像核验；未启动 Worker） |
| PVT-02 Auto + Manual 复验 | 已提交一次；技术失败/任务 INCOMPLETE，见 Run-02 报告 |
| PVT-08 Linux Worker 用户任务 | NOT RUN；本轮只选择并执行了 PVT-02 |
| IP-CC-03 L4 | PENDING |

本报告中的环境检查只证明测试环境准备状态，不代表业务结果正确性或 IP-CC-04 整体验收；PVT-02 实际 Run 的结果见上方后续任务执行状态。

## 后续任务执行状态（2026-12-09）

PVT-02 Auto + Manual 已在此环境提交一次。模型任务运行 55.301 秒，7 次 Responses、13 次 Function Calling；因缺少 `serial_number` 数据库列后事务持续中止，未创建 List View。此 Run 的逐次证据与分类见 [独立报告](../PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-02/report.md)。本次不重试，PVT-08 未提交。
