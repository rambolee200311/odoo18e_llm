# Action URL 定向自动化测试报告 v0.1

## 环境与方式

- 复用现有 Docker Odoo，数据库 `odoo18e_llm`。
- Odoo 原生测试类：`wd_agent.tests.test_result_string_and_url.TestWdAgentResultStringAndUrl`。
- 通过 ORM / TransactionCase 验证；没有直接 SQL，也未调用真实 LLM。
- 执行日志：`/private/tmp/action-url-l1-final.log`。

## 结果

| 测试 | 结果 | 覆盖内容 |
|---|---|---|
| `test_format_accepts_literal_ids_without_materialized_id_columns` | PASS | 字面 Action ID、Record ID 直接生成 URL；不创建 Action，不要求先物化 ID 列 |
| `test_concat_supports_scalar_literals_and_prior_columns` | PASS | `concat` 接受标量及前序列引用 |
| `test_format_supports_prior_dataset_column_reference` | PASS | `format` 通过前序 Dataset 列生成链接文本 |
| `test_url_view_uses_widget_only_for_url_logical_column` | PASS | URL 列使用标准 URL widget，普通 Char 不使用 |
| `test_worker_output_schema_reuses_char_storage_and_url_validator` | PASS | Worker URL 输出复用 Char 槽及 URL validator |
| `test_url_allowlist_and_length_limits` | PASS | HTTP(S)、站内根相对路径、危险协议/格式拒绝及 2048 字符限制 |
| `test_calculated_char_limit_and_expression_allowlist` | PASS | Char 4096 上限、无效引用/格式/Python 表达式拒绝 |
| `test_transform_function_schema_exposes_only_bounded_string_operations` | PASS | Function Schema 只公开限定操作，不暴露任意 Python |

汇总：**8 passed，0 failed，0 error**。

## 限制

这组自动化测试不验证 Agent 自主获取实例 Base URL 或 `ir.actions.act_window` 元数据；现有 Function 不暴露该能力。真实 UI 验证见独立报告。测试启动期间 Odoo 日志还出现既有 `column.filter.field.info` 无表错误及若干字段参数警告，但目标测试类本身完成且无失败；本次未处理这些无关问题。
