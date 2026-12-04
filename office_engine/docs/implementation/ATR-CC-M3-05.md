# CC-M3-05 验收测试报告（ATR）

**日期：** 2026-11-27  
**状态：** 实施方提交关闭评审；未自行宣布 CC CLOSED。  
**数据库：** `odoo18e_llm`。  
**Provider：** OpenAI `gpt-5.6-luna`；报告不包含 API 凭据或授权头。

## 1. 验收总览

| 项目 | 结果 | 证据 |
|---|---|---|
| CC-TEST-001～009：Collector、关系边、权限、handoff 与失败关闭 | PASS（自动化覆盖；范围见 §2） | [最终 M3 Odoo 测试日志](evidence/CC-M3-05/ATR-M3-05-TestM3Export-Final-20261127.log) |
| CC-TEST-010：真实 Provider / Hosted CI 组件集成 | PASS（合成数据；不等同 Agent UI HVR） | [运行脚本](evidence/CC-M3-05/run_real_provider_nested_dataset_v0.1.py)、[Provider manifest](evidence/CC-M3-05/provider_component_manifest.json)、[请求](evidence/CC-M3-05/provider_request.json)、[响应](evidence/CC-M3-05/provider_response.json)、[CI 调用代码与状态](evidence/CC-M3-05/hosted_ci_execution.json) |
| CC-TEST-011：受影响回归 | PASS（定向范围） | [M2 定向日志](evidence/CC-M3-05/ATR-M3-05-M2-Targeted-20261127.log)、[Adapter 日志](evidence/CC-M3-05/ATR-M3-05-Responses-Adapter-20261127.log)、M3 日志见上 |
| 合成数据事务回滚检查 | PASS：无合成联系人、Thread 或版本记录残留 | [rollback_check.json](evidence/CC-M3-05/rollback_check.json) |
| 真实 UI HVR | NOT RUN（不属于本 CC） | CC-M3-05 v0.2 §9；由 CC-M4-05 负责 |

## 2. 自动化验收：CC-TEST-001～009

最终补测运行的 M3 `TestM3Export` 事务测试汇总为 `0 failed, 0 error(s) of 43 tests`；同一日志 stats 行显示 `office_engine_m3: 45 tests`。较早、补测前日志汇总为 41、stats 为 43。每轮日志内部的计数差异未归因，原始数字均保留。

| CC 测试 | 结果 | 直接证据范围 |
|---|---|---|
| CC-TEST-001 Schema / 兼容性 | PASS | `test_existing_office_tool_schema_adds_export_records`、Provider Schema 格式测试、root-only / one-hop 兼容路径；新增 `test_invalid_relation_plans_are_rejected_before_record_reads` 逐项覆盖非法 parent、关系字段、comodel、inverse、edge key、重复 key、拓扑前向引用及 root/child 字段，并断言 `_read_pages` 未被调用。 |
| CC-TEST-002 Many2one | PASS | `test_nested_relation_graph_batches_and_preserves_mixed_relationships` 核对非空关系节点身份；新增 `test_many2one_empty_relation_is_nested_as_null` 核对空关系 `null`、零 identity 和零 pair。 |
| CC-TEST-003 One2many | PASS | 嵌套 O2M 图、关系 inverse、多子项和空集合断言，以及 148/251 根记录分页测试。 |
| CC-TEST-004 Many2many | PASS | `test_many2many_and_one2many_relations_are_batch_collected_with_parent_pairs` 核对共享 child 在不同 parent 下的身份 pair；未被全局 child 去重吞掉。 |
| CC-TEST-005 多层混合图 | PASS（组件及自动化组合证据） | 自动化覆盖 root→O2M child→M2O user / child→M2M category 的三层混合图；真实 Hosted CI 集成以 root→child→grandchild 三层 JSON 生成三张表并经 Oracle 核对。 |
| CC-TEST-006 分页 / 批量 | PASS | 148 条跨 100+48 两页、251 条跨三页、关系批量读取及关系 pair 核对。 |
| CC-TEST-007 权限 | PASS（测试用户范围） | Collector 以普通 `base.group_user` 测试用户环境执行；`test_collector_fails_closed_for_missing_related_rows_and_wrong_inverse` 注入不可见关联行并断言失败关闭。Collector 未调用 `sudo()`。 |
| CC-TEST-008 单份 Handoff | PASS | `test_handoff_transmits_canonical_nested_payload_without_duplicate_projection`；真实集成 receipt 证明 payload 与 `dataset.json` 长度、SHA 完全一致，不包含完整数据的第二份 projection。 |
| CC-TEST-009 完整性故障关闭 | PASS | Handoff digest 不符、分页读取失败、关联缺失 / inverse 错误、Candidate 不可用等测试验证失败时不创建完整 Candidate 或推进 Current。 |

### 自动化运行记录

- M3 最终日志：[ATR-M3-05-TestM3Export-Final-20261127.log](evidence/CC-M3-05/ATR-M3-05-TestM3Export-Final-20261127.log)。汇总行：`0 failed, 0 error(s) of 43 tests`；stats 行：`45 tests / 7.32s / 4829 queries`。
- 补充 CC-TEST-001/002 日志：[ATR-M3-05-TestM3Export-CC001-002-20261127.log](evidence/CC-M3-05/ATR-M3-05-TestM3Export-CC001-002-20261127.log)，汇总行同为 43 tests passed；之后最终运行增加空 One2many 和三层混合图断言，以上一条作为最终证据。
- 较早 M3 运行日志也通过，保留为过程记录：[ATR-M3-05-TestM3Export-20261127.log](evidence/CC-M3-05/ATR-M3-05-TestM3Export-20261127.log)，汇总行同为 `0 failed, 0 error(s) of 41 tests`，stats 行为 43 tests / 7.77s。
- M2 定向回归：[ATR-M3-05-M2-Targeted-20261127.log](evidence/CC-M3-05/ATR-M3-05-M2-Targeted-20261127.log)。汇总行：`0 failed, 0 error(s) of 19 tests`；stats 行：25 tests / 6.94s / 5793 queries。
- Adapter 回归：[ATR-M3-05-Responses-Adapter-20261127.log](evidence/CC-M3-05/ATR-M3-05-Responses-Adapter-20261127.log)，`38 passed in 0.53s`。这是 SDK Mock 回归，不计为真实 Provider 测试。
- Python 编译检查和上述 Odoo 测试在修改后已执行；测试数据库均为 `odoo18e_llm`，未创建其他数据库。
- 一次新增测试重跑的初始命令漏写 `-d`，Odoo 的空数据库初始化连接在沙箱网络限制处失败；没有数据库创建成功。之后明确使用 `-d odoo18e_llm` 完成测试。命令和失败边界记录于 [DatabaseSelection 记录](evidence/CC-M3-05/ATR-M3-05-DatabaseSelection-20261127.txt)。

两份 Odoo 启动日志都有 Registry ERROR：`Model column.filter.field.info has no table`。最终测试汇总通过，但该日志诊断未在本 CC 调查或修复，也不将其归类为环境问题。M2 日志中 Candidate 签名失败告警属于测试覆盖的失败场景；不代表测试进程失败。

## 3. 真实 Provider / Hosted CI 组件集成：CC-TEST-010

使用现有开发库中已配置的 OpenAI GPT-5.6 Luna Provider。runner 先校验当前数据库名为 `odoo18e_llm`，用事务内合成 `res.partner` 数据执行 Collector → Data Handoff → Responses Adapter → Hosted CI → Candidate 文件接收，并在退出时回滚。使用 2 个 root、2 个 child、2 个 grandchild，覆盖 root→child→grandchild 两层关系边、4 个 parent-child pair；没有将 Oracle 答案交给 Provider。

| 项目 | 实际证据 |
|---|---|
| Provider / model | OpenAI / `gpt-5.6-luna`；`max_output_tokens=16384` |
| Provider request / response | `req_011a8f0fbe384a7d9e5e145fbf79a44a` / `resp_01ad3f7cb6381763016b08b25cf62087d09569605afb1566b7` |
| correlation ID | `2d0b9c11f2d99cb6cefabab4fe43d2f0d942015fdccecb947f6f6b7718a85051` |
| 输入文件 | `dataset.json`，1,931 bytes；SHA-256 `e23445d5a1d3dc7c966e2fc581da84f33e79b17ddf41d2b7087ec1db99c60289`；文件挂载使用 `container.file_ids` |
| 字节一致性 | Collector payload、挂载文件及 receipt 中 Provider dataset file 的 bytes/SHA 完全一致；未重新序列化 |
| CI 调用 | 1 次 Responses Provider request、6 个 Hosted CI 代码调用，均为 `completed`；实际执行代码见 `hosted_ci_execution.json` |
| Token | input 4,120；output 1,392；total 5,512；Provider usage 另列 reasoning_tokens 1,367（包含于 output 统计口径，报告不保存 reasoning 内容） |
| 耗时 | 32,865 ms；容器清理 `completed`，无 Provider 错误 |
| Candidate XLSX | 6,842 bytes；SHA-256 `3abfb3a3d34bb840b59d747f0f395a4648b39bf7c87aa509788978b972009ef3`；文件见 [candidate_nested_dataset.xlsx](evidence/CC-M3-05/candidate_nested_dataset.xlsx) |
| 独立 Oracle | PASS：Parents、Children、Grandchildren 三个工作表各 2 行数据；逐项核对身份、指定字段值和父子身份；全部 6 个身份与 4 条关系 pair 一致 |
| 生命周期边界 | 既有流程返回 `candidate_review_required`；M3 projection receipt 为 `VERIFIED`。M2 version 标记 `partially_verified`；本次未执行 Accept / Finalize，不能称为整个 Candidate lifecycle 或用户验收通过 |

实际请求、脱敏响应、嵌套 JSON、运行清单及 XLSX 均保存在 `evidence/CC-M3-05/`。凭据未写入证据。真实 Provider 成功只证明组件交接及该合成任务输出，不证明 Agent 自主规划或 UI HVR。

## 4. 数据清理与副作用核验

[rollback_check.json](evidence/CC-M3-05/rollback_check.json) 记录在 `odoo18e_llm` 上完成只读核对：6 个合成 partner 名称均已检查，持久化 partner 数为 0，持久化 Thread 数为 0，Provider Candidate Version `1221` 不存在。runner 在事务结束时执行回滚；Provider container / 上传文件清理状态为 `completed`。XLSX 与 JSON 作为本地工程证据保留。

## 5. 兼容性及范围结论

- `office` 仍为唯一公开工具；新增嵌套结构在既有 `export_records.collections` 内表达。
- M2 普通 create/edit 路由、Candidate / Current / Accept / Reject / Finalize、文件完整性与版本 SHA 契约未改写。
- 既有完整性责任仍限于已声明查询和关系计划中的 ORM identities、parent-child pairs、分页/计数、payload/file bytes/SHA、Candidate 文件与版本证据；未新增业务范围判定、语义计算或用户业务门禁。
- 未执行 CC-M4-05 UI HVR；不得用组件集成代替。
- 本 CC 未执行 Git commit/push。

**实施方结论：** CC-M3-05 v0.2 的自动化、真实 Provider 组件集成、独立 Oracle 和受影响回归均有证据。提交负责人进行关闭评审。
