# BeeSmart Agent v1.0 Release Acceptance Plan v0.1 Draft

| 属性 | 内容 |
|---|---|
| 状态 | Draft，待用户评审；不是已执行验收报告 |
| 日期 | 2026-12-14 |
| 产品名称 | BeeSmart Agent |
| 计划基线 | 冻结的 BeeSmart Agent SRS/TDD v1.0，及经用户批准的本发布基线 |
| 当前源码 | `wd_agent 18.0.1.0.41`，CC-BSA-KEI-01 代码、测试及验收文件已由关闭提交建立基线；正式 RC tag/发布仍待用户批准 |
| 关联计划 | [Release Plan](BeeSmart-Agent-v1.0-Release-Plan-v0.1-Draft.md)、[Readiness Gap Analysis](BeeSmart-Agent-v1.0-Release-Readiness-Gap-Analysis.md)、[Architecture Documentation Index](../BeeSmart-Agent-Architecture-Documentation-Index.md) |

## 1. 目标和能力分类

本计划为最终 Release Candidate 建立可追溯验收方法，覆盖全新安装、已有 Odoo 环境升级、产品架构能力、八项产品能力、知识生产与复用、Usage/Spend/Budget、权限边界、历史遗留和六项交付成果。它不表示验收已执行，也不预填 PASS。

五项产品架构能力为 Knowledge Management、Security Management、Data Access、Intelligent Execution、Business API。它们描述产品责任域。ORM、Responses/Conversation、Function Calling、Local Data Workspace、Python Worker、Hosted Code Interpreter、Odoo Action/Attachment 和 ONLYOFFICE 是技术执行机制，按具体业务路径实现责任域，不是平级架构分类。八项用户/运营产品能力与五项责任域的映射见 Architecture Documentation Index。

v1.0 Business API 只验收现有可信注册、固定绑定、授权/Enabled、参数校验、事务/审计及扩展框架；不要求新增或交付生产业务 API。wd_agent_api_test 不算产品功能。

## 2. 已批准的产品和环境基线

- 产品名称为 BeeSmart Agent；Prototype 只保留在历史材料原文和目录路径中。
- 优先支持 Odoo 18 CE、Python 3.11、Ubuntu 24.04 LTS。它们是优先目标，不自动形成对所有 build、架构、PostgreSQL 版本或部署方式的兼容承诺。
- 默认在本地 Docker 环境执行产品验证。仅 Linux Worker 或目标平台兼容性验证使用相应 Linux 环境。
- 每次 RC 验收记录 Git commit/tag、manifest 版本、源码摘要、Odoo build/edition、Python、PostgreSQL、OS/CPU、Worker/OnlyOffice 配置、数据库/Filestore 标识、用户身份及模型路由。未知项标为未知。
- Release Candidate 是验收源码基线；正式版本号和发布 tag 在验收完成后由用户批准决定。不得把当前 manifest 版本或 RC 名称误当最终产品版本。

## 3. 证据与状态规则

| 证据类型 | 可证明 | 不能单独证明 |
|---|---|---|
| 自动化/L1 | 代码逻辑、权限分支、数据结构、事务和可复现缺陷。 | 真实 UI、目标平台可安装、模型工具选择、业务结果接受。 |
| Odoo 集成/L2 | ORM、OWL/RPC、附件、Worker、配置和授权路径的环境交互。 | 模型在所有任务都正确调用工具或业务结果正确。 |
| Security TV/L4 | 指定用户、调用入口、撤权边界和跨 Worker 行为。 | 一般业务结果正确性。 |
| 真实模型任务/HVR | 实际输入、Conversation/Responses/Function、知识 Manifest、Usage、工具和交付结果。 | 单次成功代表普遍可靠，或用户未确认的结果已接受。 |
| 手册走查 | 指定角色可按本手册完成该次操作。 | 未覆盖权限、部署、业务和环境场景。 |

最终报告每项使用 PASS、FAIL、PARTIAL、NOT RUN、ACCEPTED WITH LIMITATIONS，并列证据链接、环境/身份/源码范围及限制。真实模型任务各自独立报告 Responses、Function Calling、Input/Cached/Output Tokens、Hosted CI、耗时和可核实成本；最终 Usage 或价格未知时注明待核实/rate_missing，不估算。

## 4. 可复用历史证据

- CC-04 TV01–TV08、Business API 授权路径分离和 AWS 双 Worker 独立撤权的既有 PASS 可按其源码/环境边界引用；不重跑完整 Security TV。只有 RC 改变相关路径或出现新风险证据时才增加最小补验。
- CPST 知识生成、用户编辑、保存、发布、版本和 Manifest 链路的既有证据可用于对应技术项。Thread B Excel 模板布局交付失败保持失败；不把知识管理通过等同文件业务验收通过。
- CC-AUBM-01/02/03 既有 11/11、9/9、18/18 定向测试及真实 HVR 可按原范围引用。它们不代表 Hosted CI 有价、管理员 UI 已验收或全量回归通过。
- 不合并历史 CPST 4 Fail/9 Error、AUBM ATR-RUN-012 3 Fail/9 Error、较早 4 Fail/17 Error 等不同源码/运行记录。
- PVT、TV、HVR 和最终报告保留运行身份、契约、环境、数据、失败和用户接受状态。CC 关闭不改写失败/deferred。

## 5. 验收矩阵

| 验收域 | 关键证据 | 既有证据与补验范围 |
|---|---|---|
| Release Candidate 与依赖 | Git commit/tag、模块版本、依赖摘要、Odoo/Python/PostgreSQL/OS/架构、Profile。 | `.40` 部署验证 Profile 与依赖清单保留为既有环境证据；当前 `.41` KEI 改动以本地两库升级和定向测试为证，工作区尚未形成新 Git 基线。Odoo CE/生产平台尚未验证。 |
| 全新安装及初始化 | 在隔离的新 Odoo 18 Profile 安装依赖 addon 和 wd_agent；检查数据库结构、ACL/Rules、菜单、资产、Cron、目录初始状态、日志。 | 本地 Odoo Enterprise `18.0+e-20250619` 隔离新装通过；hook 导入 11 项并发布。CE/Profile 兼容仍待验证；报告保留定向测试计数差异。 |
| 已有环境升级 | 有恢复点的隔离数据库升级；核对迁移、Thread/Attachment/Knowledge/Usage/价格/预算和 Filestore。 | `.39` 到 `.40` 隔离升级通过，原有 11 个 Knowledge 文档保留；不覆盖生产升级场景和其他 Odoo build。 |
| 备份和恢复 | 备份一致配对数据库、Filestore 和必要配置；恢复到隔离目标并核对附件、模块版本及内容。 | PostgreSQL 16.14 custom dump 与 64 个 Filestore 文件恢复到独立库；Odoo ORM 读取附件 SHA-256 与源值一致。生产恢复目标和灾备指标仍待验证。 |
| Odoo 配置 | 验证进程实际生效参数、数据库、日志、worker/cron 和 limit_time_real。 | limit_time_real=1800 仅对已核实 Agent Profile 有效；不外推到任意 Odoo 服务。 |
| Knowledge Management | Knowledge Catalog、Public/Private、owner/share、版本、引用层级、发布/撤销、Manifest、Create Skill 和新 Thread 复用。 | 复用 CPST 已通过链路。业务内容由用户验收；Thread B 文件布局失败独立列出。 |
| Knowledge 文件发布 | 两个独立 Odoo 数据库之间，单项/批量 ZIP 导出、下载、上传、预览、code 幂等导入、Draft/发布、依赖引用、历史恢复及普通用户操作可见性。 | CC-BSA-KEI-01 已 CLOSED，A-01–A-11 全部通过；源 ZIP 已下载检查，用户完成目标导入/发布，目标状态及 UI Restore 已核验。通用 Odoo Import records/Export All 仍可见，知识包专用动作不可见。 |
| Security Management | Agent Object 与 Odoo ACL/Record Rules 交集；API 独立授权、API Enabled 范围；知识共享不扩业务权限。 | 复用已通过 Security TV/L4。按 RC 变更影响做最小核验。 |
| Data Access | ORM 读取、结果范围、Workspace 合法授权快照、所有者/Run/公司/Schema/TTL 行为。 | 复用现有 L1/L2 与 Security 证据；不重复已通过 Object Access。 |
| Intelligent Execution | 原生 Conversation 与顶层 instructions 注入、Responses/Function 调度、Incomplete Response/继续执行、事务及实际 Usage/失败持久化。 | 依据冻结 TDD 和既有报告；按候选变化或缺证据补充，模型任务逐次独立记录。 |
| Business API | 注册表、固定绑定、Enabled/授权、参数校验、API 自身调用者授权/操作与返回范围、普通 Odoo 路径不受 Agent Enabled 影响。 | 框架和独立撤权可复用；v1.0 不新增生产 API。测试 API 不列入产品清单。 |
| Office 文件和结果交付 | 上传字节、Provider/Hosted CI 文件访问、最终附件、下载/打开性、模板布局和业务字段核对。 | CPST Thread B 输出未保留模板布局；链路证据不足，根因未知。按产品发布影响决定是否需要新证据，不能猜因。 |
| Usage、Spend、Analytics、Budget | 每 Response 用量/历史快照只计一次；金额精度；Amsterdam 月份；Hosted CI 计价/缺价补算；权限、提醒和预算策略。 | AUBM 定向和部分 UI 证据可引用。管理员 UI、Hosted CI 有效价格/历史补算及 ATR-RUN-012 分类仍是交接事项。 |
| Linux Worker | 指定 Linux Profile 中 rootless Podman、实际服务用户、预载镜像摘要、无网络/只读/权限、cgroup 与结果交接。 | Ubuntu 24.04 x86_64 L2 可作为已有环境证据；Docker Desktop 嵌套 Podman 失败是环境兼容限制，不声称 Odoo Runtime Worker 通过。 |
| OnlyOffice | 验证 addon 安装依赖、Docs 服务 URL/JWT 配置、私有附件只读预览。 | Odoo connector addon 为 wd_agent 硬依赖；Docs 服务为只读预览路径条件依赖，不编辑或回写附件。目标部署未实测时保持待验证。 |
| 历史 PVT/TV/HVR | 按合同、源码、身份、数据、权限和真实结果建立逐项状态。 | Action 1208 保留技术失败和 UID 2 Administrator 偏差。CC-04 PVT/CMR deferred 保持原状态。 |
| 六项交付 | 源码、架构、部署、用户、开发和报告均对应当前 RC。 | 用户/管理员/开发手册需后续完成并实 UI 走查；本轮只完成架构索引和部署手册草案。 |

## 6. 历史发布事项及不可改写状态

| 事项 | 历史状态 | 验收处理 |
|---|---|---|
| CPST Thread B | 已发布 Skill 版本加载；CMR 输出未保留原 Excel 模板布局，Provider/Hosted CI 文件字节链路证据不足，根因未知。 | 保留失败及证据不足。先判断 v1.0 文件处理承诺影响；不猜测、不自动重跑/改代码。 |
| PVT-08 Action 1208 | 技术交付失败；结果集异常、Action 无法打开；身份为 UID 2 Administrator，调用链路证据不足。 | 不视为普通用户或安全验收通过；评估发布影响并另行批准实际任务。 |
| CC-04 PVT/CMR | Security PASS、批准范围内 Technical Delivery PASS、Business Acceptance DEFERRED。 | 未完业务回归转产品综合验收；保留历史状态和用户决策。 |
| CPST 全量 4 Fail/9 Error | 历史全套失败；后续定向验证不能代替全量分类。 | 对原日志按候选和功能影响归类；按发布需要决定针对性工作。 |
| AUBM ATR-RUN-012 3 Fail/9 Error | 独立历史失败集，不与其他运行合并。 | 保留报告并逐项分类。 |
| Hosted CI 价格 | 实际 usage 处于 rate_missing。 | 配置有效价格及补算属于发布交接项；不虚构费用。 |
| AUBM 历史费用/提醒 | 已接受错误 Generation 2 快照、修正 Generation 3 快照及历史提醒。 | 保留审计；验证现有汇总只用最新快照，不删除或改写历史。 |
| 管理员真实 UI | 普通用户 UI 和管理员 ORM 权限路径已有部分证据；管理员完整界面操作未验证。 | 需要系统管理员真实界面走查。 |

## 7. 执行顺序及入口/退出条件

1. **A — 锁定 RC 与环境**：明确源码 commit/tag、manifest 版本、依赖、非生产环境、隔离数据库/Filestore、角色和授权。Release Candidate 不能等同正式版本。
2. **B — 部署与升级验证**：先验证全新安装、Knowledge 初始化和升级，再验证一致备份/恢复。对共享数据库不做破坏性操作。
3. **C — 架构能力与安全集成**：针对 RC 差异核验五项产品架构能力，复用有效 Security TV/L4。
4. **D — 用户业务和 Private Skill**：执行有必要的真实用户/知识闭环验证。每项真实模型任务单独报告；失败后先提交证据和分析，按授权流程处理。
5. **E — AUBM 与管理员**：验证缺价补算、管理员 UI、预算月份/阈值/提醒、金额精度及历史快照。
6. **F — 历史项和手册走读**：判断历史失败对 v1.0 发布的影响，完成普通用户、知识管理员、系统管理员和开发者指南走读。
7. **G — 最终报告与用户决定**：报告 PASS/FAIL/未验证/用户接受限制和推荐结论，提交用户审阅；用户决定正式发布与最终版本号/tag。

退出条件：每项发布声明均有对应证据；历史失败没有被改写；必须解决项有验证证据或由用户明确接受限制；新装、升级与恢复路径按已批准范围实际演练；手册与实际 UI 一致；最终正式发布仍由用户决定。

## 8. 最终验收报告最低字段

- RC commit/tag、manifest 版本、源码摘要、目标环境、用户身份与数据范围。
- 六项交付物状态。
- 五项产品架构能力及八项产品能力的需求、实现、验收追溯。
- 新装、初始化、升级、备份/恢复、依赖和服务配置证据。
- Security、Technical Delivery、Knowledge Acceptance、Business Acceptance 分开记录。
- 复用的历史证据及其源码/身份/环境边界。
- Thread B、Action 1208、PVT/CMR、全量测试、Hosted CI/AUBM 遗留原始状态。
- 每次真实模型任务的完整调用链、Usage、成本状态及结果。
- 总体结论 READY / READY WITH ACCEPTED LIMITATIONS / NOT READY / INSUFFICIENT EVIDENCE，明确这是建议；正式发布须用户批准。
