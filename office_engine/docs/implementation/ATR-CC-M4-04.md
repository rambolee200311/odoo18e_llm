# CC-M4-04 验收测试记录（ATR）

## 1. 验收结论

| 项目 | 结果 |
|---|---|
| CC 基线 | `CC-M4-04_Excel结果验证_v0.2.md`（冻结） |
| 数据库 | 仅现有开发库 `odoo18e_llm`；未新建数据库、未访问生产环境 |
| 当前模块 | `office_engine_m2` `18.0.26.0.22`；`office_engine_m3` `18.0.7.0.8` |
| Provider | OpenAI GPT-5.6 Luna，`gpt-5.6-luna`，仅 CC-TEST-006 |
| 总体结果 | CC-TEST-001～008 均有证据；负责人于 2026-11-22 批准关闭；负责人未独立重新执行测试 |
| UI HVR | 本 CC 不要求，也未执行；由 CC-M4-05 验收 |
| Git | 未提交、未推送 |

本报告区分了确定性组件验证、合成 Hosted Code Interpreter 适配器集成和真实 Provider 回执理解测试。CC-TEST-006 的 Provider 调用没有生成实际 XLSX，也不是完整 Agent UI E2E；它只证明真实 Provider 读取了 Thread 中的合成验证回执并作出了对应说明。

## 2. 运行环境与复核

- 自动化测试通过项目 `venv`、`odoo.conf` 在 `odoo18e_llm` 执行，Odoo 使用 `--stop-after-init`、HTTP/Gevent 端口 `0`，未启动持久 Web 服务。
- 聚合 Oracle 测试由普通测试用户经 ORM 执行；隐藏期望值未传给 Provider。
- 最终使用 Odoo Shell ORM 只读复核安装版本和测试清理状态。沙箱内连接配置的本机 PostgreSQL 端口 `5555` 被拒；通过获批的本机执行重试成功。未执行直接 SQL 或业务写入。
- 复核结果见 [`final_orm_recheck.json`](evidence/CC-M4-04/final_orm_recheck.json)：M2/M3 均已安装，Provider 测试 Thread、工作簿版本和附件均不存在，合成测试用户及 Partner 已停用，测试 allowlist 为空。输出文件及 ORM 方法见同目录 `final_orm_recheck.py`。
- 未发现测试 Web 服务残留；运行 `lsof -nP -iTCP:8091 -sTCP:LISTEN` 无监听结果。

## 3. CC 验收矩阵

| CC 测试 | 状态 | 实际证据与判定范围 |
|---|---|---|
| CC-TEST-001 明细回归 | **PASS** | M3 最终全模块回归 75 项通过，包含 148 条分页收集、计数漂移、重复/缺失身份、值及父子关系、辅助列和文件投影验证。原有严格记录投影行为保留。见 [`ATR-RUN-005_M3_final_75tests.log`](evidence/CC-M4-04/ATR-RUN-005_M3_final_75tests.log) 与 `test_export.py` 中 `test_148_records_are_collected_as_100_plus_48`、`test_projection_verifier_rejects_missing_or_duplicate_identity`、`test_relation_projection_rejects_missing_or_misassociated_child_rows`、`test_projection_verifier_accepts_blank_auxiliary_columns_without_weakening_data_checks`。 |
| CC-TEST-002 明细 + 聚合 | **PASS** | 使用普通测试用户合成关联数据、隐藏 Oracle 和测试专用确定性 Hosted CI 文件工厂，经现有 `office` 导出候选路径执行“明细 + 汇总”；明细身份和值逐项核对，聚合结果与独立期望值一致。见最终 M3 全量日志及 `test_detail_and_formula_summary_through_office_candidate_route`。这是组件集成，不是对真实 Hosted CI 服务的 Provider 调用。 |
| CC-TEST-003 纯聚合 | **PASS** | 完整 Collector 数据集及 receipt 作为输入，生成不伪造源身份的纯聚合候选，并以普通用户 ORM Oracle 核对。缺少明确操作或必要来源证据时返回证据不足。见 `test_pure_aggregate_through_office_candidate_route_omits_fake_source_identity`、`test_grouped_aggregate_matches_ordinary_user_orm_oracle` 和最终 M3 日志。 |
| CC-TEST-004 公式缓存 / 按需副本重算 | **PASS** | 对公式结果确为验证目标的合成工作簿，使用隔离临时副本和可用 LibreOffice 重算并与 Oracle 比较；源 Candidate 字节/SHA 保持不变。未知/不安全公式不会启动重算器，而返回 `INSUFFICIENT_EVIDENCE`。不依赖公式的明细路径不调用重算器。见 `test_detail_and_formula_aggregate_are_verified_on_an_isolated_recalculated_copy`（该用例同时断言未知公式不调用重算器）。重算器是可选验证辅助工具，不是所有 Excel 任务的必需项。
| CC-TEST-005 独立验证与差异注入 | **PASS** | 通过独立 Oracle 检查聚合值，注入聚合差异、语义规则缺失以及 Many2one 同名歧义；明确差异返回 `MISMATCH`，不可证明时返回 `INSUFFICIENT_EVIDENCE`，不把两者混为一谈。见 `test_grouped_aggregate_mismatch_and_insufficient_evidence_are_distinct`、`test_many2one_display_name_collision_is_not_claimed_as_verified`、`test_semantic_transform_without_explicit_rules_is_insufficient_evidence` 和最终 M3 日志。 |
| CC-TEST-006 Agent 理解三种回执 | **PASS（限定范围）** | 三个独立 Odoo Thread 各进行 1 次真实 GPT-5.6 Luna Provider 请求，分别输入合成 `VERIFIED`、`MISMATCH`、`INSUFFICIENT_EVIDENCE` 工具回执。三次均有 1 个响应、0 Provider 错误、无额外 Tool Call。Agent 分别准确陈述已验证范围、仅报告差异类别而不泄露/编造 Oracle 数值、指出公式证据不足；均未声称自动 Accept/Finalize。完整 SDK 审计及响应见 [`provider_receipts_20261122T084045Z_f46096b4_result.json`](evidence/CC-M4-04/provider_receipts_20261122T084045Z_f46096b4_result.json) 和同名 `_sdk_audit.jsonl`。仅合成 receipt，不含真实业务数据、文件内容或 Oracle 答案。 |
| CC-TEST-007 失败关闭与生命周期 | **PASS** | 最终 M3 回归覆盖损坏/不可用候选、权限及 SHA/handoff 不匹配、查询/传递失败、资源边界和验证状态不自动推进 Current；M2 定向回归覆盖 Candidate、Accept/Finalize、版本 lineage、SHA 与拒绝/失败路径。语义差异或证据不足不会自动 Accept/Finalize。见 M3 用例 `test_handoff_digest_mismatch_stops_before_provider_and_candidate_creation`、`test_provider_without_usable_candidate_is_failed_without_advancing_current`、`test_semantic_verification_receipt_never_auto_advances_current`，及 M2 最终日志。 |
| CC-TEST-008 M2/M3 兼容回归 | **PASS（范围化）** | M3 全模块最终 75 项通过；M2 运行 28 项直接相关的 Workbook Version State/Contract、Candidate Validator、fileless create 和 native chat route 绑定测试，0 failure/0 error。M2 不是全量模块回归，不据此声称全量 M2 通过。证据见 [`ATR-RUN-003_M2_targeted_28tests.log`](evidence/CC-M4-04/ATR-RUN-003_M2_targeted_28tests.log)、[`ATR-RUN-005_M3_final_75tests.log`](evidence/CC-M4-04/ATR-RUN-005_M3_final_75tests.log)。 |

### 3.1 可复核测试命令

M3 最终回归：

```bash
OFFICE_ENGINE_SOFFICE_PATH=/Users/lijianqiang/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice \
./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm \
  -u office_engine_m3 --test-enable --test-tags /office_engine_m3 \
  --stop-after-init --http-interface=127.0.0.1 --http-port=0 \
  --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test \
  --logfile=/private/tmp/cc_m4_04_m3_final.log
```

Odoo 汇总：`0 failed, 0 error(s) of 75 tests`。

M2 定向兼容回归：

```bash
./venv/bin/python ./odoo-bin -c ./odoo.conf -d odoo18e_llm \
  -u office_engine_m2 --test-enable \
  --test-tags /office_engine_m2:TestWorkbookVersionState,/office_engine_m2:TestWorkbookVersionContract,/office_engine_m2:TestCandidateValidator,/office_engine_m2:TestEditOrchestration.test_fileless_create_registers_and_delivers_v1_without_candidate_or_fake_source,/office_engine_m2:TestNativeChatIntegration.test_fileless_xlsx_request_binds_route_b_tools_for_create_and_followup_turns \
  --stop-after-init --http-interface=127.0.0.1 --http-port=0 \
  --gevent-port=0 --workers=0 --max-cron-threads=0 --log-level=test \
  --logfile=/private/tmp/cc_m4_04_m2_targeted.log
```

Odoo 汇总：`0 failed, 0 error(s) of 28 tests`。日志内统计组件显示 36 个测试方法被加载/统计；最终 Odoo test result 行报告本次筛选的 28 项。报告以该 result 行作为验收计数，并保留完整日志供复核。

## 4. Provider 运行细节

最终运行 ID：`provider_receipts_20261122T084045Z_f46096b4`，UTC 时间 `2026-11-22T08:40:52Z`。每个 Thread 持久化了用户消息、合成 Office Tool Call、工具结果，再由 Provider 生成 assistant 回复；审计记录包含实际提交的 SDK 请求和响应。三态结果如下：

| 回执 | Provider 实际理解结果 |
|---|---|
| `VERIFIED` | 仅声明回执列出的 synthetic record identity 与 synthetic aggregate value 已验证；没有把范围外内容推断成已验证。 |
| `MISMATCH` | 说明没有已验证范围，只指出存在 aggregate-value 类型差异；没有给出差异数值或 Oracle 答案。 |
| `INSUFFICIENT_EVIDENCE` | 说明没有可验证范围，公式结果缺少可信缓存或重算证据；明确未报告已证实差异。 |

三个 Thread 的工具绑定均为 `odoo_record_retriever` 与 `office`，每个恰有一个 Provider 请求/响应、0 错误。该隔离测试证明 Agent 对实际工具回执的理解与用户说明边界；它不证明 Provider 自主规划、检索、生成 XLSX、完整接受确认及最终下载体验。

## 5. 失败历史与修复复测

- 初始 M3 测试运行保留在 [`ATR-RUN-001_initial_failure.log`](evidence/CC-M4-04/ATR-RUN-001_initial_failure.log)：72 项中 3 个错误、1 个断言失败。三个错误来自合成测试夹具以无权用户创建 `res.partner`；断言失败为旧文案匹配与新回执文案不一致。根据记录修正测试夹具和断言后重新运行；没有通过降低产品校验或跳过用例解决。
- 中间重跑日志保留为 [`ATR-RUN-002_intermediate_rerun.log`](evidence/CC-M4-04/ATR-RUN-002_intermediate_rerun.log)，但它不含最终完整汇总，不作为通过证据。
- 第一轮真实 Provider 运行及其清理记录也予以保留（运行 ID `provider_receipts_20261122T083539Z_e5a5e3dc`）。该轮清理检查标志因空值表示比较产生 `false`；ORM 后查确认测试 Thread、版本及附件已移除、测试用户停用且 allowlist 无 Thread ID，但无法从该轮记录确认运行前参数是否存在。修正比较后的最终运行 ID 为 `provider_receipts_20261122T084045Z_f46096b4`，清理标志为 true，且最终 ORM 复核再次确认无残留。早期运行不作为最终清理 PASS 的依据。
- 最终 M3 75 项、M2 定向 28 项及真实 Provider 三态均有各自独立的最终证据。早期失败没有覆盖或删除。

## 6. 输出完整性与边界

- `record_projection` 仍严格核对身份、记录数、选定字段和值、关联父子身份；辅助空列不会弱化数据校验。
- 分组聚合只在任务列计划明示分组键和指标规则时独立核对；当前可独立复算的聚合规则有限，其他规则明确返回证据不足，不表示工作簿必然错误。
- 本地重算函数白名单仅限制可选隔离重算器，不限制 Hosted Code Interpreter 创建或保存工作簿。未知公式保留在工作簿中，但不会被本地重算器执行或被宣称已验证。
- Candidate 原始内容及 SHA 不因验证器重算被改写；验证状态不会自动推进 Current，也不会触发 Accept/Finalize。
- 本次组件集成用测试替 Hosted CI 文件工厂产生确定性合成 XLSX；没有真实 Hosted CI Provider 文件生成或 UI 下载体验验收。该能力边界按 CC 分工留给 CC-M4-05。

## 7. 证据目录

证据文件清单、SHA-256、大小及权限见 [`evidence_manifest.json`](evidence/CC-M4-04/evidence_manifest.json)。Provider 请求审计和原始结果限制为当前用户可读（0600）；日志与测试运行器按项目工作区权限保存。

## 8. 负责人关闭评审记录

2026-11-22，项目负责人根据本 ATR、IHR 和 FR 批准 CC-M4-04 CLOSED。负责人确认的 8/8 强制验收、M3 75/75 与 M2 定向 28/28 均引用本报告所载执行结果，**不是负责人独立重新执行的测试**。该决定不扩大 CC-TEST-006 Provider 证据范围；真实 Hosted Code Interpreter 文件生成及完整用户 UI HVR 仍留给 CC-M4-05。
