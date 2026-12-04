# Office Engine M4 TV 阶段关闭记录

| 项目 | 内容 |
|---|---|
| 记录日期 | 2026-11-18 |
| 状态 | **CLOSED FOR THIS TV CYCLE — 用户批准关闭证据收集阶段** |
| 决定范围 | 关闭本轮 M4 前置及针对性 TV 执行阶段，允许开始起草 M4 TDD v0.1 |
| 不代表 | 不代表所有 TV 通过、缺陷已修复、失败已豁免、M4 达到 STD-01～03，或已授权编码 |

## 1. 关闭依据

用户于 2026-11-18 批准关闭 M4 TV，并授权起草 M4 TDD v0.1。本记录合并引用既有执行记录及 A01/A02/D02/E06 补充复测；不覆盖历史结果，不更改任何测试标准。

- [针对性 TV 计划 v0.2](M4_Targeted_TV_Plan_v0.2.md)
- [针对性 TV 执行报告 v0.1](M4_Targeted_TV_Execution_Report_v0.1.md)
- [2026-11-18 解除阻塞复测记录](M4_TV_Retest_20261118.md)
- [原始 TV-01～20 执行报告](../M4_TV_Execution_Report.md)及[缺陷登记](../M4_TV_Defect_Register.md)
- [M4 RCA 汇总](../m4_rca/M4_RCA_Summary.md)及 RCA-001～008 个别记录

## 2. 针对性 TV 最终状态

| TV | 最终状态 | 证据结论 |
|---|---|---|
| A01 Provider 请求及 Tool Schema 观测 | **PASS（SDK 提交边界）** | 27 个 SDK 请求/响应均记录 Retriever 与 Office Schema，并可关联 Provider Tool Call 和 Odoo Tool Execute。没有独立 Provider 服务端日志；不声称取得供应商内部收件确认。 |
| A02 工具调用稳定性 | **FAIL** | 三个独立等价请求中 Thread 862 将“批次”解释为导入/批次对象，查询 0 条且没有 Office 调用；其他两次进入 Office，但遇到导出验证失败或受控身份差异。按单次结果报告，不以整体比例掩盖失败。 |
| B01 多语言与表达差异 | **FAIL（矩阵不完整且有失败证据）** | 产品中文/复数表达和长英文表达曾返回空结果；用户补充业务同义词后可继续。仅验证两类对象，实际失败已足以保留 FAIL，不推断通用解决方案。 |
| B02 空发现后的重试、describe 与关系理解 | **PASS（3 个 Thread）** | 空发现后重试、describe、search，并在三个 Thread 中继续到正确业务对象；适用范围限于实际样例。 |
| B03 歧义处理 | **FAIL（2/3）** | 一个项目含义澄清后完成；另一个在用户解释后仍选错模型/范围并得 0 条。RCA-004 历史状态不由本记录改写。 |
| C01 查询参数契约与旧调用兼容 | **PASS（基线确认）** | 源码确认 `search(query=...)` 可被 Schema 接受但不被 search 使用；旧调用兼容沿用 M3 ATR。该静默忽略仍是设计缺陷，不被 PASS 文字掩盖。 |
| C02 自然语言条件、Domain 与分页完整性 | **FAIL** | 有漏项目条件、错误模型/关系计划、对 Oracle 145 条记录报零结果等证据。既有 M3 分页/Collector 能力不作为本轮根因。 |
| D01 空白创建与数据导出路由 | **PASS（各 3/3）** | 普通空白工作簿走 M2 `create`；Odoo 数据导出走 M3 `export_records`。保留空白创建合法性。 |
| D02 无数据及部分失败关闭 | **FAIL（分支不一致）** | Collector 中断分支 fail-closed 且 UI 说明准确；handoff 中断不建 Candidate、Current 不变，但 Provider 最终错误说明未出现在 Odoo Thread/UI。原因 UNKNOWN。 |
| E01-AUTO 自然语言业务 E2E | **PASS（3 个 Thread、2 类对象）** | 三例达成各自完整业务任务，并按测试流程在 Odoo UI 完成 Candidate 生命周期。测试用户为开发库 Administrator；不能推断低权限业务用户覆盖。 |
| E01-HVR 最终真实用户验收 | **PASS（本次代表性场景）** | 用户确认结果及下载体验符合预期；执行方在 Odoo UI 代提交 Accept/Finalize，账号为 Administrator。用户决策来源及操作代提交事实已在原报告披露。 |
| E02 Hosted CI 公式与聚合 | **FAIL（3 次均无可审核 Candidate）** | 两次公式缺失记录身份，另一次将公式写入只接受源值的 projection；输出验证拒绝，未交付/定稿。具体改造方案尚未选定。 |
| E03 有效 Current 上连续修改 | **PASS（3/3 序列）** | 同 Thread 修改沿用有效 Current，待审期间 Current 不变，旧内容保留；版本 SHA 与附件核对见执行报告。 |
| E04 重新查询、建立新版本及保留旧版本 | **PASS（3/3）** | 三次 Odoo UI Accept/Finalize 后新 Current 生效，旧版本可追溯；各文件身份与查询时点数据经 ORM Oracle 核对。 |
| E05 动态任务规划与调整 | **PASS（3 个 Thread）** | 依据可观察的发现、查询、澄清和计划调整判断，不采集隐藏思维链；样本不证明所有任务稳定。 |
| E06 差异自检与完成声明 | **PASS（单一隔离身份差异分支）** | 验证器检测差异；Agent 收到并理解回执，停止成功声明且未 Accept/Finalize。仅证明该受控分支，不证明 Agent 能替代验证器或识别所有语义差异。 |
| E07 失败诊断与安全恢复 | **FAIL（能力分支未全覆盖）** | 非法只读 Domain/关联查询实例未有效纠正；其他失败能安全停止。ACL 拒绝与写操作状态未知分支未执行。 |

最终统计：**PASS 10，FAIL 7，BLOCKED 0**。其中 D02 为总体 FAIL，且保留 Collector PASS / handoff UI 错误说明 FAIL 的分支差异。`BLOCKED 0` 仅表示曾阻塞的 A01/A02/D02/E06 已取得本轮可判定结果，不代表原计划覆盖矩阵完整；B01、B03、C02、E07 的未覆盖子样本仍须在下一阶段验收计划中标注。

## 3. 原始与 RCA 历史保留

- 原始 TV-01～20 的 **20/20 FAIL** 保持不变；针对性 TV 后续局部 PASS 不覆盖它们。
- RCA-004、RCA-006 保留未验证/前置不满足状态；RCA-007、RCA-008 的原始调查仍为未触达。针对性 TV 的 B03、E03、E02、E04 新证据只作为补充，不自动改写 RCA 关闭记录。
- 本次失败没有登记为永久豁免，也没有宣称根因全部确定。TDD 必须区分已确认行为、合理假设和待验证设计选择。
- 主要复测证据位于 [`evidence/retest_20261118/`](evidence/retest_20261118/)：SDK Provider request/response、索引后的 Tool Call 关联、工具轨迹、故障注入记录及 manifest。

## 4. 设计阶段交接

M4 TV 的证据收集工作按用户决定关闭，带着上述 FAIL、有限范围 PASS 和未验证边界进入 M4 TDD Draft。起草 TDD 不授权改代码、改 Prompt、实施候选 Spike、创建 CC 或提交 Git。

另有一项设计前置范围差异需在 TDD 评审中明确：被冻结的 SRS v1.1.0 将 M4 定义为企业字段白名单治理与审计（FR-M4-001/002），而 Office Agent Standard 与本轮 M4 TV 评估的是自主 Agent 能力。M4 TDD Draft 记录该差异，不自行修改 SRS 或把两者视为已完成范围裁决；在冻结 TDD / 实施前必须由业务负责人确定追溯与范围关系。

---

本记录为证据阶段的收口，不更改被冻结的 M2/M3 TDD、M3 Implementation Plan、M3 CC 或 SRS。
