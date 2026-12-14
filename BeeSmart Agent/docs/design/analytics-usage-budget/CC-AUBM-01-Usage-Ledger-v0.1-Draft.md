# CC-AUBM-01 — Durable Usage Ledger v0.1

| 属性 | 内容 |
|---|---|
| 状态 | Closed 2026-12-14；设计基线仍为 Frozen v0.1；范围内结果按 ATR-RUN-006 接受 |
| 依据 | [SRS](SRS-AUBM-v0.1-Draft.md)、[TDD](TDD-AUBM-v0.1-Draft.md)、[Implementation Plan](Implementation-Plan-AUBM-v0.1-Draft.md) |
| 目标阶段 | Usage 数据结构及 Runtime 持久化组件 |

## 1. 目标

为现有 Runtime 采集的每个任务 Run 和每个 Responses 请求增加可查询的持久 Usage 事实，解决目前 task 聚合值跟随 HTTP 事务、Response 级记录仅在诊断日志中的差距。Usage 事实独立于任务成功与否，并在业务任务事务回滚或 Worker 异常时尽可能保留。

## 2. 范围

- 在 wd_agent 内新增 Usage Run 与 Response ORM 记录及必要索引。
- 复用现有 run_id、User/Company 归属和 Knowledge Manifest 标识/hash；Thread ID 与 Message ID 作为逻辑整数保存，不建立会阻断独立事务的外键。
- 在请求开始前写入 pending Response 事实，收到 Provider 最终结果后保存 Response ID、状态、nullable Usage、耗时及模型。
- 保留 Function Calls、Hosted CI Calls/Sessions、任务耗时和运行状态的独立语义；无证据字段为空或 pending。
- 独立 cursor/transaction best-effort 写台账；不得提交 Runtime 当前业务 cursor。
- 持久化失败不得阻断任务，沿用现有事务外日志做诊断。
- L1 自动化及 L2 Odoo ORM/Runtime 集成验证为主要验收。

## 3. 不在范围

价格、Spend 计算、Provider 导入、Analytics 工作台、Budget 和预算提醒；新增 Runtime 门禁、任务级上限、任务中止；完整人工业务 HVR；改动现有模型路由、Prompt、Function 语义、Skill、Mapping 或安全授权。

## 4. 前置决策

- PD-AUBM-09（2026-12-14 已解决）：只从新 Ledger 启用开始统计，不回填旧 `usage_json`；不能重建不存在的逐 Response 数据。
- 确认需保存的 Function/CI 详细粒度。没有业务用途时优先存聚合 count/duration，不新增 tool 明细模型。
- 确认 logical User Message ID 可无 FK 保存，以避免主事务尚未提交造成关联写入失败。

## 5. 交付与验收

1. Usage Run/Response 字段、nullable/known-zero 语义、状态转换和追溯能力。Thread/Message 删除或当前事务中不可见时，Usage 行仍能写入和保留；相关 Thread drill-down 在目标记录不存在时不可用即可。
2. Runtime 事件接线和不阻断式独立持久化。
3. L1：已知零与未知、部分 Usage、Incomplete、失败、重复更新、请求开始但无返回等边界。
4. L2：覆盖新 Thread 的首次任务、已有 Thread 后续任务；验证 Thread 与 Message 在独立 cursor 中的可见性边界。单独 cursor 正常关闭；主 task cursor rollback 后 Run/Response 仍存在；独立写入异常不传播到 Runtime，也不提交业务数据。
5. 集成验证在 pending Response 已独立提交后模拟 Worker/process 终止，确认请求记录仍在且状态为待核实；再验证后续 Thread 删除不会级联删除 Usage 行。确切 Token/费用仍按证据标记未知。
6. 运行状态与 Usage 完整度分别查询；无最终 Usage 显示 pending/unavailable，绝不自动归零。
7. 记录性能开销和日志/数据库映射；不设任务成功率、Token、费用或响应次数阈值。
8. 不做真实模型调用；CC-03 再做完整 HVR。

## 6. Negative Architecture Principles 对照 (NP-01–NP-33)

依据 [NP v1.3](../../archive/ERP-Agent-Negative-Architecture-Principles-v1.3.md) 逐条审查：

| ID | 评审 |
|---|---|
| NP-01 | 符合：不建设本地规划器。 |
| NP-02 | 符合：只持久化现有 Runtime 事件。 |
| NP-03 | 符合：不补偿模型推理能力。 |
| NP-04 | 符合：仅保存 Manifest 引用。 |
| NP-05 | 符合：不改 Prompt。 |
| NP-06 | 符合：无任务专属 Skill。 |
| NP-07 | 符合：不建设知识平台。 |
| NP-08 | 符合：不存完整业务数据或任务正文。 |
| NP-09 | 符合：无固定业务记录上限。 |
| NP-10 | 符合：复用 Odoo ORM。 |
| NP-11 | 符合：运营台账与业务写操作分离。 |
| NP-12 | 符合：不建数据处理引擎。 |
| NP-13 | 符合：只记录现有事件，不让模型计算大量数据。 |
| NP-14 | 符合：不加中间处理层。 |
| NP-15 | 符合：无业务结果验证器。 |
| NP-16 | 符合：Usage 完整度和业务成败分离。 |
| NP-17 | 符合：不限制智能执行。 |
| NP-18 | 符合：不触碰 ERP 正式业务记录。 |
| NP-19 | 符合：查询使用 Odoo 原生视图。 |
| NP-20 | 符合：不改变 Runtime 执行路径。 |
| NP-21 | 符合：单任务失败不扩展需求。 |
| NP-22 | 符合：测试规则不成为运行门禁。 |
| NP-23 | 符合：台账写入错误不阻断任务。 |
| NP-24 | 符合：复用 Usage、日志和 ORM，仅补持久性差距。 |
| NP-25 | 符合：该组件由自动化/L2 验证，不先做完整人工 HVR。 |
| NP-26 | 符合：只做 AUBM 台账所需最小能力。 |
| NP-27 | 符合：治理评审不成为 Runtime 控制。 |
| NP-28 | 符合：不改 Function 契约。 |
| NP-29 | 符合：无模型工具试错环节。 |
| NP-30 | 符合：不改变工具错误反馈。 |
| NP-31 | 符合：不引入 Workspace 中转。 |
| NP-32 | 符合：据源码现状界定持久化缺口。 |
| NP-33 | 符合：复用 Odoo 数据层；新增模型仅补本地 ORM 查询/回滚缺口。 |

## 7. 完成与关闭记录

- 2026-12-14：用户接受 ATR-RUN-006 的 11/11 定向自动化及集成测试，并批准关闭 CC-AUBM-01。
- PD-AUBM-09 已决定：不回填历史 Usage；统计从新 Usage Ledger 启用开始。
- 不追加测试、不安排独立 HVR；完整业务 HVR 纳入 CC-AUBM-03。
- 保留 R001 失败、R003 未确认运行、测试范围限制和未验证事项，见实现目录 Final Acceptance Report 与 ATR。

## 8. 版本记录

| 版本 | 日期 | 修订 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-14 | 吸收评审：Thread/Message 改用逻辑 ID，并覆盖回滚、Worker 终止与 Thread 删除。 | Frozen |
| v0.1.1 | 2026-12-14 | 记录 CC-AUBM-01 关闭、ATR-RUN-006 接受及 PD-AUBM-09 不回填决策；范围和历史验收数据不变。 | Closed |
