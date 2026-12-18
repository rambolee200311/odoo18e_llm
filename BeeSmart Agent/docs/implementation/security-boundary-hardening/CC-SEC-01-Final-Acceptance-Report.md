# CC-SEC-01 — 最终验收与关闭评审

## 评审结论

**状态：CLOSED。CC-SEC-01 最终验收评审已通过，正式关闭。** 用户接受 r47 的 132 项自动化测试通过结果及已批准核心安全边界验收结果。新任务在服务端重新授权；Hosted CI 和 Local Data Workspace 有独立、默认关闭的系统参数；历史交付保留给原用户查看，同时旧历史内容和附件不会自动进入新 Provider Run；Dataset 及 Worker 引用继续执行当前授权检查。

本关闭结论针对 CC-SEC-01 冻结范围。它不代表所有 63 条历史矩阵细项或生产环境运行生命周期均通过，也不是生产发布批准。逐项矩阵为 **40 PASS / 22 PARTIAL / 1 NOT TESTED**；剩余项涉及更广的 Provider 安装卸载/多 Worker 生命周期、未实际连接 Provider 的文件留存行为，以及若干重复入口的完整组合。它们不改变当前已验收的新任务权限边界；状态和限制保留在矩阵中。

## 已批准决策与实现

1. **历史交付**：用户仍可依现有 Odoo 所有权与 ACL 查看已经交付的历史消息和附件。未添加追溯撤权、动态脱敏、历史清理。每个新任务创建独立 Provider Conversation，输入仅包括当前用户消息及其附件；不会自动重放 Thread 历史、旧 Function 输出、旧内部附件。旧 Provider Conversation 不做远端删除或留存推断。
2. **Hosted CI**：新增系统参数 `wd_agent.hosted_ci_runtime_enabled`，由 `res.config.settings` 的“Hosted Code Interpreter”开关维护，默认关闭，字段限 `base.group_system`。Function 暴露、Dispatch、Responses 请求、文件上传和输出文件读取均在服务端检查。
3. **Local Data Workspace**：新增系统参数 `wd_agent.local_data_workspace_enabled`，由“Local Data Workspace”开关维护，默认关闭，字段限 `base.group_system`。工具暴露/Dispatch、Dataset 来源授权、Worker 执行和现存 Dataset 读取都受服务端检查。关闭 Workspace 会使既有临时 Dataset 无法继续读取；再次启用后仍须通过来源、Owner、Run、TTL 和 Odoo 原生权限检查。
4. **最小变更**：复用现有 `res.config.settings`、`ir.config_parameter`、工具暴露/Dispatch、Dataset 授权出口与 Local Worker Executor；未增加管理模型、通用门禁框架或 Agent 专用工具，未重构 ACL/Record Rules。

## 核心安全边界验收

| 权限边界 | 验收结果 | 主要证据 |
|---|---|---|
| 未授权 Function | PASS | 当前 `agent.use` 在暴露和 Dispatch 处校验；旧 Function 在执行时重新校验；等待 Responses 时撤销能力后拒绝返回的 Function。Business API 由独立授权组与新鲜 Dispatch 检查保护。 |
| Object Access Rights | PASS | Dataset 物化后撤销 Agent Object Read 即拒绝读取；双 Odoo Worker 撤销后新请求拒绝；伪造公司上下文和跨 Owner 引用拒绝。 |
| Odoo ACL、字段权限、Record Rules | PASS | 已有物化后撤销 ACL/受限字段组用例、Record Rule/关系投影拒绝及普通当前用户 ORM 授权检查。 |
| 未授权 Business API | PASS | 默认拒绝、空授权组拒绝、多组/隐含组授权、旧 Function 再校验、普通 JSON-RPC 与固定私有 Adapter 边界均有自动化证据。 |
| 伪造身份、Context、资源引用 | PASS | `/wd_agent/send` 采用会话身份；伪造用户、公司、上下文和跨用户 Thread 被拒；Dataset 引用绑定当前 Owner/Run/TTL；API Schema 拒绝身份类额外参数。 |
| 历史、Worker 和替代路径 | PASS | Owner 仍能读取已经交付的历史正文/附件；新 Provider Run 使用新 Conversation 且仅上传当前消息附件；Dataset 关闭后旧资源拒绝；Worker 每页重新解析 Header 并执行授权。 |
| 撤权后的新操作 | PASS | `agent.use`、Business API、Object/来源权限在新操作/Dispatch/数据输出处重新检查；Responses 等待期间撤销 `agent.use` 后拒绝 Function。 |
| Hosted CI / Workspace 独立关闭 | PASS | 默认值、开关独立组合、Dispatch、Responses、Provider 文件、Workspace 工具和已有 Dataset 关闭后拒绝均有回归。 |

矩阵 PASS 状态汇总见 [CC-SEC-01-Security-Test-Matrix.md](CC-SEC-01-Security-Test-Matrix.md)。测试总数是 Odoo 执行器的汇总值；`wd_agent` 与 `wd_agent_api_test` 的模块统计有交叉，不相加作为总数。

## 自动化执行

- 环境：本地 Docker Odoo 18，既有数据库 `odoo18e_llm`；依据项目 Docker 指引停止常驻 Odoo 后运行 one-shot 测试，完成后已恢复服务。
- 最终结果：**132 tests，0 failed，0 error**。日志：[`ATR-RUN-r47-ccsec01-final.log`](evidence/2026-12-18/ATR-RUN-r47-ccsec01-final.log)。模块统计为 `wd_agent: 125`、`wd_agent_api_test: 29`，不求和作为执行器总数。
- `python3 -m compileall -q 'BeeSmart Agent/wd_agent' 'BeeSmart Agent/wd_agent_api_test'` 和 `git diff --check` 通过。
- 所有 Provider Responses 均为 Fake Responses。未调用真实 LLM、未访问生产环境、未建立新数据库。
- r40-r44、r46 的中间失败日志按执行纪律保留于同一证据目录，不作为通过证据；r45 是阶段性通过，r47 为最终运行。

## 残余范围与限制

- **PATH-10 仍为 NOT TESTED**：没有执行模块真实安装→卸载→重装→Odoo 重启及多 Worker stale Registry 生命周期。Business API 当前暴露和 Dispatch 均服务端重新授权；更广的部署生命周期不纳入本次批准的最小修复。
- API/Capability 多 Worker 完整传播、全部授权类别在每一种 Provider 等待时序撤销、旧 Provider 文件/Container 在真实 Provider 上的留存语义，仍按 Security Test Matrix 保留 PARTIAL。由于 Hosted CI 默认关闭，关闭状态不会触发 Provider 工具/文件入口。
- 性能数据仍是此前本地单次样本，不支持并发容量或生产性能结论。真实 LLM 业务结果验收未进行。
- Odoo Registry 加载日志仍报告既有 `column.filter.field.info` 无表诊断；模块 Registry 随后加载完成，r47 所有定向测试通过。此既有诊断不作为本次修复范围。

## 关闭评审记录

评审决议：CC-SEC-01 正式关闭。Security Test Matrix 保持 **40 PASS / 22 PARTIAL / 1 NOT TESTED** 的实测状态；剩余限制纳入后续部署及生产验收，不作为本 CC 关闭阻断。保留全部实施、自动化及历史失败证据。该关闭不构成生产发布批准，也不授权扩大安全专项范围或重复执行完整测试。
