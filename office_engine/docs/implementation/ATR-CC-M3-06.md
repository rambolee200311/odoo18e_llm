# CC-M3-06 验收测试报告（ATR）

**日期：** 2026-11-27

**状态：** 实施方提交负责人验收；未自行关闭。

**数据库：** `odoo18e_llm`，本地开发环境。

**Provider：** OpenAI `gpt-5.6-luna`；仅真实组件集成使用合成数据。

## 1. 总览

| 验收项 | 状态 | 证据范围 |
|---|---|---|
| CC-TEST-001 Tool Schema / 旧单根兼容 | PASS | Tool Schema、旧单根请求，以及显式 action 路由回归；见 §2。 |
| CC-TEST-002 多根独立查询、分页及身份 | PASS | 多 root、重复整数 ID、独立 relations、空/跨页行为及 ORM 对照；见 §2。 |
| CC-TEST-003 多层混合关系 | PASS | Many2one / One2many / Many2many 及多层 parent-edge 自动化。 |
| CC-TEST-004 单一 canonical handoff | PASS | Collector 输出和 Data Handoff 原字节一致；真实 Provider 文件挂载 SHA 与 receipt 一致。 |
| CC-TEST-005 receipt v5 / v4 兼容 | PASS | 新 Candidate 写 v5；历史 v4 JSON 通过既有字段读取保持原文，未迁移或覆盖。 |
| CC-TEST-006 投影身份边界 | PASS | 逐行可追溯投影使用复合来源身份；跨根聚合不强制/不构造身份。 |
| CC-TEST-007 请求级累计资源限制 | PASS（自动化范围） | 多 root 聚合 root-row budget 触发整体失败；既有 relation / handoff 边界测试保留。未运行大型真实 Provider 资源压力测试。 |
| CC-TEST-008 权限与事务上下文 | PASS（自动化范围） | 普通 `base.group_user` 用户、多根及关系查询；事务内合成 Record Rules 实际限制两个 root 模型和关系模型，再用同一普通用户 ORM 查询作 Oracle；`env.su == False`。 |
| CC-TEST-009 真实 Provider / Hosted CI | PASS（组件集成范围） | 正式 Office Tool、真实 GPT-5.6 Luna、真实 Hosted CI、合成双根文件及独立 Oracle；不等同 Agent UI HVR。 |
| CC-TEST-010 兼容回归 | PASS | 旧单根路径、M2 Route B、Candidate 及 HVR-04 `action=edit` 路由自动化回归。 |
| HVR-06 真实用户流程 | NOT RUN（按 CC 排除） | 仍由 CC-M4-05 执行；本报告不宣称业务 HVR 通过。 |

## 2. 自动化证据

最终命令只更新并测试现有数据库 `odoo18e_llm`：

```text
venv/bin/python -m py_compile office_engine/office_engine_m3/tests/test_export.py
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u office_engine_m3 --http-port=0 --test-enable --test-tags /office_engine_m3 --stop-after-init --log-handler=odoo.tests:INFO --log-handler=odoo.tests.stats:INFO
```

结果为 **94 项测试，0 failures、0 errors**。94 与测试目录四个测试文件的 `test_` 方法数量一致。Odoo `odoo.tests.stats` 的原始行显示 102 个计时条目，其中包含四个测试类的 `setUpClass` / `tearDownClass` 各 1 条（94 + 8）；这是类生命周期统计，不是额外的 8 个测试方法。

- [最终完整日志](evidence/CC-M3-06/ATR-RUN-003_m3-tests-final-record-rules.log)
- [机器可读摘要](evidence/CC-M3-06/ATR-RUN-003_m3-tests-summary.json)
- [升级后数据库及清理状态核对](evidence/CC-M3-06/ATR-RUN-004_postrun-orm-check.txt)：M3 installed/latest `18.0.7.0.25`；合成 Partner、Category、Thread、Record Rule 均为 0；真实 Provider 集成 Candidate 1393 不存在。

日志中可见负向用例主动验证的 ACL / 无效查询错误，以及已有 `Model column.filter.field.info has no table` Registry 日志。全局测试 runner 明确报告 0 failures / 0 errors；本 CC 未将这些日志观察误归因或扩大处理。

### 2.1 与验收项对应的测试及观察范围

| 测试项 | 关键自动化 / 直接观察 |
|---|---|
| TEST-001 | `test_existing_office_tool_schema_adds_export_records`、`test_openai_provider_formats_the_effective_m3_office_schema`、`test_explicit_edit_keeps_m2_route_even_with_nullable_export_parameters`。后者验证 `action=edit` 携带包括 `sources=null` 在内的 M3 参数仍使用 M2 edit，Collector 不被调用。 |
| TEST-002 | `test_multi_root_collects_independent_models_relations_and_composite_projection` 覆盖 4 个 root、重复整数 record ID、不同查询、page size=1、每根独立 edge 及多表身份 Oracle；并由 `test_148_records_are_collected_as_100_plus_48`、`test_larger_bounded_dataset_spans_more_than_two_pages` 覆盖分页。 |
| TEST-003 | `test_many2many_and_one2many_relations_are_batch_collected_with_parent_pairs`、`test_nested_relation_graph_batches_and_preserves_mixed_relationships`、`test_many2one_empty_relation_is_nested_as_null` 覆盖关系类型、两层嵌套、父子 pair、共享 child 与空 M2O。 |
| TEST-004 | `test_handoff_transmits_canonical_nested_payload_without_duplicate_projection`；真实运行由单份 dataset.json 交付，文件字节与 receipt payload SHA / byte count 相同。 |
| TEST-005 | 新增断言位于 `test_current_export_uses_m2_edit_candidate_and_keeps_current_until_accept`：先通过受信任内部版本写入一份 `office.data-handoff-receipt.v4`，跑 M3 导出后断言旧版本字段仍原样可读，且新 Candidate schema 为 v5。M3-05 实际历史 v4 结构可见 [既有集成记录](evidence/CC-M3-05/provider_component_manifest.json)。 |
| TEST-006 | `test_multi_root_collects_independent_models_relations_and_composite_projection`；`test_multi_root_aggregate_does_not_require_or_fabricate_source_identity`；现有聚合结果语义继续标记证据范围，不重算业务结果。 |
| TEST-007 | `test_multi_root_total_budget_is_shared_and_invalid_refs_fail_before_reads` 用两个各自未超限 root 验证聚合 root-row budget 超限失败；`test_relation_row_limit_fails_before_provider_dispatch`、`test_handoff_digest_mismatch_stops_before_provider_and_candidate_creation` 与 handoff bytes 边界回归保留既有失败语义。 |
| TEST-008 | `test_multi_root_collects_independent_models_relations_and_composite_projection` 使用普通 `base.group_user` 环境且断言 `env.su == False`；`test_multi_root_honors_ordinary_user_record_rules_for_roots_and_relations` 在一个事务中建立仅限合成数据的两个 Record Rules，实际过滤两个 root 及 relation 记录，并通过同一普通用户 ORM 查询验证可见身份与 parent-child pair。`test_collector_fails_closed_for_missing_related_rows_and_wrong_inverse` 保留不可见关系失败关闭覆盖。测试清理后通过 ORM 确认合成规则数为 0。 |
| TEST-010 | `test_explicit_edit_keeps_m2_route_even_with_nullable_export_parameters`、单根/多根 Collector 测试及 `test_new_export_candidate_waits_for_accept_then_finalize` 等生命周期回归。UI/HVR 不由自动化替代。 |

`office_engine_m3/tests` 全套自动化不是大规模实时 Provider 资源压力测试；资源上限通过确定性夹具边界/失败用例验证。HVR-06 业务聚合正确性、Agent 多根规划及 UI 操作仍未覆盖。

## 3. 真实 Provider / Hosted CI 组件集成

正式运行采用 `office.mapping.tool.office(action=export_records)`，真实 OpenAI Responses Provider 与现有 Hosted Code Interpreter，测试 Oracle 独立读取合成 ORM 记录。主要原始证据保存在 [provider_component_run_02](evidence/CC-M3-06/provider_component_run_02/)。

| 项目 | 结果 |
|---|---|
| 测试数据 | 两个 root（Partners 2 条、Categories 2 条）、一个 Many2many edge、3 条关系 pair；全部合成数据。 |
| Provider / 模型 | OpenAI GPT-5.6 Luna / `gpt-5.6-luna`；Provider status `completed`。 |
| 请求 / Hosted CI | 1 次正式 Responses 请求；响应包含 7 次 Code Interpreter 调用；耗时 42,658 ms；cleanup `completed`。 |
| 文件数据交付 | `dataset.json` 1,961 bytes；SHA-256 `6cc08cb151133ac0de028af6b92904555578fd119dca3d99497ea8a479d9bd76`；文件为真实挂载输入，receipt 证明 payload 与文件 bytes/SHA 相同。 |
| Provider 使用量 | input 4,465、output 1,567、reasoning 1,540、total 6,032 tokens。保存的响应只保留 Provider response 中必要的输出、CI 代码/状态及 usage；未保存 reasoning 内容或任何凭据。 |
| Candidate | 8,873 bytes；SHA-256 `cca8e041fde69909275424eec0d555adb2cd96c36452be626a6db5aaa3026021`；version state `partially_verified`，等待既有用户审阅。 |
| 独立 Oracle | PASS：Partners 2 行、Partner Categories 3 行、Categories 2 行；逐行核对身份、全部可见源字段值、父子关联和重复身份。M3 投影 verifier 回执 `VERIFIED`。 |
| 生命周期 | 未 Accept / Finalize；本项只证明真实 Provider / CI 组件链和候选文件，不证明用户确认与最终下载。 |

证据文件包括 [集成 manifest](evidence/CC-M3-06/provider_component_run_02/integration_manifest.json)、[真实请求](evidence/CC-M3-06/provider_component_run_02/provider_requests/request_01.json)、[真实响应](evidence/CC-M3-06/provider_component_run_02/provider_responses/response_01.json)、[Hosted CI 执行代码与输出](evidence/CC-M3-06/provider_component_run_02/hosted_ci/execution_01.json)、[dataset.json](evidence/CC-M3-06/provider_component_run_02/dataset.json)、[候选 Excel](evidence/CC-M3-06/provider_component_run_02/candidate_multi_root.xlsx)。

## 4. 验收结论与限制

CC-M3-06 冻结验收范围内的实现、自动化回归、真实 Provider / Hosted CI 组件集成和证据归档均完成。receipt v4 通过现有 Text 字段原样读取，未新增解析器或迁移机制；v5 仅用于新导出。真实 Provider 组件集成输出需要按既有 Candidate review 处理，本次没有代表用户执行任何确认。

HVR-06 未执行，仍是 CC-M4-05 的后续真实 UI 验收；本报告不提前关闭 HVR 或 CC。请负责人依据本报告及附件证据完成验收决定。
