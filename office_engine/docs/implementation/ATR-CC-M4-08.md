# ATR — CC-M4-08 验收结果

**验收基线：** CC-M4-08 v0.2（冻结）  
**结果：** 组件范围已验证；原始 HVR-07 FAIL；CC 待负责人验收，不自行关闭。

## 1. 自动化测试记录

| 运行 | 用例数 | 结果 | 日志 |
|---|---:|---|---|
| M2/M3 Schema、edit 路由、上传 Candidate、M2 upload edit 与 fileless create | 6 | PASS | `evidence/CC-M4-08/targeted_tests_6_pass.log` |
| M3 Candidate / Reject、资源、分页、handoff、非法关系、Provider 失败及 M2 上传/Finalize | 9 | PASS | `evidence/CC-M4-08/targeted_regression_9_pass.log` |
| 上传来源缺失与上传 initial Candidate | 2 | PASS | `evidence/CC-M4-08/upload_boundary_2_pass.log` |
| 无效 XLSX、M3 current 来源、多根 Collector | 3 | PASS | `evidence/CC-M4-08/targeted_compatibility_3_pass.log` |

成功运行合计 20 次用例执行（存在重叠），18 个不同测试方法通过。新增测试第一次运行有 1 个测试代码 `NameError`，原因是断言插入到错误的方法作用域；修正后两项回归全过。产品代码没有因该测试错误变更。运行日志中的既有 `column.filter.field.info has no table` 和模型字段 warning 单独保留，不计为本轮目标用例失败。

## 2. 冻结验收项

| ID | 结果 | 实际证据 / 适用边界 |
|---|---|---|
| M408-001 Tool Schema 与显式路由 | PASS | Schema 具有 `new/current/upload`；显式 `edit` 即使带可空 export 参数仍走 M2。 |
| M408-002 上传来源解析 | PASS | 有效 Thread 上传模板解析到正确字节/SHA；缺少上传用例在 Collector、Session、Candidate 前停止。 |
| M408-003 Collector / Handoff | PASS | 自动化验证 Collector 输出 `dataset.json` 与 XLSX 为独立输入；真实调用回执及 CI 文件 ID/SHA 相互对应。 |
| M408-004 真实 Provider + Hosted CI | PASS（组件链范围） | GPT-6 Luna 实际读取输入模板与数据文件，执行 Hosted CI 并生成 initial Candidate。独立 Oracle 核对数据正确；但原有投影回执产生 `MISMATCH`，Candidate 为 `partially_verified`，不等同于业务 HVR PASS。 |
| M408-005 Candidate / SHA | PASS | Candidate v1887 为 initial、输入 SHA 指向上传附件，输出 SHA 与文件附件相同；Current 未推进。 |
| M408-006 安全失败行为 | PASS（定向） | 缺失源、Collector/handoff/provider 失败及无效 XLSX 路径由目标测试覆盖；失败不自动创建有效 Candidate 或改变 Current。未重复全量故障矩阵。 |
| M408-007 M2/M3 兼容 | PASS（定向） | M2 初始上传编辑、fileless create、Confirm/Finalize；M3 new/current、多根收集、`edit` 路由均有通过证据。 |

## 3. 真实组件集成数字

| 项目 | 实测 |
|---|---|
| Thread / 数据库 | 5743 / `odoo18e_llm` |
| Provider 展示名 / 实际模型 | `OpenAI GPT-5.6 Luna` / `gpt-6-luna` |
| Agent reasoning | `none` |
| Chat 请求 / 响应 | 6 / 6 |
| Agent Tool Calls | 5（Retriever 4、Office 1） |
| Hosted CI Responses / CI 执行片段 | 1 / 10 |
| Agent Token | input 27,639（cached 21,322），output 653，total 28,292 |
| Hosted CI Token | input 5,223，output 2,534，total 7,757 |
| 端到端 | 63.001 秒 |
| Provider API 费用 | UNKNOWN；账单遥测未提供 |
| 上传模板 SHA | `67fd91b26baea19d463fac553a25b1907c117139e35d28db43e497f4045e9b82` |
| Collector JSON | 852 bytes；SHA `6a180178fe6d19052ea20f215515fa3c13175c052a2a7ff09c6f4afd53ffa5d0` |
| Hosted CI File ID | `file-RkzP44xU3sCZnGD9PAHzPX` |
| Candidate | v1887，initial，`PARTIALLY_VERIFIED` |
| Candidate XLSX SHA | `6650764a4c71b895779aa14028b50bf74cd8f239082c743c645c588b489781e2`，与附件匹配 |
| 独立 Oracle | 3/3 合成联系人姓名和邮箱完全匹配 |

## 4. HVR-07 原任务复验状态

| 结果环节 | 状态 |
|---|---|
| GPT-6 Luna、原始任务、原始模板和指定订单 | 实际执行 |
| Agent 发现并读取根订单及产品明细 | 部分完成 |
| Collector 全量关系收集 | FAIL：拒绝读取 `world.depot.outbound.order.pack.product` |
| Hosted CI / Candidate / XLSX | NOT REACHED |
| 独立 Excel Oracle、A4 输出版式 | NOT REACHED |
| Accept / Finalize / 下载 | NOT REACHED |
| 整体 HVR-07 | FAIL |

只读 ORM 核实 uid 2 对被拒绝模型 `read_acl=False`；无组允许读取。没有 sudo、ACL 修改或再次 Provider 重试。IAB tabs 为空，浏览器 UI 未执行；这不是核心失败原因，因为本轮在 Collector 处已失败。

完整执行证据及权限核验见 `evidence/CC-M4-08/HVR07_RERUN_GPT6_LUNA/`；简要报告见 `evidence/CC-M4-08/HVR07_CMR_Rerun_Report.md`。

## 5. 证据与结论

- 真实 Chat Provider 请求/响应：`evidence/CC-M4-08/provider_audit.jsonl`
- Hosted CI Files / Responses / 执行代码：`evidence/CC-M4-08/hosted_ci_audit.jsonl`
- 实际 Provider Tool Schema：`evidence/CC-M4-08/provider_tool_schema.json`
- 运行摘要、工具轨迹和候选：`evidence/CC-M4-08/provider_component_report.json`
- 输出工作簿：`evidence/CC-M4-08/candidate_v1887.xlsx`

结论：CC-M4-08 的上传模板与 Collector/Hosted CI/Candidate 组件集成要求已取得实证；HVR-07 真实业务任务仍未通过，不能据此关闭最终用户验收或宣称 CMR 流程成功。是否处理验收用户 ACL、如何记录现有投影 mismatch，交负责人决定。本报告不修改 HVR 标准，不提交 Git。

## 补充记录 — 2026-12-03 ACL 批准后 HVR-07

负责人批准后，为 `stock.group_stock_manager` 增加 `world.depot.outbound.order.pack.product` 只读 ACL，升级后 uid 2 的 read=True、write/create/unlink=False；未使用 `sudo()`。CC-M4-08 继续保持 CLOSED，此项是继续 CC-M4-05 HVR-07 的经批准权限修正。

真实 Provider 后续执行生成 Candidate v1904。独立 Oracle 核对了订单方/交货方地址、3 条产品行数量、1 个包装、219.5 kg 和 0.96 m³；附件与版本 SHA 一致。CMR 主表保留模板 112 个合并区域，A4 纵向单页打印检查通过。Candidate 仍为 `partially_verified`：UN 3480 出现在补充页而非 CMR 第 9 栏；references 出现在第 13 栏，需业务审阅。用户确认、Accept/Finalize 及 UI 下载没有完成，因此 HVR-07 **PARTIAL，未通过**。完整证据、模型/Token、版式和限制见 [`evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md`](evidence/CC-M4-08/HVR07_CMR_Rerun_Report_20261203_Addendum.md)。



## 负责人关闭记录 — 2026-12-03

负责人接受 CC-M4-08 组件验收结果并批准关闭。本记录不改写上文在关闭评审前生成的执行状态。关闭范围为 CC-M4-08 v0.2 组件契约、自动化回归和真实 Provider / Hosted CI 组件集成。CC-M4-05 下 HVR-07 仍为 FAIL，当前待负责人确认 pack.product 只读 ACL 的授权范围；详见 `evidence/CC-M4-08/HVR07_ACL_Review_20261203.md`。
