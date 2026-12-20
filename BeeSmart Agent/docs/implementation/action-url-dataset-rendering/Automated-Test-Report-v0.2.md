# Action URL 与 Local Dataset 查询窗口自动化测试报告 v0.2

日期：2026-12-20  
环境：现有 Docker Odoo，数据库 `odoo18e_llm`  
测试：`wd_agent.tests.test_result_string_and_url.TestWdAgentResultStringAndUrl`

## 结果

**15 项目标 post-tests 全部通过；0 failed、0 errors。** Odoo 日志记录目标 post-tests 用时 0.39 秒、851 ORM queries；同时列出 wd_agent 17 项测试统计。完整执行日志：[automated-v0.2.log](automated-v0.2.log)。

| 覆盖项 | 验证内容 |
|---|---|
| Action 配置来源 | Mapping 可为同一模型配置不同场景的多个 Action；只解析映射的 Window Action，并匹配目标模型；不新增通用 Action 读取 Function。 |
| Base URL 差异 | 浏览器 Origin 优先于不一致的 `web.base.url`；不一致时产生运行事件；SSE 请求结束后仍使用控制器捕获的 Origin。 |
| 查询契约 | `search_records` 暴露 `order`、`limit`、`offset`、`result_mode`。 |
| 有界 Local Dataset | ORM 按指定顺序读取指定 offset 与 limit；记录数和物化行正确；Header 和派生 Dataset 保留查询窗口；明确 `query_window` 完整性范围。 |
| URL 数据路径 | 规范链接指令、受控 format/concat、URL 白名单与长度、Odoo URL widget 及 Worker 输出校验复用既有实现。 |

新增/直接相关测试方法包括：

- `test_describe_model_returns_only_mapped_existing_actions_by_scenario`
- `test_runtime_base_url_prefers_browser_origin_and_logs_config_mismatch`
- `test_runtime_base_url_uses_controller_captured_origin_after_sse_request_scope`
- `test_search_records_contract_exposes_orm_query_window`
- `test_local_dataset_honors_order_limit_offset_and_retains_window`
- `test_describe_model_finds_existing_stock_picking_action_from_mapping`

测试源码见 [`test_result_string_and_url.py`](../../../wd_agent/tests/test_result_string_and_url.py#L215)。

## 权限及数据边界

测试通过 Odoo 原生测试机制和 ORM TransactionCase 执行，没有直接 SQL、`psql`、真实 Provider 调用或业务数据修改。实现复用当前用户 ORM 搜索与原有来源授权路径；测试也验证 Action 元数据只来自映射配置，未公开 Action 通用查询 Function。

## 环境日志及限制

测试日志出现既有 `column.filter.field.info` 模型无表信息、若干未知 `tracking` 参数警告，以及已有 `wd.agent.api.access` 模型未加载提示。Odoo 仍完成 Registry 初始化及目标测试，目标类无失败。本报告不把这些既有环境日志归因于本次更改，也未对无关问题作修复。

测试结束后常驻 8070 服务已恢复并检查到 HTTP 200。报告没有把模型费用或未导出的调用量写成 0；Provider 计量的采集边界见真实任务验收报告。
