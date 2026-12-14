# CC-CPST-01 验收计划补充件 — HVR-CPST-01 v0.1 Draft

| 属性 | 内容 |
|---|---|
| 补充件 | CC-CPST-01 HVR Acceptance Plan Addendum |
| 版本 | v0.1 Draft |
| 状态 | Draft — 未批准执行 |
| 基线 | [Implementation Plan v0.2 Frozen](Implementation-Plan-Create-Private-Skill-from-Thread-v0.2.md)、[CC-CPST-01 v0.2 Frozen](../../design/create-private-skill-from-thread/CC-CPST-01-Create-Private-Skill-from-Thread-v0.2.md) |
| HVR | [HVR-CPST-01 v0.1 Draft](../../design/create-private-skill-from-thread/HVR-CPST-01-Private-Skill-Knowledge-Production-and-Reuse-v0.1-Draft.md) |
| 日期 | 2026-12-13 |

## 1. 用途与基线关系

本补充件将 HVR-CPST-01 纳入 CC-CPST-01 冻结实施计划的多轮 CMR 与新 Thread 实际复用验收步骤，细化原计划第 6 节第 5 步和 CC 第 7.3 节。它只补充人工验证安排，不改变 Frozen SRS/TDD/CC/Implementation Plan 的产品需求、架构、范围和退出条件；原 Frozen 文件保持原样。

本补充件和 HVR 均为 Draft。未经用户批准及 HVR 列出的运行前置条件，不启动真实 CMR/LLM 任务、不传输业务数据。

## 2. 纳入验收计划的顺序

| 次序 | 验收阶段 | 范围与证据 | 阶段条件 |
|---|---|---|---|
| A | CC 产品实施 | 按冻结 CC 完成顶部按钮、专用调用、草稿字段映射、现有表单编辑/发布和新 Thread Resolver 路径。 | 代码实现完成；不得为 HVR 添加专用业务代码。 |
| B | L1 定向自动化 | 现有自动化及本功能权限、字段、事务、Manifest/Resolver 测试；所有约定 L1 结果通过并归档。 | L1 通过。 |
| C | L2 UI/Catalog 集成 | Odoo 用户界面按钮到 SSE/Responses 的集成、现有表单字段修改/保存/发布及新 Thread 实际加载证据。 | L2 通过。 |
| D | HVR 授权与准备 | 用户批准 HVR；确认非生产实例、普通测试用户及必要读取/Private Skill 权限、GPT-6 Luna、原始模板、订单 A 和符合差异要求的订单 B、数据传输范围。 | 所有 HVR 前置项均有记录，用户明确批准执行。 |
| E | HVR Thread A | Thread A 的五轮独立业务任务；逐轮保存实际结果、调用链路和报告。 | 任何失败先报告，暂停后续轮次，等待用户指示。 |
| F | HVR Skill 生命周期 | 在 Thread A 点击 Create Skill；独立评估生成草稿；编辑、保存、关闭重开并发布。 | 不向模型提供 HVR 或检查项；任何失败先报告。 |
| G | HVR Thread B | 全新 Thread，仅手动选择新发布的 My CMR HVR，使用订单 B 与原始模板完成一个任务；核对 Manifest 和输出。 | 不复述 Thread A 规则；任何失败先报告，不擅自重跑。 |
| H | 结项报告 | 汇总 Security、Technical Delivery、Knowledge Acceptance、Business Acceptance；附每项逻辑任务的执行报告/调用链路、成本比较和证据。 | 交用户验收；用户决定是否关闭 CC。 |

## 3. HVR 运行数量与报告映射

HVR 至少产生七个独立逻辑任务记录：Thread A Round 1–5、一次 Create Skill、Thread B 一次任务。每次用户澄清或纠正如触发独立模型 Run，均追加单独报告。每项均记录 Responses、Function Calling、Token/cached Token、Hosted CI、耗时、可核实成本、Manifest/文件和实际状态。成本缺少可核实来源时如实注明，不估造；不设预定性能指标。

## 4. 范围和禁止事项

- 仅使用 HVR 指定的普通用户、非生产数据及 GPT-6 Luna；不使用 Administrator 身份，不切模型。
- Thread A 不选择已有 My CMR Skill、不预写 Skill；HVR 不提供给模型。
- Thread B 只手动选择本次新发布的 Skill，不复述 Thread A 规则，不选择额外 Private Skill。
- 不更改产品代码、Mapping、Public Skill、Agent Security 或模型策略；不新增验证器、门禁或专用业务实现。
- 失败后先报告及分析，再等待用户决定；不自动重试或另换订单/模板/模型。
- 真实模型与业务数据传输必须使用者明确批准。Draft 文档和前序 CC 的实施批准不自动构成此次 HVR 执行授权。

## 5. 当前状态

本补充件仅建立计划追踪。CC-CPST-01 现有实施报告显示 L1/L2 端到端条件仍未全部验收，HVR 前置条件未满足；Thread A/B 及真实 Skill 生成均未执行。本文件和 HVR 保持 Draft。

**评审/执行批准：** ____________________________________
