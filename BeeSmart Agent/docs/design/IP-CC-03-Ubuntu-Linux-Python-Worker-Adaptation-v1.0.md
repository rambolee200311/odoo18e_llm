# IP-CC-03 — Ubuntu/Linux Python Worker Adaptation v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | IP-CC-03 |
| 版本 | v1.0 |
| 日期 | 2026-12-08 |
| 模块 | `wd_agent` |
| 基线 | 冻结 SRS v1.0、TDD v1.0、Implementation Plan v1.0 |
| 关联基线 | IP-CC-01 v1.0、IP-CC-02 v1.0、Prototype-01/02 已有实现与验证证据 |
| 状态 | Approved and Frozen；2026-12-08 |

## 1. 建设目标

为现有 Python Worker 提供 Ubuntu/Linux 上的最小运行适配。优先使用 Odoo 服务用户可启动的 rootless Podman 一次性容器，替换当前仅适用于 macOS 的 Worker 启动方式。

本 CC 的目标是让既有链路在 Linux 集成环境中继续工作：Odoo 读取当前 Run 的临时结果集，通过既有 JSON Lines IPC 提供数据页；Worker 执行模型生成的 Python 程序；父进程将输出写入新的 Local Data Workspace 结果集。Worker 不接触业务 ORM 或数据库。

本 CC 只做 L1 自动化测试和 L2 组件集成验证。真实用户任务及目标生产主机的 L3/L4 验收由 IP-CC-04 承担。本 CC 不包含业务数据正确性判断。

## 2. 设计原则与基线

### 2.1 上位约束

- LLM 负责理解任务并设计数据处理程序；Python 执行程序；Odoo 管理 ORM 权限、临时数据访问、结果保存及交付；用户判断业务结果。
- 复用 Odoo ORM、Python、现有 Local Data Workspace 及 View Generator，不建设数据处理引擎、脚本 DSL、任务规划器、业务结果验证器或额外的 Runtime 门禁。
- 执行隔离用于保护数据访问、权限及系统资源，不限制合法的数据处理方法；无法建立必要隔离时返回明确技术错误，不静默改为宿主机直接执行。
- 仅建设已确认的 Linux Worker 运行缺口，不发展为跨平台执行框架、容器管理平台或独立安全管理平台。

### 2.2 当前源码事实

当前实现位于 `wd_agent/models/local_script_executor.py` 与 `wd_agent/tools/local_python_worker.py`：

1. Executor 校验 `result_refs`、Run、所有者和 TTL，并在 Odoo Savepoint 中处理输出；失败时回滚新输出。
2. Worker 以一次性 Python 子进程运行，通过 stdin/stdout 交换 JSON Lines 消息；Worker 的 stdout 仅承载协议，脚本打印输出转至 stderr。
3. Worker RPC 仅包含 Schema/数据页读取和结果集建立、分批写入、完成等操作；父进程负责读写临时结果行，Worker 无 Odoo import、Environment 或数据库连接。
4. 现有父进程保留超时、消息大小、查询时间及批次约束；Worker 保留 CPU、文件大小、core dump 和打开文件数限制。当前代码没有容器级 memory/PID 配额。
5. `_run_worker` 目前要求 `sys.platform == "darwin"` 和 `sandbox-exec`。Linux 主机因此无法使用该启动路径；不能将 macOS 原型通过的结果视为 Linux 或生产环境验收证据。

## 3. 建设范围

### 3.1 纳入范围

1. 在正式实施前核实并记录目标 Ubuntu/Linux 集成主机及 Odoo 服务用户的实际条件，见第 4 节。
2. 为现有 Worker 增加最小 Linux 启动器：由 Odoo 服务用户直接调用 rootless Podman CLI，启动一次性 Worker 容器；不使用 `sudo`、rootful Podman 或 Podman socket。
3. 提供最小、可复现的 Worker 镜像构建定义，包含当前 Worker 入口文件及所需 Python 运行环境。Python 版本和第三方依赖按冻结基线及第 4 节核查结果确定；不无依据扩大依赖集。
4. 通过 Odoo 现有配置方式提供 Worker 镜像引用和必要的 Podman 可执行文件路径。配置只由有权维护 Odoo 系统配置的管理员管理，不新增配置管理平台或动态容器管理界面。
5. 保留当前 JSON Lines IPC、Function 参数与输出、`_handle_worker_rpc`、Result Set 读写、事务 Savepoint、现有日志和 View Generator 调用路径。
6. 保留现有 macOS 原型启动路径，不将其抽象成跨平台框架；Linux 使用 rootless Podman。除已支持的开发宿主与目标 Linux 外，不承诺支持其他平台。
7. 保留已有 CPU/wall-clock/帧大小/批次及结果结构约束；基于目标主机能力为容器级资源约束选择并验证最小可用配置。未经目标环境测量，不写入 memory/PID 数值。

### 3.2 明确不纳入

- 修改 `execute_local_script` 的业务接口、Worker 的 Python 数据处理 API、JSON Lines 消息语义、Local Data Workspace 数据模型或结果写入流程。
- 直接向 Worker 提供 ORM、数据库连接、业务数据 Recordset、Podman socket、Odoo 配置或 API 凭据。
- 采用 Docker、rootful Podman、宿主机未隔离 Python 回退，或增加可选弱隔离执行模式。
- 建设常驻 Worker、任务队列、容器编排服务、镜像仓库管理服务、监控平台或通用跨平台抽象层。
- 实施 L3 真实 GPT 用户任务、PVT-08 或其他 PVT；实施 L4 生产主机最终验收。两者属于 IP-CC-04。
- 修改 Prompt、Mapping、Skill、Tool Schema、业务查询逻辑或业务模型。

## 4. Ubuntu/Linux 前置核查清单

当前仓库及本地执行宿主未提供已确认的 Ubuntu 生产主机 inventory。下列值均为实施前待核实事项；本文件不假定某一 Ubuntu 发行版、Podman 版本、CPU 架构、服务账户或 cgroup 配置。

| 核查项 | 需要记录的事实 | 用途 / 未满足时处理 |
|---|---|---|
| 主机与内核 | Ubuntu release、CPU 架构、kernel 版本；确认该主机是 L2 集成主机还是未来 L4 生产主机 | 选择兼容的本地镜像与验证环境。生产主机事实留至 IP-CC-04 确认 |
| Odoo 服务身份 | systemd unit、实际 `User`/`Group`、服务进程环境及其 `PATH`、`HOME`、`XDG_RUNTIME_DIR`；检查 `PrivateUsers`、namespace 限制、AppArmor 等服务隔离配置 | Podman 必须由实际 Odoo 服务身份以 rootless 方式直接启动；服务环境不可用时先解决环境条件，不改用 sudo |
| Podman 与 OCI Runtime | Podman 版本、CLI 路径、rootless 状态、实际 OCI runtime；以服务用户执行只读诊断和最小启动探针 | 锁定可用命令语义；不通过不兼容的默认配置推断容器能力 |
| 用户命名空间 | 服务用户在 `/etc/subuid`、`/etc/subgid` 的可用范围；`newuidmap`/`newgidmap` 是否安装及可用 | rootless Podman 的前置条件；需系统管理员配置时，记录为主机准备事项，不由模块代码自动修改 |
| cgroup 与控制器 | cgroup v1/v2、当前用户可用的 delegation/controllers，特别是 CPU、memory、pids 控制器能否由 rootless 容器应用 | 决定哪些容器资源限制能实际生效。若某项已确认必需的限制无法生效，则该环境不得以“隔离通过”验收；不静默忽略参数 |
| 镜像供应 | 主机是否允许构建镜像、从何处获取镜像、是否需要离线导入；镜像架构、Python 版本、已确认的 Worker 依赖及镜像标识/摘要 | 不假定主机可访问互联网或公共 Registry；不引入镜像管理服务 |
| 并发与宿主资源 | Odoo worker 并发情况、主机可分配资源及适用的 Worker 配额 | 根据实际主机和现有用户任务选择容器级限额，不在本 CC 中预设未经测量的 memory/PID 数值 |
| 临时文件与挂载 | 当前 Worker 是否需要临时目录或主机文件；确认镜像内是否可包含 Worker 文件而无需业务代码/配置挂载 | 默认不挂载 Odoo 源码、配置、凭据、业务目录或结果目录；若发现当前 Worker 必须访问特定路径，先评审最小必要范围 |

Podman 官方文档说明 rootless 使用要求服务用户配置 subuid/subgid 范围；文档也指出 rootless cgroups v1 不支持 `--memory` 等相关资源限制。因此实施需以真实 Odoo 服务用户和 cgroup 能力验证为准，不以 root 用户下的人工测试替代。

## 5. 最小目标运行链路

```text
Runtime / Local Data Workspace
  └─ 保持现有 ref、权限、Savepoint 与 RPC 处理
      └─ Podman CLI（Odoo 服务用户、rootless、一次性容器）
          └─ Python Worker（原 JSON Lines stdin/stdout 协议）
              └─ 父进程 RPC：读取已授权结果页 / 写新结果行
  └─ 原 create_view(result_ref) 交付路径保持不变
```

Linux 启动器从受限配置读取 Podman 路径及已准备的 Worker 镜像引用；使用固定参数数组调用子进程，不通过 shell 拼接脚本或容器参数。容器应以 rootless、一次性方式运行，关闭容器网络，使用只读镜像文件系统，不挂载宿主 Odoo 配置、源业务代码、数据库目录、凭据或 Podman socket；不传递 Odoo 进程的完整环境变量。除启动现有 Worker 所需的镜像外，不向容器提供额外数据入口。

Worker 输入仍由父进程在 stdin 传入，Worker 的 RPC 仍经 stdout 返回给父进程；stdout 不得混入 Python 脚本输出。父进程按当前实现校验 RPC、读取显式提供的 `result_refs`、写入新的临时结果集并在技术失败时回滚。输出仍由现有 `create_view(result_ref)` 展示。

每次调用使用一个短生命周期容器。Worker 运行期限由 Podman 原生容器时限独立约束；Odoo 父进程现有 wall-clock timeout 继续保留，用于父进程在可处理情形下及时终止并返回技术超时。两项时限须分别配置并在 L1/L2 中验证，避免仅依赖父进程执行 `finally` 清理。Podman 官方 `run --timeout` 可让容器在配置时限后停止，`--rm` 用于容器退出后的原生自动移除；实际选项和时限按核实后的 Podman 版本确认。

执行结果与资源清理结果分开处理：脚本只有在收到成功完成协议、输出结果已完整结束且 Worker/容器进程已确认停止后才视为执行成功。满足这些条件时，后续容器删除失败属于清理异常，单独写入现有诊断日志，不得回滚或废弃有效结果；现有 `create_view(result_ref)` 可继续交付该结果。若脚本失败、输出不完整或无法确认 Worker 已停止，则按原有执行失败处理、回滚未完成输出，并将清理状态作为独立诊断补充。清理异常不覆盖或改写脚本执行的主结果。

对于可捕获的脚本异常、父进程 wall-clock timeout 及正常取消，父进程尽力停止并清理对应执行资源；无论清理是否成功，都分别记录执行结论和清理结论。对于 Odoo 父进程被 `SIGKILL`、崩溃或主机异常终止等不可捕获情况，不承诺即时回收或立即删除容器；通过 Podman 原生的独立执行时限让容器在上限到达后停止，并利用其原生退出清理行为。可能延迟出现的 stopped container 清理不引入守护进程、定时清理任务或容器管理平台。不能因为无法承诺不可捕获情形下的即时删除而静默改为宿主 Python 执行。

镜像由部署端预先准备，单次任务启动时只使用本机已存在的指定镜像，不在请求期间拉取镜像；镜像不存在时返回明确错误。这样不会让模型选择镜像，也不会把宿主机联网/凭据路径引入 Worker 启动。容器保留现有 Worker 的 CPU、文件大小、core dump、打开文件数限制和现有 wall-clock 超时。容器级 CPU、memory、PID 限制按主机实际支持及确认的资源预算设置；要求生效的限制必须由 L1/L2 观察到，而不能只验证命令参数存在。若所需的 rootless 限制不可用，报告该环境不满足验收条件。

## 6. 修改面与复用组件

| 组件 | 本 CC 处理 | 明确保留 |
|---|---|---|
| `models/local_script_executor.py` | 最小平台分支/启动器、Podman 配置读取、进程与容器结束清理、结构化技术错误 | refs 校验、Run/用户/TTL、RPC broker、结果读写、Savepoint、调用报告 |
| `tools/local_python_worker.py` | 原则上不改；若镜像运行确实需要少量兼容处理，仅限 Worker 入口和 IPC 不变的技术调整 | Python 脚本 API、JSON Lines 操作语义及结果结构 |
| Worker 镜像构建文件 | 新增一个最小构建定义及简短构建/部署说明 | 不建立常驻容器、镜像仓库服务或管理平台 |
| 配置 | 使用现有 Odoo 配置存储维护 Podman CLI 和 Worker 镜像引用 | 不新增配置模型或 OWL 管理界面 |
| Local Data Workspace / View Generator | 不修改；仅由 L1/L2 验证结果仍能写入并交付 | 模型、权限、TTL、工具契约及原生 List View |

如前置核查发现需要改变 IPC、Result Set 权限、业务数据库访问范围或增加超出本表的组件，应先提交范围变更评审，不在本 CC 内自行扩大设计。

## 7. L1 自动化测试方案

L1 在当前自动化测试环境完成，不要求真实模型或业务数据。Podman/容器生命周期可用可控 fake executable 或测试替身验证；Fake 结果只用于组件逻辑，不代替 L2 Linux 实机集成证据。

1. Linux 启动参数以独立 argv 传递，不经 shell；命令不接受来自 LLM 的镜像、挂载、网络或特权配置，并禁止任务期间拉取镜像。
2. 原有 Worker JSON Lines 协议兼容：启动帧、多个 RPC、结果写入、成功/失败帧及 stdout 隔离保持一致。
3. 子进程只收到明确的最小环境变量；测试确认没有 Odoo 配置、数据库/API 凭据、用户完整环境或 Podman socket 被传递。
4. 容器参数满足 rootless/no-network/只读根文件系统/无宿主敏感路径挂载等冻结设计；不能启动 Podman、镜像缺失或必需限制不可用时返回清晰技术错误，绝不回退为未隔离 Python。
5. 分别验证 Worker 脚本状态和容器清理状态：脚本错误或输出不完整时保留原执行错误并回滚未完成输出；同时发生清理错误时不得掩盖主错误。成功完成且 Worker 已确认停止时，即使容器删除失败也保留完整输出，并将清理异常作为独立诊断。
6. 对可捕获异常、父进程 wall-clock timeout 和正常取消验证父进程的尽力停止/清理路径；验证 Podman 原生独立执行时限生效。对不可捕获的父进程终止，只验证容器在独立时限内停止，不断言容器会被即时删除或所有资源会即时回收。
7. 复用现有测试覆盖 Result Ref 范围、分页、结果 Schema、部分输出回滚、输入集不变和业务模型无写入；新增启动器不改变这些行为。
8. 已有 macOS 启动路径的回归保持通过；不增加其他平台适配测试。
9. 对容器可实际观察的资源限制进行技术断言；当前没有目标值时，只测试配置/拒绝行为，不声称资源限额已达到生产基线。

## 8. L2 组件集成验证方案

L2 需使用经过第 4 节核查的 Ubuntu/Linux rootless Podman 集成环境及非 root Odoo 服务身份；不调用大模型、不使用业务数据、不做浏览器用户任务。优先复用当前 Odoo 集成数据库和合成 Result Set；不得为此另建数据库。目标生产主机与服务配置仍待 IP-CC-04 的 L4 核实。

1. 在 Odoo 集成环境中创建合成输入结果集，通过真实 Podman CLI 启动 Worker，分页读取、执行简单 Python 处理并写入新的结果集。
2. 使用 `create_view(result_ref)` 确认新结果结构可被既有原生 List View/Action 路径读取；不重新实现 View Generator。
3. 通过容器内探针验证网络不可达、宿主敏感路径/配置不可读、输入仅来自父进程 IPC、没有 Odoo/DB/API 秘密；探针不能访问或输出真实业务数据。
4. 记录 rootless 身份、Podman/OCI Runtime 版本、镜像标识、cgroup 模式及实际生效的资源限额。涉及 memory/PID/CPU 限额时核实实际 cgroup 观测值，而非仅记录启动参数。
5. 注入 Python 异常和父进程 wall-clock timeout，确认失败输出按 Savepoint 回滚、输入保持不变；分别记录脚本状态及容器清理状态。可捕获场景下验证父进程尽力清理，不把“每次即时删除”作为验收条件。
6. 在隔离的测试子进程中强制终止启动 Worker 的父进程，确认 Podman 原生执行时限仍使 Worker/容器在配置上限内停止；不要求父进程终止后容器立即删除。
7. 在 Worker 成功完成、输出完整且 Worker 已停止后，注入或复现单独的容器删除失败，确认结果集仍有效、`create_view(result_ref)` 可继续使用，且清理异常单独记录；若脚本失败与清理异常同时出现，脚本失败仍作为主执行结论。
8. 检查不满足 rootless 或必需资源控制条件时，Runtime 得到明确技术失败；不存在 `sudo`、rootful 容器、宿主 Python 或弱隔离回退。
9. 保存命令、主机事实摘要、日志、数据库检查及 Result View 技术结果作为 ATR 证据。测试不得增加业务正确性门禁。

若找不到可用 Ubuntu/Linux rootless Podman 集成环境，或测试镜像不能预先准备，L2 标记为 BLOCKED/未完成并说明缺失条件；不能用 macOS fake 测试替代实机结论，也不能宣称 IP-CC-03 已通过。

### 8.1 本机 Docker Desktop Ubuntu 嵌套环境（条件式 L2）

如无独立 Ubuntu 集成主机，可优先尝试在本机 Docker Desktop 提供的 Ubuntu 容器中运行 Odoo、PostgreSQL 和真实 rootless Podman。该方式只替代 L2 的承载环境，不改变产品架构或 Worker 启动器：Odoo Runtime 必须在 Ubuntu 环境内调用 rootless `podman` CLI 启动 Worker；Docker 不得成为产品 Worker 的启动路径或回退路径。

完整环境准备前先做最小 rootless Podman 探针：

1. 在 Ubuntu 容器中以非 root 测试服务用户运行 `podman info`，确认 Podman 报告 rootless 模式及实际存储、user namespace、cgroup 信息。
2. 预先提供本地测试镜像后，运行一次 `podman run --rm --pull=never --network=none` 探针容器，确认 inner Podman 能实际创建、运行并退出容器，且容器内进程不是 UID 0。
3. 若探针失败，记录 Docker Desktop 版本、Ubuntu 镜像、失败命令及实际错误；不修改产品代码适配外层测试限制，L2 保持 BLOCKED。

探针通过后，才在 Docker Desktop 环境内准备 Odoo 与 PostgreSQL 集成环境。数据库只能使用现有本地测试数据库 `odoo18e_llm` 的备份或隔离副本；不得连接生产数据库、生产网络或生产凭据。Worker 集成步骤继续使用合成临时结果集，不把业务记录提交给 Worker 或模型。

该嵌套环境的证据需明确区分 Docker Desktop 外层、Ubuntu 用户空间、rootless Podman 内层、内核及 cgroup 控制器。即使 L2 通过，也只证明该嵌套环境中的组件集成，不代表目标 Ubuntu systemd 服务身份、真实宿主资源限制或生产部署通过；L4 仍须在正式 Ubuntu 部署环境完成。不得以外层 Docker 的可用能力推断生产环境能力。

## 9. 验收标准与退出条件

IP-CC-03 的 L1/L2 验收应同时满足：

- Worker 仍通过原 API、原 JSON Lines IPC 及原 Result Set 读写机制运行。
- Ubuntu/Linux rootless Podman 启动和必要执行边界在集成主机上实际生效；配置与镜像事实可追溯。
- 当前用户/Run/TTL Result Ref 访问边界、输入保留、Savepoint 回滚及 `create_view(result_ref)` 调用路径未被改变。
- 脚本执行状态与容器清理状态可区分；成功 Worker 已停止且输出完整时，清理异常不废弃结果；脚本失败时不被清理异常掩盖。
- 可捕获执行失败使用现有父进程尽力清理；不可捕获父进程终止由 Podman 原生独立时限限制 Worker 运行，不承诺即时删除或即时回收，也不建设守护进程/管理平台。
- 必要隔离不可用时失败关闭，不降级执行。
- L1 自动化测试和 L2 Ubuntu/Linux 集成验证有可复核证据；未知主机事实未被写成既成事实。
- 交付最小源码变更、Worker 镜像构建定义、部署前置核查结果、L1/L2 ATR 及执行报告。

L1/L2 通过只证明组件及集成技术能力，不代表真实用户任务完成或生产部署通过。L3 完整用户任务、L4 目标生产部署和最终用户业务判断保留给 IP-CC-04；IP-CC-03 不启动 PVT。

## 10. 风险与待确认事项

| 待确认事项 | 当前事实 | 后续处理 |
|---|---|---|
| Ubuntu 发行版、内核、架构 | 未核实；当前已知开发宿主为 macOS/Darwin | 实施前收集集成主机事实；目标生产主机由 IP-CC-04 再确认 |
| Odoo systemd 服务用户与环境 | 未核实 | 以实际服务用户检查 Podman rootless 能力、环境变量和可执行路径 |
| subuid/subgid 与 user namespace | 未核实 | 由主机管理员确认并按环境配置；不由 Agent 自动变更系统文件 |
| cgroup 模式及资源控制器 | 未核实 | 核验 rootless 可用控制器；memory/PID/CPU 预算依据主机与任务负载确定 |
| Worker 镜像来源及部署方式 | 未确认是否可从 Registry 获取或需离线导入 | 不假设外网访问；由集成环境事实选择最简单可复现方式 |
| Python 运行时和脚本依赖 | Odoo 项目基线为 Python 3.11；Worker 可见的额外第三方依赖未盘点 | 盘点当前脚本执行环境并以必要依赖构建镜像，不扩大工具能力 |
| 临时执行并发资源预算 | 尚无目标主机测量数据 | IP-CC-03 实施前记录用于 L2 的测试预算；生产预算及最终验收归 IP-CC-04 |

上述项目是环境事实和具体实现选择的待确认清单，不代表要求建设新的管理组件，也不授权以猜测值扩展产品范围。

## 11. 上位架构与方法论符合性

| 上位文件 | 本 CC 的落实方式 |
|---|---|
| 《ERP Agent 架构设计思想 V1.1》 | 保持“AI 负责不确定性、ERP 负责确定性”；LLM 设计 Python 程序，Worker 执行；只补平台启动缺口；ERP 保留权限、数据边界和结果交付；用户保留业务判断权。 |
| 《ERP Agent 建设与验证指南 V1.0》 | 以已确认的 Linux 平台缺口作为建设依据；先核实环境，再最小实现；用 L1/L2 证明组件与集成，不在功能未完整前要求用户执行业务任务；完整用户任务与部署验收安排到 IP-CC-04。 |
| 《ERP Agent 负向架构设计原则 V1.1》 | 不以模型不确定性为由建设脚本计划器、计算引擎或业务验证器；不重复建设 Python/Podman 能力；不建跨平台框架或管理平台；必要隔离失败时明确报错，不静默弱化执行边界。 |

## 12. 已确认决策

IP-CC-03 v0.1 Draft 评审通过以下五项决策，现已纳入冻结版本：

1. 先核实目标 Ubuntu/Linux 集成环境，再确定 Podman 参数和资源配额；尚未核实的主机条件继续作为待确认事实。
2. Rootless Podman 是 Linux 首选；必要隔离不满足时失败关闭，不切换 rootful 或宿主 Python。
3. 保留现有 macOS 原型路径；不建设通用跨平台框架。
4. 本 CC 仅验收 L1 自动化与 L2 合成数据集集成；L3 完整用户任务及 L4 目标生产环境验收留给 IP-CC-04。
5. 不改变 Worker API、IPC、Workspace、结果写入和 View Generator 职责；不执行 PVT。

本次修订进一步明确了可捕获错误与不可捕获父进程终止的边界，以及脚本执行状态和资源清理状态的独立判定。不可捕获情况下不承诺即时清理；Worker 已停止且结果完整时，清理异常不使有效结果失效。

## 13. 参考资料

- 冻结基线：[SRS v1.0](../SRS-BeeSmart-Agent-v1.0.md)、[TDD v1.0](BeeSmart-Agent-TDD-v1.0.md)、[Implementation Plan v1.0](BeeSmart-Agent-Implementation-Plan-v1.0.md)。
- 已有 Worker：[Local Script Executor](../../wd_agent/models/local_script_executor.py)、[Python Worker](../../wd_agent/tools/local_python_worker.py)、[Worker 自动化测试](../../wd_agent/tests/test_local_script_executor.py)。
- 已关闭建设记录：[IP-CC-01](IP-CC-01-Knowledge-Catalog-and-Version-Management-v1.0.md)、[IP-CC-02](IP-CC-02-Runtime-Knowledge-Selection-Association-and-Manifest-v1.0.md)。
- 上位文件原文为本项目评审所提供的附件：《ERP Agent 架构设计思想 V1.1》《ERP Agent 建设与验证指南 V1.0》《ERP Agent 负向架构设计原则 V1.1》。
- [Podman `run` 官方手册](https://docs.podman.io/en/stable/markdown/podman-run.1.html)：容器运行参数、`--timeout`、`--rm`、网络、根文件系统和资源限制说明。
- [Podman Rootless Tutorial](https://github.com/containers/podman/blob/main/docs/tutorials/rootless_tutorial.md)：rootless 用户命名空间和 subuid/subgid 前置条件。

## 14. 修订记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-08 | 基于冻结 SRS/TDD/Implementation Plan、现有 Worker 源码和上位方法文档，定义 Ubuntu/Linux rootless Podman 最小适配、前置核查及 L1/L2 验收；生产主机未知事实明确保留待确认 | 评审通过 |
| v1.0 Frozen | 2026-12-08 | 明确可捕获异常与不可捕获父进程终止的生命周期边界；区分脚本失败与容器清理异常；成功且 Worker 停止、结果完整时不因删除失败丢弃结果；同步修订 L1/L2 验收；冻结为 IP-CC-03 v1.0 | 正式冻结 |
| v1.0 执行环境补充 | 2026-12-08 | 允许先探测 Docker Desktop 内 Ubuntu 的 rootless Podman；探针通过后可承载 L2 组件集成，Worker 仍由真实 Podman 启动；限定数据库使用本地测试备份/副本，并明确嵌套环境不能替代 L4 | 执行补充 |
