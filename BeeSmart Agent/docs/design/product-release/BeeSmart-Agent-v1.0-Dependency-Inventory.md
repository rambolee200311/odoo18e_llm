# BeeSmart Agent v1.0 依赖清单

| 属性 | 内容 |
|---|---|
| 状态 | 本地 Docker 部署验证完成；RC 候选待用户评审 |
| 日期 | 2026-12-14 |
| 当前 module version | 18.0.1.0.40 |
| 版本说明 | 部署验证候选；不等于最终 Release Candidate 标记或正式版本 |
| 验证报告 | [BeeSmart Agent v1.0 Deployment Verification Report](../../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md) |
| 依赖快照 | [本地 Docker Python 3.11 完整 pip freeze](../../implementation/product-release/evidence/BeeSmart-Agent-v1.0-local-docker-python-freeze.txt) |
| 关联文档 | [Deployment Guide](../../product/BeeSmart-Agent-Deployment-Guide.md)、[Release Plan](BeeSmart-Agent-v1.0-Release-Plan-v0.1-Draft.md)、[本地 Docker Profile](../../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md)、[Ubuntu Linux L2 Report](../../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md) |

## 1. 依赖状态标记

- **源码确认**：manifest、import、配置或运行代码直接表明依赖关系。
- **环境验证**：在指定版本/环境运行过；不外推到其它组合。
- **条件依赖**：只在启用相应执行路径或产品集成功能时需要。
- **开发/测试依赖**：用于当前开发镜像或测试夹具，不自动计入生产模块运行依赖。
- **待核实**：当前材料没有可靠的精确版本或干净环境实测证据。

## 2. 源码与模块清单

主产品 addon 为 BeeSmart Agent/wd_agent，Odoo 技术模块名是 wd_agent。部署验证候选 manifest version 为 18.0.1.0.40，且标记为 application/installable。下表是当前源码目录职责清单，不代表各目录是独立 Odoo addon。

| 源码位置 | 职责 | 发布处理 |
|---|---|---|
| models/ | Thread/Message、Runtime、Knowledge Catalog、Object/API Access、结果集、Usage Ledger、Pricing、Analytics/Budget 等 ORM 服务。 | 随 wd_agent 一起安装；迁移副作用按源模块版本核查。 |
| controllers/ | Thread/API 请求、Action 安全及 ONLYOFFICE 附件预览上下文。 | 依赖 Odoo web 和 onlyoffice_odoo；按路由权限及目标预览服务确认。 |
| security/ | Odoo ACL、Record Rules 和数据文件。 | 安装后核查模型/菜单权限；不意味着初始化业务模型 Agent Read grant。 |
| views/、data/ | 后端菜单、窗体、列表、Analytics、Settings 和 view generator Cron。 | 从 manifest data 加载；菜单/资产需在 RC 新装与升级中核对。 |
| static/src/ | OWL/JS/XML/SCSS Web Client 与前端单元用例。 | 由 Odoo backend assets 加载；不得只凭源码断言浏览器 bundle 已正常。 |
| mappings/、skills/ | 随模块源码保存的静态 Markdown 知识源。 | 首次安装由原生 post_init_hook 调用既有 `_migrate_static_knowledge()` 导入；候选新装已实测 6 Mapping、5 Skill 全部发布。 |
| hooks.py | Odoo 原生首次安装回调。 | 只调用既有静态 Knowledge 导入器并记录结果；不创建独立导入引擎。升级时不执行此 hook。 |
| migrations/ | 18.0.1.0.9/.11 静态 Knowledge 导入；.13 Legacy Skill metadata 回填；.10 另有迁移内容。 | 仅按 Odoo 实际源版本执行，需检查升级日志；目录存在不证明执行过。 |
| tools/、local_python_worker.py | 隔离 Python Worker 程序与 IPC 端。 | Linux Worker 条件执行依赖；不是默认业务请求的必需服务。 |
| tests/ | wd_agent 自动化测试。 | 不作为产品运行时依赖；产品发布阶段按验收计划确定执行范围。 |
| wd_agent_api_test/ | 独立测试 addon，声明测试注册 Business API。 | 只用于隔离开发/验收，不随产品生产安装。 |
| addons/onlyoffice_odoo/ | 独立 ONLYOFFICE Connector addon，版本 5.3.0。 | wd_agent manifest 硬依赖；ONLYOFFICE Docs Server 是可选集成端。 |

## 3. 产品运行依赖

| 类别 | 组件 | 当前证据与版本 | 发布说明 |
|---|---|---|---|
| 必需 Odoo addon | Odoo 18，base、web | wd_agent manifest depends 直接声明 base/web；本地验证运行 `18.0+e-20250619`。 | 本轮用 Odoo Enterprise 构建验证；优先目标 Odoo 18 CE 尚未验证，不能外推该结果。 |
| 必需 Odoo addon | onlyoffice_odoo | wd_agent manifest 硬依赖；仓库 addon manifest 版本 5.3.0，依赖 base/mail；隔离全新安装成功。 | 安装 BeeSmart Agent 前须将该 addon 放入 `addons_path`。本轮未配置 ONLYOFFICE Docs 服务；在线预览仍需按目标环境验证。 |
| 必需 Python package | openai | wd_agent manifest external_dependencies 声明 openai；实际容器版本 2.54.0。 | 这是已验证 Profile 的版本，不构成跨版本兼容范围。 |
| 必需 Python package（Connector） | PyJWT / pyjwt | onlyoffice_odoo manifest 声明 pyjwt；实际容器版本 PyJWT 2.15.1。 | 大小写包名按 Python packaging 规范不区分。 |
| Odoo 宿主平台 | Odoo 所需第三方包及 PostgreSQL driver | Odoo 根 requirements 和实际 Odoo 环境负责提供；wd_agent 还依赖 Odoo ORM/API。 | 不在产品专属依赖清单中重复锁定 Odoo 全量依赖；RC 安装应执行依赖检查。 |
| 数据库 | PostgreSQL | 本地 Docker 所连 PostgreSQL Server 16.14；备份使用 PostgreSQL `pg_dump`/`pg_restore` 16.14，备份恢复演练通过。 | 该版本为已验证 Profile；不声明为普遍要求或兼容上限。 |
| Provider | OpenAI API Key 与 Responses API 路由 | Settings 字段把 API Key 写入 Odoo 参数；默认模型 gpt-6-luna，代码允许 gpt-6-luna/gpt-6-sol。 | 实际模型调用需要有效密钥和对应 API 权限。密钥不得写入仓库、命令历史或手册截图。 |
| Provider 侧条件服务 | Hosted Code Interpreter | Runtime 可选择 Provider 托管 code_interpreter。 | 仅对相应文件/代码路径需要；没有有效价格时费用为 rate_missing/pending，不得记零。 |

## 4. 条件产品/部署依赖

| 依赖 | 使用条件 | 已有证据/限制 |
|---|---|---|
| ONLYOFFICE Docs Server | 需要启用已支持 Office 附件只读预览时。 | Connector 端配置 Docs 服务 URL、Odoo URL、内部 URL 和 JWT 设置。在线只读预览的服务版本及目标拓扑尚未建立全矩阵；不包含编辑或回写。 |
| Linux rootless Podman | 选择 Linux Python Worker 执行路径时。 | Ubuntu 24.04 x86_64 L2 Profile 有 Podman 4.9.3 与 Worker 探针证据。需真实服务账号、user namespace、subuid/subgid、cgroup、存储及主机安全选项核实。 |
| Worker 镜像 | Linux Worker 启动任务时。 | 代码要求在目标 host 预先存在镜像，缺失时不请求时拉取。当前 Containerfile 默认 python:3.11-slim，是可变 tag；发布部署需按 Worker README 记录批准镜像 ID/digest。 |
| macOS sandbox-exec | 仅开发环境的 macOS 本地执行器配置。 | macOS 沙箱 profile 不是生产 Linux Worker 方案；平台版本支持范围未定义。 |
| HTTP 超时 Profile | Agent 服务需要长请求时。 | limit_time_real=1800 已在本地 Docker IP-CC03 Profile 设置；不是 Odoo 全局默认值，也不是单任务业务额度。目标服务需检查实际进程生效值。 |
| 数据和文件存储 | Odoo 数据库与对应 Filestore 共同保存产品记录及附件。 | DB 与 filestore 必须成对备份/恢复；本地 Docker 的 filestore 是已存在的宿主路径挂载，不是新建容器卷。 |

### 4.1 可选外部服务

| 依赖 | 可选范围 | 条件 |
|---|---|---|
| ONLYOFFICE Docs Server | 可选集成服务；不是 Agent Runtime 本地服务，也不是 wd_agent manifest 可移除的 addon 依赖。 | 仅在目标部署启用 Office 在线只读预览时配置。未配置 Docs Server 的 clean install 已通过；在线预览功能与目标服务兼容性未在本轮验证。 |
| OpenAI Hosted Code Interpreter | Provider 侧可选工具路径，不是本地 package/service。 | 任务与模型配置启用该工具时使用；其 Usage 缺价保持 rate_missing。 |

## 5. 本地 Docker 开发镜像依赖（不等于产品最小依赖）

本地 Profile 文件 BeeSmart Agent/dev-env/ipcc03-l2/requirements-custom.txt 固定如下包。该文件给当前多 addon 开发镜像使用；除 openai 外，不能仅凭此文件认定每个包都是 wd_agent 运行依赖。

| Package | Profile version | 分类提示 |
|---|---:|---|
| openai | 2.54.0 | wd_agent 直接声明的运行依赖。 |
| emoji | 2.16.0 | 多 addon 开发/Profile 包；本轮源码未确认 wd_agent 直接 import。 |
| markdown2 | 2.5.5 | 多 addon 开发/Profile 包；本轮源码未确认 wd_agent 直接 import。 |
| pydantic | 2.13.4 | Provider/其它 addon 依赖可能共用；不是 wd_agent manifest 直接依赖。 |
| mcp | 2.3.0 | 当前开发环境额外包，不是 BeeSmart Runtime 声明的功能依赖。 |
| PyJWT | 2.15.1 | onlyoffice_odoo connector external dependency。 |
| jsonschema | 4.26.0 | Profile 包；随 RC 依赖冻结复核实际来源。 |
| PyYAML | 6.0.3 | 多 addon/Profile 包；本轮未确认 wd_agent 直接 import。 |
| anyio | 4.14.2 | 开发环境 pin，用于当前 Odoo/Provider 依赖兼容。 |
| idna | 3.20 | 开发环境 pin，用于当前 httpx2/MCP 依赖解析。 |

本地 Docker 镜像从仓库根 requirements.txt 安装 Odoo 及其它 addon 的宽依赖，再安装上述 custom requirements。该清单属于开发依赖/Profile pin，不等于产品最小运行依赖。正式部署不能直接把它当成精简生产锁文件；RC 依赖应从实际安装模块和目标镜像生成、复核并锁定。

## 6. 操作系统、容器与工具

| 组件 | 级别 | 当前记录 | 准确性边界 |
|---|---|---|---|
| Odoo/Python/OS 目标 | 优先支持目标 | Odoo 18 CE、Python 3.11、Ubuntu 24.04 LTS。 | 具体 build/架构必须逐项验证。 |
| 本地 Docker Desktop | 开发/测试 | Docker Engine 29.10.1、Compose 5.8.1；Odoo Enterprise `18.0+e-20250619`，镜像 ID `sha256:1c21378dd044abdae12c5cca8bc4f18d9a7bca0923bc69ff2f04b897bf2506d9`，Ubuntu 24.04.5 ARM64、Python 3.11.18。 | 完整 100 项 Python `pip freeze` 见依赖快照文件；镜像不是生产镜像或 Odoo CE 兼容声明。 |
| Linux Worker Profile | 条件运行 | Ubuntu 24.04.5 x86_64、Python 3.11.18、PostgreSQL 16、Podman 4.9.3 在相关 L2 报告有记录。 | 该证据验证范围有限，不代表所有 Odoo→Worker 路径或 production L4。 |
| Worker OS packages | Worker host/image 条件依赖 | 当前 Dockerfile 包括 ca-certificates、fuse-overlayfs、podman、slirp4netns、uidmap；Odoo dev image 还构建 Python 3.11 并安装编译/库依赖。 | Dockerfile 是开发/验证 recipe，版本随 Ubuntu 仓库变化。需 RC 镜像锁定/扫描。 |
| 测试 addon | 仅开发/集成测试 | wd_agent_api_test 提供测试注册 API。 | 不安装到生产，不作为 Business API 交付清单。 |
| Odoo CLI、Odoo Shell、Compose | 开发/运维工具 | 本地 Docker Development Guide 有 Profile 操作说明；部分安装/升级命令只有 CLI help 核对。 | 本手册注明命令实测状态；不对共享 DB 执行破坏性动作。 |

## 7. 精确 Profile 基线与依赖缺口

1. wd_agent 没有 standalone requirements/pyproject。此次验证已保存当前运行 Profile 的完整精确 `pip freeze`，可复现该容器环境；它包含整套 Odoo 及其他 addon 依赖，不代表精简产品依赖锁，也不外推到其他平台。
2. 精确验证构建是 Odoo Enterprise `18.0+e-20250619`；优先目标 Odoo 18 CE、其他 Odoo build、生产 Ubuntu/架构组合及 ONLYOFFICE Docs Server 版本尚未验证。
3. 静态目录 clean install 缺初始化路径的问题已由 `.40` 候选的原生 `post_init_hook` 修复；全新隔离库验收为 11/11 个静态 Mapping/Skill 文档存在且均有发布版本。
4. Worker Containerfile 使用可变 `python:3.11-slim` tag。若随发布提供或支持该 Worker 镜像，须在 Worker 专属 Profile 锁定基础镜像 digest 和构建产物 digest；不得仅记录 tag。
5. 本地容器完整 `pip freeze` 是可复现环境快照，但不是经过瘦身审查的生产安装包；生产 RC 仍须依据目标 Odoo 安装及被启用模块形成自己的依赖部署记录。

### 7.1 已验证运行环境

| 项目 | 精确值 | 状态 |
|---|---|---|
| wd_agent | 18.0.1.0.40 | 全新安装、升级及目录初始化通过。 |
| Odoo | 18.0+e-20250619 | 实测 Enterprise build；CE 未验证。 |
| Python | 3.11.18 | 实际运行容器。 |
| Ubuntu | 24.04.5 LTS、aarch64 | 实际运行容器。 |
| PostgreSQL | Server 16.14；pg_dump/pg_restore 16.14 | 本地隔离数据库安装、升级、恢复使用。 |
| openai / PyJWT | 2.54.0 / 2.15.1 | 实际运行容器中的直接外部依赖版本。 |
| Container image | `sha256:1c21378dd044abdae12c5cca8bc4f18d9a7bca0923bc69ff2f04b897bf2506d9` | 运行环境镜像 ID；addon 源码通过 bind mount，RC 源码版本另行记录。 |
| Docker Engine / Compose | 29.10.1 / 5.8.1 | 本地测试控制面。 |

清单状态表示本次源码/历史环境审查结果，不是兼容性认证。
