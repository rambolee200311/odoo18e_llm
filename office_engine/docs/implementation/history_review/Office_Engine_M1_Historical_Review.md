# Office Engine M1 历史复盘

**状态：** 阶段历史复盘稿，供负责人审阅  
**资料边界：** 本报告按归档索引阅读 M1 的 CC、IHR、ATR、HVR、FR、TV、SRS、TDD 与计划；不修改任何原始状态。Git 当前可见历史从 2026-11-12 开始，无法独立重建 M1 每次代码提交，旧提交信息仅在 M1 归档报告中有记载。  
**时间口径：** 文档记录的阶段日期为 2026-10-20 至 2026-10-22，共 3 个自然日；实际工时、各 CC 实际投入时长与 Agent 运行时长均为 **UNKNOWN**。

## 1. M1 目标和实际边界

M1 的原定职责是建立受限 Office 文件处理核心、独立读回验证和 Odoo 文件/请求桥接，为后续自然语言 Mapping 铺路。M1 不包含 Agent 自主理解业务字段、从 Odoo 检索业务记录、Mapping 编辑确认界面或 Office Skill 生命周期。M1 的 `office_core` 接收调用方明确给出的 Mapping Plan；它本身不是自然语言规划器。

实际交付包括 `office_core`、独立 `office_verify`、Odoo 附件与请求服务、聊天入口拦截/错误反馈，以及一个限定的 XLSX 聊天样本。归档结论为“核心交付 PARTIAL”；CC-006 的 MVP 关闭没有将 CC-004/005 的 `NOT SATISFIED` 改为满足。来源：[M1 最终交付报告](../office-engine-m1/M1-FINAL-DELIVERY-REPORT.md)、[M1 归档索引](../office-engine-m1/M1-ARCHIVE-INDEX.md)。

## 2. 按 CC 还原实施过程

| 日期 / 工作项 | 建立原因与目标 | 过程、测试及失败 | 实际交付与后续影响 |
|---|---|---|---|
| 10-20 起，CC-OFFICE-M1-001 核心基础 | 建立可独立运行的 Office 处理层，约束解析范围、资源预算和可写 Mapping Plan。 | IHR/ATR 记录了受控输入、格式边界、Mapping Plan 校验、候选写入和资源/异常拒绝。HVR/FR 将其限定为纯 Python Core 的契约验证；不证明 Odoo、Provider 或任意 Office 模板链路。 | `office_core` 成为 M1 文件处理基础，并被后续 M2 的文件/候选思路复用。按 CC 范围 SATISFIED。来源：[CC-001 IHR](../office-engine-m1/CC-OFFICE-M1-001/IHR-OFFICE-ENGINE-M1-CORE-FOUNDATION.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-001/ATR-OFFICE-ENGINE-M1-CORE-FOUNDATION.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-001/HVR-OFFICE-ENGINE-M1-CORE-FOUNDATION.md)、[FR](../office-engine-m1/CC-OFFICE-M1-001/FR-OFFICE-ENGINE-M1-CORE-FOUNDATION.md)。 |
| 10-20 至 10-21，CC-OFFICE-M1-002 回读验证 | 避免把写入成功等同于文件结果正确，独立读取候选并核对声明效果。 | 单独实现/验证 `office_verify` 读取路径；测试目标值、公式/结构回读和失败关闭。真实复杂文件的广泛保真仍不在该 CC 证明范围。 | 获得可复用的独立验证器；后续 M2 将其扩展成 Candidate Expected Effect 验证，但职责由此延伸，后续也出现了验证契约误拦截与修正。按 CC 范围 SATISFIED。来源：[CC-002 IHR](../office-engine-m1/CC-OFFICE-M1-002/IHR-OFFICE-ENGINE-M1-READBACK-VERIFICATION.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-002/ATR-OFFICE-ENGINE-M1-READBACK-VERIFICATION.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-002/HVR-OFFICE-ENGINE-M1-READBACK-VERIFICATION.md)、[FR](../office-engine-m1/CC-OFFICE-M1-002/FR-OFFICE-ENGINE-M1-READBACK-VERIFICATION.md)。 |
| 10-21，CC-OFFICE-M1-003 附件事务 Spike | 确认 Odoo 附件创建、事务回滚、权限和 filestore 清理是否适合作为持久化基础。 | 以 Odoo ORM/事务和清理行为验证附件生命周期；这是技术 Spike，不是完整 Provider 或用户成功路径。 | 证明附件服务可复用 Odoo 原生事务/附件机制，避免另造文件存储。按 Spike 范围 SATISFIED。来源：[CC-003 IHR](../office-engine-m1/CC-OFFICE-M1-003/IHR-OFFICE-ENGINE-M1-ATTACHMENT-SPIKE.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-003/ATR-OFFICE-ENGINE-M1-ATTACHMENT-SPIKE.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-003/HVR-OFFICE-ENGINE-M1-ATTACHMENT-SPIKE.md)、[FR](../office-engine-m1/CC-OFFICE-M1-003/FR-OFFICE-ENGINE-M1-ATTACHMENT-SPIKE.md)。 |
| 10-21 至 10-22，CC-OFFICE-M1-004 Odoo 请求持久化 | 将文件处理接入 Odoo 请求、附件和用户权限上下文。 | 冻结契约包含并发幂等、事务时序、权限及成功交付等要求；FR 明确原测试/证据不满足多项要求或未执行。之后的 Spawn 修复和单个文件样本没有复评这些原始门槛。 | 存在部分 Odoo 请求/附件基础，但正式 FR 仍 `NOT SATISFIED`；负责人行政关闭 CC 不等同技术验收通过。来源：[CC-004 IHR](../office-engine-m1/CC-OFFICE-M1-004/IHR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-004/ATR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-004/HVR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)、[FR](../office-engine-m1/CC-OFFICE-M1-004/FR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)。 |
| 10-21 至 10-22，CC-OFFICE-M1-005 Provider 路由 Spike | 验证 Provider handoff、附件/工具边界和路由行为。 | 原 Spike 有附件伪装拒绝 FAIL，handoff 为 BLOCKED/INCONCLUSIVE。随后独立 Pre-Route Fix 修复伪装附件应在 Provider 前拒绝的问题，并通过合法普通附件回归；它没有证明授权 Office 文件成功 handoff。 | 原 FR 保持 `NOT SATISFIED`。后续 M2 重新建立真实 Provider Route B 路径，是能力补齐/路线变化，不应反写为 M1 Spike 当时通过。来源：[CC-005 IHR](../office-engine-m1/CC-OFFICE-M1-005/IHR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-005/ATR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-005/HVR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)、[FR](../office-engine-m1/CC-OFFICE-M1-005/FR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)、[Pre-Route Fix FR](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/FR-OFFICE-ENGINE-M1-PRE-ROUTE-FIX.md)。 |
| 10-22，Spawn remediation（无独立 CC） | 解决 worker 启动/导入和资源观测问题，推进 Odoo Core→Verify→附件路径。 | 完成 spawn 导入修复、RSS 监督、Odoo addon 测试和当前用户 ORM 文件生成证据；浏览器 UI 没有完整聊天成功 HVR。 | 增加了运行环境和服务端路径证据，但不更改 CC-004/006 的未满足范围。来源：[Spawn IHR](../office-engine-m1/REMEDIATION-SPAWN-20261022/IHR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)、[ATR](../office-engine-m1/REMEDIATION-SPAWN-20261022/ATR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)、[HVR](../office-engine-m1/REMEDIATION-SPAWN-20261022/HVR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)。 |
| 10-22，CC-OFFICE-M1-006 Chat Adapter MVP | 将安全处理和失败提示挂接到聊天入口。 | 早期主要证明附件拒绝、错误气泡和输入恢复；安全拦截路径比正常文件生成链路成熟。M1 归档确认成功生成/交付被移至 M2；后续一个复杂 XLSX 聊天样本通过，但没有覆盖全格式/生产资源或原 CC-004/005 条款。 | 负责人按 MVP 范围关闭 CC-006；不代表 M1 SRS 全范围通过。来源：[CC-006 IHR](../office-engine-m1/CC-OFFICE-M1-006/IHR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-006/ATR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-006/HVR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)、[FR](../office-engine-m1/CC-OFFICE-M1-006/FR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)。 |

### 2.1 原始失败、修复和复测的事件级重演

下表按记录日期和 ATR Run 顺序重建。这里的“事实”来自当次 IHR/ATR/HVR；“当时判断”是当时报告如何解释；“事后评价”是本复盘，不回填历史状态。

| 时间 / 事件 | 可核对的事实 | 当时判断与处置 | 事后评价 |
|---|---|---|---|
| 10-19 M1 TV | 只用合成文件、未连 Odoo；现代 XLSX 的若干结构检查可行，旧版转换、中文 Word、真实模板和生产资源多项 `PARTIAL/INCONCLUSIVE`。LibreOffice Alpha 对伪装文件返回成功，证明进程返回码不能作文件有效性结论。 | TV 报告明确称整体未关闭，不建议把合成样本外推到生产。 | 这是后续选择容器/结构检查、独立回读和资源界限的证据输入；不是已验证的通用 Office Core 路线。见[原始 TV](../../verification/TV_Office_Engine_M1_Report.md)。 |
| 10-20 CC-001 多轮单测 | ATR 记载：首次导入路径未找到测试（0 tests）；随后遇到 OOXML absolute relationship URI；第三轮 12/14，分别有空字符串断言和夹具包装问题；第四轮 13/14，缺少 `ZipFile` import；后续定向/全量复跑逐步达到 17 项通过。后续又修复损坏 ZIP 被误分类为通用异常，最后保持 17 项通过。 | 失败被逐项归类为测试夹具/实现异常识别问题，并按轮次修补；原始失败保留在 ATR。 | 形成了可工作的受限读写底座，但早期验收经历了多次低层调试。10-20 同期的只读浏览器观察确认当时页面仍是原生 LLM Chat，没有本 CC 的上传、解析、映射、候选渲染或下载旅程，因此 HVR 记 N/A，不是 UI PASS。没有证据证明首轮选定的依赖与平台边界曾由生产样本验证。来源：[CC-001 ATR](../office-engine-m1/CC-OFFICE-M1-001/ATR-OFFICE-ENGINE-M1-CORE-FOUNDATION.md)、[浏览器只读观察](../office-engine-m1/CC-OFFICE-M1-001/evidence/BROWSER-OBSERVATION-001.md)。 |
| 10-20 至 21 CC-002 验证器 | 首次运行 8 FAIL / 5 ERROR，错误集中于 `RLIMIT_AS` 在 macOS 的地址空间限制和进程内存读法；修订后 15 项自动化全部通过。随后发现“高级结构拒绝”清单误把标准 `mergeCell` 当不支持能力，删除该误判并加合并结构保留测试。 | 先把平台限制当作部署/运行机制问题处置，再把合并单元格误拒绝作为分类过宽修正。 | 验证器独立化有测试意义；同时，能力边界若过宽会直接拒绝正常输入，需把负向门禁与合法文件正向样本并列。来源：[CC-002 ATR](../office-engine-m1/CC-OFFICE-M1-002/ATR-OFFICE-ENGINE-M1-READBACK-VERIFICATION.md)。 |
| 10-21 CC-003 附件事务 Spike | 沙箱 shell 在访问 Odoo 前因 `psutil` 进程枚举权限失败；批准使用开发 shell 后，实际 ORM 探针显示提交附件、用户 B 不可见、事务回滚记录消失但 filestore 暂留；ORM unlink 幂等，物理文件由 Odoo 原生 GC 延迟回收。 | 负责人接受“数据库引用回滚/删除立即生效，filestore 物理回收延迟”作为原生生命周期语义；测试没有手动运行全局 GC 或直接删 filestore。 | 这是合理复用 Odoo 附件/事务机制的证据，不是即时物理删除保证。来源：[CC-003 ATR](../office-engine-m1/CC-OFFICE-M1-003/ATR-OFFICE-ENGINE-M1-ATTACHMENT-SPIKE.md)、[Spike 报告](../office-engine-m1/CC-OFFICE-M1-003/OFFICE-ENGINE-M1-ATTACHMENT-SPIKE-REPORT.md)。 |
| 10-21 CC-004 成功文件路径 | 安装和六项 TransactionCase 有 6 项通过；owner ACL、错误路径和 `.xls` fail-closed 有部分证据。但真实受支持文件的 spawn 子进程报 `ModuleNotFoundError: No module named 'odoo.addons.office_core'`，成功渲染/读回/输出附件失败；并发、资源阈值、GC 等多项未运行。 | 失败被准确记入 FR `NOT SATISFIED`；负责人同日允许行政关闭 CC，但不改 FR。 | 这是 M1 首次清楚的“组件可测、Odoo 产品成功路径不可用”分界。行政关闭与功能满足分开记录是重要事实。来源：[CC-004 ATR](../office-engine-m1/CC-OFFICE-M1-004/ATR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)、[FR](../office-engine-m1/CC-OFFICE-M1-004/FR-OFFICE-ENGINE-M1-ODOO-REQUEST-PERSISTENCE.md)。 |
| 10-21 CC-005 Provider 前路由 Spike | 对标准 Office MIME 的 mock 前置拒绝通过，普通文本附件通过；跨用户读取拒绝通过。但带 `.xlsx` 文件名的合成纯文本被 Odoo 识别为 `text/plain`，未被拒绝并进入本地 Provider mock payload；授权 handoff 没有服务可调用，为 BLOCKED/INCONCLUSIVE。全程无真实 HTTP Provider 请求。 | FR 明确 `NOT SATISFIED`；负责人 10-22 行政关闭 CC，但没有豁免或重写 FAIL。 | “安全拒绝路径可用”不能推出“正常 Office 路由可用”。随后 Pre-Route Fix 只修复身份冲突/伪装附件的 fail-closed 范围，不能补足 handoff。深入 Spike 报告明确真实 HTTP Provider 请求为 0；“文本 sentinel 进入 mock payload”是确定的 fail-closed 缺口，不是已证实的真实外发。来源：[CC-005 ATR](../office-engine-m1/CC-OFFICE-M1-005/ATR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)、[Provider Route Spike Report](../office-engine-m1/CC-OFFICE-M1-005/OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE-REPORT.md)、[FR](../office-engine-m1/CC-OFFICE-M1-005/FR-OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE.md)。 |
| 10-21 至 22 Pre-Route Fix | 增加附件身份分类 helper，最多读 2048 字节，通过当前用户 ACL 检查签名；标准 Office MIME/扩展名/签名有冲突时拒绝；合成伪装附件 UI 显示红色错误。前端文件选择器路径未成功把附件留在草稿，因此部分 HVR 用获批 ORM 注入模拟服务端拒绝和错误消息呈现。 | 该 CC 独立 SATISFIED，范围是 Provider 前伪装附件拒绝，不含正常 Office 成功 handoff。 | 技术上的小范围修复有效；其 UI 证据不是合法文件成功处理 E2E。方案先有 TDD 补充 v0.1 Draft，再由 v1.0.0 Frozen 收窄为固定 2048 字节头部识别（可选受限 OOXML 检查），但仍需独立 CC 实施授权。ATR-RUN-002 的日志将测试数分别写成 13 与 11，复盘保留这一计数口径差异。来源：[TDD 补充 v0.1 Draft](../../design/TDD_office_engine_m1_pre_route_fix_addendum_v0.1.md)、[v1.0.0 Frozen](../../design/TDD_office_engine_m1_pre_route_fix_addendum_v1.0.0.md)、[Pre-Route IHR](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/IHR-OFFICE-ENGINE-M1-PRE-ROUTE-FIX.md)、[ATR](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/ATR-OFFICE-ENGINE-M1-PRE-ROUTE-FIX.md)、[ATR-RUN-002](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/evidence/ATR-RUN-002.md)、[HVR](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/HVR-OFFICE-ENGINE-M1-PRE-ROUTE-FIX.md)。 |
| 10-22 Spawn remediation | 独立 TV 的当前产品路径仍受动态 Odoo addon namespace 导入和 macOS `RLIMIT_AS` 阻断；随后修复以可信 `mymodules` 根导入纯 Python 包，并用父进程 RSS 采样/终止取代地址空间硬限制。Core 19、Verify 15、Odoo addon 18 项通过；开发库当前用户 `uid=2, env.su=False` 的 Core→Verify→私有附件生成通过。 | 报告明确 RSS 是软监督、非内核硬上限；HVR 明确聊天正常 handoff 未做，CC-004/006 原状态不变。 | 这是有实证的技术修复，解决服务层调用失败，但没有把上层聊天功能自动带通。Spawn TDD 补充仍为 Draft，明确其不能外推到 Linux，也保留 RSS 是软限制而非 OS 硬限制；当时负责人直接授权 remediation 并未把 Draft 当成 CC 关闭。M1 Plan v0.5 也明确批准 Phase 6 独立适配先行，同时保留 CC-004/005 的失败门禁。它没有独立 CC，属负责人直接授权的后续 remediation；流程与状态影响需继续区别记录。来源：[Spawn TDD 补充 Draft](../../design/TDD_office_engine_m1_spawn_recovery_addendum_v0.1.md)、[M1 Plan v0.5](../IMPLEMENTATION_PLAN_office_engine_m1.md)、[Spawn IHR](../office-engine-m1/REMEDIATION-SPAWN-20261022/IHR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)、[ATR](../office-engine-m1/REMEDIATION-SPAWN-20261022/ATR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)、[HVR](../office-engine-m1/REMEDIATION-SPAWN-20261022/HVR-OFFICE-ENGINE-M1-SPAWN-REMEDIATION.md)。 |
| 10-22 CC-006 人工范围裁定 | 早期 HVR 证明伪装文件被拒、错误气泡和输入恢复；负责人随后否决“仅安全拒绝”可代表正常文件成功的 HVR 结论。新的合法 `real_valid.xlsx` 又被聊天 fail-closed hook 拒绝；服务层探针也出现产品 4GiB 预算失败及 spawn 导入失败。最终 CC-006 仍由负责人按 M1 Chat 安全拦截 MVP 范围批准关闭；复杂 XLSX 后续单样本有成功下载回读记录。 | 负责人批准 MVP 范围关闭，但 CC-004/005 FR 保持 `NOT SATISFIED`。复盘和最终交付报告也明确 M1 总体仍 PARTIAL。 | 这里存在清晰的范围取舍：优先交付聊天失败反馈，不等待完整成功路由；后来单样本成功是新增补充证据，不得回填成 10-22 当时的成功。来源：[CC-006 HVR](../office-engine-m1/CC-OFFICE-M1-006/HVR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)、[FR](../office-engine-m1/CC-OFFICE-M1-006/FR-OFFICE-ENGINE-M1-CHAT-ADAPTER.md)、[M1 最终报告](../office-engine-m1/M1-FINAL-DELIVERY-REPORT.md)。 |

### 2.2 负责人决定与 AI/实现证据分栏

| 类别 | 记录 |
|---|---|
| 历史事实 | 各 CC 的 ATR 原始轮次、失败消息、补测数字、HVR 页面操作及服务层文件证据；CC-004/005 FR 仍 `NOT SATISFIED`；原始 TV 总体仍 `PARTIAL`。 |
| 当时判断 | M1 TV 将旧格式保真、生产资源和 Worker 行为判为不确定；CC-004 将 spawn 模块身份视为成功路径阻断；CC-005 将 MIME 身份冲突视为安全缺陷；CC-006 将可安全拒绝和用户恢复作为 MVP 交付目标。 |
| 本次事后评价 | M1 在“文件 Core 单测/局部 TV”到“Odoo 服务/聊天成功交付”之间出现阶段落差。该落差有客观失败链支持；是否属于过度设计或路线错误，不能仅由测试数量/代码体量推出。 |
| 负责人补充事实 | 用户直接要求多个 M1 CC 先行政关闭；批准 CC-006 作为 MVP 关闭；授权 10-22 Spawn 修复；这些是项目决定，不是技术测试 PASS，也不反映 AI 是否主动提出路线变化。 |

### 2.3 M1 本地 Office Core 路线的形成顺序

| 顺序 | 有日期证据的事件 | 能证明什么 | 不能据此推出什么 |
|---|---|---|---|
| 10-19 | M1 TV 在未启动 Odoo、未连数据库的开发机上，对合成文件探测 Python 库、LibreOffice、文件结构、公式缓存、并发和伪装文件。TV 自己将总结果定为 PARTIAL；仅现代 XLSX 子项在限定样本/版本下 VERIFIED。 | 选择候选文件处理依赖前，曾做过独立技术探测；也留下旧格式、中文渲染、生产资源和 Odoo Worker 预算的明确未知项。 | TV 没有证明“本地 Core 是唯一/最简单路线”，也没有与 Hosted Code Interpreter 进行同场景 A/B；不能称本地路线已由 TV 全面证实。 |
| 10-19 至 10-20 | 版本链呈现同一条路线逐步收敛：TDD v0.1 Draft 已将文件解析/写入放在无状态 Python Core 中、输入为受限文件字节和显式 Mapping Plan；v0.2 Draft 明确首期同步执行、Queue Job 后置；10-20 冻结的 v0.3 保留“纯 Python、无状态同步 Core → 独立回读校验 → Odoo 封装”，并把聊天适配列为独立第二部分。 | 这能证明本地 Core 是进入冻结设计的明确职责和实施选择，而且聊天/Provider 不是其正常内容生成执行器。 | 现存资料未找到单独 ADR 对“本地 Core vs LLM/Hosted CI”作等场景比较，也未找到正式否决 Hosted CI 的记录。原始 TV 的局部文件样本不能补成路线 A/B 比较；首次提出者、是否讨论过替代方案均 UNKNOWN。 |
| 10-20 至 10-21 | CC-001/002 建立本地纯 Python Core 和独立 `office_verify`；CC-003 验证 Odoo 附件事务与权限；CC-004/005 才把服务接到 Odoo 请求/Provider 前路由。 | 工程顺序是先文件核心与回读，再附件与 Odoo/Provider 边界；工作拆分与冻结 TDD/Plan 相符。 | 不能把分层本身当成已验证真实业务链。CC-004/005 后来没有满足正常文件成功路由的冻结验收。 |
| 10-21 至 10-22 | spawn 导入修复、RSS 监督和一个复杂 XLSX 聊天样本补充了服务端/下载证据；M1 归档把成功文件交付移到 M2。 | 本地 Core 在限定样本确有后续实际调用证据；同时全量格式/生产环境能力没有因此补齐。 | 不能把后续单文件成功回写为 10-19 TV、CC-004/005 或整个 M1 原始验收通过。 |

**复盘判断：** M1 的本地 Core 路线可以确认是当时冻结需求中的设计基线，并由部分文件级 TV 支持其可实施性；现有工程记录不足以证明当时曾对“完全交给 LLM/Hosted CI”开展过正式对照，或曾完成该路线比较后有意选择本地。后来的 M2 Route B 是新阶段基于 M1 实际交付边界和 M2 用户目标重新做的路线评估，不应改写成 M1 的原始 TV 已经比较过两种路线。

### 2.4 真实文件样本的补充证据

2026-10-22 的复杂 XLSX 样本从聊天入口生成、独立回读并通过浏览器下载；DOCX 有服务端处理和聊天附件卡证据，但浏览器上传/下载未完整验证。`.xls/.doc` 保持关闭，Linux 生产并发、文件大小、RSS/超时预算未知。该证据补充特定路径，不改写原始 M1 TV 的总体 PARTIAL 或 CC-004/005 FR。来源：[XLSX E2E](../../verification/Complex_Excel_Chat_Render_E2E_20261022.md)、[DOCX E2E](../../verification/Complex_Word_Chat_Render_E2E_20261022.md)、[旧版格式验证](../../verification/Legacy_Office_Formats_Validation_20261022.md)、[原始 M1 TV](../../verification/TV_Office_Engine_M1_Report.md)。

## 3. 设计过程、分类与判断

| 类型 | M1 事实和复盘判断 |
|---|---|
| 必要基础建设 | 无状态文件 Core、独立读取验证、Odoo 附件事务与用户权限边界有明确技术依赖，并在 M2/M3 被复用。 |
| 计划内开发 | 资源限制、文件类型边界、Mapping Plan 校验、附件服务和聊天错误处理均来自 M1 TDD/SRS/CC；在自身范围内不应直接归类为过度设计。 |
| 设计/交付偏差 | CC-004/005 尚未取得原定成功链证据时，阶段内仍推进并关闭 Chat Adapter MVP；是明确的阶段范围收缩/行政结项，不是完整需求完成。实际是负责人批准按部分范围结项。 |
| 技术路线纠偏 | M1 阶段没有有效的通用 Provider 成功路线；M2 后续转向 Hosted CI，发生在 M2 的 Route TV/ADR，不应算成 M1 内已完成的纠偏。 |
| 过度防御风险 | M1 复盘议程将“Office 文件一律拒绝”是否过度拦截列为讨论问题；这只能证明风险被识别并提出评审，不能证明具体的每条拦截规则已被确认过度。 |
| 重复建设 | 不能仅凭 Core/Verifier 后续扩展判重复：M1 处理 Mapping 写入/M1 读回，M2 Candidate Validator 绑定版本、SHA 与 Expected Effect，目标不同。个别接口/状态是否重复的完整代码历史证据不足，标记 UNKNOWN。 |

## 4. AI 与人工介入复盘

- **有效判断：** 将文件处理与独立读回分离，附件验证先做 Spike，避免把 ORM 附件事务和文件结构验证混成同一组件；后续真实 XLSX 样本也显示 Core/Verify 可复用。
- **不足证据：** CC-004/005 的正式 FR 未满足，说明早期工程拆分和自动化未形成成功 Provider → UI → 文件下载的闭环证据。不能仅以安全拦截测试推导业务完成。
- **主动识别能力：** `M1-RETROSPECTIVE.md` 在阶段结项后列出防卫过当、技术债下推进 UI、合法文件正向黄金链路等复盘问题；它是议程，不是已完成的根因裁定。AI 是否在实施初期主动指出路线或交付边界风险，现有可追溯材料不足，记为 **UNKNOWN**。
- **人工决定：** 负责人批准 CC-004/005 行政关闭、CC-006 按 MVP 关闭并把成功生成交付移至 M2。这是明确的业务/项目范围决策。旧版格式不支持、生产容量未验证等仍保留，不由此自动豁免。

## 5. 阶段交付与未完成事项

- **已可复用：** `office_core` 的受限文件处理、`office_verify` 独立检查、Odoo 当前用户附件服务、失败状态与聊天反馈基础。
- **仍未形成 M1 全闭环：** CC-004/005 FR `NOT SATISFIED`；普通文件成功 UI 流程当时没有和 CC-004/005 正式门槛一致地完成；DOCX 浏览器上传/下载、旧版格式、生产资源/并发容量未验证；M1 的自然语言业务映射不在交付范围。
- **阶段历时：** 2026-10-20—22 是报告记载的日历区间。开发工时、等待人工批准时间、Agent 实际执行时间、返工时间均 **UNKNOWN**，本报告不估算。

## 6. 证据目录

- [M1 Final Delivery Report](../office-engine-m1/M1-FINAL-DELIVERY-REPORT.md)
- [M1 Archive Index（逐项 IHR/ATR/HVR/FR）](../office-engine-m1/M1-ARCHIVE-INDEX.md)
- [M1 Retrospective Agenda](../office-engine-m1/M1-RETROSPECTIVE.md)
- [M1 初始 CC-OFFICE-M1-001](../../context/intent/CC-OFFICE-M1-001.md)、[002](../../context/intent/CC-OFFICE-M1-002.md)、[003](../../context/intent/CC-OFFICE-M1-003.md)、[004](../../context/intent/CC-OFFICE-M1-004.md)、[005](../../context/intent/CC-OFFICE-M1-005.md)、[006](../../context/intent/CC-OFFICE-M1-006.md) 与 [Pre-Route Fix CC](../../context/intent/CC-OFFICE-M1-PRE-ROUTE-FIX.md)
- [M1 TV](../../verification/TV_Office_Engine_M1_Report.md)
- [M1 Implementation Plan v0.5](../IMPLEMENTATION_PLAN_office_engine_m1.md)
- [Provider 前路由 Spike 深入报告](../office-engine-m1/CC-OFFICE-M1-005/OFFICE-ENGINE-M1-PROVIDER-ROUTE-SPIKE-REPORT.md)
- [Pre-Route ATR](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/ATR-OFFICE-ENGINE-M1-PRE-ROUTE-FIX.md) 与 [ATR-RUN-002](../office-engine-m1/CC-OFFICE-M1-PRE-ROUTE-FIX/evidence/ATR-RUN-002.md)
- [原始 TDD](../../design/TDD_office_engine_m1.md)、[v0.1](../../design/TDD_office_engine_m1_v0.1.md)、[v0.2](../../design/TDD_office_engine_m1_v0.2.md)、[v0.4 冻结版](../../design/TDD_office_engine_m1_v0.4.md)
- [M1 Plan v0.2](../IMPLEMENTATION_PLAN_office_engine_m1_v0.2.md)、[v0.3](../IMPLEMENTATION_PLAN_office_engine_m1_v0.3.md)、[v0.4](../IMPLEMENTATION_PLAN_office_engine_m1_v0.4.md)、[v0.5](../IMPLEMENTATION_PLAN_office_engine_m1_v0.5.md)
- [SRS](../../requirement/SRS_office_document_automation.md)
- 全量物理文件与阅读覆盖见[清点说明](Office_Engine_Historical_Review_Coverage.md)、[Inventory CSV](Office_Engine_Physical_Document_Inventory.csv) 和 [Markdown 事件索引](Office_Engine_Document_Event_Index.csv)。
