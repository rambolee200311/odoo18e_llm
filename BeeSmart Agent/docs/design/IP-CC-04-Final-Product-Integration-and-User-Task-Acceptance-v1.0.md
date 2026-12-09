# IP-CC-04 — Final Product Integration and User Task Acceptance v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | IP-CC-04 |
| 版本 | v1.0 |
| 日期 | 2026-12-09 |
| 模块 | `wd_agent` |
| 基线 | 冻结 SRS v1.0、TDD v1.0、Implementation Plan v1.0 |
| 关联交付 | IP-CC-01、IP-CC-02、IP-CC-03；Docker Odoo 开发环境 |
| 状态 | Frozen；本文件定义验收契约，不授权执行 PVT 或生产环境操作 |

## 1. 目标

依照冻结版 TDD §12 和 Implementation Plan §7，完成 BeeSmart Agent v1.0 尚需的产品集成验收，并记录目标 Ubuntu/Linux Worker 部署验收状态。验收分别覆盖技术交付和用户业务判定，不把模型或工具成功等同于业务正确。

本 CC 将可在现有 Docker Odoo 环境完成的 L3 用户任务，与 Ubuntu/Linux Worker 用户任务及正式部署 L4 分开安排。IP-CC-03 L2 已在 Ubuntu 24.04 测试环境通过；该结果解除 PVT-08 的 Linux Worker 环境阻塞，但不替代真实用户任务或 L4 验收。

## 2. 冻结依据与当前状态

### 2.1 上位文件

- [正式 SRS v1.0](../SRS-BeeSmart-Agent-v1.0.md)
- [冻结 TDD v1.0](BeeSmart-Agent-TDD-v1.0.md)，重点为 §8、§10–12
- [冻结 Implementation Plan v1.0](BeeSmart-Agent-Implementation-Plan-v1.0.md)，重点为 §7–9
- [IP-CC-03 Ubuntu/Linux Worker Adaptation v1.0](IP-CC-03-Ubuntu-Linux-Python-Worker-Adaptation-v1.0.md)
- [IP-CC-03 Ubuntu 24 远端 L2 验证报告](../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)
- [项目验收状态](../implementation/Project-Acceptance-Status.md)
- [Docker Odoo 开发环境操作手册](../../dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md)

### 2.2 已接受证据

| 组件/环境 | 当前状态 | 本 CC 的处理 |
|---|---|---|
| IP-CC-01 Knowledge Catalog 与版本管理 | 用户已验收并关闭 | 复用已通过证据；只在被本轮集成路径影响时做必要回归 |
| IP-CC-02 Runtime 知识选择、关联加载与 Manifest | 用户已验收并关闭 | 复用 L1/L2 证据；本轮真实任务验证运行时实际选择和注入表现 |
| IP-CC-03 产品代码及 L1 | 用户接受 | 复用已通过证据，不重复执行已通过的 L1 |
| IP-CC-03 L2 Worker 集成 | **PASS（Ubuntu 24.04 测试环境）** | 复用已接受报告，不重复 L2；IP-CC-03 开发及组件集成验证结束 |
| IP-CC-03 L4 生产环境验证 | **PENDING** | 只能在正式 Ubuntu/Linux Odoo 部署环境完成 |
| Docker Odoo 开发环境 | 已接受、可运行 | 供不依赖 Worker 的 L3 集成任务使用；不将其等同正式 Linux Worker 环境 |

本机 Docker Odoo 仍不适合执行 Linux Worker 任务：其 rootless Podman 曾返回 `cannot clone: Operation not permitted`，嵌套环境的 cgroup 限额未生效；该结果保留为 Docker Desktop 历史环境事实，不再继续适配。经授权的 Ubuntu 24.04 测试主机已完成真实 Odoo Runtime 到 rootless Podman Worker 的 L2 集成，含 cgroup、回滚、时限和 View 技术路径，详见 Ubuntu 报告。**PVT-08 的 Linux Worker 环境阻塞已解除**；本次尚未调用真实 LLM 或提交 PVT-08，任务执行仍待用户授权。IP-CC-03 L4 仍为 PENDING。

## 3. 原则与范围边界

1. 使用真实 Odoo Agent Runtime、真实 Odoo 数据库和真实 Agent UI；浏览器用于确认交付链接和界面技术可用性。
2. 模型使用冻结 TDD 规定的 GPT-6 Luna 及已批准参数。未经授权不切换模型或调整参数。
3. Agent 自主理解用户任务并选择工具路径。不提供模型、字段、Domain、处理脚本或固定调用顺序等技术答案。
4. 使用现有 Mapping/Skill 与原始用户任务；不修改代码、Prompt、Mapping、Skill、Tool Schema 或数据集来促成任务通过。
5. 完整业务数据留在 Odoo/Worker 本地，不传入完整行集或完整 ID 列表到模型上下文。
6. 不在产品 Runtime 或验收脚本中建立 Oracle、业务结果验证器或业务数据门禁。业务数据正确性、范围、字段语义及统计口径由用户检查并判定。
7. 技术失败按日志和实际异常分类。单次任务失败不自动触发重试、修复或功能扩展；确需修复时另行提出有证据的变更并评审。
8. 不重复 KEEP 组件的有效验证，不启动 PVT-09，不自动扩大候选任务集。
9. 本 CC 只执行已批准的真实产品集成与用户任务验收，不预先增加功能或优化代码。发现问题时依证据分类和报告；产品变更须单独提出并评审，不因模型表现不足直接修改架构。

## 4. 验收安排：两条执行路径

### 4.1 路径 A：现有 Docker Odoo 可立即执行的产品集成任务

以下任务覆盖知识选择、知识关联、真实 Runtime、Local Data Workspace/ORM 与原生 List View。其既有交付路径使用 ORM 查询/本地结果集和 View Generator，不要求 Python Worker；可在当前 Docker Odoo 开发环境中按本文件授权另行批准后执行。

| PVT | 选择模式 / 覆盖 | 纳入理由与历史边界 |
|---|---|---|
| PVT-05 当前库存查询 | Auto；Stock/Project Mapping 与 Skill 选择、关联加载、List View | 冻结计划指定的 Auto 路径。历史业务 PASS 保留为基线，但新的 Run 需证明 Catalog/Resolver 实际加载链路。 |
| PVT-06 入库订单产品明细 | Manual；手选 Inbound Skill 及其 Mapping 关联、关系投影和结果 View | 冻结计划指定的 Manual 路径。既有真实任务通过 `search_records` 本地投影/计算及 `create_view(result_ref)` 完成，不依赖 `execute_local_script`。历史 PASS 不替代新知识选择链路证据。 |
| PVT-02 Hoymiles 产品档案 | Auto + Manual；复合业务知识组合 | 冻结计划指定的复合选择路径。历史第十轮业务结果被用户判为部分失败；不得预设本轮通过，也不得加入 Hoymiles 专项逻辑。 |
| PVT-07 出库订单产品明细 | Auto；Outbound Skill 与关联 Mapping、关系投影和 View 交付 | 冻结计划指定的出库知识关系回归。历史第二轮技术及业务 PASS 保留；本轮只为新 Resolver/Manifest 集成提供必要证据。 |
| PVT-10 同 Thread 连续修改 List View | All；当前 Run 知识清单和原生 Conversation 历史上下文 | 按原任务在同一 Thread 连续提交四条指令并打开每次返回的链接。每个 Run 的 Manifest 只记录本 Run 实际选择/注入知识，不声称包含 Conversation 全部历史知识。 |

上表任务在本 CC 中各执行一次，不自行增加重试。PVT-10 按其定义包含四个连续用户任务。若实际自主调用链出现 Worker 环境错误，按真实执行结果记录；不人工改写任务或绕过工具失败。

### 4.2 路径 B：Ubuntu/Linux Worker 用户任务与 L4 验收

IP-CC-03 的 L2 Worker 环境验证已通过，不列为待补验，也不重复运行。经验证的 Ubuntu 24.04 测试环境可承载 PVT-08 Linux Worker 任务；L4 仍需在正式目标部署环境完成。

| 项目 | 依赖 | 归属及验收要求 |
|---|---|---|
| IP-CC-03 L2 | Ubuntu 24.04 rootless Podman 集成环境 | **PASS**；复用已接受报告和本地同步的原始日志，不重跑。L4 单独保留 PENDING。 |
| PVT-08 月度产品出入库统计 | Ubuntu 24.04 测试 Odoo、rootless Podman Worker、冻结原始任务及当前 Agent Runtime | Linux Worker 环境前置条件已满足，**可安排一次真实任务验证**；使用 GPT-6 Luna、现有 Mapping/Skill 和真实 UI，保持任务原文，不人工修改脚本、不重试。业务结果由用户判定；执行仍等待用户授权。 |
| L4 目标部署验证 | 正式 Ubuntu/Linux Odoo 部署主机及其实际服务身份 | 依冻结 TDD §8/IP-CC-03 验证主机和服务账号、rootless Podman、Worker 镜像、权限/网络/文件边界、资源控制、超时和进程生命周期。当前 Docker 环境不能代替 L4。 |

Ubuntu L2 测试主机、rootless Podman、cgroup、Worker 镜像和测试数据库副本已有现场证据，见远端报告。本环境解除的是 PVT-08 的 Linux Worker 环境阻塞，不等于完成 PVT-08，也不替代正式生产 L4。实际用户任务须收到单独授权；L4 仍须核实正式目标主机及实际服务身份。

### 4.3 明确复用或排除的任务

- PVT-01、PVT-03、PVT-04：按冻结 Implementation Plan 复用已有有效证据，不重复运行。
- PVT-08：保留 macOS Prototype-02/PVT-08 技术证据作为历史基线；它不能替代本 IP-CC-04 下尚待授权的 Ubuntu Worker 用户任务或正式 L4。
- PVT-09：按冻结 TDD/Implementation Plan 不列入本 CC 必需任务；历史库存事实没有业务 PASS，不据此新增范围。
- 不机械重跑 PVT-01 至 PVT-10 全部任务；不执行候选表以外的任务。

## 5. 路径 A 执行条件

1. 使用当前可运行的 Docker Odoo：宿主端口 `8070`、既有 `odoo18e_llm` 数据库、原 Filestore；不创建数据库、不复制业务数据、不访问生产环境。
2. 启动前确认 Docker Odoo 服务、`wd_agent` 实际版本、登录用户、当前数据库及浏览器会话；确认本机 Odoo 8091 未并行运行，避免两个 Odoo 进程共享数据库/Filestore。
3. 不重新执行 Docker 安装、镜像构建、已通过的 UI/HTTP 检查或嵌套 Podman 探针；仅做任务开始所必需的状态确认。
4. PVT-05、06、02、07 使用各自已有的原始用户任务文本和获准知识选择模式；新 Thread 各执行一次。PVT-10 按原定义使用一个 Thread 完成四轮。
5. 每项任务不得追加技术提示或人工干预。模型在同一 Run 内自主处理工具反馈属于正常执行链路，不能由操作者代写、修正脚本或补充业务参数。
6. 使用真实浏览器打开 Agent 返回的 List View，确认链接可以由当前用户访问及界面可渲染。开发者不复核业务记录集合和业务数值；用户作出业务判定。

## 6. 路径 B 前置与边界

1. 不在本机 Docker Desktop 中继续研究嵌套 Podman、outer capability、seccomp、cgroup 适配；不将 Odoo 容器改成 privileged。
2. IP-CC-03 L2 已在真实 Ubuntu 测试主机通过；复用该报告和原始日志，不重复合成集成测试。
3. PVT-08 真实任务使用原始提示词、GPT-6 Luna、批准的 Mapping/Skill 和真实 Agent Runtime；不将技术提示写入用户任务，不人工修改脚本或核对业务正确性，不重试或切换模型。此环境不阻塞任务准备，正式提交仍需用户授权。
4. L4 只在正式 Ubuntu/Linux 目标部署环境及实际服务账号执行。测试主机为独立进程，不代替 systemd 服务生命周期或生产资源预算验收。
5. PVT-08 尚未执行；L4 仍为 PENDING。IP-CC-03 的 L1/L2 已通过，不得因 L4 未完成而重新标记 L2 未通过；BeeSmart Agent v1.0 整体验收仍未完成。

## 7. 每项任务报告与链路证据

每个实际执行的用户任务，无论成功、失败、超时或中断，均提交独立报告和逐次调用链路分析，至少记录：

- 原始任务文本、PVT 编号、Thread/Message/Run、时间、运行主机/数据库、Odoo 和 `wd_agent` 版本、模型及可确认的参数。
- 本 Run 实际加载的 Mapping/Skill、版本、选择模式及 Manifest；区分当前 Run 清单与 Conversation 历史上下文。
- 每次 Responses 请求序号、可见输入/输出、Token/缓存 Token、耗时；Provider 未提供或日志缺失时标为未知/缺失，不补造。
- 每次 Function Calling 的名称、实参、返回结果或异常、耗时；包括 ORM 本地数据准备、Worker IPC/执行与 View 创建实际发生的链路。
- 数据保留/传输摘要、Result Set Schema/行数/引用、浏览器技术可用状态及最终链接；不输出完整业务行/ID 到模型，也不把敏感值复制到报告。
- 技术验收与用户业务验收分别判定；分析基于可见输入、输出及日志，不把推测当作模型内部事实。
- **调用链路效率分析**：逐项指出必要调用、重复调用、无效/失败调用；根据可见请求和工具结果说明模型继续请求的原因；评估 Mapping/Skill 的加载是否与任务相关、是否完整及是否被实际使用；汇总 Token 与耗时，区分模型等待、ORM 查询、本地处理和视图交付的性能瓶颈；说明有证据支持的更短候选链路。Provider 未公开的内部推理不作猜测；推断与未知项须明确标注。
- **失败类型**：将失败或未完成情况按证据区分为基础能力缺失、可复现工程缺陷、业务知识缺失/错误/未加载、模型能力不足（意图理解、推理或工具编排）、环境限制、用户尚未确认，以及原因未确定。问题可以跨多个类别；没有证据时不强行归因。模型能力不足本身不构成修改产品架构的依据。

运行报告不是 Runtime Oracle；不增加自动业务数据核对或额外门禁。用户尚未作出业务判断时，业务状态为 NOT VERIFIED。

## 8. 验收与退出标准

### 8.1 路径 A

- 所选五项任务按批准的模型、Thread、知识模式、原始任务、真实 Runtime 和真实 UI 条件各执行完规定次数。
- 对每个 Run，报告能追溯实际知识输入/Manifest；请求、工具、结果引用和 List View 链路清楚，完整业务数据未不必要地传入模型。
- 最终链接由真实浏览器以当前用户身份打开。用户逐项提供业务判定；未判定的任务不标为业务 PASS。
- PVT-02 保留其历史部分失败结论，只有用户针对本次新结果明确判定后才能更新业务状态。
- 路径 A 的五项任务全部完成后，可以独立给出路径 A 阶段性验收结论；该结论仅覆盖这些 L3 任务及相应技术/用户业务判定，不代表 IP-CC-03、Worker 或产品整体已经验收通过。未完成项应标明具体任务和状态。

### 8.2 路径 B 与总体完成

- IP-CC-03 L2 冻结验收项已在 Ubuntu 24.04 测试环境通过；复用 [Ubuntu 报告](../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md) 与原始证据，不重复已通过测试。Docker Desktop 嵌套环境的失败仅作为该环境历史记录保留。
- PVT-08 Linux Worker 技术链路的环境条件已满足；真实用户任务未执行，待用户授权。执行后仍须分别记录技术结果和用户业务判定。
- L4 在正式目标 Ubuntu/Linux 部署环境及实际 Odoo 服务身份下完成；目标环境不可用时保持 BLOCKED/PENDING。
- 所有由 CC-04 正式选定为必要的 L3 任务、IP-CC-03 必需 L2 Worker 验证和 L4 均完成并有证据后，方可讨论产品整体验收。任一必要项仍为 PARTIAL、FAIL、BLOCKED、PENDING 或 NOT VERIFIED 时，不得宣称 IP-CC-03 整体验收通过或 BeeSmart Agent v1.0 全部验收通过。
- 路径 B 未完成时，路径 A 的阶段性结论仍有效；BeeSmart Agent v1.0 产品整体验收保持未完成，不得以路径 A 结论替代路径 B。
- 不要求未纳入本 CC 的 PVT 或未受变更影响的 KEEP 组件重新验收。

## 9. 交付物

1. 路径 A 各项真实用户任务的独立执行报告及调用链路分析、浏览器技术证据和用户业务判定记录。
2. IP-CC-03 L2 已通过证据及原始日志归档；复用，不重复验证。L4 环境证据在其正式部署验收时单独追加。
3. PVT-08 Linux Worker 集成执行报告；若未能执行，记录环境阻塞，不以 macOS 历史结果替代。
4. L4 目标环境验证记录；如无法取得目标部署环境，明确保持 PENDING/BLOCKED。
5. 汇总状态表：SRS/TDD 需求、历史有效证据复用项、本 CC 新执行项、技术状态、业务状态、未决环境依赖。

不得把运行报告或人工 Oracle 逻辑部署到产品 Runtime。

## 10. 依赖与风险

| 事项 | 当前事实 | 本草案安排 |
|---|---|---|
| Ubuntu PVT-08 Worker 环境 | Ubuntu 24.04 上 Odoo Runtime、rootless Podman 与 Worker L2 集成已通过；测试 Odoo 绑定 loopback | 环境阻塞已解除；真实任务尚未执行，待用户授权。Docker Desktop 的 `cannot clone` 只适用于本机嵌套环境 |
| cgroup 配额 | Ubuntu L2 测试主机实测 memory/CPU/PID 限制生效；Docker Desktop 不生效 | L2 复用 Ubuntu 证据；生产预算与 systemd 生命周期留给 L4 |
| Ubuntu/L4 目标主机 | 当前 L2 测试主机已确认，但未作为正式生产部署主机验收 | L4 保持 PENDING，需正式目标环境及后续授权 |
| PVT-02 业务范围 | 最近业务判定为部分失败 | 纳入单次新任务观察，不预设结论，不加入专项逻辑 |
| PVT-10 归档 | 既有证据不完整，且无用户业务 PASS | 按原任务在本 CC 执行时完整归档四轮独立报告 |

路径 A 五项任务和路径 B 待验证安排已按评审意见确认。本文件冻结验收契约，不启动任务、不修改实现、不安排自动重试，也不自动关闭 IP-CC-03。执行 PVT 或进入正式 Ubuntu/Linux 环境仍须等待用户授权及相应环境条件。

## 11. 修订记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v0.1 Draft | 2026-12-09 | 基于冻结 SRS/TDD/Implementation Plan、IP-CC-03 已接受的代码/L1 与 L2 PARTIAL、已交付 Docker Odoo 环境，划分可立即执行的非 Worker L3 任务和依赖真实 Linux Worker/L4 的待验证项 | 评审原则通过 |
| v1.0 | 2026-12-09 | 补充逐任务调用效率分析和失败类型分类；明确路径 A 独立阶段验收与路径 B 未完成时产品整体仍未验收；确认本 CC 不预先增加功能或优化代码 | 正式冻结 |



## 12. 执行准备状态更新（2026-12-09）

本节仅更新运行前置条件和已完成证据，不更改 IP-CC-04 v1.0 冻结的任务范围、验收标准或用户授权边界。

- IP-CC-03 L1 PASS、L2 PASS；其开发和组件集成验证结束。L4 保留 PENDING。
- PVT-08 所需的 Ubuntu 24.04 rootless Podman Worker 环境已完成技术验证，**Linux Worker 环境阻塞解除**。Ubuntu 测试 Odoo 与 `wd_agent` 使用合成数据完成 L2；相关日志已归档。
- PVT-08 的真实 LLM/业务用户任务尚未运行；本更新不构成提交用户任务的授权。收到用户明确授权后，按本文件冻结任务、GPT-6 Luna、现有 Mapping/Skill 和真实 Agent UI 执行一次。
- PVT-08 业务正确性仍由用户判断；本地 L2 Oracle/合成测试不转入产品 Runtime。L4 仍须在正式目标部署主机完成。
- 不重复 L1/L2 已通过测试，不修改产品代码，不扩大建设范围。

关联记录：[IP-CC-03 Ubuntu 24 远端部署与 L2 验证报告](../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md)、[项目验收状态](../implementation/Project-Acceptance-Status.md)。

## 13. 执行状态更新（2026-12-09）

- 用户已正式验收并关闭 IP-CC-03：L1 PASS、L2 PASS，L4 仍为 PENDING。
- 用户已批准实施 IP-CC-04，并确认 PVT-08 所需的 Ubuntu 24.04 Linux Worker 环境阻塞解除。
- PVT-05 已按 Auto 模式在新 Thread 中提交一次；用户于 2026-12-09 确认库存数据正确并正式判定 PASS。详见 [PVT-05 执行报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-05-Current-Stock-Auto/report.md)。
- PVT-06 Manual 设置阶段发生前端错误，用户任务未提交、没有 Responses 或 Function Calling；详见 [PVT-06 阻塞记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-06-Inbound-Order-Products-Manual/attempt-01-setup-error/report.md)。
- PVT-08 当前 Linux Worker 环境已具备；尚未执行。PVT-06 当前因 Manual 选择界面的工程错误停在提交前，不绕过 UI、不自动修复或重试。

## 14. 执行状态更新：PVT-06 Manual（2026-12-09）

- 用户更新工程缺陷处理原则并授权在当前范围内自主修复可复现缺陷后继续任务。PVT-06 的 Manual checkbox 回调最小修复并升级为 `wd_agent 18.0.1.0.16`；真实浏览器勾选 Inbound Order Skill 成功，无 JavaScript 错误。
- PVT-06 原始用户任务在同一空 Thread 首次提交一次（Thread `23392`、Message `225`、Run `f2adb33197f4415d8a4ed4c61f7b3db0`）。修复前没有用户 Message/Runtime Run，因此首次实际提交不计为任务重试。
- Manifest 实际包含 `skill.inbound_order` v1 和其关联 `mapping.inbound_order` v1；Run 完成 6 次 Responses、7 次 Function Calling，创建并通过真实浏览器打开 Action 1201。
- 详见 [PVT-06 完整执行报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-06-Inbound-Order-Products-Manual/report.md)。技术交付已完成，业务正确性待用户检查。没有执行其他 PVT。

## 15. 执行状态更新：PVT-06 关闭及 PVT-02 Auto + Manual（2026-12-09）

- 用户确认 PVT-06 List View 业务数据正确，正式判定 PASS 并关闭 PVT-06。
- 随后按冻结计划进入 PVT-02 Auto + Manual。新 Thread 中仅提交一次原始 PVT-02 用户任务；手工选择 Inbound Order Skill 与 Outbound Order Skill，其余知识由 Auto 规则选择。
- PVT-02 Run 在第 14 次 Responses 请求 pending 时按用户明确要求终止；Docker 生命周期显示旧 Odoo 容器 `die` 于 `03:21:55.703820Z`。Run 墙钟耗时统一为 15:13.769；没有最终交付链接，业务状态 NOT VERIFIED。详见 [PVT-02 执行报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual/report.md) 与 [终止记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual/termination-record.json)。
- 用户已接受 PVT-02 最终报告并归档本次 Run；判定保持知识选择/Manifest PASS、用户任务 INCOMPLETE / USER-TERMINATED。用户指定 PVT-02 复验与 PVT-08 Linux Worker 用户任务统一安排在 AWS Ubuntu，远端验证前须复核产品版本、知识版本、测试数据和 Worker 配置一致性。此前只读检查发现远端模块登记仍为 `.15`，不表示已完成当前版本同步。详见 [PVT-02 Run 归档记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual/acceptance.md) 与 [环境检查报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual/revalidation-environment-check.md)。

## 16. 执行状态更新：PVT-07 Auto（2026-12-09）

- 在本地 Docker Odoo 新 Thread 中仅提交一次原始 PVT-07 用户任务，使用 GPT-6 Luna 和 Auto 知识选择；Thread `23394`、Message `228`、Run `8aae01c8f819489d809d6b881cce8b58`。
- Manifest 完整，实际加载 Contact、Outbound Order、Product Mapping 和 Outbound Order Skill。Agent 使用三次字段描述、一次本地 ORM 投影查询和一次 `create_view(result_ref)`，创建 Action `1202`，本地结果 306 行；未向模型传递完整结果集。
- 真实浏览器已打开 List View，技术交付完成。本次业务数据正确性由用户验收；本报告未检查业务记录和值，故等待用户判定，不预先标记业务 PASS。
- 详见 [PVT-07 完整执行报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-07-Outbound-Order-Products-Auto/report.md)。本节记录当时等待用户验收的状态；用户后续判定及关闭记录见 §17。

## 17. 执行状态更新：PVT-07 用户验收与关闭（2026-12-09）

- 用户确认本次 PVT-07 业务数据正确，正式判定 PASS 并关闭 PVT-07。
- 本次确认不依赖历史 PVT-07 第二轮判定；PVT-07 当前 IP-CC-04 Run 的完整证据与用户验收记录见 [执行报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-07-Outbound-Order-Products-Auto/report.md) 和 [验收记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-07-Outbound-Order-Products-Auto/acceptance.md)。
- 用户随后授权继续 PVT-10；本节 supersede §16 中“等待用户验收，不执行 PVT-10”的当时状态。

## 18. 执行状态更新：PVT-10 All 连续 List View（2026-12-09）

- 同一 Thread `23395` 中依次提交四项固定任务，全部使用 GPT-6 Luna 与 All 模式；每次完成后先通过真实浏览器打开返回的 Action，再提交下一项。
- 四个 Run 的 Knowledge Manifest 完整，加载相同的六套 Mapping 和五项 Skill；原生 Conversation 历史按同一 Thread 继续传递。用户判定 All 知识选择、Manifest 与上下文继承 PASS。每项独立报告、逐请求 Runtime Trace、Manifest、Execution Summary 和浏览器证据见 [PVT-10 总体报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-10-Continuous-List-View-All/report.md) 和 [验收记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-10-Continuous-List-View-All/acceptance.md)。
- 四个 List View 链接均可打开。第一项漏掉用户要求的国家代码列，后续视图继续沿用该字段集合；Task 3 增加电话、电子邮件、上级公司，Task 4 修改为德国并移除城市限制、按城市和名称升序。
- 用户任务整体判定 PARTIAL：模型未选择现有 Local Projection 路径，首轮缺少国家代码列；执行者没有核对业务记录值。
- 记录同一 Thread 中相同知识块可能重复注入、导致上下文持续增长的问题。每个 Run 首个 Responses 输入约 63.3k 字符，知识块 SHA-256 相同；首个请求输入 Token 依次为 30,616、60,608、90,240、120,030。逐请求实际证据见 [知识块重复注入证据](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-10-Continuous-List-View-All/knowledge-repetition-evidence.json)。不修改 Runtime、不新增上下文管理机制，也不重试 PVT-10。
- PVT-02 用户任务仍为 INCOMPLETE / USER-TERMINATED；本节记录时 AWS SSH 认证未就绪。后续环境准备结果见 §19。PVT-02 复验和 PVT-08 均未提交。详见 [AWS 准备状态](../../prototype/evidence/PVT_20261209/IP-CC-04/AWS-PVT02-PVT08-Preparation/status.md)。IP-CC-04 与 BeeSmart Agent v1.0 整体验收均未完成。

## 19. AWS Ubuntu 环境准备完成（2026-12-09）

- 用户加载 SSH Agent 身份后，当前 Thread 可连接获批的 AWS 测试主机。仅操作独立测试 Odoo 和 `odoo18e_llm`；未访问端口 `8069` 的另一 Odoo 实例。
- 测试 Odoo 中 `wd_agent` 源码和数据库模块登记均已对齐为 `18.0.1.0.16`。模块升级退出码 0；只重启绑定 `127.0.0.1:8091` 的测试实例，登录页返回 HTTP 200。升级日志里出现其他模型的 `has no table` 错误行，详见准备报告；升级 Registry 和随后常驻服务均正常加载。
- 当前 AWS Catalog 中 11 个启用、已发布 v1 Mapping/Skill 的正文哈希与本地文件一致；GPT-6 Luna 配置、测试业务模型记录数及 IP-CC-03 L2 已验收的 rootless Podman Worker 镜像和资源参数均已只读核验。
- 本次没有调用模型、启动 Worker、执行 PVT 或核对业务值。PVT-02 复验与 PVT-08 用户任务仍须单独提交并记录；IP-CC-04 和 BeeSmart Agent v1.0 整体验收未完成。
- 完整环境与命令证据见 [AWS PVT-02/PVT-08 环境准备报告](../../prototype/evidence/PVT_20261209/IP-CC-04/AWS-PVT02-PVT08-Preparation/status.md)。


## 21. 执行状态更新：PVT-02 Auto + Manual AWS Run-02（2026-12-09）

- 用户授权选择 PVT-02 或 PVT-08；按当前验证顺序只执行 PVT-02。AWS 测试环境运行版本为 `wd_agent 18.0.1.0.16`，新 Thread `23391`，GPT-6 Luna，Auto + Manual，实际提交一次原始 PVT-02 提示词。
- Manifest 完整记录 5 个 Mapping（Contact、Inbound Order、Outbound Order、Product、Stock）和 3 个 Skill（Inbound Order、Outbound Order、Stock）；手工选择入库/出库 Skill，其余由自动规则加载。
- Run 于 55.301 秒后完成 7 次 Responses、13 次 Function Calling。正数库存查询本地处理 251,760 源行并得到 1,252 个产品结果；首批入/出库查询各为 0。再次使用 `ilike` 查询时，ORM 在读取入库托盘结果时因 SQL 预取了 `serial_number` 而报 `UndefinedColumn`；该字段见远端运行时 Registry，但当前核对源码将其定义在另一序列号明细模型，托盘表无此列。用户要求的条形码是 `barcode`，本次工具参数未请求 `serial_number`。未创建 List View。
- 首次 SQL 异常后 Runtime 未回滚工具事务；后续 9 次 Function Calling 均失败于 `InFailedSqlTransaction`。最终响应的 Assistant Message 写库也失败，Controller rollback，真实 UI 没有保留结果消息。分类为测试库 Schema/Registry 不一致及 Runtime 工具异常事务隔离缺陷；业务数据正确性未核对。
- 用户在 Run 后补充筛选意图为“客户名称包含 Hoymiles”。此说明单独归档，不回写已发送 Prompt。本次任务 INCOMPLETE / 技术失败 / 业务 NOT VERIFIED；不重试。PVT-08 未执行。
- 完整调用链、逐请求 Tokens/耗时、原始工具参数/异常及 UI 截图见 [PVT-02 AWS Run-02 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-02/report.md)。IP-CC-04 与 BeeSmart Agent v1.0 整体验收仍未完成。


## 22. 执行状态更新：PVT-02 AWS Run 05 用户验收与关闭（2026-12-09）

- 用户确认 PVT-02 AWS Run 05 List View 业务数据正确，正式判定 PVT-02 业务 PASS 并关闭。
- Run 05 使用 `wd_agent 18.0.1.0.17`、GPT-6 Luna、Auto + Manual 和真实 AWS Odoo UI；`create_recordset_view` 合并三个本地 Recordset 并交付 Action。
- 保留配置偏差：五份 Skill 首次 Catalog 发布在 Odoo Shell 退出时回滚；Run 05 Manifest 实际注入 Inbound Skill v2、Outbound Skill v1、Stock Skill v1。Run 结束后新版本才显式提交并核验。因此，本次用户 PASS 不代表更新后的五份 Skill 参与本轮验证。完整 Manifest、事务补正证据和执行链路见 [Run 05 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-05/report.md) 与 [验收记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-02-Hoymiles-Product-Archive-Auto-Plus-Manual-AWS-Run-05/acceptance.md)。

## 23. 执行状态更新：Function 契约修复 CC 技术验收（2026-12-09）

- Function 契约修复 CC 标记 **技术 PASS**：24 项定向 Odoo 回归通过，静态检查通过。
- PVT-02 AWS Run 05 实际调用 `create_recordset_view` 成功；PVT-08 AWS Run 01 实际调用 `create_dataset_view` 成功，补充证明三个独立 Function 与当前 Runtime 集成可用。
- 该技术判定不替代用户业务验收；PVT-08 业务结果仍待用户检查。详见 [CC 实施及验收报告](../implementation/CC-Function-Contract-Error-Feedback-Implementation-Report.md)。

## 24. 执行状态更新：PVT-08 AWS Ubuntu Run 01（2026-12-09）

- 使用 AWS Ubuntu 24.04 测试实例、`odoo18e_llm`、`wd_agent 18.0.1.0.17`、GPT-6 Luna、Auto 知识选择及真实 Agent UI，原始 PVT-08 用户任务提交一次。测试 Odoo 以 `ubuntu` 非 root 用户运行；使用已通过 IP-CC-03 L2 的 rootless Podman Worker 镜像。
- Manifest 在首次模型请求前持久化成功，加载 Contact、Inbound Order、Outbound Order、Product、Stock Mapping 及 Inbound v3、Outbound v2、Stock v2 Skill。
- Run 完成 6 次 Responses、8 次 Function Calling。两次 `search_records` 初始 Domain/Order 失败后模型在同一 Run 内修正；随后两次来源数据提取、`execute_local_script`（本地读取 1,528 行，Linux Worker 7 次 RPC，产生 285 行结果）及 `create_dataset_view` 均成功。
- 真实浏览器打开 `/odoo/action-1204`；六个指定列呈现，分页显示 1–80 / 285。执行者没有检查业务数据值或运行 Oracle。
- PVT-08 技术链路 **PASS**；业务结果 **NOT VERIFIED，待用户检查**，本轮未关闭 PVT-08。完整请求、工具、脚本、Manifest、Token、耗时和截图见 [PVT-08 AWS Run 01 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-08-Monthly-Product-In-Out-Statistics-AWS-Run-01/report.md)。
- 运行结束后确认 rootless Podman 无遗留 Worker 容器；测试 Odoo PID 183495 继续监听 `127.0.0.1:8091` 并返回 HTTP 200，供用户验收。IP-CC-03 L4 仍为 PENDING，BeeSmart Agent v1.0 整体验收未完成。

## 25. 最终集成验收状态更新（2026-12-09）

本节记录 IP-CC-04 各项用户任务的最终状态，不修改冻结验收标准，也不将用户业务确认转化为 Runtime 校验机制。

- 用户确认 PVT-08 AWS Ubuntu Run 01 的业务数据正确，正式判定 PASS 并关闭 PVT-08。技术链路、浏览器证据及用户判定见 [PVT-08 报告](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-08-Monthly-Product-In-Out-Statistics-AWS-Run-01/report.md) 与 [验收记录](../../prototype/evidence/PVT_20261209/IP-CC-04/PVT-08-Monthly-Product-In-Out-Statistics-AWS-Run-01/acceptance.md)。
- IP-CC-04 选定任务执行结果：PVT-05、PVT-06、PVT-02 AWS Run 05、PVT-07、PVT-08 均由用户确认业务数据正确并关闭；PVT-10 的知识选择、Manifest 和原生 Conversation 多轮继承判定 PASS，但首轮任务漏列国家代码，用户任务整体为 PARTIAL。
- Function 契约修复 CC 的定向组件回归及 `create_recordset_view` / `create_dataset_view` 两条真实集成交付链路均技术 PASS。IP-CC-03 L1/L2 已验收关闭，正式生产部署 L4 仍为 PENDING。
- 因 PVT-10 仍为 PARTIAL 且 L4 尚未完成，按本冻结文件 §8，**IP-CC-04 最终集成结论为 PARTIAL，BeeSmart Agent v1.0 产品整体验收未完成**。不将其他通过项或 PVT-08 的关闭替代剩余验收要求。
- 完整汇总见 [IP-CC-04 最终集成验收报告](../implementation/IP-CC-04-Final-Integration-Acceptance-Report.md) 和 [BeeSmart Agent v1.0 总体建设总结](../implementation/BeeSmart-Agent-v1.0-Overall-Construction-Summary.md)。
