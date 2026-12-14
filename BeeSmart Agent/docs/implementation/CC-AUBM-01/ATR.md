# ATR — CC-AUBM-01 Usage Ledger

## 0. 文档治理

本 ATR 保留每次目标自动化执行的历史。测试 PASS 仅适用于本报告所列代码快照；它不代替 HVR 或最终 CC 关闭决定。

## 1. 执行元数据（Current Snapshot）

| 字段 | 值 |
|---|---|
| Intent ID | `CC-AUBM-01-Usage-Ledger` |
| IHR | [IHR.md](IHR.md) |
| CC Version | CC-AUBM-01 v0.1 Frozen |
| Module | `wd_agent` `18.0.1.0.35` |
| Environment | 本地 Docker Odoo，数据库 `odoo18e_llm`，HTTP `127.0.0.1:8070`；测试一次性容器使用临时 HTTP 8092 参数 |
| Test Framework | Odoo `--test-enable --test-tags /wd_agent:TestWdAgentUsageLedger --stop-after-init` |
| Branch / Base | `codex/cc-m4-02-intent-planning` / `32318f3a84b41e8f15de0017e9a8774459e4f7b6` |
| Code Baseline | 未提交工作树；R006 对应的实现文件 SHA-256 见 §9。测试后未再修改产品代码或测试代码。 |
| Latest Run | ATR-RUN-006，2026-12-14 10:12 Asia/Shanghai |
| Executed By | Codex |

### 1.1 当前自动化状态

| 统计 | 结果 |
|---|---:|
| 最新目标套件用例 | 11 |
| PASS | 11 |
| FAIL | 0 |
| SKIPPED | 0 |
| BLOCKED | 0 |
| 未运行 | 完整 `wd_agent` 模块回归未运行；真实 Provider 调用未运行 |
| 最新有效 Run | ATR-RUN-006 |
| 实现快照匹配 | 是：R006 后未更改代码/测试，只补写文档 |

## 2. Test Contract 基线

只引用 [CC-AUBM-01 §5](../../design/analytics-usage-budget/CC-AUBM-01-Usage-Ledger-v0.1-Draft.md) 与 [TDD-AUBM §测试策略](../../design/analytics-usage-budget/TDD-AUBM-v0.1-Draft.md)。本次目标覆盖：Run/Response 事实及已知零/未知/部分 Usage；请求 pending 和终态；独立事务与主任务回滚；工具和耗时聚合；用户数据范围；Ledger 错误不阻断 Runtime。

## 3. Current Automated Test Status

R006 的目标套件共执行 11 项：PASS 11、FAIL 0、SKIPPED 0、BLOCKED 0。覆盖矩阵与历史运行分别见 §4、§5。完整 `wd_agent` 模块回归未运行，真实 Provider/Hosted CI 调用未运行。

## 4. Core Test Contract Coverage Matrix

| CC 验证点 | 自动化用例 / 证据 | 最新结果 | 覆盖说明 |
|---|---|---|---|
| Usage Run、Response 与请求序号幂等 | `test_nullable_usage_known_zero_partial_and_request_idempotency` | PASS | 重复 start/finish 不重复建请求行；保留聚合值。 |
| 已知零、未知、部分及完整 Usage | 同上；`test_pending_response_survives_as_pending_verification` | PASS | 使用 paired `known` / `complete` 状态，未知不当作零。 |
| pending、completed、incomplete、failed、无最终 Usage | `test_abrupt_worker_exit_leaves_durable_pending_run_and_response`、`test_incomplete_response_usage_is_kept_separate_from_task_status`、`test_provider_failed_response_keeps_final_usage`、`test_provider_timeout_keeps_attempted_response_unknown` | PASS | Task status 与 Usage status 分开；异常后保留 pending 或已取得 Usage。 |
| 主任务事务回滚与新 Thread/后续任务 | `test_new_thread_first_task_and_followup_survive_main_cursor_rollback` | PASS | 两个 Runtime 调用使用 Stub Provider；主 cursor savepoint 回滚后独立台账仍可读。 |
| Thread / Message 删除不级联删除台账 | `test_deleting_thread_does_not_delete_usage_run` | PASS | 先提交 Thread/Message，再删除两者，Run 逻辑 ID 保留。 |
| pending Response 的中断边界 | `test_abrupt_worker_exit_leaves_durable_pending_run_and_response` | PASS（边界模拟） | 先提交 pending 行，再模拟无法执行终态写入。未实际杀死 OS Worker。 |
| Function / Hosted CI / Session / elapsed 聚合 | `test_function_and_hosted_ci_usage_facts_are_aggregated` | PASS（合成响应） | 合成 Provider 结果验证 Function 数、CI 调用数、去重 Session 数、Function 与任务耗时。未启动真实 Hosted CI。 |
| Ledger 失败不得阻断 Runtime | `test_runtime_continues_when_ledger_writer_fails` | PASS | Stub 写入器失败后 Runtime 仍返回结果。 |
| Odoo 用户范围 | `test_ordinary_users_only_read_their_own_usage_rows` | PASS | 两个用户经独立 cursor 验证各自可见范围。 |

## 5. Test Run History（Append-only）

所有目标 Run 使用同一命令族：

```text
docker compose run --rm --no-deps odoo -d odoo18e_llm -u wd_agent --test-enable --test-tags /wd_agent:TestWdAgentUsageLedger --stop-after-init --http-port=8092
```

| Run | 时间（Asia/Shanghai） | 用例数 | 结果 / Exit | 历史事实 |
|---|---|---:|---|---|
| ATR-RUN-001 | 2026-12-14 10:04 | 7 | FAIL / 1 | 2 failures：Odoo Integer 将 NULL 归一为 0，partial 被误标 complete；ACL 验证复用了旧事务快照，看不到独立 cursor 已提交行。保留原始日志。 |
| ATR-RUN-002 | 2026-12-14 10:06 | 7 | PASS / 0 | 加入 `known/complete` 明确标志，并改为新 cursor 验证权限范围；当时 7 个用例通过。 |
| ATR-RUN-003 | 2026-12-14 10:08 | 9 | 结果未确认 | 输出记录了 9 个用例启动，但执行会话未返回可核实的 wrapper exit code，日志也无测试总结；不计作 PASS。原日志保留。 |
| ATR-RUN-004 | 2026-12-14 10:10 | 9 | PASS / 0 | 对未确认运行重新执行，9 个用例启动，无测试失败记录。 |
| ATR-RUN-005 | 2026-12-14 10:11 | 10 | PASS / 0 | 增加 Thread 删除保留用例后重跑。 |
| ATR-RUN-006 | 2026-12-14 10:12 | 11 | PASS / 0 | 增加 Function / Hosted CI / elapsed 正数聚合用例，最终目标套件全部通过。 |

R001 的两项失败已由随后实现/测试修订解决，但历史结果不删除。R003 保持未确认状态，不以之后的通过覆盖。

## 6. Regression Verification

| 保留项 | 结果 | 证据 / 限制 |
|---|---|---|
| Runtime 任务业务状态与 Usage 完整度分离 | PASS | incomplete、failed、timeout 用例。 |
| Ledger 写入失败不提交或阻断业务 Runtime | PASS | 单独 writer-failure 用例；不会 commit Runtime 主 cursor。 |
| Thread/Message 逻辑关联不形成级联删除 | PASS | Thread 删除测试。 |
| 直接 Odoo 用户数据范围 | PASS | 仅自有 Usage 行只读测试；管理员跨用户策略仍待 PD-AUBM-10。 |
| 完整 `wd_agent` 回归 | NOT RUN | CC-AUBM-01 仅授权/要求目标 L1/L2；不在本次扩大范围。 |

## 7. Issues

| ID | 状态 | 描述 |
|---|---|---|
| ATR-ISSUE-001 | Resolved；历史保留 | R001 暴露 ORM Integer NULL/0 歧义；新增 known/complete 标志，R002–R006 覆盖通过。 |
| ATR-ISSUE-002 | Resolved；历史保留 | R001 ACL 测试读到旧 Repeatable Read 快照；验证改用独立 cursor，R002–R006 通过。 |
| ATR-ENV-001 | Open / 非本 CC | 各次 Odoo 启动日志出现既有 `Model column.filter.field.info has no table.` 注册器错误行；目标用例仍执行，R006 wrapper exit 0。未在本 CC 修改其所属模块。 |
| ATR-ENV-002 | Informational | R006 中 Provider `UserError` / `TimeoutError` 错误日志由明确的测试注入，用例验证失败任务保留 Usage；不是未捕获测试失败。 |

## 8. Special Verification

### 8.1 Mock / Stub / Real 分层

- Runtime 调用 Provider 的相关测试使用测试内 `FakeOpenAI` 和合成 Responses 对象；没有向 OpenAI 发送实际请求，没有消耗 Provider Tokens 或产生真实费用。
- Hosted CI 使用合成的 `code_interpreter_call` / container reference，仅验证字段和聚合；没有执行 Hosted CI。
- Worker 终止由“pending 行已经独立提交且未写入终态”的边界模拟；没有终止本地 Odoo OS Worker。
- 测试在共享本地开发数据库 `odoo18e_llm` 执行，目标模块升级为 `wd_agent 18.0.1.0.35`。每轮结束后恢复持久服务；最终 `127.0.0.1:8070/web/login` 返回 HTTP 200。

### 8.2 独立事务与中断边界
- **独立事务边界：** Run/Response 写入关闭自己的 cursor 并提交；集成用例在 Runtime 主 cursor savepoint 回滚后用新 cursor 读回台账。
- **中断恢复语义：** pending Response 在终态更新前已提交，可留待核实；只验证可持久化的中断边界，不报告真实 OS 进程故障演练。
- **隐私：** 台账存逻辑 Thread/Message ID、Usage/状态和 Knowledge Manifest SHA-256；不复制 prompt、Function arguments/results、文件内容或 Manifest 正文。

## 9. Evidence Inventory

| Evidence ID | 位置 | Run |
|---|---|---|
| E-001 | `evidence/ATR-RUN-001-targeted-usage-ledger.log` | ATR-RUN-001（失败历史） |
| E-002 | `evidence/ATR-RUN-002-targeted-usage-ledger.log` | ATR-RUN-002 |
| E-003 | `evidence/ATR-RUN-003-targeted-usage-ledger.log` | ATR-RUN-003（未确认） |
| E-004 | `evidence/ATR-RUN-004-targeted-usage-ledger.log` | ATR-RUN-004 |
| E-005 | `evidence/ATR-RUN-005-targeted-usage-ledger.log` | ATR-RUN-005 |
| E-006 | `evidence/ATR-RUN-006-targeted-usage-ledger.log` | ATR-RUN-006 |
| E-007 | `evidence/ATR-RUN-006-result.txt` | ATR-RUN-006 wrapper exit, test-line count, restored HTTP check |

R006 实现快照文件 SHA-256（对应测试运行时的可识别工作树）：

| 文件 | SHA-256 |
|---|---|
| `wd_agent/__manifest__.py` | `2cd6a488800c0c5ddbc1800b2535934df8204974546735a2d8df3e3a1bd8859e` |
| `wd_agent/models/__init__.py` | `3f90172eb73fdb01a581f8deb4de6f165e8e8d35269a668de5814c5ca812cb3c` |
| `wd_agent/models/usage_ledger.py` | `3126e0d08168d6fab9e37f2577e72b23c9f1e29317cfc2a86ed72092baaefc8c` |
| `wd_agent/models/agent_runtime.py` | `8b264391676894af6e4b5896a9b98d507dc693ab1e7f3190b59d45984e7c8387` |
| `wd_agent/models/runtime_logging.py` | `311e6060b319ac2b846702d9709554e8a9217f8e3f55725f72d5667c808e5257` |
| `wd_agent/security/ir.model.access.csv` | `e952b85c2f28728a855de2c69f1dc884fcb4c06d66b80e7e5d8d9da474a9b450` |
| `wd_agent/security/wd_agent_rules.xml` | `5ade15caff70a495bedf4a319689211dd0f600035cc946614efa0a40276d1498` |
| `wd_agent/tests/__init__.py` | `8489a748937e061e046ebe2c69b0b857acf7fe5e79114f1402f899202ff1108f` |
| `wd_agent/tests/test_usage_ledger.py` | `ad01a94cf1cc3d80e214fb7ee4e7ec614e24e76787426da2494627b05bf02b0b` |

## 10. Handoff to HVR / FR

R006 的 11 个目标测试均通过。用户已接受该结果并批准关闭 CC-AUBM-01；不追加测试、不安排独立 HVR，完整业务 HVR 放在 CC-AUBM-03。此 ATR 只覆盖 CC-AUBM-01 指定的 Usage Ledger 自动化与 ORM/Runtime 集成范围。完整模块回归、真实 Provider/Hosted CI 调用及真实 OS Worker kill 均未执行。

## 附录 C — ATR 维护与证据纪律

- 所有 Run 结果追加保存；R001 的失败与 R003 的未确认状态不删除、不被后续 PASS 覆盖。
- PASS 仅绑定 §9 的实现文件指纹；本次代码和测试文件在 R006 后未变更。
- Stub / 合成结果不计为真实 Provider 或 Hosted CI 验收。
- 未执行的完整模块回归、真实 Provider 调用和 OS Worker kill 保持明确未运行。
