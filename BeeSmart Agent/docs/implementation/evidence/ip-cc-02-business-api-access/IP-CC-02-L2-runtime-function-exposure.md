# IP-CC-02 L2 — UI 启停与 Runtime Function 暴露

**日期：** 2026-12-11
**环境：** Docker Odoo 18 CE，`odoo18e_llm` 测试库
**验证方式：** 管理员真实浏览器保存启停状态；Odoo Shell 以独立请求读取 Runtime Function 定义，不调用 LLM。

## 结果

管理员在标准 Form 保存 `partner.lookup_address` 为 Enabled 后，新的 Odoo Shell 请求得到：

```text
CC02_ENABLED_API_ROW 1
CC02_ENABLED_FUNCTION_EXPOSED True
CC02_BASE_FUNCTIONS_PRESENT True
```

随后管理员通过同一 Form 保存 Disabled；新的 Odoo Shell 请求得到：

```text
CC02_DISABLED_API_ROW 0
CC02_DISABLED_FUNCTION_EXPOSED False
CC02_BASE_FUNCTIONS_PRESENT True
```

说明启停会改变所选 API 的 Function 暴露，基础 Function 保持存在。未发送 Responses 请求，也未执行业务 API。

最终授权记录仅保留为 Disabled；没有 `wd.agent.access` Object 权限记录。
