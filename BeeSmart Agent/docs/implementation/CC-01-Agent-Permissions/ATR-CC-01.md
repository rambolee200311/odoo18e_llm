# ATR — CC-01 定向验收测试报告

## 验收结论

**PASS — CC-01 v0.2 的 L1 与 L2 验收标准满足。** 最终一次定向执行记录 43 个测试用例启动，进程退出码为 0；最终日志没有测试 `FAIL` 或 `ERROR: Test` 记录。测试命令与调用均针对本地容器及开发数据库。

## 环境和执行

- Compose 项目：`BeeSmart Agent/dev-env/ipcc03-l2`
- 数据库：`odoo18e_llm`
- 一次性测试容器 Odoo HTTP 端口：8092（测试命令 `--stop-after-init`）
- 常驻开发 Odoo：`127.0.0.1:8070`
- 最终日志：[cc01-l1-l2-run-09.log](evidence/cc01-l1-l2-run-09.log)
- 完整历史日志：同目录 `cc01-l1-l2-run-01.log` 至 `run-09.log`

最终选择器覆盖 `TestWdAgentObjectAccess`、`TestWdAgentCapabilities`、`TestWdAgentAubm` 的预算权限边界、`TestWdAgentFunctionFailureLogging`、`TestWdAgentPricing`、`TestWdAgentResultProjection`、`TestWdAgentResultSetStorage`、`TestWdAgentSecurityIntegration`、`TestWdAgentActionRpcHttp` 和 `TestWdAgentViewGeneratorErrors` 中与 CC-01 相关的用例。共 43 个启动记录，覆盖 4-way Object Access × Odoo 权限、原生 Action、RPC、Dataset、过期资源及拒绝日志。

## 覆盖结果

| 验收主题 | 证据及结果 |
|---|---|
| Capability 并集与隐含组 | 多组/隐含组授权并集、组成员实时变更、无缓存、无效用户/映射失败关闭均有 L1 覆盖并通过。 |
| 单一解析入口 | 测试验证 `_has_agent_capability()` 委托 `_get_agent_capabilities()`、`_check_agent_capability()` 委托 has；Function 列表按 capability 过滤，Dispatch 重新检查。 |
| Runtime Function capability 对照 | 源码核实所有当前 Runtime Function 对应 `agent.use`；统一 Dispatch 每次检查此 capability。Business API 仍额外执行自己的注册、Enabled 和 API 授权。 |
| 权限门禁静态盘点 | Agent capability 判断调用点已统一；剩余 Odoo `has_group`/`groups` 用法用于内部用户类型校验或 Odoo 原生字段可见性/访问，不作为另一套 Agent capability 解析。 |
| 权限边界不扩张 | Object Access grant 与 Odoo ACL/Record Rules 仍取交集；有 Odoo 管理员身份也不能越过关闭的 Agent grant；Business API 路径不与 Object grant 合并。 |
| 原生 Action / URL | 以实际 `/web/action/load` 请求及 `/odoo/action-<id>` Referer 验证直接 URL 启动时的 Action Load；owner 可加载，非 owner 被拒绝。完整 Odoo 浏览器壳层渲染不属于本 CC L2 验收。 |
| 原生 RPC / Dataset | HTTP JSON-RPC 覆盖 Action read/search、Dataset Header/Row 的 `read`、`web_read`、`search_read`；同属 owner UI 组的非 owner 仍被拒绝；伪造 Header/Action/context/company locator 不泄露数据。 |
| 资源完整性和 TTL | 覆盖缺 Header 登记、缺 Run key、缺关联 View 登记、错误 Run/owner、过期 Header/Row；过期明确成为 `stale_resource`，拒绝不泄露记录存在性。 |
| 错误和日志 | 权限拒绝、过期、配置异常和 Python 异常分类分别覆盖；未预期异常保留 traceback，参数经过脱敏。 |
| 过渡隔离 | 未更改组成员或历史业务 Action/View；CC-02 迁移未执行。 |

## 定向运行历史

| 运行 | 执行情况 | 处理 |
|---|---|---|
| run-01–02 | Odoo 标签选择器语法试验，未启动测试用例。 | 保留日志，不计入验收。 |
| run-03 | 153 个较宽范围测试：6 failures、10 errors。 | 保留。发现的 CC-01 问题包括空记录集身份回退、无效测试用户夹具、Action Load 测试边界、旧错误类别断言等；另有旧 Catalog/Schema/本地 Worker 环境问题不属于 CC-01 修复范围。 |
| run-04 | 36 个初始定向用例，进程成功。 | 继续扩大访问路径、错误分类覆盖。 |
| run-05 | 43 个用例：2 failures、1 error。 | 修正委托/日志测试夹具及过期访问测试的测试设置。 |
| run-06 | 43 个用例，进程成功。 | 随后增加更严格的过期引用分类断言。 |
| run-07 | 43 个用例：1 failure。 | 发现结果投影和 Local Script 错误转换将 `stale_resource` 折叠；修复生产代码分类传播。 |
| run-08 | 43 个用例：1 failure。 | 测试仍期待旧的 `result_unavailable`；按批准契约改为 `resource_access_denied`。 |
| run-09 | 43 个用例启动；命令退出码 0；无测试失败/错误行。 | 最终通过，日志保留。 |

历史失败没有被覆盖或改写。run-03 的宽范围失败中，网站 QWeb 资产错误发生在试图渲染完整 SPA 页面；最终 L2 通过原生 Action Load HTTP/RPC 路径验证授权边界，不宣称完成浏览器 UI HVR。

run-03 中未解决且不属于 CC-01 的 11 个历史失败/错误结果（3 failure、8 error）已逐项登记到 CC-02 最终回归清单：[CC-02 §6.4](../../design/dynamic-view-security/CC-02-Workspace-Dataset-and-Dynamic-List-View-v0.1-Draft.md)。此外，完整 `/odoo/action-<id>` 壳层曾因本地 website 静态资源渲染返回 500；CC-01 只验收其 Action Load 授权握手，CC-02 浏览器验收需重新观察该环境路径。

## 附带检查与限制

- 已对 CC-01 源码与测试执行 Python 编译检查及 `git diff --check`，均通过。
- 最终运行日志仍出现本地注册器 `Model column.filter.field.info has no table` 与现有 Odoo 模块 DeprecationWarning；最终定向命令以 0 退出，这些信息不是 CC-01 测试失败。
- Object Access 唯一约束测试故意触发 PostgreSQL duplicate-key 日志以验证约束；断言通过，不是未处理异常。
- 没有真实模型、完整浏览器 HVR、生产环境验证或 CC-02 验收。

## 8070 服务恢复

测试结束后重新启动 Compose 中的常驻 `odoo` 容器。`curl http://127.0.0.1:8070/web/login` 返回 **HTTP 200**。
