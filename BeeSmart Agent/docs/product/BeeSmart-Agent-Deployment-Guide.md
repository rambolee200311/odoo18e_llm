# BeeSmart Agent Deployment Guide

| 属性 | 内容 |
|---|---|
| 状态 | 部署验证报告已完成；供用户评审，不等于正式产品部署 |
| 日期 | 2026-12-14 |
| 正式产品名称 | BeeSmart Agent |
| 当前验证候选 | wd_agent 18.0.1.0.41；CC-BSA-KEI-01 源/目标隔离库升级、定向 L1/L2 与 scoped UI 验收通过并关闭；正式环境未连接，RC tag 未创建 |
| 优先目标 | Odoo 18 CE、Python 3.11、Ubuntu 24.04 LTS；逐组合兼容性以 RC 实测为准 |
| 依赖清单 | [BeeSmart Agent v1.0 Dependency Inventory](../design/product-release/BeeSmart-Agent-v1.0-Dependency-Inventory.md) |
| 架构阅读入口 | [BeeSmart Agent Architecture Documentation Index](../design/BeeSmart-Agent-Architecture-Documentation-Index.md) |
| 环境证据 | [本地 Docker Profile 指南](../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md)、[Ubuntu Linux L2 部署报告](../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md) |
| 本轮验证 | [BeeSmart Agent v1.0 Deployment Verification Report](../implementation/product-release/BeeSmart-Agent-v1.0-Deployment-Verification-Report.md) |

## 1. 状态标签与使用边界

- **源码确认**：manifest、代码或配置文件直接声明。
- **Profile 已验证**：只对列明的环境、模块和范围有效。
- **命令已核对**：CLI help 或配置验证命令检查过，但没有在目标库执行写操作。
- **本地 Docker 隔离验证**：指定的隔离数据库和独立 Filestore 已实际执行；只对报告所列 Odoo/Python/OS Profile 有效。
- **通用参考**：通用 Odoo/PostgreSQL 操作模板，尚未按 BeeSmart 发布候选完整演练。
- **待 Release Candidate 验证**：必须在批准的隔离 RC 环境完成。

本手册由源码与既有环境证据整理。当前本地开发 Profile 复用既有数据库和 Filestore；不得照搬其路径、端口、用户或配置到生产。不要在有用户数据的共享数据库执行新装、恢复或升级试验。备份、Filestore 和 API 密钥属于敏感资料，按组织安全策略保护；不要把密钥写进命令行参数、日志、Git 或截图。

## 2. 架构和部署拓扑

BeeSmart Agent 是安装在 Odoo 内的 addon wd_agent。产品使用 Odoo ORM、权限、PostgreSQL、Attachment 和 Web Client；Responses API 是外部模型路径。按启用功能，可能连接 ONLYOFFICE Docs 或 Provider Hosted Code Interpreter。Linux Python Worker 是可选执行路径，需要 Odoo host 可用 rootless Podman 和预置 Worker 镜像。

数据库与 Odoo data directory/Filestore 应作为同一恢复点备份。开发 Docker Profile 的 Odoo 容器复用宿主 PostgreSQL 与现有 Filestore，不包含 PostgreSQL 服务；这不是生产拓扑模板。

### 2.1 优先平台与验证状态

| 项目 | 优先目标 | 已有具体 Profile 证据 |
|---|---|---|
| Odoo | 优先目标 Odoo 18 CE | 本轮实际为 Odoo Enterprise `18.0+e-20250619`。全新安装、升级和恢复在该 build 通过；Odoo 18 CE 尚未验证。 |
| Python | Python 3.11 | 本地 Ubuntu 容器 Python 3.11.18；Linux L2 记录 Python 3.11.18。 |
| OS | Ubuntu 24.04 LTS | 本地容器 Ubuntu 24.04.5 aarch64；Linux Worker 24.04.5 x86_64。 |
| PostgreSQL | 目标环境需按 Odoo 支持要求确认 | 本地 PostgreSQL Server 16.14；本轮隔离安装、模块升级和 dump/restore 使用该版本。 |
| Odoo HTTP timeout | 目标 Agent Profile 按请求/Worker 实测核验 | limit_time_real=1800 只在已核实的本地 Docker Agent Profile 和特定服务记录中有依据，不是全局默认值。 |

## 3. 源码、Addon 结构和模块依赖

主 addon 路径为 BeeSmart Agent/wd_agent。其模块责任包括 models、controllers、security、views、web assets、mappings、skills、migrations 和工具代码。

manifest 源码确认依赖：

| 依赖 | 属性 | 说明 |
|---|---|---|
| Odoo base、web | 必需 | Odoo 平台模块。 |
| onlyoffice_odoo | 必需的 Odoo addon 依赖 | 当前仓库 manifest 版本 5.3.0，另依赖 base/mail；干净隔离库安装通过。Connector Python external dependency pyjwt 在本 Profile 为 PyJWT 2.15.1。 |
| Python openai | 必需的直接 Python 外部依赖 | 本地 Docker Profile 使用 2.54.0；完整环境快照见依赖清单链接，产品 addon 自身没有独立精简锁文件。 |
| PostgreSQL 与 Odoo 自身依赖 | 必需平台依赖 | 精确 server/driver 版本必须在目标环境记录，不从单一 Profile 外推。 |

依赖分类、精确 Profile pins 与已知缺口见 [Dependency Inventory](../design/product-release/BeeSmart-Agent-v1.0-Dependency-Inventory.md)。[完整 pip freeze](../implementation/product-release/evidence/BeeSmart-Agent-v1.0-local-docker-python-freeze.txt) 对应实际 Odoo 容器 100 项 Python 分发包；它锁定该整套 Profile，不等同 BeeSmart Agent 最小生产 requirements。根目录 requirements.txt、dev-env/ipcc03-l2/requirements-custom.txt 是多 addon 镜像使用的依赖组合。wd_agent_api_test 是测试 addon，生产部署不得安装。

## 4. 部署前检查清单

在目标 RC 主机准备时记录并检查：

1. Odoo 18 edition/build、Python 3.11 exact version、PostgreSQL server version、Ubuntu release、CPU architecture、addons_path、data_dir、systemd/container 启动方式。
2. wd_agent 及 onlyoffice_odoo 源码版本、依赖路径和文件校验值；确认 module installable。
3. Python 环境能导入 openai；ONLYOFFICE Connector 环境能导入 PyJWT。生产依赖按 RC 锁定文件安装，不能直接执行开发镜像 requirements。
4. 数据库备份与相配套 Filestore 备份已可读；维护窗口、回滚责任和日志存储已确定。
5. Provider API Key 由 Odoo Administrator 在受控 Settings 表单填写或从经批准的 secret 管理路径注入；禁止在 shell history、命令参数、调试日志或截图中暴露。
6. 如启用 Linux Worker：确认专用非 root Odoo 服务身份、rootless Podman、subuid/subgid、cgroup、镜像 digest 和不可联网/只读安全配置。不能通过 Docker Desktop 隔离探针替代目标 Linux 服务验证。
7. 如启用 ONLYOFFICE 预览：确认 ONLYOFFICE Docs Server URL、外部/内部 Odoo URL、JWT secret/header、TLS 与反向代理可达性。
8. 确认测试数据、用户角色和模型权限；Agent Object Read 权限默认不存在/关闭，须由系统管理员按所需模型配置。当前 Odoo ACL 与 Record Rules 仍约束直接数据访问。

## 5. Odoo 服务参数

- Odoo 18 应使用经过验证的目标 Python 3.11 Profile。
- limit_time_real=1800 是某些 BeeSmart Agent 长请求 Profile 的实际基线，不是 Odoo 通用默认值，也不是限制单任务 token、费用或工具次数的产品机制。部署时从配置文件和实际运行进程同时核实生效值。
- Thread/HTTP worker 数、cron worker、反向代理、日志路径、数据库连接池等按目标 Odoo 部署配置单独记录；本次没有建立生产通用值。
- 本地开发 Profile 配置在 BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml 和 Dockerfile；compose.yaml 绑定本机 127.0.0.1:8070，复用已有数据库和 filestore。仅作开发参考。
- 当前产品目录没有 BeeSmart Agent 专用的 systemd unit 或生产 Compose 部署定义。因此生产服务的 stop/start/restart 命令须由目标部署拓扑提供，并在 RC 部署演练中核实；本手册不猜测服务名或控制命令。

## 6. 安装和首次配置

### 6.1 全新环境 addon 安装

1. 把 wd_agent 和 onlyoffice_odoo 放在 Odoo addons_path 能发现的位置。
2. 安装 onlyoffice_odoo 所需依赖并确认 addon 可被 Odoo 扫描。
3. 安装其 Python external dependencies，确认 openai 与 PyJWT 可以导入。
4. 更新 Apps 列表。
5. 通过 Apps 安装 wd_agent，或在隔离库使用以下 Odoo CLI 命令模板。命令已在本地 Odoo Enterprise 18 Docker Profile 的全新隔离数据库实测；使用前替换数据库、配置和 addons path。

    odoo-bin -c <odoo.conf> -d <isolated_database> -i wd_agent --stop-after-init

6. Odoo 安装时调用 `post_init_hook(env)`，复用现有 `_migrate_static_knowledge()` 导入器。确认日志没有 conflict，Catalog 有 6 个静态 Mapping 和 5 个静态 Skill，且每项都有关联已发布版本。
7. 启动 Odoo，查看模块状态、BeeSmart Agent 菜单、后端资产和 Settings 区块。
8. 通过系统设置配置 OpenAI API Key 与 Model ID。源码默认 gpt-6-luna，当前允许 gpt-6-luna 和 gpt-6-sol；其他值不是当前支持模型声明。

本轮隔离新装实际结果：`wd_agent 18.0.1.0.40` 状态为 installed；11/11 个静态目录项有发布版本，代码为 6 Mapping + 5 Skill。Catalog 定向测试通过，测试计数差异见部署验证报告。新装未配置 Provider 密钥，也未调用真实模型。

### 6.2 全新安装的 Knowledge Catalog 初始化

当前候选 manifest 注册 Odoo 原生 `post_init_hook`，首次安装时调用既有 `_migrate_static_knowledge()` 静态导入逻辑并记录 imported/skipped/conflicts 统计。此次隔离新装已确认 11 个目录文档均存在并有已发布版本；原有 18.0.1.0.9 和 .11 migration 继续按源版本升级逻辑运行。

`post_init_hook` 只适用于首次安装，不在模块升级时重复导入。候选测试还两次直接执行同一导入器，确认对目录幂等，未产生重复版本。Hook 不新增知识源、导入界面或第二套知识引擎。

升级仍应核对 Odoo migration 执行日志中的导入/跳过/冲突摘要并检查实际 Catalog；迁移是否触发取决于源版本。此次 `.39` 到 `.40` 隔离升级确认旧库已有的 11 条知识目录数据保留。

### 6.3 管理员初始化项目

| 项目 | 初始状态和操作边界 |
|---|---|
| Agent Object Access | Agent 对象模型授权默认无权。系统管理员通过 BeeSmart Agent > Configuration > Agent Security > Object Access Rights 按模型配置需要的操作。Agent 授权与当前用户 Odoo ACL/Record Rules 同时生效。 |
| Business API Access | 当前 v1.0 只交付注册/授权框架，不提供新生产 API。注册的 API 初始 Enabled 为关闭；系统管理员仅对经过审核、实际注册且满足 API 自身 caller/operation/return scope 契约的 API 启用。 |
| Public Mapping/Skill | 首次安装由原生 post-init hook 从模块静态 Markdown 导入并发布；升级依源版本执行原 migration，核对冲突摘要。 |
| Private Skill | 用户在 My Skills/Create Skill 流程维护个人草稿、编辑和发布；共享只授予已发布知识可读/使用，不授予业务记录或 Thread 权限。 |
| Price Catalog | 当前没有可依赖的默认全量价目 seed；系统管理员按批准价格手工建立有效价格版本，填写来源、生效日、核价时间和核价人。USD 内部成本；未命中价格保持 rate_missing。 |
| 月度预算 | 未设置预算的用户按批准策略不受预算余额门禁限制。按组织决策建立预算；管理员调整与历史留存遵循 AUBM 契约。 |
| Usage | 从 Ledger 启用后记录；不回填历史未记录 Usage。 |
| OnlyOffice | addon 可安装不等于 Docs Server 已配置。只有发布 Profile 启用预览服务时才配置服务 URL 和 JWT secret。 |

依赖分类：Odoo 的 base/web、onlyoffice_odoo addon 和 Python openai/PyJWT 属于当前硬依赖；Hosted Code Interpreter 与 Linux Podman/Worker 镜像是启用对应执行路径时的条件依赖；ONLYOFFICE Docs Server 是可选集成服务，只在启用 Office 附件只读预览时部署，预览不编辑或回写；Docker Desktop、Compose、隔离测试 addon、Odoo 测试工具和 requirements-custom 属于开发/测试依赖。细分版本证据见 [Dependency Inventory](../design/product-release/BeeSmart-Agent-v1.0-Dependency-Inventory.md)。

### 6.4 Public Knowledge 文件发布

系统管理员可在 BeeSmart Agent > Knowledge Catalog 列表的 **Actions** 菜单使用 **Export Knowledge Package** 或 **Import Knowledge Package**。导出只取当前已发布 Public Skill/Business Mapping；选择 Skill 时包中自动包含其关联的当前已发布 Public Mapping。包使用 ZIP、Markdown 和 `manifest.json`，按知识 code 匹配，不依赖源/目标数据库 ID。

目标环境选择 **Import Knowledge Package** 后上传 ZIP，先运行 **Validate and Preview** 查看逐项结果；确认后用 **Import as Drafts** 导入，再由管理员使用 **Confirm and Publish** 发布可用草稿。相同知识跳过，变更内容/元数据/引用将形成新本地版本；来源版本号仅用于追溯。恢复历史 Skill 版本不回退其引用 Mapping 当前发布版本。知识包不搬运 Private Skill、所有者、共享关系或权限。

这一发布路径独立于模块升级和 Git 部署；ZIP 只作为受信任的知识数据文件，不会安装代码或修改授权。CC-BSA-KEI-01 已在两个独立的本地测试数据库完成单项/批量 ZIP 下载检查、目标导入发布状态核验、历史版本恢复 UI 以及普通用户知识包动作可见性验证。目标上传/预览/导入/发布操作由用户完成并确认，持久化记录已核验。此证据不等于连接或部署正式环境；生产环境安装与发布仍须按本指南的环境审批及备份流程执行。

本手册列出的菜单名来自当前 XML 菜单定义；生产界面文字、组权限和导航在 RC UI 走查前仍标为待确认，不以源码菜单声明代替真实 UI 证据。

## 7. 升级流程

### 7.1 上线前

1. 记录当前 Git/module 版本、Odoo build、依赖、数据库与 filestore 标识。
2. 进入维护窗口，停止所有会读写目标数据库与 filestore 的 Odoo worker。
3. 对数据库和相匹配的 Filestore 做可恢复备份；按第 8 节要求验证。
4. 在隔离副本先执行 RC 升级，核验迁移日志、ACL/Record Rules、Thread、消息、附件、Catalog/Version、Usage/Price/Budget 和前端资产。
5. 目标环境升级满足后再按组织发布流程实施生产窗口。

### 7.2 CLI 参考模板

使用同一 Odoo 版本与 addon path，并保持单实例访问数据库/Filestore：

    odoo-bin -c <odoo.conf> -d <database> -u wd_agent --stop-after-init

再按部署系统启动 Odoo 并查看进程、日志、模块版本和界面。本轮在隔离库从 `.39` 更新到 `.40` 成功，模块状态为 installed，原有 11 条公开 Knowledge 文档及目录编码保留。该结果只适用于本轮 Odoo Enterprise/Python/数据库组合，不代表生产升级或 CE 兼容性。

当前 migration .9/.11 用于静态知识导入/补充，.13 用于旧 Skill metadata 回填；是否实际执行取决于源版本和 Odoo upgrade manager，不能只凭文件存在推断迁移已经运行。

## 8. 备份与恢复

### 8.1 产品要求

数据库和对应的 Odoo filestore 必须来自同一个停写/一致性时间点。需同时保全关键配置文件、模块源码版本、密钥恢复来源和 ONLYOFFICE/Worker 配置指针；秘密内容按密钥管理流程备份，不放入普通归档。写入备份时间、Odoo/模块版本、数据库名、filestore 路径、文件数/大小和校验值。

### 8.2 PostgreSQL 与 Filestore 备份恢复步骤

下例只说明 PostgreSQL 工具用法；连接认证应通过受控 .pgpass/PGSERVICE 或组织 Secret 管理器提供，不能把密码写进 shell history。

    pg_dump --format=custom --file=<backup.dump> --dbname=<database>

将同一时间点的 Odoo filestore 复制到受保护备份位置；下面是通用参考命令，须按 Odoo data directory 和备份介质修改：

    rsync -a --numeric-ids <data_dir>/filestore/<database>/ <backup_dir>/filestore/<database>/

恢复到隔离数据库：

    createdb --template=template0 --owner=<odoo_role> <restore_database>
    pg_restore --dbname=<restore_database> --no-owner --role=<odoo_role> <backup.dump>

保持隔离 Odoo 实例停止，将配对 Filestore 复制到目标 Odoo data directory：

    rsync -a --numeric-ids <backup_dir>/filestore/<source_database>/ <restore_data_dir>/filestore/<restore_database>/

核对数据库和 Filestore owner/permissions 后，仅启动指向 restore_database 与 restore_data_dir 的隔离 Odoo 实例；验证关键业务记录、附件计数和抽样下载/打开。数据库与 Filestore 任一缺失时不得宣称恢复完成。

### 8.3 本轮验证结果及边界

本轮在 PostgreSQL/工具 16.14 对隔离新装库使用 custom-format `pg_dump`，将 64 个 Filestore 文件配对复制，恢复到独立数据库和 Filestore，再由 Odoo ORM 读取私有附件。附件 16,431 bytes，恢复前后 SHA-256 均为 `6b8156f48903ebc542141d40e1970ade3d1126975350255cd98cd438e728c1ef`；模块 `.40` 和 11 个 Knowledge 文档可读。测试库和临时恢复材料在归档证据后清理。本结果是 Docker Profile 演练，不证明任意生产拓扑的权限、加密、恢复时间目标或灾备能力。

## 9. Linux Python Worker 部署（条件功能）

仅当目标环境需要使用本地 Linux Python Worker：

1. 在目标 Linux 上建立受控 Odoo 服务用户和 rootless Podman 存储；禁止让 Odoo Worker 以 root 或 Docker socket 权限执行。
2. 安装 Podman 及运行时依赖，核对 user namespace、subuid/subgid、cgroup v2、容器存储和宿主内核能力。
3. 构建经审核的 Worker 镜像，锁定基础镜像 digest 与产物 image ID/digest；启动时使用预加载镜像，代码不会在请求期间拉取镜像。
4. 配置 Odoo 系统参数 wd_agent.worker_image，并按实际部署二进制路径设置可选 Podman 参数；记录 timeout/资源参数的实际值。
5. 使用 Linux Worker 验收要求检查 non-root 用户、无网络、只读 rootfs、能力移除及隔离；确认临时容器清理和结果传输。
6. 在 Odoo Runtime 真实身份下确认可调用 Worker；独立容器探针通过不代表 Odoo Runtime 集成通过。

现有 Ubuntu L2 记录 Podman 4.9.3，并有有限 Worker 探针证据。当前 Docker Desktop 的非 privileged Odoo 容器内运行 podman info 返回 cannot clone: Operation not permitted，worker_image 未配置；这是该 Docker 容器环境的限制，不是 Linux 产品路径通过证据。Docker Desktop 方案没有替代 Linux Odoo-to-Worker Profile 的完整集成结论。

## 10. OpenAI、Hosted CI 与 ONLYOFFICE

### OpenAI Provider

- Settings 中 BeeSmart Agent 页签字段 OpenAI API Key、Model ID 由 base.group_system 管理。
- 代码缺省模型 gpt-6-luna，仅允许配置 gpt-6-luna 或 gpt-6-sol。不要在文档或发布页面承诺其它模型/Provider 已支持。
- API Key 储存在 Odoo 系统参数并由 Odoo 后端使用；具体密钥保护、轮换和权限由部署方完成。不要在截图中显示密钥。

### Hosted Code Interpreter

Hosted CI 是 Provider 侧工具，按任务和模型能力条件启用；不需要部署本地 CI 服务。模型输入可能含附件/业务材料，启用前须按组织批准的数据发送范围处理。Usage 费用如果没有适用价格，显示/记录 rate_missing，不写作零成本。

### ONLYOFFICE

onlyoffice_odoo 是 addon 硬依赖。若启用 Office preview，系统管理员须按 connector 实际表单配置 Docs 服务地址、Odoo 公网/内网可访问地址及 JWT；秘密不得留空在生产或复制到文档。Docs Server 的 exact version、网络代理和生产 TLS 设置目前未完成兼容矩阵，按目标 Profile 演练。

## 11. 部署后验证和故障分类

### 11.1 安装/配置核验表

| 检查 | 预期证据 |
|---|---|
| Module | Apps/module state 显示 wd_agent 已安装，记录 exact version 和 install/upgrade 日志。 |
| 服务 | Odoo 进程、Python 和 limit_time_real 实际参数已读取；HTTP UI 正常。 |
| 菜单与资产 | BeeSmart Agent > Agent Chat 可见；后端前端资源加载无错误。 |
| Provider 设置 | 管理员可保存模型/API 配置；密钥在 UI 以 password 形式隐藏；密钥不出现在日志。 |
| Knowledge | 首次安装检查 post-init 日志及 11 项发布目录；升级时按源版本检查 migration 摘要和保留结果。 |
| Security | 普通用户权限、Object Access、Business API 独立授权与普通业务路径分别按实际 scope 核对。 |
| Result/File | Thread/Message、Action、附件访问与用户文件打开性按目标业务场景记录。 |
| AUBM | 新 Ledger 可写，价格缺失有 rate_missing，预算按已批准策略工作。 |
| Worker/OnlyOffice | 只在发布 Profile 声明启用时运行对应端到端核验。 |

### 11.2 故障分类

| 类别 | 典型证据 | 例子/处理 |
|---|---|---|
| 文档缺陷 | 步骤或版本与源码/环境不符。 | 旧 Odoo Docker 文档中的过时路径仅作为历史说明；按当前实际 Compose 修订。 |
| 环境问题 | OS、容器权限、网络、缺包或外部服务不可用。 | Docker Desktop Odoo 容器内 Podman 无法 clone；不能因此判定目标 Linux Worker 失败。 |
| 可复现工程缺陷 | 支持 Profile 中可稳定复现违反契约。 | 静态目录首次安装缺口已由候选 post-init hook 修复并通过隔离新装验证；若目标安装不产生目录，检查 hook 日志和文件访问。 |
| 模型执行失败 | Responses 返回 failure/incomplete、工具错误、超时或错误文件结果。 | 独立记录 Response ID/status、工具/Function、Usage、时长和交付物；不自动归因部署依赖或改代码。 |
| 费用数据不足 | Usage 有但无适用 Rate。 | rate_missing/pending；保留用量，不报成免费。 |

## 12. 当前可核实问题及发布前事项

1. Odoo 18 CE 仍是优先目标，但本轮实际验证使用 Odoo Enterprise `18.0+e-20250619`；CE 安装/升级尚未验证。
2. wd_agent 没有独立 Python lock/requirements；完整 100 项 Profile freeze 已归档，生产依赖仍须按目标 RC 与实际安装模块确认。
3. ONLYOFFICE Docs Server 版本、在线只读预览服务兼容性、生产 OS/架构矩阵仍未全证实。
4. limit_time_real=1800 仅适用于已核实 Profile；生产环境须核验真实进程参数。
5. Linux Worker 必须在目标 Linux Odoo 服务身份下验证，独立 probe 不够。
6. 本轮没有真实模型任务；Hosted CI rate_missing、CPST Thread B 文件交付失败、Action 1208 和历史回归按原始发布计划保留。

本轮只在隔离数据库/Filestore执行部署验证，没有修改既有业务数据库或 Filestore；没有调用真实模型，也没有修改四份架构治理文件。
