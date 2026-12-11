# PVT-02 Ubuntu 复验环境检查

| 项目 | 结果 |
|---|---|
| 检查日期 | 2026-12-09 |
| 主机 | 授权的 AWS Ubuntu 24.04.5 测试主机，x86_64 |
| 检查范围 | 测试 Odoo、独立 `odoo18e_llm` 数据库、Knowledge Catalog、当前模型配置、Rootless Podman Worker |
| 检查方式 | SSH 只读检查；数据库审计使用只读事务并回滚 |
| 生产数据库 | 未连接；未查询既有 `ginlong` |
| 远端变更 | 无；没有修改代码、配置、数据库或服务 |

## 结论

AWS Ubuntu 环境具备完整测试数据、完整已发布知识 Catalog、GPT-6 Luna Runtime 配置及已通过 IP-CC-03 L2 的 Rootless Podman Worker。**当前尚不能直接执行 Auto + Manual PVT-02：测试环境的 `wd_agent` 仍是 `18.0.1.0.15`，不是当前的 `18.0.1.0.16`。** `.16` 中修复了 Manual Skill checkbox 回调；这正是手工选择 Inbound/Outbound Skill 所需的 UI 变更。远端没有更新该版本，未进行 PVT 复验。

完成重新验证前的最小环境准备建议：经复验授权后，将现有 `.16` 模块源码部署至测试 Odoo addon 路径并升级该测试数据库中的 `wd_agent`；通过临时 SSH 本地端口转发访问 loopback UI，并在提交任务前确认 Manual Skill 可选。Knowledge Catalog、测试业务数据、Rootless Worker 不需要因本次检查而重建或改动。

## 环境核查结果

### Ubuntu、Odoo 与模块版本

| 项目 | 实测值 |
|---|---|
| OS / 架构 | Ubuntu 24.04.5 LTS / x86_64 |
| 系统 Python | 3.12.3 |
| Odoo venv Python | 3.11.18 |
| Odoo 源码 | `/www/wwwroot/odoo18ce/odoo/odoo-bin` |
| 测试 Odoo 配置 | `/home/ubuntu/beesmart-cc03/odoo.conf`（0600；未读取或输出密钥） |
| 测试 addons 路径 | `/home/ubuntu/beesmart-cc03/addons` |
| `wd_agent` 源码 | `/home/ubuntu/beesmart-cc03/addons/wd_agent` |
| 源码版本 / 数据库安装版本 | `18.0.1.0.15` / `installed`，数据库记录的 `latest_version` 为 `18.0.1.0.15` |
| 测试 URL | `http://127.0.0.1:8091/web/login`，远端 HTTP 200 |
| 监听地址 | `127.0.0.1:8091`，仅远端 loopback |
| Runtime 模型 | `gpt-6-luna` |
| API 凭据 | 参数存在；未读取或输出凭据值 |

当前本地 `18.0.1.0.16` 相对 `.15` 的源码差异只有 Manifest 版本和 `wd_agent_action.xml` 中 Manual checkbox 回调使用 `this.onKnowledgeSelectionChange(...)` 的修复；没有修改 Runtime 或 Worker 代码。由于远端未部署 `.16`，不能视为已验证的 `.16` 生产运行环境。

Odoo 监听在远端 `127.0.0.1:8091`，本机 Codex 浏览器不能直接访问该 loopback 地址。后续使用真实浏览器时，应建立临时 SSH 本地端口转发；没有打开公网端口。

### Knowledge Catalog

远端独立 `odoo18e_llm` 测试库中共有 **11** 份启用知识文件；当前版本均为 v1 且状态为 `published`，没有其他 Draft 或历史版本。PVT-02 Auto + Manual Run 实际加载的八份知识，其正文 SHA-256 与该远端 Catalog 对应版本一致。

| Code | 类型 | 当前版本 | 状态 | 正文 SHA-256 |
|---|---|---:|---|---|
| `mapping.contact` | Mapping | 1 | published | `3ca5e5c2d525061f75cf63f27a35a9a992b1262d4d57b9ab5c9ef5fa59b3557b` |
| `mapping.inbound_order` | Mapping | 1 | published | `686417c1e7387b47509e9014c5e651b046e5bee8fb045aa9a9d03a5a8b87d5cf` |
| `mapping.outbound_order` | Mapping | 1 | published | `5b407ff426192b581721ac5de65ad5ec3384bbe19ad4aacee2bb844e3e6e4d41` |
| `mapping.product` | Mapping | 1 | published | `4d1ca255f1b0066a45153e077376a944975535ad192090ed1af465287b7fa0bd` |
| `mapping.project` | Mapping | 1 | published | `712858fc26f9e3cc251cddd0d28a941e867bb674905ed689c956241522daf51f` |
| `mapping.stock` | Mapping | 1 | published | `8648780460f0ffa6c69204bfc4e56271df75a7450b74e35c520e37b62a205df7` |
| `skill.inbound_order` | Skill | 1 | published | `d4ed268d06109d36158eb85942ffdc8e99bf98901ba88e50f94898677338ffb6` |
| `skill.outbound_order` | Skill | 1 | published | `330048025f12d0bcd0c21b049c3d8b4f3ea7c764992090235f586ec74746c81a` |
| `skill.package` | Skill | 1 | published | `cd9d2932e9098d1c252cc34b855378c5c059d26463eb815020ea453c0e6a438f` |
| `skill.project` | Skill | 1 | published | `ff1ce6d7f72a8532106d942804cc928816c06c14dd8657c4143a600e51fc015c` |
| `skill.stock` | Skill | 1 | published | `da523aa20a732ee96204176807863513a335c722db4f2f1b39bfb93f65d36c00` |

技能关联的 Mapping 也存在：Inbound→Inbound Mapping、Outbound→Outbound Mapping、Project→Project Mapping、Stock→Stock Mapping。PVT-02 当前实际 Run 的 Manifest hashes 可见于 [执行摘要](execution-summary.json)。

### 测试业务数据

已确认数据库连接目标为 `odoo18e_llm`，数据库角色为 `odoo18ce`。独立测试库关键模型记录数：

| Model | 记录数 |
|---|---:|
| `product.product` | 3,229 |
| `world.depot.inbound.order` | 1,675 |
| `world.depot.outbound.order` | 3,227 |
| `world.depot.inbound.order.products.pallet` | 7,229 |
| `world.depot.outbound.order.product` | 6,894 |
| `stock.quant` | 301,836 |

只读取记录数，没有读取或核对任何订单、库存或产品业务值。测试 Filestore 目录存在。

### Rootless Podman Worker

| 项目 | 实测值/状态 |
|---|---|
| Podman | 4.9.3 |
| Rootless | `true` |
| cgroup | v2 |
| Odoo Runtime Worker image 配置 | `localhost/wd-agent-worker:18.0.1.0.15` |
| 本机镜像 | 存在，Image ID 前缀 `768293bff265` |
| 既有执行证据 | IP-CC-03 Ubuntu 24 L2：Worker 启动、IPC、网络/文件隔离及 cgroup 资源限制 PASS |

本次只检查配置和镜像存在性，没有重新执行 Worker 探针。可复用报告：[IP-CC-03 Ubuntu 24 远端部署与 L2 验证报告](../../../../../docs/implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)。Worker 实际通过记录针对 `.15` Runtime 与 `.15` Worker image；`.16` 没有修改 Worker 代码，但尚无 `.16` 在该主机上的联调记录。

## 验证边界与复验准备状态

- SSH 只读检查连接的是授权的 Ubuntu 测试主机。PostgreSQL 查询使用 `READ ONLY` 事务并在结束时 rollback；目标仅为 `odoo18e_llm`，没有访问 `ginlong`。
- 没有重启、停止或升级 AWS Odoo 服务；没有修改远端文件、数据库、Catalog、Worker image 或网络配置。
- PVT-02 重试尚未授权，也未提交第二次任务。
- **本次检查结论：PARTIAL。** Catalog、数据、Luna 参数及已通过 L2 的 Worker 可复用；远端仍登记 `wd_agent 18.0.1.0.15`，尚未与当前本地源码 `.16` 一致。

## 后续安排（2026-12-09 更新）

用户指定 PVT-02 复验与 PVT-08 Linux Worker 用户任务统一安排在 AWS Ubuntu。远端正式执行前，先核验代码/模块版本、Knowledge Catalog 版本、测试数据和 Worker 镜像/参数与当前批准版本一致，并通过 SSH 本地端口转发使用真实 UI。上述核验与同步尚未在本次执行中完成；本报告不表示 AWS 环境已达到复验就绪状态，也不记录任何 AWS 远端变更。
