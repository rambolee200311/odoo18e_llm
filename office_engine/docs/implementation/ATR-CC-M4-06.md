# CC-M4-06 验收测试报告（ATR）

**日期：** 2026-12-02  
**基线：** 冻结 CC-M4-06 v0.2；Odoo 开发库 `odoo18e_llm`；OpenAI GPT-5.6 Luna（`gpt-5.6-luna`）  
**结论：** 自动化回归 PASS；真实 Provider 核心能力部分通过，三次稳定性要求未满足。提交负责人评审，不声明 CC CLOSED。

## 1. 自动化与兼容回归

| 批次 | 实际结果 | 证据 |
|---|---|---|
| Python 编译检查 | 本轮 M3 与证据脚本通过 | 执行记录；验证代码文件包含于证据清单 |
| M3 Retriever、Silent Retrieval、Export 及相关集成用例 | 最终结果行：94 项，`0 failed, 0 error(s)`；同日志模块统计行报告 100 tests | `evidence/CC-M4-06/ATR-RUN-003_M3_targeted_v041_94tests.log` |
| M2 Edit、Retriever、Native Chat 定向回归 | 最终结果行：100 项，`0 failed, 0 error(s)`；同日志模块统计行报告 106 tests | `evidence/CC-M4-06/ATR-RUN-004_M2_targeted_v041_100tests.log` |
| 模块运行版本 | installed/latest 均为 `18.0.7.0.41` | `evidence/CC-M4-06/ATR-RUN-005_module_upgrade_v041.txt` |
| 环境清理 | 合成记录、临时管理员和审计 allowlist 均无本轮残留；8091/8092 无监听 | `evidence/CC-M4-06/ATR-RUN-006_cleanup_check_v041.txt` |

两份 Odoo 日志中仍可见若干被测试覆盖的业务错误分支及 Registry 日志 `Model column.filter.field.info has no table`；M2 日志另有 live-chat Store 诊断。最终结果行分别为 94 项和 100 项 `0 failed, 0 error(s)`，但对应模块统计行分别报告 100 与 106 tests；这 6 项计数差异没有在本 CC 中查明，因此不把任一统计行解释为已核对的精确执行数。本轮未将这些诊断当作 M4-06 通过证据，也未扩展调查至无关模型。

## 2. 真实 Provider / Hosted CI 场景

### 2.1 测试内容与隔离

三个独立 Thread 对同一个合成业务任务执行。任务要求：

- 销售订单按客户、产品编码、产品名称分组并汇总订购数量，输出粒度为客户/产品组合。
- 同一任务另列直接登记的办公联系地点，每地点一行，并把其分类标签拼接。
- 两个根具有不同关系深度、基数和输出粒度：销售订单 → 订单行 → 产品（One2many + Many2one）；办公地点 → 标签（Many2many）。

测试使用本地 ORM 生成的合成数据。受测 Agent 只收到业务任务、实际 Registry/只读结果，不收到隐藏 Oracle、技术字段映射或关系路径。测试安全隔离器只允许数据查询返回本轮 Fixture 中的记录；未知或无法证明范围安全的请求在工具执行前停止。

### 2.2 逐 Thread 结果

| Thread | 结果 | Retriever | Office | Hosted CI | 总耗时 | Oracle / 备注 |
|---|---:|---:|---:|---:|---:|---|
| 5269 | PASS | 11 | 2 | 1 | 93.32 秒 | Handoff Oracle PASS；工作簿 Oracle PASS；Candidate SHA `b673d1889453346c08e2babfbd837556d684775f4db96fa912cc4488f8a33620` |
| 5270 | FAIL | 12 | 0（未执行） | 0 | 53.28 秒 | Office 请求被测试隔离器在执行前拒绝；请求本身包含无效 Domain 项并漏掉办公联系地址分类条件，详见 §3 |
| 5271 | PASS | 12 | 1 | 1 | 90.60 秒 | Handoff Oracle PASS；工作簿 Oracle PASS；Candidate SHA `565a834691bc64d5bd431644b1dfd1617bf9b030a46f2d1272ae5a8022755dd6` |

Provider 审计共记录 41 个请求和 41 个响应（按 Thread 分别为 14/13/14）；工具名为 `odoo_record_retriever` 与 `office`。三个 Thread 的模型均为 `gpt-5.6-luna`。按 Provider 返回 usage 累加，主 Agent 三轮分别为 569,057、581,107、581,025 tokens，总计 **1,731,189 tokens**；这是观测数据，不是冻结性能门槛。两个成功 Hosted CI 请求分别为 7,117 与 7,829 tokens，总计 **14,946 tokens**；每个请求把一个 `dataset.json` file ID 挂载给 Code Interpreter，响应均为 `completed`，各记录到 5 个已完成的 Code Interpreter 输出项。

### 2.3 Handoff 与工作簿独立核验

两次成功运行均满足以下交付数据：

| 数据/结果 | Oracle 核验 |
|---|---:|
| 独立根 | 2 个：销售订单、办公地点 |
| 销售订单根 | 3 条订单 |
| 销售订单行 | 5 条，父订单关联完整 |
| 产品关系 | 3 个产品、5 条订单行到产品关系 |
| 办公地点根 | 3 条 |
| 标签关系 | 2 个标签、4 条地点到标签关系 |
| 数据集 SHA | Thread 5269：`b09ea6540edf7737796148eb83f17576976e46e33e19f7ffe5361d652089936e`；Thread 5271：`c2fc643c6c3a172698f91037b616df8670d745f742fe29d09df143d57d181f7d` |
| XLSX | 含“客户产品汇总”和“办公地点”两个工作表；4 条客户/产品聚合、3 条办公地点记录；重复行数为 0 |

`verify_handoff_dataset.py` 在 Provider 调用结束后，使用不进入模型上下文的隐藏 Oracle 按 ID、父子配对、字段值和标签关系核对两个数据集，2/2 通过。`verify_candidate_outputs.py` 独立核对最终 XLSX，2/2 通过。具体结果保存在 `evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/handoff_oracle.json` 与 `candidate_oracle_rerun.json`。

收尾阶段未调用 Provider，重新执行上述两套离线 Oracle；成功 Provider 运行 1、3 的 handoff 和工作簿均再次 2/2 PASS。语法检查、审计计数/脱敏和服务端口复核记录于 `evidence/CC-M4-06/ATR-RUN-007_final_evidence_verification.txt`。

## 3. 第三轮失败分析

Thread 5270 的执行轨迹可复核于 `evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/RUN-02_trace.json`：

1. Agent 发现并描述了销售订单、订单行、联系人、产品和标签模型，并依据实际结果取得 3 张合成订单及 5 条订单行。
2. 对“普通联系地址”先使用了 Selection 值 `other`，成功查询返回 0；随后又用仅含父公司条件的查询取得 3 条联系人记录，未把原始分类条件落实到最终 Office 查询。
3. 最终 `export_records` 请求在销售根的 Domain 中混入说明性文本，并且办公地点根只保留父记录条件，漏掉分类条件。
4. 测试隔离器无法在不执行不确定 Domain 的前提下证明请求范围安全，因此未调用 Office；未创建候选工作簿，未发生 Collector、handoff、Hosted CI 执行。

判定：这是实际 Provider 生成的 Agent 查询计划缺陷；执行层及数据生产链没有本次调用的结果可供归因。两个成功 Thread 证明相同通用指引可以走通该任务，但不能覆盖第三个失败或证明三次稳定通过。失败保留为 FAIL，不把测试隔离器拒绝误报成产品工具拒绝。

## 4. 按冻结测试编号判定

| ID | 状态 | 实际依据 / 边界 |
|---|---|---|
| TEST-001 字段元数据响应 | PASS（定义范围内） | 自动测试覆盖 direct、computed、related、关系与 Selection；动态依赖回调不执行，无法可靠取得的依赖信息省略。 |
| TEST-002 旧调用与权限兼容 | PASS | M3 94 项、M2 100 项定向回归通过；旧调用、权限与现有路径未新增回归。 |
| TEST-003 多层关系探索 | PARTIAL | 两个成功 Thread 实际完成 O2M→M2O 三层与 M2M 采集；未单独构造“首层值为空后继续探索”的真实 Provider 子用例。 |
| TEST-004 同名、来源与粒度 | PARTIAL | describe 来源元数据和两种输出粒度有证据；没有独立覆盖所有同名/近似标签字段组合。 |
| TEST-005 计算依赖与口径边界 | PARTIAL | 直接/计算/Related 元数据及动态依赖降级有自动化证据；Hosted CI 通过明确合成任务计算，但没有证明 Agent 对未知业务公式或缺失依赖声明的全套澄清行为。 |
| TEST-006 数据不足后的动态探索 | FAIL（本任务实测） | Thread 5270 Selection 零结果后没有保持条件并正确形成完整 Office 请求；最终请求未通过计划安全检查。 |
| TEST-007 Office 计划及 Collector 实际收集 | FAIL（重复稳定性未满足） | 两次完整 handoff 与 Oracle PASS；第三次计划无效，Collector 未执行。 |
| TEST-008 Hosted CI 跨层计算与工作簿生成 | PASS | 两次真实 Provider→Office→Collector→JSON→Hosted CI→XLSX；Oracle 2/2。满足至少一次的冻结要求。 |
| TEST-009 非对称多数据源、粒度与重复性 | FAIL（2/3） | 两个非对称根和三类关系在成功运行中完整；第三个独立 Thread 失败。不得用 2/3 平均成 PASS。 |
| TEST-010 M2/M3 兼容回归 | PASS | 定向自动化及真实 Provider 成功路径未改变 M2/M3 生命周期；相关回归结果如上。 |

## 5. 审计与限制

- 完整脱敏 Provider 请求/响应审计：`evidence/CC-M4-06/final_relation_rerun_20261202_v041_statusguard/provider_chat_sdk_audit.jsonl`。
- 每个 Thread 的真实 Retriever/Office 参数与返回：同目录 `RUN-01/02/03_trace.json`。
- Hosted CI 文件上传、挂载、请求、执行响应：同目录 `RUN-01/03_hosted_ci_sdk_audit.jsonl`。
- 未发现凭据字段存在非脱敏值，也未发现 API key 格式字符串；隐藏 Oracle 未作为 Provider 输入。
- 失败的 Office 请求由测试安全隔离器阻止；没有声称生产工具返回了 `INVALID_QUERY`，也没有推断其未执行时的后续结果。
- 本轮未执行 UI HVR、Accept/Finalize 或下载验收；Candidate/Current 生命周期保持原状，测试事务回滚。
- 关键原始运行证据、回归日志及报告的 SHA-256 和字节数见 `evidence/CC-M4-06/EVIDENCE-MANIFEST-20261202.md`。

**ATR 总结：** 自动化回归通过，TEST-008 达到最低验收要求；TEST-006/007/009 未通过或不完整。整体结果交负责人裁定，不申请将失败项改记 PASS。
