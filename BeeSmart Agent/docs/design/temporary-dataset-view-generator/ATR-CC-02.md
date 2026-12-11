# ATR — CC-02 Result Projection, Transform and Native List View

## 0. 文档治理

- 本 ATR 只记录 CC-02 自动化测试执行事实；不定义测试要求，不宣布 CC Closure。
- 测试合同来自 [CC-02](06-CC-02.md) §11；实现事实见 [IHR-CC-02](IHR-CC-02.md)。
- §5 Run History 为仅追加记录；失败及被后续代码基线替代的运行仍保留。

## 1. Execution Metadata（Current Snapshot）

| 字段 | 值 |
|---|---|
| Intent ID | `CC-02` |
| CC | `06-CC-02.md`，用户评审通过并授权实施 |
| Module | `wd_agent`，版本 `18.0.1.0.6` |
| Environment | Odoo 18 CE / Python 3.11 / PostgreSQL |
| Database | 现有 `odoo18e_llm`；未新建、复制或迁移数据库 |
| Test Framework | Odoo `--test-enable --test-tags /wd_agent`；`TransactionCase` |
| Branch / HEAD | `codex/cc-m4-02-intent-planning` / `74384b9` |
| Code Baseline SHA-256 | `a0bb0cd62156a2ea23a9c003081910a6012887dff268d278bd7ab5d5c0af41c9`；包含 manifest、Runtime、Result Set、View Generator、测试注册与测试文件哈希 |
| Latest Valid Run | `ATR-RUN-007` |
| Latest Result | 18 tests; `0 failed, 0 error(s)` |

自动化测试只使用合成 `wd.agent.thread` 记录及现有只读关系夹具，均在 Odoo 测试事务内回滚。未调用大模型、未执行浏览器、未启动 PVT。

## 2. Test Contract Baseline（仅引用）

| CC Test | 验证点 | ATR 关注 |
|---|---|---|
| `CC-TEST-001` | 逻辑 Schema、多层 Many2one 投影、字段类型/容量和扇出边界 | 两层关系、显示名、类型、字段错误及 32 列容量 |
| `CC-TEST-002` | 超过单批容量的完整查询及稳定分页 | 1,105 条、500 条批大小、重复排序值和 ID 尾键 |
| `CC-TEST-003` | 四则运算、精度、Null 传播、技术错误原子性 | add/subtract/multiply/divide、Null/0、类型/除零/非有限值 |
| `CC-TEST-004` | 既有结果筛选、追加计算、多字段排序和独立输出 | 输入不变、新 Header/Rows、有效 Run 引用 |
| `CC-TEST-005` | Result List/Search View、Action、多个独立 View | 固定 Header Domain、列标题/搜索/排序、资源登记 |
| `CC-TEST-006` | CC-01 权限、数据结构、外键和生命周期 | 复用 CC-01 的真实 Odoo 回归用例 |
| `CC-TEST-007` | Sample、Direct View、旧 `result_refs`、错误及范围兼容 | 既有测试、工具 Schema 与错误输出 |

## 3. Automated Test Coverage Matrix

| CC Test | Odoo 测试方法 / 证据 | 最新运行 | 结果 | Workflow Evidence Status |
|---|---|---|---|---|
| CC-TEST-001 | `test_local_projection_resolves_many2one_path_and_computes_values`; `test_invalid_projection_schema_and_unsupported_fanout_fail_cleanly` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-002 | `test_complete_projection_uses_stable_pages_larger_than_one_batch` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-003 | `test_transform_null_propagates_and_zero_division_leaves_no_header`; `test_calculation_type_and_non_finite_errors_are_structured` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-004 | `test_transform_filters_calculates_sorts_and_preserves_null_and_input`; `test_references_are_current_user_and_run_scoped` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-005 | `test_result_view_has_fixed_header_domain_custom_labels_and_resources`; `test_direct_model_view_remains_available_and_is_registered` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-006 | `test_models_have_no_relation_fields_or_database_foreign_keys`; `test_integer_and_float_null_round_trip_is_distinct_from_zero`; `test_owner_rules_and_read_only_access`; `test_header_cleanup_removes_only_registered_expired_resources` | ATR-RUN-007 | PASS | Passed |
| CC-TEST-007 | `test_sample_query_and_tool_schemas_remain_compatible`; all three existing `TestWdAgentLocalViewResults` methods | ATR-RUN-007 | PASS | Passed |

ATR-RUN-007 executed 18 Odoo test methods total. Odoo reported `0 failed, 0 error(s) of 18 tests when loading database 'odoo18e_llm'`; process exit code 0.

## 4. Verification Details

- **Stable full paging:** 1,105 synthetic `wd.agent.thread` rows with duplicate sort names; the tool materialized all rows in three 500/500/105 batches. Persisted sequence matched `(name asc, id asc)`. Returned metadata contained no rows or ID list.
- **Projection:** exercised `country_id.currency_id.name` (two Many2one hops), a terminal Many2one display name, an integer source and a calculated field. Fanout and over-capacity inputs produced safe tool errors.
- **Calculation and Null:** exercised all four arithmetic operations; Null propagated through transformation, zero remained numeric zero after flush/cache invalidation/read, and failures on type mismatch, division by zero, and non-finite values left no partial Header.
- **Transform:** filtered an existing result by logical column, appended calculations, sorted descending and confirmed the input Header/Rows were unchanged.
- **Native result view:** created List and Search Views and Actions through ORM; verified labels, typed slots, sort order, fixed `result_set_id` domain and registered resources. Two distinct views were created from one result. No browser was opened.
- **Compatibility/security:** existing Sample, Direct model View, `result_refs` merge/dedup, owner-only access, read-only ACL, no-FK schema, Null/zero, TTL and cleanup regression tests passed.
- **Static checks:** changed Python files passed `py_compile`; module manifest parsed; all `wd_agent` XML files parsed.

Odoo startup logs also contain an unrelated existing error `Model column.filter.field.info has no table` from `column_reorder` (`_auto=False`). It did not fail the `wd_agent` test run and was not modified in this CC.

## 5. Test Run History（Append-only）

Final invocation (ATR-RUN-007):

```text
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent --stop-after-init --http-port=8092 --logfile=/private/tmp/cc02-odoo-rerun-005.log --log-level=warn --log-handler=odoo.tests.result:INFO --log-handler=odoo.addons.wd_agent.tests:INFO --log-handler=odoo.modules.loading:INFO
```

The command connected to the existing local PostgreSQL on port 5555 with the granted local execution permission. The configured database was explicitly `odoo18e_llm`. The run performs a module upgrade and Odoo tests; it does not run the browser, Agent Runtime, or any LLM.

### ATR-RUN-001 — 沙箱连接阻塞

| 字段 | 值 |
|---|---|
| Scope | Odoo test runner preflight |
| Executed Tests | 0 |
| Result | BLOCKED |
| Evidence | Default sandbox rejected TCP connection to `127.0.0.1:5555` with `Operation not permitted`; no DB operation occurred |
| Follow-up | Re-ran the same authorized command with local DB access; subsequent run history follows |

### ATR-RUN-002 — 首次实际运行，测试夹具及错误断言失败

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:54:44–10:54:47 |
| Executed | 16 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 13 / 0 / 3 errors / 0 |
| Result | FAIL |
| Evidence | [RUN-002 summary](evidence/CC-02-ATR-RUN-002-failure-summary.txt); raw session log `/private/tmp/cc02-odoo.log` |
| Cause | Two tests attempted `res.partner` inserts that fail against the existing DB's `autopost_bills` NOT NULL/schema mismatch; one run-scope test expected raw `AccessError` instead of the intentionally sanitized `result_unavailable` error |
| Follow-up | Replaced those fixtures/assertions without changing product permissions or database schema |

### ATR-RUN-003 — 全量重跑通过（16 项基线）

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:55:13–10:55:15 |
| Executed | 16 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 16 / 0 / 0 / 0 |
| Result | PASS |
| Evidence | `/private/tmp/cc02-odoo-rerun-001.log`；summary `0 failed, 0 error(s) of 16 tests` |
| Follow-up | Test coverage then expanded for multiple Views and Sample/Tool Schema compatibility; this run is not the final code/test baseline |

### ATR-RUN-004 — 扩充兼容测试通过（17 项基线）

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:56:03–10:56:05 |
| Executed | 17 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 17 / 0 / 0 / 0 |
| Result | PASS |
| Evidence | [Archived RUN-004 log](evidence/CC-02-ATR-RUN-004.log); SHA-256 `9ea24c7cb62b0ebe4add1c2b82a11430014dfe5aaec20e881b07a69bd9710aa2`; Odoo result `0 failed, 0 error(s) of 17 tests` |
| Follow-up | Added two-hop projection/stable duplicate-key pagination and structured arithmetic failure tests; final run follows |

### ATR-RUN-005 — 两层关联与重复排序分页测试通过（17 项基线）

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 11:56:26–11:56:29（Odoo 日志时间） |
| Executed | 17 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 17 / 0 / 0 / 0 |
| Result | PASS |
| Evidence | [Archived RUN-005 log](evidence/CC-02-ATR-RUN-005.log); SHA-256 `8b33714ae91cc5987fd930cdfdb0b6a311ecaea447081f2f29063e880a2601f9`; Odoo result `0 failed, 0 error(s) of 17 tests` |
| Follow-up | Added explicit calculation type/non-finite failure tests; final 18-test runs follow |

### ATR-RUN-006 — 18 项测试，最终错误分类调整前

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 13:18:40–13:18:43 |
| Code Baseline | SHA-256 `5461b1b4679eb5518d1fa5e1674d4ebc0f033e20ad2d05c38d52c0cd17578c46` |
| Environment | Existing `odoo18e_llm`; Odoo 18 CE / Python 3.11 |
| Scope | `wd_agent` module upgrade, component automation and Odoo ORM/View integration tests |
| Executed | 18 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 18 / 0 / 0 / 0 |
| Result | PASS (superseded baseline) |
| Evidence | [Full Odoo log](evidence/CC-02-ATR-RUN-006.log); Odoo result `0 failed, 0 error(s) of 18 tests` |
| Process Exit | 0 |
| Follow-up | Final tool error classification and assertions were added; full rerun follows |

### ATR-RUN-007 — 最终有效运行

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 18:12:56–18:12:59（Odoo 日志时间） |
| Code Baseline | SHA-256 `a0bb0cd62156a2ea23a9c003081910a6012887dff268d278bd7ab5d5c0af41c9` |
| Environment | Existing `odoo18e_llm`; Odoo 18 CE / Python 3.11 |
| Scope | `wd_agent` module upgrade, component automation and Odoo ORM/View integration tests |
| Executed | 18 tests |
| PASS / FAIL / SKIPPED / BLOCKED | 18 / 0 / 0 / 0 |
| Result | PASS |
| Evidence | [Full Odoo log](evidence/CC-02-ATR-RUN-007.log); Odoo result `0 failed, 0 error(s) of 18 tests` |
| Process Exit | 0 |
| Follow-up | Odoo service restarted and current code loaded on port 8091 (PID 53064); no PVT/Browser/LLM run |

No failed or superseded run is counted as current PASS; history is preserved here and in the linked evidence files.

## 6. Issues（Current Snapshot；历史保留）

| ID | Run | Type | Reason | Status | Follow-up |
|---|---|---|---|---|---|
| ATR-I-001 | RUN-001 | BLOCKED | Sandbox network policy blocked local PostgreSQL connection | Resolved | Authorized local DB access; RUN-007 PASS |
| ATR-I-002 | RUN-002 | FAIL | Test fixture hit existing `res_partner.autopost_bills` schema mismatch | Resolved | Use existing partner and synthetic `wd.agent.thread` fixtures; RUN-007 PASS |
| ATR-I-003 | RUN-002 | FAIL | Test expected raw AccessError; runtime returned sanitized result error | Resolved | Updated assertion to contract `result_unavailable`; RUN-007 PASS |

Flaky Test: None observed. PVT and browser verification are explicitly outside this CC and not run.

## 7. Evidence Inventory

| Evidence ID | 内容 | 路径 |
|---|---|---|
| E-001 | 最终完整 Odoo 模块升级及集成测试日志 | `evidence/CC-02-ATR-RUN-007.log` |
| E-002 | 首次失败的脱敏原因摘要 | `evidence/CC-02-ATR-RUN-002-failure-summary.txt` |
| E-003 | 较早运行的临时原始日志 | `/private/tmp/cc02-odoo.log`、`/private/tmp/cc02-odoo-rerun-001.log` 至 `/private/tmp/cc02-odoo-rerun-005.log` |
| E-004 | Odoo 服务重启日志 | `evidence/CC-02-ODOO-SERVICE-START.log` |
| E-005 | 当前代码基线 | §1 aggregate SHA-256 and file hashes in the Odoo project workspace |
| E-006 | RUN-004/RUN-005 独立归档及哈希复核 | `evidence/CC-02-ATR-RUN-004.log` (SHA-256 `9ea24c7c…9710aa2`)；`evidence/CC-02-ATR-RUN-005.log` (SHA-256 `8b33714a…601f9`) |

### E-006 归档更正记录

2026-12-08 复核发现原 `CC-02-ATR-RUN-004.log` 与 RUN-005 归档文件哈希相同，实际均为 11:56、17 项测试的 RUN-005 日志。未重跑测试。现以已存在的 `/private/tmp/cc02-odoo-rerun-002.log`（10:56、17 项测试）恢复 RUN-004 归档；RUN-005 保留 `/private/tmp/cc02-odoo-rerun-003.log` 对应的原日志。两份现存归档哈希不同，并分别与各自来源一致。旧的重复副本内容由有效 RUN-005 归档保留。

## 8. Handoff

```text
Required CC Test Contracts: 7
Latest Valid Run: ATR-RUN-007
Test Methods Executed: 18
PASS: 18  FAIL: 0  SKIPPED: 0  BLOCKED: 0  Odoo Errors: 0
Module Upgrade: wd_agent 18.0.1.0.6 on existing odoo18e_llm
LLM / Browser / PVT: Not Run
CC Closure: Accepted and closed by user on 2026-12-08; see FR-CC-02
```
