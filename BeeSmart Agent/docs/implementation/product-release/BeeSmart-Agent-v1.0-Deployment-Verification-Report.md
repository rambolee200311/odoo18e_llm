# BeeSmart Agent v1.0 — Deployment Verification Report

| 属性 | 内容 |
|---|---|
| 状态 | 完成，提交用户评审 |
| 日期 | 2026-12-14 |
| 产品 | BeeSmart Agent |
| 验证候选 | `wd_agent 18.0.1.0.40`；Git commit `e3b1d7e`，branch `codex/beesmart-v1rc-deployment` |
| 实际 Odoo | `18.0+e-20250619`（Enterprise）；Odoo 18 CE 尚未验证 |
| 范围 | 首次安装与知识初始化、`.39` 到 `.40` 升级、DB/Filestore 备份恢复、实际 Python 依赖核实、SRS/TDD/架构索引术语修订 |
| 架构治理文件 | 未修改 |
| 真实模型任务 | 未执行 |

## 1. 执行结论

在既有本地 Docker Odoo 18 环境内使用三个新建隔离数据库和独立临时 Filestore，完成全新安装、`post_init_hook` 初始化、模块升级以及 PostgreSQL 与 Filestore 配对备份恢复。没有对 `odoo18e_llm` 业务数据库、原 Filestore 或 8069 业务实例执行写操作。验证结束后清理临时数据库和容器。

全新安装问题已由 Odoo 原生 `post_init_hook(env)` 修复。Hook 只调用模块原有 `_migrate_static_knowledge()`，不建立新的导入引擎。Odoo Shell/ORM 读取确认新库包含 11 个 Mapping/Skill 目录文档，每个均有已发布版本。已有 `.39` 模块升级到 `.40` 后，11 项目录保留。

数据库与 Filestore 恢复验证通过：在新库创建 16,431 bytes 私有附件，备份并恢复配对文件后，Odoo ORM 从恢复库读取的附件内容 SHA-256 与备份前相同。该结果只证明本地 Docker/Enterprise Profile 的操作路径；不代表 Odoo CE、生产拓扑、备份加密或灾备指标已获验证。

## 2. 隔离环境与依赖基线

| 项目 | 实际值 |
|---|---|
| Docker Engine / Compose | 29.10.1 / 5.8.1 |
| Odoo | `18.0+e-20250619`，Enterprise build |
| Odoo 镜像 ID | `sha256:1c21378dd044abdae12c5cca8bc4f18d9a7bca0923bc69ff2f04b897bf2506d9` |
| 容器 OS / 架构 | Ubuntu 24.04.5 LTS / aarch64 |
| Python | 3.11.18 |
| PostgreSQL Server | 16.14 |
| pg_dump / pg_restore | PostgreSQL 16.14 |
| wd_agent 直接 Python 依赖 | `openai==2.54.0` |
| onlyoffice_odoo Connector 依赖 | `PyJWT==2.15.1`；Connector addon 版本 5.3.0 |
| 完整 Python 环境 | 100 项 `pip freeze --all` 已归档；SHA-256 `52a2164519b050973f58af5c27d62296b7ea8e4d39707592a05fd7f86079e6a3` |

完整包清单见 [本地 Docker Python freeze](evidence/BeeSmart-Agent-v1.0-local-docker-python-freeze.txt)。这是包括 Odoo 与其它 addon 的整套运行 Profile 快照，不是经过裁剪的 BeeSmart Agent 生产依赖包。产品 addon 没有独立 `requirements`/lock 文件。当前优先目标 Odoo 18 CE 没有在此次验证使用；不能把 Enterprise 结果转述为 CE 已验证。

源码所在 monorepo 原始 HEAD 为 `76e0fd3c86bd`；部署验证运行时通过工作区 bind mount 加载 `.40` 候选源码。验证后已将候选源码与文档提交为 `e3b1d7e`（branch `codex/beesmart-v1rc-deployment`），供用户评审；该提交不是正式 Release tag 或最终发布版本。

## 3. 首次安装与 Knowledge Catalog 初始化

### 3.1 实施变更

- manifest 版本从 `18.0.1.0.39` 提升到 `18.0.1.0.40`，注册 `post_init_hook`。
- `wd_agent/__init__.py` 导入 Hook；新 `wd_agent/hooks.py` 接收 Odoo `env`，调用现有 `_migrate_static_knowledge()` 并记录导入、跳过和冲突计数。
- 原静态 Markdown 文件、Importer、升级 migration 均继续使用；未新增知识来源、引擎、运行时限制或其他组件。
- 自动化测试直接调用 Hook 两次，核对 11 个预期目录项均有发布版本，第二次调用未创建重复 Knowledge Version。

### 3.2 执行结果

在本地 Docker Odoo Enterprise 18 环境以 `-d bs_v1_fresh_20261214 -i wd_agent --test-enable --test-tags /wd_agent:TestWdAgentKnowledgeCatalog --stop-after-init` 安装。临时 Filestore 单独绑定到对应数据库名。Odoo 成功安装，包括 `onlyoffice_odoo 5.3.0` 依赖。

Odoo Shell 在安装后读取数据库记录：

- `wd_agent`：`18.0.1.0.40`，状态 `installed`。
- Knowledge Document：11；均有已发布版本；Knowledge Version：11。
- 目录：6 个 Mapping（contact、inbound_order、outbound_order、product、project、stock）及 5 个 Skill（inbound_order、outbound_order、package、project、stock）。

### 3.3 定向自动化计数记录

全新安装时运行 `TestWdAgentKnowledgeCatalog`，Odoo 结果行显示 `0 failed, 0 error(s) of 14 tests`。同一输出中的模块统计行显示 `16 tests`，与结果摘要计数不一致；源码中该测试类有 14 个测试方法。本报告保留两行原始计数，不推断其差异原因。Hook 幂等检查在此运行中通过；未另外重跑已通过测试。

## 4. 已有 Odoo 环境升级

在同一 Odoo 18 Enterprise Profile 建立隔离升级库 `bs_v1_upgrade_20261214`：

1. 从 monorepo 基线 `76e0fd3c86bd` 取出 `wd_agent 18.0.1.0.39` 源码快照，在新隔离库安装旧版模块。
2. 通过原有静态知识导入逻辑建立该旧库的 11 项现存知识目录基线，以模拟已经安装并有公开 Catalog 的实例。
3. 使用当前 `.40` 工作区源码执行 Odoo `-u wd_agent --stop-after-init`。
4. 通过 Odoo Shell 核对模块和目录。

结果：升级退出成功；`wd_agent` 为 `18.0.1.0.40/installed`；11 个目录代码和文档都保留。此次升级未再次执行 `post_init_hook`。这是 Odoo Enterprise 单一 Profile、空白测试业务库上的模块升级验证，不代表生产数据量、CE 或历史 migration 的全部组合均已验证。

## 5. 数据库与 Filestore 备份恢复

### 5.1 执行步骤

1. 使用全新安装隔离库，启动只连接该库的临时 Odoo 容器，仅绑定 `127.0.0.1` 验证端口。
2. 经 Odoo XML-RPC 创建非公开 `ir.attachment`，其模型关联为 `res.company(1)`。附件大小 16,431 bytes，`store_fname` 为 `4d/4d255ac5111cbb65e460b2376d64182bda3d830d`。
3. 停止该临时 Odoo 容器。对 PostgreSQL 16.14 数据库创建 custom-format `pg_dump`，并复制该 DB 对应 Filestore。
4. 使用 `createdb --template=template0 --owner=odoo` 新建恢复库；使用 `pg_restore --no-owner --role=odoo` 恢复数据库；将配对 Filestore 复制到恢复库自己的 data-dir 目录。
5. 启动只连接恢复库的 Odoo 容器，经 XML-RPC/ORM 读取模块、Catalog 和私有附件 `datas` 并对附件内容计算 SHA-256。

### 5.2 结果

| 项目 | 结果 |
|---|---|
| 数据库 dump | 2,288,590 bytes；SHA-256 `92a8155834fe7a3cfae47598a8bbaf46f7e5165b57619b1ca9da8e0e174a49af` |
| Filestore 副本 | 64 files，748,879 bytes |
| `pg_restore` | exit code 0 |
| 恢复后模块 | `wd_agent 18.0.1.0.40/installed` |
| 恢复后 Knowledge | 11 个文档 |
| 附件内容 | 16,431 bytes；恢复前后 SHA-256 均为 `6b8156f48903ebc542141d40e1970ade3d1126975350255cd98cd438e728c1ef` |
| 最终结论 | `DATABASE_AND_FILESTORE_VERIFICATION=PASS` |

演练证明数据库记录和 Filestore 必须配对恢复，且 Odoo 可从恢复副本重新读取真实附件内容。没有验证生产保留策略、异地复制、静态加密、RPO/RTO 或大型库恢复性能。

## 6. 术语与边界同步

SRS v1.0、TDD v1.0 和架构索引现在统一使用五项产品架构责任域：Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API。ORM、Conversation/Responses、Workspace、Worker、Hosted CI 和附件交付继续作为技术执行机制描述，四份核心架构治理文件保持原样。

Data Access 明确负责在 Agent Object Read 与当前 Odoo ACL/Record Rules 交集内发现和读取数据；正式业务数据变更通过明确注册且受控的 Business API，不开放通用 ORM CRUD。ONLYOFFICE 集成只提供私有 Office 附件只读预览，不编辑或回写源附件。

## 7. 未验证项及执行中偏差

- 优先目标 Odoo 18 CE 未验证。本轮使用的 Odoo build 为 Enterprise `18.0+e-20250619`。
- 本轮没有真实模型调用；OpenAI API Key、模型路由、Hosted CI、价格和预算的业务调用配置未验收。
- ONLYOFFICE Docs Server 在线只读预览未连接或验证；本轮只确认其 Odoo addon 依赖可参与 clean install。
- Linux Worker、Provider 文件传递、浏览器 UI/资产、产品用户操作和开发扩展手册可执行性不在本轮验证。
- 一次经 Compose entrypoint 启动 Odoo Shell 的命令返回 `odoo-bin server` / `unrecognized parameters: 'shell'`；该 wrapper 会先放入 `-c`，命令模式因此被作为 server 参数解析。没有数据库写入。之后使用现有容器中直接的 `odoo-bin shell -c ... -d <isolated_db>` 完成只读/夹具操作。
- 受限执行环境中的第一次宿主 XML-RPC 连接无法访问本地端口；获准的本地宿主访问重试成功。容器 HTTP 和产品运行均无故障证据。
- 临时 DB 删除均成功。首次最终清理核验命令未指定 PostgreSQL maintenance database，`psql` 返回 `FATAL: database "odoo" does not exist`；随后明确使用 `-d postgres` 查询，确认三个验证 DB 均不存在。
- 自动化结果计数 14/16 不一致按 §3.3 保留；不得据此推断测试失败或隐藏两项结果。

## 8. 临时资源清理与交付状态

完成报告核对后，临时数据库、三个验证容器、附件夹具、Filestore 副本及 dump 文件按本次授权清理；本地长期保留的只有源代码、文档和 Python freeze 证据。现有 Odoo 共享容器继续运行，原业务库与 Filestore 未改动。

部署手册、依赖清单、发布计划与验收计划已据此更新。当前 `.40` 的本地候选 commit `e3b1d7e` 供评审，不是正式发布，也未推送远端。用户确认本阶段交付后，再进入普通用户、知识管理、管理员和开发扩展手册编制。
