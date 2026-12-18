# BeeSmart Agent 离线安装包兼容性与测试报告

日期：2026-12-15（Asia/Shanghai）  
模块：<code>wd_agent 18.0.1.0.41</code>  
验证范围：生产环境探测基线核对、Python 3.12.3 离线安装、升级、回滚和最终离线包校验。未连接或修改正式服务器，未更改网络策略，未调用模型。

## 结论

| 项目 | 结果 | 证据/限制 |
|---|---|---|
| PyJWT 2.13.0 | PASS | 生产探测报告显示当前 Python 已装 2.13.0、<code>pip check</code> 无破损依赖。<code>wd_agent</code> 无 PyJWT 导入或直接依赖。Python 3.12.3 隔离 venv 中的 2.13.0 编解码通过；离线安装后仍为 2.13.0。离线包不包含 PyJWT，也不升级它。 |
| Python Wheel 离线安装 | PASS | 生产 Python 3.12.3 基线；包内 16 个递归 Wheel，含 <code>openai==2.54.0</code> 及其依赖。安装器使用 <code>pip --no-index</code>。 |
| 全新安装 | PASS | AWS 测试服务器 Python 3.12.3，隔离数据库 <code>bsa_offline312_fresh</code> 安装到 .41；HTTP <code>/web/login</code> 为 200；首次安装回滚及测试库删除通过。 |
| 版本升级 | PASS | 隔离测试库从 .34 升级至 .41；Odoo HTTP 200；<code>verify.sh</code>、Rootless Worker 和模块版本检查通过。 |
| 数据库、Filestore 回滚 | PASS | 显式确认后恢复 .34 数据库、源文件及配置。合成 Filestore 标记恢复。首装回滚按第二次确认删除新建测试库。 |
| Worker | PASS | 离线加载 Linux amd64 镜像；Rootless Podman 4.9.3；镜像用户 <code>65532:65532</code>；镜像 digest <code>sha256:6ca5f37a38ef72db2d84c25385e6df381f4e5b6ba5dc3218962c82ce079e57ea</code>。 |
| Linux .deb 离线安装 | PASS（隔离容器） | 94 个包。Ubuntu 24.04.5 amd64、网络关闭容器中，缺失的 43 个包经 <code>dpkg -i</code> 和 <code>apt-get --no-download -f install</code> 安装；APT 修复阶段无下载、升级或删除，<code>dpkg --audit</code> 为 0。 |
| 生产系统包精确兼容 | 待生产只读探测 | 生产报告未采集 <code>gpgv</code> 及完整已安装包版本；本包 GPG 家族为 <code>2.4.4-2ubuntu17.6</code>，测试容器同版。下方附有生产服务器只读版本比较和 APT 模拟命令。不得据此声称生产端已完成验证。 |
| 生产 Rootless Podman 会话 | 待准备 | 生产探测显示 <code>www</code> 已有 subuid/subgid <code>165536:65536</code>，但 <code>/run/user/1001</code> 与用户 bus 均不存在。当前安装器无法验证或加载 Worker，需先按下方命令配置既有 <code>www</code> 用户会话环境。无需创建 Odoo systemd 服务。 |

**测试机与生产机差异：**测试机为 Ubuntu 24.04.5 amd64，生产探测为 Ubuntu 24.04.2 x86_64；两者同属 Noble，但不是同一安装状态。Odoo/DB 测试使用临时配置、端口和 <code>bsa_offline312_*</code> 前缀数据库。测试 DB 与角色已清理。为准备 Python 3.12.3 的隔离 Odoo venv，曾临时安装 <code>python3.12-dev</code> 和 <code>libpython3.12-dev</code>，测试后已移除；没有改动 8069、8091 服务或其配置。构建的 Worker 标签 <code>localhost/wd-agent-worker:18.0.1.0.41</code> 保留在测试用户的 Rootless Podman 镜像存储中；没有修改现有 Odoo Worker 配置，检查到 <code>odoo18e_llm</code> 仍指向 <code>18.0.1.0.15</code>。

## 最终离线包

- 文件：[BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-prod-baseline-20261215.tar.gz](dist/BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-prod-baseline-20261215.tar.gz)
- SHA256：<code>1ac375ac0c04ccab0e6a79a5b4ac0530446b88a6c7bf08bc207d934d4cba522e</code>
- 大小：94,496,311 bytes
- 内容：<code>wd_agent 18.0.1.0.41</code>、16 个 CPython 3.12 Wheel、94 个 Ubuntu 24.04 amd64 <code>.deb</code>、Linux amd64 OCI Worker 镜像及 <code>detect.sh</code>、<code>install.sh</code>、<code>verify.sh</code>、<code>rollback.sh</code>。
- 包内 <code>verify.sh --checksums-only</code>：PASS；SHA256 清单覆盖全部包文件。
- GPG 家族：<code>gpgv</code>、<code>gpg</code>、<code>gnupg</code>、<code>gnupg-utils</code>、<code>gpg-agent</code>、<code>gpgconf</code>、<code>gpgsm</code>、<code>dirmngr</code>、<code>keyboxd</code> 均为 <code>2.4.4-2ubuntu17.6</code>。
- 来源提交：<code>1bab8a2db10a5505dd1c3221ad6475e3294a66d4</code>；源码树 SHA256：<code>dc16e51c4165e1b70b2b7c1f36b15f6898126e2060aae0b2a110782efc526be7</code>；构建时工作树为 dirty，故这是可追溯测试构建，不是干净 Git 发布 Tag。
- 旧包保留在 dist 中，不覆盖；旧报告中的哈希不代表本次最终包。
- 本次 README 中文化后重建了外层归档和 SHA256 清单；除包内 README、构建工具中的 README 模板及 SHA256 清单外，其余 209 个包文件散列保持不变。Odoo 安装、升级和回滚验证针对相同代码及依赖内容。

## 生产探测报告对照

生产探测报告 <code>beesmart-environment-20261215-030238.txt</code> 确认：Ubuntu 24.04.2 x86_64、Odoo Python 3.12.3、模块目录 <code>/data/mymodules</code>、目标 Odoo 用户 <code>www</code>/UID 1001、subuid/subgid 已配置、Podman/uidmap/slirp4netns/fuse-overlayfs 缺失、<code>ca-certificates</code>/<code>curl</code>/<code>rsync</code> 已安装，OnlyOffice Connector 5.3.0 已存在。测试与构建均未改变这些生产主机状态。

生产报告同时显示 <code>www</code> 当前没有 <code>/run/user/1001</code> 或 DBus 用户 bus。部署包将按 <code>www</code> 的 Rootless Podman 会话加载 Worker；仅安装 Podman .deb 不会自动补出该会话。生产 <code>gpgv</code> 版本未知，因此在管理员跑完只读探测前，最终包不能标为“已确认可直接安装”。

## 运行记录与调用链路

真实 Odoo 模块安装没有调用模型或 Provider。调用链为：

1. <code>install.sh --apply</code> 校验归档、目标 Python、Odoo 配置、OnlyOffice addon、数据库状态和备份空间；要求逐字确认后备份数据库、Filestore、配置、现有模块目录、Python freeze 和 Worker 镜像。
2. 安装器在测试配置中跳过系统 .deb 阶段；Python 阶段只使用包内 Wheelhouse，并带 <code>--no-index</code>；Worker 阶段使用包内 OCI 归档，<code>--pull=never</code>，协议及资源检查使用 <code>--network=none</code>。
3. Odoo CLI 由隔离 Python 3.12.3 venv 调用，使用本机测试 PostgreSQL <code>127.0.0.1:5555</code>，以 <code>--stop-after-init --no-http</code> 安装或升级模块。
4. 另以临时 Odoo 进程启动隔离端口，检查 <code>/web/login</code> 与 <code>verify.sh</code>。进程完成后停止。
5. <code>rollback.sh</code> 经第二次逐字确认恢复升级前 DB 和 Filestore；首装回滚经单独 <code>DROP DATABASE</code> 确认删除新建测试库。

实际网络边界：本机安装器依赖解析为 <code>--no-index</code>，Worker 运行无需拉取并禁用容器网络，系统 .deb 阶段在断网容器验证。完整 Odoo CLI 测试仍需访问本机 PostgreSQL；没有发起 OpenAI 请求或其他外部依赖下载。未改变防火墙、Security Group、Zgate 或出站策略。

## PyJWT 2.13.0

<code>wd_agent</code> 源码没有 <code>jwt</code> import，运行依赖文件仅声明 <code>openai==2.54.0</code>；OpenAI 2.54.0 Wheel 元数据也不要求 PyJWT。生产环境已有 PyJWT 2.13.0，因此不把 PyJWT 放入 Agent Wheelhouse。安装器只安装 Agent 明确声明的直接依赖；测试确认已有 2.13.0 不会被替换。未强制升级到其他版本。

## 期间发现的问题和处理

1. 旧版报告曾记录 PyJWT 2.15.1 和 Python 3.11 Odoo 验证；这不是当前生产基线。本轮按生产实际 2.13.0 重新核验，不将旧版本作为要求。
2. 首个新归档的临时构建配置把 Wheelhouse 和 Worker 归档写到包目录之外。目录清点发现缺项后未发布该包；修正路径并重建，最终包确认有 16 Wheel、94 Deb、Worker 归档及全量 SHA256。
3. 首次真实 <code>install.sh</code> 执行发现依赖文件注释被误传给 pip。增加注释过滤及回归用例；定向测试现为 14/14 PASS，随后全新安装与升级均通过。
4. 首次 Odoo 测试配置漏掉 Odoo 18 addons 路径，造成 <code>web</code>/Timesheet 类别数据无法加载。仅修正 <code>/tmp</code> 测试配置为完整既有 addon 路径；不改 Odoo 源码。该次部分初始化库经包内显式回滚删除。
5. Ubuntu 24.04 上 <code>apt-get --no-download install /tmp/*.deb</code> 实际应用路径报错。安装器改为先 <code>dpkg -i</code>，再运行仍禁用下载的 <code>apt-get --no-download --no-install-recommends -y -f install</code>，并校验安装版本；网络关闭容器测试通过。此前 13 个定向用例通过，新增 requirements 注释回归后为 14/14。

## 生产管理员只读预检命令

将包上传并解压到临时目录，再检查生产当前 GPG 和系统包清单。以下操作只查询 dpkg 并运行 APT 模拟，不安装或升级系统包：

~~~bash
set -euo pipefail
archive=/path/to/BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-prod-baseline-20261215.tar.gz
work=$(mktemp -d /var/tmp/bsa-preflight.XXXXXX)
tar -xzf "$archive" -C "$work"
pkg="$work/package-final"
"$pkg/verify.sh" --checksums-only

for name in gpgv gnupg gnupg-utils gpg-agent gpg gpgconf gpgsm dirmngr keyboxd; do
  dpkg-query -W -f='${Package}\t${db:Status-Status}\t${Version}\t${Architecture}\n' "$name" 2>/dev/null || true
done

stage=$(mktemp -d /var/tmp/bsa-debs.XXXXXX)
set --
while IFS=$'\t' read -r name want arch file; do
  status=$(dpkg-query -W -f='${db:Status-Status}' "$name" 2>/dev/null || true)
  host=$(dpkg-query -W -f='${Version}\t${Architecture}' "$name" 2>/dev/null || true)
  printf '%s\tbundle=%s/%s\thost-status=%s\thost=%s\n' "$name" "$want" "$arch" "$status" "$host"
  if [[ "$status" != installed ]]; then
    cp "$pkg/system-debs/$file" "$stage/"
    set -- "$@" "$stage/$file"
  fi
done < "$pkg/SYSTEM-PACKAGES.tsv"

if (($#)); then
  sudo apt-get --no-download --no-install-recommends -s install "$@"
else
  echo 'All bundled package names are installed; review versions above.'
fi
~~~

如模拟计划试图更改已安装的共享系统包，先停止并提交输出；不要手工升级/降级它们。安装器也会拒绝会改动已安装包的计划。包版本与生产不匹配时，本包不会在线取件或修改网络策略。

## www Rootless Podman 会话预检

生产探测已证明 subuid/subgid 存在，但 runtime dir 和 bus 不存在。先执行只读检查：

~~~bash
id www
getent passwd www
grep '^www:' /etc/subuid /etc/subgid
loginctl show-user www -p Linger -p State -p RuntimePath
stat -c '%U:%G %a %n' /run/user/1001 2>&1 || true
test -S /run/user/1001/bus && echo USER_BUS_PRESENT || echo USER_BUS_MISSING
~~~

若管理员决定为现有 www 用户启用标准 systemd 用户会话（不创建 Odoo service），命令为：

~~~bash
sudo loginctl enable-linger www
sudo systemctl start user@1001.service
loginctl show-user www -p Linger -p State -p RuntimePath
stat -c '%U:%G %a %n' /run/user/1001
test -S /run/user/1001/bus
~~~

安装 Podman 后，以服务用户实际环境验证：

~~~bash
sudo -u www env \
  HOME="$(getent passwd www | cut -d: -f6)" \
  XDG_RUNTIME_DIR=/run/user/1001 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus \
  /usr/bin/podman info --format '{{.Host.Security.Rootless}}'
~~~

必须看到 <code>true</code>，且 runtime dir 属于 www、权限为 700、bus socket 存在，之后才可运行安装器。Odoo 启停仍由宝塔管理。

## OpenAI 配置及未验证项

- 管理员在 BeeSmart Agent 设置中配置 Base URL：<code>http://172.31.36.77:3132/v1</code>，并配置自己的 API Key 与 Model ID。部署包不写入这些值，不改 Runtime 路由逻辑、不增加 Zgate 强制路由，也不更改防火墙。
- 测试库没有保存 Provider 凭据或 Base URL，<code>verify.sh</code> 显示三项未配置；未发起模型请求，因此代理实际可达性及 Zgate 路由仍属未验证。
- 未在生产服务器执行任何命令。生产 <code>gpgv</code>/94 个系统包版本比较及 www 用户会话尚待管理员执行上述预检。

