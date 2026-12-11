# ATR — CC-01 Temporary Result Set Storage

## 0. 文档治理

- 本 ATR 只记录 CC-01 自动化测试的实际执行证据；不定义测试要求、不宣布 CC Closure。
- 测试合同来源是 [CC-01](04-CC-01.md) §4；实施事实见 [IHR-CC-01](IHR-CC-01.md)。
- §5 Run History 仅追加；本文件保留所有正式尝试，包括阻塞、失败及证据不完整的运行。

## 1. Execution Metadata（Current Snapshot）

| 字段 | 值 |
|---|---|
| Intent ID | `CC-01` |
| IHR 文档 | `IHR-CC-01.md` |
| CC 引用 | `04-CC-01.md`；用户评审通过并授权实施，文件未标注版本号 |
| Module | `wd_agent`，版本 `18.0.1.0.5` |
| Environment | Odoo 18 CE / Python 3.11 / 现有 PostgreSQL 数据库 `odoo18e_llm` |
| Test Framework | Odoo `--test-enable --test-tags /wd_agent`，`TransactionCase` |
| Code Baseline | HEAD `74384b9` + 未提交工作树；实现与测试文件清单 SHA-256：`d3ceb544f466719c0006e78424ecb8399ec6a309e650bc5a2b2f2424ddc37783` |
| Branch | 当前工作分支；未提交 |
| Execution Start / End | 2026-12-07；具体 Run 时间见 §5 |
| Executed By | Codex |

未使用新建或复制数据库。未调用模型、未运行 PVT、未执行浏览器测试。

## 2. Test Contract Baseline（仅引用）

| CC Test Contract | 验证点 | ATR 关注 |
|---|---|---|
| `CC01-MOD-01` | Header/Row 字段、32 槽、多结果集独立性 | ORM 创建、读取和独立性断言 |
| `CC01-DB-01` | 无 ORM 关系字段、无入向/出向数据库外键 | Registry 元数据及只读 `pg_constraint` 检查 |
| `CC01-MOD-02` | `_log_access=False`、无自动审计字段、Header 创建时间 | Odoo Registry 与 ORM 字段检查 |
| `CC01-DATA-01` | Integer/Float Null 和 0 的 ORM 持久化区分 | create、flush、缓存失效、重读及 SQL NULL 检查 |
| `CC01-SEC-01` | Header/Row 直接 owner 隔离和用户只读 | 两个现有内部用户，真实 Odoo ACL/Record Rule |
| `CC01-LC-01` | 30 天 Header TTL、每日清理、只删除登记资源 | 真实 Action/View/Row/Header 清理及未登记对照资源 |
| `CC01-REG-01` | 原直接业务模型 View 兼容性 | View/Action 创建、登记及既有结果集 View 回归；不含浏览器验证 |

其他上游条款见冻结 TDD §2、§2.2.1、§2.3、§4.3 和 §5；此处不复制规范文本。

## 3. Current Automated Test Status（Current Snapshot）

| 指标 | 值 |
|---|---|
| Required Automated Test Contracts | 7 |
| PASS（Latest Valid Run） | 7 |
| FAIL（Latest Valid Run） | 0 |
| SKIPPED（Latest Valid Run） | 0 |
| BLOCKED / NOT RUN（Latest Valid Run） | 0 |
| Latest Valid Run | `ATR-RUN-006` |
| Current Code Baseline | HEAD `74384b9` + CC-01 源码/测试清单 SHA-256 `d3ceb544f466719c0006e78424ecb8399ec6a309e650bc5a2b2f2424ddc37783` |
| Evidence Baseline Match | Yes |

Latest Valid Run 实际执行 9 个 Odoo 测试方法，Odoo 汇总为 `0 failed, 0 error(s) of 9 tests`。较早 Run 的失败保留在 §5，不改变最新 Run 的结果。

## 4. Core Test Contract Coverage Matrix

| CC 来源 | Automated Test | Latest Run | Result | Workflow Evidence Status | Evidence |
|---|---|---|---|---|---|
| `CC01-MOD-01` | `test_header_schema_and_same_run_result_sets_are_independent` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-DB-01` | `test_models_have_no_relation_fields_or_database_foreign_keys` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-MOD-02` | `test_models_have_no_relation_fields_or_database_foreign_keys`; `test_header_schema_and_same_run_result_sets_are_independent` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-DATA-01` | `test_integer_and_float_null_round_trip_is_distinct_from_zero` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-SEC-01` | `test_owner_rules_and_read_only_access` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-LC-01` | `test_header_cleanup_removes_only_registered_expired_resources` | ATR-RUN-006 | PASS | Passed | E-001 |
| `CC01-REG-01` | `test_direct_model_view_remains_available_and_is_registered`; existing `TestWdAgentLocalViewResults` tests | ATR-RUN-006 | PASS | Passed | E-001 |

## 5. Test Run History（Append-only）

测试命令中的 Odoo Test Runner 调用为：

```text
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent --stop-after-init --http-port=8092
```

最终可复核运行额外指定隔离日志和日志级别；完整命令见 `E-001`。所有运行只针对 `odoo18e_llm`。早期运行由 Odoo 主日志 `debug_logs/odoo_181.log` 记录；不把包含其他任务历史内容的整份日志复制进本 ATR。

### ATR-RUN-001 — 本地数据库连接阻塞

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07，ATR-RUN-002 前；该预检未生成 Odoo 测试日志 |
| Code Baseline | HEAD `74384b9` + 当时 CC-01 工作树 |
| Environment | `odoo18e_llm`，沙箱默认权限 |
| Invocation | `venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent --stop-after-init` |
| Scope | Module test invocation preflight |
| Expected Tests | 9 |
| Executed | 0 |
| PASS / FAIL / SKIPPED / BLOCKED | 0 / 0 / 0 / 1 |
| Result | BLOCKED |
| Evidence | CLI 在连接 `127.0.0.1:5555` 时返回 `Operation not permitted`，未进入 Odoo 测试 |
| Follow-up | 使用经授权的数据库执行权限重跑；后续 Run 见 ATR-RUN-002 |

### ATR-RUN-002 — 首次真实测试执行

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 09:58:57（Odoo 主日志时间） |
| Code Baseline | HEAD `74384b9` + 当时 CC-01 工作树 |
| Environment | `odoo18e_llm`，Odoo 18 test runner |
| Scope | `wd_agent` 模块测试 |
| Expected Tests | 9 |
| Executed | 9 |
| PASS / FAIL / SKIPPED / BLOCKED | 3 / 0 / 0 / 0；另有 Odoo test errors 6 |
| Result | FAIL |
| Evidence | `debug_logs/odoo_181.log` §位置：198117–198348；Odoo 汇总 `0 failed, 6 error(s) of 9 tests` |
| Follow-up | IHR-003 修复空 Json 值持久化；IHR-004 调整权限测试用户夹具 |

错误摘要：Odoo `fields.Json` 将空列表转换为 SQL `NULL`，导致 Header 必填列违反 NOT NULL；另一个权限测试夹具创建新用户时遇到现有数据库 `res_partner.autopost_bills` NOT NULL 不一致。没有业务数据写入或业务模型修改。

### ATR-RUN-003 — 清理测试第一次失败

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:00:19（Odoo 主日志时间） |
| Code Baseline | HEAD `74384b9` + Json/权限夹具修复后的工作树 |
| Environment | `odoo18e_llm`，Odoo 18 test runner |
| Scope | `wd_agent` 模块测试 |
| Expected Tests | 9 |
| Executed | 9 |
| PASS / FAIL / SKIPPED / BLOCKED | 8 / 1 / 0 / 0 |
| Result | FAIL |
| Evidence | `debug_logs/odoo_181.log` §位置：198526–198538；清理断言 `0 != 1` |
| Follow-up | 增加资源归属诊断；继续调查原因 |

### ATR-RUN-004 — 清理测试根因确认

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:00:56（Odoo 主日志时间） |
| Code Baseline | HEAD `74384b9` + 清理诊断断言后的工作树 |
| Environment | `odoo18e_llm`，Odoo 18 test runner |
| Scope | `wd_agent` 模块测试 |
| Expected Tests | 9 |
| Executed | 9 |
| PASS / FAIL / SKIPPED / BLOCKED | 8 / 1 / 0 / 0 |
| Result | FAIL |
| Evidence | `debug_logs/odoo_181.log` §位置：198711–198728；注册资源的 owner group 断言失败 |
| Follow-up | IHR-006 将 View 资源测试拥有者改为现有普通管理员；不改产品权限设计 |

### ATR-RUN-005 — 退出码成功但缺少结果汇总

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:01:26（Odoo 主日志时间） |
| Code Baseline | HEAD `74384b9` + 普通管理员测试拥有者夹具 |
| Environment | `odoo18e_llm`，Odoo 18 test runner |
| Scope | `wd_agent` 模块测试 |
| Expected Tests | 9 |
| Executed | 观察到 9 个测试方法开始；没有捕获到结束汇总 |
| PASS / FAIL / SKIPPED / BLOCKED | 未能判定 / 未能判定 / 未能判定 / 1（证据不完整） |
| Result | BLOCKED |
| Evidence | `debug_logs/odoo_181.log` §位置：198901–199080；记录了各测试启动，但未记录 `odoo.tests.result` 汇总 |
| Follow-up | 用隔离日志重新执行完整模块测试，见 ATR-RUN-006 |

本 Run 的命令退出码为 0，但按 “No execution evidence, no PASS” 不计为通过。

### ATR-RUN-006 — 最终有效运行

| 字段 | 值 |
|---|---|
| Timestamp | 2026-12-07 10:02:02–10:02:06（Odoo 主日志时间） |
| Code Baseline | HEAD `74384b9` + CC-01 源码/测试清单 SHA-256 `d3ceb544f466719c0006e78424ecb8399ec6a309e650bc5a2b2f2424ddc37783` |
| Environment | 现有 `odoo18e_llm`，Odoo 18 CE / Python 3.11 |
| Invocation | `-u wd_agent --test-enable --test-tags /wd_agent --stop-after-init`，隔离日志 `/private/tmp/cc01-odoo.log` |
| Scope | `wd_agent` 模块自动化测试及该模块的 Odoo 模块升级 |
| Expected Tests | 9 |
| Executed | 9 |
| PASS / FAIL / SKIPPED / BLOCKED | 9 / 0 / 0 / 0；Odoo error 0 |
| Result | PASS |
| Evidence | E-001；精简、脱敏的 Odoo 日志摘录保存在 `evidence/CC-01-ATR-RUN-006.log` |
| Follow-up | 无；本次授权范围内自动化测试结束 |

最终完整命令：

```text
venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent --stop-after-init --http-port=8092 --logfile=/private/tmp/cc01-odoo.log --log-level=warn --log-handler=odoo.tests.result:INFO --log-handler=odoo.addons.wd_agent.tests:INFO --log-handler=odoo.modules.loading:INFO
```

Odoo 原文结果：`0 failed, 0 error(s) of 9 tests when loading database 'odoo18e_llm'`。

## 6. Regression Verification

| CC 回归项 | 回归测试 | Run | Result | Code Baseline |
|---|---|---|---|---|
| `CC01-REG-01` | `test_direct_model_view_remains_available_and_is_registered` + 三项既有 `TestWdAgentLocalViewResults` 用例 | ATR-RUN-006 | PASS | CC-01 Source SHA-256 `d3ceb544…d37783` |

回归确认 Action/View 创建及已有 Local Result 路径自动化测试未回归；未执行浏览器视图打开验证（CC-01 明确排除）。

## 7. Issues（Current Snapshot；历史保留）

| ID | Run / TEST | 类型 | 原因 | Status | Follow-up |
|---|---|---|---|---|---|
| ATR-I-001 | RUN-002 | FAIL | Odoo Json 将空列表转 SQL `NULL`，必填字段违反约束 | Resolved | IHR-003；RUN-006 PASS |
| ATR-I-002 | RUN-002 | FAIL | 创建测试用户触发数据库现有 `autopost_bills` NOT NULL 不一致 | Resolved | IHR-004 使用现有用户；RUN-006 PASS |
| ATR-I-003 | RUN-003/004 | FAIL | Odoo TestCase Root 不适合作为私有 View group 拥有者 | Resolved | IHR-005 诊断、IHR-006 改用普通管理员；RUN-006 PASS |
| ATR-I-004 | RUN-005 | BLOCKED | 日志缺少测试结束汇总，无法证实 PASS | Resolved | RUN-006 使用隔离日志并获得完整汇总 |

Flaky Test：None。失败 Run 与证据均保留；不以最终全绿覆盖此前结果。

## 8. Special Verification

- Performance：N/A，不属于 CC-01 测试合同。
- Security：使用真实 Odoo 用户环境、ACL 与 Record Rule 验证 Header/Row owner 隔离和用户只读；通过。
- Migration：未执行数据回填或迁移；通过模块升级创建新模型表及权限/计划任务配置。
- Integration / Mock：真实 Odoo ORM、PostgreSQL 与 Odoo test runner；未使用 Mock 验证存储、权限、外键或清理。没有外部 API 集成。
- Coverage：N/A / Not Required。
- Browser / HVR / PVT：Not Run（用户明确排除）。

Odoo 启动同时输出 `Model column.filter.field.info has no table`，来自 `column_reorder` 的 `_auto=False` 模型；它不是 wd_agent 测试失败，且未影响最终模块测试返回码或汇总。本轮未修改该外部模块。

## 9. Evidence Inventory

| Evidence ID | 类型 | 位置 / 引用 | Run |
|---|---|---|---|
| E-001 | 精简 Odoo test log 摘录 | `evidence/CC-01-ATR-RUN-006.log`；原始临时日志 `/private/tmp/cc01-odoo.log` | ATR-RUN-006 |
| E-002 | Odoo 主日志中的历史失败摘要 | `debug_logs/odoo_181.log` 行 198117–198348、198526–198538、198711–198728、198901–199080 | ATR-RUN-002–005 |
| E-003 | 可识别代码基线 | 本记录 §1 的源文件清单 SHA-256；HEAD `74384b9` | ATR-RUN-006 |

## 10. Handoff to HVR / FR

```text
Required Automated Test Contracts: 7
Latest Valid Run: ATR-RUN-006
Test Methods Executed: 9
PASS: 9   FAIL: 0   SKIPPED: 0   BLOCKED: 0   NOT RUN: 0
Odoo Errors: 0
Evidence Baseline Match: Yes
Historical failed/blocked attempts: ATR-RUN-001..005 (retained in §5)
Outstanding automated test issues: None
HVR / Browser / PVT: Not Run by explicit CC-01 boundary

→ 本 ATR 仅交付自动化测试事实，不判定 Coding Contract Closure。
```

## 附录 A — Baseline Change History

| 时间 | 旧 Code Baseline | 新 Code Baseline | 失效 Run | 处理 |
|---|---|---|---|---|
| 2026-12-07 | CC-01 实施中间工作树 | 最终 CC-01 源码清单 SHA-256 `d3ceb544…d37783` | RUN-001–005 不继承为 PASS | 修复后以 RUN-006 重新执行完整模块测试 |

## 附录 B — Version History

| 版本 | 日期 | 变更 | 状态 |
|---|---|---|---|
| v0.1 | 2026-12-07 | 建立 CC-01 自动测试证据记录，保留六次执行尝试 | Superseded |
| v0.2 | 2026-12-07 | 补齐各轮预期用例数并校准 IHR 修复引用 | Current |

## 附录 C — 维护规则

1. 每次正式测试运行追加新的 `ATR-RUN-{NNN}`。
2. 不删除 FAIL、BLOCKED 或缺少结果摘要的 Run。
3. 源码/测试发生实质变化时重新计算基线，并重跑受影响测试。
4. 未执行的浏览器/PVT 项不得写成 PASS；它们不属于本 CC 自动测试合同。
