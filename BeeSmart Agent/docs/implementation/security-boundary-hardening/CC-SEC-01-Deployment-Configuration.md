# CC-SEC-01 — 部署配置与独立能力开关

## 配置项

| 能力 | 系统参数 | 管理字段 | 默认值 | 服务端拒绝点 |
|---|---|---|---|---|
| Hosted Code Interpreter | `wd_agent.hosted_ci_runtime_enabled` | `res.config.settings.wd_agent_hosted_ci_runtime_enabled` | `False` | Agent 工具暴露与 Dispatch、Responses Hosted CI 请求、附件上传、输出文件下载/读取。 |
| Local Data Workspace | `wd_agent.local_data_workspace_enabled` | `res.config.settings.wd_agent_local_data_workspace_enabled` | `False` | Workspace 工具暴露与 Dispatch、Dataset 来源授权、既有 Dataset 读取、Local Script Executor/Worker。 |

两个字段均限 `base.group_system`。配置复用 Odoo 系统参数和当前 Settings 页面，无新增管理模型或通用开关框架。开关相互独立：管理员可只启用 Hosted CI、只启用 Local Data Workspace，或分别关闭。

## 权限及资源行为

- Hosted CI 关闭时，Agent 不向模型暴露 Hosted Code Interpreter 或 `export_records`，服务端对伪造/遗留 Function Dispatch、Responses 请求和 Provider 文件入口再次拒绝。
- Local Data Workspace 关闭时，不暴露 Dataset/本地处理/视图 Function；伪造的 `result_mode="local"`、派生 Dataset、Worker 执行及已有 Dataset 引用在服务端拒绝。
- 重新启用 Workspace 不恢复任何已撤销授权。Dataset 每次访问仍检查当前 `agent.use`、Agent Object Access、Odoo ACL/字段权限/Record Rules、公司范围、Owner、Run 和 TTL。
- 两个开关只控制 BeeSmart Agent 对应能力，不改普通 Odoo 菜单、业务对象 ACL、Record Rules、用户组成员或已交付历史消息/附件权限。

## 管理员操作

在 **设置 → BeeSmart Agent → Runtime Capabilities** 中，由系统管理员按需启用或关闭 Hosted Code Interpreter 与 Local Data Workspace。关闭后无需重启；Runtime 在服务端读取当前参数。没有启用某能力时，不应通过修改 Prompt、Function 参数或直接调用私有入口绕过服务端拒绝。

## 验收证据

`test_hosted_ci_and_local_workspace_are_independent_server_switches` 覆盖参数缺失默认关闭，以及两个开关互相独立的暴露组合；`test_disabled_runtime_capabilities_are_rejected_at_dispatch_and_provider_edges` 覆盖 Dispatch、Responses、上传和 Hosted CI 输出读取的服务端拒绝；`test_feature_switch_settings_are_system_admin_only` 检查设置字段组；`test_existing_dataset_is_denied_after_workspace_switch_is_disabled` 检查既有临时数据资源。最终完整定向套件 r47 共 132 tests，0 failed、0 error，见 `evidence/2026-12-18/ATR-RUN-r47-ccsec01-final.log`。

开关默认关闭不表示系统内其它授权自动通过。Business API 仍由其授权组和契约版本控制；Agent Function、Dataset 与 Odoo 原生模型权限按现有服务端规则校验。
