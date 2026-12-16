# TDD Addendum — CC-01 统一权限解析与资源所有权

| 状态 | 实施完成；L1/L2 通过 |
|---|---|
| 基线 | CC-01 v0.2 Frozen |
| 目标 | 记录已实现接口、边界与追溯；不代表 CC-02 完成 |

## 1. Capability 解析及调用契约

`wd.agent.access._get_agent_capabilities(user=None)` 返回 `frozenset[str]`。无参时解析当前 `env.user`；传入值必须为一个有效 `res.users` 记录。静态 XML ID 到 capability 的映射留在 Agent 服务端代码中，组成员检查调用 Odoo `has_group()`，继承原生 implied group 语义。异常配置失败关闭并记录 configuration error；不读 `ir.model.access`、不复制 Record Rules、不缓存结果。

调用层：

1. `agent_runtime._tool_definitions()` 取得当前用户 capability 集合来筛选 Function 定义。当前所有内置 Runtime Function、已启用 Business API Function 与 Hosted Code Interpreter 工具均对应同一 `agent.use` Runtime capability；没有按 Function 划分不同的 Runtime capability。
2. `agent_runtime._execute_tool()` 是所有 Responses Function Call 的统一 Dispatch 入口，并在每次分派前重新调用 `_check_agent_capability("agent.use")`；工具暴露不构成授权。Create Skill 任务也在 Runtime 入口检查 `agent.use`。
3. Business API Function 除 `agent.use` 外，还经过独立的可信注册、Enabled 状态及 API 自身 caller/operation/return-scope 授权；这是独立 Business API 授权路径，不是另一种 Runtime capability。
4. `analytics.py`、`budget.py`、`knowledge_catalog.py`、`pricing.py` 的功能门禁统一通过 `_check_agent_capability()`。
5. `_has_agent_capability()` 只执行集合成员判断；`_check_agent_capability()` 只委托 has 并抛既有安全异常类别。

此机制只判断 Agent 功能资格，不替换：Agent Object 模型 grant、当前用户 ACL/Record Rules、Business API 授权、Private Skill 所有权或 Odoo 附件访问权限。

## 2. 结果资源 owner 契约

可信 owner 来源为 `wd.agent.result.set` Header：`owner_id`、非空 `run_key`、`expires_at` 及 `resource_refs_json.resources` 中精确的 Action/View 登记。Action 还必须满足其绑定 View 的登记和原 `groups_id` 有效可见性。`groups_id` 只保留 Odoo UI 可见性，不再是 Header/结果所有权依据；组成员不会被 CC-01 清理。

`view_generator.py` 集中验证 Agent Action 及关联资源。`result_set.py` 对 Header/Row 查询、直接读取及导出路径保持 owner 与 TTL 限制。owner、Run、resource reference 不匹配一律拒绝；精确注册资源已过期时识别 `stale_resource`。清理逻辑不删除成员关系或其他用户资源。

## 3. Odoo 原生访问边界

`controllers/agent_action_security.py` 继承 `web` 的原生 `Action` 与 `DataSet` Controller，仅在 Agent Action/结果资源边界追加 owner 检查：

- 原生 `/web/action/load` 返回 Agent Window Action 前检查 Header owner、Run、TTL、关联 View 登记和 Odoo action group。
- Action 模型的 read/search 返回结果按 Agent 资源身份复查；Agent-origin 的业务 List RPC 再执行现有 Object/Odoo 权限与字段/关联访问检查。
- Dataset Header/Row 直连 RPC 和 ORM 读取受 owner Record Rule/服务端校验保护；没有 Agent context 也不会绕过 owner 限制。
- 导出 Controller 仅在识别为 Agent Action 的请求上检查数据模型权限；普通 Odoo Action 保持原生路径。

直接 URL 的 L2 证据执行真实 `/web/action/load` 请求并带 `/odoo/action-<id>` 同源 Referer；不将 Odoo Web Client 完整壳层渲染计作本 CC 的浏览器验收。

## 4. 错误类别及日志

| 情况 | 内部类别/日志行为 |
|---|---|
| capability 或 owner 正常拒绝 | 明确拒绝类别、检查层和条件；Function 失败按现有 ERROR 事件契约记录，不伪造 traceback。 |
| 已登记资源 TTL 到期 | `stale_resource`；生命周期读取记 INFO，当前 Function 因过期失败时由 Function failure 路径记录。 |
| Header、Run 或资源登记配置异常 | `configuration_error`；ERROR，记录检查层/原因。 |
| 未预期 Python 异常 | ERROR `logger.exception`，保留 traceback；敏感参数按既有 redaction 处理。 |

## 5. 事务、模型及迁移边界

CC-01 没有新增数据库权限模型、Odoo 组、ACL 或 migration。仅保留既有 Result Set 模型和登记字段。测试数据通过 TransactionCase/HTTP 测试夹具创建并回滚。CC-01 不为源业务模型创建动态 View，不迁移历史直接业务 Action/View，也不改其 groups、menu 或 binding；这些转换属于 CC-02。

## 6. 追溯矩阵

| 契约 | 实现 | 测试证据 |
|---|---|---|
| 单一并集 resolver、隐含组和无缓存 | `models/agent_access.py` | `test_agent_capabilities.py` |
| Function exposure 与每次 Dispatch 授权 | `models/agent_runtime.py` | `TestWdAgentCapabilities` |
| Action Load、direct URL 握手、RPC owner 检查 | `controllers/agent_action_security.py`, `models/view_generator.py` | `TestWdAgentActionRpcHttp.test_native_action_load_direct_url_rpc_and_dataset_owner_paths` |
| Dataset Header/Row owner 与 TTL | `models/result_set.py` | `TestWdAgentResultSetStorage`、安全集成测试 |
| 失败类别和日志 | Runtime、Local Script、View Generator、安全错误类型 | `test_view_generator_errors.py`、`test_function_failure_logging.py`、`test_result_projection.py` |
| Odoo/Object 权限保持分离 | `models/agent_access.py` 现有检查 | `TestWdAgentObjectAccess`、`TestWdAgentSecurityIntegration` |

详细执行时间线及历史失败见 [ATR](ATR-CC-01.md)；运行日志在 `evidence/`。
