# IP-CC-03 补充验证清理与环境检查

**日期：** 2026-12-11  
**环境：** 本地 Docker Odoo，数据库 `odoo18e_llm`

## Odoo Shell 只读核查

本轮 HttpCase/回归运行完成后，通过新的 Odoo Shell 会话检查测试资源和模块版本：

```text
CLEANUP_CHECK={'probe_countries': 0, 'probe_contacts': 0, 'probe_users': 0, 'probe_rules': 0, 'probe_headers': 0}
MODULE_VERSION=[{'state': 'installed', 'installed_version': '18.0.1.0.33', 'latest_version': '18.0.1.0.33'}]
```

所有用于补充导出探针的合成国家、联系人、用户、Record Rule 及登记 Header 数量均为 0；模块仍为安装状态，`installed_version` 与 `latest_version` 均为 `18.0.1.0.33`。

## 持久服务恢复

测试期间停止的持久 Odoo Compose 服务已重新启动。宿主机请求：

```text
GET http://127.0.0.1:8070/web/login -> HTTP 200
```

服务保留运行，未遗留一次性测试容器作为业务服务。
