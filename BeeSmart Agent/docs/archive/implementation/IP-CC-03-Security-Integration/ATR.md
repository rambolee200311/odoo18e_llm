# IP-CC-03 Security Integration — Acceptance and Test Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-03 Security Integration v1.0；SRS-Agent-Access-Control v1.2；TDD v1.1；Implementation Plan v1.1 |
| 模块版本 | `wd_agent 18.0.1.0.33` |
| 环境 | Docker Odoo 18 CE、Python 3.11、本地非生产 `odoo18e_llm`、UI `127.0.0.1:8070` |
| 日期 | 2026-12-11 |
| L1 | PASS：最终 7 项定向安全测试无失败/错误，退出码 0 |
| L2 | PASS：真实 Odoo UI/RPC、安全访问及清理验证完成 |
| L4 | PENDING：跨 worker 验证留 IP-CC-04 |
| CC 状态 | 提交用户验收；尚未正式关闭 |

## 验收矩阵

| 验收内容 | 结果 | 实际证据 |
|---|---|---|
| Agent 授权与用户 ACL/Record Rules 交集；禁止 Agent grant 时拒绝 | PASS | `test_runtime_model_read_requires_both_agent_and_odoo_permissions`；最终定向日志 |
| 关系字段投影、View 相关模型授权 | PASS | `test_local_projection_checks_related_record_rules_before_display_name`、`test_model_view_checks_related_model_grant` |
| Odoo 18 Record Rule 与原生 Web Model 关系行为 | PASS（本次测试数据/规则范围） | `test_odoo_native_relation_domain_filters_but_read_and_group_can_disclose`；`Source-Behavior-Probe.md` |
| Context 删除后通过同源 Action Referer 定位服务端资源；旧 Action 撤权后拒绝 | PASS | HttpCase `test_context_removed_agent_action_referer_and_manual_rpc_boundary`；真实 UI Context 删除及撤权截图 |
| 无 Context 且无 Referer 的普通 Odoo RPC边界 | PASS | HttpCase 验证无定位信息时按当前用户原生 Odoo 权限处理；真实 Odoo Contacts Action 在 Agent deny 时可打开 |
| 标准 Export 对话框及 Odoo 元数据读取 | PASS | 精确放行 `ir.exports.search_read`；真实导出对话框打开 |
| CSV/XLSX 导出在 Agent Read 允许/撤销状态下的行为 | PASS | UI 允许状态请求完成；提交撤权后导出请求被 Agent Read 拒绝；未检查文件内容 |
| Workspace 方案 A Dataset 与源授权撤销边界 | PASS | Dataset owner/Run/TTL 展示测试；不重复检查源模型权限、不增加血缘 |
| 单进程后续请求读取已提交授权 | PASS | 同一测试服务 UI/RPC 撤权后再次访问拒绝；另有 Odoo 测试覆盖 |
| 资源及测试数据清理 | PASS | 新 Odoo Shell 事务核实临时 Header、Row、Action、View、Menu、Grant、合成记录为 0；配置回到测试前状态 |
| 原生 CSV/XLSX 关联模型 Record Rule 导出 | PASS（实际验证范围） | 最终 HttpCase 以 Odoo 原生导出端点读取被 Record Rule 隐藏的 `res.country`；两端点均 500、无文件、响应未含受限标记；见补充验收报告 |
| CC-01/02 21 项授权基线回归 | PASS | 对象授权 9 项及 Business API 授权 12 项，`0 failed, 0 error(s) of 21 tests`；见 `evidence/CC-01-02-21-Authorization-Regression-Final.log` |
| 跨 worker 授权撤销 | NOT RUN / L4 PENDING | 明确留给 IP-CC-04 L4，不作为本 CC 单进程 L1/L2 条件 |
| 真实 LLM、完整用户任务、两项 Security TV | NOT RUN | 明确属于 IP-CC-04 |

## L1 最终定向测试

最终代码状态下执行 `TestWdAgentSecurityIntegration` 和 `TestWdAgentActionRpcHttp`：6 个 TransactionCase、1 个 HttpCase 均启动；原始日志无测试失败/错误，命令退出码 0。

最终证据：[原始日志](evidence/L1-L2-Final-Component-Tests.log)；[执行命令、退出码及数据库版本状态](evidence/L1-L2-Final-Component-Tests-Status.md)。`py_compile` 与 `git diff --check` 通过，Odoo 模块版本在 UI 升级后再次确认。

## L2 真实 UI/RPC

真实 UI 验收包括直接 Model Action List 首屏和分页、搜索、排序；移除 Action Context 后在保留同源 Referer 时访问；撤销 Agent Read 后同一 Action 读取拒绝；普通 Contacts Odoo Action 在 Agent deny 时仍按 Odoo 原生权限可访问；标准 Export 对话框读取、允许导出请求及撤权拒绝；Workspace Dataset List 读取。具体步骤、边界说明和截图见 [L2-Real-UI-RPC-Results.md](evidence/L2-Real-UI-RPC-Results.md)。

Context 与 Referer 都被移除时，`/web/dataset/call_kw` 协议不带独立 Action 标识，服务端不能区分合法人工 Odoo 请求与失去全部 Agent 定位信息的请求；本实现按用户 Odoo 原生权限处理，而不是误把客户端 Context 当安全凭据。明确 Context Agent 标识但与请求业务模型不符时仍拒绝。此协议边界与冻结契约一致，报告中不声称可在无来源标识下恢复 Agent 来源。

## 失败与历史记录

1. **保留的首次 L2 Export 阻断：** UI 元数据请求 `ir.exports.search_read` 被误判为 Agent 业务模型 mismatch；精确例外修复后由测试和真实 UI 验证通过。原始日志见 [L2-Export-UI-Blocker.log](evidence/L2-Export-UI-Blocker.log)。
2. **保留的初次断言失败：** 测试把 `search_read` 返回的 list 当成 dict；修正断言后通过。见 [初次断言失败](evidence/L1-L2-Export-Metadata-Fix-Initial-Assertion-Failure.log) 及 [修正后测试日志](evidence/L1-L2-Export-Metadata-Fix-Pass.log)。
3. **全量回归历史失败：** `/wd_agent` 全量 104 项仍保留 4 failed、17 errors；最终 CC-03 定向测试通过，但没有在最后变更后重跑全量套件，故不宣称全量通过。日志：[全量回归](evidence/Full-Wd-Agent-Regression-After-Cleanup.log)。失败涉及 continuation 断言、非本次目标的测试夹具/Agent Grant 状态及数据库 legacy `res_partner.autopost_bills NOT NULL` 与 Registry 不一致等。早期 fixture/Http/UI 失败日志均保留于证据目录。
4. **空白页历史截图：** `L2-Generated-Action-Blank-UI.png` 保留早期真实 UI 失败现场；后续真实 Agent List UI 验证已通过，不能用新证据覆盖这段历史。

## 最终验收判定

按 IP-CC-03 冻结契约，L1 和 L2 的安全集成要求已通过；跨 worker 属于 IP-CC-04 L4。未调用真实模型，未执行业务任务或 Security TV。当前建议技术状态为 **L1 PASS / L2 PASS / L4 PENDING**，提交用户验收；**CC 尚未正式关闭**。

补充验收进一步确认：原生 CSV/XLSX Export 对被关联模型 Record Rule 拒绝的记录未返回可读数据；CC-01/02 既有 21 项授权测试重跑全数通过。详细范围、响应状态及历史探针夹具问题见[补充验收报告](Supplementary-Acceptance-Report.md)。
