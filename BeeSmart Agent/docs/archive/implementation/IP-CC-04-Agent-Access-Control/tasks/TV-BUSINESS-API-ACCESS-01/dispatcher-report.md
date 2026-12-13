# TV-BUSINESS-API-ACCESS-01 — Dispatcher 授权探针报告

**状态：授权机制组件探针通过；Function/LLM/UI 集成验收未完成**  
**环境：** 本地 Docker 非生产 Odoo `odoo18e_llm`；测试用户 A；测试 API `partner.lookup_address`

## 范围

在单个 Odoo Shell 事务中直接调用现有 Business API Dispatcher，临时设置 API 与 Object Access 权限，并用合成联系人探测授权路径。事务最后回滚；合成联系人和权限变更均未持久化。未调用真实 LLM，也未通过 Agent UI 暴露或执行 Function。

## 结果

| 场景 | Dispatcher 结果 | 判定范围 |
|---|---|---|
| API Enabled，`res.partner` 与 `res.country` Agent Read 允许，用户 ORM 权限允许 | 成功返回 `street`、`street2`、`city`、`zip`、`country_name`、`country_code` 字段 | 授权机制正向探针 PASS |
| API Disabled | 以 `business_api_disabled` 拒绝 | 授权机制负向探针 PASS |
| `res.partner` Agent Read 关闭 | 以 `object_agent_denied` 拒绝 | 授权机制负向探针 PASS |
| `res.country` Agent Read 关闭 | 以 `object_agent_denied` 拒绝 | 授权机制负向探针 PASS |
| Odoo 用户没有 `res.partner` Model ACL | 以 `odoo_model_access_denied` 拒绝 | Odoo ACL 交叉检查 PASS |
| 对 `res.partner` 添加只允许空集的 Record Rule | API 返回空字典，不返回受限匹配记录 | 目标记录遵从 Record Rule PASS |

合成联系人数据仅在事务内存在，不涉及真实客户数据，也不修改正式业务记录。API 的最终数据库状态仍为 Disabled；本轮临时 `res.partner` / `res.country` Agent grants 均已回滚。

## 本次没有验证的内容

- Function Schema 是否将 `partner.lookup_address` 暴露给模型，以及模型是否自主选择并调用它。
- 管理界面 Enabled/Disabled/恢复三个状态的真实 UI 证据。
- 用户在现有 Thread 中撤销授权后的 LLM 后续调用证据。
- Responses 输入、输出、Token、缓存 Token、耗时及实际 Function Calling 次数。
- 跨 worker 状态传播。

直接 Dispatcher 成功只能证明注册 API 的服务端授权机制，不替代 Function 集成或 LLM 自主调用验收。因本轮没有 Responses 请求，Token、API 请求耗时及模型调用链均不适用。TV-BUSINESS-API-ACCESS-01 整体仍为 PARTIAL / INCOMPLETE。

## 2026-12-12 契约版本关系

以上矩阵是授权路径分离方案批准前的历史组件探针，原始结果继续保留，但其中“Object grant 关闭即 Dispatcher 拒绝”和 binding 相关对象拒绝已不再是有效 Business API 验收预期。新契约语义及自动化结果见[授权路径分离实施与定向测试报告](authorization-path-separation-report.md)：Object grants 不参与 API Dispatcher 授权；普通 ORM ACL/Record Rules 由 handler 实际 ORM 操作执行；API 自身负责 caller/scope/output（含契约化 sudo），API Enabled 只保护 Agent 专用入口。14 项新语义测试通过，真实 UI/LLM Function 探针仍待授权后执行。
