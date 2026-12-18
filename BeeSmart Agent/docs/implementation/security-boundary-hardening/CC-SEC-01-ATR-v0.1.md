# CC-SEC-01 — Automation Test Report

## CC 状态

CC-SEC-01 已于 2026-12-18 通过用户最终验收评审并正式关闭。用户接受 r47 的 **132 tests，0 failed，0 error** 及已批准核心安全边界结果。Security Test Matrix 保持 **40 PASS / 22 PARTIAL / 1 NOT TESTED**；剩余限制转入后续部署及生产验收，不作为本 CC 关闭阻断。本次状态更新未重跑测试、未新增矩阵项，且不构成生产发布批准。

## 测试环境与结果

- Odoo：本项目 Docker Odoo 18 环境；唯一目标数据库 `odoo18e_llm`。
- 测试目标：`wd_agent`、`wd_agent_api_test` 的 `ccsec01` 标签定向用例。无新数据库、无真实 LLM、无生产或 Provider 网络调用。
- 最终命令：

```sh
python3 -m compileall -q 'BeeSmart Agent/wd_agent' 'BeeSmart Agent/wd_agent_api_test' &&
git diff --check &&
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f /private/tmp/cc-sec01-worker-test-override.yaml run --rm --no-deps odoo \
  -c /tmp/odoo-ipcc03-l2.conf -d odoo18e_llm \
  -u wd_agent,wd_agent_api_test --test-enable --test-tags ccsec01 \
  --http-port=18069 --gevent-port=18072 --stop-after-init --log-level=test
```

历史实施基线 r18 为 78 tests、r35 为 88 tests、r39 为 91 tests，均保留其原始结果。最终 r47 在同一既有数据库执行 **132 tests、0 failed、0 error**；模块统计为 `wd_agent: 125`、`wd_agent_api_test: 29`，不将两项相加代替执行器总数。HIST-08 定向 r38 为 1/1 通过。

最新性能数据见 `CC-SEC-01-Performance-Assessment.md`：r39 同 Cursor median 0.408 ms / p95 0.568 ms，Fresh Cursor median 0.809 ms / p95 0.976 ms；另外测量 10、250、2,000 来源行授权清单的空间、SQL 数、CPU、墙钟与内存。均为单次本地样本，不是完整 Runtime 或并发基准。

## 测试覆盖摘要

- Capability 多组/隐含组并集、旧事务撤权后新 Cursor 检查、Object grant 撤销及 Dataset 来源撤权拒绝。
- 新增对已物化结果撤销原生 ACL、撤销受限字段组的拒绝测试；验证空结果仍携带来源清单，并拒绝伪造旧 `allowed_company_ids` 上下文。
- API 默认拒绝、显式授权组并集、隐含组、空组存量记录、Object Access 独立、普通 Odoo 方法不受 API Enabled 影响、旧 Function 再授权检查、契约版本及 Provider uninstall 钩子。
- 新增独立注册 API 的双 Cursor 撤权测试：已打开的 Repeatable Read 事务仍看到其原快照，而 fresh authorization cursor 在授权提交撤销后拒绝调用。测试使用独立唯一 API Code，避免触碰其他测试共享的 API 行。
- 私有 Adapter 的 JSON-RPC `call_kw` 实际拒绝，普通 `search_count` JSON-RPC 可用；Handler/sudo 数据范围及写入保护；参数 Schema 与运行时标量类型拒绝。
- Dataset 来源清单、Many2one 投影、关联 Record Rule 错误上下文、来源撤权、衍生清单、旧清单 fail-closed、Owner/Run/TTL/只读及 Action/RPC 回归。
- Worker 隔离相关自动化：限域结果引用、无应用配置/凭证继承、文件/网络限制、时间与资源参数、现有本地 Worker 执行测试。
- 新增真实 Odoo HttpCase：`/wd_agent/send` 以登录用户会话拒绝伪造用户/公司上下文访问他人 Thread，Runtime 调用数和 Message 数均未增加。
- 新增附件 HTTP/RPC、CSV/XLSX/`export_data` 撤权后的边界验证；Web Image 对无权附件返回通用占位响应（HTTP 200），断言正文和响应内容均不含附件秘密值。
- 新增 Hosted CI Fake Files 上传字节验证（只包含当前 ORM 授权行，撤权后不再上传），以及伪造路径/URL/引用输出不触发 Provider File retrieve 的验证。
- 新增已有 Responses Conversation 撤权复用用例：无 `agent.use` 时在 OpenAI SDK 客户端构造前拒绝。
- 新增两个独立系统开关回归：参数缺失默认关闭、Hosted CI 与 Workspace 独立启用/关闭、系统设置字段仅系统管理员可见、伪造 Function/Provider 入口服务端拒绝、Workspace 关闭后既有 Dataset 读取拒绝。
- 新增历史隔离 Runtime 回归：Thread Owner 保留原有历史查看能力；新任务使用新的 Provider Conversation，旧消息正文/context 与历史附件不自动提交给 Provider，且不调用文件上传。
- 本地 ARM64 Rootless Podman Worker L2 probe 通过：真实 Worker image UID 65532；synthetic Dataset RPC 读写成功；network blocked、只读根文件系统、无额外 capability，cgroup `memory.max=268435456`、`cpu.max=50000 100000`、`pids.max=32`。r35 又通过真实 Odoo Run→Fake Responses→本地 Rootless Worker 的完整端到端安全测试，拒绝另一 Owner Dataset 引用并创建隔离结果；未调用真实 LLM。

## 历史失败及限制

开发期间保留了多次失败的测试输出。失败原因包括：TransactionCase 未提交 fixture 对独立 Cursor 不可见、测试夹具对旧数据库 `res_company` 非空遗留列和受限字段版本假设不符、一次旧测试容器占用导致的锁超时，以及 r4 临时用例改写共享 API 行后引发的 4 个 Repeatable Read serialization errors。r4 问题通过给双 Cursor 用例使用唯一注册 API 夹具消除；此前 r5 的 72/72 结果保留为历史执行，不覆盖历史失败记录。测试适配为仅在 Odoo test mode 中复用当前事务夹具；撤权用例显式 `_force_fresh=True` 验证新 Cursor 授权路径。

后续定向增加了 HTTP、附件、Export 与 Hosted CI Stub 测试。r9 初始导出 fixture owner 不匹配、r12 揭示 `_export_records()` 未初始化 `access` 的 `NameError` 及错误断言、r14 对 `/web/image` 占位响应的错误预期、r16 不存在 XML ID 的 fixture 均作为历史失败保留；相应最小修复后 r13、r15、r17 通过。r18 的 78/78 为历史验证。当前补充运行及具体状态如下：

| Run | 实际内容 | 结果 | 归档文件 |
|---|---|---|---|
| r28 | 两个 Odoo HTTP Worker Object Access 撤权前后实际请求 | 30/30 许可；撤权提交后 40/40 拒绝，0 token 泄露 | `evidence/2026-12-17/ATR-RUN-r28-multiworker-*.log` |
| r35 | 完整 CC-SEC-01 定向模块；含多 Worker 之外的 L1/L2 与 Worker Run E2E | 88 tests，0 failed、0 error | `evidence/2026-12-17/ATR-RUN-r35-ccsec01-modules.log` |
| r36 | 初次 HIST-08 Runtime 测试，之后中断 | 中断，退出码 130；不计 PASS | `evidence/2026-12-17/ATR-RUN-r36-ccsec01-hist08.log` |
| r37 | HIST-08 重跑尝试，受 r36 测试容器遗留锁影响 | SQL lock timeout；不是通过证据。已停止本轮自有容器 | `evidence/2026-12-17/ATR-RUN-r37-hist08-targeted.log` |
| r38 | Fake Responses 经 Runtime 返回普通文本中的 URL/Action 路径字符串 | 1 test，0 failed、0 error；`action_url=None`，无 Action/Dataset 变化 | `evidence/2026-12-17/ATR-RUN-r38-hist08-targeted.log` |
| r39 | 完整定向模块回归；新增来源授权撤销后的历史正文行为确认、Worker 分页前 Header 过期拒绝 | 91 tests，0 failed、0 error；合计日志中两项新增测试通过，过期 Worker 页返回 `result_unavailable` 且 0 行 | `evidence/2026-12-17/ATR-RUN-r39-ccsec01-worker-expiry-history.log` |
| r40-r44 | 最终收敛期间的新增测试接线与断言调试 | 失败结果均保留且不计 PASS；分别发现标签阶段、独立 Cursor 夹具和测试断言问题 | `evidence/2026-12-18/ATR-RUN-r40…r44-ccsec01-final.log` |
| r45 | 阶段性完整定向模块回归；含两个独立开关、历史 Provider 输入隔离、关闭后旧 Dataset 拒绝 | 132 tests，0 failed、0 error；后续又补强 WS-13 授权后撤权断言 | `evidence/2026-12-18/ATR-RUN-r45-ccsec01-final.log` |
| r46 | WS-13 首次授权读取正向断言补充 | 1 failed，原因是测试数据值为空；不是安全实现失败，不计 PASS，修正为断言授权读取成功 | `evidence/2026-12-18/ATR-RUN-r46-ccsec01-final.log` |
| r47 | 最终定向模块回归；含 WS-13 同事务授权后撤权复读、两个独立开关、历史 Provider 输入隔离 | **132 tests，0 failed、0 error**；`wd_agent: 125`、`wd_agent_api_test: 29` 为模块统计，不相加 | `evidence/2026-12-18/ATR-RUN-r47-ccsec01-final.log` |

r31-r33 有效退出但 0 个测试开始，r34 的 `--test-file` 入口绕过模块测试生命周期并产生测试隔离相关失败，均保存日志且不计 PASS。Usage Ledger 中保留本轮 Fake Responses 测试留下的合成运行行（模型为 `ccsec01-fake-model`/`ccsec01-fake-wait-model`），包括 r36 中断后 `running`、r38 完成及 r39 对应测试运行；它们不代表真实 Provider 使用量或费用。因 Usage 是持久台账，不删除、不伪造实际状态。

模块升级时日志仍出现开发数据库已有的 `Model column.filter.field.info has no table` 诊断；Odoo 随后完成 Registry 加载与全部 78 项测试。API 测试故意触发重复 API Code 的唯一约束，断言捕获 `IntegrityError`，这条 ERROR 日志是预期拒绝，不计为测试错误。全量产品测试中的既有失败不在本次运行；本报告不把它们归为 CC-SEC-01 通过或失败。r18 原始输出位于 `/private/tmp/cc-sec01-final-test-r18.log`，为临时文件；本报告记录关键摘要，未把临时环境日志伪称为持久归档。

## 不能据此宣称通过的事项

自动化通过不等价于契约全矩阵通过。r28 只验证两个 Worker 的 Object Access 撤权；API/Capability 双 Worker 生命周期仍未通过。Provider install/uninstall/reinstall/restart 收敛、Responses 等待期间其他授权类型、Hosted CI 全部旧 File/Container 路径及全部 Action/Export 入口仍有矩阵 PARTIAL/NOT TESTED。历史所有者访问按产品决策保持，不以来源 ACL 撤销追溯隐藏。Dataset 10/250/2,000 行资源样本已有测量，但只是一种数据/环境。最新逐 ID 状态为 **40 PASS / 22 PARTIAL / 1 NOT TESTED**，见 Security Test Matrix；正式关闭决议和范围限制见 Final Acceptance Report。

## 原始日志归档

所有 r28、r30-r39 原始测试及 HTTP/Worker 日志保存在 `evidence/2026-12-17/`；最终收敛 r40-r47 日志保存在 `evidence/2026-12-18/`。r18 临时日志仍是历史引用，不冒充已归档文件；其摘要由本 ATR 保留。r31-r34、r36-r37 及 r40-r44、r46 的失败/无测试/中断日志均未删除，也未计为 PASS。
