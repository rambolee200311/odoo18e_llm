# BeeSmart Agent Implementation Plan v1.0

| 文档属性 | 内容 |
|---|---|
| 文档编号 | IP-WD-AGENT-1.0 |
| 版本 | v1.0 |
| 日期 | 2026-12-08 |
| 状态 | 正式冻结；各 CC 仍须另行授权启动 |
| 需求基线 | [BeeSmart Agent SRS v1.0](../SRS-BeeSmart-Agent-v1.0.md) |
| 技术基线 | [BeeSmart Agent TDD v1.0（正式冻结）](BeeSmart-Agent-TDD-v1.0.md) |
| 上位指导 | [ERP Agent 架构设计思想 V1.1](../archive/ERP-Agent-架构设计思想-v1.1.md)、[ERP Agent 建设与验证指南 V1.0](../archive/ERP-Agent-建设与验证指南-v1.0.md)、[ERP Agent 负向架构设计原则 V1.1](../archive/ERP-Agent-负向架构设计原则-v1.1.md) |
| 源码及证据基线 | `wd_agent` 18.0.1.0.8、PVT 总体分析报告 v2、CC-01/02/03、Prototype-01/02 记录 |

## 1. 目标与计划原则

本计划只安排冻结版 SRS/TDD 中尚未完成的 **ADD、IMPROVE** 和确有必要的 **REVIEW** 工作。已有 KEEP 组件作为依赖复用，不重新实现；只在其接口被本计划工作影响时做针对性回归。

计划以四个有明确组件边界的 CC 组织：知识目录与版本、Runtime 知识选择与追溯、Ubuntu/Linux Worker 适配、最终端到端集成验收。前两项有直接依赖，Worker 适配相对独立，完整用户任务及目标环境验收放在最终集成阶段。此处使用 `IP-CC-01` 至 `IP-CC-04` 作为本计划编号，以区别已关闭的历史 CC-01/02/03 及已取消的旧 CC-04/05 自定义数据处理协议；不恢复旧 CC-04/05。

本计划不含实施授权、日程承诺、详细 Test Cases 或新的产品需求。负向架构原则用于范围与组件取舍，不转化为新的审批流程或 Runtime 门禁。本计划评审及冻结本身不启动任何 CC；后续启动遵循项目既有授权方式。

## 2. 建设范围

### 2.1 纳入计划

| 分类 | 工作项 | 计划处理 |
|---|---|---|
| ADD | Knowledge Catalog 与版本管理 | 新增 Mapping/Skill 元数据和版本持久化、Odoo 原生 List/Form 管理、关联、发布/比较/恢复、授权与审计。导入现有 Markdown 内容时保持正文原样并记录来源。 |
| IMPROVE | 知识选择及 Skill/Mapping 关联 | 将静态选择规则逐步接入可维护元数据；支持 Auto、Manual、Auto + Manual、All；Skill 自动加载关联 Mapping 并去重。 |
| ADD / IMPROVE | 当前 Run 的 Knowledge Manifest | 记录本 Run 实际选择与注入内容、版本及哈希；在首次 Responses 请求前尽力写入应用记录和现有事务外日志。诊断日志失败使用现有 fallback、记录证据缺失，不阻断任务。 |
| IMPROVE | Python Worker 部署适配 | 面向正式 Ubuntu/Linux 环境，优先评估并适配 rootless Podman；保留现有 Worker API、IPC、数据边界和结果写入链路。最终方案以实际部署主机验证为准。 |
| REVIEW | 生产环境及遗留路径 | 在 Worker 适配前核实实际 Ubuntu、内核/cgroup、Odoo 服务账户和 Podman 能力；检查旧 Office/Hosted CI 路径是否仍能在 v1.0 运行配置中暴露。仅记录并处理与冻结范围直接相关的事实，不顺带清理或重构遗留代码。 |

### 2.2 明确不纳入

- 不重新建设 Agent Runtime、Thread、用户上下文、Responses/Conversation、ORM 查询、Local Data Workspace、临时结果存储、Python 数据处理逻辑或 View Generator。
- 不扩大当前 List View 能力；不开发 Pivot、Graph、Excel、Office、Hosted Code Interpreter、新的业务写入能力或独立报表引擎。
- 不建设本地任务规划器、上下文引擎、业务正确性验证器、Oracle、语义检索/向量平台、工作流、独立知识管理平台或跨平台 Worker 框架。
- 不因本计划增加 Join/Union/聚合/日期 DSL；不扩大 32 列、Boolean Null 或关系扇出能力。只有另有明确 SRS 需求及证据时再评估。
- 不改写既有 Mapping/Skill 的业务结论，不针对单个 PVT 编写专项查询或答案。内容迁移保持原文；需修正文案时走对应的知识草稿审阅发布流程。

## 3. 依赖关系

```mermaid
flowchart LR
    A[IP-CC-01 Knowledge Catalog 与版本] --> B[IP-CC-02 选择、关联与 Manifest]
    H[目标 Ubuntu 主机信息可用] --> C[IP-CC-03 Worker 适配]
    B --> D[IP-CC-04 产品集成验收]
    C --> D
    E[冻结 SRS/TDD 与单项 CC 授权] --> A
    E --> C
```

- IP-CC-01 与 IP-CC-03 在满足各自前提后可独立推进。
- IP-CC-02 依赖 IP-CC-01 提供稳定的文档、版本及 Skill/Mapping 关联接口。
- IP-CC-04 依赖 IP-CC-02、IP-CC-03 的组件级和必要集成级验收证据，并要求能够访问实际目标 Ubuntu/Linux 服务环境。
- 若 rootless Podman 与实际 Odoo 服务账户/部署条件不兼容，IP-CC-03 暂停在技术方案确认点；记录证据并提交必要的设计修订，不静默换成未隔离执行或自创第二套平台路线。

## 4. CC-01：Knowledge Catalog 与版本管理

### 4.1 目标

为现有 Business Mapping 和 Business Skill 提供可维护、可追溯的持久目录、版本及 Odoo 原生管理界面，保留所有已经确认的知识内容。

### 4.2 范围

- 按冻结 TDD 建立 Knowledge Document/Version 最小数据结构：稳定 code、kind、业务范围、别名/模型线索、启停、Skill-Mapping 关联、来源元数据、版本状态、正文及内容哈希。
- 用 Odoo 原生 List/Form View 提供目录浏览、Markdown 编辑、关联维护、启停、版本比较、发布及历史恢复。
- 已发布版本不可原地覆盖；管理员审阅后发布。恢复保留历史并记录操作者/时间；不增加独立审批角色、审批工作流或自动发布。
- 将当前 `wd_agent/mappings/` 与 `wd_agent/skills/` 中的现有内容导入为初始版本。迁移前后比较正文哈希，保留来源路径；不借迁移机会改写或推测业务规则。
- 管理权限限于授权管理员；Runtime 用户只能读取其可使用的已发布资料。常规知识目录关系允许使用 Odoo 持久模型关系；临时 Result Set 无外键约束保持不变。
- AI 辅助更新仅接收开发侧 Codex 等工具生成的草稿/差异，由管理员审阅；生产 Runtime 不访问源码仓库，不建设源码监听器。

### 4.3 依赖

- 已冻结 SRS v1.0、TDD v1.0。
- 当前六套 Mapping 和五份 Skill 文件、现有 ACL/管理员组及 Odoo Web 原生 List/Form 能力。
- 不依赖 Local Data Workspace 或 Worker 变更。

### 4.4 交付物

- Knowledge Document/Version 模型、访问控制与原生 List/Form Views。
- 受控的初始内容迁移及迁移核对记录。
- Draft、发布、不可变历史、比较、恢复和来源审计功能。
- 组件自动化测试、必要的 Odoo 集成测试及本 CC 实施/测试记录。

### 4.5 验收标准与验证层次

- **L1：** 唯一标识、关联、状态转换、内容哈希、已发布版本不可覆盖、比较和恢复均按 TDD 工作；版本恢复不删除历史。
- **L2：** 管理员可通过 Odoo 原生 List/Form 管理资料；普通运行用户不能写入/发布，且只能读取有权使用的已发布资料。
- 迁移后的每份 Mapping/Skill 正文与既有文件一致，迁移来源可追溯；迁移不因内容无法确认而补写业务规则。
- 无独立审批角色、无自动源码监听/发布；不改变 Runtime 的当前加载路径。本 CC 不要求真实模型或浏览器业务任务验收。

### 4.6 退出条件

L1/L2 验收证据齐全、现有知识迁移可核对、普通用户与管理员权限边界通过后结束。未满足项作为实际问题记录，不以扩大产品范围代替修复。

## 5. CC-02：Runtime 知识选择、关联加载与 Manifest

### 5.1 目标

使现有 Runtime 能按用户选择和任务上下文加载正确的已发布 Mapping/Skill，并追溯当前 Run 实际注入的内容，同时保持 Provider Conversation 原生上下文行为。

### 5.2 范围

- 在现有 Agent UI/Message 流程接入 Auto、Manual、Auto + Manual、All 四种选择模式及任务提交前的可见选择项。
- Auto 使用现有别名/模型线索与当前 Odoo 页面/任务上下文，并结合目录元数据和资料关联；保持简单、可解释，不建设意图识别或语义检索引擎。
- Manual 保留用户明确选择的有效 Mapping/Skill，不再用 Auto 相关性规则过滤；选择 Skill 后带入其已启用、已发布关联 Mapping。Auto + Manual 合并去重。All 仅加载当前用户有权使用的全部已启用、已发布资料。
- 按稳定文档/版本身份去重。现有静态别名表/文件路由只作为迁移初值；迁移后由目录元数据维护，除证据所需外不重写正文。
- 复用 Thread/Conversation 进行上下文继承，不新增独立上下文引擎。Manifest 只声明当前 Run 的选择与注入，不声明模型不能利用 Conversation 历史知识。
- 在现有 Message（或 TDD 审查确认的单一现有记录承载处）保存用户选择和当前 Run Manifest；首次 Responses 请求前尽可能写入，并为可关联的后续请求/工具事件记录 Run 与 Manifest 哈希。
- 遇到诊断日志写入错误时使用现有 `runtime_logging.py` fallback；应用记录与事务外日志均失败时标记证据缺失。任何单纯诊断日志失败都不得阻断首个/后续 Responses 请求或终止用户任务。
- 不记录完整业务数据、完整结果集或完整知识正文到诊断事件；只记录清单、稳定标识、版本、哈希、模式、选择来源/原因及必要警告。

### 5.3 依赖

- IP-CC-01 提供已发布目录、版本指针、权限和 Skill-Mapping 关系。
- 复用现有 `agent_runtime.py`、Thread/Message、Responses/Conversation、工具 Schema 和 Runtime 日志机制；不得更改工具 Schema。

### 5.4 交付物

- Resolver 与四种模式的最小实现、当前 Agent UI/Message 的选择值传递。
- Skill-Mapping 关联加载/去重及当前 Run 输入构造。
- Message Manifest 字段或选定的单一现有承载方式；事务外诊断事件与非阻断回退行为。
- Resolver/运行链路自动化测试、Responses 捕获器组件集成测试和本 CC 实施/测试记录。

### 5.5 验收标准与验证层次

- **L1：** 覆盖四种模式、复合领域、重复 Mapping、停用/草稿/无权资料、手动选择不被 Auto 再过滤，以及 Skill 关联 Mapping 自动加载。
- **L1：** 核对 Manifest 的 Run、模式、文档 code/version/hash、选择来源/理由及警告；只包含本 Run 实际选择并注入的内容。前一轮 Conversation 内容不伪装为本 Run Manifest。
- **L2：** 使用 Responses 捕获器核对 Manifest 对应实际构造的本 Run 输入；检查后续请求/工具日志在可用时引用相同 Run/hash；验证发布版本变化不改写已开始 Run 的已读快照。
- **L2：** 注入 Message 写入失败、事务外 logger 写入失败及两者均失败场景，确认现有 fallback 被调用、证据缺失被如实标记且模型请求继续；不因日志错误终止任务。
- **L2：** 验证 Thread/Conversation 历史仍由原生会话机制承载，不增加历史裁剪、清理或独立上下文状态模型。
- 不做用户业务结果核对，不在 Runtime 中新增 Oracle、知识正确性门禁或强制任务计划。

### 5.6 退出条件

四种模式、关联加载、去重、Manifest 一致性及日志失败非阻断行为通过 L1/L2；手工选择与运行权限不越界。所有 Responses 请求失败、超时、中断及回滚路径均可按可用证据诊断，证据缺失不影响任务继续。

## 6. CC-03：Ubuntu/Linux Python Worker 适配

### 6.1 目标

在真实正式部署环境中，为现有 Python Worker 替换 macOS 原型启动器，优先采用 rootless Podman，同时不改变已经验收的临时数据集加工接口。

### 6.2 前置核查与范围

- 实施前记录目标主机 Ubuntu 版本、内核、cgroup/controller、Odoo systemd 服务账户、Podman 版本、rootless user namespace/subuid/subgid 及所需资源限制可用性。
- 以 rootless Podman 为优先适配方案，依 TDD 的单一 Ubuntu/Linux launcher 与现有 broker 集成；保留现有 Function、Worker API、JSON 行帧 IPC、Dataset refs、Schema 和 Result Set 写入/回滚。
- 在不扩大 Worker 范围的前提下，验证当前设计的隔离边界：无业务 ORM/数据库连接/凭据、无网络、无宿主目录写入、必要只读文件系统/临时文件、超时、资源限制及失败回收。
- 若目标 Odoo 服务账户不能运行 rootless Podman，或实际 cgroup 无法实现计划边界，暂停该路线并提交基于现场证据的适配修订；不得静默降低隔离要求或直接改用未隔离执行。
- 不建设跨平台抽象、容器编排平台、新的数据代理、安全管理平台或第二个脚本 API。macOS 原型作为历史验证路径保留。

### 6.3 依赖

- 冻结 TDD v1.0、Prototype-01/02 现有 Worker/IPC 证据及现有 `test_local_script_executor.py`。
- 目标 Ubuntu/Linux 主机和 Odoo 实际服务账户可用于核查；没有目标环境时，CC-03 不能声称生产适配完成。
- 不依赖 CC-01/02；但 CC-04 产品集成必须等 CC-02、CC-03 均结束。

### 6.4 交付物

- 单一 Ubuntu/Linux Worker launcher 与现有 executor/broker 集成。
- 镜像构建/部署说明及经核验的目标环境参数；不承诺跨平台。
- L1/L2 自动化与组件集成测试报告、环境预检结果、失败关闭和已知限制记录。

### 6.5 验收标准与验证层次

- **L1：** Worker 获取的输入仅限当前 owner/run/有效期 refs；父子 IPC 和现有数据读写协议保持兼容；正常写入生成新 Result Set，异常/超时无部分输出并触发既有回滚。
- **L1/L2：** 在目标环境核验隔离及资源边界实际生效，检查进程身份、网络、环境变量/秘密、挂载、数据库访问、超时 kill 和资源回收；不能确认边界时不得运行用户脚本。
- **L2：** 与现有 ORM broker、Local Data Workspace、Runtime 和 View Generator 集成，结果能够经既有 result_ref 展示；完整业务记录仍留本地。
- 在 CC-03 结束时仅报告组件和集成验证结果；若尚未通过实际生产服务生命周期验证，不标记 L4 生产部署验收通过。

### 6.6 退出条件

Ubuntu/Linux Worker Launcher 与既有工具/IPC 兼容；L1/L2 证据和生产主机预检完整。需 L4 的实际服务生命周期确认留给 IP-CC-04。若隔离不可用，报告阻断原因并等待设计/环境决策，不通过降级来结项。

## 7. CC-04：最终产品集成与用户任务验收

### 7.1 目标

在 Knowledge Catalog、Runtime 选择/追溯和 Ubuntu Worker 均具备组件验收证据后，验证完整 Odoo Agent 用户链路及目标部署环境，并由用户分别判定业务结果。

### 7.2 范围与候选任务

全部任务使用真实 Odoo Agent Runtime、现有 `odoo18e_llm` 数据库（不新建数据库）、冻结任务文本及当时批准的 Mapping/Skill；按冻结 TDD 使用 GPT-6 Luna，不擅自切换模型或模型参数。在真实 Agent UI 中提交，并以真实浏览器打开最终 Odoo List View。不得提供技术答案、PVT 专用逻辑、额外 Prompt 或未授权修复。除 PVT-10 依定义在同一 Thread 连续进行四次任务外，其余按任务原要求创建新 Thread。每项实际执行任务均单独记录完整报告和链路分析。

按冻结 TDD 的需求影响建议选取以下 PVT 候选，最终顺序和是否纳入以 CC-04 单项授权为准；候选不是机械地重跑全部 PVT：

| PVT | 覆盖目的 | 选择方式及验收边界 |
|---|---|---|
| PVT-05 当前库存查询 | Auto 模式、Stock/Project 知识关联及 List View 端到端。 | 复用原始任务；技术链路检查新知识选择机制。业务数据由用户判断。 |
| PVT-06 入库订单产品明细 | Manual 模式、手选入库 Skill/Mapping、关系知识与本地加工交付。 | 按冻结原始任务与新选择流程执行；不为确保通过修改 Skill/Prompt。 |
| PVT-02 Hoymiles 产品档案 | Auto + Manual、复合业务知识组合与任务执行链路。 | 历史第十轮业务部分失败是已知风险；本次报告必须单列用户业务判定，不预设 PASS，也不添加 Hoymiles 专项逻辑。 |
| PVT-07 出库订单产品明细 | Auto 模式下的 Outbound Skill 及 Mapping 自动关联、技术错误反馈和 View 交付。 | 复用原始任务。此前用户确认的业务 PASS 作为历史证据；因 Resolver 改变而做针对性集成回归。 |
| PVT-10 同 Thread 连续修改 List View | All 模式下当前 Run 的知识选择，以及多轮任务对原生 Conversation 历史上下文的继承。 | All 只决定当前 Run 加载哪些知识；同一 Thread 后续 Run 继续使用原生 Conversation 历史。每份 Manifest 只记录该 Run 实际选择并注入的知识，不表示模型无法利用历史消息；不建设独立上下文引擎。依原定义在同一 Thread 连续提交四次用户任务；每次输出独立链路报告，最后合并汇总。 |
| PVT-08 月度产品出入库统计 | Python Worker 生产适配后的完整取数、加工、结果 View 和真实部署链路。 | 复用原始任务；此前 macOS Prototype-02/PVT-08 仅作历史基线，不能代替 Ubuntu/Linux L4。用户判业务结果。 |

PVT-01、PVT-03、PVT-04 等不受本次改动影响的既有 KEEP 能力复用 TDD 已列有效证据，不重复执行。PVT-09 暂不列为必要任务：当前历史库存业务事实未验收，且它不覆盖本计划新增的知识管理能力；如后续有明确业务需求再单独评估。

### 7.3 目标生产环境验证（L4）

在实际 Ubuntu/Linux Odoo 服务主机及实际服务账号下，验证 Worker 启动/关闭、权限身份、rootless Podman 配置、cgroup/资源限制、无网络与凭据、父子 IPC、超时回收及 Odoo 生命周期。记录宿主和配置证据。只有该环境验证满足 TDD §8 边界后，方可声称 Worker 生产部署验收通过；无法取得目标主机时，标记 BLOCKED/未验证，不以本地 Mac 结果替代。

### 7.4 交付物

- 按 TDD 矩阵完成的受影响组件回归/集成证据及所有被选 PVT 的执行报告。
- 每次真实模型与 Function Calling 的逐次输入/可见输出、Token、耗时、实际工具参数/返回、ORM/Worker 本地处理摘要、知识 Manifest、最终链接及浏览器技术状态。
- 可获得的实际费用和性能数据；不可获取的值明确标为未知。
- 每项任务独立的技术验收状态和用户业务验收状态；PVT-10 四轮独立报告及汇总；L4 主机验证记录。
- 未解决风险、证据缺口及 KEEP 证据复用清单。

### 7.5 验收标准

- 所选任务都在批准的模型、数据库、知识和 UI 条件下实际提交；执行状态完整标注，不静默重试或改变变量。
- 技术验收确认工具链路、权限、安全边界、数据集本地性、结果结构、View 链接和可访问性。技术成功不自动等于业务 PASS。
- 用户针对业务范围、数据归属、字段和统计口径作出确认；未确认时标记 NOT VERIFIED。历史已失败任务不能通过技术报告改写为业务 PASS。
- 无新增 Runtime Oracle/二次业务核对；任务失败依证据归类。单次失败本身不触发代码/知识/提示词变更。
- L4 目标部署验证通过，或如实标记 BLOCKED/NOT VERIFIED，不能宣称生产 Worker 已验收。
- 经 CC-04 批准确定为必要的 L3 任务及 L4 目标部署验证全部完成前，不得宣称 BeeSmart Agent v1.0 产品整体验收通过；未完成或 BLOCKED/FAIL/NOT VERIFIED 时，只能报告已完成部分和遗留项。
- 所有选定任务报告和链路分析完整；保留 TDD 的用户最终业务决策权及不增加非必要门禁原则。

## 8. 验收追溯安排

| CC | 对应 TDD/SRS 追溯项 | 主要层次 | 复用与新增验证 |
|---|---|---|---|
| IP-CC-01 | TDD FR-KM-01/02/03/07/08/09/10；DP-10；SRS §5.5 | L1、L2 | 新增目录/版本/ACL测试；知识 Markdown 正文按迁移哈希检查，不做业务内容重写评审。 |
| IP-CC-02 | TDD FR-KM-04/05/06/11/12/13；FR-AG-03/05；FR-LOG-01/02/04/05/06；DP-02/10；SRS §§5.5、7.3 | L1、L2 | 新增四模式、关系去重、Manifest 与日志失败非阻断测试；Thread/Responses 保持路径做必要回归。 |
| IP-CC-03 | TDD FR-PY-02/03/04/06、FR-DW-09、FR-LOG-03；DP-04/06/07；SRS §§7.1–7.2 | L1、L2；L4 留 CC-04 | 新增 Launcher/部署适配测试；CC-01/02 临时数据、权限、结果 API 只在受影响接口回归。 |
| IP-CC-04 | TDD §12.1 L3/L4、§12.3 PVT 候选、FR-AG/FR-KM/FR-LOG/PY/DW/VG 受影响路径及 SRS §11 | L2 汇总回归、L3、L4 | 仅对改动影响链路执行集成任务；其他 KEEP 需求复用 TDD 已接受证据。真实业务判定由用户提供。 |

未列入 CC 的 SRS 需求仍由 TDD §12.3–12.4 的逐项矩阵管理。其已通过的 KEEP 组件及有效证据不安排重建或无变更全量重测。若某 CC 改动触及 KEEP 接口，则仅增加必要的关联回归。

## 9. 风险、外部前提与范围控制

| 事项 | 对计划的影响 | 处理原则 |
|---|---|---|
| 目标 Ubuntu/Linux 主机信息尚未在本地工作区核验 | CC-03 的 Launcher 具体适配和 CC-04 的 L4 无法提前证明。 | 先在实际服务主机收集 TDD 要求的环境事实；没有目标环境则标记阻断，不猜版本/资源值。 |
| rootless Podman 的服务账号与 cgroup 能力未知 | 优先路线具有待确认前提。 | 仅依据现场证据做最小单一 Launcher 适配；若不兼容，提交设计修订，禁止静默降级。 |
| PVT-02 业务归属既有部分失败 | 新选择机制的技术成功不能推出业务正确。 | 将知识选择/注入和用户业务判定分开记录；不以工具门禁补偿模型/知识问题。 |
| PVT-09 历史货龄口径未验收 | 不属于本计划新能力的必要验收。 | 不纳入强制任务；业务事实确认后另行决定。 |
| 旧 Office/Hosted CI 代码可能存在 | 可能与当前范围的产品呈现混淆。 | 仅检查 v1.0 运行配置是否暴露；不重写 Office，不顺带清除代码。 |

本计划任何范围变更均须先指明对应 SRS 需求、可复现缺陷或证据支持的通用能力缺口，并经过单独评审。不得因 CC 测试的单次模型失败而自动增加产品功能、Task Planner、Skill Engine、数据处理协议或业务验证门禁。

## 10. 文档与证据版本记录

| 版本 | 日期 | 说明 | 状态 |
|---|---|---|---|
| v1.0 Draft | 2026-12-08 | 基于冻结 SRS/TDD、当前源码和既有 CC/PVT 证据，安排仅含 ADD/IMPROVE/必要 REVIEW 的实施范围、4 个组件/验收 CC 及对应验证层次；纳入负向架构原则，澄清 Run Manifest/Conversation 边界及整体验收条件；不安排 KEEP 重建 | 提交冻结评审 |
| v1.0 Frozen | 2026-12-08 | 评审通过，正式冻结为 BeeSmart Agent Implementation Plan v1.0 | 正式冻结 |



## 11. 当前执行状态更新（2026-12-09）

本节记录冻结计划下的实际验收进度，不改变 Implementation Plan v1.0 的需求范围、CC 划分或验收标准。

| 工作项 | 当前状态 | 执行决定 |
|---|---|---|
| IP-CC-01 Knowledge Catalog | PASS，已验收关闭 | 复用已归档 L1/L2 证据 |
| IP-CC-02 Runtime Knowledge Selection | PASS，已验收关闭 | 复用已归档 L1/L2 证据 |
| IP-CC-03 Worker 适配 | 用户正式验收并关闭；L1 PASS、L2 PASS；L4 PENDING | 不重复 L1/L2；L4 留待正式目标环境 |
| IP-CC-04 产品集成 | 用户已批准实施；PVT-05、PVT-06、PVT-07 PASS 并关闭；PVT-10 All/Manifest/多轮上下文 PASS、用户任务 PARTIAL；PVT-02 报告已接受归档但任务 INCOMPLETE | AWS Ubuntu PVT-02/PVT-08 准备当前因本 Thread SSH 认证失败而 BLOCKED；恢复连接后核验并对齐代码、知识、测试数据和 Worker 配置；不提交用户任务 |

IP-CC-03 Ubuntu 证据见 [Ubuntu 24 远端部署与 L2 验证报告](../implementation/IP-CC-03-Ubuntu24-Remote-L2-Deployment-and-Validation-Report.md) 及 [项目验收状态](../implementation/Project-Acceptance-Status.md)。该 L2 结果不等同于 L4，也不代表 BeeSmart Agent v1.0 整体验收完成。
