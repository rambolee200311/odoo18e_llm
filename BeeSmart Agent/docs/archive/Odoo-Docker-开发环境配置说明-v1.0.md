# Odoo Docker 开发环境配置说明

**版本：** V1.0  
**日期：** 2026-12-08  
**适用范围：** Odoo 多版本、自定义模块开发、调试及自动化测试

---

## 1. 建设目标

建立基于 Docker Ubuntu 的标准化 Odoo 开发环境，将 Odoo 运行环境与自定义模块开发环境分离。

核心原则：

- Docker 负责 Odoo 标准运行环境。
- 本地文件系统负责自定义模块源码管理。
- Git 负责源码版本管理。
- PostgreSQL 负责数据库管理。
- Filestore 独立于 Docker 容器持久化保存。
- Codex、Copilot 和 IDE 在本地编辑代码，在 Docker 中执行、调试和测试。

通过标准化开发环境，减少 macOS 与 Ubuntu 生产环境之间的差异，降低多版本 Odoo 开发环境的安装及维护成本。

## 2. 总体架构

```text
MacBook
│
├── Codex / Copilot / IDE
├── Git
│
├── mymodules/
│   ├── wd_agent/
│   ├── ginlong_apis/
│   └── 其他自定义模块/
│
├── PostgreSQL
├── Filestore
│
└── Docker Desktop
    └── Ubuntu Container
        ├── Python
        ├── Odoo 标准源码
        ├── Python 依赖
        ├── 系统依赖
        ├── Odoo Runtime
        └── /mnt/mymodules
            └── 挂载本地 mymodules
```

Odoo 标准源码及运行依赖原则上固化在 Docker 镜像中。

自定义模块通过 Bind Mount 挂载至容器，不复制到镜像中，不随镜像构建进行打包。

## 3. 基础环境

### 3.1 宿主机

| 项目 | 配置 |
|---|---|
| 硬件 | MacBook M5 |
| 内存 | 16 GB |
| CPU 架构 | ARM64 |
| 操作系统 | macOS |
| 容器管理 | Docker Desktop |
| 开发工具 | Codex、Copilot、IDE |
| 版本管理 | Git |
| 数据库 | 本地 PostgreSQL |

### 3.2 Docker Odoo 环境

| 项目 | 配置 |
|---|---|
| 基础操作系统 | Ubuntu 24.04 |
| CPU 架构 | ARM64 |
| Python | 3.11.18 |
| Odoo | 18 |
| 容器编排 | Docker Compose |
| Odoo 运行用户 | 普通非 root 用户 |
| 容器内部端口 | 8069 |
| 宿主机映射端口 | 8070 |
| PostgreSQL 地址 | host.docker.internal |
| PostgreSQL 端口 | 5555 |
| 当前测试数据库 | odoo18e_llm |

上述版本及端口以当前已建立的开发环境为基础。其他 Odoo 版本可根据实际依赖要求独立配置。

## 4. 目录结构

### 4.1 宿主机推荐目录

```text
~/Docker/
├── odoo18/
│   ├── Dockerfile
│   ├── compose.yaml
│   ├── requirements-custom.txt
│   ├── config/
│   │   └── odoo.conf
│   ├── scripts/
│   └── README.md
│
├── odoo17/
└── odoo19/

~/Documents/
├── mymodules/
│   ├── wd_agent/
│   ├── ginlong_apis/
│   └── other_modules/
│
└── odoo-data/
    ├── filestore/
    └── backups/
```

以上为推荐目录结构，不要求迁移现有项目目录、数据库或 Filestore。

已有项目可以直接使用原有物理路径进行挂载。

### 4.2 容器推荐目录

| 容器目录 | 用途 |
|---|---|
| /opt/odoo | Odoo 标准源码 |
| /opt/enterprise | Enterprise Addons，适用时使用 |
| /opt/venv | Python 虚拟环境 |
| /mnt/mymodules | 本地自定义模块挂载目录 |
| /etc/odoo | Odoo 配置目录 |
| /var/lib/odoo | Odoo 数据目录 |
| /var/lib/odoo/filestore | Filestore 挂载目录 |
| /var/lib/odoo/sessions | Odoo 会话目录 |

容器目录名称可以根据现有镜像配置调整，不要求为了统一目录名称而重新建设环境。

## 5. Docker 镜像管理

### 5.1 镜像包含内容

Docker 镜像应包含：

- Ubuntu 基础操作系统。
- Python 运行环境。
- Odoo 标准源码。
- Odoo 所需 Python 依赖。
- 自定义模块共用的 Python 依赖。
- PostgreSQL 客户端及必要系统库。
- PDF 报表所需组件。
- 必要的开发及调试工具。

Enterprise 版本应使用合法取得的 Enterprise 源码，并采用私有镜像或授权目录挂载方式管理。

### 5.2 镜像不包含内容

以下内容不得固化到 Docker 镜像：

- 自定义业务模块源码。
- PostgreSQL 数据库文件。
- Filestore。
- 数据库密码。
- API Key。
- 客户业务数据。
- 开发人员个人配置。

### 5.3 镜像重新构建条件

只有发生以下变化时，才需要重新构建镜像：

- Ubuntu 或 Python 版本变化。
- Odoo 标准源码版本变化。
- Python 依赖变化。
- 系统依赖变化。
- Dockerfile 配置变化。

日常自定义模块开发不需要重新构建镜像。

## 6. Docker Compose 配置

以下为目标开发环境的参考配置，具体镜像名称、目录和启动命令以实际部署为准。

```yaml
services:
  odoo:
    image: local/odoo18-dev:ubuntu24-python311-arm64
    container_name: odoo18-dev

    ports:
      - "127.0.0.1:8070:8069"

    volumes:
      - ${MYMODULES_PATH}:/mnt/mymodules:ro
      - ${ODOO_CONFIG_PATH}:/etc/odoo/odoo.conf:ro
      - ${FILESTORE_PATH}:/var/lib/odoo/filestore

    environment:
      PYTHONDONTWRITEBYTECODE: "1"
      PYTHONUNBUFFERED: "1"

    mem_limit: 4g
    cpus: 4

    restart: "no"
```

通过 `.env` 文件维护本地物理路径：

```dotenv
MYMODULES_PATH=/absolute/path/to/mymodules
ODOO_CONFIG_PATH=/absolute/path/to/odoo.conf
FILESTORE_PATH=/absolute/path/to/filestore
```

说明：

- 自定义模块默认只读挂载，开发人员在宿主机修改源码。
- Filestore 必须允许 Odoo 正常读写。
- Odoo 镜像必须预先建立普通服务用户可写的 sessions 目录。
- 4 GB 内存和 4 CPU 为建议初始配置，不代表当前实测资源配置。
- 不部署额外 PostgreSQL 容器。
- 默认不使用 privileged 模式。
- 默认仅允许宿主机访问 Odoo 开发端口。

## 7. Odoo 配置

参考 `odoo.conf`：

```ini
[options]

addons_path = /opt/odoo/odoo/addons,/opt/odoo/addons,/mnt/mymodules

data_dir = /var/lib/odoo

db_host = host.docker.internal
db_port = 5555
db_user = odoo
db_name = odoo18e_llm

http_interface = 0.0.0.0
http_port = 8069

workers = 0
max_cron_threads = 0

log_level = info
logfile = False

list_db = False
proxy_mode = False
```

数据库密码继续使用现有安全配置，不在公共文档或 Git 仓库中保存。

Enterprise 环境需要在 `addons_path` 中增加实际 Enterprise Addons 路径。

开发阶段默认关闭计划任务，避免调试过程中意外触发后台业务处理。需要测试计划任务时，可按需启用。

## 8. PostgreSQL 与 Filestore

### 8.1 PostgreSQL

Docker Odoo 直接连接宿主机现有 PostgreSQL 服务。

```text
Docker Odoo
    ↓
host.docker.internal:5555
    ↓
PostgreSQL
    ↓
odoo18e_llm
```

不因 Docker 开发环境建设而：

- 新建数据库副本。
- 迁移数据库。
- 部署 PostgreSQL 容器。
- 修改已经正常工作的数据库服务配置。

只有实际连接验证失败时，才检查 PostgreSQL 网络访问配置。

### 8.2 Filestore

Docker Odoo 直接挂载现有 Filestore，保证数据库中的附件记录与物理文件保持一致。

Filestore 不随容器删除或镜像重新构建而删除。

### 8.3 实例切换

同一开发数据库及 Filestore 不应同时由 macOS Odoo 和 Docker Odoo 两套独立开发实例运行。

启动 Docker Odoo 前停止对应的 macOS Odoo。

恢复 macOS Odoo 前停止对应的 Docker Odoo。

## 9. 日常操作命令

以下命令在对应 Docker Compose 项目目录中执行。

### 9.1 启动 Docker Desktop

```bash
docker desktop start
```

检查 Docker 服务：

```bash
docker info
```

### 9.2 停止 Docker Desktop

```bash
docker desktop stop
```

### 9.3 启动 Odoo

```bash
docker compose up -d odoo
```

浏览器访问：

```text
http://127.0.0.1:8070/odoo
```

### 9.4 停止 Odoo

```bash
docker compose stop odoo
```

### 9.5 重启 Odoo

```bash
docker compose restart odoo
```

### 9.6 查看运行状态

```bash
docker compose ps
```

查看资源占用：

```bash
docker stats --no-stream
```

### 9.7 查看日志

```bash
docker compose logs --tail=200 odoo
```

实时日志：

```bash
docker compose logs -f odoo
```

### 9.8 进入 Ubuntu 容器

```bash
docker compose exec odoo bash
```

### 9.9 查看运行环境

```bash
docker compose exec odoo python --version
docker compose exec odoo uname -m
docker compose exec odoo cat /etc/os-release
```

### 9.10 重新构建镜像

```bash
docker compose build odoo
docker compose up -d odoo
```

前提是 Compose 已配置对应的 `build` 项。

重新构建镜像不会修改宿主机自定义模块源码、数据库及 Filestore。

## 10. 自定义模块开发

### 10.1 开发模式

开发人员直接在本地 `mymodules` 目录进行开发。

Docker 通过目录挂载实时访问最新源码。

```text
本地修改代码
    ↓
Docker 自动获得最新文件
    ↓
重启 Odoo 或升级模块
    ↓
浏览器验证
    ↓
自动化测试
    ↓
Git 提交
```

### 10.2 不同代码变更的处理方式

| 变更内容 | 操作 |
|---|---|
| Python 业务逻辑 | 重启 Odoo |
| Python 模型字段 | 升级模块 |
| XML View | 升级模块 |
| Menu / Action | 升级模块 |
| ACL / Record Rule | 升级模块 |
| JavaScript / OWL | 按需刷新或重新生成 Assets |
| CSS / SCSS | 按需重新生成 Assets |
| 新建模块 | 更新 Apps List 后安装 |
| Python 依赖 | 更新依赖文件并重新构建镜像 |

### 10.3 模块升级

停止正在使用目标数据库的 Odoo 服务：

```bash
docker compose stop odoo
```

启动一次性容器执行模块升级：

```bash
docker compose run --rm --no-deps odoo \
  python /opt/odoo/odoo-bin \
  -c /etc/odoo/odoo.conf \
  -d odoo18e_llm \
  -u wd_agent \
  --stop-after-init \
  --no-http
```

升级完成后恢复服务：

```bash
docker compose up -d odoo
```

其他模块只需替换模块名称。

实际命令需根据镜像 Python 路径及 Entrypoint 参数传递方式核实。

### 10.4 模块安装

使用与模块升级相同的方式，将 `-u` 替换为 `-i`。

也可以直接通过 Odoo Apps 界面完成安装及升级。

## 11. 调试与测试

### 11.1 Odoo Shell

参考命令：

```bash
docker compose exec odoo \
  python /opt/odoo/odoo-bin shell \
  -c /etc/odoo/odoo.conf \
  -d odoo18e_llm
```

Odoo Shell 用于：

- ORM 查询。
- 模型及字段检查。
- 数据结构检查。
- 业务方法调试。
- 测试结果核对。

数据库写入应根据具体开发任务授权执行。

### 11.2 自动化测试

停止 Odoo 服务后，使用一次性容器执行测试：

```bash
docker compose run --rm --no-deps odoo \
  python /opt/odoo/odoo-bin \
  -c /etc/odoo/odoo.conf \
  -d odoo18e_llm \
  -u wd_agent \
  --test-enable \
  --test-tags /wd_agent \
  --stop-after-init
```

测试完成后恢复 Odoo 服务。

测试涉及模块升级及数据库操作，只能在明确指定的开发或测试数据库执行。

### 11.3 Python 断点调试

根据实际需要安装 `debugpy` 等调试工具。

IDE 通过容器调试端口连接 Python 进程，并配置本地源码与容器源码之间的路径映射。

断点调试作为可选开发能力，不作为基础环境安装的强制要求。

### 11.4 浏览器端到端验证

浏览器继续运行在 macOS 上。

支持：

- Odoo Backend。
- Customer Portal。
- OWL / JavaScript 界面。
- PDA Web 界面。
- Playwright 自动化测试。
- Codex 内置浏览器模拟人工验证。

无需在 Docker Odoo 容器中安装桌面环境或图形浏览器。

## 12. Codex 与 Copilot 开发规范

AI 开发工具继续在宿主机项目目录工作。

开发工具应明确区分：

| 操作类型 | 执行环境 |
|---|---|
| 读取和修改源码 | macOS |
| Git 操作 | macOS |
| Python 运行 | Docker Ubuntu |
| Odoo ORM 操作 | Docker Ubuntu |
| 模块安装升级 | Docker Ubuntu |
| 自动化测试 | Docker Ubuntu |
| 浏览器验证 | macOS 浏览器 |
| 运行日志读取 | Docker Compose |

建议在项目 `AGENTS.md` 中记录：

```markdown
## Development Environment

- Custom addon source code is maintained on the host.
- Odoo runs inside Docker Ubuntu.
- Do not use the host Python environment for Odoo execution.
- Execute Odoo Shell, module upgrades and tests inside Docker.
- Use the existing PostgreSQL database and Filestore.
- Do not create additional databases without authorization.
- Do not rebuild Docker images for ordinary addon code changes.
- Do not run native and Docker Odoo instances concurrently
  against the same development database.
```

开发工具无需自行重新安装 Odoo、Python 或 PostgreSQL。

## 13. 多版本及多项目管理

每个 Odoo 版本维护独立的标准运行镜像。

| 镜像 | 用途 |
|---|---|
| odoo17ce-dev | Odoo 17 CE 开发 |
| odoo18ce-dev | Odoo 18 CE 开发 |
| odoo18ee-dev | Odoo 18 Enterprise 开发 |
| odoo19ce-dev | Odoo 19 CE 开发 |

不同项目通过独立 Compose 配置指定：

- Odoo 镜像版本。
- 自定义模块目录。
- 数据库名称。
- Filestore 路径。
- HTTP 端口。
- 项目专用依赖。

同版本、同依赖环境的多个项目可以复用同一个 Docker 镜像。

不需要为每个自定义模块创建独立镜像。

## 14. BeeSmart Agent 特殊运行环境

BeeSmart Agent 的 Linux Python Worker 使用 Rootless Podman。

当前 Docker Desktop 环境已经验证：

- 独立 privileged 外层探针中的 Rootless Podman 可以启动。
- Worker 镜像可以构建。
- Worker 非 root 执行通过。
- JSON Lines IPC 通过。
- Worker 网络隔离通过。

尚未通过或完成：

- Worker cgroup CPU、Memory、PID 资源限制。
- 普通 Docker Odoo 容器直接启动 Rootless Podman。
- Odoo Runtime 与 Linux Worker 完整集成。

上述限制不影响普通 Odoo 自定义模块开发。

不为了适配 Docker Desktop 嵌套容器而修改 BeeSmart Agent 产品架构。

Linux Worker 的剩余集成及资源限制验证应在适合的 Linux 环境中完成。

## 15. 环境维护原则

1. 容器可以删除和重建，源码及业务数据必须独立保存。
2. 自定义模块修改不触发镜像重建。
3. 运行依赖变化必须更新 Dockerfile 或依赖文件。
4. 不在运行中的容器内长期保存未经记录的环境修改。
5. 不将开发环境的特殊权限配置带入生产环境。
6. 不为尚未发生的问题预先建设额外基础设施。
7. 不引入不必要的数据库容器、Kubernetes 或其他编排平台。
8. 所有实际安装路径及启动命令应记录在环境操作手册中。

## 16. 当前环境与目标架构的区别

当前 Docker Odoo 已成功运行，使用 Ubuntu 24.04 ARM64、Python 3.11.18、宿主机 PostgreSQL 及现有 Filestore。

当前标准 Odoo 源码仍采用宿主机只读挂载方式。

本说明提出的长期目标是：

**将标准 Odoo 源码及运行依赖固化在 Docker 镜像中，仅将自定义模块、配置及持久化数据保留在镜像外部。**

该调整可以在后续整理标准开发镜像时完成，不要求立即重建当前已经正常运行的环境。

本文中的推荐目录、Compose 配置和操作命令属于目标配置说明。正式操作手册应以实际部署路径、Entrypoint 及实测命令为准。

## 17. 总结

Odoo Docker 开发环境采用以下职责划分：

**Docker 管运行环境，Git 管源码，PostgreSQL 管数据，Filestore 管附件，AI 开发工具负责开发与测试。**

标准运行环境容器化，自定义模块开发本地化，业务数据独立持久化。

通过这一架构，实现可复用、可迁移、可重建的 Odoo 多版本、多项目开发环境。