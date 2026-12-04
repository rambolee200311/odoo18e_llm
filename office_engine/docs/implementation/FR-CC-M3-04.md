# CC-M3-04 最终报告（FR）

## 1. 当前状态

**SUBMITTED FOR OWNER REVIEW — 尚未标记 CLOSED。**

基线为 `CC-M3-04_JSON文件交付缺陷修复_v0.1_DRAFT.md`。本报告汇总文件 handoff、自动化、真实 Provider 组件集成及 HVR 结果。关闭决定属于负责人，不由实施方代行。

## 2. 结论摘要

最初 A/B TV 已显示，完整业务 JSON 放入 `input_text` 不能保证 Hosted Code Interpreter 能在文件系统读取数据；同样 JSON 作为 `dataset.json` 通过 `container.file_ids` 挂载后，Provider 能读取并生成 228 行、与 Oracle 完全匹配的 XLSX。本 CC 已将这条路径接入现有 M3 Collector 和 M2 Route B。

最终自动化结果：Responses Adapter 38/38、M3 84/84、M2 定向 28/28。真实 GPT-5.6 Luna 合成组件集成验证通过。真实 UI HVR-04、同 Thread HVR-05 都完成 Candidate、用户 Accept、Finalize 与实际浏览器下载；文件 SHA 与 Odoo Final Attachment 相同，独立 Oracle 逐记录比对通过。

## 3. 验收矩阵

| CC 验收项 | 结果 | 边界 |
|---|---|---|
| M3-04-AUTO-01 Adapter / 兼容性 | PASS | 38 项离线 Mock 测试；旧 M2 Adapter 调用未带 supplemental files 时保持无 `container.file_ids` 的原形状 |
| M3-04-AUTO-02 文件安全和资源 | PASS | 文件名、bytes、MIME、预算、请求失败和清理路径均有断言 |
| M3-04-AUTO-03 Candidate receipt / 生命周期 | PASS | M3 全模块 84 项；M2 定向 28 项；中间失败未推进 Current；最终按既有用户确认流程完成 |
| M3-04-CI-01 真实 Provider 组件集成 | PASS | GPT-5.6 Luna 实际处理合成 `dataset.json`，`container.file_ids` 输入、XLSX 回读、Oracle 与远端清理均有结果 |
| M3-04-HVR-04 首轮真实 UI | PASS | 228 个订单身份、数量和五列值与 Oracle 一致；真实下载 SHA 已核验 |
| M3-04-HVR-05 同 Thread 第二轮 | PASS | 同 228 订单、原五列未变、382 产品明细值正确；真实用户确认、Finalize 和下载 SHA 已核验 |
| M3-04-REG-01 受影响回归 | PASS（定向） | M3 全模块及 M2 相关 28 项通过；不声称 M2 全量测试通过 |

详细结果和实际证据见 `ATR-CC-M3-04.md`、`IHR-CC-M3-04.md` 及 `evidence/CC-M3-04/`。

## 4. 实施偏离及关闭评审事项

为了让同一订单行包含 Hosted CI 根据关联明细生成的用户请求描述列，既有 `office.tables.columns[].source_field` 增加了 `null` 可选语义，并限制在 `semantic_transform`；不增加查询字段、Tool、操作或模型。此增量向后兼容既有直接字段映射，但仍属于现有公开 Tool Schema 的扩展，与 CC-M3-04 v0.1 Draft §4 的“不修改公开 Tool Schema”不一致。该事实已在 IHR、TDD v0.6 Draft 和本报告如实登记，未被宣称为“没有偏离”。

请负责人在关闭评审中决定是否接纳该最小偏离。若不接纳，HVR-05 结果仍是真实通过的验收证据，但相关 Schema 改动需另作处置；实施方未自行关闭本 CC。

## 5. 已知限制与未归因诊断

- `semantic_transform` 的产品回执仍为 `INSUFFICIENT_EVIDENCE / PARTIALLY_VERIFIED`；本次 Oracle 仅证明这一次任务输出正确，不构成通用运行时语义验证器。
- 用户先前明确了项目页面和 `date` / `Order Date` 日期口径；本次不声称 Agent 自主解决全部业务歧义。
- 测试日志出现 `column.filter.field.info` 无表的 ERROR 级 Odoo Registry 诊断及既有弃用警告；测试最终 Registry 加载成功，相关 suites 0 fail / 0 error。未对该独立诊断做根因调查，标为 `UNKNOWN / 未归因`。
- 原始失败候选、A 路线 0 行结果、Provider 故障前置记录均保留，最终通过不覆盖历史失败。
- 真实业务 XLSX 与完整 ORM 数据未复制到项目证据目录；仅保存文件哈希、数值/差异汇总、工具/Provider IDs。截图保存在本机受限临时目录。

## 6. 关闭建议

在负责人确认 §4 的 Schema 偏离后，可按冻结范围关闭 CC-M3-04。当前状态保持 `SUBMITTED FOR OWNER REVIEW`，不自动关闭、不执行 Git 提交。
