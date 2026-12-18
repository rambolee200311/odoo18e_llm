# CC-SEC-01 — Implementation History Report

| 项目 | 内容 |
|---|---|
| 契约 | CC-SEC-01 v0.2（用户批准并冻结） |
| 实施基线 | `wd_agent` 18.0.1.0.49 |
| 环境 | 本地 Docker Odoo，数据库 `odoo18e_llm`；未新建数据库 |
| 状态 | **CLOSED**；用户已通过最终验收评审，正式关闭 CC-SEC-01。剩余矩阵状态纳入后续部署及生产验收，不构成生产发布批准 |

## 实施摘要

按 SB-01/02/03 范围复用现有能力完成下列改动，没有重构 CC-01/02、修改 Odoo 核心或调用真实模型。

1. **Business API 授权**：在 `wd.agent.api.access` 增加管理员维护的授权组和已批准安全契约版本；注册表描述符保持可信静态来源。空授权组默认拒绝，用户多组/隐含组按并集判断，已存在的旧 Function 在 Dispatch 时重新检查。API 授权与 Object CRUD grant 分离。Provider 卸载钩子会禁用其 API、清空授权组及契约批准；重装需要重新授权。关键实现见 `wd_agent/models/business_api_access.py`、`business_api_registry.py` 和 `wd_agent_api_test/__init__.py`。
2. **RPC 与普通业务入口**：Model Method 注册只接受固定 `_agent_api_*` 私有 Adapter；测试确认通用 Odoo JSON-RPC `call_kw` 拒绝私有 Adapter，普通公开 Odoo 方法仍可经通用入口使用。实现依据 `business_api_registry.py`，测试为 `wd_agent_api_test/tests/test_business_api_access.py::TestBusinessAPIPrivateAdapterHttp`。
3. **参数校验**：注册和 Dispatcher 仅接受已完整校验的对象加标量 Schema；拒绝未支持嵌套类型、缺失/额外参数、类型伪造、bool 冒充数字及非有限数值。拒绝发生在 Handler 前。
4. **Dataset 持续授权**：Header 保存受保护的来源清单，记录源模型/记录、字段路径、关联记录及公司范围；派生 Dataset 继承祖先来源。读取前以当前 Odoo 用户 ORM 重新核实 Agent Capability、Object Access、ACL/字段/Record Rule 和公司范围。缺失、畸形或未知版本清单 fail-closed。相关实现见 `result_set.py`、`agent_access.py`、`agent_runtime.py`、`local_script_executor.py`。
5. **长事务撤权**：对授权判断使用新 Odoo Cursor，避免 REPEATABLE READ 旧快照继续授权。Dataset 输出、相关模型/字段、筛选/排序路径和准确返回记录 ID 在输出前复核；导出在调用 Provider 文件上传前再次检查。实现见 `agent_access.py::_run_fresh_authorization_check`、`agent_runtime.py::_search_records`、`_export_records`、`result_set.py::_check_source_authorization`。
6. **边界回归补充**：新增 `/wd_agent/send` 身份伪造、历史附件跨用户 HTTP/RPC、Dataset CSV/XLSX/`export_data` 撤权、Hosted CI 上传内容/输出引用以及历史 Conversation 继续执行拒绝测试。导出用例发现 `_export_records()` 在 fresh-check 调用路径使用了未初始化的 `access` 变量；已在模型解析后绑定当前环境的 `wd.agent.access`，不改变权限判定策略。
7. **Local Worker 验证**：除既有本地隔离 Podman probe（UID 65532、限域 Dataset、网络阻断及资源参数）外，r35 完成从真实 Odoo `run_turn` 经 Fake Responses 调用本地 Rootless Podman Worker 的端到端测试。Worker 可读取授权的当前 Run Dataset、拒绝另一 Owner 的引用并输出隔离 Dataset；全程未调用真实 LLM。

## 数据与迁移

- 没有更改普通 Odoo ACL、Record Rules、用户组成员、Agent Object Access 或业务数据。
- 大部分安全测试使用事务夹具；撤权用例使用独立 Cursor，并恢复原 grant 或清理唯一测试 API 行。r18 的 78/78（0 failed、0 error）作为历史基线保留。后续 r35 在同一数据库运行本轮完整定向模块测试，执行器汇总 88 tests、0 failed、0 error；r38 对 HIST-08 新增 Runtime 边界测试 1/1 通过。测试容器结束后本地 8070 返回 HTTP 200。
- 两个精确 Fake Responses Runtime run 的 Usage Ledger 记录因账本持久化语义被保留：r36 中断 run `3abd9d7854c44900942c1c30a930e2c8` 状态为 `running`，r38 run `1edaf24b865641d1b8e469755af72f00` 为 `completed`；均使用 `ccsec01-fake-model`，不是真实 Provider 用量或费用。r36 的中断和 r38 的完成证据分别见持久化原始日志。
- 旧 Dataset 没有合法来源清单时拒绝读取并保留至原 TTL 清理；不猜测或补造历史来源。
- 旧 API Access 不自动添加 `base.group_user`。API Enabled 本身不授予调用权。
- CC-01/02 的权限解析、Owner/Run/TTL、只读及动态视图能力作为既有依赖回归，不重开对应 CC。

## 已知范围限制

新增验证后仍未闭合的事项包括历史消息快照及所有者撤权文件路径、Workspace 文件路径、Provider install/uninstall/reinstall/restart 多 Worker 收敛、请求内授权缓存边界，以及 Workspace/Hosted CI 独立关闭机制。双 Odoo Worker 的 Object Access 撤权与 Local Worker Run→Worker 链路已有直接证据，但不能替代 API/Capability 双 Worker 生命周期覆盖。逐项状态及独立禁用缺口见 Security Test Matrix 和 Deployment Configuration。

## 截至 r39 的实施记录

本节和上方初始状态记录 r39 及更早阶段当时的范围、矩阵状态和待决事项；它们已由下方 2026-12-18 的最终收敛补充覆盖。

- r28：两个真实 Odoo HTTP Worker（PID 9、10）共处理撤权前 30/30 次许可读取；授权撤销提交后处理 40/40 次拒绝，无合成 token 泄露。该结果仅证明 Object Access，API/Capability 多 Worker 仍未测。
- r35：定向模块执行 88 tests、0 failed、0 error；包括 Local Worker Odoo Run E2E、公司成员撤销后的 Dataset 撤权、API 授权在途语义及 Responses 等待期间撤销 `agent.use` 后拒绝 Function。
- r35 性能用例测量 10/250/2,000 来源行的清单存储、查询数、墙钟/CPU/Python 峰值，详见 Performance Assessment；仅单次本地样本，不作并发或生产性能结论。
- 为阻断旧 Conversation 中伪造/历史 Container citation 触发 Provider File retrieve，Runtime 输出读取限制在当前 Run 实际生成的 Container ID；针对性回归在 r35 通过。HIST-07 仍为 PARTIAL，因为来源撤权/Run 过期到附件交付未完整验证。
- r39 对 Worker Page 过期检查发现：Worker 可持有执行开始时有效的 Header；旧代码在分页时重查来源授权但未重查 Header Owner/Run/TTL。已在 `_dataset_page()` 每次页面 IPC 前用当前 Odoo 用户和原 Run key 重新解析 Header，随后再执行来源授权检查；TTL 过期、Owner 或 Run 范围失效时不返回行。新增 `test_worker_page_rejects_header_expired_after_worker_resolution` 验证过期页返回 `result_unavailable`、0 行，并保留 `resource_expired` 权限上下文。此缺口属于 WI-08 范围的最小修复。
- r39 新增历史数据行为确认：来源 Object Read 撤销后，现存 Dataset 被拒绝，但 Thread Owner 仍能通过消息 ORM 读取既往已交付的正文与 context snapshot 值。现有契约未定义对 Owner 撤销来源权限后的历史文本回溯隐藏/清除；由于历史内容已交付且用户此前可见，当前记录为 PARTIAL 并提交产品决策，不擅自删除对话或改写历史。
- r39 完整定向模块执行器汇总 **91 tests，0 failed、0 error**；含上述两项新增测试。运行与性能日志见 `evidence/2026-12-17/ATR-RUN-r39-ccsec01-worker-expiry-history.log`。本轮最终矩阵更新为 **37 PASS / 24 PARTIAL / 2 NOT TESTED**。
- r36 中断、r37 锁超时及有效的 r38 HIST-08 运行原始日志均保存于 `evidence/2026-12-17/`；r31-r33 的零测试运行和 r34 的错误测试入口也保留，但不计 PASS。证据清单见 `CC-SEC-01-ATR-v0.1.md`。
- r39 另在 Usage Ledger 留下 `ccsec01-fake-model` / `ccsec01-fake-wait-model` 合成 run，原始状态保持持久化；它们不是真实 Provider 使用量或费用，不删除。
- 当前矩阵合计 **37 PASS / 24 PARTIAL / 2 NOT TESTED（63 项）**。Hosted CI 与 Workspace 缺少独立服务端禁用机制，按冻结契约提交最小范围服务端控制方案并等待批准；本轮未实施开关。

## 最终收敛补充（2026-12-18）

- 按用户明确的历史决策，不撤回合法交付的历史消息或附件，不动态脱敏或清理。`run_turn()` 每次新任务创建新 Provider Conversation，并只读取当前用户消息的附件；Thread 原有消息/附件的 Odoo 查看权限未改动。旧 Provider Conversation 不进行删除，也不对远端留存作推断。
- 在既有 `res.config.settings` 增加 Hosted CI 与 Local Data Workspace 两个 `base.group_system` 布尔开关，对应系统参数 `wd_agent.hosted_ci_runtime_enabled`、`wd_agent.local_data_workspace_enabled`，默认关闭。Runtime 工具暴露/派发、Responses/文件传输、Workspace Dataset 读取和 Worker 执行复用现有服务端出口校验。
- 新增独立开关组合与缺省关闭测试、无授权 Function Dispatch/Responses/文件入口拒绝测试、普通用户不可见系统设置字段测试，以及关闭 Workspace 后既有 Dataset 读取拒绝测试。
- 本轮将旧 Provider Conversation 复用测试更新为新任务 Conversation 隔离测试，保留同一 Run 内 Function continuation 复用；新增历史旧附件不会被新任务自动上传的 Runtime 回归。
- r40-r44 和 r46 的测试调试失败日志均保留且不计通过；r45 是阶段性通过。r47 最终在本地 Docker `odoo18e_llm` 运行 **132 tests，0 failed，0 error**；`wd_agent: 125`、`wd_agent_api_test: 29` 为模块统计，不相加冒充总数。日志见 `evidence/2026-12-18/ATR-RUN-r47-ccsec01-final.log`。`compileall` 与 `git diff --check` 通过；测试后常驻 Odoo 已恢复。
- 复核历史矩阵：HIST-03、HIST-06 按已批准产品决策及新任务隔离证据升为 PASS；WS-13 由既有来源撤权/Owner/Run/TTL 逐次授权出口与新增关闭开关回归覆盖，不再列为未测。矩阵为 **40 PASS / 22 PARTIAL / 1 NOT TESTED**。PATH-10 的实际安装卸载重装/重启多 Worker 生命周期仍 NOT TESTED；外部 Provider 远端留存及更广生命周期组合仍 PARTIAL，不纳入此次最小边界的关闭阻断。
- 用户最终评审接受 r47 的 132 项自动化测试结果及已批准核心安全边界，并正式关闭 CC-SEC-01。Security Test Matrix 保持 **40 PASS / 22 PARTIAL / 1 NOT TESTED** 原状；剩余限制转入后续部署及生产验收跟踪，不作为本 CC 阻断。
- 关闭决议、范围和非生产批准声明见 `CC-SEC-01-Final-Acceptance-Report.md`。未访问生产、未调用真实 LLM、未新建数据库、未修改 IFMM 业务模块或 Agent 通用授权架构。
