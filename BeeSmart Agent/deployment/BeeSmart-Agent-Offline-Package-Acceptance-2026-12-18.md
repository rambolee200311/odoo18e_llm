# BeeSmart Agent 离线安装包 Ubuntu 最小差异升级验收

日期：2026-12-18（Asia/Shanghai）  
标准部署包：`wd_agent 18.0.1.0.49`  
升级验收版本：`wd_agent 18.0.1.0.50`（仅限本次隔离测试，不是生产部署包）

## 验收结论

**通过。** `.49` 离线包在指定 Ubuntu 验收主机的临时数据库完成安装；`.49 → .50` 升级识别出仅模块源码及 Odoo 模块版本变化，其他依赖、Worker、配置与服务均跳过；同版本 `.50` 再次执行输出 `UPGRADE_RESULT=NO_CHANGES`，没有新增备份或重启测试服务。

`.50` 包只变更一处 Python 注释和模块版本标识。部署安装器另有一项最小差异检测修正，说明见“异常及修复”。未修改业务逻辑、未调用真实 LLM、未访问生产数据库，也未向生产环境发布任何包。

## 包及构建

| 项目 | `.49` 标准部署包 | `.50` 验收包 |
|---|---|---|
| 文件 | `BeeSmart-Agent-18.0.1.0.49-linux-amd64-offline-cc-sec-01-20261218.tar.gz` | `BeeSmart-Agent-18.0.1.0.50-linux-amd64-offline-minimal-diff-test-20261218.tar.gz` |
| SHA256 | `53bb2fe5de8041d961da54ec8c9ec8f4ef97dbc312157ba33e86ba79ae13e807` | `1315890aa9fed507ff416eac549f8b7ee25febaa9ec3f227c9fe2a1311fec869` |
| 字节数 | 94,359,859 | 94,359,946 |
| 模块源码树 SHA256 | `073f29a3b2daea19ed75037d16c629ba16eefa6e17efbc2c0d77c721ccc028e6` | `2574aea4c92114ca0d76a75676bf01eb5dd99aa156a767ccf2570f01f7945f1c` |
| Worker | `localhost/wd-agent-worker:18.0.1.0.41` | `localhost/wd-agent-worker:18.0.1.0.41` |

两个包的模块目录各含 103 个文件；文件比较确认 `.50` 相对 `.49` 只有 `__manifest__.py` 版本号和 `models/agent_access.py` 一行注释变化。94 个 Debian 包、16 个 CPython 3.12 Wheel、Worker 镜像归档的逐文件 SHA256 全部相同。两个包均在 Ubuntu 验收机以 `verify.sh --checksums-only` 验证通过。

使用现有 `prepare.sh --repack --include-deployment-tools` 构建。`.49` 重打包耗时 2.529 秒；最终 `.50` 重打包耗时 2.493 秒。`.50` 来源记录为提交 `6ea939c`、工作树 `dirty`。`.50` 包不列入正式部署哈希清单。

## 主机及隔离边界

- 主机：`3.79.7.8`（内部主机名 `ip-172-31-37-109`），Ubuntu 24.04.5 LTS，amd64。
- 测试数据库：新建 `bsa_ccsec01_4950_20261218`，数据库角色沿用 Odoo 测试角色。测试没有连接现有业务库。
- 测试写入目录：`/tmp/bsa-ccsec01-upgrade-20261218/work`。临时 Odoo 配置及测试 Python 3.12.3 venv 均置于该目录；原 Odoo 代码和原 venv 只读，锁定依赖的变更只写入临时 venv。
- Odoo 源码入口复用主机现有 `/www/wwwroot/odoo-18.0/odoo/odoo-bin`；测试实例使用临时配置及端口 `18069/18072`。
- 验收前现有端口 `8069` 和 `8091` 分别由 Odoo 进程 PID `181611` 及 `267658/267667/267669` 监听。验收后仍由同一组 PID 监听。未停止、重启或写入这些实例。
- 测试前后均未改动既有数据库；验收期间只新增上述测试数据库。Nginx 配置编辑在隔离配置中关闭。
- 为允许安装器通过 Rootless Worker 检查，测试期间临时执行 `sudo loginctl enable-linger ubuntu`；结束后执行 `sudo loginctl disable-linger ubuntu`。`Linger` 恢复为原来的 `no`，现有 `user@1000.service` 持续 active。

## 实际执行与耗时

以下为验收主机上执行的主要命令。`TEST_CONF` 是临时配置，其中目标 Odoo 配置、端口、数据、附件、模块和备份目录均指向隔离路径。

```sh
cd /tmp/bsa-ccsec01-upgrade-20261218/work/package
./verify.sh --checksums-only
./detect.sh --config "$TEST_CONF"
sudo -n ./install.sh --config "$TEST_CONF"                 # 计划审阅
sudo -n ./install.sh --config "$TEST_CONF" --apply          # .49 首次安装
./verify.sh --config "$TEST_CONF"                           # .49 部署后检查

cd /tmp/bsa-ccsec01-upgrade-20261218/work/unpack50-r2/package
sudo -n ./install.sh --config "$TEST_CONF" --upgrade        # .49→.50 计划
sudo -n ./install.sh --config "$TEST_CONF" --upgrade --apply # .49→.50 升级
./verify.sh --config "$TEST_CONF"                           # .50 部署后检查
sudo -n ./install.sh --config "$TEST_CONF" --upgrade --apply # 同版本幂等检查
```

`.49` 前置测试数据库先安装其既有依赖 `onlyoffice_odoo`；随后写入唯一参数、联系人和权限用户作为数据保持哨兵。真实模型请求未执行。

| 阶段 | 结果 | 实际耗时 / 证据 |
|---|---|---|
| 安装器单元测试 | PASS | `test_deployment_tool.py` 45/45，0.842 秒 |
| `.49` 系统预检 | PASS | Ubuntu 24.04 amd64；94/94 系统包版本匹配；APT `NOT_REQUIRED`；无下载 |
| `.49` 首次安装 | PASS | 35.8 秒；完整测试数据库备份已创建 |
| `.49` 运行验证 | PASS | `/web/login` HTTP 200；`verify.sh` PASS；Worker 本地探针 2.059 秒 |
| `.49 → .50` 升级 | PASS | 21.8 秒；升级前数据库及配置备份已创建；模块版本变为 `.50` |
| `.50` 运行验证 | PASS | `/web/login` HTTP 200；`verify.sh` PASS；Worker 本地探针 2.087 秒 |
| `.50` 同版本重复升级 | PASS | 2.6 秒；输出 `UPGRADE_RESULT=NO_CHANGES`；备份数保持 2；测试进程 PID 不变、HTTP 200 |

## 组件变更口径

### `.49` 安装

更新：测试 venv 中 7 个锁定 Wheel（`anyio`、`idna`、`pydantic`、`pydantic_core`、`tqdm`、`typing-inspection`、`typing_extensions`）；`wd_agent` 源码和模块；临时 Odoo 配置中的 Agent addon 路径；测试数据库中的 Worker 参数。

跳过：94 个系统依赖（均已精确匹配）、Worker 镜像（镜像 ID 已匹配）、Nginx。

### `.49 → .50` 升级

安装计划确认 `18.0.1.0.49 → 18.0.1.0.50` 版本兼容，并检测到模块源码树哈希变化。

更新：模块源码；执行 Odoo `-u wd_agent` 模块升级。

跳过：全部 94 个系统依赖、全部 Python 锁定依赖、Worker Image、Odoo 配置、Worker 参数和 Nginx。未重启 Odoo；安装器只在测试实例停止期间执行模块升级，之后由验收操作启动临时 Odoo 做运行验证。

### `.50` 同版本重跑

计划显示 `module_action=skip`、`components_to_update=[]`、`no_changes=True`。未备份、未写入模块或配置、未重启服务。运行中的测试 Odoo PID 保持不变，页面继续 HTTP 200。

## 数据、权限和配置保持

升级完成后只读复核得到：

- `wd_agent` 安装版本：`18.0.1.0.50`；`onlyoffice_odoo` 仍为 `18.0.5.3.0`。
- 参数哨兵 `bsa_ccsec01.acceptance_sentinel=preserve-20261218` 保持不变。
- 联系人哨兵 ID `42`、名称 `CC-SEC-01 upgrade sentinel 20261218` 保持不变。
- 权限用户 ID `8` 仍属于 `base.group_user`。
- `.49` 安装后的 Odoo 临时配置 SHA256 `e85f6502ef1023db286fe66f3a2b75cf7b54ac41a6bc3c0f431fdba3ced20a0e` 在 `.50` 升级后不变。
- Python requirements lock 检查 PASS。主机已有 Rootless Worker 镜像 ID `768293bff2657572f4d4b946ceaeed28c00c1a1c32c1266b3fa4c15e52f3044c` 未改变。

## 人工操作与异常

按成功验收路径的成组操作计，人工干预共 **7 组**：2 次安装器交互确认、2 项隔离数据准备、2 次临时测试 Odoo 启动/停止周期、1 组临时 linger 启用/恢复。该计数按一次有目的的操作成组统计，不把每条 SSH 命令拆开计数；首次失败尝试及后续纠正另列为异常处理。

人工操作分类如下：

- 2 次安装器交互确认：`.49` 的 `INSTALL bsa_ccsec01_4950_20261218` 和 `.50` 的 `UPGRADE bsa_ccsec01_4950_20261218`。
- 2 项隔离数据准备：安装 `onlyoffice_odoo` 前置模块；写入唯一数据及权限哨兵。
- 2 次临时测试 Odoo 启动/停止周期：分别验证 `.49` 和 `.50`，只使用验收端口。
- 1 组临时会话设置变更：启用再关闭 `ubuntu` linger，最终恢复原值。
- 同版本无变化重跑没有要求额外输入确认。

发现并处理的情况：

1. 初次把确认文本通过 stdin 管道输入，安装器按设计拒绝非 TTY 确认；操作停在确认阶段，没有写入或备份。随后从交互 TTY 输入确认并成功完成安装。
2. 初次预检配置沿用包内 `www` Rootless 路径，和验收主机的 `ubuntu` UID 不符。只修改临时配置为 UID 1000 的实际 runtime、bus、subuid/subgid，重跑后预检 READY。
3. `.49` 安装后，第一次 `.50` 计划在临时 venv 与只读基础 venv 的 `.pth` 双发行包环境里重复识别出 7 个旧版本。修正版本盘点为按 `sys.path` 顺序取第一个发行包，重新构建 `.50` 包；最终计划明确跳过全部 Python 依赖，且实际升级也跳过。没有更改业务模块逻辑。
4. 一条哨兵回显语句使用了 Odoo 中不存在的 `xml_id` 字段，导致该次 shell 进程退出码为 1；此前写入已提交。随后只读重新查询确认联系人、用户和用户组关系均存在并保持。

## 保留范围与发布边界

验收主机保留本次唯一测试数据库、隔离工作目录和安装器日志，便于复查。安装器日志位于 `/var/log/beesmart-agent/`；没有保存真实 API Key 或模型配置。

`.49` 是本报告对应的标准离线部署包。`.50` 仅为升级差异测试包，不列入正式部署 SHA 清单，不应上传到生产环境。本次验收也不构成生产发布批准。
