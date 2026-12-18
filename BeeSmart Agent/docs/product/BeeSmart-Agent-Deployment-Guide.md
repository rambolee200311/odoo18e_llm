# BeeSmart Agent Deployment Guide

适用目标：已运行 Ubuntu 24.04 LTS、Odoo 18 CE、Python 3.11、PostgreSQL、Nginx 和 ONLYOFFICE Docs，且由宝塔面板管理 Odoo 进程的 Linux 服务器。按以下五章在现有主机部署 BeeSmart Agent 18.0.1.0.49；保留数据库、Filestore 和 Odoo 进程拓扑，仅修改本手册列出的必要配置。

命令依据 wd_agent manifest、Worker Containerfile、Worker 启动代码及产品依赖 Profile。Worker 构建命令与源码 README 一致。本文命令未在你的目标服务器执行；Python 解释器、配置路径和启动参数按实际进程核实，Odoo/Nginx 启停沿用宝塔当前管理方式。完整 Agent 部署包含 Linux Python Worker，不能省略第 2 章。

## 1. Python 和 Linux 系统依赖安装

### 1.1 从 Odoo 实际进程取得部署参数

通过现有网站代理配置找到 Odoo 监听端口，再用进程表定位对应的 Odoo 主进程。不要输出完整 cmdline 或完整 environ，以免泄露命令行凭据、API Key 或数据库密码：

```bash
sudo ss -ltnp
sudo ps -eo pid,ppid,user,comm | grep -E 'python|odoo'
```

从监听端口和父子进程关系确定主进程 PID，然后只读取必要字段：

```bash
export ODOO_PID='12345'   # 替换为实际 Odoo master PID

sudo ps -p "$ODOO_PID" -o pid,ppid,user,comm
sudo readlink -f "/proc/$ODOO_PID/exe"
sudo readlink -f "/proc/$ODOO_PID/cwd"
```

用以下脚本从实际进程中提取 Python argv、Odoo 脚本和安全白名单内的启动参数；它不会打印其他参数：

```bash
sudo python3 - "$ODOO_PID" <<'PY'
import os, pwd, sys
pid = sys.argv[1]
status = open(f"/proc/{pid}/status").read()
uid = int(next(line.split()[1] for line in status.splitlines() if line.startswith("Uid:")))
argv = open(f"/proc/{pid}/cmdline", "rb").read().decode().split("\0")
argv = [item for item in argv if item]
print("linux_user =", pwd.getpwuid(uid).pw_name)
print("python_argv0 =", argv[0] if argv else "")
for i, arg in enumerate(argv):
    if arg in ("-c", "--config") and i + 1 < len(argv):
        print("config =", argv[i + 1])
    elif arg.startswith("--config="):
        print("config =", arg.split("=", 1)[1])
    elif arg.endswith("/odoo-bin") or arg == "odoo-bin":
        print("odoo_bin =", arg)
    elif arg in ("-d", "--database", "--http-port", "--gevent-port",
                 "--workers", "--limit-time-real", "--addons-path", "--data-dir"):
        if i + 1 < len(argv):
            print(arg, "=", argv[i + 1])
    elif any(arg.startswith(name + "=") for name in (
        "--database", "--http-port", "--gevent-port", "--workers",
        "--limit-time-real", "--addons-path", "--data-dir"
    )):
        print(arg)
PY
```

读取进程环境时只显示运行环境所需变量，不要输出完整 environ：

```bash
sudo python3 - "$ODOO_PID" <<'PY'
import sys
env = open(f"/proc/{sys.argv[1]}/environ", "rb").read().decode(errors="replace").split("\0")
for item in env:
    key, sep, value = item.partition("=")
    if sep and key in ("HOME", "VIRTUAL_ENV", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS"):
        print(f"{key}={value}")
PY
```

据输出设置部署变量。`/proc/$ODOO_PID/exe` 用于核实底层 Python 二进制；`ODOO_PYTHON` 应使用进程 cmdline 中的 Python argv[0] 路径，以保留虚拟环境入口，并用 `VIRTUAL_ENV`、`sys.prefix` 确认环境。HOME、XDG_RUNTIME_DIR 和可用的用户 bus 地址以进程环境为准。Odoo 配置路径、odoo-bin 和启动参数以 master 进程及宝塔当前启动配置为准：

```bash
export ODOO_USER='odoo'                           # 实际进程用户
export ODOO_GROUP='odoo'                          # id -gn "$ODOO_USER" 的结果
export ODOO_UID="$(id -u "$ODOO_USER")"
export ODOO_HOME='/var/lib/odoo'                  # 实际 HOME；未设置时用 getent passwd 核实
export ODOO_PYTHON='/opt/odoo/venv/bin/python'    # python_argv0；保留实际虚拟环境入口
export ODOO_BIN='/opt/odoo/odoo/odoo-bin'         # 实际 odoo-bin
export ODOO_CONF='/etc/odoo/odoo.conf'            # 实际 -c/--config
export ODOO_DATA_DIR='/var/lib/odoo'               # 实际 data_dir
export ODOO_XDG_RUNTIME_DIR='/run/user/1001'       # 实际进程的 XDG_RUNTIME_DIR；按输出替换
export ODOO_DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1001/bus' # 仅在进程实际设置时填写
export BACKUP_ROOT='/var/backups/beesmart-agent'   # 受保护的备份位置
export ODOO_DB='beesmart_prod'                    # 实际数据库
export ADDONS_DIR='/opt/odoo/custom-addons'       # 将 wd_agent 放置于此
export DOMAIN='agent.example.com'                 # 现有宝塔网站域名

id "$ODOO_USER"
getent passwd "$ODOO_USER"
sudo -u "$ODOO_USER" "$ODOO_PYTHON" -c 'import sys; print("executable=", sys.executable); print("prefix=", sys.prefix); print("base_prefix=", sys.base_prefix)'
sudo -u "$ODOO_USER" "$ODOO_PYTHON" --version
sudo -u "$ODOO_USER" "$ODOO_PYTHON" -m pip --version
test -f "$ODOO_BIN"
test -r "$ODOO_CONF"
```

检查配置时只显示 Agent 需要的非密钥参数：

```bash
sudo grep -nE '^(data_dir|addons_path|db_name|http_port|gevent_port|workers|proxy_mode|limit_time_real|logfile)[[:space:]]*=' "$ODOO_CONF"
```

### 1.2 安装系统工具和 Python 依赖

```bash
sudo apt update
sudo apt install -y ca-certificates curl rsync
```

wd_agent manifest 声明 openai。onlyoffice_odoo Connector 使用 PyJWT。当前依赖 Profile 的版本为 openai 2.54.0、PyJWT 2.15.1。使用 Odoo 实际进程所用的 Python 安装：

```bash
sudo "$ODOO_PYTHON" -m pip install 'openai==2.54.0' 'PyJWT==2.15.1'
sudo -u "$ODOO_USER" "$ODOO_PYTHON" -m pip check
sudo -u "$ODOO_USER" "$ODOO_PYTHON" -c 'import openai, jwt; print("openai", openai.__version__); print("PyJWT", jwt.__version__)'
```

版本来自当前依赖 Profile，manifest 本身未固定版本。pip check 失败时，先处理当前 Odoo Python 环境中的依赖冲突。

## 2. Rootless Podman 安装配置及 Worker Image 构建部署

Worker 必须由 Odoo 的非 root 服务账号运行 rootless Podman。Worker 镜像也必须预先构建在同一账号的镜像存储中；Runtime 使用本地镜像，不在线拉取。

### 2.1 安装 Podman 并让宝塔启动的 Odoo 进程使用 Rootless 环境

```bash
sudo apt install -y podman uidmap slirp4netns fuse-overlayfs
command -v podman
podman --version
sudo grep -E "^$ODOO_USER:" /etc/subuid /etc/subgid || true
```

若 Odoo 用户在 /etc/subuid、/etc/subgid 均无条目，且 100000-165535 未分配给其他用户，再添加：

```bash
sudo usermod --add-subuids 100000-165535 "$ODOO_USER"
sudo usermod --add-subgids 100000-165535 "$ODOO_USER"
```

Rootless Podman 必须由实际 Odoo Linux 用户启动。先核实当前进程的 HOME、XDG_RUNTIME_DIR 和用户 runtime session。若需要补充环境变量，在宝塔现有 Odoo 项目的启动命令或启动脚本中、原有 Odoo 命令之前设置；保留宝塔已有的进程管理方式，不创建 Odoo unit 或其他进程管理服务：

```bash
export HOME='/var/lib/odoo'                  # 使用实际服务用户 home
export XDG_RUNTIME_DIR='/run/user/1001'       # 填写实际 Odoo 进程使用的值
export PATH="/usr/bin:/bin:$PATH"
# 若原 Odoo 进程设置了 DBUS_SESSION_BUS_ADDRESS，在宝塔启动环境中保留原值。
```

`XDG_RUNTIME_DIR` 必须是该 Odoo 用户真实、有效的 runtime 目录，属主为 ODOO_USER 且权限为 0700。不要通过 `mkdir` 手工伪造该目录：目录本身不能建立登录 session 或用户 bus。先确认实际目录和 session：

```bash
sudo stat -c 'owner=%U:%G mode=%a path=%n' "$ODOO_XDG_RUNTIME_DIR"
sudo test -S "$ODOO_XDG_RUNTIME_DIR/bus" && echo 'user bus socket present'
```

当 Podman 使用 systemd cgroup manager 时，cgroup v2 还要求有效的 Odoo 用户 runtime session；这是容器 cgroup 管理要求，不表示 Odoo 由 systemd 管理。宝塔启动的 Odoo 进程必须继承实际有效的 HOME、XDG_RUNTIME_DIR、PATH 及原本存在的 DBUS_SESSION_BUS_ADDRESS。仅设置 XDG_RUNTIME_DIR 不能代替有效 session。若当前宝塔启动上下文不提供有效 session，Rootless Worker 检查应判为未就绪；在宝塔现有启动上下文内解决，不切换 rootful、不修改 cgroup manager、不增加新的进程管理服务。启动后用第 5 章的 `/proc` 检查确认环境确实进入 Odoo 进程。

在宝塔现有启动环境具备有效 runtime session 后，以同一 Odoo 用户和环境变量核验 Rootless Podman。单纯用 sudo -u 切换用户不一定会建立有效 session；检查命令显式传入从 Odoo 进程确认的值：

若 Odoo 进程实际设置了 `DBUS_SESSION_BUS_ADDRESS`，保留上面的环境变量并传入以下命令；若没有该变量，从命令中删除对应的 `DBUS_SESSION_BUS_ADDRESS=...` 行，不要传入空值。

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  DBUS_SESSION_BUS_ADDRESS="$ODOO_DBUS_SESSION_BUS_ADDRESS" \
  /usr/bin/podman info --format '{{.Host.Security.Rootless}}'
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  DBUS_SESSION_BUS_ADDRESS="$ODOO_DBUS_SESSION_BUS_ADDRESS" \
  /usr/bin/podman unshare cat /proc/self/uid_map
```

第一条应输出 true。若 Podman 不在 /usr/bin/podman，使用 command -v podman 的绝对路径。

### 2.2 构建 Worker Image

源码 Containerfile 使用 Python 3.11 slim，复制 local_python_worker.py 到 /opt/wd_agent，以 UID/GID 65532:65532 运行。仓库未固定基础镜像 digest；以下使用 tag，部署记录须保存实际 digest。

WD_AGENT_SOURCE 指向批准发布源码中的 wd_agent 目录：

```bash
export WD_AGENT_SOURCE='/srv/releases/beesmart-agent/wd_agent'  # 替换
test -f "$WD_AGENT_SOURCE/__manifest__.py"
test -f "$WD_AGENT_SOURCE/tools/linux-worker/Containerfile"
test -f "$WD_AGENT_SOURCE/tools/local_python_worker.py"
grep -n '"version"' "$WD_AGENT_SOURCE/__manifest__.py"
```

以 Odoo 服务账号拉取基础镜像并构建：

```bash
export WORKER_IMAGE='localhost/wd-agent-worker:18.0.1.0.49'
export PODMAN='/usr/bin/podman'   # 路径不同时替换
export PYTHON_BASE_IMAGE='docker.io/library/python:3.11-slim'

sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" pull "$PYTHON_BASE_IMAGE"

sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  /bin/sh -c 'cd "$1/tools" && exec "$2" build --pull=never --build-arg PYTHON_BASE_IMAGE="$3" -f linux-worker/Containerfile -t "$4" .' \
  sh "$WD_AGENT_SOURCE" "$PODMAN" "$PYTHON_BASE_IMAGE" "$WORKER_IMAGE"

sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" image inspect "$WORKER_IMAGE" --format 'id={{.Id}} digest={{.Digest}} user={{.Config.User}} entrypoint={{.Config.Entrypoint}}'
```

保存基础镜像 digest、Worker image ID/digest、源码版本和构建时间。只记 tag 不足以追溯镜像内容。

### 2.3 Worker 启动探针

探针使用产品关键隔离参数启动 Worker。无效启动帧用于确认进程已启动并返回协议错误；它不是完整业务任务验证。

```bash
printf '{"type":"invalid"}\n' >/tmp/wd-agent-worker-smoke.jsonl
set +e
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" run --rm --interactive --attach=stdin --attach=stdout --attach=stderr \
  --pull=never --sig-proxy=true --timeout 10 --network=none --read-only \
  --cap-drop=all --security-opt=no-new-privileges "$WORKER_IMAGE" \
  </tmp/wd-agent-worker-smoke.jsonl >/tmp/wd-agent-worker-smoke.out 2>&1
WORKER_RC=$?
set -e
cat /tmp/wd-agent-worker-smoke.out
test "$WORKER_RC" -eq 2
grep -F '"error_type":"invalid_start_request"' /tmp/wd-agent-worker-smoke.out
```

Worker 进程 CPU 时间上限为 30 秒，并限制文件大小、core dump、打开文件数。Podman 容器默认最长运行 60 秒。产品已验证的 Ubuntu 24 rootless Podman 资源基线为内存 256 MiB、CPU 1 核、PIDs 64；第 4 章安装模块后按此基线写入 Odoo 系统参数。

在模块安装前确认目标主机能应用同一 cgroup 基线：

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" run --rm --pull=never --network=none --read-only --cap-drop=all \
  --security-opt=no-new-privileges --memory=256m --cpus=1 --pids-limit=64 \
  --entrypoint=python3 "$WORKER_IMAGE" -I -c \
  'from pathlib import Path; print("memory.max="+Path("/sys/fs/cgroup/memory.max").read_text().strip()); print("cpu.max="+Path("/sys/fs/cgroup/cpu.max").read_text().strip()); print("pids.max="+Path("/sys/fs/cgroup/pids.max").read_text().strip())'
```

预期分别为 268435456、100000 100000、64。数值不符或 Podman 拒绝限值时，先解决目标 Linux/cgroup 配置；不要移除限值或改用更宽松参数。

## 3. Odoo.conf、Nginx 及 Agent Worker 参数配置

### 3.1 Odoo.conf

只检查和修改 Agent 必需项，保留现有数据库连接、data_dir、日志及有效服务参数：

| 参数 | 处理 |
|---|---|
| limit_time_real | 必须为 1800；不符时修改。 |
| proxy_mode | Odoo 已经由 Nginx 代理且当前为 True 时保留；否则设为 True。 |
| addons_path | 保留原生路径，并确保包含 wd_agent 与 onlyoffice_odoo 所在目录。 |
| workers、http_port、gevent_port | 保留现有值，不为 Agent 强制调整 workers 数量或 Odoo 端口。 |

在现有 [options] 段修改必要项，不要覆盖整份配置：

```ini
[options]
proxy_mode = True
limit_time_real = 1800
; 保留现有 addons_path，并在末尾追加自定义 addon 目录
; addons_path = <现有原生 addons 路径>,<自定义 addons 路径>
```

编辑前备份配置：

```bash
sudo cp -a "$ODOO_CONF" "$ODOO_CONF.bak.$(date +%Y%m%d%H%M%S)"
sudoedit "$ODOO_CONF"
```

### 3.2 通过宝塔修改现有 Nginx 代理

在宝塔现有 Odoo 网站的配置中修改反向代理，不新建网站或替换现有 server、TLS、upstream、WebSocket 和转发头。将转发 Odoo 的现有配置超时设为至少 1800 秒；已达到则保留：

```nginx
proxy_read_timeout 1800s;
proxy_send_timeout 1800s;
```

在现有处理 Agent SSE 路由 /wd_agent/send 的 location 中增加：

```nginx
proxy_buffering off;
proxy_cache off;
```

如果现有配置没有该 location，在宝塔现有站点配置中新增精确路由，并复制该网站已有的 Odoo proxy_pass 和转发头；只额外加入上述 SSE 和 1800 秒超时指令。wd_agent 响应本身也带 X-Accel-Buffering: no。

保存并应用配置时使用宝塔当前网站配置的检查/重载方式。重载后验证：

```bash
curl -sS -o /dev/null -w '%{http_code}\n' "https://$DOMAIN/web/login"
```

登录页应返回 HTTP 200。Agent SSE 路由依据当前 controller；Odoo 反向代理说明见 [Odoo 18 部署文档](https://www.odoo.com/documentation/18.0/administration/on_premise/deploy.html)。

### 3.3 保留现有 ONLYOFFICE，设置 Provider

ONLYOFFICE Docs 和 Odoo connector 已正常运行时，不重新配置 URL、JWT 或 TLS。只确认 wd_agent 所依赖的 onlyoffice_odoo addon 仍在 addons_path 内并已安装。

模块安装后，系统管理员在 Odoo Settings → BeeSmart Agent 中配置 OpenAI API Key 和 Model ID；Model ID 必填并按配置原样发送，不能依赖默认模型。API Base URL 可留空以使用 SDK 默认地址，也可填写受信任的 OpenAI-compatible 代理 URL（通常包含 `/v1`）。API Key 会发送到配置的 Base URL；密钥只在 Odoo 管理界面输入，不放入 shell 命令。

Hosted Code Interpreter 由 Responses API 托管，不需安装本地服务或额外 Python 包；实际可用性取决于 Provider 账户和所选模型。BeeSmart Agent 的 Hosted Code Interpreter 服务端开关默认关闭，须由系统管理员在 Settings → BeeSmart Agent → Runtime Capabilities 中单独启用。关闭时不会向 Agent 提供 Hosted Code Interpreter 或相关记录导出能力，文件上传和输出文件读取也会被服务端拒绝。

Local Data Workspace 同样由独立系统开关控制，默认关闭。启用后，Agent 才能使用本地临时 Dataset、Worker 数据处理及 Dataset 结果视图；关闭后新请求不可创建或读取这些资源，现有 Dataset 也会被拒绝读取。重新启用不会恢复已撤销的数据权限；每次访问仍按当前授权、Owner、Run 和 TTL 检查。

## 4. wd_agent 模块安装及宝塔进程启停

### 4.1 核对发布 addon

先核对已交付的发布包；不要在 Odoo 服务运行时覆盖正在使用的 addon 源码：

```bash
test -f "$WD_AGENT_SOURCE/__manifest__.py"
test -f "$WD_AGENT_SOURCE/hooks.py"
grep -n '"version"' "$WD_AGENT_SOURCE/__manifest__.py"
sudo -u "$ODOO_USER" "$ODOO_PYTHON" -c 'import openai, jwt'
```

wd_agent manifest 硬依赖 onlyoffice_odoo。确认其 addon 已位于 odoo.conf 的 addons_path 中并已安装；正常运行的 ONLYOFFICE Docs 服务本身不代表 connector addon 已安装。已在其他 addons 目录的 connector 保持原位，不重复复制或配置。

### 4.2 停写、备份、安装和宝塔启动

Odoo 的停止、启动、重启和日志查看均通过宝塔当前 Odoo 项目管理入口完成。以下命令只用于核验、备份和停机期间的模块 CLI 操作，不控制常驻 Odoo 进程。

先备好发布包、Python 依赖和 Worker 镜像，并编辑所需配置；此时不要覆盖正在使用的 addon 源码。进入维护窗口后，按顺序操作：

1. 通过宝塔现有 Odoo 管理入口停止该实例；若同一数据库/Filestore 还有独立 cron 或 Worker 进程，也一并停止。
2. 确认 Odoo 写入进程已退出后，备份数据库和同一时点的 Filestore。
3. 验证备份可读，在 Odoo 停止状态下部署 addon 源码并运行模块安装或升级。
4. 模块成功后配置 Worker 参数。
5. 通过宝塔原有管理入口启动 Odoo；读取宝塔现有日志。Nginx 已修改时通过宝塔应用网站配置，再检查网页。

停止后核实旧 PID 已退出：

```bash
if sudo kill -0 "$ODOO_PID" 2>/dev/null; then
  sudo ps -p "$ODOO_PID" -o pid,ppid,user,comm
  echo 'Odoo PID is still running; do not continue.' >&2
  exit 1
else
  echo 'Odoo PID has exited.'
fi
```

若仍有进程，先通过宝塔停止该实例及相关写入进程，不要开始备份或升级。

在停写状态下备份 PostgreSQL 和匹配的 Filestore：

```bash
export BACKUP_DIR="$BACKUP_ROOT/$(date +%Y%m%d-%H%M%S)"
sudo install -d -o "$ODOO_USER" -g "$ODOO_GROUP" -m 0700 "$BACKUP_DIR"
sudo -u "$ODOO_USER" pg_dump -Fc --dbname="$ODOO_DB" --file="$BACKUP_DIR/$ODOO_DB.dump"
sudo install -d -o "$ODOO_USER" -g "$ODOO_GROUP" -m 0700 "$BACKUP_DIR/filestore/$ODOO_DB"
sudo -u "$ODOO_USER" rsync -a --numeric-ids \
  "$ODOO_DATA_DIR/filestore/$ODOO_DB/" "$BACKUP_DIR/filestore/$ODOO_DB/"
sudo -u "$ODOO_USER" pg_restore -l "$BACKUP_DIR/$ODOO_DB.dump" >/dev/null
sudo du -sh "$BACKUP_DIR/$ODOO_DB.dump" "$BACKUP_DIR/filestore/$ODOO_DB"
```

pg_dump 使用 Odoo 用户可用的 PostgreSQL 认证；远程或非默认连接按现有 db_host、db_port、db_user 增加参数，并通过已批准的 .pgpass/PGSERVICE 提供凭据，不把密码写进命令行。核实 dump 清单和 Filestore 目录后再继续。备份失败时不升级。

部署 addon 文件：

```bash
sudo install -d -o root -g "$ODOO_GROUP" -m 0750 "$ADDONS_DIR/wd_agent"
sudo rsync -a "$WD_AGENT_SOURCE/" "$ADDONS_DIR/wd_agent/"
sudo chown -R root:"$ODOO_GROUP" "$ADDONS_DIR/wd_agent"
sudo find "$ADDONS_DIR/wd_agent" -type d -exec chmod 0750 {} +
sudo find "$ADDONS_DIR/wd_agent" -type f -exec chmod 0640 {} +
```

首次安装 wd_agent：

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$ODOO_PYTHON" "$ODOO_BIN" -c "$ODOO_CONF" -d "$ODOO_DB" \
  -i wd_agent --stop-after-init
```

已安装 wd_agent 时升级：

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$ODOO_PYTHON" "$ODOO_BIN" -c "$ODOO_CONF" -d "$ODOO_DB" \
  -u wd_agent --stop-after-init
```

非零退出或日志出现模块/迁移异常时，不在宝塔启动 Odoo；保存 CLI 输出并先解决异常。升级命令退出成功后，按下一节设置 Worker 参数，再通过宝塔启动原有 Odoo 项目。

### 4.3 模块安装后设置 Worker 参数

这是数据库中的 Odoo 系统参数，所以必须在 wd_agent 首次安装/升级成功后设置。值采用已验证的 Linux Ubuntu 24 rootless Podman 基线：256 MiB、1 CPU、64 PIDs。

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$ODOO_PYTHON" "$ODOO_BIN" shell -c "$ODOO_CONF" -d "$ODOO_DB" --no-http <<'PY'
params = env["ir.config_parameter"].sudo()
params.set_param("wd_agent.worker_image", "localhost/wd-agent-worker:18.0.1.0.49")
params.set_param("wd_agent.worker_podman_binary", "/usr/bin/podman")
params.set_param("wd_agent.worker_container_timeout_seconds", "60")
params.set_param("wd_agent.worker_memory_limit", "256m")
params.set_param("wd_agent.worker_cpus_limit", "1")
params.set_param("wd_agent.worker_pids_limit", "64")
env.cr.commit()
print("Worker parameters saved")
PY
```

镜像 tag 必须与第 2 章构建的值相同；Podman 路径不是 /usr/bin/podman 时同步修改参数。启动前确认当前 Odoo 运行环境对应用户的 rootless store 内存在该镜像：

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" image exists "$WORKER_IMAGE"
```

然后通过宝塔原有 Odoo 管理入口启动实例。启停、重启和日志查看继续使用宝塔现有方式，不创建额外 Odoo 管理方式。宝塔正常启动后再查看其现有日志并检查 Web 页面。

首次安装时 post_init_hook 运行已有静态知识导入器，将源码中的 Public Mapping 和 Public Skill 初始化到当前数据库。升级不会从其他数据库复制知识目录记录。

### 4.4 数据库内的初始设置

以 Odoo 系统管理员登录后完成：

1. Settings → BeeSmart Agent：配置 API Key、Model ID 和可选 API Base URL；确认 Model ID 非空，Base URL 留空时沿用 SDK 默认地址。Runtime Capabilities 中 Hosted Code Interpreter 与 Local Data Workspace 均默认关闭；仅在目标环境明确需要且获准后分别启用，两个开关互不联动。
2. Agent Security → Object Access Rights：只为已批准的直接数据访问模型配置 Active Read，不授予未批准的模型或 Create/Write/Unlink。Agent Object Read 是面向所有 Agent 用户的模型级能力配置，不按用户或用户组区分；每次直接读取还必须同时通过当前 Odoo 用户 ACL 与 Record Rules，即 Agent Object Read 与当前用户 Odoo 权限取交集。授权遵循 [ERP Agent Security Policy v1.4](../design/ERP-Agent-Security-Policy-v1.4.md)。
3. Business API Access：仅授权可信代码已注册的 API，不要求为 API 涉及的模型配置 Agent Object grant。此路径独立于 Agent Object Access；API 使用当前用户 ORM 时由 Odoo 执行原生 ACL/Record Rules，API 若使用受控 sudo 则必须由 API 自身完整授权调用者、操作与返回数据范围。
4. ONLYOFFICE 已正常运行时不改其配置。公共知识包、模型价格和月预算仅按目标环境实际需要，通过各自现有 Odoo 管理界面维护。

## 5. 安装结果检查

保存命令输出、模块日志和 UI 核验结果。

### 5.1 宝塔进程、Nginx 和网页登录

通过宝塔现有 Odoo 项目页面确认实例运行并从同一页面查看日志。也可用进程表确认 PID、父进程和 Linux 用户；从 Odoo 配置文件确认 logfile 路径：

```bash
sudo ps -eo pid,ppid,user,comm | grep -E 'python|odoo'
sudo ss -ltnp
sudo grep -nE '^(logfile|http_port|gevent_port|limit_time_real)[[:space:]]*=' "$ODOO_CONF"
curl -sS -o /dev/null -w 'login_http=%{http_code}\n' "https://$DOMAIN/web/login"
```

预期：宝塔显示 Odoo 运行，现有站点登录页返回 HTTP 200。用宝塔查看对应实例最近启动日志；若 logfile 指向具体文件，可运行 tail -n 200 指定路径。

将 PID 替换为宝塔启动后的 Odoo master PID，确认实际启动环境没有丢失。仅输出允许检查的变量，不要打印完整进程环境：

```bash
export ODOO_PID='23456'  # 宝塔启动后重新确认 PID
sudo readlink -f "/proc/$ODOO_PID/exe"
sudo python3 - "$ODOO_PID" <<'PY'
import sys
env = open(f"/proc/{sys.argv[1]}/environ", "rb").read().decode(errors="replace").split("\0")
for item in env:
    key, sep, value = item.partition("=")
    if sep and key in ("HOME", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS"):
        print(f"{key}={value}")
PY
sudo stat -c 'owner=%U:%G mode=%a path=%n' "$ODOO_XDG_RUNTIME_DIR"
```

`/proc/$ODOO_PID/exe` 应与步骤 1 核实的解释器一致；若使用虚拟环境，以启动 argv[0] 和 `sys.prefix` 确认其入口及环境。runtime 目录属主和权限应为 ODOO_USER 与 0700。宝塔查看日志及所有启停操作仍使用宝塔入口。

### 5.2 模块版本、知识目录、参数和 Odoo 配置

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$ODOO_PYTHON" "$ODOO_BIN" shell -c "$ODOO_CONF" -d "$ODOO_DB" --no-http <<'PY'
from odoo.tools import config
module = env["ir.module.module"].sudo().search([("name", "=", "wd_agent")], limit=1)
print("module_state=", module.state, "module_version=", module.latest_version)
docs = env["wd.agent.knowledge.document"].sudo()
print("public_mappings=", docs.search_count([("kind", "=", "mapping"), ("visibility", "=", "public")]))
print("public_skills=", docs.search_count([("kind", "=", "skill"), ("visibility", "=", "public")]))
params = env["ir.config_parameter"].sudo()
print("model_id=", params.get_param("wd_agent.model_id"))
print("openai_api_key_configured=", bool(params.get_param("wd_agent.openai_api_key")))
for key in ("wd_agent.hosted_ci_runtime_enabled", "wd_agent.local_data_workspace_enabled"):
    enabled = str(params.get_param(key, "False")).strip().lower() in {"1", "true", "yes", "on"}
    print(key, "=", enabled)
for key in (
    "wd_agent.worker_image",
    "wd_agent.worker_podman_binary",
    "wd_agent.worker_container_timeout_seconds",
    "wd_agent.worker_memory_limit",
    "wd_agent.worker_pids_limit",
    "wd_agent.worker_cpus_limit",
):
    print(key, "=", params.get_param(key))
print("limit_time_real=", config["limit_time_real"])
print("workers=", config["workers"], "gevent_port=", config["gevent_port"])
PY
```

预期：wd_agent 为 installed、版本 18.0.1.0.49；静态目录至少 6 个 Public Mapping 和 5 个 Public Skill；Provider Key 已配置（仅输出布尔值）；Worker image、Podman 路径和资源参数与第 4 章一致；Hosted CI 与 Local Data Workspace 参数缺失或为 false 时均保持关闭；解析到 limit_time_real=1800。workers、http_port 和 gevent_port 保持目标环境原有值。存在额外知识时目录数会更高。

### 5.3 Worker rootless 镜像

以下命令需沿用第 2.1 节确认的 Odoo 用户 runtime 环境。若 Odoo 进程实际设置了 `DBUS_SESSION_BUS_ADDRESS`，在每条 `env` 命令中追加 `DBUS_SESSION_BUS_ADDRESS="$ODOO_DBUS_SESSION_BUS_ADDRESS"`；若进程没有该变量，不要设置为空值。`sudo -u` 探针通过不替代 Odoo 进程自身环境和 Worker 集成核验。

```bash
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" info --format 'rootless={{.Host.Security.Rootless}}'
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" image exists "$WORKER_IMAGE"
sudo -u "$ODOO_USER" env HOME="$ODOO_HOME" XDG_RUNTIME_DIR="$ODOO_XDG_RUNTIME_DIR" \
  "$PODMAN" image inspect "$WORKER_IMAGE" --format 'id={{.Id}} user={{.Config.User}}'
```

预期：rootless 为 true，image exists 退出码为 0，Worker 镜像用户为 65532:65532。镜像若只在 root 或其他账号的 store 中，须以 Odoo 用户重建。

### 5.4 浏览器中的 Agent 检查

1. Settings 中 API Base URL 符合出站路由，API Key 和 Model ID 已配置；页面和日志不泄漏密钥。
2. ONLYOFFICE 能从 Odoo 访问 Docs，Docs 能回调 Odoo，并能打开已授权 Office 附件的只读预览。
3. Knowledge Catalog 中有静态公共知识；Object Read 和 Business API Access 符合目标范围。
4. 使用获批测试用户提交受控 Agent 任务，确认模型响应、Thread/Run 和 Usage 记录。
5. 再执行一个明确使用 Local Python Worker 的受控任务，确认本地数据集执行并返回结果。此步骤会调用配置的模型；记录实际模型、任务、Worker 日志和 Usage。

第 2.3 节只证明 Worker 进程可启动，不替代 Odoo-to-Worker 端到端验证。检查失败时保存 Odoo/Nginx/Podman 日志、源码版本、镜像 digest 和命令输出；不要切换 rootful Podman、启用特权容器或在任务运行时拉取镜像。
