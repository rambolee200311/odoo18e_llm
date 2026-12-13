# CC-04 历史全量回归失败分类

日期：2026-12-12  
历史基线：CC-03 `/wd_agent` 104 项，**4 failed、17 errors**。原始日志保留于 [Full-Wd-Agent-Regression-After-Cleanup.log](../../archive/implementation/IP-CC-03-Security-Integration/evidence/Full-Wd-Agent-Regression-After-Cleanup.log)。本次不重跑全量套件。

## 已分类结果

| 历史项目 | 原始/复现证据 | 分类 | CC-04 处理 |
|---|---|---|---|
| `TestWdAgentKnowledgeCatalog.test_static_migration_is_exact_idempotent_and_reports_conflicts` | 本次按契约定向复现一次，退出码 1；日志为 `imported=0, skipped=6, conflicts=5`，断言期望 imported+skipped 为 11，实际 6 | 既有测试数据库内容与静态知识迁移夹具/预存 catalog 状态冲突；非 Access Control 回归 | 保留原失败与单测复现日志；不修改知识记录、Mapping、Skill、Migration 或断言 |
| `TestWdAgentLocalScriptExecutor` 两项 FAIL、两项 ERROR | 历史 Trace 返回 `script_sandbox_unavailable`，缺少预载 Linux Worker image 配置/本机嵌套 Worker 环境；独立 Ubuntu Worker L2 已另有通过证据 | 本机 Docker/Worker 配置环境限制 | 不改本机产品沙箱适配；PVT-08 仍按 CC-04 Linux 测试环境执行并独立验收 |
| Dataset / Result Projection / View tests 共 15 项 ERROR | 原始 SQL 明确为 `res_partner.autopost_bills` 非空约束失败；当前 Registry 无对应字段 | 测试数据库 Schema 与当前 Odoo Registry 不一致，导致测试夹具创建联系人失败 | 不更改业务 Schema 或生产模型；留存历史错误 |
| `TestWdAgentRuntimeKnowledge.test_same_run_function_call_continuation_reuses_exact_instructions` 一项 FAIL | Trace 仅证明 `events` 缺少 `function_call_completed`；伪 Responses 的 `describe_model` 路径未产生预期事件。该 Runtime/Knowledge 测试并非本次授权路径变更 | 既有 Runtime 测试断言/调用事件不匹配；具体因果仍证据不足 | 归类为未决的非 CC 缺陷/测试行为，不据此归咎模型或安全改动；不修改 Runtime |
| `wd_agent_access_model_id_unique` 唯一键冲突日志 | 原始测试 `test_inactive_grant_denies_and_is_not_replaced_by_a_second_row` 明确用 `assertRaises(IntegrityError)` 包围重复创建；用例未失败 | 预期的负向唯一约束探针，不计入 4 failed / 17 errors | 记录为成功验证，不作缺陷处理 |

## 数量核对

- 4 项 FAIL：知识迁移夹具/内容预期 1 项；本机 Worker 环境 2 项；既有 Runtime/Knowledge continuation 测试 1 项。
- 17 项 ERROR：Worker image/config 2 项；数据库 `autopost_bills` Registry/Schema 偏差导致 Dataset/Projection/Result/View fixtures 15 项。
- 安全授权重复键冲突为被测试捕获的预期异常，并非额外用例失败。

总量仍与历史 Odoo 汇总 **4 failed、17 error(s) of 104 tests** 一致。本次新版 Business API 定向套件另外 **0 failed、0 error(s) of 14 tests**；定向 PASS 不覆盖历史全量结果。未发现历史失败与当前授权路径分离变更存在因果关系；没有为追求全量绿色扩大范围。
